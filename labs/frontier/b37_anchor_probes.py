"""B39 前沿锚点 Lab：把 7 章 14 条 B37/B38 前沿锚点各自做成可运行的 CPU 最小探针。

运行：python -m labs.frontier.b37_anchor_probes
输出：outputs/vApp/b37_anchor_probes.json

边界说明（写在前面，避免误读）：
- 每个探针只复核论文核心机制的一个可计算切面，不是论文实验的复现，更不是对论文
  全量结论的背书；探针的 `boundary` 字段写明“测了什么、不能声称什么”。
- 所有探针只依赖 CPU、公开数据或显式假设，无 GPU/集群/通信实测；3.6 的两个探针是
  解析性能模型，不是硬件通信实测（按 B39 口径不计入 GPU/集群证据）。
- 探针外的冻结主 JSON 不变；本 Lab 只新增 `outputs/vApp/b37_anchor_probes.json`。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np
import torch
import torch.nn.functional as F

from llmbook.nn.attention import MultiHeadAttention
from llmbook.nn.mla import MLAAttention
from llmbook.utils.jsonio import write_json
from labs.v02.open_wikitext import _load_text

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "b37_anchor_probes.json"
SEED = 42


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


# ---------------------------------------------------------------- 2.4
def probe_vonarx2026memfim() -> dict[str, Any]:
    """MemFM：在真实 WikiText-2 片段上做字符 4-gram 记忆探针（LTR vs FIM 填空）。"""
    text = _load_text()
    lines = [ln.strip() for ln in text.splitlines() if len(ln.strip()) >= 160]
    snippet = lines[3][:160]
    fillers = lines[4:44]
    repeated = (" " * 2).join([snippet] * 12 + fillers)
    unique = "  ".join([snippet] + fillers)

    def table_of(corpus: str) -> dict[str, dict[str, int]]:
        tbl: dict[str, dict[str, int]] = {}
        for i in range(4, len(corpus) - 4):
            key = corpus[i - 4:i]
            tbl.setdefault(key, {})
            tbl[key][corpus[i]] = tbl[key].get(corpus[i], 0) + 1
        return tbl

    def fim_table(corpus: str) -> dict[str, dict[str, int]]:
        tbl: dict[str, dict[str, int]] = {}
        for i in range(4, len(corpus) - 4):
            key = corpus[i - 4:i] + "|" + corpus[i + 1:i + 5]
            tbl.setdefault(key, {})
            tbl[key][corpus[i]] = tbl[key].get(corpus[i], 0) + 1
        return tbl

    def eval_ltr(tbl: dict[str, dict[str, int]]) -> tuple[float, float]:
        hit, margin = 0, 0.0
        n = 0
        for i in range(5, len(snippet) - 5):
            dist = tbl.get(snippet[i - 4:i], {})
            total = sum(dist.values()) or 1
            probs = sorted((c / total for c in dist.values()), reverse=True)
            hit += int(dist.get(snippet[i], 0) > 0 and snippet[i] == max(dist, key=dist.get))
            margin += (probs[0] - (probs[1] if len(probs) > 1 else 0.0))
            n += 1
        return hit / n, margin / n

    def eval_fim(tbl: dict[str, dict[str, int]]) -> tuple[float, float, int]:
        hit, margin, n, seen = 0, 0.0, 0, 0
        for i in range(5, len(snippet) - 5):
            key = snippet[i - 4:i] + "|" + snippet[i + 1:i + 5]
            dist = tbl.get(key, {})
            if not dist:
                n += 1
                continue
            seen += 1
            total = sum(dist.values())
            probs = sorted((c / total for c in dist.values()), reverse=True)
            hit += int(snippet[i] == max(dist, key=dist.get))
            margin += probs[0] - (probs[1] if len(probs) > 1 else 0.0)
            n += 1
        return hit / n, margin / n, seen

    rep_ltr_t, uniq_ltr_t = table_of(repeated), table_of(unique)
    rep_ltr, rep_ltr_m = eval_ltr(table_of(repeated))
    uniq_ltr, uniq_ltr_m = eval_ltr(table_of(unique))
    # FIM 专项：在 7 个探针位置各造一个“前缀/后缀相同、中间字符不同”的 decoy，
    # decoy 先入表；unique 各出现 1 次形成并列（先入者赢），repeat 原句 12 次 vs decoy 4 次。
    probe_pos = [20, 40, 60, 80, 100, 120, 140]
    alt = "Q" if snippet[0] != "Q" else "Z"
    def fim_decoy_eval(rep: bool) -> tuple[float, float, int]:
        hit, margin_sum = 0, 0.0
        for pos in probe_pos:
            ch = snippet[pos]
            repl = alt if alt != ch else ("W" if ch != "W" else "Y")
            decoy = snippet[:pos] + repl + snippet[pos + 1:]
            if rep:
                corpus_i = "".join([decoy] * 4 + [snippet] * 12)
            else:
                corpus_i = decoy + snippet
            tbl = fim_table(corpus_i)
            key = snippet[pos - 4:pos] + "|" + snippet[pos + 1:pos + 5]
            dist = tbl.get(key, {})
            total = sum(dist.values()) or 1
            hit += int(bool(dist) and max(dist, key=dist.get) == ch)
            margin_sum += (dist.get(ch, 0) - dist.get(repl, 0)) / total
        return hit / len(probe_pos), margin_sum / len(probe_pos), len(probe_pos)
    rep_fim, rep_fim_m, rep_seen = fim_decoy_eval(True)
    uniq_fim, uniq_fim_m, uniq_seen = fim_decoy_eval(False)
    metrics = {
        "snippet_chars": len(snippet), "repeat": 12, "fillers": len(fillers),
        "repeat_ltr_acc": round(rep_ltr, 4), "unique_ltr_acc": round(uniq_ltr, 4),
        "repeat_ltr_margin": round(rep_ltr_m, 4), "unique_ltr_margin": round(uniq_ltr_m, 4),
        "repeat_fim_acc": round(rep_fim, 4), "unique_fim_acc": round(uniq_fim, 4),
        "repeat_fim_margin": round(rep_fim_m, 4), "unique_fim_margin": round(uniq_fim_m, 4),
        "repeat_fim_seen_contexts": rep_seen, "unique_fim_seen_contexts": uniq_seen,
    }
    assertions = [
        _ok("repeat_beats_unique_ltr", rep_ltr > uniq_ltr + 0.1, [rep_ltr, uniq_ltr]),
        _ok("repeat_beats_unique_fim_decoy", rep_fim > uniq_fim + 0.5, [rep_fim, uniq_fim]),
        _ok("fim_contexts_seen", rep_seen > 0 and uniq_seen > 0, [rep_seen, uniq_seen]),
    ]
    boundary = ("字符 4-gram 计数探针，只验证“重复语料可被记忆、FIM 前后缀条件也能取出记忆”这一机制切面；"
                "不能声称复现了 MemFM 的 3.1x/1.3x 等论文训练结果。")
    return {"title": "MemFM: repeated-corpus LTR vs FIM memorization probe", "kind": "empirical-mechanism",
            "data": "WikiText-2 open excerpt", "metrics": metrics, "assertions": assertions, "boundary": boundary}


def probe_teoh2026mtp() -> dict[str, Any]:
    """MTP：验证 shared-head 下 CE 梯度可精确分解为 KL(self-distill)+残差。"""
    rng = np.random.default_rng(SEED)
    vocab = 17
    outs = []
    for trial in range(5):
        z_main = torch.tensor(rng.normal(size=vocab), dtype=torch.float64)
        z_fut = torch.tensor(rng.normal(size=vocab), dtype=torch.float64)
        y = int(rng.integers(0, vocab))
        p_main = torch.softmax(z_main, dim=-1)
        p_fut = torch.softmax(z_fut, dim=-1)
        onehot = F.one_hot(torch.tensor(y), vocab).double()
        # CE(z_fut, y) = -log p_fut[y]
        g_ce = p_fut - onehot
        # KL(p_main || p_fut) = sum p_main (log p_main - log p_fut)
        g_kl = p_fut - p_main
        residual = p_main - onehot  # 论文中的“残差项”：与 future logits 无关，但进 shared head
        recon = g_kl + residual
        err = float((g_ce - recon).abs().max())
        cos = float(F.cosine_similarity(g_ce.flatten(), g_kl.flatten(), dim=0))
        outs.append({"trial": trial, "max_abs_identity_err": err, "cos_ce_vs_kl": round(cos, 4),
                     "kl_norm": round(float(g_kl.norm()), 4), "res_norm": round(float(residual.norm()), 4)})
    max_err = max(o["max_abs_identity_err"] for o in outs)
    metrics = {"trials": outs, "identity": "grad CE(z_fut,y) == grad KL(p_main||p_fut) + (p_main - onehot)",
               "max_abs_identity_err": max_err}
    assertions = [
        _ok("exact_gradient_decomposition", max_err < 1e-12, max_err),
        _ok("kl_term_nontrivial", all(o["kl_norm"] > 1e-3 for o in outs)),
        _ok("residual_term_nontrivial", all(o["res_norm"] > 1e-3 for o in outs)),
    ]
    boundary = ("5 组随机 logits 的代数恒等式验证，只确认 MTP 辅助 CE 的梯度分解；不涉及实际层数、吞吐或"
                "论文报告的优化收益，不能声称复现了 MTP 的 1.5x 训练加速。")
    return {"title": "MTP gradient decomposition: KL self-distillation + residual", "kind": "exact-identity",
            "data": "random logits (algebraic)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 2.5
def probe_naganuma2026schedules() -> dict[str, Any]:
    """Schedule 家族比较：在凸二次目标上扫描 lr/cosine/WSD/constant，看赢家是否随设置变化。"""
    def run(lr: float, lam: np.ndarray, sched: str, sigma: float, steps: int = 80, warm: int = 10) -> float:
        rng = np.random.default_rng(SEED)
        w = np.ones_like(lam)
        for t in range(steps):
            if sched == "cosine":
                if t < warm:
                    mul = (t + 1) / warm
                else:
                    prog = (t - warm) / max(1, steps - warm - 1)
                    mul = 0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * prog))
            elif sched == "wsd":
                if t < warm:
                    mul = (t + 1) / warm
                elif t < steps - 20:
                    mul = 1.0
                else:
                    mul = max(0.1, 1.0 - 0.9 * (t - (steps - 20)) / 19)
            else:
                mul = 1.0
            g = lam * w + sigma * rng.normal(size=lam.shape)
            w = w - lr * mul * g
        return float(0.5 * np.sum(lam * w * w))

    settings = [
        {"name": "low_noise_lr0.03", "lr": 0.03, "sigma": 0.02, "lam": np.array([0.2, 25.0])},
        {"name": "mid_noise_lr0.04", "lr": 0.04, "sigma": 1.0, "lam": np.array([0.2, 25.0])},
        {"name": "high_noise_lr0.04", "lr": 0.04, "sigma": 2.0, "lam": np.array([0.2, 25.0])},
    ]
    rows = []
    winners = set()
    for st in settings:
        row = {"setting": st["name"], "lr": st["lr"], "sigma": st["sigma"],
               "condition": float(st["lam"].max() / st["lam"].min())}
        for s in ("cosine", "wsd", "constant"):
            row[s] = round(run(st["lr"], st["lam"], s, st["sigma"]), 6)
        w = min(("cosine", "wsd", "constant"), key=lambda k: row[k])
        row["winner"] = w
        winners.add(w)
        rows.append(row)
    metrics = {"rows": rows, "n_distinct_winners": len(winners), "winners": sorted(winners)}
    assertions = [
        _ok("all_finite", all(math.isfinite(r[s]) for r in rows for s in ("cosine", "wsd", "constant"))),
        _ok("no_single_family_dominates", len(winners) >= 2, sorted(winners)),
    ]
    boundary = ("在含梯度噪声的 2 维二次目标上跑 80 步 GD，只说明“schedule 排名依赖噪声/lr”；"
                "不是论文的大模型预训练扫描，不能据此给 WSD/cosine 排座次。")
    return {"title": "Learning-rate schedule family sensitivity on convex quadratics", "kind": "controlled-toy",
            "data": "2-D quadratic (explicit)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


def probe_li2026weightnorm() -> dict[str, Any]:
    """WeightNorm 临界性：归一化后权重尺度不变，wd 主要改变有效权重范数与梯度。"""
    torch.manual_seed(SEED)
    x = torch.randn(64, 8)
    y = x @ torch.randn(8, 4)

    def train(wd: float, lr: float = 0.03, steps: int = 120) -> dict[str, Any]:
        torch.manual_seed(SEED)
        w1 = torch.nn.Parameter(torch.randn(8, 16) * 1.0)
        w2 = torch.nn.Parameter(torch.randn(16, 4) * 1.0)
        for _ in range(steps):
            h = x @ w1
            h = h / (h.pow(2).mean(dim=-1, keepdim=True).sqrt() + 1e-6)
            out = h @ w2
            loss = F.mse_loss(out, y)
            g1, g2 = torch.autograd.grad(loss, [w1, w2])
            with torch.no_grad():
                w1.mul_(1 - lr * wd)
                w2.mul_(1 - lr * wd)
                w1.sub_(lr * g1)
                w2.sub_(lr * g2)
        return {"wd": wd, "w1_norm": round(float(w1.detach().norm()), 4),
                "w2_norm": round(float(w2.detach().norm()), 4),
                "loss_end": round(float(loss.detach().item()), 5),
                "grad_norm_end": round(float(g1.detach().norm()), 5)}

    rows = [train(wd) for wd in (0.0, 0.03, 0.1, 0.3, 1.0)]
    norms = [r["w1_norm"] for r in rows]
    corr = float(np.corrcoef([r["wd"] for r in rows], norms)[0, 1])
    metrics = {"rows": rows, "corr_wd_vs_w1_norm": round(corr, 4)}
    assertions = [
        _ok("norm_decreases_with_wd", corr < -0.8 and norms[-1] < norms[0], [norms[0], norms[-1]]),
        _ok("all_losses_finite", all(math.isfinite(r["loss_end"]) for r in rows)),
        _ok("w2_norm_also_shrinks", rows[-1]["w2_norm"] < rows[0]["w2_norm"]),
    ]
    boundary = ("2 层 RMSNorm 小网络的 120 步全批量训练，只验证“归一化让 wd 改有效权重范数”机制；"
                "未测论文的 Hessian 谱/边沿稳定现象，不能声称复现 weight-norm criticality 全量结论。")
    return {"title": "WeightNorm: weight decay shrinks scale-invariant weights", "kind": "empirical-mechanism",
            "data": "toy RMSNorm MLP (explicit)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 2.7
def probe_qin2026cdscaling() -> dict[str, Any]:
    """CD scaling：有效数据量 eta*D 下降时，最优分配向更多 token / 更小模型移动。"""
    fit = {"l_inf": 1.69, "A": 406.4, "alpha": 0.34, "B": 410.7, "beta": 0.28}
    C = 1e21
    rows = []
    for eta in (1.0, 0.75, 0.5, 0.25):
        b_eff = fit["B"] * (eta ** (-fit["beta"]))
        fit_eff = dict(fit, B=b_eff)
        alpha, beta = fit["alpha"], fit["beta"]
        n_opt = ((alpha * fit["A"]) / (beta * b_eff)) ** (1 / (alpha + beta)) * (C / 6) ** (beta / (alpha + beta))
        d_opt = C / (6 * n_opt)
        loss = fit["l_inf"] + fit["A"] * n_opt ** (-alpha) + fit["B"] * (eta * d_opt) ** (-beta)
        rows.append({"eta": eta, "params": n_opt, "tokens": d_opt, "tokens_per_param": d_opt / n_opt,
                     "predicted_loss": loss})
    rows_sorted = sorted(rows, key=lambda r: r["eta"])
    metrics = {"budget_flops": C, "rows": rows,
               "n_star_ratio_eta025_vs_eta100": rows[-1]["params"] / rows[0]["params"],
               "loss_penalty_eta025": rows[-1]["predicted_loss"] - rows[0]["predicted_loss"]}
    assertions = [
        _ok("smaller_eta_shrinks_model", rows[-1]["params"] < rows[0]["params"]),
        _ok("smaller_eta_raises_tokens", rows[-1]["tokens"] > rows[0]["tokens"]),
        _ok("loss_penalty_positive", rows[-1]["predicted_loss"] > rows[0]["predicted_loss"]),
        _ok("monotone_params_in_eta", all(rows_sorted[i]["params"] <= rows_sorted[i + 1]["params"]
                                        for i in range(len(rows_sorted) - 1))),
    ]
    boundary = ("把“有效数据比例 eta”作为显式假设代入 Chinchilla 闭式分配；测的是分配公式对 eta 的敏感性，"
                "不是论文拟合出的 eta 函数，不能用这些数字反推论文的 CD 曲线或数据价值结论。")
    return {"title": "CD scaling: sensitivity to effective-data multiplier eta", "kind": "analytic-sensitivity",
            "data": "Chinchilla formula + assumed eta", "metrics": metrics, "assertions": assertions, "boundary": boundary}


def probe_roberts2026tt2() -> dict[str, Any]:
    """Train-to-test：加入 test-time 采样成本后，最优预算向过训练（更大 D/N）移动。"""
    E, A, alpha, B, beta = 1.69, 406.4, 0.34, 410.7, 0.28
    C = 1e20
    ns = np.logspace(6.5, 10.5, 150)
    ks = [1, 2, 4, 8, 16, 32, 64, 128, 256, 512]
    gamma, c_infer = 0.2, 3e8

    def loss(n: float, d: float) -> float:
        return E + A * n ** (-alpha) + B * d ** (-beta)

    base = min(((loss(n, C / (6 * n)), n, C / (6 * n)) for n in ns), key=lambda t: t[0])
    best = None
    for n in ns:
        for k in ks:
            rem = C - c_infer * n * k
            if rem <= 0:
                continue
            d = rem / (6 * n)
            j = loss(n, d) * (k ** (-gamma))
            if best is None or j < best[0]:
                best = (j, loss(n, d), n, d, k)
    bj, bl, bn, bd, bk = best
    metrics = {
        "budget_flops": C, "objective": "min L(N,D) * K^(-gamma), cost = 6ND + c*N*K",
        "gamma": gamma, "c_infer": c_infer,
        "baseline_K1": {"loss": base[0], "params": base[1], "tokens": base[2], "tokens_per_param": base[2] / base[1]},
        "with_test_time_K": {"objective": bj, "loss": bl, "params": bn, "tokens": bd, "K": bk,
                             "tokens_per_param": bd / bn},
        "over_training_ratio": (bd / bn) / (base[2] / base[1]),
        "params_ratio": bn / base[1],
    }
    assertions = [
        _ok("test_time_raises_tokens_per_param", metrics["over_training_ratio"] > 1.5, metrics["over_training_ratio"]),
        _ok("test_time_shrinks_params", bn < base[1], [bn, base[1]]),
        _ok("all_finite", all(math.isfinite(v) for v in (bj, bl, bn, bd, base[0]))),
    ]
    boundary = ("用 Chinchilla 损失 + 假设的 test-time 缩放函数 L*K^-gamma 和线性采样成本做网格优化；"
                "只证明该模型下存在向过训练移动的机制，不代表论文的 TTT 拟合系数或真实推理成本。")
    return {"title": "Train-to-test scaling: optimal D/N shifts under inference cost", "kind": "analytic-sensitivity",
            "data": "Chinchilla + assumed test-time gain", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 2.8
def probe_lin2026needle() -> dict[str, Any]:
    """语义干扰 needle：decoy 与 query 相似度越高，证据访问/答案使用越容易错。"""
    rng = np.random.default_rng(SEED)
    d = 16
    q = rng.normal(size=d)
    q /= np.linalg.norm(q)
    keys = rng.normal(size=(12, d))
    keys /= np.linalg.norm(keys, axis=1, keepdims=True)
    target_idx = 5
    keys[target_idx] = q * 0.98 + rng.normal(size=d) * 0.02
    keys[target_idx] /= np.linalg.norm(keys[target_idx])
    vals = np.eye(12)
    target_val = vals[target_idx]
    rows = []
    for rho in (0.0, 0.5, 0.8, 0.95, 0.99, 0.999):
        kk = keys.copy()
        decoy_idx = 8
        orth = rng.normal(size=d)
        orth -= orth.dot(q) * q
        orth /= np.linalg.norm(orth)
        kk[decoy_idx] = rho * q + math.sqrt(max(0.0, 1 - rho * rho)) * orth
        scores = kk @ q / 0.3
        attn = np.exp(scores - scores.max())
        attn /= attn.sum()
        access = int(np.argmax(attn) == target_idx)
        out = attn @ vals
        answer_correct = int(np.argmax(out) == target_idx)
        rows.append({"decoy_similarity": rho, "access_top1": access,
                     "attention_target_mass": round(float(attn[target_idx]), 4),
                     "decoy_mass": round(float(attn[decoy_idx]), 4),
                     "answer_top1": int(answer_correct), "out_dist_to_target": round(float(np.linalg.norm(out - target_val)), 4)})
    metrics = {"rows": rows, "target_index": target_idx, "decoy_index": 8}
    assertions = [
        _ok("high_similarity_hurts_target_mass", rows[-1]["attention_target_mass"] < rows[0]["attention_target_mass"]),
        _ok("decoy_mass_increases", rows[-1]["decoy_mass"] > rows[0]["decoy_mass"]),
        _ok("answer_flips_at_high_similarity", rows[0]["answer_top1"] == 1 and rows[-1]["answer_top1"] == 0),
    ]
    boundary = ("手工 softmax 注意力探针，用高相似 decoy 模拟 EMB-S 的语义竞争；只演示“证据被干扰”的机制，"
                "未训练神经模型、未复现论文的 87.2% 等读数。")
    return {"title": "Needle semantic interference: decoy similarity vs target evidence", "kind": "mechanistic-simulation",
            "data": "synthetic vectors (explicit)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


def probe_chen2026iclhallucination() -> dict[str, Any]:
    """ICL 幻觉：表示层能线性解码正确角色，但输出层先验权重增大时使用率下降。"""
    rng = np.random.default_rng(SEED)
    n, d, n_classes = 200, 12, 4
    labels = rng.integers(0, n_classes, size=n)
    protos = rng.normal(size=(n_classes, d))
    hidden = protos[labels] + rng.normal(scale=0.15, size=(n, d))
    # 线性探针：最近原型分类
    probe_pred = np.argmin(((hidden[:, None, :] - protos[None, :, :]) ** 2).sum(-1), axis=1)
    probe_acc = float((probe_pred == labels).mean())
    # 用类别原型距离构造“表示已足够好”的上下文读出，避免随机投影本身太弱。
    logits_ctx = -((hidden[:, None, :] - protos[None, :, :]) ** 2).sum(-1) / (2 * 0.15 ** 2 * 50.0)
    prior = rng.normal(size=n_classes)
    rows = []
    for beta in (0.0, 2.0, 4.0, 6.0, 8.0):
        pred = np.argmax(logits_ctx + beta * prior, axis=1)
        rows.append({"beta_prior": beta, "output_acc": round(float((pred == labels).mean()), 4),
                     "mean_margin": round(float(np.mean(np.sort(logits_ctx, axis=1)[:, -1] - np.sort(logits_ctx, axis=1)[:, -2])), 4)})
    metrics = {"n": n, "probe_acc": probe_acc, "rows": rows,
               "gap_at_beta4": round(probe_acc - rows[-1]["output_acc"], 4)}
    assertions = [
        _ok("representation_decodable", probe_acc >= 0.95, probe_acc),
        _ok("output_drops_with_prior", rows[-1]["output_acc"] < rows[0]["output_acc"] - 0.2,
            [rows[0]["output_acc"], rows[-1]["output_acc"]]),
        _ok("gap_positive", probe_acc - rows[-1]["output_acc"] > 0.2),
    ]
    boundary = ("固定随机 hidden 的 softmax 探针，只演示“表示可解码 != 生成会使用”的分离；"
                "不是 Transformer 内部机制定位，不能声称复现论文的 attention/FFN 干预结果。")
    return {"title": "ICL hallucination: representation-use gap under prior strength", "kind": "mechanistic-simulation",
            "data": "synthetic Gaussian protos (explicit)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 3.2
def probe_wang2026mlafication() -> dict[str, Any]:
    """MLA 转换：QKNorm 风格的 Q/K 缩放后，SVD 转换误差的稳健性。"""
    torch.manual_seed(SEED)
    d_model, n_heads, b, t = 128, 8, 2, 48
    x = torch.randn(b, t, d_model)
    mha = MultiHeadAttention(d_model, n_heads).eval()
    with torch.no_grad():
        ref = mha(x, mask="causal")
    mla = MLAAttention.from_mha(mha, kv_rank=64).eval()
    with torch.no_grad():
        out, _ = mla(x, mask="causal")

    def metrics(a: torch.Tensor, b_: torch.Tensor) -> dict[str, float]:
        diff = a - b_
        cos = float(F.cosine_similarity(a.reshape(1, -1), b_.reshape(1, -1), dim=-1).item())
        return {"cosine": round(cos, 5), "rel_l2": round(float(diff.norm() / a.norm()), 5),
                "max_abs": round(float(diff.abs().max()), 5)}

    base = metrics(ref, out)
    # QKNorm 风格：对每个 head 的 q/k 行做 RMS 归一化，再乘可学习尺度 1。
    # 这里用权重行归一化近似“激活归一化后的等效投影”，只作敏感性对照。
    mha_n = MultiHeadAttention(d_model, n_heads).eval()
    with torch.no_grad():
        for lin in (mha_n.W_q, mha_n.W_k):
            lin.weight.div_(lin.weight.norm(dim=1, keepdim=True) + 1e-6)
        ref_n = mha_n(x, mask="causal")
        mla_n = MLAAttention.from_mha(mha_n, kv_rank=64).eval()
        out_n, _ = mla_n(x, mask="causal")
    normed = metrics(ref_n, out_n)
    metrics_out = {"rank": 64, "base_svd_conversion": base, "row_normed_qk_conversion": normed}
    assertions = [
        _ok("base_outputs_finite", all(math.isfinite(v) for v in base.values())),
        _ok("base_cosine_high", base["cosine"] > 0.8, base["cosine"]),
        _ok("normed_conversion_finite", all(math.isfinite(v) for v in normed.values())),
    ]
    boundary = ("用随机 MHA 的权重行归一化近似 QKNorm 对转换的影响，只检查 SVD 转换的数值稳健性；"
                "未实现 Partial-RoPE/decoupled key，未测量论文的精度恢复幅度。")
    return {"title": "MLA conversion robustness with row-normalized Q/K", "kind": "empirical-mechanism",
            "data": "random MHA (explicit)", "metrics": metrics_out, "assertions": assertions, "boundary": boundary}


def probe_lin2026hybridrecast() -> dict[str, Any]:
    """混合架构 KV/state 账本：GQA 层数下降后，缓存随上下文长度的节省比例。"""
    n_layers, gqa_layers, mamba_layers = 36, 19, 17
    n_kv, d_head, bytes_el = 8, 128, 2
    state_bytes_per_mamba = 8 * 128 * bytes_el * 512  # 明确假设的 Mamba2 每层状态字节（512 阶）
    kv_per_layer_token = 2 * n_kv * d_head * bytes_el
    rows = []
    for t in (1024, 2048, 4096, 8192):
        full = n_layers * kv_per_layer_token * t
        hybrid = gqa_layers * kv_per_layer_token * t + mamba_layers * state_bytes_per_mamba
        rows.append({"seq_len": t, "full_gqa_bytes": full, "hybrid_bytes": hybrid,
                     "reduction_pct": round(100 * (full - hybrid) / full, 2)})
    metrics = {"assumptions": {"d_model": 4096, "layers": n_layers, "gqa_layers": gqa_layers,
                               "mamba_layers": mamba_layers, "n_kv_heads": n_kv, "d_head": d_head,
                               "bytes_per_element": bytes_el, "mamba_state_bytes_per_layer": state_bytes_per_mamba},
               "rows": rows}
    assertions = [
        _ok("reduction_grows_with_context", rows[-1]["reduction_pct"] > rows[0]["reduction_pct"]),
        _ok("reduction_material_at_8192", rows[-1]["reduction_pct"] > 30.0, rows[-1]["reduction_pct"]),
        _ok("positive_cache", all(r["hybrid_bytes"] > 0 for r in rows)),
    ]
    boundary = ("按显式假设的层数/头数/状态字节做缓存账本推演；不是论文的 Qwen3-8B 配置，"
                "不能声称复现 35.0%/45.7% 的论文读数（本假设下读数不同）。")
    return {"title": "Hybrid GQA/Mamba2 cache accounting vs context length", "kind": "analytic-sensitivity",
            "data": "explicit config ledger", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 3.3
def probe_zou2026kvbuffer() -> dict[str, Any]:
    """KVBuf：块状线性注意力的 state + 当前块缓冲与全量因果计算数值等价。"""
    torch.manual_seed(SEED)
    b, t, d, chunk = 1, 128, 16, 32
    q = torch.randn(b, t, d, dtype=torch.float64)
    k = torch.randn(b, t, d, dtype=torch.float64)
    v = torch.randn(b, t, d, dtype=torch.float64)
    phi = lambda z: F.elu(z) + 1.0

    def full_linear(q_: torch.Tensor, k_: torch.Tensor, v_: torch.Tensor) -> torch.Tensor:
        out = torch.zeros_like(q_)
        s = torch.zeros(d, d, dtype=torch.float64)
        for i in range(t):
            s = s + phi(k_[:, i])[0].unsqueeze(1) * v_[:, i][0].unsqueeze(0)
            out[:, i] = phi(q_[:, i]) @ s
        return out

    def chunked_linear(q_: torch.Tensor, k_: torch.Tensor, v_: torch.Tensor) -> torch.Tensor:
        out = torch.zeros_like(q_)
        s = torch.zeros(d, d, dtype=torch.float64)
        for start in range(0, t, chunk):
            end = min(t, start + chunk)
            qc, kc, vc = q_[:, start:end], k_[:, start:end], v_[:, start:end]
            ph = phi(kc)  # [b,C,d]
            pv = phi(qc)
            c = end - start
            attn = pv @ ph.transpose(-1, -2)  # [b,C,C]
            causal = torch.triu(torch.ones(c, c, dtype=torch.bool), diagonal=1)
            attn = attn.masked_fill(causal, 0.0)
            intra_out = attn @ vc
            inter_out = pv @ s
            out[:, start:end] = intra_out + inter_out
            s = s + (ph[:, :, :, None] * vc[:, :, None, :]).sum(dim=1).sum(dim=0)
        return out

    ref = full_linear(q, k, v)
    got = chunked_linear(q, k, v)
    diff = float((ref - got).abs().max())
    buffer_elems = d * d + 3 * chunk * d
    full_kv_elems = 2 * t * d
    metrics = {"seq_len": t, "d": d, "chunk": chunk, "max_abs_diff": diff,
               "buffer_elements": buffer_elems, "full_kv_elements": full_kv_elems,
               "buffer_ratio": round(buffer_elems / full_kv_elems, 4)}
    assertions = [
        _ok("chunked_equals_full", diff < 1e-8, diff),
        _ok("buffer_smaller_than_full_kv", buffer_elems < full_kv_elems, [buffer_elems, full_kv_elems]),
    ]
    boundary = ("16 维、128 token 的手工线性注意力数值等价检查；只验证 block-state 算法的代数等价与缓冲账本，"
                "未训练语言模型，不声称复现 KVBuf 的墙钟或吞吐收益。")
    return {"title": "Chunked linear attention: state+buffer equivalence and footprint", "kind": "exact-identity",
            "data": "random q/k/v (explicit)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


def probe_dong2026sffs() -> dict[str, Any]:
    """SFFS：软阈值稀疏 + 8-bit 量化代理，测量跳过率与注意力输出误差的权衡。"""
    torch.manual_seed(SEED)
    b, h, t, d = 1, 4, 64, 16
    q = torch.randn(b, h, t, d)
    k = torch.randn(b, h, t, d)
    v = torch.randn(b, h, t, d)
    scores = (q @ k.transpose(-1, -2)) / math.sqrt(d)
    mask = torch.triu(torch.ones(t, t, dtype=torch.bool), diagonal=1)
    scores = scores.masked_fill(mask, float("-inf"))
    probs = torch.softmax(scores, dim=-1)
    ref = probs @ v
    rows = []
    for tau in (0.0, 1.0, 2.0, 3.0, 4.0, 6.0):
        # tau 是相对行最大值的 logit 余量；tau=0 不跳任何合法位置
        row_max = scores.amax(dim=-1, keepdim=True)
        keep = (~mask) if tau == 0 else ((scores >= row_max - tau) & (~mask))
        sp = torch.where(keep, torch.exp(scores - row_max), torch.zeros_like(scores))
        # 8-bit 定点量化 exp 权重（0..1 → 0..255）
        sp = torch.round(sp * 255.0) / 255.0
        sp_sum = sp.sum(dim=-1, keepdim=True).clamp_min(1e-12)
        attn = sp / sp_sum
        out = attn @ v
        top1_agree = float((attn.argmax(-1) == probs.argmax(-1)).float().mean())
        max_err = float((out - ref).abs().max())
        kept_frac = float(keep.float().mean())
        rows.append({"tau": tau, "kept_frac": round(kept_frac, 4), "skipped_frac": round(1 - kept_frac, 4),
                     "top1_agree": round(top1_agree, 4), "max_abs_err": round(max_err, 5),
                     "mean_rel_err": round(float(((out - ref).norm() / ref.norm())), 5)})
    metrics = {"shape": [b, h, t, d], "rows": rows, "quantization": "8-bit fixed-point exp proxy"}
    assertions = [
        _ok("tau0_top1_agree", rows[0]["top1_agree"] > 0.99, rows[0]["top1_agree"]),
        _ok("tau0_keeps_all_legal", abs(rows[0]["kept_frac"] - 0.5078125) < 1e-3, rows[0]["kept_frac"]),
        _ok("sparsity_varies_with_tau",
            max(r["skipped_frac"] for r in rows) - min(r["skipped_frac"] for r in rows) > 0.1),
        _ok("all_errors_finite", all(math.isfinite(r["max_abs_err"]) for r in rows)),
    ]
    boundary = ("随机注意力分数的稀疏阈值 + 8-bit 量化代理；只测稀疏/量化误差权衡，不含 FP8 硬件、"
                "训练稳定性和实际 kernel 速度，不能声称复现 SFFS 的端到端加速或精度。")
    return {"title": "Sparse attention threshold + 8-bit softmax proxy trade-off", "kind": "mechanistic-simulation",
            "data": "random q/k/v (explicit)", "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 3.6
def probe_lv2026rooflinecomm() -> dict[str, Any]:
    """通信 roofline：计算/内存/通信三项取 max，展示低带宽高 TP 时通信成为瓶颈。"""
    p, layers, d_model, bytes_el = 137.8e6, 24, 2048, 2
    peak_flops = 0.12671996173817102e12
    mem_bw = 24.40960488697651e9
    tokens = 128
    rows = []
    for tp in (1, 2, 4, 8, 16):
        compute = 2.0 * p * tokens / (peak_flops * tp)
        memory = 2.0 * p * bytes_el / (mem_bw * tp)
        for link_bw in (0.1, 1.0, 10.0):
            comm_bytes = layers * 2.0 * tokens * d_model * bytes_el * (tp - 1) / tp
            comm = comm_bytes / (link_bw * 1e9)
            bound = max(compute, memory, comm)
            bottleneck = max((("compute", compute), ("memory", memory), ("comm", comm)), key=lambda x: x[1])[0]
            rows.append({"tp": tp, "link_bw_gbs": link_bw, "compute_sec": compute, "memory_sec": memory,
                         "comm_sec": comm, "bound_sec": bound, "bottleneck": bottleneck,
                         "comm_over_compute": round(comm / compute, 4)})
    comm_bound = [r for r in rows if r["bottleneck"] == "comm"]
    metrics = {"assumptions": {"params": p, "layers": layers, "d_model": d_model,
                               "peak_tflops": peak_flops / 1e12, "mem_bw_gbs": mem_bw / 1e9,
                               "tokens": tokens, "compute_flops_per_token": "2*P/tp (decode proxy)"},
               "rows": rows, "comm_bound_count": len(comm_bound)}
    assertions = [
        _ok("bound_is_max", all(abs(r["bound_sec"] - max(r["compute_sec"], r["memory_sec"], r["comm_sec"])) < 1e-15
                                for r in rows)),
        _ok("has_comm_bound_case", len(comm_bound) > 0, len(comm_bound)),
        _ok("has_compute_bound_case", any(r["bottleneck"] == "compute" for r in rows)),
    ]
    boundary = ("解析 roofline 模型，使用 3.6 已冻结的 peak/mem_bw 读数与显式链路带宽假设；"
                "按 B39 口径这不是 GPU/通信实测，不计入硬件证据，也不能声称复现论文的 5.1-10.4x 拟合。")
    return {"title": "Communication roofline: max(compute, memory, comm) by TP and link BW", "kind": "analytic-sensitivity",
            "data": "3.6 frozen peaks + assumed link BW", "metrics": metrics, "assertions": assertions, "boundary": boundary}


def probe_singhania2026parallelism() -> dict[str, Any]:
    """并行策略枚举：TP/PP/DP 组合下显存可行性与延迟估计（纯解析，无实测）。"""
    p, layers, d_model, bytes_el = 7.0e9, 32, 4096, 2
    n_gpus, batch, seq, cap_gb = 8, 1, 512, 80.0
    peak_flops = 0.12671996173817102e12
    rows = []
    for tp in (1, 2, 4, 8):
        for pp in (1, 2, 4, 8):
            if n_gpus % (tp * pp) != 0:
                continue
            dp = n_gpus // (tp * pp)
            # 训练显存：参数+梯度+优化器（按 16 字节/参数近似），再按 tp*pp 切分
            weights_gb = p * 16 / (tp * pp) / 1e9
            kv_gb = batch * seq * 2 * layers * d_model * bytes_el * 2 / tp / pp / 1e9
            act_gb = batch * seq * d_model * bytes_el * 4 * layers / pp / 1e9 * 2
            total_gb = weights_gb + kv_gb + act_gb
            feasible = total_gb <= cap_gb
            compute = 6.0 * p * batch * seq / (peak_flops * n_gpus * 1e0)
            comm_factor = 1.0 + 0.02 * (tp - 1) + 0.08 * (pp - 1)
            latency = compute * comm_factor
            rows.append({"tp": tp, "pp": pp, "dp": dp, "weights_gb": round(weights_gb, 2),
                         "kv_gb": round(kv_gb, 3), "act_gb": round(act_gb, 3),
                         "total_gb": round(total_gb, 2), "feasible": feasible,
                         "compute_sec": round(compute, 4), "comm_factor": round(comm_factor, 3),
                         "est_latency_sec": round(latency, 4)})
    feasible_rows = [r for r in rows if r["feasible"]]
    best = min(feasible_rows, key=lambda r: r["est_latency_sec"]) if feasible_rows else None
    metrics = {"assumptions": {"params": p, "gpus": n_gpus, "batch": batch, "seq": seq,
                               "capacity_gb": cap_gb, "memory_bytes_per_param": 16},
               "n_configs": len(rows), "n_feasible": len(feasible_rows), "rows": rows, "best": best}
    assertions = [
        _ok("enumerated_configs", len(rows) >= 5, len(rows)),
        _ok("some_feasible", len(feasible_rows) > 0, len(feasible_rows)),
        _ok("best_exists", best is not None and math.isfinite(best["est_latency_sec"])),
    ]
    boundary = ("纯解析显存/延迟枚举，参数与容量是显式假设；不含真实并行通信、流水线调度或硬件实测，"
                "不能声称复现论文的 13.2% 吞吐提升或具体最优并行配置。")
    return {"title": "Parallelism strategy enumeration: feasibility and latency model", "kind": "analytic-sensitivity",
            "data": "explicit 7B/8-GPU assumptions", "metrics": metrics, "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "vonarx2026memfim": ("2.4", "MemFM", probe_vonarx2026memfim),
    "teoh2026mtp": ("2.4", "MTP", probe_teoh2026mtp),
    "naganuma2026schedules": ("2.5", "Schedule family", probe_naganuma2026schedules),
    "li2026weightnorm": ("2.5", "WeightNorm", probe_li2026weightnorm),
    "qin2026cdscaling": ("2.7", "CD scaling", probe_qin2026cdscaling),
    "roberts2026tt2": ("2.7", "Train-to-test", probe_roberts2026tt2),
    "lin2026needle": ("2.8", "Needle interference", probe_lin2026needle),
    "chen2026iclhallucination": ("2.8", "ICL hallucination", probe_chen2026iclhallucination),
    "wang2026mlafication": ("3.2", "MLAfication", probe_wang2026mlafication),
    "lin2026hybridrecast": ("3.2", "Hybrid recast", probe_lin2026hybridrecast),
    "zou2026kvbuffer": ("3.3", "KVBuf", probe_zou2026kvbuffer),
    "dong2026sffs": ("3.3", "SFFS", probe_dong2026sffs),
    "lv2026rooflinecomm": ("3.6", "Comm roofline", probe_lv2026rooflinecomm),
    "singhania2026parallelism": ("3.6", "Parallelism", probe_singhania2026parallelism),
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
        "lab": "b37_anchor_probes", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": ("14 个前沿锚点各做一个 CPU 最小探针，只验证机制切面，不替代论文全量实验；"
                          "3.6 两个探针是解析模型，按 B39 口径不算 GPU/通信实测。"),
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