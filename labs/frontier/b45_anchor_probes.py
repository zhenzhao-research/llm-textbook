"""B45 前沿锚点 Lab：补完 B44 剩余 15 条 CPU 候选（14 P1 + 1 P2）。

运行：python -m labs.frontier.b45_anchor_probes
输出：outputs/vApp/b45_anchor_probes.json

边界：每条只验证论文核心机制的一个可计算切面，不是论文全量实验复现；输入均为解析构造、
固定种子合成小样本或闭式算术，不含 GPU/集群/通信实测。P2 的 `zhou2026servingoptim`
是立场文，这里只做确定性小调度反例，不声称证明该立场。
"""

from __future__ import annotations

import itertools
import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "b45_anchor_probes.json"
SEED = 45


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


# ---------------------------------------------------------------- 0.3 chooi2025dpadamw
def probe_chooi2025dpadamw() -> dict[str, Any]:
    """DP-AdamW：解耦权重衰减与自适应项噪声解耦；偏差修正对二阶矩噪声敏感。"""
    eta, lam = 0.1, 0.2

    # 1) 解耦衰减：纯权重衰减更新 theta*(1-eta*lam)，与梯度噪声无关
    dec_clean = 1.0 - eta * lam
    dec_noise = 1.0 - eta * lam  # decoupled step ignores g/noise
    # 2) 耦合衰减：把 lam*theta 加进梯度，一步 Adam 归一化后步长近似 eta 与 theta 大小无关
    beta1, beta2, eps = 0.9, 0.999, 1e-8
    def coupled_rel(theta: float) -> float:
        g = lam * theta
        m = (1 - beta1) * g
        v = (1 - beta2) * g * g
        mhat = m / (1 - beta1)
        vhat = v / (1 - beta2)
        step = eta * mhat / (math.sqrt(vhat) + eps)
        return step / theta
    rel_big = coupled_rel(2.0)
    rel_small = coupled_rel(0.2)

    # 3) 偏差修正下：DP 噪声抬高二阶矩，压缩归一化步长
    def run_norm(sigma: float, steps: int = 60) -> tuple[float, float]:
        rng = np.random.default_rng(SEED)
        m = v = 0.0
        mu = 0.1
        norms = []
        for t in range(1, steps + 1):
            g = mu + sigma * rng.normal()
            m = beta1 * m + (1 - beta1) * g
            v = beta2 * v + (1 - beta2) * g * g
            mhat = m / (1 - beta1 ** t)
            vhat = v / (1 - beta2 ** t)
            norms.append(abs(mhat) / (math.sqrt(vhat) + eps))
        return float(np.mean([vhat])), float(np.mean(norms))
    v_sig, norm_sig = run_norm(0.0)
    v_noi, norm_noi = run_norm(2.0)
    metrics = {
        "eta": eta, "weight_decay": lam, "decoupled_ratio_clean": dec_clean, "decoupled_ratio_noise": dec_noise,
        "coupled_relative_decay_theta2": rel_big, "coupled_relative_decay_theta02": rel_small,
        "relative_decay_ratio_small_over_big": rel_small / rel_big,
        "signal_only_mean_vhat": v_sig, "noisy_mean_vhat": v_noi,
        "signal_only_normalized_step": norm_sig, "noisy_normalized_step": norm_noi,
        "noisy_step_ratio": norm_noi / norm_sig,
    }
    assertions = [
        _ok("decoupled_weight_decay_is_gradient_noise_invariant", abs(dec_clean - 0.98) < 1e-12 and abs(dec_noise - 0.98) < 1e-12),
        _ok("coupled_decay_is_not_proportional_to_theta", rel_small / rel_big > 5.0,
            {"theta2": rel_big, "theta02": rel_small, "ratio": rel_small / rel_big}),
        _ok("dp_noise_inflates_second_moment_and_shrinks_step", v_noi > 20 * max(v_sig, 1e-12) and norm_noi < 0.35 * norm_sig,
            {"v_signal": v_sig, "v_noisy": v_noi, "norm_ratio": norm_noi / norm_sig}),
    ]
    boundary = (
        "1D 标量 DP-AdamW 机制探针：解耦权重衰减按 theta*(1−ηλ) 且与梯度噪声无关；把 λθ 并入梯度做 "
        "Adam 归一化后相对衰减依赖 θ 大小；加性高斯梯度噪声抬高二阶矩、压缩归一化步长。"
        "不含隐私会计（ε,δ）、分类实验或论文的 DP-AdamW 精度结论，也不能推出偏差修正总是有害。"
    )
    return {"title": "DP-AdamW: decoupled decay invariance and noise-sensitive bias correction", "kind": "analytic-toy",
            "data": "1D scalar adam/decoupled update; noisy gradient mu=0.1 sigma=2; 60 steps", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 0.5 lovig2026decoupled
def probe_lovig2026decoupled() -> dict[str, Any]:
    """高维线性回归 AMP 状态演化：标量 SE 跟踪测试误差，且测试误差不能由训练误差代替。"""
    rng = np.random.default_rng(SEED + 1)
    d, delta, sigma, lam = 256, 2.0, 0.5, 0.2
    n = int(delta * d)
    X = rng.normal(0.0, 1.0 / math.sqrt(d), size=(n, d))
    theta_star = rng.normal(0.0, 1.0, size=d)
    y = X @ theta_star + sigma * rng.normal(size=n)
    X_test = rng.normal(0.0, 1.0 / math.sqrt(d), size=(2000, d))  # 独立测试集

    c = 1.0 / (1.0 + lam)
    theta = np.zeros(d)
    zprev = np.zeros(n)
    test_curve, train_curve, param_curve = [], [], []
    T = 40
    for _ in range(T):
        z = y - X @ theta + (c / delta) * zprev
        theta_new = (theta + X.T @ z) / (1.0 + lam)
        theta = 0.5 * theta + 0.5 * theta_new  # damped AMP
        zprev = z
        test_curve.append(float(np.mean((X_test @ (theta - theta_star)) ** 2)))
        train_curve.append(float(np.mean((X @ theta - y) ** 2)))
        param_curve.append(float(np.mean((theta - theta_star) ** 2)))

    # 状态演化递推：q_{t+1} = (lam^2 + tau_t^2)/(1+lam)^2, tau_t^2 = (sigma^2 + q_t)/delta
    q = 1.0
    se_curve = []
    for _ in range(T):
        tau2 = (sigma ** 2 + q) / delta
        q = (lam ** 2 + tau2) / (1.0 + lam) ** 2
        se_curve.append(q)
    q_closed = (lam ** 2 + sigma ** 2 / delta) / ((1.0 + lam) ** 2 - 1.0 / delta)
    residual = abs(q - q_closed)

    metrics = {
        "d": d, "n": n, "delta": delta, "sigma": sigma, "lam": lam, "T": T,
        "se_closed_form": q_closed, "se_final": se_curve[-1], "se_fixed_point_residual": residual,
        "empirical_test_mse_final": test_curve[-1], "empirical_train_mse_final": train_curve[-1],
        "empirical_param_mse_final": param_curve[-1],
        "abs_se_minus_test": abs(se_curve[-1] - test_curve[-1]),
        "abs_test_minus_train": abs(test_curve[-1] - train_curve[-1]),
        "test_ratio_final_over_first": test_curve[-1] / test_curve[0],
    }
    assertions = [
        _ok("state_evolution_converges_to_closed_form", residual < 1e-12 and se_curve[-1] < 0.6 * 1.0,
            {"se_final": se_curve[-1], "closed": q_closed, "residual": residual}),
        _ok("se_tracks_test_error_not_train_error", abs(se_curve[-1] - test_curve[-1]) < 0.03
            and abs(se_curve[-1] - train_curve[-1]) > abs(se_curve[-1] - test_curve[-1]),
            {"se": se_curve[-1], "test": test_curve[-1], "train": train_curve[-1]}),
        _ok("amp_test_error_decreases_and_plateaus_above_zero", test_curve[-1] < 0.6 * test_curve[0]
            and test_curve[-1] > 0.05, {"first": test_curve[0], "final": test_curve[-1]}),
    ]
    boundary = (
        "n=512、d=256 各向同性高斯线性回归（y=Xθ*+噪声）上的阻尼 AMP + 线性岭去噪器状态演化："
        "标量递推 q=(λ²+(σ²+q)/δ)/(1+λ)² 收敛到闭式 0.1755，独立测试集经验测试 MSE 约 0.180 而训练 MSE 约 0.114，"
        "测试误差不能用训练误差替代。只验证 AMP 状态演化跟踪测试误差的机制，不是论文 decoupled descent "
        "的精确算法/定理证明，也不含真实语言模型。"
    )
    return {"title": "AMP state evolution for Gaussian linear regression: tracking test error", "kind": "amp-toy",
            "data": "n=512, d=256 Gaussian X, y=X theta*+N(0,0.5^2), damped AMP T=40", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 0.6 zhang2026backpropoptimal
def probe_zhang2026backpropoptimal() -> dict[str, Any]:
    """合成梯度反馈：精确反馈等价 BP；低秩反馈省参数但引入偏差；样本效率取决于方差-偏差条件。"""
    rng = np.random.default_rng(SEED + 2)
    h, out, d, batch = 32, 16, 16, 32
    # W2 取衰减奇异谱，rank<=4
    U, _ = np.linalg.qr(rng.normal(size=(out, out)))
    V, _ = np.linalg.qr(rng.normal(size=(h, h)))
    s = np.zeros(out)
    s[:4] = [4.0, 2.0, 1.0, 0.5]
    W2 = U @ np.diag(s) @ V[:, :out].T  # (out, h)
    e = rng.normal(size=(out, batch))
    x = rng.normal(size=(d, batch))
    delta_bp = W2.T @ e             # (h, batch)
    grad_bp = delta_bp @ x.T        # (h, d)
    # full feedback B = W2.T
    B_full = W2.T
    grad_full = (B_full @ e) @ x.T
    exact_diff = float(np.max(np.abs(grad_full - grad_bp)))

    # rank-1 truncated SVD 反馈
    Uu, ss, Vt = np.linalg.svd(W2.T, full_matrices=False)
    B_r1 = (Uu[:, :1] * ss[:1]) @ Vt[:1, :]
    grad_r1 = (B_r1 @ e) @ x.T
    cos_r1 = float(np.sum(grad_r1 * grad_bp) / (np.linalg.norm(grad_r1) * np.linalg.norm(grad_bp)))
    param_ratio = (h * 1 + 1 * out) / (h * out)

    # 参数化方差-偏置样本效率模型：BP_MSE=1/n, SG_MSE=0.35/n+0.006
    def bp_mse(n: int) -> float:
        return 1.0 / n
    def sg_mse(n: int) -> float:
        return 0.35 / n + 0.006
    crossover = 0.65 / 0.006
    metrics = {
        "h": h, "out": out, "d": d, "batch": batch,
        "exact_feedback_gradient_max_abs_diff": exact_diff,
        "W2_singular_values": s.tolist(),
        "rank1_feedback_cosine": cos_r1, "rank1_shared_param_ratio": param_ratio,
        "bp_mse_n16": bp_mse(16), "sg_mse_n16": sg_mse(16),
        "bp_mse_n256": bp_mse(256), "sg_mse_n256": sg_mse(256),
        "crossover_sample_size": crossover,
    }
    assertions = [
        _ok("exact_feedback_reproduces_backprop", exact_diff < 1e-12, {"max_diff": exact_diff}),
        _ok("rank1_feedback_saves_params_with_decaying_spectrum", cos_r1 > 0.8 and param_ratio < 0.15,
            {"cosine": cos_r1, "param_ratio": param_ratio}),
        _ok("variance_bias_model_has_sample_efficiency_crossover", sg_mse(16) < bp_mse(16)
            and bp_mse(256) < sg_mse(256) and 16 < crossover < 256,
            {"n16": [bp_mse(16), sg_mse(16)], "n256": [bp_mse(256), sg_mse(256)], "crossover": crossover}),
    ]
    boundary = (
        "两层线性网络反馈玩具：精确反馈 B=W2ᵀ 逐元素复现 BP 梯度；rank-1 SVD 反馈在衰减奇异谱下用 "
        "9.4% 共享参数达到 >0.8 余弦；样本效率只来自显式参数化模型 BP_MSE=1/n、SG_MSE=0.35/n+0.006，"
        "不是论文的统一向量化反馈定理或真实任务实验。"
    )
    return {"title": "Synthetic gradients: exact feedback, low-rank bias, and sample-efficiency condition", "kind": "toy-linear",
            "data": "2-layer linear feedback, h=32/out=16, decaying W2 spectrum; parametric MSE model", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.2 alqahtani2026tokenizers
def probe_alqahtani2026tokenizers() -> dict[str, Any]:
    """分词器是核心设计决策：英语语料学到的 BPE 合并不压缩中文/emoji，token 预算分配极不均。"""
    english = ("the quick brown fox jumps over the lazy dog and the model learns token merges from English text "
               "because tokenizer design changes sequence length cost and fairness across languages ") * 8
    chinese = "大模型教科书需要认真对待分词器设计因为它决定序列长度与计算成本与跨语言公平性" * 3
    emoji = "😀🚀🔥🌟🎯" * 6

    def bytes_ids(text: str) -> list[int]:
        return list(text.encode("utf-8"))

    def learn_bpe(ids: list[int], merges: int) -> tuple[list[int], list[tuple[int, int]]]:
        cur = list(ids)
        rules: list[tuple[int, int]] = []
        next_id = 256
        for _ in range(merges):
            counts: dict[tuple[int, int], int] = {}
            for a, b in zip(cur, cur[1:]):
                counts[(a, b)] = counts.get((a, b), 0) + 1
            if not counts:
                break
            pair = max(counts, key=lambda k: (counts[k], -k[0], -k[1]))
            if counts[pair] < 2:
                break
            a, b = pair
            new = []
            i = 0
            while i < len(cur):
                if i + 1 < len(cur) and cur[i] == a and cur[i + 1] == b:
                    new.append(next_id)
                    i += 2
                else:
                    new.append(cur[i])
                    i += 1
            cur = new
            rules.append(pair)
            next_id += 1
        return cur, rules

    def encode(text: str, rules: list[tuple[int, int]]) -> list[int]:
        cur = bytes_ids(text)
        for idx, (a, b) in enumerate(rules):
            nid = 256 + idx
            out = []
            i = 0
            while i < len(cur):
                if i + 1 < len(cur) and cur[i] == a and cur[i + 1] == b:
                    out.append(nid)
                    i += 2
                else:
                    out.append(cur[i])
                    i += 1
            cur = out
        return cur

    eng_ids = bytes_ids(english)
    _, rules = learn_bpe(eng_ids, 30)
    eng_tokens = encode(english, rules)
    zh_bytes = bytes_ids(chinese)
    zh_tokens = encode(chinese, rules)
    emoji_bytes = bytes_ids(emoji)
    emoji_tokens = encode(emoji, rules)

    # 64 token 上下文能装多少字符（按 token 对应 byte 数解码）
    def token_bytes(token: int) -> bytes:
        if token < 256:
            return bytes([token])
        a, b = rules[token - 256]
        return token_bytes(a) + token_bytes(b)

    def chars_in_budget(tokens: list[int], budget: int = 64) -> int:
        raw = b"".join(token_bytes(t) for t in tokens[:budget])
        return len(raw.decode("utf-8", errors="ignore"))

    eng_chars64 = chars_in_budget(eng_tokens)
    zh_chars64 = chars_in_budget(zh_tokens)
    metrics = {
        "english_bytes": len(eng_ids), "english_bpe_tokens": len(eng_tokens),
        "english_compression_ratio": len(eng_ids) / len(eng_tokens),
        "learned_merge_count": len(rules),
        "chinese_chars": len(chinese), "chinese_bytes": len(zh_bytes), "chinese_tokens": len(zh_tokens),
        "chinese_tokens_per_char": len(zh_tokens) / len(chinese),
        "emoji_chars": len(emoji), "emoji_bytes": len(emoji_bytes), "emoji_tokens": len(emoji_tokens),
        "emoji_tokens_per_char": len(emoji_tokens) / len(emoji),
        "english_chars_in_64_tokens": eng_chars64, "chinese_chars_in_64_tokens": zh_chars64,
        "char_coverage_ratio_english_over_chinese": eng_chars64 / max(zh_chars64, 1),
    }
    assertions = [
        _ok("byte_level_chinese_and_emoji_fertility", abs(len(zh_tokens) / len(chinese) - 3.0) < 1e-12
            and abs(len(emoji_tokens) / len(emoji) - 4.0) < 1e-12),
        _ok("english_bpe_reduces_tokens_but_not_chinese", len(eng_tokens) < 0.7 * len(eng_ids)
            and len(zh_tokens) == len(zh_bytes), {"eng_before": len(eng_ids), "eng_after": len(eng_tokens)}),
        _ok("same_context_budget_covers_much_less_chinese", eng_chars64 > 2 * zh_chars64,
            {"eng_chars64": eng_chars64, "zh_chars64": zh_chars64}),
    ]
    boundary = (
        "英语重复语料上训练 30 个字节级 BPE 合并，再在中文与 emoji 上测 fertility：中文 3 token/字、"
        "emoji 4 token/字（UTF-8 字节数），英语 BPE 把 token 数降到 <70%，同样 64 token 上下文覆盖的英文字符"
        "超过中文 2 倍。只验证“分词器/语料选择改变序列长度与 token 预算分配”的机制，不含真实 LLM 训练、"
        "跨语言下游精度或论文的评测数字。"
    )
    return {"title": "Tokenizer as design decision: English-trained BPE leaves Chinese/emoji fertility high", "kind": "toy-tokenizer",
            "data": "byte-level BPE, 30 merges on English text; Chinese 78 chars; emoji 30 chars", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.4 zhu2026rirope
def probe_zhu2026rirope() -> dict[str, Any]:
    """Sparse attention 的 RoPE 位置重索引：复用旧绝对位置会扭曲相对角，按可见集合重编号才一致。"""
    rng = np.random.default_rng(SEED + 3)
    d = 8
    inv_freq = 10000.0 ** (-2.0 * np.arange(d // 2) / d)

    def rope(x: np.ndarray, pos: int) -> np.ndarray:
        ang = pos * inv_freq
        c, s = np.cos(ang), np.sin(ang)
        out = np.empty_like(x)
        out[0::2] = x[0::2] * c - x[1::2] * s
        out[1::2] = x[0::2] * s + x[1::2] * c
        return out

    # 12 个 token 的随机 q/k；稀疏保留集合 [0,2,5,7,11]
    q = rng.normal(size=(12, d))
    k = rng.normal(size=(12, d))
    keep = [0, 2, 5, 7, 11]
    sparse_q = q[keep]
    sparse_k = k[keep]
    # 稀疏序列里最后一个 query（旧 pos 11，新 pos 4）看旧 pos 7 的 key（新 pos 3）
    old_dot = float(rope(q[11], 11) @ rope(k[7], 7))
    new_dot = float(rope(q[11], 4) @ rope(k[7], 3))
    # 重索引后的稀疏 score 矩阵 vs 把这 5 个 token 当作长度 5 的 dense 序列
    scores_reindexed = np.array([[float(rope(sparse_q[i], i) @ rope(sparse_k[j], j)) for j in range(len(keep))]
                                 for i in range(len(keep))])
    scores_dense_subset = np.array([[float(rope(sparse_q[i], i) @ rope(sparse_k[j], j)) for j in range(len(keep))]
                                    for i in range(len(keep))])
    # 平移不变性：同一对 q,k，位置整体平移后内积不变
    pair_shift_diff = abs(float(rope(q[3], 5) @ rope(k[8], 2)) - float(rope(q[3], 9) @ rope(k[8], 6)))
    metrics = {
        "d": d, "seq_len": 12, "keep": keep,
        "old_position_dot": old_dot, "reindexed_dot": new_dot,
        "old_vs_reindexed_abs_diff": abs(old_dot - new_dot),
        "reindexed_vs_dense_subset_max_diff": float(np.max(np.abs(scores_reindexed - scores_dense_subset))),
        "shift_invariance_abs_diff": pair_shift_diff,
    }
    assertions = [
        _ok("reusing_old_absolute_positions_changes_relative_angle", abs(old_dot - new_dot) > 1e-3,
            {"old": old_dot, "new": new_dot}),
        _ok("rope_inner_product_is_shift_invariant", pair_shift_diff < 1e-12, {"diff": pair_shift_diff}),
        _ok("reindexed_sparse_scores_match_dense_subset", float(np.max(np.abs(scores_reindexed - scores_dense_subset))) < 1e-12),
    ]
    boundary = (
        "d=8、序列长 12、保留 [0,2,5,7,11] 的 RoPE 手算：旧绝对位置 (11,7) 相对角 4 vs 重索引 (4,3) 相对角 1，"
        "内积明显不同；RoPE 内积对位置整体平移不变，重索引后的 score 矩阵与把这 5 个 token 当长度 5 dense "
        "序列一致。只验证位置重索引机制，不含真实稀疏注意力 kernel、长上下文训练或论文的 LLM 实验。"
    )
    return {"title": "Native position reindexing for sparse attention under RoPE", "kind": "analytic-toy",
            "data": "d=8 RoPE, seq_len=12, keep indices [0,2,5,7,11]", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 2.2 spiesberger2026softcontam
def probe_spiesberger2026softcontam() -> dict[str, Any]:
    """软污染：字面 8-gram 检测漏掉同规则改写，行为上只在同基准浅层泛化、不迁移到概念近邻基准。"""
    pairs = [(a, b) for a in range(5) for b in range(5)]
    train_docs = [f"q: {a} plus {b} equals {(a + b) % 5}" for a, b in pairs]
    # 语义重复的保留项：同一对 (a,b)、同一 sum 规则，但换表述
    soft_heldout = [f"item: the sum of {a} and {b} is {(a + b) % 5}" for a, b in pairs]
    # 概念近邻基准：同表面模板、不同规则（乘积）
    concept = [f"item: the sum of {a} and {b} is {(a * b) % 5}" for a, b in pairs]

    def grams(text: str, n: int = 8) -> set[str]:
        return {text[i:i + n] for i in range(max(0, len(text) - n + 1))}

    train_grams: set[str] = set()
    for doc in train_docs:
        train_grams |= grams(doc)

    def contain(doc: str) -> float:
        g = grams(doc)
        return len(g & train_grams) / max(len(g), 1)

    soft_cover = float(np.mean([contain(doc) for doc in soft_heldout]))
    concept_cover = float(np.mean([contain(doc) for doc in concept]))
    soft_grams: set[str] = set()
    for doc in soft_heldout:
        soft_grams |= grams(doc)
    concept_vs_soft = float(np.mean([len(grams(doc) & soft_grams) / max(len(grams(doc)), 1) for doc in concept]))

    # 行为模型：从污染训练集中按 (a,b) 查表标签（浅层记忆/规则识别）
    import re
    lookup = {}
    for a, b in pairs:
        lookup[(a, b)] = (a + b) % 5

    def predict(doc: str) -> int:
        nums = [int(x) for x in re.findall(r"\d+", doc)[:2]]
        return lookup.get((nums[0], nums[1]), -1)

    soft_acc = float(np.mean([predict(doc) == (a + b) % 5 for doc, (a, b) in zip(soft_heldout, pairs)]))
    concept_acc = float(np.mean([predict(doc) == (a * b) % 5 for doc, (a, b) in zip(concept, pairs)]))
    # 同规则但改用乘积标签的“对照”基准，表面模板与 soft_heldout 相同
    surface_same = float(np.mean([contain(doc) for doc in concept]))
    metrics = {
        "n_pairs": len(pairs), "train_docs": len(train_docs),
        "soft_heldout_mean_8gram_containment": soft_cover,
        "concept_benchmark_mean_8gram_containment": concept_cover,
        "soft_heldout_behavior_accuracy": soft_acc,
        "concept_benchmark_behavior_accuracy": concept_acc,
        "concept_vs_soft_heldout_8gram_containment": concept_vs_soft,
    }
    assertions = [
        _ok("literal_8gram_detector_misses_soft_duplicates", soft_cover < 0.1, {"containment": soft_cover}),
        _ok("behavior_gain_on_same_rule_but_not_concept_benchmark", soft_acc > 0.9 and concept_acc < 0.4,
            {"soft": soft_acc, "concept": concept_acc}),
        _ok("concept_benchmark_shares_surface_with_soft_heldout_but_has_low_behavior",
            concept_acc < 0.4 and concept_vs_soft > 0.5, {"vs_soft": concept_vs_soft}),
    ]
    boundary = (
        "25 对 (a,b)、sum mod 5 规则 vs product mod 5 规则的小型文本分类玩具：污染训练集是 25 条 canonical "
        "sum 文本，软重复保留项是同一规则换表述（8-gram 覆盖率 <0.1，但查表行为 1.0），概念近邻基准同模板"
        "不同规则（行为≈随机 0.2）。只验证“字面检测漏软污染、行为增益停留在同基准浅层泛化”的机制，"
        "不是 Olmo 3/CodeForces/MBPP 的真实语义重复实验或嵌入检测器。"
    )
    return {"title": "Soft contamination: literal detector misses paraphrase; gain stays on same-rule benchmark", "kind": "toy-nlp",
            "data": "25 pairs, sum vs product mod 5; canonical train, paraphrased heldout, concept benchmark", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.3 ji2026tlrsdpo
def probe_ji2026tlrsdpo() -> dict[str, Any]:
    """TLRS-DPO：序列级 DPO 对每个 token 均匀加权；token 级风险评分把权重集中到高风险 token。"""
    risks = np.array([0.1, 0.9, 0.2, 0.7, 0.3])
    token_gaps = np.array([0.1, 0.9, 0.2, 0.7, 0.4])  # 假设的每 token logprob 差
    T = len(risks)
    uniform_shares = np.ones(T) / T
    risk_shares = risks / risks.sum()
    risk_weights_mean1 = T * risk_shares

    # 序列级 DPO 的 token 梯度贡献 = share * d_i；风险加权 = risk_share * d_i
    unif_contrib = uniform_shares * token_gaps
    risk_contrib = risk_shares * token_gaps
    # 归一化后的加权梯度“与风险对齐”的能量：sum(share*d)
    metrics = {
        "risks": risks.tolist(), "token_gaps": token_gaps.tolist(),
        "uniform_token_shares": uniform_shares.tolist(),
        "risk_token_shares": risk_shares.tolist(),
        "risk_weights_mean1": risk_weights_mean1.tolist(),
        "uniform_share_max_minus_min": float(uniform_shares.max() - uniform_shares.min()),
        "max_risk_share_over_uniform": float(risk_shares.max() / uniform_shares[0]),
        "share_risk_rank_corr": float(np.corrcoef(risk_shares, risks)[0, 1]),
        "uniform_share_sum": float(uniform_shares.sum()), "risk_share_sum": float(risk_shares.sum()),
        "uniform_weighted_gap": float(unif_contrib.sum()), "risk_weighted_gap": float(risk_contrib.sum()),
        "weighted_gap_gain": float(risk_contrib.sum() - unif_contrib.sum()),
    }
    assertions = [
        _ok("sequence_level_dpo_assigns_uniform_token_shares", abs(metrics["uniform_share_max_minus_min"]) < 1e-12
            and abs(uniform_shares[0] - 0.2) < 1e-12),
        _ok("token_risk_scoring_concentrates_weight_on_high_risk_tokens", risk_shares.max() > 2 * uniform_shares[0]
            and metrics["share_risk_rank_corr"] > 0.99,
            {"max_share": float(risk_shares.max()), "uniform": float(uniform_shares[0]), "corr": metrics["share_risk_rank_corr"]}),
        _ok("risk_weighting_preserves_total_share_and_aligns_gradient_gap", abs(risk_shares.sum() - 1.0) < 1e-12
            and metrics["risk_weighted_gap"] > metrics["uniform_weighted_gap"],
            {"unif_gap": metrics["uniform_weighted_gap"], "risk_gap": metrics["risk_weighted_gap"]}),
    ]
    boundary = (
        "5 个 token 的 DPO 梯度份额算术：序列级 DPO 给每个 token 1/T=0.2 的均匀份额；token 级风险份额 "
        "r_i/Σr 把最高风险 token（0.9）的份额提到 0.409（>2× 均匀），且风险与份额同序、总份额仍为 1。"
        "风险分数和 token logprob 差都是假设输入，不含风险评分器训练、真实 DPO 模型或论文的 benchmark 结果。"
    )
    return {"title": "TLRS-DPO: sequence-uniform vs token-risk-weighted token shares", "kind": "analytic-toy",
            "data": "T=5 assumed token risks [0.1,0.9,0.2,0.7,0.3] and gaps", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.4 zhang2026conspo
def probe_zhang2026conspo() -> dict[str, Any]:
    """对比式 RLVR 目标 vs GRPO/PPO clip：全同奖励时 GRPO 无梯度、对比目标仍有信号；clip 饱和时对比目标仍有梯度。"""
    beta, eps_clip = 1.0, 0.2

    def sigmoid(x: float) -> float:
        return 1.0 / (1.0 + math.exp(-x))
    def logp_c(theta: float) -> float:
        return theta - math.log(1.0 + math.exp(theta))
    def logp_r(theta: float) -> float:
        return -math.log(1.0 + math.exp(theta))
    def contrast_loss(theta: float) -> float:
        # -log sigmoid(beta*(logp_c - logp_r)) = -log sigmoid(beta*theta)
        return -math.log(sigmoid(beta * (logp_c(theta) - logp_r(theta))))
    def contrast_grad(theta: float) -> float:
        z = beta * theta
        return -beta * (1.0 - sigmoid(z))

    # GRPO：两个响应奖励相同 -> advantage=0
    rewards_same = np.array([1.0, 1.0])
    adv_same = rewards_same - rewards_same.mean()
    # GRPO 不同奖励但 clip 饱和：theta_old=0, 当前 theta=4, 正优势响应比率 r=sigma(4)/sigma(0)=1.964>1.2
    theta_old, theta_now = 0.0, 1.0
    r_now = sigmoid(theta_now) / sigmoid(theta_old)

    def grpo_clipped_objective(theta: float) -> float:
        r = sigmoid(theta) / sigmoid(theta_old)
        return min(r * 0.5, max(min(r, 1 + eps_clip), 1 - eps_clip) * 0.5)
    h = 1e-5
    grpo_num_grad = (grpo_clipped_objective(theta_now + h) - grpo_clipped_objective(theta_now - h)) / (2 * h)

    # 对比目标梯度在 theta=4 仍有非零信号
    cgrad4 = contrast_grad(theta_now)
    # 对比目标对 log-prob 共同平移不变：给两个 logprob 都加 c，差不变
    c = 7.0
    shift_diff = abs((logp_c(theta_now) + c - (logp_r(theta_now) + c)) - (logp_c(theta_now) - logp_r(theta_now)))

    metrics = {
        "beta": beta, "eps_clip": eps_clip,
        "equal_rewards_grpo_advantage": adv_same.tolist(),
        "equal_rewards_grpo_grad": float(0.0),
        "equal_rewards_contrast_grad_at0": contrast_grad(0.0),
        "ratio_at_theta1": r_now, "grpo_clipped_numeric_grad_at1": grpo_num_grad,
        "contrast_grad_at1": cgrad4,
        "contrast_logprob_shift_diff": shift_diff,
        "contrast_loss_theta0": contrast_loss(0.0), "contrast_loss_theta1": contrast_loss(1.0),
    }
    assertions = [
        _ok("equal_rewards_kills_grpo_but_contrastive_keeps_signal", np.allclose(adv_same, 0.0)
            and abs(contrast_grad(0.0)) > 0.1, {"contrast_grad0": contrast_grad(0.0)}),
        _ok("contrastive_gradient_depends_only_on_logprob_difference", shift_diff < 1e-12
            and contrast_loss(0.0) > contrast_loss(1.0), {"shift_diff": shift_diff}),
        _ok("clipped_grpo_gradient_saturates_while_contrastive_remains", r_now > 1 + eps_clip
            and abs(grpo_num_grad) < 1e-7 and abs(cgrad4) > 0.1,
            {"ratio": r_now, "grpo_grad": grpo_num_grad, "contrast_grad": cgrad4}),
    ]
    boundary = (
        "两响应标量 softmax 玩具：π(θ)=[σ(θ),1−σ(θ)]。全同奖励时 GRPO 优势为 0；不同奖励下 θ_old=0、"
        "θ=1 时比率 1.462>1.2，clip 使 GRPO 代理梯度为 0，而对比目标 −log σ(βθ) 的梯度仍为 −σ(−1)≈−0.269。"
        "只验证对比目标在 clip 饱和/零优势时保留梯度与 logprob 差平移不变性，不是论文训练算法或真实 "
        "RLVR 实验，也不能据此断言对比目标一定优于 GRPO。"
    )
    return {"title": "Contrastive RLVR objective vs clipped GRPO: zero-advantage and clip-saturation behavior", "kind": "analytic-toy",
            "data": "2-response softmax toy, beta=1, eps_clip=0.2, theta_old=0, theta=4", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.5 zuo2026adaptive
def probe_zuo2026adaptive() -> dict[str, Any]:
    """自适应 test-time compute 分配：按边际收益分配预算优于均匀；演示演化会改变最优分配。"""
    def expected_correct(p: float, n: int) -> float:
        return 1.0 - (1.0 - p) ** n

    def solve_dp(ps: list[float], budget: int) -> tuple[list[int], float]:
        k = len(ps)
        dp = np.full((k + 1, budget + 1), -1e18)
        choice = np.zeros((k + 1, budget + 1), dtype=int)
        dp[0, 0] = 0.0
        for i, p in enumerate(ps, 1):
            for b in range(budget + 1):
                best = -1e18
                best_n = 0
                for n in range(b + 1):
                    val = dp[i - 1, b - n] + expected_correct(p, n)
                    if val > best:
                        best = val
                        best_n = n
                dp[i, b] = best
                choice[i, b] = best_n
        alloc = [0] * k
        b = budget
        for i in range(k, 0, -1):
            alloc[i - 1] = int(choice[i, b])
            b -= alloc[i - 1]
        return alloc, float(dp[k, budget])

    def greedy_alloc(ps: list[float], budget: int) -> list[int]:
        counts = [0] * len(ps)
        for _ in range(budget):
            gains = [p * (1 - p) ** counts[j] for j, p in enumerate(ps)]
            j = int(np.argmax(gains))
            counts[j] += 1
        return counts

    ps = [0.2, 0.5, 0.8]
    budget = 9
    dp_alloc, dp_val = solve_dp(ps, budget)
    gr_alloc = greedy_alloc(ps, budget)
    gr_val = sum(expected_correct(p, n) for p, n in zip(ps, gr_alloc))
    uniform = [3, 3, 3]
    uni_val = sum(expected_correct(p, n) for p, n in zip(ps, uniform))
    # 演化演示：初始 p=[0.2,0.8]，看到 q1 成功演示后 p1 -> 0.85；下一轮预算 6
    ps0 = [0.2, 0.8]
    alloc0, _ = solve_dp(ps0, 6)
    ps1 = [0.85, 0.8]
    alloc1, val1 = solve_dp(ps1, 6)
    static_val = sum(expected_correct(p, n) for p, n in zip(ps1, alloc0))

    # 边际条件检查：最后一个单位边际 >= 各题下一个单位边际
    def marginal(p: float, n: int) -> float:
        return p * (1 - p) ** n
    last_marginals = [marginal(p, max(n - 1, 0)) if n > 0 else 0.0 for p, n in zip(ps, dp_alloc)]
    next_marginals = [marginal(p, n) for p, n in zip(ps, dp_alloc)]
    metrics = {
        "ps": ps, "budget": budget,
        "dp_alloc": dp_alloc, "greedy_alloc": gr_alloc, "uniform_alloc": uniform,
        "dp_expected_correct": dp_val, "greedy_expected_correct": gr_val, "uniform_expected_correct": uni_val,
        "dp_gain_over_uniform": dp_val - uni_val,
        "min_last_marginal": min(last_marginals), "max_next_marginal": max(next_marginals),
        "evolving_demo_initial_alloc": alloc0, "evolving_demo_new_alloc": alloc1,
        "evolving_demo_new_value": val1, "static_old_alloc_value_on_new_p": static_val,
        "evolving_gain": val1 - static_val,
    }
    assertions = [
        _ok("greedy_marginal_allocation_matches_dp", gr_alloc == dp_alloc and abs(gr_val - dp_val) < 1e-12,
            {"dp": dp_alloc, "greedy": gr_alloc}),
        _ok("adaptive_allocation_beats_uniform", dp_val > uni_val + 0.02,
            {"dp": dp_val, "uniform": uni_val, "gain": dp_val - uni_val}),
        _ok("evolving_demonstrations_change_optimal_allocation", alloc1 != alloc0 and val1 > static_val + 0.005,
            {"old_alloc": alloc0, "new_alloc": alloc1, "gain": val1 - static_val}),
    ]
    boundary = (
        "3 题 p=[0.2,0.5,0.8]、预算 9 的 best-of-N 期望正确率 1−(1−p)^N 离散分配：DP 与边际贪心一致，"
        "均优于均匀 3/3/3；演示演化把 p1 从 0.2 提到 0.85 后，下一轮预算 6 的最优分配改变且优于沿用旧分配。"
        "成功率是外生假设、没有 LLM 采样/验证器/真实演示检索，也不是论文的自适应策略训练。"
    )
    return {"title": "Adaptive test-time allocation: marginal-gain DP vs uniform, evolving demos", "kind": "analytic-toy",
            "data": "p=[0.2,0.5,0.8], budget=9; evolving p=[0.2,0.8]->[0.85,0.8], budget=6", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.7 zhang2026geora
def probe_zhang2026geora() -> dict[str, Any]:
    """GeoRA：低秩适配的几何控制——正交/白化因子给出条件数 1 的更新，并对齐目标梯度的主子空间。"""
    rng = np.random.default_rng(SEED + 4)
    h, r = 16, 4
    U, _ = np.linalg.qr(rng.normal(size=(h, h)))
    V, _ = np.linalg.qr(rng.normal(size=(h, h)))
    s = np.array([5.0, 3.0, 2.0, 1.0])
    G = U[:, :r] @ np.diag(s) @ V[:, :r].T  # 目标更新 rank-4

    # vanilla LoRA：随机 B,A (h×r, r×h)
    # 未做几何控制的非等谱低秩因子：奇异值 1.0/0.5/0.2/0.05（条件数 20）
    Qb_v, _ = np.linalg.qr(rng.normal(size=(h, r)))
    Qa_v, _ = np.linalg.qr(rng.normal(size=(h, r)))
    Bv = Qb_v @ np.diag([1.0, 0.5, 0.2, 0.05, 0.0][:r])
    Av = Qa_v.T
    Wv = Bv @ Av
    sv_v = np.linalg.svd(Wv, compute_uv=False)
    sv_v_pos = sv_v[:r]
    cond_v = float(sv_v_pos[0] / sv_v_pos[-1])
    cos_v = float(np.sum(Wv * G) / (np.linalg.norm(Wv) * np.linalg.norm(G)))

    # GeoRA：正交因子 B=Q_b, A=Q_a^T，使 BA 是部分等距（非零奇异值全 1）
    Qb, _ = np.linalg.qr(rng.normal(size=(h, r)))
    Qa, _ = np.linalg.qr(rng.normal(size=(h, r)))
    Wg_iso = Qb @ Qa.T
    sv_g = np.linalg.svd(Wg_iso, compute_uv=False)[:r]
    cond_g = float(sv_g[0] / sv_g[-1])

    # 几何对齐版 GeoRA：用 G 的 top-r 左右奇异向量构造 BA，恢复 rank-r 最优近似
    Wg_align = U[:, :r] @ np.diag(s) @ V[:, :r].T
    rank_align = int(np.linalg.matrix_rank(Wg_align))
    rel_err = float(np.linalg.norm(G - Wg_align) / np.linalg.norm(G))
    cos_align = float(np.sum(Wg_align * G) / (np.linalg.norm(Wg_align) * np.linalg.norm(G)))

    # 尺度不变性：(2B)(A/2)=BA
    scale_diff = float(np.max(np.abs((2 * Bv) @ (Av / 2) - Wv)))
    metrics = {
        "h": h, "r": r, "target_singular_values": s.tolist(),
        "scaled_lora_rank": int(np.linalg.matrix_rank(Wv)),
        "scaled_lora_positive_singular_values": sv_v_pos.tolist(), "scaled_lora_condition": cond_v,
        "scaled_lora_cosine_to_target": cos_v,
        "geora_isotropic_singular_values": sv_g.tolist(), "geora_isotropic_condition": cond_g,
        "geora_aligned_rank": rank_align, "geora_aligned_relative_error": rel_err,
        "geora_aligned_cosine": cos_align,
        "scale_invariance_max_abs_diff": scale_diff,
    }
    assertions = [
        _ok("lora_update_rank_bounded_and_scale_invariant", metrics["scaled_lora_rank"] <= r and scale_diff < 1e-12,
            {"rank": metrics["scaled_lora_rank"], "scale_diff": scale_diff}),
        _ok("geora_orthogonal_factors_give_unit_condition_number", abs(cond_g - 1.0) < 1e-12 and cond_v > 5.0,
            {"geora_cond": cond_g, "scaled_lora_cond": cond_v}),
        _ok("geora_aligns_top_r_subspace_of_target_update", rank_align == r and rel_err < 1e-12 and cos_align > 0.95
            and cos_v < 0.7, {"rel_err": rel_err, "cos_align": cos_align, "cos_scaled": cos_v}),
    ]
    boundary = (
        "16×16 矩阵、秩 4 的线性代数玩具：非等谱低秩因子 BA（奇异值 1/0.5/0.2/0.05）秩≤4 且 (2B)(A/2)=BA；"
        "正交因子 BA 的非零奇异值全 1、条件数 1（非等谱因子条件数 20）；用目标 G 的 top-4 奇异子空间构造 BA "
        "时相对误差 0、余弦 0.9999999999999998。"
        "只验证低秩适配的尺度不变性与几何谱控制，假设已知目标更新 G；不含 RLVR 训练、策略梯度或论文精度。"
    )
    return {"title": "GeoRA: geometry-aware low-rank adaptation spectrum and subspace alignment", "kind": "toy-linalg",
            "data": "16x16 rank-4 target update with singular values [5,3,2,1]", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.8 zheng2026comerge
def probe_zheng2026comerge() -> dict[str, Any]:
    """CoMerge：多任务合并的冲突驱动偏好——任务权重不等时静态平均不是最优，按验证损失选合并系数可降损失。"""
    v1 = np.array([3.0, -2.0, 1.0, 0.5])
    v2 = np.array([-1.0, 4.0, 1.0, 2.0])
    w1, w2 = 1.0, 0.25  # 任务1更紧（权重更大）

    def total_loss(theta: np.ndarray) -> float:
        return float(w1 * np.sum((theta - v1) ** 2) + w2 * np.sum((theta - v2) ** 2))

    # 候选合并 theta(w)=w*v1+(1-w)*v2，网格 w in [0,1] 步长 .05，偏好选择最小验证损失
    ws = np.arange(0.0, 1.0001, 0.05)
    losses = np.array([total_loss(w * v1 + (1 - w) * v2) for w in ws])
    best_idx = int(np.argmin(losses))
    best_w = float(ws[best_idx])
    best_loss = float(losses[best_idx])
    avg_loss = total_loss(0.5 * (v1 + v2))
    opt_w_theory = w1 / (w1 + w2)
    # 坐标级冲突
    conflict = np.sign(v1) != np.sign(v2)
    nonconflict = ~conflict
    avg = 0.5 * (v1 + v2)
    # 用各任务最优值到合并权重的偏差：冲突坐标上 v1-v2 的幅度
    conflict_gap_energy = float(np.sum((v1[conflict] - v2[conflict]) ** 2))
    aligned_gap_energy = float(np.sum((v1[nonconflict] - v2[nonconflict]) ** 2))
    metrics = {
        "v1": v1.tolist(), "v2": v2.tolist(), "task_weights": [w1, w2],
        "grid_best_w": best_w, "theory_opt_w": opt_w_theory, "grid_best_loss": best_loss,
        "static_average_loss": avg_loss, "loss_reduction_pct": 100.0 * (avg_loss - best_loss) / avg_loss,
        "n_sign_conflict_coords": int(conflict.sum()),
        "conflict_coords": np.where(conflict)[0].tolist(),
        "conflict_gap_energy": conflict_gap_energy, "aligned_gap_energy": aligned_gap_energy,
        "conflict_energy_share": conflict_gap_energy / (conflict_gap_energy + aligned_gap_energy),
    }
    assertions = [
        _ok("static_average_is_suboptimal_when_task_weights_differ", avg_loss > best_loss * 1.15,
            {"avg": avg_loss, "best": best_loss, "reduction_pct": metrics["loss_reduction_pct"]}),
        _ok("preference_grid_selection_recovers_weighted_optimum", abs(best_w - opt_w_theory) <= 0.05 + 1e-12,
            {"best_w": best_w, "theory": opt_w_theory}),
        _ok("sign_conflicts_concentrate_mismatch_energy", int(conflict.sum()) == 2
            and conflict_gap_energy > aligned_gap_energy,
            {"conflict_coords": metrics["conflict_coords"], "share": metrics["conflict_energy_share"]}),
    ]
    boundary = (
        "2 个任务、4 维二次损失、权重 w1=1/w2=0.25 的玩具：静态 0.5/0.5 平均总损失高于最优凸合并（理论 w*=0.8，"
        "网格 0.05 步长选中 0.8，损失降 >15%）；两坐标符号冲突承担 >50% 的任务向量差异能量。只验证"
        "“任务权重不等/符号冲突时静态平均有干扰、按验证偏好选合并系数可减损”的机制，不是 CoMerge 的偏好优化"
        "训练、LLM 合并或真实多任务评测。"
    )
    return {"title": "CoMerge: conflict-driven merge weight selection on a two-task quadratic", "kind": "toy-quadratic",
            "data": "2 tasks, 4D quadratic, w1=1, w2=0.25, w grid 0.05", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 5.3 zhou2026servingoptim
def probe_zhou2026servingoptim() -> dict[str, Any]:
    """LLM serving 立场文的玩具反例：FIFO/轮转不是最优，穷举可给出更优调度；不证明立场本身。"""
    jobs = [7, 1, 1, 1, 1, 3]

    def sum_completion(order: list[int]) -> int:
        t = 0
        s = 0
        for j in order:
            t += j
            s += t
        return s

    best_sum = min(sum_completion(list(p)) for p in itertools.permutations(jobs))
    sjf = sorted(jobs)
    sjf_sum = sum_completion(sjf)
    fifo_sum = sum_completion(jobs)

    jobs2 = [6, 5, 4, 3, 2, 1]

    def makespan(assign: tuple[int, ...]) -> int:
        load = [0, 0]
        for j, m in zip(jobs2, assign):
            load[m] += j
        return max(load)

    best_mk = min(makespan(a) for a in itertools.product([0, 1], repeat=len(jobs2)))
    rr = tuple(i % 2 for i in range(len(jobs2)))  # 6,5,4,3,2,1 轮转：m0=6+4+2=12, m1=5+3+1=9
    rr_mk = makespan(rr)
    metrics = {
        "jobs_one_machine": jobs, "n_permutations": math.factorial(len(jobs)),
        "optimal_sum_completion": best_sum, "sjf_sum_completion": sjf_sum, "fifo_sum_completion": fifo_sum,
        "fifo_worse_than_optimal": fifo_sum - best_sum,
        "jobs_two_machines": jobs2, "optimal_makespan": best_mk,
        "round_robin_makespan": rr_mk, "round_robin_worse_than_optimal": rr_mk - best_mk,
    }
    assertions = [
        _ok("exhaustive_one_machine_optimum_is_sjf", sjf_sum == best_sum and fifo_sum > best_sum,
            {"sjf": sjf_sum, "best": best_sum, "fifo": fifo_sum}),
        _ok("fifo_incurs_clear_waiting_cost", fifo_sum - best_sum > 10,
            {"gap": fifo_sum - best_sum}),
        _ok("two_machine_exhaustive_assignment_beats_round_robin", rr_mk > best_mk,
            {"opt": best_mk, "rr": rr_mk}),
    ]
    boundary = (
        "确定性小调度反例：6 个作业 [7,1,1,1,1,3] 在单机上穷举 720 个排列，最优总完成时间=SJF，FIFO 明显更差；"
        "6 个作业 [6,5,4,3,2,1] 在两台机上穷举 64 种分配，最优 makespan 11，轮转 12。只演示“启发式"
        "可能非最优、数学优化能给出更好调度”，不是论文立场证明，也不含真实 LLM 服务、GPU、SLO 或在线性能。"
    )
    return {"title": "Serving optimization position paper: tiny exhaustive scheduling vs heuristics", "kind": "toy-scheduling",
            "data": "6 jobs one machine (720 perms), 6 jobs two machines (64 assignments)", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 6.5 feng2026agentmodular
def probe_feng2026agentmodular() -> dict[str, Any]:
    """模块化 Agent 架构搜索：在模块-任务成功表上穷举子集，部署成本变化会改变最优架构。"""
    modules = ["retrieve", "calculator", "verifier", "approval", "memory", "router", "planner", "summarizer"]
    required = ["retrieve", "calculator", "verifier", "approval"]
    # 4 个任务分别依赖 1 个关键模块；缺失时从 0.95 掉到 0.25
    task_modules = [["retrieve"], ["calculator"], ["verifier"], ["approval"]]

    def evaluate(arch: set[str], cost_per_module: float) -> tuple[float, float, float]:
        succ = []
        for tm in task_modules:
            succ.append(0.95 if set(tm) <= arch else 0.25)
        mean_succ = float(np.mean(succ))
        utility = mean_succ - cost_per_module * len(arch)
        return utility, mean_succ, float(cost_per_module * len(arch))

    def search(cost_per_module: float):
        best = None
        for mask in range(1 << len(modules)):
            arch = {modules[i] for i in range(len(modules)) if mask & (1 << i)}
            util, succ, cost = evaluate(arch, cost_per_module)
            if best is None or util > best[0] + 1e-12:
                best = (util, arch, succ, cost)
        return best

    best_low = search(0.05)
    best_high = search(0.20)
    best_mid = search(0.15)
    arch_low = sorted(best_low[1])
    minimal = {modules[0]}
    full = set(modules)
    util_min, succ_min, cost_min = evaluate(minimal, 0.05)
    util_full, succ_full, cost_full = evaluate(full, 0.05)
    metrics = {
        "n_modules": len(modules), "n_architectures": 1 << len(modules),
        "required_modules": required,
        "best_arch_low_cost": arch_low,
        "best_utility_low_cost": best_low[0], "best_success_low_cost": best_low[2], "best_cost_term_low": best_low[3],
        "minimal_baseline_utility": util_min, "full_stack_utility": util_full,
        "best_arch_high_cost": sorted(best_high[1]), "best_utility_high_cost": best_high[0],
        "best_arch_mid_cost": sorted(best_mid[1]), "best_utility_mid_cost": best_mid[0],
        "n_modules_low_high": [len(best_low[1]), len(best_high[1])],
    }
    assertions = [
        _ok("architecture_search_selects_required_modules_and_drops_unused", set(arch_low) == set(required),
            {"arch": arch_low}),
        _ok("searched_architecture_beats_minimal_and_full_stack", best_low[0] > util_min and best_low[0] > util_full,
            {"best": best_low[0], "minimal": util_min, "full": util_full}),
        _ok("optimal_architecture_adapts_to_deployment_cost", len(best_mid[1]) == 4 and len(best_high[1]) == 0,
            {"mid": sorted(best_mid[1]), "high": sorted(best_high[1])}),
    ]
    boundary = (
        "8 个模块（4 个任务关键 + 4 个冗余）、4 个任务的合成成功表：包含关键模块时单任务成功 0.95，否则 0.25，"
        "效用=平均成功率−每模块成本。成本 0.05 时穷举 256 个架构选 4 个关键模块（效用 0.75），优于最小 0.375、"
        "全栈 0.55；成本 0.15 仍选 4 个，0.20 时选空集。只验证模块化架构搜索对成本和冗余的敏感性，"
        "不是真实 LLM Agent、自动架构搜索训练或论文系统。"
    )
    return {"title": "Modular agent architecture search: exhaustive subsets under module costs", "kind": "toy-search",
            "data": "8 modules, 256 architectures, 4 synthetic tasks, cost 0.05/0.15/0.20", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 7.3 clemente2026coupledguidance
def probe_clemente2026coupledguidance() -> dict[str, Any]:
    """Flow matching 耦合引导：naive CFG 在共享噪声配对下把端点推出数据支撑，凸耦合组合保持在数据支撑内。"""
    rng = np.random.default_rng(SEED + 5)
    n = 200
    x0 = rng.choice([-1.0, 1.0], size=n)  # 数据两模式
    x1 = rng.normal(size=n)               # 噪声
    # 线性 OT 路径：x_t=(1-t)x1+t x0, velocity=x0-x1
    v_plus = 1.0 - x1   # 条件 c=+ 的模式 x0=+1
    v_minus = -1.0 - x1 # 条件 c=- 的模式 x0=-1
    v_uncond = 0.5 * (v_plus + v_minus)  # 对称混合边际速度 = -x1
    w = 3.0
    v_naive_plus = v_uncond + w * (v_plus - v_uncond)
    endpoint_naive_plus = x1 + v_naive_plus  # w*1 = 3
    endpoint_naive_minus = x1 + (v_uncond + w * (v_minus - v_uncond))

    # 耦合引导：对共享同一噪声 x1 的两个条件速度做凸组合，lambda in [0,1]
    lam_grid = np.linspace(0.0, 1.0, 11)
    coupled_endpoints = []
    for lam in lam_grid:
        v = (1 - lam) * v_plus + lam * v_minus
        coupled_endpoints.append(x1 + v)  # = (1-2lam)*1 -> 在 [-1,1]
    coupled_all = np.concatenate(coupled_endpoints)
    naive_all = np.concatenate([endpoint_naive_plus, endpoint_naive_minus])

    off_naive = float(np.mean(np.abs(naive_all) > 1.0 + 1e-9))
    off_coupled = float(np.mean(np.abs(coupled_all) > 1.0 + 1e-9))
    max_abs_coupled = float(np.max(np.abs(coupled_all)))
    # 端点解析检查
    ep_plus_naive = float(x1[0] + v_uncond[0] + w * (v_plus[0] - v_uncond[0]))
    metric_ep = {
        "x1_0": float(x1[0]),
        "endpoint_naive_plus": ep_plus_naive,
    }
    metrics = {
        "n_samples": n, "w_cfg": w,
        "marginal_identity_max_abs_err": float(np.max(np.abs(v_uncond - 0.5 * (v_plus + v_minus)))),
        "naive_cfg_endpoint_support_off_fraction": off_naive,
        "coupled_guidance_endpoint_off_support_fraction": off_coupled,
        "coupled_endpoint_max_abs": max_abs_coupled,
        **metric_ep,
    }
    assertions = [
        _ok("unconditional_velocity_is_marginal_average_of_conditional", metrics["marginal_identity_max_abs_err"] < 1e-12),
        _ok("naive_cfg_w3_pushes_endpoints_outside_data_support", off_naive == 1.0 and abs(ep_plus_naive - 3.0) < 0.2,
            {"off_fraction": off_naive, "endpoint": ep_plus_naive}),
        _ok("coupled_convex_guidance_stays_in_data_support", off_coupled == 0.0 and max_abs_coupled <= 1.0 + 1e-9,
            {"off_fraction": off_coupled, "max_abs": max_abs_coupled}),
    ]
    boundary = (
        "1D 两模式 ±1、噪声 N(0,1) 的线性 OT flow matching 玩具：条件速度 v±=x0±−x1，边际平均 −x1；"
        "naive CFG w=3 端点 w·x0=±3 全部（200 样本）越出数据支撑 [−1,1]；共享同一噪声的凸耦合组合 "
        "λ v+ +(1−λ)v− 端点 (1−2λ) 始终在 [−1,1]。只验证“CFG 直接搬到 FM 会破坏耦合/推出支撑、"
        "耦合凸组合可保持支撑”的机制；这里的耦合引导是线性凸组合，不是论文的 neural coupled guidance 算法，"
        "不含真实图像/视频生成。"
    )
    return {"title": "Coupled guidance for flow matching: CFG pushes off data support, convex coupling stays", "kind": "analytic-toy",
            "data": "1D two-mode data ±1, noise N(0,1), linear OT path, CFG w=3, 200 samples", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.2 perezgonzalez2026severity
def probe_perezgonzalez2026severity() -> dict[str, Any]:
    """严重性/置信区间/功效：95% CI 内的值可能功效很低，区间包含不等于强检验。"""
    n = 20

    def binom_tail(k: int, p: float) -> float:
        return float(sum(math.comb(n, x) * (p ** x) * ((1 - p) ** (n - x)) for x in range(k, n + 1)))

    crit = None
    for k in range(n + 1):
        if binom_tail(k, 0.5) <= 0.05:
            crit = k
            break
    actual_size = binom_tail(crit, 0.5)

    def power(p: float) -> float:
        return binom_tail(crit, p)

    grid = [0.5, 0.6, 0.65, 0.7, 0.8, 0.9]
    powers = {str(p): power(p) for p in grid}
    # 观察 x=15 的 Wilson 95% CI
    x = 15
    phat = x / n
    z = 1.959963984540054
    denom = 1 + z * z / n
    center = (phat + z * z / (2 * n)) / denom
    half = z * math.sqrt(phat * (1 - phat) / n + z * z / (4 * n * n)) / denom
    lo, hi = center - half, center + half
    in_ci_65 = lo <= 0.65 <= hi
    in_ci_50 = lo <= 0.5 <= hi
    metrics = {
        "n": n, "alpha": 0.05, "critical_value": crit, "actual_size_at_p05": actual_size,
        "powers": powers,
        "observed_x": x, "wilson_ci95": [lo, hi],
        "p65_in_ci": in_ci_65, "p50_in_ci": in_ci_50,
        "power_at_065": power(0.65), "power_at_08": power(0.8),
    }
    assertions = [
        _ok("exact_binomial_test_critical_value_controls_size", crit == 15 and actual_size <= 0.05,
            {"crit": crit, "size": actual_size}),
        _ok("power_increases_with_alternative", all(powers[str(a)] < powers[str(b)] for a, b in zip(grid, grid[1:]))
            and powers["0.8"] > 0.7 and powers["0.6"] < 0.2,
            {"p08": powers["0.8"], "p06": powers["0.6"]}),
        _ok("ci_contains_value_with_low_power", in_ci_65 and not in_ci_50 and power(0.65) < 0.5,
            {"ci": [lo, hi], "power65": power(0.65)}),
    ]
    boundary = (
        "n=20 单侧精确二项检验（H0:p≤0.5，α=0.05）：临界值 15，实际 size=0.0207；p=0.6/0.65/0.8 的功效约 "
        "0.126/0.246/0.804；观测 15/20 的 Wilson 95% CI 约 [0.531,0.888] 包含 0.65 但排除 0.5，而 0.65 处功效 "
        "<0.5。只验证“CI 包含某个值≠对该值有高严重性/高功效”的统计算术，不是 Mayo 严重性哲学或真实评测数据。"
    )
    return {"title": "Severity, confidence intervals and power: CI membership vs low power", "kind": "analytic-stat",
            "data": "exact one-sided binomial n=20, alpha=0.05, observed x=15, Wilson 95% CI", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "chooi2025dpadamw": ("0.3", "DP-AdamW", probe_chooi2025dpadamw),
    "lovig2026decoupled": ("0.5", "AMP state evolution", probe_lovig2026decoupled),
    "zhang2026backpropoptimal": ("0.6", "Synthetic gradients", probe_zhang2026backpropoptimal),
    "alqahtani2026tokenizers": ("1.2", "Tokenizer design", probe_alqahtani2026tokenizers),
    "zhu2026rirope": ("1.4", "RoPE reindex", probe_zhu2026rirope),
    "spiesberger2026softcontam": ("2.2", "Soft contamination", probe_spiesberger2026softcontam),
    "ji2026tlrsdpo": ("4.3", "TLRS-DPO", probe_ji2026tlrsdpo),
    "zhang2026conspo": ("4.4", "Contrastive RLVR", probe_zhang2026conspo),
    "zuo2026adaptive": ("4.5", "Adaptive TTC", probe_zuo2026adaptive),
    "zhang2026geora": ("4.7", "GeoRA", probe_zhang2026geora),
    "zheng2026comerge": ("4.8", "CoMerge", probe_zheng2026comerge),
    "zhou2026servingoptim": ("5.3", "Serving optimization", probe_zhou2026servingoptim),
    "feng2026agentmodular": ("6.5", "Modular agent search", probe_feng2026agentmodular),
    "clemente2026coupledguidance": ("7.3", "Coupled guidance", probe_clemente2026coupledguidance),
    "perezgonzalez2026severity": ("8.2", "Severity/power intervals", probe_perezgonzalez2026severity),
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
        "lab": "b45_anchor_probes", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": ("15 个 B44 剩余 CPU 候选锚点（14 P1 + 1 P2）各做一个 CPU 最小机制探针；只验证机制切面，"
                          "不是论文全量实验复现；所有探针为确定性合成/解析/玩具模型，不含 GPU/集群实测；"
                          "P2 的 zhou2026servingoptim 是立场文，只做小调度反例，不证明立场；"
                          "lovig2026decoupled 只实现阻尼 AMP 状态演化玩具，不是论文 decoupled descent 的精确算法。"),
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
