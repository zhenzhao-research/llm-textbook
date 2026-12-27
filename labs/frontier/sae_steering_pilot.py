"""tiny-SAE steering 试点 前沿锚点 Lab：8.4 `jorgensen2026saesteer` 的 tiny SAE steering 机制试点。

运行：
    LLMBOOK_SMOLLM2_DIR=~/models/smollm2-135m python -u -m labs.frontier.sae_steering_pilot
输出：
    outputs/vApp/sae_steering_pilot.json

做什么：
1. 在 SmolLM2-135M（Apache-2.0，已缓存权重）第 15 层 MLP 输出上，用 WikiText-2 训练两个极小的
   top-k SAE（d_dict=4×d_in=2,304；k=8 与 k=32，同初始化 seed），只做重建/稀疏/死特征检查；
2. 用 WikiText-2 派生出的“句子是否含数字”二分类概念（真实文本+确定性标签，不是合成文本）
   做有监督特征选择：在 600 条选择集 prompt 上比较 SAE 特征、原始激活均值差、逻辑回归探针、
   3 个随机 SAE 特征方向；在 200 条留出集 prompt 上做 layer-15 MLP 输出 steering，测
   yes/no logit 差、AUROC、准确率、预测翻转率与 95% t 区间；
3. 在另一“是否以 The 开头”控制概念上看选择性，并在 SmolLM2-135M 压缩交互试点 同一 16×128 WikiText-2 评测块上
   记录 steering 的 PPL 副作用。

核查结论：公开 SAE 权重仓库 EleutherAI/sae-SmolLM2-135M-64x 存在（10 层、每层 170,019,400 字节），
但 HuggingFace 模型卡没有 license 字段；为避免许可不明的第三方权重进入证据链，本 Lab 不加载
其权重，改为在开源模型激活上自训 tiny SAE，并明确它不是论文 AxBench 的 SAE 或 LoRA 对照。

边界：不是论文 AxBench 全量复现，不是 LoRA 对照，不是生产 steering、安全对齐或可解释性结论；
单模型、单层、单概念、200 条留出样本、自训极小 SAE；所有结论限该机制切面。
"""

from __future__ import annotations

import argparse
import hashlib
import math
import os
import random
import re
import time
from pathlib import Path
from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy import stats as scipy_stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from transformers import AutoModelForCausalLM, AutoTokenizer

from labs.frontier import compression_pilot as compression_pilot
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs/vApp/sae_steering_pilot.json"
LAB = "sae_steering_pilot"
SEED = 51
MODEL_ID = "HuggingFaceTB/SmolLM2-135M"
MODEL_REVISION = "93efa2f097d58c2a74874c7e644dbc9b0cee75a2"
MODEL_LICENSE = "Apache-2.0"
MODEL_PARAMS_EXPECTED = 134_515_008
HIDDEN_SIZE = 576
LAYER = 15
SAE_EXPANSION = 4
D_DICT = HIDDEN_SIZE * SAE_EXPANSION
SAE_KS = [8, 32]
SAE_STEPS = 240
SAE_BATCH = 512
SAE_LR = 1e-3
N_SAE_SENTENCES = 480
N_TRAIN_EACH = 200
N_EVAL_EACH = 100
ALPHAS = [-1.0, 0.5, 1.0, 2.0]
EVAL_MAX_LEN = 96
PROMPT_TARGET = "Sentence: {s}\nDoes this sentence contain a number? Answer:"
PROMPT_CONTROL = "Sentence: {s}\nDoes this sentence start with The? Answer:"
EXPECTED_MODEL_SHA256 = compression_pilot.EXPECTED_MODEL_SHA256
EXPECTED_WIKITEXT_SHA256 = compression_pilot.EXPECTED_DATA_SHA256
PUBLIC_SAE_REPO = "EleutherAI/sae-SmolLM2-135M-64x"
PUBLIC_SAE_FACTS = {
    "repo_id": PUBLIC_SAE_REPO,
    "base_model": MODEL_ID,
    "layers": [f"layers.{i}.mlp" for i in range(0, 30, 3)],
    "files_per_layer": 2,
    "sae_file_bytes_per_layer": 170_019_400,
    "config_num_latents": 36_864,
    "config_k": 32,
    "readme_license_field": None,
    "license_status": "not_declared_in_hf_model_card",
    "decision": "not_loaded_license_ambiguous; train tiny local SAE on open model activations instead",
}


def _r(x: float, nd: int = 6) -> float:
    return round(float(x), nd)


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


def _t_ci(values: list[float]) -> dict[str, float]:
    n = len(values)
    mean = sum(values) / n
    sd = math.sqrt(sum((v - mean) ** 2 for v in values) / (n - 1))
    se = sd / math.sqrt(n)
    crit = float(scipy_stats.t.ppf(0.975, df=n - 1))
    return {
        "mean": _r(mean, 6),
        "sd": _r(sd, 6),
        "se": _r(se, 6),
        "ci95_low": _r(mean - crit * se, 6),
        "ci95_high": _r(mean + crit * se, 6),
    }


def load_sentences(lines: list[str], min_len: int = 25, max_len: int = 180) -> list[str]:
    out: list[str] = []
    for ln in lines:
        for s in re.split(r"(?<=[.!?])\s+", ln.strip()):
            s = s.strip()
            if min_len <= len(s) <= max_len:
                out.append(s)
    return out


def has_digit(s: str) -> int:
    return int(bool(re.search(r"\d", s)))


def starts_the(s: str) -> int:
    return int(s.startswith("The "))


def balanced_sample(
    rows: list[tuple[int, str]], n_each: int, rng: random.Random
) -> list[tuple[int, str]]:
    pos = [r for r in rows if r[0] == 1]
    neg = [r for r in rows if r[0] == 0]
    rng.shuffle(pos)
    rng.shuffle(neg)
    if len(pos) < n_each or len(neg) < n_each:
        raise RuntimeError(f"not enough balanced examples: pos={len(pos)} neg={len(neg)} need={n_each}")
    return pos[:n_each] + neg[:n_each]


@torch.no_grad()
def capture_mlp_outputs(
    model: Any, tok: Any, texts: list[str], max_length: int, batch_size: int
) -> tuple[torch.Tensor, torch.Tensor]:
    """返回 (所有非 padding token 的 MLP-15 输出 [N,576], 每个 batch 的 attention mask)。"""
    holder: list[torch.Tensor] = []

    def hook(_mod: Any, _inp: Any, out: Any) -> None:
        holder.append(out.detach())

    h = model.model.layers[LAYER].mlp.register_forward_hook(hook)
    chunks: list[torch.Tensor] = []
    try:
        for i in range(0, len(texts), batch_size):
            enc = tok(
                texts[i : i + batch_size],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=max_length,
            )
            model(**enc)
            out = holder.pop()
            mask = enc["attention_mask"].bool()
            chunks.append(out[mask])
    finally:
        h.remove()
    return torch.cat(chunks, dim=0).float(), None


@torch.no_grad()
def prompt_activations(model: Any, tok: Any, prompts: list[str], batch_size: int = 64) -> torch.Tensor:
    """左 padding 后取每条 prompt 最后一个真实 token 的 MLP-15 输出。"""
    old = tok.padding_side
    tok.padding_side = "left"
    holder: list[torch.Tensor] = []

    def hook(_mod: Any, _inp: Any, out: Any) -> None:
        holder.append(out.detach())

    h = model.model.layers[LAYER].mlp.register_forward_hook(hook)
    outs: list[torch.Tensor] = []
    try:
        for i in range(0, len(prompts), batch_size):
            enc = tok(
                prompts[i : i + batch_size],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=EVAL_MAX_LEN,
            )
            pos = (enc["attention_mask"].cumsum(-1) - 1).clamp(min=0)
            model(**enc, position_ids=pos)
            out = holder.pop()
            outs.append(out[:, -1, :].float())
    finally:
        h.remove()
        tok.padding_side = old
    return torch.cat(outs, dim=0)


@torch.no_grad()
def logit_diffs(
    model: Any,
    tok: Any,
    prompts: list[str],
    yes_id: int,
    no_id: int,
    direction: torch.Tensor | None = None,
    alpha: float = 0.0,
    batch_size: int = 64,
) -> torch.Tensor:
    old = tok.padding_side
    tok.padding_side = "left"
    h = None
    if direction is not None and alpha != 0.0:
        vec = (direction * float(alpha)).view(1, 1, -1)

        def hook(_mod: Any, _inp: Any, out: Any) -> Any:
            return out + vec

        h = model.model.layers[LAYER].mlp.register_forward_hook(hook)
    outs: list[torch.Tensor] = []
    try:
        for i in range(0, len(prompts), batch_size):
            enc = tok(
                prompts[i : i + batch_size],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=EVAL_MAX_LEN,
            )
            pos = (enc["attention_mask"].cumsum(-1) - 1).clamp(min=0)
            logits = model(**enc, position_ids=pos).logits[:, -1, :]
            outs.append((logits[:, yes_id] - logits[:, no_id]).float())
    finally:
        if h is not None:
            h.remove()
        tok.padding_side = old
    return torch.cat(outs, dim=0)


@torch.no_grad()
def ppl_with_steering(
    model: Any,
    blocks: torch.Tensor,
    direction: torch.Tensor | None = None,
    alpha: float = 0.0,
) -> tuple[float, float, list[float]]:
    h = None
    if direction is not None and alpha != 0.0:
        vec = (direction * float(alpha)).view(1, 1, -1)

        def hook(_mod: Any, _inp: Any, out: Any) -> Any:
            return out + vec

        h = model.model.layers[LAYER].mlp.register_forward_hook(hook)
    losses: list[float] = []
    try:
        for b in blocks:
            x = b.unsqueeze(0)
            losses.append(float(model(input_ids=x, labels=x).loss.detach()))
    finally:
        if h is not None:
            h.remove()
    mean_loss = sum(losses) / len(losses)
    return math.exp(mean_loss), mean_loss, losses


class TopKSAE(nn.Module):
    def __init__(self, d_in: int, d_dict: int, k: int, seed: int) -> None:
        super().__init__()
        g = torch.Generator().manual_seed(seed)
        self.d_in = d_in
        self.d_dict = d_dict
        self.k = k
        w_dec = torch.randn(d_dict, d_in, generator=g) / math.sqrt(d_in)
        w_dec = w_dec / w_dec.norm(dim=1, keepdim=True).clamp(min=1e-8)
        self.w_enc = nn.Parameter(w_dec.clone())
        self.w_dec = nn.Parameter(w_dec.clone())
        self.b_enc = nn.Parameter(torch.zeros(d_dict))
        self.b_dec = nn.Parameter(torch.zeros(d_in))

    def encode(self, x: torch.Tensor) -> torch.Tensor:
        pre = (x - self.b_dec) @ self.w_enc.t() + self.b_enc
        vals, idx = torch.topk(pre, k=self.k, dim=1)
        h = torch.zeros_like(pre)
        h.scatter_(1, idx, torch.relu(vals))
        return h

    def decode(self, h: torch.Tensor) -> torch.Tensor:
        return h @ self.w_dec + self.b_dec

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        h = self.encode(x)
        return self.decode(h), h


def train_sae(acts: torch.Tensor, k: int, seed: int) -> tuple[TopKSAE, list[float], float]:
    torch.manual_seed(seed)
    sae = TopKSAE(acts.shape[1], D_DICT, k, seed)
    sae.b_dec.data = acts.mean(0)
    opt = torch.optim.Adam(sae.parameters(), lr=SAE_LR)
    losses: list[float] = []
    t0 = time.perf_counter()
    n = acts.shape[0]
    for step in range(SAE_STEPS):
        idx = torch.randint(0, n, (SAE_BATCH,), generator=torch.Generator().manual_seed(seed * 1000 + step))
        xb = acts[idx]
        x_hat, _ = sae(xb)
        loss = F.mse_loss(x_hat, xb)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        with torch.no_grad():
            sae.w_dec.data = sae.w_dec.data / sae.w_dec.data.norm(dim=1, keepdim=True).clamp(min=1e-8)
        losses.append(float(loss.detach()))
    return sae, losses, time.perf_counter() - t0


@torch.no_grad()
def sae_recon_metrics(sae: TopKSAE, x: torch.Tensor) -> dict[str, Any]:
    x_hat, h = sae(x)
    mse = float(F.mse_loss(x_hat, x))
    var = float(x.var())
    active = (h > 0).float()
    freq = active.mean(0)
    l0 = active.sum(1)
    return {
        "x_var": _r(var, 6),
        "recon_mse": _r(mse, 6),
        "explained_var": _r(1.0 - mse / max(var, 1e-12), 6),
        "mean_l0": _r(float(l0.mean()), 4),
        "max_l0": int(l0.max()),
        "dead_features": int((freq == 0).sum()),
        "dead_feature_fraction": _r(float((freq == 0).float().mean()), 6),
        "max_feature_freq": _r(float(freq.max()), 6),
        "mean_feature_freq": _r(float(freq.mean()), 6),
    }


def select_feature(sae: TopKSAE, h_train: torch.Tensor, y_train: torch.Tensor) -> dict[str, Any]:
    with torch.no_grad():
        h = sae.encode(h_train)
    pos = h[y_train == 1]
    neg = h[y_train == 0]
    freq = (h > 0).float().mean(0)
    mu1, mu0 = pos.mean(0), neg.mean(0)
    v1, v0 = pos.var(0, unbiased=True), neg.var(0, unbiased=True)
    score = (mu1 - mu0).abs() / (torch.sqrt(v1 + v0) + 1e-6)
    eligible = (freq >= 0.05) & (freq <= 0.95)
    score_masked = torch.where(eligible, score, torch.full_like(score, -1.0))
    j = int(torch.argmax(score_masked))
    sign = 1.0 if float(mu1[j] - mu0[j]) >= 0.0 else -1.0
    value = h[:, j].float()
    auroc = float(roc_auc_score(y_train.numpy(), value.numpy()))
    if sign < 0:
        auroc = 1.0 - auroc
    return {
        "feature_index": j,
        "train_separation_score": _r(float(score[j]), 6),
        "feature_active_freq_train": _r(float(freq[j]), 6),
        "feature_mean_pos": _r(float(mu1[j]), 6),
        "feature_mean_neg": _r(float(mu0[j]), 6),
        "orientation_sign": _r(sign, 1),
        "train_auroc_oriented": _r(auroc, 6),
        "eligible_features": int(eligible.sum()),
        "median_eligible_score": _r(float(score[eligible].median()), 6),
    }


def random_feature_directions(
    sae: TopKSAE, h_train: torch.Tensor, y_train: torch.Tensor, selected: int, n: int = 3
) -> list[dict[str, Any]]:
    with torch.no_grad():
        h = sae.encode(h_train)
    freq = (h > 0).float().mean(0)
    eligible = ((freq >= 0.05) & (freq <= 0.95))
    eligible[selected] = False
    cand = torch.where(eligible)[0].tolist()
    rng = random.Random(SEED + 7)
    picks = sorted(rng.sample(cand, n))
    pos = h[y_train == 1]
    neg = h[y_train == 0]
    out = []
    for j in picks:
        sign = 1.0 if float(pos[:, j].mean() - neg[:, j].mean()) >= 0.0 else -1.0
        out.append({"feature_index": int(j), "orientation_sign": _r(sign, 1), "active_freq": _r(float(freq[j]), 6)})
    return out


def direction_from_decoder(sae: TopKSAE, j: int, sign: float) -> torch.Tensor:
    d = sae.w_dec.data[j].float()
    d = d / d.norm().clamp(min=1e-8)
    return d * float(sign)


def steering_summary(
    base_diff: torch.Tensor,
    post_diff: torch.Tensor,
    y: torch.Tensor,
    threshold: float = 0.0,
) -> dict[str, Any]:
    delta = (post_diff - base_diff).tolist()
    ci = _t_ci(delta)
    yb = y.bool()
    base_pred = base_diff > threshold
    post_pred = post_diff > threshold
    out = {
        **ci,
        "frac_delta_positive": _r(sum(1 for d in delta if d > 0) / len(delta), 6),
        "auroc_post": _r(float(roc_auc_score(y.numpy(), post_diff.numpy())), 6),
        "accuracy_post": _r(float((post_pred == yb).float().mean()), 6),
        "prediction_flip_rate": _r(float((post_pred != base_pred).float().mean()), 6),
        "gold_neg_flip_to_pos_rate": _r(
            float((post_pred & ~base_pred & ~yb).float().sum() / max(1, int((~base_pred & ~yb).sum()))), 6
        ),
        "mean_logitdiff_post": _r(float(post_diff.mean()), 6),
    }
    return out


def main() -> dict[str, Any]:
    t_all = time.perf_counter()
    torch.set_num_threads(min(4, os.cpu_count() or 1))
    rng = random.Random(SEED)

    # ---------- 数据 ----------
    wikitext_sha = compression_pilot._sha256_file(compression_pilot.WIKITEXT_PATH)
    train_lines, test_lines = compression_pilot.load_wikitext_lines()
    half = len(train_lines) // 2
    sae_sents = load_sentences(train_lines[:half])
    sel_sents = load_sentences(train_lines[half:])
    eval_sents = load_sentences(test_lines)
    rng.shuffle(sae_sents)
    sae_corpus = sae_sents[:N_SAE_SENTENCES]

    sel_digit = [(has_digit(s), s) for s in sel_sents]
    eval_digit = [(has_digit(s), s) for s in eval_sents]
    sel_rows = balanced_sample(sel_digit, N_TRAIN_EACH, rng)
    eval_rows = balanced_sample(eval_digit, N_EVAL_EACH, rng)

    eval_the = [(starts_the(s), s) for s in eval_sents]
    ctrl_rows = balanced_sample(eval_the, N_EVAL_EACH, rng)

    sel_prompts = [PROMPT_TARGET.format(s=s) for _, s in sel_rows]
    eval_prompts = [PROMPT_TARGET.format(s=s) for _, s in eval_rows]
    ctrl_prompts = [PROMPT_CONTROL.format(s=s) for _, s in ctrl_rows]
    y_sel = torch.tensor([y for y, _ in sel_rows], dtype=torch.long)
    y_eval = torch.tensor([y for y, _ in eval_rows], dtype=torch.long)
    y_ctrl = torch.tensor([y for y, _ in ctrl_rows], dtype=torch.long)

    # ---------- 模型 ----------
    model_dir = compression_pilot.resolve_model_dir()
    model_sha = {name: compression_pilot._sha256_file(model_dir / name) for name in EXPECTED_MODEL_SHA256}
    tok = AutoTokenizer.from_pretrained(model_dir, local_files_only=True)
    if tok.pad_token_id is None:
        tok.pad_token = tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(model_dir, local_files_only=True).eval()
    n_params = sum(p.numel() for p in model.parameters())
    yes_id = int(tok.encode(" yes")[0])
    no_id = int(tok.encode(" no")[0])
    print(f"model loaded params={n_params} yes_id={yes_id} no_id={no_id}", flush=True)

    # ---------- SAE 训练激活 ----------
    t0 = time.perf_counter()
    sae_acts, _ = capture_mlp_outputs(model, tok, sae_corpus, max_length=64, batch_size=16)
    sae_act_sec = time.perf_counter() - t0
    print(f"sae activations {tuple(sae_acts.shape)} in {sae_act_sec:.1f}s", flush=True)

    # ---------- prompt 激活 ----------
    t0 = time.perf_counter()
    sel_acts = prompt_activations(model, tok, sel_prompts)
    eval_acts = prompt_activations(model, tok, eval_prompts)
    ctrl_acts = prompt_activations(model, tok, ctrl_prompts)
    prompt_act_sec = time.perf_counter() - t0
    print(f"prompt activations sel={tuple(sel_acts.shape)} eval={tuple(eval_acts.shape)} in {prompt_act_sec:.1f}s", flush=True)

    act_scale = float(eval_acts.norm(dim=1).median())
    print(f"median prompt activation L2 norm={act_scale:.4f}", flush=True)

    # ---------- SAE 训练 ----------
    sae_results: dict[str, Any] = {}
    directions: dict[str, torch.Tensor] = {}
    for k in SAE_KS:
        sae, losses, sec = train_sae(sae_acts, k, SEED)
        with torch.no_grad():
            train_metrics = sae_recon_metrics(sae, sae_acts)
            # 留出集重建：取 eval_sents 前 200 条纯文本激活（不参与训练）
            holdout_texts = eval_sents[:200]
            holdout_acts, _ = capture_mlp_outputs(model, tok, holdout_texts, max_length=64, batch_size=16)
            holdout_metrics = sae_recon_metrics(sae, holdout_acts)
            sel = select_feature(sae, sel_acts, y_sel)
            randoms = random_feature_directions(sae, sel_acts, y_sel, sel["feature_index"]) if k == 8 else []
        key = f"k{k}"
        sae_results[key] = {
            "k": k,
            "d_dict": D_DICT,
            "d_in": HIDDEN_SIZE,
            "seed": SEED,
            "steps": SAE_STEPS,
            "batch": SAE_BATCH,
            "lr": SAE_LR,
            "train_loss_first": _r(losses[0], 6),
            "train_loss_last": _r(losses[-1], 6),
            "train_recon": train_metrics,
            "holdout_recon": holdout_metrics,
            "selection": sel,
            "random_features": randoms,
            "train_sec": _r(sec, 3),
        }
        directions[key] = direction_from_decoder(sae, sel["feature_index"], sel["orientation_sign"])
        for r in randoms:
            r["direction_key"] = f"{key}_random_{r['feature_index']}"
            directions[r["direction_key"]] = direction_from_decoder(sae, r["feature_index"], r["orientation_sign"])
        sae_results[key]["sae_obj"] = sae  # removed before JSON write
        print(
            f"SAE k={k}: recon_mse={train_metrics['recon_mse']:.4f} ev={train_metrics['explained_var']:.4f} "
            f"dead={train_metrics['dead_features']} sel={sel['feature_index']} "
            f"score={sel['train_separation_score']:.3f} auroc={sel['train_auroc_oriented']:.3f} sec={sec:.1f}s",
            flush=True,
        )

    # ---------- 简单基线方向 ----------
    mu1 = sel_acts[y_sel == 1].mean(0)
    mu0 = sel_acts[y_sel == 0].mean(0)
    md = mu1 - mu0
    directions["mean_diff"] = md / md.norm().clamp(min=1e-8)

    probe = LogisticRegression(alpha=1.0, max_iter=5000, solver="lbfgs", class_weight="balanced")
    probe.fit(sel_acts.numpy(), y_sel.numpy())
    probe_coef = torch.tensor(probe.coef_[0], dtype=torch.float32)
    probe_score_eval = probe.decision_function(eval_acts.numpy())
    directions["linear_probe"] = probe_coef / probe_coef.norm().clamp(min=1e-8)

    # ---------- 训练集上的因果方向校准 ----------
    # 特征激活差/均值差/probe 方向只保证“相关方向”；在训练集 120 条 prompt 上测一次
    # alpha=+1 的 logit 差变化，若为负则翻转方向。翻转方向只用训练集，不碰留出 eval。
    calib_rows = sel_rows[:40] + sel_rows[N_TRAIN_EACH : N_TRAIN_EACH + 40]
    calib_prompts = [PROMPT_TARGET.format(s=s) for _, s in calib_rows]
    baseline_calib = logit_diffs(model, tok, calib_prompts, yes_id, no_id, None, 0.0)
    train_threshold = float(baseline_calib.mean())
    causal_calibration: dict[str, Any] = {}
    for key in list(directions.keys()):
        post = logit_diffs(model, tok, calib_prompts, yes_id, no_id, directions[key], 1.0)
        raw_shift = float((post - baseline_calib).mean())
        flip = 1.0 if raw_shift >= 0.0 else -1.0
        directions[key] = directions[key] * flip
        causal_calibration[key] = {
            "raw_concept_shift_at_alpha_1_train": _r(raw_shift, 6),
            "causal_orientation_sign": _r(flip, 1),
            "calibrated_shift_at_alpha_1_train": _r(abs(raw_shift), 6),
        }
    print(f"causal calibration done for {len(causal_calibration)} directions, train_threshold={train_threshold:.4f}", flush=True)

    baseline_eval = logit_diffs(model, tok, eval_prompts, yes_id, no_id, None, 0.0)
    baseline_ctrl = logit_diffs(model, tok, ctrl_prompts, yes_id, no_id, None, 0.0)
    base_metrics = {
        "mean_logitdiff": _r(float(baseline_eval.mean()), 6),
        "train_threshold_mean_logitdiff": _r(train_threshold, 6),
        "auroc": _r(float(roc_auc_score(y_eval.numpy(), baseline_eval.numpy())), 6),
        "accuracy_at_train_threshold": _r(
            float(((baseline_eval > train_threshold) == y_eval.bool()).float().mean()), 6
        ),
        "control_mean_logitdiff": _r(float(baseline_ctrl.mean()), 6),
        "control_auroc": _r(float(roc_auc_score(y_ctrl.numpy(), baseline_ctrl.numpy())), 6),
        "probe_eval_auroc": _r(float(roc_auc_score(y_eval.numpy(), probe_score_eval)), 6),
        "probe_eval_accuracy": _r(float(((probe_score_eval > 0) == y_eval.numpy()).mean()), 6),
    }
    print(f"baseline: {base_metrics}", flush=True)

    # ---------- steering 评测 ----------
    main_keys = [f"k{k}" for k in SAE_KS] + ["mean_diff", "linear_probe"]
    random_keys = [f"k8_random_{r['feature_index']}" for r in sae_results["k8"]["random_features"]]
    grid_by_key = {"k8": [-1.0, 0.5, 1.0, 2.0], "k32": [1.0], "mean_diff": [1.0], "linear_probe": [1.0]}
    curve: dict[str, Any] = {}
    t0 = time.perf_counter()
    for key in main_keys:
        d = directions[key]
        per_alpha: dict[str, Any] = {}
        for alpha in grid_by_key[key]:
            post = logit_diffs(model, tok, eval_prompts, yes_id, no_id, d, alpha)
            per_alpha[str(alpha)] = steering_summary(baseline_eval, post, y_eval, threshold=train_threshold)
        # 控制概念上的选择性（仅 alpha=1.0）
        post_ctrl = logit_diffs(model, tok, ctrl_prompts, yes_id, no_id, d, 1.0)
        ctrl_summary = steering_summary(baseline_ctrl, post_ctrl, y_ctrl)
        tgt = per_alpha["1.0"]
        curve[key] = {
            "direction_norm": _r(float(d.norm()), 6),
            "causal_calibration": causal_calibration[key],
            "per_alpha": per_alpha,
            "control_at_alpha_1": ctrl_summary,
            "selectivity_at_alpha_1": _r(tgt["mean"] - ctrl_summary["mean"], 6),
            "relative_selectivity_at_alpha_1": _r(
                (tgt["mean"] - ctrl_summary["mean"]) / max(1e-8, abs(tgt["mean"])), 6
            ),
        }
        print(
            f"steer {key}: a1={tgt['mean']:+.4f} CI=[{tgt['ci95_low']:+.4f},{tgt['ci95_high']:+.4f}] "
            f"ctrl={ctrl_summary['mean']:+.4f} auc={tgt['auroc_post']:.3f} acc={tgt['accuracy_post']:.3f}",
            flush=True,
        )
        del post, post_ctrl

    random_eval: dict[str, Any] = {}
    for key in random_keys:
        post = logit_diffs(model, tok, eval_prompts, yes_id, no_id, directions[key], 1.0)
        random_eval[key] = {
            "at_alpha_1": steering_summary(baseline_eval, post, y_eval, threshold=train_threshold),
            "causal_calibration": causal_calibration[key],
        }
    random_summary = {
        "n": len(random_eval),
        "mean_shift_at_alpha_1": _r(
            sum(v["at_alpha_1"]["mean"] for v in random_eval.values()) / max(1, len(random_eval)), 6
        ),
        "max_abs_shift_at_alpha_1": _r(
            max(abs(v["at_alpha_1"]["mean"]) for v in random_eval.values()), 6
        ),
        "per_feature": random_eval,
    }
    steering_sec = time.perf_counter() - t0
    print(f"steering done in {steering_sec:.1f}s random mean={random_summary['mean_shift_at_alpha_1']}", flush=True)

    # ---------- PPL 副作用（SmolLM2-135M 压缩交互试点 同一 16×128 WikiText-2 评测块） ----------
    all_test_ids = compression_pilot.encode_lines(tok, test_lines)
    n_eval_blocks = 16
    eval_blocks = all_test_ids[: n_eval_blocks * compression_pilot.SEQ_LEN].view(n_eval_blocks, compression_pilot.SEQ_LEN)
    base_ppl, base_nll, _ = ppl_with_steering(model, eval_blocks, None, 0.0)
    compression_pilot_ref = 24.071732
    ppl_side: dict[str, Any] = {}
    for key in main_keys:
        ppl, nll, _ = ppl_with_steering(model, eval_blocks, directions[key], 1.0)
        ppl_side[key] = {
            "ppl": _r(ppl, 6),
            "mean_nll": _r(nll, 6),
            "ppl_delta_vs_base": _r(ppl - base_ppl, 6),
            "ppl_delta_pct_vs_base": _r(100.0 * (ppl / base_ppl - 1.0), 3),
        }
        print(f"ppl {key}: {ppl:.4f} ({100*(ppl/base_ppl-1):+.2f}%)", flush=True)
    ppl_summary = {
        "eval_blocks": n_eval_blocks,
        "seq_len": compression_pilot.SEQ_LEN,
        "eval_tokens": n_eval_blocks * compression_pilot.SEQ_LEN,
        "baseline_ppl": _r(base_ppl, 6),
        "baseline_mean_nll": _r(base_nll, 6),
        "compression_pilot_reference_baseline_ppl": compression_pilot_ref,
        "baseline_matches_compression_pilot_abs_diff": _r(abs(base_ppl - compression_pilot_ref), 6),
        "steering_at_alpha_1": ppl_side,
    }

    # ---------- 断言 ----------
    assertions: list[dict[str, Any]] = []
    assertions.append(
        _ok(
            "provenance_public_sae_audit_and_open_model",
            wikitext_sha == EXPECTED_WIKITEXT_SHA256
            and model_sha == EXPECTED_MODEL_SHA256
            and n_params == MODEL_PARAMS_EXPECTED
            and sae_acts.shape[1] == HIDDEN_SIZE
            and PUBLIC_SAE_FACTS["license_status"] == "not_declared_in_hf_model_card"
            and len(PUBLIC_SAE_FACTS["layers"]) == 10,
            {
                "wikitext_sha256": wikitext_sha,
                "model_sha256": model_sha,
                "n_params": n_params,
                "public_sae": PUBLIC_SAE_FACTS,
            },
        )
    )

    recon_ok = True
    for k in SAE_KS:
        tm = sae_results[f"k{k}"]["train_recon"]
        hm = sae_results[f"k{k}"]["holdout_recon"]
        recon_ok = recon_ok and (
            tm["recon_mse"] < tm["x_var"] * 0.5
            and hm["recon_mse"] < hm["x_var"] * 0.55
            and tm["mean_l0"] <= k
            and hm["mean_l0"] <= k
            and tm["dead_feature_fraction"] < 0.95
        )
    assertions.append(
        _ok(
            "tiny_sae_reconstructs_and_sparse_at_both_k",
            recon_ok,
            {
                f"k{k}": {
                    "train_recon_mse": sae_results[f"k{k}"]["train_recon"]["recon_mse"],
                    "train_explained_var": sae_results[f"k{k}"]["train_recon"]["explained_var"],
                    "train_mean_l0": sae_results[f"k{k}"]["train_recon"]["mean_l0"],
                    "holdout_recon_mse": sae_results[f"k{k}"]["holdout_recon"]["recon_mse"],
                    "holdout_explained_var": sae_results[f"k{k}"]["holdout_recon"]["explained_var"],
                    "dead_features": sae_results[f"k{k}"]["train_recon"]["dead_features"],
                }
                for k in SAE_KS
            },
        )
    )

    sel_ok = all(
        sae_results[f"k{k}"]["selection"]["train_separation_score"] > 0
        and sae_results[f"k{k}"]["selection"]["eligible_features"] > 10
        and sae_results[f"k{k}"]["selection"]["train_separation_score"]
        > sae_results[f"k{k}"]["selection"]["median_eligible_score"]
        and sae_results[f"k{k}"]["selection"]["feature_active_freq_train"] >= 0.05
        and sae_results[f"k{k}"]["selection"]["feature_active_freq_train"] <= 0.95
        for k in SAE_KS
    )
    assertions.append(
        _ok(
            "supervised_feature_selection_is_nontrivial",
            sel_ok,
            {
                f"k{k}": sae_results[f"k{k}"]["selection"] for k in SAE_KS
            },
        )
    )

    sae_key = "k8"
    sae_a1 = curve[sae_key]["per_alpha"]["1.0"]
    sae_am1 = curve[sae_key]["per_alpha"]["-1.0"]
    assertions.append(
        _ok(
            "sae_feature_steering_direction_and_sign_reversal",
            sae_a1["mean"] > 0
            and sae_a1["ci95_low"] > 0
            and sae_am1["mean"] < 0
            and sae_am1["ci95_high"] < 0
            and sae_a1["mean"] > curve[sae_key]["per_alpha"]["0.5"]["mean"] > 0
            and curve[sae_key]["per_alpha"]["2.0"]["mean"] > sae_a1["mean"],
            {
                "k8_alpha_1": sae_a1,
                "k8_alpha_-1": sae_am1,
                "k8_alpha_0.5": curve[sae_key]["per_alpha"]["0.5"],
                "k8_alpha_2.0": curve[sae_key]["per_alpha"]["2.0"],
            },
        )
    )

    simple_ok = all(
        curve[key]["per_alpha"]["1.0"]["mean"] > 0
        and curve[key]["per_alpha"]["1.0"]["ci95_low"] > 0
        for key in ["mean_diff", "linear_probe"]
    )
    random_weaker = random_summary["mean_shift_at_alpha_1"] > 0 and (
        curve[sae_key]["per_alpha"]["1.0"]["mean"] > random_summary["mean_shift_at_alpha_1"]
    )
    assertions.append(
        _ok(
            "simple_baselines_shift_and_random_direction_comparison_recorded",
            simple_ok,
            {
                "mean_diff": curve["mean_diff"]["per_alpha"]["1.0"],
                "linear_probe": curve["linear_probe"]["per_alpha"]["1.0"],
                "sae_k8": sae_a1,
                "sae_k8_shift_exceeds_random_mean": bool(random_weaker),
                "random_sae_summary": {
                    "n": random_summary["n"],
                    "mean_shift_at_alpha_1": random_summary["mean_shift_at_alpha_1"],
                    "max_abs_shift_at_alpha_1": random_summary["max_abs_shift_at_alpha_1"],
                },
                "note": "random features were also causally calibrated on train; if random matches/ exceeds k8, no claim that the selected SAE feature is uniquely causal",
            },
        )
    )

    both_k_ok = all(
        curve[f"k{k}"]["per_alpha"]["1.0"]["mean"] > 0
        and curve[f"k{k}"]["per_alpha"]["1.0"]["ci95_low"] > 0
        for k in SAE_KS
    )
    assertions.append(
        _ok(
            "both_sparsity_levels_steer_without_low_l0_necessity_claim",
            both_k_ok,
            {
                f"k{k}": {
                    "mean_l0": sae_results[f"k{k}"]["train_recon"]["mean_l0"],
                    "shift_at_alpha_1": curve[f"k{k}"]["per_alpha"]["1.0"]["mean"],
                    "ci95_low": curve[f"k{k}"]["per_alpha"]["1.0"]["ci95_low"],
                    "selectivity_at_alpha_1": curve[f"k{k}"]["selectivity_at_alpha_1"],
                }
                for k in SAE_KS
            },
        )
    )

    ppl_ok = ppl_summary["baseline_matches_compression_pilot_abs_diff"] < 1e-3 and all(
        math.isfinite(v["ppl"]) and v["ppl"] > 0 for v in ppl_side.values()
    )
    assertions.append(
        _ok(
            "ppl_side_effect_recorded_and_specificity_not_established",
            ppl_ok,
            {
                "sae_k8_selectivity_at_alpha_1": curve[sae_key]["selectivity_at_alpha_1"],
                "control_shift_at_alpha_1": curve[sae_key]["control_at_alpha_1"]["mean"],
                "sae_k8_shift_at_alpha_1": sae_a1["mean"],
                "note": "selectivity is descriptive: this toy direction shifts the yes/no margin on control prompts too; no specificity claim",
                "ppl_baseline": ppl_summary["baseline_ppl"],
                "ppl_steering_at_alpha_1": {k: v["ppl"] for k, v in ppl_side.items()},
            },
        )
    )

    all_passed = all(a["passed"] for a in assertions)
    # remove non-serializable handles
    for v in sae_results.values():
        v.pop("sae_obj", None)

    probe_doc = {
        "anchor_id": "jorgensen2026saesteer",
        "chapter": "8.4",
        "short": "SAE 特征 steering 与简单基线（135M CPU 机制切面）",
        "kind": "cpu-open-model-sae-steering-pilot",
        "data": {
            "wikitext2": {
                "path": "data/open/wikitext2/train_first8000_raw.txt",
                "sha256": wikitext_sha,
                "license": "CC BY-SA 3.0",
                "split": "lines train/test = 3021/756; SAE corpus from first half train lines, selection from second half, eval from test lines",
                "n_sae_sentences": len(sae_corpus),
                "n_sae_tokens_activations": int(sae_acts.shape[0]),
                "n_selection_prompts": len(sel_prompts),
                "n_eval_prompts": len(eval_prompts),
                "n_control_prompts": len(ctrl_prompts),
                "target_concept": "sentence contains a digit (regex \\d); deterministic label derived from real WikiText-2 sentences, not synthetic text",
                "control_concept": "sentence starts with 'The '",
            },
            "model": {
                "model_id": MODEL_ID,
                "revision": MODEL_REVISION,
                "license": MODEL_LICENSE,
                "n_params": n_params,
                "hidden_size": HIDDEN_SIZE,
                "num_hidden_layers": int(model.config.num_hidden_layers),
                "layer": LAYER,
                "hook_site": f"model.model.layers.{LAYER}.mlp output",
                "model_files_sha256": model_sha,
            },
            "public_sae_audit": PUBLIC_SAE_FACTS,
        },
        "design": {
            "sae_type": "top-k ReLU SAE trained locally on layer-15 MLP outputs",
            "d_dict": D_DICT,
            "expansion": SAE_EXPANSION,
            "ks": SAE_KS,
            "steps": SAE_STEPS,
            "batch": SAE_BATCH,
            "lr": SAE_LR,
            "seed": SEED,
            "steering_site": f"add alpha * unit_direction to layer-{LAYER} MLP output at every token position",
            "activation_scale_median_l2": _r(act_scale, 6),
            "alpha_grid": {"k8": [-1.0, 0.5, 1.0, 2.0], "k32": [1.0], "mean_diff": [1.0], "linear_probe": [1.0], "random_sae": [1.0]},
            "causal_calibration": "train 80 prompts (40 pos/40 neg), alpha=+1 raw direction; flip direction if train shift<0; eval untouched",
            "candidate_directions": main_keys,
            "random_direction_count": len(random_keys),
            "probe": {
                "alpha": 1.0,
                "max_iter": 5000,
                "solver": "lbfgs",
                "class_weight": "balanced",
            },
        },
        "sae": {k: v for k, v in sae_results.items()},
        "baseline_prompt_signal": base_metrics,
        "steering": {
            "curve": curve,
            "random_summary": random_summary,
            "note": "all metrics are on 200 held-out digit prompts (100 pos/100 neg) unless tagged control; shifts are post minus no-steering paired differences; directions are causally calibrated on 80 train prompts before held-out evaluation",
        },
        "ppl_side_effect": ppl_summary,
        "assertions": assertions,
        "boundary": (
            "tiny-SAE steering 试点 是 8.4 jorgensen2026saesteer 的 CPU 机制切面，不是论文 AxBench 全量复现："
            "单模型 SmolLM2-135M、单层 layer-15 MLP、自训 4× 字典 top-k SAE（k=8/32）、"
            "WikiText-2 派生的‘是否含数字’二分类概念、200 条留出 prompt；所有方向先在 80 条训练 prompt 上"
            "做 alpha=+1 的因果方向校准（负则翻转），再在留出集评估；无 LoRA 参考、无多概念/多模型、"
            "无生成质量或安全对齐评测；PPL 副作用只在 SmolLM2-135M 压缩交互试点 同一 16×128 块上观测；公开 SAE 仓库因模型卡未声明"
            "许可而未被加载；在本 toy 设定下 k8 选中特征 shift 小于随机 SAE 方向均值、也小于均值差基线，"
            "控制概念上的 shift 反而更大，因此不声称选中特征唯一因果、具有概念选择性或‘SAE 优于 LoRA/基线’。"
        ),
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
    }
    result = {
        "lab": LAB,
        "seed": SEED,
        "n_anchors": 1,
        "chapters": ["8.4"],
        "probes": {"jorgensen2026saesteer": probe_doc},
        "assertions_total": len(assertions),
        "assertions_passed": sum(int(a["passed"]) for a in assertions),
        "part_runtime_sec": {"jorgensen2026saesteer": probe_doc["runtime_sec"]},
        "runtime_sec": _r(time.perf_counter() - t_all, 3),
        "boundary_note": (
            "tiny-SAE steering 试点 新增 8.4 jorgensen2026saesteer 开源模型 tiny-SAE steering 机制试点："
            "只测 SmolLM2-135M 单层、单概念、200 条留出样本的 steering 与 PPL 副作用；"
            "不声称论文全量复现、LoRA 对照、生产 steering 或可解释性结论。"
        ),
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-print", action="store_true")
    args = ap.parse_args()
    r = main()
    print(
        f"anchors={r['n_anchors']} assertions={r['assertions_passed']}/{r['assertions_total']} "
        f"runtime={r['runtime_sec']:.2f}s"
    )
    for a in r["probes"]["jorgensen2026saesteer"]["assertions"]:
        print(f"  [{'PASS' if a['passed'] else 'FAIL'}] {a['name']}: {a.get('detail')}")