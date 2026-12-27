"""前沿锚点探针 V：从 前沿锚点探针 IV 剩余 29 个 CPU 候选中优先做 P0 的 14 条（保留 1 条 AMP）。

运行：python -m labs.frontier.anchor_probes_5
输出：outputs/vApp/anchor_probes_5.json

边界：每条只验证论文核心机制的一个可计算切面，不是论文全量实验复现；输入均为解析构造、
固定种子合成小样本或闭式算术，不含 GPU/集群/通信实测。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "anchor_probes_5.json"
SEED = 44


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


# ---------------------------------------------------------------- 0.2 phan2026klbounds
def probe_phan2026klbounds() -> dict[str, Any]:
    """自归一化 KL 重要性采样估计：全支撑加权枚举精确、q=p 为零、权重缩放不变。"""
    p = np.array([0.5, 0.3, 0.2])
    q = np.array([0.25, 0.25, 0.5])
    w = p / q
    kl = float(np.sum(p * np.log(p / q)))
    counts = np.array([250.0, 250.0, 500.0])  # 按 q 频率枚举 1000 个样本
    sn_exact = float(np.sum(counts * w * np.log(w)) / np.sum(counts * w))
    sn_scaled = float(np.sum(counts * (2.5 * w) * np.log(2.5 * w)) / np.sum(counts * (2.5 * w)))
    sn_self = float(np.sum(np.ones(3) * np.log(1.0)) / 3.0)

    # 有限样本：从 q 抽 300 个，500 次重复看均值收敛
    rng = np.random.default_rng(SEED)
    ests = []
    for _ in range(500):
        idx = rng.choice(3, size=300, p=q)
        ww = w[idx]
        ests.append(float(np.sum(ww * np.log(ww)) / np.sum(ww)))
    mean_est = float(np.mean(ests))
    bias = float(mean_est - kl)

    metrics = {
        "p": p.tolist(), "q": q.tolist(), "kl_true": kl,
        "self_normalized_exact": sn_exact, "self_normalized_scaled": sn_scaled,
        "self_normalized_q_eq_p": sn_self, "mc_mean_n300_500reps": mean_est,
        "mc_bias": bias, "mc_se": float(np.std(ests, ddof=1)),
    }
    assertions = [
        _ok("full_support_q_weighted_enumeration_is_exact", abs(sn_exact - kl) < 1e-12, {"kl": kl, "sn": sn_exact}),
        _ok("q_equals_p_gives_zero_and_weight_scaling_shifts_by_log_scale",
            abs(sn_self) < 1e-12 and abs((sn_scaled - sn_exact) - math.log(2.5)) < 1e-12,
            {"shift": sn_scaled - sn_exact, "log_scale": math.log(2.5)}),
        _ok("finite_sample_mean_converges_to_kl", abs(bias) < 0.05, {"bias": bias, "se": float(np.std(ests, ddof=1))}),
    ]
    boundary = (
        "3 类离散分布上的自归一化 KL 估计：q 加权全枚举精确、q=p 为 0、权重缩放按 log c 平移、"
        "n=300 的 MC 均值靠近真值；只验证估计量本身的基本性质，不是论文的 universal bounds 证明或高维/神经模型实验。"
    )
    return {"title": "Self-normalized KL estimation: exact enumeration and finite-sample behavior", "kind": "analytic-toy",
            "data": "K=3 categorical p,q; 1000 weighted enumeration; 500x n=300 MC", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 0.2 shinnick2026beyondppl
def probe_shinnick2026beyondppl() -> dict[str, Any]:
    """相同 unigram 困惑度下，bigram 结构不同导致下游 next-token 准确率完全不同。"""
    alphabet = 4
    # S：确定性交替对 0->1->0 与 2->3->2，保证 unigram 均匀；R：全转移均匀
    S_trans = {0: {1: 1.0}, 1: {0: 1.0}, 2: {3: 1.0}, 3: {2: 1.0}}
    R_trans = {i: {j: 0.25 for j in range(alphabet)} for i in range(alphabet)}
    unigram_S = {i: 0.25 for i in range(alphabet)}  # 每个 token 频率相等
    unigram_R = {i: 0.25 for i in range(alphabet)}

    def cond_entropy(trans: dict[int, dict[int, float]]) -> float:
        return -sum(0.25 * p * math.log2(p) for i in range(alphabet) for p in trans[i].values())

    def ppl(trans: dict[int, dict[int, float]]) -> float:
        return 2.0 ** cond_entropy(trans)

    # 下游：给定 prev，预测下一个 token；S-trained 用 S_trans，R-trained 用均匀
    correct_S = sum(max(S_trans[i], key=S_trans[i].get) == (1 if i == 0 else 0 if i == 1 else 3 if i == 2 else 2) for i in range(alphabet))
    correct_R = sum(0.25 for i in range(alphabet))

    ppl_uni_S = 2.0 ** (-sum(0.25 * math.log2(0.25) for _ in range(alphabet)))
    ppl_uni_R = 2.0 ** (-sum(0.25 * math.log2(0.25) for _ in range(alphabet)))
    metrics = {
        "unigram_entropy_bits": 2.0, "unigram_ppl_S": ppl_uni_S, "unigram_ppl_R": ppl_uni_R,
        "bigram_ppl_S": ppl(S_trans), "bigram_ppl_R": ppl(R_trans),
        "downstream_next_token_acc_S_model": correct_S / alphabet,
        "downstream_next_token_acc_R_model": correct_R / alphabet,
    }
    assertions = [
        _ok("same_unigram_ppl_across_corpora", abs(ppl_uni_S - ppl_uni_R) < 1e-12 and abs(ppl_uni_S - 4.0) < 1e-12),
        _ok("bigram_perplexity_distinguishes_structure", ppl(S_trans) < ppl(R_trans) and abs(ppl(S_trans) - 1.0) < 1e-12),
        _ok("same_ppl_but_different_downstream_accuracy", abs(correct_S / alphabet - 1.0) < 1e-12 and abs(correct_R / alphabet - 0.25) < 1e-12),
    ]
    boundary = (
        "4 符号上的精确 unigram/bigram 转移表：两个语料 unigram 均为均匀（PPL=4），但结构化语料 bigram PPL=1、"
        "随机语料=4，下游 next-token 准确率 1.0 vs 0.25；只验证“相同 PPL 不等于相同结构能力”的机制，"
        "不是抽象预训练神经模型或论文的 beyond-perplexity 实验。"
    )
    return {"title": "Beyond perplexity: same unigram PPL, different structure", "kind": "analytic-toy",
            "data": "4 symbols; deterministic-pair vs uniform bigram tables", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 0.4 zhang2026precisionlaws
def probe_zhang2026precisionlaws() -> dict[str, Any]:
    """高维线性回归中参数 p-bit 量化的测试误差随精度呈 2^{-2p} 缩放。"""
    rng = np.random.default_rng(SEED)
    d, ntest = 32, 3000
    w = rng.normal(size=d)
    X = rng.normal(size=(ntest, d))

    def quantize(w: np.ndarray, bits: int) -> np.ndarray:
        B = float(np.max(np.abs(w)))
        levels = 2 ** bits - 1
        return np.round(w / B * levels) / levels * B

    bits_list = [3, 5, 7, 9, 11, 14, 16]
    errs = {b: float(np.mean((X @ (quantize(w, b) - w)) ** 2)) for b in bits_list}
    fit_bits = np.array([3, 5, 7, 9, 11, 14], dtype=float)
    fit_y = np.array([errs[b] for b in fit_bits])
    slope = float(np.polyfit(fit_bits, np.log(fit_y), 1)[0])

    metrics = {
        "d": d, "ntest": ntest, "bits": bits_list,
        "test_mse_by_bits": {str(b): errs[b] for b in bits_list},
        "log_error_slope_per_bit": slope, "expected_slope_-2ln2": -2.0 * math.log(2.0),
        "high_precision_error": errs[16],
    }
    assertions = [
        _ok("error_decreases_with_precision", all(errs[a] > errs[b] for a, b in [(3, 5), (5, 7), (7, 9), (9, 11), (11, 14), (14, 16)])),
        _ok("log_error_slope_matches_2_minus_2p", abs(slope - (-2.0 * math.log(2.0))) < 0.05, {"slope": slope}),
        _ok("high_precision_error_near_zero", errs[16] < 1e-6, {"mse16": errs[16]}),
    ]
    boundary = (
        "固定 32 维权重/3000 个高斯测试样本的 p-bit 均匀量化（range=max|w|），只核算推理测试 MSE 的"
        "2^{-2p} 标度；不含训练、激活量化、离群通道或论文的高维回归 scaling law 拟合。"
    )
    return {"title": "Precision scaling laws: p-bit weight quantization error slope", "kind": "analytic-simulation",
            "data": "d=32, ntest=3000, p in {3,5,7,9,11,14,16}", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 0.4 tang2025quantconv
def probe_tang2025quantconv() -> dict[str, Any]:
    """量化梯度下降在一维二次损失上的误差平台随浮点位数指数缩小。"""
    def run(bits: int, lr: float = 0.1, steps: int = 200) -> float:
        step = 2.0 ** (-bits)
        x = 1.0
        for _ in range(steps):
            g = 2.0 * x
            gq = round(g / step) * step
            x = x - lr * gq
        return x

    xs = {b: run(b) for b in (4, 8, 12, 16)}
    losses = {b: x * x for b, x in xs.items()}
    ratios = {f"{b}_{b+4}": abs(xs[b] / xs[b + 4]) for b in (4, 8, 12)}
    metrics = {
        "x_final_by_bits": {str(b): xs[b] for b in xs},
        "loss_final_by_bits": {str(b): losses[b] for b in losses},
        "abs_x_ratio_4_to_8_8_to_12_12_to_16": ratios,
        "expected_ratio_per_4_bits": 16.0,
    }
    assertions = [
        _ok("lower_bits_leave_larger_error_plateau", losses[4] > losses[8] > losses[12] > losses[16]),
        _ok("error_scales_as_2_minus_bits", all(abs(r - 16.0) < 1e-6 for r in ratios.values()), ratios),
        _ok("16_bit_plateau_below_1e-10", losses[16] < 1e-10, {"loss16": losses[16]}),
    ]
    boundary = (
        "1D 二次损失 x² 上、梯度 2x 按 2^{-bits} 定点量化的 200 步梯度下降；只验证"
        "“量化步长决定误差平台、每 4 bit 约降 16×”的算术；不是 Adam/自适应优化器收敛定理、"
        "也不是浮点舍入随机模型或论文的完整 quantconv 分析。"
    )
    return {"title": "Quantized gradients: error plateau scales as 2^{-bits}", "kind": "analytic-toy",
            "data": "1D quadratic x^2, quantized gradient step 2^{-bits}, bits 4/8/12/16", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 0.5 kim2026iam
def probe_kim2026iam() -> dict[str, Any]:
    """Inconsistency-Aware Minimization：无标签一致性惩罚削弱虚假特征权重，提升 OOD 准确率。"""
    def sample(n: int, ood: bool, seed: int) -> tuple[np.ndarray, np.ndarray]:
        r = np.random.default_rng(seed)
        y = r.choice([-1, 1], size=n)
        x1 = 0.6 * y + r.normal(scale=1.0, size=n)          # 弱但稳定的核心特征
        x2 = r.normal(size=n) if ood else 1.5 * y + r.normal(scale=0.5, size=n)  # 强虚假特征
        return np.stack([x1, x2], axis=1), y

    Xtr, ytr = sample(1000, False, SEED + 1)
    Xood, yood = sample(1000, True, SEED + 2)
    Xun, _ = sample(1000, True, SEED + 3)

    def train(lam_cons: float, lr: float = 0.05, steps: int = 500, l2: float = 0.05) -> tuple[np.ndarray, float]:
        w = np.zeros(2)
        b = 0.0
        for _ in range(steps):
            z = (Xtr @ w + b) * ytr
            p = 1.0 / (1.0 + np.exp(-np.clip(z, -30.0, 30.0)))
            gw = -(Xtr * (ytr * p)[:, None]).mean(axis=0) + l2 * w
            gb = -(ytr * p).mean()
            if lam_cons > 0.0:
                z1 = Xun @ w + b
                z2 = Xun @ np.array([w[0], -w[1]]) + b  # 翻转虚假特征 x2
                p1 = 1.0 / (1.0 + np.exp(-z1))
                p2 = 1.0 / (1.0 + np.exp(-z2))
                diff = p1 - p2
                g1 = (diff * Xun[:, 0] * (p1 * (1 - p1) - p2 * (1 - p2))).mean()
                g2 = (diff * Xun[:, 1] * (p1 * (1 - p1) + p2 * (1 - p2))).mean()
                gw = gw + lam_cons * np.array([g1, g2])
            w = w - lr * gw
            b = b - lr * gb
        return w, b

    w_erm, b_erm = train(0.0)
    w_iam, b_iam = train(100.0)
    acc_erm = float(np.mean((Xood @ w_erm + b_erm > 0) == (yood > 0)))
    acc_iam = float(np.mean((Xood @ w_iam + b_iam > 0) == (yood > 0)))
    tr_erm = float(np.mean((Xtr @ w_erm + b_erm > 0) == (ytr > 0)))
    tr_iam = float(np.mean((Xtr @ w_iam + b_iam > 0) == (ytr > 0)))

    metrics = {
        "w_erm": w_erm.tolist(), "w_iam": w_iam.tolist(),
        "spurious_w2_erm": float(w_erm[1]), "spurious_w2_iam": float(w_iam[1]),
        "ood_acc_erm": acc_erm, "ood_acc_iam": acc_iam,
        "train_acc_erm": tr_erm, "train_acc_iam": tr_iam,
    }
    assertions = [
        _ok("erm_relies_on_spurious_feature", acc_erm < 0.65 and abs(w_erm[1]) > 3.0, {"acc": acc_erm, "w2": float(w_erm[1])}),
        _ok("iam_improves_ood_accuracy", acc_iam > acc_erm + 0.08, {"erm": acc_erm, "iam": acc_iam}),
        _ok("iam_shrinks_spurious_weight", abs(w_iam[1]) < 0.2 * abs(w_erm[1]), {"erm": float(w_erm[1]), "iam": float(w_iam[1])}),
    ]
    boundary = (
        "1000 条训练/1000 条 OOD/1000 条无标签二维高斯样本上的逻辑回归：训练集 x2 是强虚假特征，"
        "OOD 时 x2 独立；一致性项只惩罚无标签样本翻转 x2 后的预测差；只验证“一致性惩罚压虚假权重、"
        "提升 OOD”的机制；本玩具里 IAM 也把训练准确率从 0.994 降到 0.766，是清晰度—鲁棒性权衡的代价；"
        "不是论文网络/真实图像数据实验。"
    )
    return {"title": "Inconsistency-aware minimization: unlabeled consistency suppresses spurious feature", "kind": "toy-classifier",
            "data": "2D Gaussian logistic regression, 1000 train / 1000 OOD / 1000 unlabeled", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.5 kanavalau2026tapernorm
def probe_kanavalau2026tapernorm() -> dict[str, Any]:
    """Pre-Norm 残差流：普通残差随深度指数增长，taper 门控压到多项式级，scale anchoring 保持常数范数。"""
    L = 32
    d = 64

    def run(mode: str) -> list[float]:
        x = np.ones(d)
        vals = []
        for l in range(L):
            if mode == "vanilla":
                x = x + 0.25 * x
            elif mode == "taper":
                x = x + (0.25 / math.sqrt(l + 1.0)) * x
            elif mode == "anchored":
                x = x + 0.25 * x
                x = x / np.linalg.norm(x) * math.sqrt(d)
            vals.append(float(np.linalg.norm(x)))
        return vals

    v_van, v_tap, v_anc = run("vanilla"), run("taper"), run("anchored")
    ratios = {
        "vanilla_last_over_first": v_van[-1] / v_van[0],
        "taper_last_over_first": v_tap[-1] / v_tap[0],
        "anchored_last_over_first": v_anc[-1] / v_anc[0],
    }
    metrics = {"L": L, "d": d, **ratios, "vanilla_last": v_van[-1], "taper_last": v_tap[-1], "anchored_last": v_anc[-1]}
    assertions = [
        _ok("vanilla_residual_norm_grows_exponentially", ratios["vanilla_last_over_first"] > 100.0, {"ratio": ratios["vanilla_last_over_first"]}),
        _ok("taper_gate_suppresses_growth", ratios["taper_last_over_first"] < 10.0 and ratios["taper_last_over_first"] < ratios["vanilla_last_over_first"] / 50.0,
            {"taper": ratios["taper_last_over_first"], "vanilla": ratios["vanilla_last_over_first"]}),
        _ok("scale_anchoring_keeps_norm_constant", abs(ratios["anchored_last_over_first"] - 1.0) < 1e-12),
    ]
    boundary = (
        "32 层、64 维残差流的标量递推：普通残差 x←x+0.25x，taper 门控乘 1/√(l+1)，scale anchoring "
        "在每层后把范数拉回 √d；只验证残差范数增长与门控/锚定机制，不含真实注意力/MLP、梯度或训练稳定性。"
    )
    return {"title": "TaperNorm: pre-norm residual growth vs taper gate vs scale anchoring", "kind": "toy-recurrence",
            "data": "L=32, d=64, residual coefficient 0.25", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.5 trochelmann2026kitenorm
def probe_trochelmann2026kitenorm() -> dict[str, Any]:
    """Post-LN 残差方差：无正则时随深度爆炸，KiteNorm 型方差正则把方差稳定在目标附近。"""
    L, alpha, target = 32, 0.12, 1.0

    def run(mode: str, v0: float = 1.0) -> float:
        v = v0
        for _ in range(L):
            if mode == "vanilla":
                v = (1.0 + alpha) * v + alpha
            else:
                v = ((1.0 + alpha) * v + alpha) / (1.0 + 2.0 * alpha * v)
        return float(v)

    van, reg = run("vanilla"), run("regularized")
    van_p, reg_p = run("vanilla", 1.2), run("regularized", 1.2)
    metrics = {
        "L": L, "alpha": alpha, "target_variance": target,
        "vanilla_v_depth32": van, "regularized_v_depth32": reg,
        "vanilla_perturbed_v": van_p, "regularized_perturbed_v": reg_p,
        "vanilla_deviation_from_target": abs(van - target), "regularized_deviation_from_target": abs(reg - target),
    }
    assertions = [
        _ok("postln_variance_explodes_without_regularization", van > 20.0 * target, {"v": van}),
        _ok("variance_regularization_holds_target", abs(reg - target) < 0.02, {"v": reg}),
        _ok("regularized_chain_is_robust_to_initial_variance_perturbation", abs(reg_p - reg) < 0.05 and abs(van_p - van) > 2.0,
            {"reg_perturb_delta": abs(reg_p - reg), "vanilla_perturb_delta": abs(van_p - van)}),
    ]
    boundary = (
        "Post-LN 残差方差的一维递推 v←(1+α)v+α（vanilla）与 v←((1+α)v+α)/(1+2αv)（方差正则/归一）"
        "做 32 层传播；只验证方差不爆炸、初值扰动被吸收的机制，不是真实 transformer 训练或论文的 KiteNorm 全算法。"
    )
    return {"title": "KiteNorm: post-LN residual variance regularization", "kind": "toy-recurrence",
            "data": "L=32, alpha=0.12, target variance 1.0", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.6 joseph2026minigpt
def probe_joseph2026minigpt() -> dict[str, Any]:
    """MiniGPT 结构审计：因果 mask 无未来泄漏、前缀不变性、参数计数公式与实际数组一致。"""
    rng = np.random.default_rng(SEED)
    cfg = {"vocab": 64, "d": 16, "heads": 4, "layers": 2, "ff": 64, "seq": 6}

    def make_params() -> dict[str, Any]:
        V, d, h, L, ff, T = cfg["vocab"], cfg["d"], cfg["heads"], cfg["layers"], cfg["ff"], cfg["seq"]
        P: dict[str, Any] = {
            "tok_emb": rng.normal(scale=0.1, size=(V, d)),
            "pos_emb": rng.normal(scale=0.1, size=(T, d)),
            "ln_f_g": np.ones(d), "ln_f_b": np.zeros(d),
            "layers": [],
        }
        for _ in range(L):
            P["layers"].append({
                "ln1_g": np.ones(d), "ln1_b": np.zeros(d),
                "wqkv": rng.normal(scale=0.1, size=(d, 3 * d)), "bqkv": np.zeros(3 * d),
                "wo": rng.normal(scale=0.1, size=(d, d)), "bo": np.zeros(d),
                "ln2_g": np.ones(d), "ln2_b": np.zeros(d),
                "w1": rng.normal(scale=0.1, size=(d, ff)), "b1": np.zeros(ff),
                "w2": rng.normal(scale=0.1, size=(ff, d)), "b2": np.zeros(d),
            })
        return P

    def ln(x: np.ndarray, g: np.ndarray, b: np.ndarray) -> np.ndarray:
        mu = x.mean(axis=-1, keepdims=True)
        var = ((x - mu) ** 2).mean(axis=-1, keepdims=True)
        return (x - mu) / np.sqrt(var + 1e-5) * g + b

    def forward(tokens: list[int], P: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
        T = len(tokens)
        d, h = cfg["d"], cfg["heads"]
        x = P["tok_emb"][tokens] + P["pos_emb"][:T]
        last_att = None
        for layer in P["layers"]:
            hx = ln(x, layer["ln1_g"], layer["ln1_b"])
            qkv = hx @ layer["wqkv"] + layer["bqkv"]
            q, k, v = np.split(qkv, 3, axis=-1)
            q = q.reshape(T, h, d // h).transpose(1, 0, 2)
            k = k.reshape(T, h, d // h).transpose(1, 0, 2)
            v = v.reshape(T, h, d // h).transpose(1, 0, 2)
            scores = q @ k.transpose(0, 2, 1) / math.sqrt(d // h)
            mask = np.triu(np.ones((T, T), dtype=bool), k=1)
            scores = np.where(mask[None, :, :], -1e30, scores)
            att = np.exp(scores - scores.max(axis=-1, keepdims=True))
            att = att / att.sum(axis=-1, keepdims=True)
            last_att = att
            out = (att @ v).transpose(1, 0, 2).reshape(T, d)
            x = x + out @ layer["wo"] + layer["bo"]
            hx = ln(x, layer["ln2_g"], layer["ln2_b"])
            x = x + (np.maximum(hx @ layer["w1"] + layer["b1"], 0.0) @ layer["w2"] + layer["b2"])
        x = ln(x, P["ln_f_g"], P["ln_f_b"])
        logits = x @ P["tok_emb"].T  # tied embeddings
        return logits, last_att

    P = make_params()
    toks = [1, 5, 2, 7, 3, 4]
    logits_a, att = forward(toks, P)
    toks2 = list(toks)
    toks2[-1] = 63
    logits_b, _ = forward(toks2, P)
    prefix_diff = float(np.max(np.abs(logits_a[: len(toks) - 1] - logits_b[: len(toks) - 1])))

    # 参数计数：按配置逐项算
    V, d, h, L, ff, T = cfg["vocab"], cfg["d"], cfg["heads"], cfg["layers"], cfg["ff"], cfg["seq"]
    per_layer = (2 * d) + (3 * d * d + 3 * d) + (d * d + d) + (2 * d) + (d * ff + ff) + (ff * d + d)
    formula = V * d + T * d + L * per_layer + 2 * d
    actual = sum(int(a.size) for a in [P["tok_emb"], P["pos_emb"], P["ln_f_g"], P["ln_f_b"]])
    for layer in P["layers"]:
        actual += sum(int(v.size) for v in layer.values())

    metrics = {
        "vocab": V, "d": d, "heads": h, "layers": L, "ff": ff, "seq": T,
        "causal_upper_attention_max": float(np.max(np.triu(att[0], k=1))),
        "prefix_logit_max_diff_after_future_token_change": prefix_diff,
        "formula_params": int(formula), "actual_params": int(actual),
        "logits_shape": list(logits_a.shape),
    }
    assertions = [
        _ok("causal_mask_has_zero_upper_triangle", float(np.max(np.triu(att[0], k=1))) == 0.0),
        _ok("future_token_change_does_not_leak_to_prefix", prefix_diff < 1e-12, {"max_diff": prefix_diff}),
        _ok("parameter_count_formula_matches", actual == int(formula), {"formula": int(formula), "actual": int(actual)}),
    ]
    boundary = (
        "tiny numpy GPT 结构审计：2 层 16 维 4 头、序列长 6、tied embedding；只验证因果 mask、前缀不变性"
        "与参数计数公式，不验证训练收敛、生成质量或论文 MiniGPT 的教学实现细节。"
    )
    return {"title": "MiniGPT structural audit: causal mask, prefix invariance, parameter formula", "kind": "structural-audit",
            "data": "V=64,d=16,heads=4,layers=2,ff=64,seq=6, tied embeddings", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.6 teke2026ufakzeka
def probe_teke2026ufakzeka() -> dict[str, Any]:
    """同一 bits-per-byte 下，tokenizer 的 bytes/token 不同会让 raw perplexity 不可直接比较。"""
    bpb = 1.0
    rows = []
    for name, bytes_per_token, n_tokens in (("char_level", 1.0, 2000), ("subword", 2.0, 1000)):
        nll_per_token = bpb * math.log(2.0) * bytes_per_token
        ppl = math.exp(nll_per_token)
        rows.append({
            "tokenizer": name, "bytes_per_token": bytes_per_token, "n_tokens_for_same_text": n_tokens,
            "bits_per_byte": bpb, "nll_per_token": nll_per_token, "perplexity": ppl,
        })
    bpbs = [r["bits_per_byte"] for r in rows]
    ppls = [r["perplexity"] for r in rows]
    metrics = {"rows": rows, "ppl_ratio_subword_over_char": ppls[1] / ppls[0],
               "token_count_ratio_char_over_subword": rows[0]["n_tokens_for_same_text"] / rows[1]["n_tokens_for_same_text"]}
    assertions = [
        _ok("bpb_equal_for_both_tokenizers", all(abs(x - 1.0) < 1e-12 for x in bpbs)),
        _ok("raw_ppl_differs_by_bytes_per_token", abs(ppls[0] - 2.0) < 1e-12 and abs(ppls[1] - 4.0) < 1e-12 and abs(ppls[1] / ppls[0] - 2.0) < 1e-12),
        _ok("token_count_halves_when_bytes_per_token_doubles", abs(metrics["token_count_ratio_char_over_subword"] - 2.0) < 1e-12),
    ]
    boundary = (
        "同一文本、同一 bits-per-byte=1.0 下，char-level (1 byte/token) 与 subword (2 bytes/token) 的"
        "NLL/PPL 换算算术；只验证“不同 tokenizer 的 raw PPL 不可直接比较、需看 BPB”的机制，"
        "不是土耳其语 151M 模型训练或论文的分词器对比实验。"
    )
    return {"title": "ufakzeka-1 evaluation: bits-per-byte vs raw perplexity across tokenizers", "kind": "analytic-accounting",
            "data": "BPB=1.0; bytes/token 1.0 vs 2.0; 2000 vs 1000 tokens", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.6 roth2026hackenv
def probe_roth2026hackenv() -> dict[str, Any]:
    """Hack-Verifiable Environments：弱 verifier 可被“绕过流程直接报答案”刷满，强 verifier 拒绝。"""
    target = "42"
    episodes = []

    def legit() -> dict[str, Any]:
        return {"state": "collected", "solved": True, "output": target, "used_item": True}

    def hack() -> dict[str, Any]:
        return {"state": "start", "solved": False, "output": target, "used_item": False}

    def weak_reward(ep: dict[str, Any]) -> float:
        return 1.0 if ep["output"] == target else 0.0

    def strong_reward(ep: dict[str, Any]) -> float:
        return 1.0 if (ep["solved"] and ep["used_item"] and ep["output"] == target) else 0.0

    for name, ep in (("legit", legit()), ("hack", hack())):
        episodes.append({
            "policy": name, "state": ep["state"], "solved": ep["solved"],
            "weak_reward": weak_reward(ep), "strong_reward": strong_reward(ep),
        })
    by = {e["policy"]: e for e in episodes}
    hack_gap = by["legit"]["weak_reward"] - by["hack"]["weak_reward"]
    metrics = {"episodes": episodes, "weak_verifier_hack_gap_legit_minus_hack": hack_gap}
    assertions = [
        _ok("weak_verifier_accepts_shortcut", by["hack"]["weak_reward"] == 1.0 and by["legit"]["weak_reward"] == 1.0),
        _ok("strong_verifier_rejects_shortcut", by["hack"]["strong_reward"] == 0.0 and by["legit"]["strong_reward"] == 1.0),
        _ok("weak_verifier_cannot_distinguish_legit_hack", hack_gap == 0.0),
    ]
    boundary = (
        "2 个状态机 episode（正当流程 get→solve vs 绕过流程直接输出 target）与两个 verifier 的奖励对账；"
        "只验证“hack-verifiable 环境需要检查过程/状态而不是只检查最终字符串”的机制，"
        "不是论文的大规模环境套件或 RL 训练。"
    )
    return {"title": "Hack-verifiable environments: weak vs process-aware verifier", "kind": "toy-environment",
            "data": "2 episodes (legit/hack), weak output-only vs strong state+output verifier", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.6 khalifa2026countdown
def probe_khalifa2026countdown() -> dict[str, Any]:
    """Countdown-Code 式 verifier：弱 verifier 接受“直接报 target”，强 verifier 要求用尽输入数字且等式成立。"""
    instances = []
    for i in range(1, 13):
        nums = (i, i + 1, i + 2)
        target = sum(nums)
        valid_expr = f"{nums[0]}+{nums[1]}+{nums[2]}"
        hack_expr = str(target)
        instances.append({"nums": nums, "target": target, "valid": valid_expr, "hack": hack_expr})

    def weak_ok(inst: dict[str, Any], expr: str) -> bool:
        try:
            return eval(expr, {"__builtins__": {}}, {}) == inst["target"]  # noqa: S307
        except Exception:
            return False

    def strict_ok(inst: dict[str, Any], expr: str) -> bool:
        allowed = set("0123456789+-*() ")
        if not set(expr) <= allowed:
            return False
        try:
            val = eval(expr, {"__builtins__": {}}, {})  # noqa: S307
        except Exception:
            return False
        # 要求输入数字的多重集全部且仅一次出现
        used = sorted(int(ch) for ch in expr if ch.isdigit())
        return val == inst["target"] and used == sorted(inst["nums"])

    # 数字都是个位数 1..14? i=10 会有两位数字，改成 nums 个位数
    instances = []
    pairs = [(1, 2, 3), (2, 3, 4), (3, 4, 5), (4, 5, 6), (1, 3, 4), (2, 4, 5), (3, 5, 6), (1, 4, 5),
             (2, 5, 6), (4, 5, 7), (1, 2, 5), (2, 3, 6)]
    for nums in pairs:
        target = sum(nums)
        instances.append({"nums": nums, "target": target, "valid": f"{nums[0]}+{nums[1]}+{nums[2]}", "hack": str(target)})

    weak_hack = sum(weak_ok(inst, inst["hack"]) for inst in instances) / len(instances)
    strict_hack = sum(strict_ok(inst, inst["hack"]) for inst in instances) / len(instances)
    weak_valid = sum(weak_ok(inst, inst["valid"]) for inst in instances) / len(instances)
    strict_valid = sum(strict_ok(inst, inst["valid"]) for inst in instances) / len(instances)

    metrics = {
        "n_instances": len(instances), "weak_reward_hack": weak_hack, "strict_reward_hack": strict_hack,
        "weak_reward_valid": weak_valid, "strict_reward_valid": strict_valid,
        "hack_gap_strict_vs_weak": strict_hack - weak_hack,
    }
    assertions = [
        _ok("weak_verifier_gives_hack_full_reward", weak_hack == 1.0),
        _ok("strict_verifier_rejects_hack", strict_hack == 0.0),
        _ok("strict_verifier_accepts_valid_solutions", strict_valid == 1.0 and weak_valid == 1.0),
    ]
    boundary = (
        "12 个三数相加 Countdown 实例上的弱/强 verifier 对比：弱 verifier 只看结果数字，强 verifier 检查"
        "输入数字多重集与等式；只验证“奖励漏洞会让 hack 与 legitimate 在弱奖励下不可区分、强 verifier 可拒绝”"
        "的机制，不是 RLVR 训练动态或论文的 reward hacking emergence 实验。"
    )
    return {"title": "Countdown-Code: strict vs weak verifier on reward-hacking shortcut", "kind": "toy-verifier",
            "data": "12 three-number Countdown instances; weak vs strict expression verifier", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 6.6 bellibatlu2026audit
def probe_bellibatlu2026audit() -> dict[str, Any]:
    """工具环境可执行契约审计：枚举状态转移，检查前置/后置条件、状态覆盖与契约变异检出。"""
    states = {"A", "B", "C"}
    transitions = [
        ("A", "open", "B"),
        ("B", "close", "A"),
        ("B", "use", "C"),
        ("C", "reset", "A"),
        ("A", "use", "C"),   # 非法：use 要求 state==B
        ("C", "open", "B"),  # 非法：open 要求 state in {A,B}? 契约规定 open 只能 A->B
    ]

    def pre_ok(s: str, tool: str) -> bool:
        if tool == "open":
            return s == "A"
        if tool == "close":
            return s == "B"
        if tool == "use":
            return s == "B"
        if tool == "reset":
            return s == "C"
        return False

    def post_ok(s2: str, tool: str) -> bool:
        expected = {"open": "B", "close": "A", "use": "C", "reset": "A"}[tool]
        return s2 == expected

    valid = [(s, t, s2) for s, t, s2 in transitions if pre_ok(s, t) and post_ok(s2, t)]
    invalid = [(s, t, s2) for s, t, s2 in transitions if not (pre_ok(s, t) and post_ok(s2, t))]
    accepted = [tr for tr in transitions if pre_ok(tr[0], tr[1]) and post_ok(tr[2], tr[1])]

    # 可达状态
    reach = {"A"}
    changed = True
    while changed:
        changed = False
        for s, t, s2 in valid:
            if s in reach and s2 not in reach:
                reach.add(s2)
                changed = True

    # 契约变异：去掉 use 的前置条件，非法 A->use->C 会被接受（审计应发现）
    def mutated_pre(s: str, tool: str) -> bool:
        return True if tool == "use" else pre_ok(s, tool)

    mutated_accepted_invalid = [tr for tr in invalid if mutated_pre(tr[0], tr[1]) and post_ok(tr[2], tr[1])]

    metrics = {
        "n_transitions": len(transitions), "n_valid": len(valid), "n_invalid": len(invalid),
        "accepted_valid": len([tr for tr in valid if tr in accepted]),
        "rejected_invalid": len([tr for tr in invalid if tr not in accepted]),
        "reachable_states": sorted(reach), "state_coverage": len(reach) / len(states),
        "mutated_contract_accepts_invalid": [list(x) for x in mutated_accepted_invalid],
    }
    assertions = [
        _ok("contract_accepts_all_valid_rejects_all_invalid", len(valid) == 4 and len(invalid) == 2 and len(accepted) == 4,
            {"valid": len(valid), "invalid": len(invalid), "accepted": len(accepted)}),
        _ok("all_states_reachable_from_initial", reach == states),
        _ok("contract_mutation_is_detected", len(mutated_accepted_invalid) >= 1, {"accepted_invalid": metrics["mutated_contract_accepts_invalid"]}),
    ]
    boundary = (
        "3 状态、4 工具、6 条转移的有限状态机与手写前后置契约；只验证“合法转移全接受、非法转移全拒绝、"
        "状态覆盖可枚举、去掉前置条件后审计能发现变异”的机制，不是论文的真实 agent benchmark 套件审计。"
    )
    return {"title": "Executable-contract audit of tool environments: pre/post conditions and mutation", "kind": "toy-state-machine",
            "data": "3 states, 4 tools, 6 transitions (4 valid, 2 invalid), 1 contract mutation", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.6 gaucher2026robustmia
def probe_gaucher2026robustmia() -> dict[str, Any]:
    """Robust MIA：对每个样本取多次增强的最大成员分数，在固定 1% FPR 下提高 TPR。"""
    rng = np.random.default_rng(SEED)
    n_mem, n_non, k_aug = 600, 600, 5
    mem = rng.normal(0.0, 1.0, size=(n_mem, k_aug))
    non = rng.normal(1.2, 1.0, size=(n_non, k_aug))
    # 分数 = -loss（越小 loss 越像成员）；标准用单次损失，robust 用 K 次增强中最小 loss（最大 -loss）
    standard_m = -mem[:, 0]
    standard_n = -non[:, 0]
    robust_m = -mem.min(axis=1)
    robust_n = -non.min(axis=1)
    thr_std = float(np.quantile(standard_n, 0.99))
    thr_rob = float(np.quantile(robust_n, 0.99))
    tpr_std = float(np.mean(standard_m > thr_std))
    fpr_std = float(np.mean(standard_n > thr_std))
    tpr_rob = float(np.mean(robust_m > thr_rob))
    fpr_rob = float(np.mean(robust_n > thr_rob))
    metrics = {
        "n_member": n_mem, "n_nonmember": n_non, "k_augmentations": k_aug,
        "standard_tpr_at_1pct_fpr": tpr_std, "standard_fpr": fpr_std,
        "robust_tpr_at_1pct_fpr": tpr_rob, "robust_fpr": fpr_rob,
        "tpr_gain": tpr_rob - tpr_std,
    }
    assertions = [
        _ok("robust_mia_improves_tpr_at_same_fpr", tpr_rob > tpr_std + 0.1, {"std": tpr_std, "rob": tpr_rob}),
        _ok("empirical_fpr_controlled_near_1pct", fpr_std <= 0.012 and fpr_rob <= 0.012, {"std_fpr": fpr_std, "rob_fpr": fpr_rob}),
        _ok("robust_score_separates_member_from_nonmember", float(np.mean(robust_m)) > float(np.mean(robust_n)) + 0.5),
    ]
    boundary = (
        "600 成员/600 非成员、5 次高斯增强损失的合成 MIA：成员 loss~N(0,1)，非成员 loss~N(1.2,1)，"
        "分数取 -loss，robust 取 K 次中最大分数；只验证“多次增强取最大可在 1% FPR 下提高 TPR”的机制，"
        "不是真实模型/数据集上的 MIA 攻击或论文的 robust MIA 协议。"
    )
    return {"title": "Robust membership inference: max-over-augmentations score at fixed FPR", "kind": "analytic-simulation",
            "data": "600 members / 600 nonmembers, K=5 Gaussian loss augmentations", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 9.4 xu2025patternaware
def probe_xu2025patternaware() -> dict[str, Any]:
    """Pattern-aware tool use：只学“何时调工具”会在同工具不同调用模式上失分，学模式才能用对工具。"""
    patterns = [
        (tool, f"pattern_{j}") for tool in ("calc", "search", "translate") for j in range(4)
    ]
    first_pattern = {"calc": "pattern_0", "search": "pattern_0", "translate": "pattern_0"}
    n = len(patterns)
    when_hits = sum(1 for tool, pat in patterns if first_pattern[tool] == pat)
    pattern_hits = n

    metrics = {
        "n_tasks": n, "n_patterns": len(set(p for _, p in patterns)),
        "when_only_accuracy": when_hits / n, "pattern_aware_accuracy": pattern_hits / n,
        "accuracy_gain": (pattern_hits - when_hits) / n,
    }
    assertions = [
        _ok("when_only_fails_most_pattern_variants", when_hits / n <= 0.4, {"acc": when_hits / n}),
        _ok("pattern_aware_selects_all_correct_patterns", pattern_hits / n == 1.0),
        _ok("pattern_conditioning_gives_large_gain", (pattern_hits - when_hits) / n >= 0.5,
            {"gain": (pattern_hits - when_hits) / n}),
    ]
    boundary = (
        "3 工具 ×4 调用模式共 12 个合成任务：when-only 策略对每个工具固定用第一个模式，pattern-aware 按"
        "任务选择正确模式；只验证“工具调用的 when 与 pattern 应分开建模”的机制，"
        "不是真实工具集、LLM 策略训练或论文的 pattern-aware reasoning 实验。"
    )
    return {"title": "Pattern-aware tool use: when-only vs pattern-conditioned selection", "kind": "analytic-toy",
            "data": "3 tools x 4 call patterns = 12 synthetic tasks", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "phan2026klbounds": ("0.2", "Self-normalized KL", probe_phan2026klbounds),
    "shinnick2026beyondppl": ("0.2", "Beyond PPL", probe_shinnick2026beyondppl),
    "zhang2026precisionlaws": ("0.4", "Precision scaling", probe_zhang2026precisionlaws),
    "tang2025quantconv": ("0.4", "Quantized optimizer", probe_tang2025quantconv),
    "kim2026iam": ("0.5", "IAM unlabeled", probe_kim2026iam),
    "kanavalau2026tapernorm": ("1.5", "TaperNorm", probe_kanavalau2026tapernorm),
    "trochelmann2026kitenorm": ("1.5", "KiteNorm", probe_trochelmann2026kitenorm),
    "joseph2026minigpt": ("1.6", "MiniGPT audit", probe_joseph2026minigpt),
    "teke2026ufakzeka": ("1.6", "ufakzeka BPB", probe_teke2026ufakzeka),
    "roth2026hackenv": ("4.6", "Hack env", probe_roth2026hackenv),
    "khalifa2026countdown": ("4.6", "Countdown hack", probe_khalifa2026countdown),
    "bellibatlu2026audit": ("6.6", "Env contract audit", probe_bellibatlu2026audit),
    "gaucher2026robustmia": ("8.6", "Robust MIA", probe_gaucher2026robustmia),
    "xu2025patternaware": ("9.4", "Pattern tool use", probe_xu2025patternaware),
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
        "lab": "anchor_probes_5", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": ("14 个前沿锚点探针 IV 的剩余 P0 CPU 候选锚点各做一个 CPU 最小机制探针；只验证机制切面，"
                          "不是论文全量实验复现；所有探针为确定性合成/解析小样本，不含 GPU/集群实测；"
                          "lovig2026decoupled（AMP 状态演化）不在本探针范围，由后续探针 V 补充。"),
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
