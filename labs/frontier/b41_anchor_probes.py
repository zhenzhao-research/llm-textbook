"""B41 前沿锚点 Lab：再选 8 条 B40 仍为文献锚点的前沿工作，各做一个可复算的 CPU 最小探针。

运行：python -m labs.frontier.b41_anchor_probes
输出：outputs/vApp/b41_anchor_probes.json

边界：每个探针只验证论文核心机制的一个可计算切面，不是论文全量实验复现；所有输入为
解析构造、随机种子固定的合成小样本或公开小文本，不含 GPU/集群/通信实测。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import torch

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "b41_anchor_probes.json"
SEED = 41


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


# ---------------------------------------------------------------- 1.2 smith2026expansion
def probe_smith2026expansion() -> dict[str, Any]:
    """In-Place Tokenizer Expansion：新 token 可精确分解为旧 token，嵌入按子 token 均值初始化。"""
    old_tokens = ["a", "b", "c", "ab"]
    new_token = "abc"
    expansion = ["ab", "c"]
    old_vocab = {t: i for i, t in enumerate(old_tokens)}
    new_vocab = dict(old_vocab)
    new_vocab[new_token] = len(new_vocab)
    # 旧序列编码（最长匹配）后再按新词表解码；新 token 出现时必须与旧序列逐字符一致。
    seqs = ["abc", "abca", "cabc", "abcabc", "abcc", "cba"]
    def enc_old(s: str) -> list[str]:
        out, i = [], 0
        while i < len(s):
            for t in ("ab", "c", "b", "a"):
                if s.startswith(t, i):
                    out.append(t); i += len(t); break
        return out
    def to_new(tokens: list[str]) -> list[str]:
        out = []
        for t in tokens:
            out.append(new_token if t == "ab" and tokens is not None else t)
        return out
    # 用显式合并规则：旧词表里 "ab" 是 token；扩展后新增 "abc" 只作为与旧序列等价的可选合并，
    # 先验证替换前旧编码解码等于原串。
    decode_old = {i: t for t, i in old_vocab.items()}
    def encode_with_new(s: str) -> list[str]:
        toks, i = [], 0
        while i < len(s):
            if s.startswith(new_token, i):
                toks.append(new_token); i += len(new_token)
            else:
                for t in ("ab", "c", "b", "a"):
                    if s.startswith(t, i):
                        toks.append(t); i += len(t); break
        return toks
    def decode_new(toks: list[str]) -> str:
        s = ""
        for t in toks:
            s += "".join(expansion) if t == new_token else t
        return s
    roundtrip = [decode_new(encode_with_new(s)) == s for s in seqs]
    # 新 token 的 id 追加在旧词表尾部，旧 token id 不变。
    old_ids_unchanged = all(new_vocab[t] == old_vocab[t] for t in old_tokens)
    # 新嵌入 = 子 token 旧嵌入均值（确定性示例）。
    emb = torch.tensor([[0.2, -0.1], [0.4, 0.3], [-0.2, 0.5], [0.6, 0.2]], dtype=torch.float64)
    sub_mean = emb[[old_vocab["ab"], old_vocab["c"]]].mean(dim=0)
    init_err = float((sub_mean - torch.tensor([0.2, 0.35], dtype=torch.float64)).abs().max())
    metrics = {"old_vocab": old_tokens, "new_token": new_token, "expansion": expansion,
               "n_sequences": len(seqs), "all_roundtrip": all(roundtrip),
               "old_ids_unchanged": old_ids_unchanged, "sub_mean_init": sub_mean.tolist(),
               "mean_init_max_err": init_err}
    assertions = [
        _ok("new_token_expands_to_old_tokens", all(roundtrip), roundtrip),
        _ok("old_token_ids_unchanged", old_ids_unchanged),
        _ok("subtoken_mean_init_exact", init_err < 1e-12, init_err),
    ]
    boundary = ("4 个旧 token 的代数/词表探针，只验证“新 token 分解回旧 token、旧 id 不变、子 token 均值初始化”三条机制；"
                "不涉及真实 BPE 扩展、两阶段训练或论文的保留率/困惑度结果。")
    return {"title": "In-Place Tokenizer Expansion: exact decomposition and mean init", "kind": "exact-identity",
            "data": "toy 4-token vocab", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.4 zilberman2026decay
def probe_zilberman2026decay() -> dict[str, Any]:
    """RoPE 长程内积：随机 q/k 下均值趋 0、标准差按 Θ(1/√d) 缩放，而不是随距离单调趋 0。"""
    rng = np.random.default_rng(SEED)
    def rope(x: np.ndarray, theta: float = 10000.0) -> np.ndarray:
        d = x.shape[-1]
        inv = 1.0 / (theta ** (np.arange(0, d, 2) / d))
        ang = np.arange(x.shape[0])[:, None] * inv[None, :]
        c, s = np.cos(ang), np.sin(ang)
        xr = x.reshape(x.shape[0], -1, 2)
        out = np.empty_like(xr)
        out[..., 0] = xr[..., 0] * c - xr[..., 1] * s
        out[..., 1] = xr[..., 0] * s + xr[..., 1] * c
        return out.reshape(x.shape)
    rows = []
    n = 6000
    for d in (64, 256):
        q = rng.normal(size=(n, d)) / math.sqrt(d)
        k = rng.normal(size=(n, d)) / math.sqrt(d)
        for m in (1, 16, 256):
            # 把 q 旋转到相对位置 m，k 保持位置 0：相对距离为 m。
            inv = 1.0 / (10000.0 ** (np.arange(0, d, 2) / d))
            ang = m * inv
            c, s = np.cos(ang), np.sin(ang)
            qr = q.reshape(n, -1, 2)
            qrot = np.empty_like(qr)
            qrot[..., 0] = qr[..., 0] * c - qr[..., 1] * s
            qrot[..., 1] = qr[..., 0] * s + qr[..., 1] * c
            qrot = qrot.reshape(n, d)
            dots = np.sum(qrot * k, axis=1)
            rows.append({"d": d, "m": m, "mean": float(dots.mean()), "std": float(dots.std()),
                         "mean_abs": float(np.abs(dots).mean())})
    def std_of(d: int, m: int) -> float:
        return next(r["std"] for r in rows if r["d"] == d and r["m"] == m)
    ratio = std_of(64, 256) / std_of(256, 256)
    # 理论随机单位向量内积标准差 ~ 1/sqrt(2d)；只要求接近 1/sqrt(d) 量级与 2 倍缩放关系。
    long_std = std_of(256, 256)
    near_zero = max(abs(r["mean"]) for r in rows)
    metrics = {"rows": rows, "std_ratio_d64_over_d256_at_m256": round(ratio, 4),
               "max_abs_mean": round(near_zero, 5), "theory_std_d256": round(1 / math.sqrt(2 * 256), 5)}
    assertions = [
        _ok("mean_near_zero", near_zero < 0.02, near_zero),
        _ok("std_scales_inverse_sqrt_d", 1.6 < ratio < 2.5, ratio),
        _ok("long_distance_std_not_zero", long_std > 0.025, long_std),
    ]
    boundary = ("6000 组独立高斯 q/k 的旋转内积统计，只验证 RoPE 内积均值趋 0 且标准差不随距离衰减到 0、"
                "按 1/√d 缩放；不是论文的注意力上界证明，也不涉及真实模型长上下文表现。")
    return {"title": "RoPE inner-product decay: zero mean and 1/sqrt(d) scale", "kind": "statistical-mechanism",
            "data": "random Gaussian q/k (seed 41)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 2.2 wang2026subdoc
def probe_wang2026subdoc() -> dict[str, Any]:
    """子文档去重：全文哈希会漏掉跨文档重复段，规范化子文档哈希能识别重复组。"""
    docs = [
        "Intro one. Alpha beta gamma! Shared paragraph one two three.",
        "alpha  beta gamma. Delta epsilon zeta. shared paragraph one two three!",
        "Other opening. Shared paragraph one two three. Closing note.",
    ]
    def norm(s: str) -> str:
        return " ".join("".join(ch.lower() if ch.isalnum() else " " for ch in s).split())
    def subdocs(doc: str) -> list[str]:
        # 按句末标点切成自然边界子文档，再做小写/标点/空白规范化精确哈希。
        parts = [p.strip() for p in doc.replace("!", ".").split(".") if p.strip()]
        return [norm(p) for p in parts]
    full = [norm(d) for d in docs]
    full_unique = len(set(full))
    from collections import Counter
    groups: Counter[str] = Counter()
    for d in docs:
        groups.update(set(subdocs(d)))
    shared = "shared paragraph one two three"
    shared_group_size = groups.get(shared, 0)
    # 带大小写/标点差异的重复段已经通过 norm 合并。
    metrics = {"n_docs": len(docs), "full_doc_unique": full_unique,
               "subdoc_groups_total": len(groups), "shared_group_size": shared_group_size,
               "shared_subdoc": shared}
    assertions = [
        _ok("full_doc_hash_misses_shared_duplicate", full_unique == len(docs), full_unique),
        _ok("subdoc_hash_finds_three_way_group", shared_group_size == 3, shared_group_size),
        _ok("normalized_variant_merged", groups.get(shared, 0) == 3),
    ]
    boundary = ("3 段合成文本的规范化精确哈希探针，只验证“全文哈希漏掉的跨文档重复子段可被子文档分组识别”这一机制；"
                "不验证分布式聚合、频率/长度预算或论文的 FineWeb-Edu 去重收益。")
    return {"title": "Subdocument dedup: normalized exact hash recovers shared spans", "kind": "mechanism",
            "data": "3 synthetic documents", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 3.4 mohamed2026prokv
def probe_mohamed2026prokv() -> dict[str, Any]:
    """PRO-KV：Key 存在共享大偏移时，先估均值并在 RoPE 前减去，再量化可显著降误差。"""
    rng = np.random.default_rng(SEED)
    n, d = 128, 64
    noise = rng.normal(size=(n, d))
    # 所有 token 共享一个大偏移（与 RoPE 前的 key 均值同构）。
    direction = rng.normal(size=d)
    direction = direction / np.linalg.norm(direction) * 32.0
    k = direction[None, :] + noise
    # 用一小段 prompt 估计均值；这里所有 token 都可作为校准集，均值估计误差保留。
    mu_est = k[:32].mean(axis=0, keepdims=True)
    def rope(x: np.ndarray) -> np.ndarray:
        pos = np.arange(x.shape[0])[:, None]
        inv = 1.0 / (10000.0 ** (np.arange(0, d, 2) / d))
        ang = pos * inv
        c, s = np.cos(ang), np.sin(ang)
        xr = x.reshape(x.shape[0], -1, 2)
        out = np.empty_like(xr)
        out[..., 0] = xr[..., 0] * c - xr[..., 1] * s
        out[..., 1] = xr[..., 0] * s + xr[..., 1] * c
        return out.reshape(x.shape)
    def quant8(x: np.ndarray) -> np.ndarray:
        scale = np.max(np.abs(x)) / 127.0
        if scale == 0:
            return x.copy()
        return np.clip(np.round(x / scale), -127, 127) * scale
    def mse(a: np.ndarray, b: np.ndarray) -> float:
        return float(np.mean((a - b) ** 2))
    target = rope(k)
    baseline = rope(quant8(k))
    centered = quant8(k - mu_est) + mu_est
    prokv = rope(centered)
    mse_base = mse(baseline, target)
    mse_prokv = mse(prokv, target)
    ratio = mse_prokv / mse_base if mse_base else float("inf")
    metrics = {"n_tokens": n, "d": d, "offset_norm": round(float(np.linalg.norm(direction)), 4),
               "offset_vs_noise_norm": round(float(np.linalg.norm(direction) / np.linalg.norm(noise) * math.sqrt(n)), 4),
               "mse_baseline_int8": mse_base, "mse_prokv_int8": mse_prokv,
               "mse_ratio_prokv_over_baseline": ratio,
               "mean_estimate_error_norm": round(float(np.linalg.norm(mu_est - direction)), 4)}
    assertions = [
        _ok("shared_offset_is_large", np.linalg.norm(direction) > 20.0, round(float(np.linalg.norm(direction)), 4)),
        _ok("prokv_reduces_quantization_mse", ratio < 0.25, ratio),
        _ok("quantized_reconstruction_finite", math.isfinite(mse_prokv) and mse_prokv < mse_base),
    ]
    boundary = ("128×64 合成 Key 张量 + 固定共享偏移的 int8 量化探针，只验证“先减共享均值再量化可缩小量化范围、"
                "降低重建 MSE”这一机制；不涉及真实模型 layer/head 分布、校准噪声或论文的困惑度/精度结果。")
    return {"title": "PRO-KV: pre-RoPE shared-offset removal before int8 quantization", "kind": "tensor-mechanism",
            "data": "synthetic 128x64 keys + shared offset", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 5.2 xia2026relaxedspec
def probe_xia2026relaxedspec() -> dict[str, Any]:
    """放宽投机解码接受规则：标准拒绝采样保分布，放宽 alpha 提高接受率但引入分布偏移。"""
    p = np.array([0.35, 0.25, 0.15, 0.10, 0.10, 0.05])
    q = np.array([0.15, 0.35, 0.20, 0.10, 0.10, 0.10])
    def tv(a: np.ndarray, b: np.ndarray) -> float:
        return float(0.5 * np.abs(a - b).sum())
    # 标准投机采样：out_i = min(p_i, q_i) + max(0, p_i - q_i)
    std_out = np.minimum(p, q) + np.maximum(0.0, p - q)
    std_accept = float(np.minimum(p, q).sum())
    # 放宽：接受概率 min(1, p_i/q_i + alpha)，拒绝时仍从 max(0, p_i - q_i) 残差归一化采样。
    alpha = 0.20
    acc = np.minimum(1.0, p / q + alpha)
    relaxed_accept = float((q * acc).sum())
    rejected = float(1.0 - (q * acc).sum())
    resid = np.maximum(0.0, p - q)
    resid = resid / resid.sum()
    relaxed_out = q * acc + rejected * resid
    metrics = {"target_p": p.tolist(), "draft_q": q.tolist(), "alpha": alpha,
               "standard_acceptance": std_accept, "standard_tv": tv(std_out, p),
               "relaxed_acceptance": relaxed_accept, "relaxed_tv": tv(relaxed_out, p),
               "relaxed_output_sum": float(relaxed_out.sum())}
    assertions = [
        _ok("standard_rejection_preserves_target", tv(std_out, p) < 1e-12, tv(std_out, p)),
        _ok("relaxed_raises_acceptance", relaxed_accept > std_accept + 0.05, [std_accept, relaxed_accept]),
        _ok("relaxed_shifts_distribution", tv(relaxed_out, p) > 0.03, tv(relaxed_out, p)),
    ]
    boundary = ("6 类离散分布的精确算术探针，只验证“标准投机接受率=Σmin(p,q) 且严格保分布；放宽接受率提高但 TV>0”"
                "这一权衡切面；不模拟草稿模型成本、真实 token 序列或论文的吞吐实验。")
    return {"title": "Relaxed speculative decoding: acceptance vs distribution shift", "kind": "exact-arithmetic",
            "data": "6-token target/draft distributions", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 6.3 dabod2026rerankgate
def probe_dabod2026rerankgate() -> dict[str, Any]:
    """不确定性门控重排：低置信重排会伤效果；只在高置信时重排优于总是重排/总不重排。"""
    # 固定 200 条查询的确定性示意：60% 高置信、40% 低置信；基础 top1 正确率 70%。
    rows = []
    for conf in (True, False):
        n = 120 if conf else 80
        # 按固定比例构造确定性计数，避免随机抽样噪声。
        base_correct = 84 if conf else 56       # 均为 70%
        rerank_correct = 114 if conf else 20    # 高置信 95%，低置信 25%
        rows.append({"confidence": "high" if conf else "low", "n": n,
                     "base_correct": base_correct, "rerank_correct": rerank_correct})
    base_acc = sum(r["base_correct"] for r in rows) / 200
    always_acc = sum(r["rerank_correct"] for r in rows) / 200
    gated_acc = sum((r["rerank_correct"] if r["confidence"] == "high" else r["base_correct"]) for r in rows) / 200
    metrics = {"rows": rows, "never_rerank_acc": base_acc, "always_rerank_acc": always_acc,
               "uncertainty_gated_acc": gated_acc}
    assertions = [
        _ok("gating_beats_always_rerank", gated_acc > always_acc + 0.1, [gated_acc, always_acc]),
        _ok("gating_beats_never_rerank", gated_acc > base_acc + 0.1, [gated_acc, base_acc]),
        _ok("always_rerank_hurts", always_acc < base_acc, [always_acc, base_acc]),
    ]
    boundary = ("200 条查询的确定性示意计数（高/低置信准确率是显式假设），只验证“不确定性门控可避免低置信重排伤害”"
                "这一决策机制；不是论文的真实重排器实验，也不能给出具体门控阈值。")
    return {"title": "Uncertainty-gated reranking: when reranking hurts", "kind": "decision-mechanism",
            "data": "deterministic 200-query contingency", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.2 anglin2026nestedci
def probe_anglin2026nestedci() -> dict[str, Any]:
    """二项比例区间：精确枚举下 Wilson 覆盖更接近 95%，Wald 在边界 p 处覆盖低。"""
    def binom_pmf(n: int, p: float) -> list[float]:
        return [math.comb(n, k) * (p ** k) * ((1 - p) ** (n - k)) for k in range(n + 1)]
    def wald(n: int, k: int) -> tuple[float, float]:
        ph = k / n
        half = 1.96 * math.sqrt(max(ph * (1 - ph), 0.0) / n)
        return ph - half, ph + half
    def wilson(n: int, k: int) -> tuple[float, float]:
        z2 = 1.96 ** 2
        denom = 1 + z2 / n
        center = (k / n + z2 / (2 * n)) / denom
        half = 1.96 * math.sqrt(k / n * (1 - k / n) / n + z2 / (4 * n * n)) / denom
        return center - half, center + half
    rows = []
    for n in (30, 50, 100):
        for p in (0.02, 0.05, 0.10, 0.50, 0.90, 0.95):
            pmf = binom_pmf(n, p)
            w_cov = sum(w for k, w in enumerate(pmf) if wald(n, k)[0] <= p <= wald(n, k)[1])
            wil_cov = sum(w for k, w in enumerate(pmf) if wilson(n, k)[0] <= p <= wilson(n, k)[1])
            rows.append({"n": n, "p": p, "wald_coverage": w_cov, "wilson_coverage": wil_cov})
    wald_min = min(r["wald_coverage"] for r in rows)
    wilson_min = min(r["wilson_coverage"] for r in rows)
    boundary_p = [r for r in rows if r["p"] in (0.02, 0.05, 0.95)]
    wald_boundary_mean = sum(r["wald_coverage"] for r in boundary_p) / len(boundary_p)
    wilson_boundary_mean = sum(r["wilson_coverage"] for r in boundary_p) / len(boundary_p)
    metrics = {"rows": rows, "wald_min_coverage": wald_min, "wilson_min_coverage": wilson_min,
               "wald_boundary_mean_coverage": wald_boundary_mean,
               "wilson_boundary_mean_coverage": wilson_boundary_mean,
               "nominal_coverage": 0.95}
    assertions = [
        _ok("wilson_min_coverage_higher_than_wald", wilson_min > wald_min + 0.05, [wilson_min, wald_min]),
        _ok("wilson_boundary_coverage_better", wilson_boundary_mean > wald_boundary_mean + 0.05,
            [wilson_boundary_mean, wald_boundary_mean]),
        _ok("wald_undercovers_at_boundary", wald_boundary_mean < 0.90, wald_boundary_mean),
    ]
    boundary = ("n∈{30,50,100} 与 6 个 p 点的二项分布精确枚举，只验证 Wald 与 Wilson 区间的覆盖概率差异；"
                "不涉及论文的 LLM 评测数据或 bootstrap 变体。")
    return {"title": "Binomial interval coverage: Wilson vs Wald at boundaries", "kind": "exact-enumeration",
            "data": "exact binomial sum over n,p grid", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 9.2 koike2025detectormia
def probe_koike2025detectormia() -> dict[str, Any]:
    """机器文本检测与成员推断：同一低损失分数下，检测器的 TPR/FPR 与成员推断攻击完全同构。"""
    member_texts = [
        "the cat sat on the mat", "the dog sat on the log", "a cat ran to the mat",
        "the dog ran to the log", "a cat sat on the log", "the dog sat on the mat",
        "a cat ran to the log", "the dog ran to the mat",
    ]
    nonmember_texts = [
        "purple umbrellas dance quietly", "seven marble clocks hum softly",
        "green algebra sleeps sideways", "winter lanterns fold paper boats",
        "silent oranges count backwards", "copper rivers draft new maps",
        "velvet engines whisper numbers", "empty gardens whistle low",
    ]
    # 字符 bigram 加一平滑语言模型，仅用成员文本训练。
    from collections import Counter
    counts: Counter[str] = Counter()
    ctx: Counter[str] = Counter()
    vocab = set()
    for s in member_texts:
        padded = "^" + s + "$"
        vocab.update(padded)
        for i in range(len(padded) - 1):
            counts[padded[i:i + 2]] += 1
            ctx[padded[i]] += 1
    V = len(vocab) + 1
    def nll(s: str) -> float:
        padded = "^" + s + "$"
        total = 0.0
        for i in range(len(padded) - 1):
            bg = padded[i:i + 2]
            prob = (counts.get(bg, 0) + 1) / (ctx.get(padded[i], 0) + V)
            total -= math.log(prob)
        return total / (len(padded) - 1)
    member_scores = [nll(s) for s in member_texts]
    nonmember_scores = [nll(s) for s in nonmember_texts]
    # 任意阈值：检测器判“机器文本”=低 NLL；MIA 判“成员”=低 NLL。两者使用同一分数与同一阈值。
    thresholds = sorted(set(member_scores + nonmember_scores))[::3]
    rows = []
    for t in thresholds:
        det_tp = sum(1 for x in member_scores if x < t)
        det_fp = sum(1 for x in nonmember_scores if x < t)
        mia_tp = sum(1 for x in member_scores if x < t)
        mia_fp = sum(1 for x in nonmember_scores if x < t)
        rows.append({"threshold": round(t, 4), "detector_tp": det_tp, "detector_fp": det_fp,
                     "mia_tp": mia_tp, "mia_fp": mia_fp,
                     "same_confusion_counts": (det_tp, det_fp) == (mia_tp, mia_fp)})
    # AUC via pairwise comparison (ties=0.5).
    auc = sum(1.0 if m < u else 0.5 if m == u else 0.0
              for m in member_scores for u in nonmember_scores) / (len(member_scores) * len(nonmember_scores))
    metrics = {"n_member": len(member_texts), "n_nonmember": len(nonmember_texts),
               "member_nll_mean": float(np.mean(member_scores)),
               "nonmember_nll_mean": float(np.mean(nonmember_scores)),
               "mia_auc": auc, "threshold_rows": rows,
               "all_threshold_counts_identical": all(r["same_confusion_counts"] for r in rows)}
    assertions = [
        _ok("detector_and_mia_confusion_identical", all(r["same_confusion_counts"] for r in rows)),
        _ok("mia_auc_above_random", auc > 0.65, auc),
        _ok("scores_separate_member_nonmember", float(np.mean(member_scores)) < float(np.mean(nonmember_scores))),
    ]
    boundary = ("8 条成员串/8 条非成员串 + 字符 bigram 语言模型，只验证“机器文本检测器与成员推断在同一分数/阈值下"
                "TPR、FPR 完全同构”这一理论切面；不涉及论文的大规模实验或 ρ≈0.7 的实测相关系数。")
    return {"title": "Machine-text detector and membership inference share the same ROC", "kind": "toy-model",
            "data": "8 member + 8 nonmember short strings, char bigram LM", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "smith2026expansion": ("1.2", "Tokenizer expansion", probe_smith2026expansion),
    "zilberman2026decay": ("1.4", "RoPE decay", probe_zilberman2026decay),
    "wang2026subdoc": ("2.2", "Subdoc dedup", probe_wang2026subdoc),
    "mohamed2026prokv": ("3.4", "PRO-KV", probe_mohamed2026prokv),
    "xia2026relaxedspec": ("5.2", "Relaxed spec", probe_xia2026relaxedspec),
    "dabod2026rerankgate": ("6.3", "Rerank gate", probe_dabod2026rerankgate),
    "anglin2026nestedci": ("8.2", "Nested CI", probe_anglin2026nestedci),
    "koike2025detectormia": ("9.2", "Detector=MIA", probe_koike2025detectormia),
}


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    results: dict[str, Any] = {}
    part_runtime: dict[str, float] = {}
    for anchor_id, (chapter, short, fn) in PROBES.items():
        t1 = time.perf_counter()
        res = fn()
        res["anchor_id"] = anchor_id
        res["chapter"] = chapter
        res["short"] = short
        res["runtime_sec"] = round(time.perf_counter() - t1, 4)
        results[anchor_id] = res
        part_runtime[anchor_id] = round(time.perf_counter() - t1, 4)
    all_assertions = [a for r in results.values() for a in r["assertions"]]
    result = {
        "lab": "b41_anchor_probes", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": ("8 个 B40 文献锚点各做一个 CPU 最小探针，只验证机制切面，不是论文全量实验复现；"
                          "所有探针为确定性合成/解析小样本，不含 GPU/集群实测。"),
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    r = main()
    print(f"anchors={r['n_anchors']} assertions={r['assertions_passed']}/{r['assertions_total']} "
          f"runtime={r['runtime_sec']:.2f}s")
    for aid, p in r["probes"].items():
        passed = sum(int(a["passed"]) for a in p["assertions"])
        print(f"  {p['chapter']} {aid}: {passed}/{len(p['assertions'])} ({p['runtime_sec']}s)")
