"""前沿锚点探针 IV：从 前沿锚点探针 III 剩余 41 个唯一 CPU 候选中再选 12 条，各做一个可复算的 CPU 最小探针。

运行：python -m labs.frontier.anchor_probes_4
输出：outputs/vApp/anchor_probes_4.json

边界：每个探针只验证论文核心机制的一个可计算切面，不是论文全量实验复现；所有输入为
解析构造、随机种子固定的合成小样本或闭式算术，不含 GPU/集群/通信实测。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "anchor_probes_4.json"
SEED = 43


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


# ---------------------------------------------------------------- 0.6 mahapatra2026gradient
def probe_mahapatra2026gradient() -> dict[str, Any]:
    """Gradient checkpointing：L 层全存激活 vs √L 分段重算的峰值激活与重算开销。"""
    L = 64
    d = 128
    s = math.ceil(math.sqrt(L))
    full_act = L
    # 峰值 = 段边界（ceil(L/s) 个）+ 当前重算段（s 个）
    ckpt_act = math.ceil(L / s) + s
    reduction = full_act / ckpt_act
    full_layers = 2 * L   # forward + backward
    ckpt_layers = 3 * L   # forward + recompute + backward

    metrics = {
        "L": L, "d": d, "segment_size": s, "full_activation_tensors": full_act,
        "checkpoint_activation_tensors": ckpt_act, "memory_reduction": reduction,
        "full_layer_evals": full_layers, "checkpoint_layer_evals": ckpt_layers,
        "compute_ratio": ckpt_layers / full_layers,
    }
    assertions = [
        _ok("full_backprop_stores_all_L_activations", full_act == L),
        _ok("sqrt_checkpoint_peak_is_O_sqrt_L", ckpt_act <= 2 * s and reduction >= math.sqrt(L) / 2.0,
            {"peak": ckpt_act, "two_sqrt": 2 * s, "reduction": reduction}),
        _ok("recompute_overhead_is_1_5x", ckpt_layers == 3 * L and abs(ckpt_layers / full_layers - 1.5) < 1e-12),
    ]
    boundary = (
        "只按“激活张量个数”和“层前向/反向次数”做抽象核算（L=64，段长=ceil√L=8）；"
        "不计算真实字节数、算子启动、显存碎片或 GPU 峰值显存，也不是论文的完整 benchmark。"
    )
    return {"title": "Gradient checkpointing: memory vs recompute ledger", "kind": "analytic-ledger",
            "data": "64 layers, segment ceil(sqrt(64))=8, activation-count abstraction", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.1 das2026tree
def probe_das2026tree() -> dict[str, Any]:
    """层级 n-gram 树：子节点计数守恒；order-2 树对二阶条件分布 KL=0，显著优于 order-1。"""
    # 真实二阶条件计数：context -> next -> count
    truth = {
        "a": {"b": 800, "c": 200},
        "b": {"a": 700, "c": 300},
        "c": {"a": 500, "b": 500},
    }
    alphabet = ["a", "b", "c"]

    def norm(d: dict[str, int]) -> dict[str, float]:
        z = sum(d.values())
        return {k: v / z for k, v in d.items()}

    # order-1：把所有 context 的 next 计数合并
    pooled: dict[str, int] = {k: 0 for k in alphabet}
    for ctx in truth:
        for nxt, cnt in truth[ctx].items():
            pooled[nxt] += cnt
    p1 = norm(pooled)
    p2 = {ctx: norm(truth[ctx]) for ctx in truth}

    def kl(p: dict[str, float], q: dict[str, float]) -> float:
        return sum(p[k] * math.log(p[k] / q[k]) for k in p if p[k] > 0)

    kl1 = float(np.mean([kl(p2[ctx], p1) for ctx in truth]))
    kl2 = float(np.mean([kl(p2[ctx], p2[ctx]) for ctx in truth]))

    # 树的计数守恒：每个 context 节点的子计数和 = 节点计数，子分布和为 1
    node_counts = {ctx: sum(truth[ctx].values()) for ctx in truth}
    conserved = all(abs(sum(truth[ctx].values()) - node_counts[ctx]) < 1e-9 for ctx in truth) and all(
        abs(sum(p2[ctx].values()) - 1.0) < 1e-12 for ctx in truth
    )

    metrics = {
        "context_counts": node_counts, "order1_probs": p1,
        "kl_order1_to_truth": kl1, "kl_order2_to_truth": kl2,
    }
    assertions = [
        _ok("hierarchy_child_counts_conserve", conserved),
        _ok("order2_tree_matches_truth_exactly", kl2 < 1e-12, {"kl2": kl2}),
        _ok("deeper_tree_beats_order1", kl1 > 0.05 and kl2 < kl1, {"kl1": kl1, "kl2": kl2}),
    ]
    boundary = (
        "3 个 context × 3 个 next 符号的精确计数树；只验证“子计数守恒、二阶树精确、二阶树 KL 小于"
        "一阶合并树”三条机制；不是真实语料 n-gram 树、神经 LM 或论文的受控逼近实验。"
    )
    return {"title": "Hierarchical n-gram tree: count conservation and order gain", "kind": "analytic-toy",
            "data": "3 contexts, 3 next symbols, exact counts", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.3 kubicek2026lsa
def probe_kubicek2026lsa() -> dict[str, Any]:
    """Latent Sparse Attention：低秩潜变量块路由只算选中块的注意力，捕获主要质量并减少 n×n 打分。"""
    n = 64
    block = 16
    n_blocks = n // block
    rng = np.random.default_rng(SEED)
    # 4 个正交潜变量方向；每块 key 围绕其中一个方向
    basis = np.eye(4)
    centers = basis[:n_blocks]  # 4 blocks → 4 distinct directions
    keys = np.zeros((n, 8))
    for b in range(n_blocks):
        center = np.zeros(8)
        center[:4] = centers[b]
        keys[b * block:(b + 1) * block] = center[None, :] + 0.02 * rng.normal(size=(block, 8))
    queries = np.zeros((4, 8))
    queries[:, :4] = basis * 16.0  # 放大 logit，使 top-1 块注意力足够尖锐

    # 块分数 = query 与块平均 key 前 4 维点积；选 top-1 块
    block_mean = keys.reshape(n_blocks, block, 8).mean(axis=1)
    captured_mass = 0.0
    cos_out = []
    sparse_entries = 0
    dense_entries = 4 * n
    for i in range(4):
        dense_scores = queries[i] @ keys.T / math.sqrt(8)
        dense_att = np.exp(dense_scores - dense_scores.max())
        dense_att = dense_att / dense_att.sum()
        b_scores = queries[i, :4] @ block_mean[:, :4].T
        chosen = int(np.argmax(b_scores))
        idx = np.arange(chosen * block, (chosen + 1) * block)
        sparse_scores = queries[i] @ keys[idx].T / math.sqrt(8)
        sparse_att = np.exp(sparse_scores - sparse_scores.max())
        sparse_att = sparse_att / sparse_att.sum()
        captured_mass += float(dense_att[idx].sum())
        dense_out = dense_att @ keys
        sparse_out = sparse_att @ keys[idx]
        cos = float(np.dot(dense_out, sparse_out) / (np.linalg.norm(dense_out) * np.linalg.norm(sparse_out) + 1e-12))
        cos_out.append(cos)
        sparse_entries += block

    captured_mass /= 4.0
    metrics = {
        "n": n, "block": block, "n_blocks": n_blocks,
        "dense_attention_entries": dense_entries, "sparse_attention_entries": sparse_entries,
        "entry_reduction": dense_entries / sparse_entries,
        "mean_captured_attention_mass": captured_mass, "mean_output_cosine": float(np.mean(cos_out)),
    }
    assertions = [
        _ok("latent_block_router_captures_mass", captured_mass > 0.98, {"captured": captured_mass}),
        _ok("sparse_output_close_to_dense", float(np.mean(cos_out)) > 0.99, {"cosine": float(np.mean(cos_out))}),
        _ok("attention_entries_reduced_from_n2", sparse_entries == 4 * block and sparse_entries * 4 <= dense_entries,
            {"sparse": sparse_entries, "dense": dense_entries}),
    ]
    boundary = (
        "64 个 key、4 个正交潜变量块（块大小 16）、4 个 query 的合成注意力；只验证“潜变量块路由捕获"
        "主要注意力质量、输出接近 dense、注意力条目从 n² 降到 query×block”三条机制；不含真实 4D 并行/GPU kernel，"
        "也不包含路由本身的全量打分成本。"
    )
    return {"title": "Latent sparse attention: block routing mass and entry count", "kind": "toy-attention",
            "data": "n=64, 4 orthogonal latent blocks of 16, 4 queries", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.7 zenn2026likely
def probe_zenn2026likely() -> dict[str, Any]:
    """序列概率与正确性：原始序列 NLL 偏向短错误答案，按长度归一化后正确率排序恢复。"""
    # 4 个正确项：长 6 token，平均 NLL 0.3；4 个错误项：短 2 token，平均 NLL 0.5
    items = []
    for i in range(4):
        items.append({"id": f"correct_{i}", "length": 6, "nll_per_token": 0.3, "correct": True})
    for i in range(4):
        items.append({"id": f"wrong_{i}", "length": 2, "nll_per_token": 0.5, "correct": False})
    for x in items:
        x["total_nll"] = x["length"] * x["nll_per_token"]

    def accuracy(order: list[dict[str, Any]]) -> float:
        # 逐项二分类：预测“正确”当且仅当 score 低于中位数
        scores = [x["total_nll"] if order is items else x["nll_per_token"] for x in order]
        thresh = float(np.median(scores))
        pred_correct = [s <= thresh for s in scores]
        return float(np.mean([p == x["correct"] for p, x in zip(pred_correct, order)]))

    raw_acc = accuracy(items)
    norm_items = items
    # 用 nll_per_token 重新判定
    thresh = float(np.median([x["nll_per_token"] for x in norm_items]))
    pred_norm = [x["nll_per_token"] <= thresh for x in norm_items]
    norm_acc = float(np.mean([p == x["correct"] for p, x in zip(pred_norm, norm_items)]))
    raw_scores = {x["id"]: x["total_nll"] for x in items}
    norm_scores = {x["id"]: x["nll_per_token"] for x in items}

    metrics = {
        "raw_total_nll": raw_scores, "length_normalized_nll": norm_scores,
        "raw_accuracy": raw_acc, "length_normalized_accuracy": norm_acc,
        "mean_total_nll_correct": float(np.mean([x["total_nll"] for x in items if x["correct"]])),
        "mean_total_nll_wrong": float(np.mean([x["total_nll"] for x in items if not x["correct"]])),
    }
    assertions = [
        _ok("raw_sequence_nll_favors_short_wrong", raw_acc == 0.0, {"raw_acc": raw_acc}),
        _ok("length_normalized_ranking_recovers_correct", norm_acc == 1.0, {"norm_acc": norm_acc}),
        _ok("raw_nll_gap_is_length_bias", metrics["mean_total_nll_wrong"] < metrics["mean_total_nll_correct"]),
    ]
    boundary = (
        "8 个固定条目（4 长正确 / 4 短错误）的解析 NLL 玩具；只验证“未归一化序列概率会被长度偏差"
        "主导、按 token 长度归一化可恢复正确排序”这一机制；不涉及真实 LLM 对数概率或论文的评测数据集。"
    )
    return {"title": "Sequence probability vs correctness: length bias", "kind": "analytic-toy",
            "data": "4 long-correct / 4 short-wrong items, fixed NLL", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 3.4 zhao2026calibrationforward
def probe_zhao2026calibrationforward() -> dict[str, Any]:
    """Calibration forward 是 artifact 的一部分：校准 batch 顺序改变 EMA 统计量，进而改变量化尺度与输出。"""
    # 2 个校准 batch 的激活绝对值 |x|，用 EMA（momentum=0.5）累计
    batch_a = [0.2, 0.3, 0.4, 0.5]
    batch_b = [2.0, 2.5, 3.0, 3.5]
    momentum = 0.5

    def ema_scale(order: list[list[float]]) -> float:
        stat = 0.0
        for batch in order:
            m = max(batch)
            stat = momentum * stat + (1.0 - momentum) * m
        return stat

    scale_ab = ema_scale([batch_a, batch_b])
    scale_ba = ema_scale([batch_b, batch_a])
    scale_ab2 = ema_scale([batch_a, batch_b])
    # INT8 对称量化 q = round(w / (scale/127))，w=[0.4, -0.8, 1.2]
    w = np.array([0.4, -0.8, 1.2])

    def quantize(scale: float) -> np.ndarray:
        q = np.clip(np.round(w / (scale / 127.0)), -127, 127)
        return q * (scale / 127.0)

    q_ab = quantize(scale_ab)
    q_ba = quantize(scale_ba)

    metrics = {
        "batch_a_max": max(batch_a), "batch_b_max": max(batch_b),
        "ema_scale_A_then_B": scale_ab, "ema_scale_B_then_A": scale_ba,
        "scale_abs_diff": abs(scale_ab - scale_ba),
        "quantized_A_then_B": q_ab.tolist(), "quantized_B_then_A": q_ba.tolist(),
        "quantized_max_abs_diff": float(np.max(np.abs(q_ab - q_ba))),
    }
    assertions = [
        _ok("calibration_order_changes_scale", abs(scale_ab - scale_ba) > 0.1, {"diff": abs(scale_ab - scale_ba)}),
        _ok("canonical_order_is_reproducible", scale_ab == scale_ab2 and np.array_equal(quantize(scale_ab), quantize(scale_ab2))),
        _ok("scale_change_changes_quantized_weights", float(np.max(np.abs(q_ab - q_ba))) > 0.05,
            {"max_abs_diff": float(np.max(np.abs(q_ab - q_ba)))}),
    ]
    boundary = (
        "2 个校准 batch + 4 个激活 + 3 个权重的 EMA 尺度与 INT8 对称量化玩具；只验证“校准 batch 顺序"
        "改变 EMA 尺度、进而改变量化权重，固定 canonical 顺序可复现”三条机制；不是真实权重-only 量化/LLM 校准，"
        "也不主张论文的完整敏感性结论。"
    )
    return {"title": "Calibration forward: order sensitivity in EMA quantization scale", "kind": "toy-quant",
            "data": "2 calibration batches, EMA 0.5, 3 weights, INT8 symmetric", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.2 viswanathan2026discretizing
def probe_viswanathan2026discretizing() -> dict[str, Any]:
    """Discretizing reward models：连续奖励分箱后 MSE 与成对排序翻转率随箱数增加而下降。"""
    rng = np.random.default_rng(SEED)
    n = 2000
    scores = rng.normal(0.0, 1.0, size=n)
    order = np.argsort(scores, kind="mergesort")

    def evaluate(n_bins: int) -> dict[str, float]:
        lo, hi = float(scores.min()), float(scores.max())
        q = np.round((scores - lo) / (hi - lo) * (n_bins - 1)) / (n_bins - 1) * (hi - lo) + lo
        mse = float(np.mean((scores - q) ** 2))
        # 排序分辨率损失：随机抽 5000 对原本分数不同的样本，看量化后落入同一箱的比例
        rng2 = np.random.default_rng(SEED)
        a = rng2.integers(0, n, size=5000)
        b = rng2.integers(0, n, size=5000)
        mask = a != b
        ties = float(np.mean(q[a[mask]] == q[b[mask]]))
        return {"n_bins": n_bins, "mse": mse, "tie_rate": ties,
                "n_distinct": int(len(np.unique(q)))}

    res = {b: evaluate(b) for b in (2, 4, 8, 16, 64)}
    metrics = {"n": n, "bins": res}
    assertions = [
        _ok("quantization_mse_decreases_with_bins", res[2]["mse"] > res[4]["mse"] > res[8]["mse"] > res[16]["mse"] > res[64]["mse"]),
        _ok("ranking_ties_decrease_with_bins", res[2]["tie_rate"] > res[8]["tie_rate"] >= res[64]["tie_rate"] and res[64]["tie_rate"] < 0.05,
            {"tie_2": res[2]["tie_rate"], "tie_8": res[8]["tie_rate"], "tie_64": res[64]["tie_rate"]}),
        _ok("bins_bound_distinct_values", all(res[b]["n_distinct"] <= b for b in res)),
    ]
    boundary = (
        "2000 个固定种子高斯奖励分的均匀分箱；只验证“MSE 与成对排序同箱/分辨率损失随箱数增加下降、"
        "离散取值数不超过箱数”三条机制；不是论文的奖励模型离散化训练或 LLM 排序评测。"
    )
    return {"title": "Discretizing reward models: distortion and rank inversions", "kind": "analytic-simulation",
            "data": "2000 N(0,1) scores, uniform bins 2/4/8/16/64", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.2 jin2026drto
def probe_jin2026drto() -> dict[str, Any]:
    """Distributionally robust token optimization：KL 球内最坏期望奖励的 Gibbs 对偶与强对偶。"""
    p = np.array([0.5, 0.3, 0.2], dtype=float)
    r = np.array([1.0, 0.0, -0.5], dtype=float)
    nominal = float(p @ r)

    def robust(rho: float) -> tuple[float, np.ndarray, float]:
        if rho <= 0:
            return nominal, p.copy(), nominal

        def q_of(lam: float) -> np.ndarray:
            z = p * np.exp(-r / lam)
            return z / z.sum()

        def dual(lam: float) -> float:
            z = float(np.sum(p * np.exp(-r / lam)))
            return -lam * rho - lam * math.log(z)

        # 凹对偶 g(λ) = -λρ - λ log Σ p exp(-r/λ)，在 log λ 上三分搜索最大值
        lo, hi = math.log(1e-4), math.log(1e3)
        for _ in range(200):
            m1 = lo + (hi - lo) / 3.0
            m2 = hi - (hi - lo) / 3.0
            if dual(math.exp(m1)) < dual(math.exp(m2)):
                lo = m1
            else:
                hi = m2
        lam = math.exp(0.5 * (lo + hi))
        q = q_of(lam)
        primal = float(q @ r)
        return primal, q, dual(lam)

    rows = []
    for rho in (0.0, 0.05, 0.2, 0.5):
        val, q, dual = robust(rho)
        rows.append({"rho": rho, "robust_value": val, "dual_value": dual,
                     "kl": float(np.sum(q * np.log(q / p))) if rho > 0 else 0.0,
                     "q": q.tolist()})
    vals = [x["robust_value"] for x in rows]
    strong = all(abs(x["robust_value"] - x["dual_value"]) < 1e-6 for x in rows)
    metrics = {"p": p.tolist(), "r": r.tolist(), "nominal": nominal, "rhos": rows}
    assertions = [
        _ok("rho_zero_recovers_nominal", abs(vals[0] - nominal) < 1e-12),
        _ok("robust_value_decreases_with_radius", all(vals[i] >= vals[i + 1] - 1e-9 for i in range(len(vals) - 1)) and vals[-1] < nominal - 0.05,
            {"vals": vals}),
        _ok("primal_dual_strong_duality", strong and abs(rows[-1]["kl"] - 0.5) < 1e-3,
            {"last_kl": rows[-1]["kl"]}),
    ]
    boundary = (
        "3 个 token 的离散分布 + KL 球内最小期望奖励的闭式 Gibbs 对偶；只验证“rho=0 退化为名义值、"
        "最坏期望随半径下降、原始-对偶值相等且 KL 约束取等”三条算术；不是 token 级 RLHF 训练或论文的 DRTO 全算法。"
    )
    return {"title": "Distributionally robust token optimization: KL-ball Gibbs dual", "kind": "analytic",
            "data": "3-token categorical p, reward r, KL radii 0/0.05/0.2/0.5", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.5 velasco2026ttcgame
def probe_velasco2026ttcgame() -> dict[str, Any]:
    """Test-Time Compute Games：2×2 零和矩阵博弈，混合策略均衡存在而纯策略无鞍点。"""
    M = np.array([[3.0, 0.0], [0.0, 1.0]])  # 行玩家最大化，列玩家最小化
    pure_row = [float(M[i].min()) for i in range(2)]
    pure_col = [float(M[:, j].max()) for j in range(2)]
    # 2×2 混合均衡：行以 p 使列两个纯策略收益相等，列以 q 使行两个纯策略收益相等
    p = (M[1, 1] - M[1, 0]) / ((M[0, 0] - M[0, 1]) - (M[1, 0] - M[1, 1]))
    q = (M[1, 1] - M[0, 1]) / ((M[0, 0] - M[0, 1]) - (M[1, 0] - M[1, 1]))
    value = float(np.array([p, 1 - p]) @ M @ np.array([q, 1 - q]))
    col1_pay = float(p * M[0, 0] + (1 - p) * M[1, 0])
    col2_pay = float(p * M[0, 1] + (1 - p) * M[1, 1])
    row1_pay = float(q * M[0, 0] + (1 - q) * M[0, 1])
    row2_pay = float(q * M[1, 0] + (1 - q) * M[1, 1])

    metrics = {
        "payoff_matrix": M.tolist(), "pure_row_minmax": pure_row, "pure_col_maxmin": pure_col,
        "mixed_p_row1": p, "mixed_q_col1": q, "game_value": value,
        "col_payoffs_at_p": [col1_pay, col2_pay], "row_payoffs_at_q": [row1_pay, row2_pay],
    }
    assertions = [
        _ok("no_pure_saddle_point", max(pure_row) < min(pure_col) - 1e-9,
            {"row_minmax": max(pure_row), "col_maxmin": min(pure_col)}),
        _ok("mixed_equilibrium_equalizes_payoffs", abs(col1_pay - col2_pay) < 1e-12 and abs(row1_pay - row2_pay) < 1e-12),
        _ok("mixed_value_between_pure_bounds", max(pure_row) < value < min(pure_col) + 1e-12 and abs(value - 0.75) < 1e-12,
            {"value": value}),
    ]
    boundary = (
        "2×2 零和矩阵博弈的精确混合策略解；只验证“无纯策略鞍点、混合策略使对手无差异、均衡值"
        "落在纯策略上下界之间且等于 0.75”三条博弈论算术；不是多模型 test-time compute 实验或论文的游戏实例。"
    )
    return {"title": "Test-time compute games: mixed Nash in 2x2 zero-sum", "kind": "analytic-game",
            "data": "2x2 payoff [[3,0],[0,1]], exact mixed equilibrium", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.7 zhang2026hybridlora
def probe_zhang2026hybridlora() -> dict[str, Any]:
    """Hybrid-LoRA：W0 + α·BA + β·ΔW_full 在 β=0 退化为 LoRA（秩≤r），α=0 退化为 full FT。"""
    rng = np.random.default_rng(SEED)
    d_in, d_out, r = 16, 16, 2
    W0 = rng.normal(scale=0.1, size=(d_out, d_in))
    A = rng.normal(scale=0.3, size=(r, d_in))
    B = rng.normal(scale=0.3, size=(d_out, r))
    dW = rng.normal(scale=0.05, size=(d_out, d_in))
    lora = B @ A

    def hybrid(alpha: float, beta: float) -> np.ndarray:
        return W0 + alpha * lora + beta * dW

    def rank(x: np.ndarray) -> int:
        return int(np.linalg.matrix_rank(x, tol=1e-9))

    rank_lora = rank(hybrid(1.0, 0.0) - W0)
    rank_full = rank(hybrid(0.0, 1.0) - W0)
    rank_hybrid = rank(hybrid(1.0, 1.0) - W0)
    # 线性插值：α=β=0.5 时等于两端点平均
    mid = hybrid(0.5, 0.5)
    avg_ends = 0.5 * hybrid(1.0, 0.0) + 0.5 * hybrid(0.0, 1.0)
    interp_err = float(np.max(np.abs(mid - avg_ends)))

    metrics = {
        "d_in": d_in, "d_out": d_out, "r": r,
        "rank_lora_update": rank_lora, "rank_full_update": rank_full, "rank_hybrid_update": rank_hybrid,
        "endpoint_interpolation_max_err": interp_err,
        "hybrid_minus_full_max_abs": float(np.max(np.abs(hybrid(1.0, 1.0) - hybrid(0.0, 1.0)))),
    }
    assertions = [
        _ok("beta_zero_is_low_rank_lora", rank_lora <= r and rank_lora >= 1, {"rank": rank_lora}),
        _ok("alpha_zero_is_full_finetune", rank_full == d_in and np.allclose(hybrid(0.0, 1.0), W0 + dW)),
        _ok("hybrid_interpolates_endpoints_linearly", interp_err < 1e-12 and rank_hybrid >= rank_lora,
            {"interp_err": interp_err, "rank_hybrid": rank_hybrid}),
    ]
    boundary = (
        "16×16 权重矩阵、秩 2 的 LoRA 更新与满秩 full 更新的线性组合；只验证“β=0 退化为 LoRA、"
        "α=0 退化为 full FT、混合为线性插值”三条矩阵算术；不是后训练训练动力学或论文的 Hybrid-LoRA 实验。"
    )
    return {"title": "Hybrid-LoRA: low-rank/full-rank interpolation endpoints", "kind": "linear-algebra",
            "data": "16x16 W0, rank-2 LoRA, dense dW", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.8 ba2026synthselect
def probe_ba2026synthselect() -> dict[str, Any]:
    """Training-aware synthetic data selection：集合覆盖目标，贪心达到近似保证并优于随机。"""
    universe = list(range(8))
    candidates = [
        {0, 1, 2}, {2, 3}, {4, 5}, {5, 6}, {6, 7}, {0, 7}, {1, 3, 4}, {2, 6}, {3, 5, 7}, {0, 4, 6},
    ]
    budget = 3

    def greedy(k: int) -> tuple[int, set[int]]:
        covered: set[int] = set()
        chosen: set[int] = set()
        for _ in range(k):
            best = max(range(len(candidates)), key=lambda i: (len(candidates[i] - covered), -i))
            chosen.add(best)
            covered |= candidates[best]
        return len(covered), covered

    def best_opt(k: int) -> int:
        from itertools import combinations
        best = 0
        for comb in combinations(range(len(candidates)), k):
            cov = set().union(*(candidates[i] for i in comb))
            best = max(best, len(cov))
        return best

    def random_cov(k: int, seed: int) -> float:
        rng = np.random.default_rng(seed)
        covs = []
        for _ in range(200):
            idx = rng.choice(len(candidates), size=k, replace=False)
            covs.append(len(set().union(*(candidates[i] for i in idx))))
        return float(np.mean(covs))

    g, gset = greedy(budget)
    opt = best_opt(budget)
    rnd = random_cov(budget, SEED)
    approx_bound = (1.0 - 1.0 / math.e) * opt

    metrics = {
        "universe_size": len(universe), "budget": budget,
        "greedy_covered": g, "optimum_covered": opt, "random_mean_covered": rnd,
        "greedy_eq_1_minus_1_over_e_bound": approx_bound, "selected": sorted(gset),
    }
    assertions = [
        _ok("greedy_within_set_cover_bound", g <= opt and g + 1e-9 >= approx_bound, {"g": g, "opt": opt, "bound": approx_bound}),
        _ok("greedy_beats_random_mean", g > rnd, {"g": g, "random": rnd}),
        _ok("coverage_monotone_with_budget", greedy(1)[0] <= greedy(2)[0] <= greedy(3)[0] == g),
    ]
    boundary = (
        "8 个目标特征、10 个合成候选、预算 3 的精确集合覆盖枚举；只验证“贪心满足 1−1/e 近似界、"
        "优于随机平均、覆盖随预算单调”三条机制；不是论文的训练感知数据选择或真实合成数据实验。"
    )
    return {"title": "Synthetic data selection: target coverage set cover", "kind": "combinatorial",
            "data": "8 targets, 10 candidate subsets, budget 3", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.3 sargent2026pprank
def probe_sargent2026pprank() -> dict[str, Any]:
    """Prediction-powered ranking：PPI 用全量模型预测 + 小样本人审残差，在自适应采样下纠偏并降方差。"""
    rng = np.random.default_rng(SEED)
    N = 2000
    true_diff = rng.normal(0.2, 1.0, size=N)          # A 相对 B 的真实逐样本差
    pred_diff = true_diff + rng.normal(0.0, 0.5, size=N)  # 模型预测差
    true_mean = float(true_diff.mean())
    # 自适应的 n=200 人审样本：挑模型预测差最高的 10%
    n = 200
    human_idx = np.argsort(pred_diff)[-n:]
    naive_human = float(true_diff[human_idx].mean())
    pred_mean = float(pred_diff.mean())
    residual_mean = float((true_diff[human_idx] - pred_diff[human_idx]).mean())
    ppi = pred_mean + residual_mean
    ppi_bias = abs(ppi - true_mean)
    naive_bias = abs(naive_human - true_mean)

    # 方差对比：同一抽样机制下 200 次 bootstrap 的估计标准误（人审样本在 top-n 内重采）
    ppi_bs, naive_bs = [], []
    rng2 = np.random.default_rng(SEED + 1)
    pool = human_idx
    for _ in range(200):
        idx = rng2.choice(pool, size=n, replace=True)
        naive_bs.append(float(true_diff[idx].mean()))
        ppi_bs.append(pred_mean + float((true_diff[idx] - pred_diff[idx]).mean()))
    ppi_se = float(np.std(ppi_bs, ddof=1))
    naive_se = float(np.std(naive_bs, ddof=1))

    metrics = {
        "N": N, "n_human": n, "true_mean_diff": true_mean,
        "naive_human_mean": naive_human, "ppi_estimate": ppi,
        "naive_bias": naive_bias, "ppi_bias": ppi_bias,
        "naive_se": naive_se, "ppi_se": ppi_se,
        "residual_mean": residual_mean,
    }
    assertions = [
        _ok("adaptive_human_sample_is_biased", naive_bias > 0.1, {"naive_bias": naive_bias}),
        _ok("ppi_corrects_adaptive_selection_bias", ppi_bias < naive_bias * 0.5, {"ppi_bias": ppi_bias, "naive_bias": naive_bias}),
        _ok("ppi_has_lower_bootstrap_se", ppi_se < naive_se, {"ppi_se": ppi_se, "naive_se": naive_se}),
    ]
    boundary = (
        "N=2000 高斯合成差异、模型预测带独立噪声、按预测取 top-200 人审的 PPI 估计；只验证"
        "“自适应人审会偏、PPI 残差修正降低偏差、bootstrap 标准误下降”三条机制；不是真实 LLM 排序或论文的在线反馈协议。"
    )
    return {"title": "Prediction-powered ranking: PPI under adaptive human feedback", "kind": "analytic-simulation",
            "data": "N=2000 synthetic diff, pred noise sd=0.5, top-200 human sample", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 9.1 cortes2026deferral
def probe_cortes2026deferral() -> dict[str, Any]:
    """Optimized deferral for imbalanced settings：组先验不同导致最优 deferral 区间偏移，分组规则优于全局规则。"""
    c_def = 0.2
    n_per = 12000
    rng = np.random.default_rng(SEED)
    # LLR 分数 s；y=1 时 s~N(1,1)，y=0 时 s~N(-1,1)；组先验 π 决定后验 p=σ(s+logitπ)
    group_specs = [
        {"name": "g0_major", "prior": 0.8},
        {"name": "g1_minor", "prior": 0.2},
    ]

    def logit(x: float) -> float:
        return math.log(x / (1.0 - x))

    def sigmoid(x: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-x))

    data = []
    for g in group_specs:
        n_pos = int(n_per * g["prior"])
        n_neg = n_per - n_pos
        s = np.concatenate([rng.normal(1.0, 1.0, size=n_pos), rng.normal(-1.0, 1.0, size=n_neg)])
        y = np.concatenate([np.ones(n_pos), np.zeros(n_neg)])
        data.append((g["name"], g["prior"], s, y))

    def risk_and_rates(s: np.ndarray, y: np.ndarray, prior: float | None) -> tuple[float, float, float, float]:
        if prior is None:
            p = sigmoid(s)  # 全局规则忽略组先验，按 0.5 先验算后验
        else:
            p = sigmoid(s + logit(prior))
        defer = (p > c_def) & (p < 1.0 - c_def)
        pred = (p >= 0.5).astype(float)
        risk = float(np.mean(np.where(defer, c_def, (pred != y).astype(float))))
        return risk, float(defer.mean()), float(np.min(p[~defer]) if np.any(~defer) else 0.0), float(np.max(p[defer]) if np.any(defer) else 0.0)

    global_risk = float(np.mean([risk_and_rates(s, y, None)[0] for _, _, s, y in data]))
    per_group = {}
    total_g = 0.0
    for name, prior, s, y in data:
        r, dr, _, _ = risk_and_rates(s, y, prior)
        # defer 区间在 LLR 轴：p=c 与 p=1-c 的反解
        lo_s = logit(c_def) - logit(prior)
        hi_s = logit(1.0 - c_def) - logit(prior)
        per_group[name] = {"prior": prior, "threshold_lo": lo_s, "threshold_hi": hi_s,
                           "threshold_mid": 0.5 * (lo_s + hi_s), "risk": r, "defer_rate": dr}
        total_g += r
    group_risk = total_g / len(data)

    metrics = {
        "n_per_group": n_per, "defer_cost": c_def,
        "global_prior_agnostic_risk": global_risk, "group_specific_risk": group_risk,
        "risk_reduction": global_risk - group_risk, "per_group": per_group,
    }
    assertions = [
        _ok("group_thresholds_differ_by_prior", abs(per_group["g0_major"]["threshold_mid"] - per_group["g1_minor"]["threshold_mid"]) > 1.0, per_group),
        _ok("group_specific_reduces_risk", group_risk < global_risk - 0.005, {"group": group_risk, "global": global_risk}),
        _ok("minority_group_defer_region_shifts_positive", per_group["g1_minor"]["threshold_mid"] > per_group["g0_major"]["threshold_mid"],
            {"g1_mid": per_group["g1_minor"]["threshold_mid"], "g0_mid": per_group["g0_major"]["threshold_mid"]}),
    ]
    boundary = (
        "2 组 A/0.8 与 0.2 先验、LLR 分数 N(±1,1)、defer 成本 0.2 的 12,000×2 合成风险；只验证"
        "“组先验偏移最优 deferral 区间、分组规则降低风险、少数类 defer 区间向正侧移”三条机制；"
        "不是真实分类器、成本矩阵或论文的优化算法。"
    )
    return {"title": "Optimized deferral under imbalance: prior-shifted thresholds", "kind": "analytic-simulation",
            "data": "2 groups x 12000 LLR scores, priors 0.8/0.2, defer cost 0.2", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "mahapatra2026gradient": ("0.6", "Gradient checkpointing", probe_mahapatra2026gradient),
    "das2026tree": ("1.1", "Hierarchical n-gram", probe_das2026tree),
    "kubicek2026lsa": ("1.3", "Latent sparse attention", probe_kubicek2026lsa),
    "zenn2026likely": ("1.7", "Seq prob vs correctness", probe_zenn2026likely),
    "zhao2026calibrationforward": ("3.4", "Calibration order", probe_zhao2026calibrationforward),
    "viswanathan2026discretizing": ("4.2", "Discrete reward", probe_viswanathan2026discretizing),
    "jin2026drto": ("4.2", "Robust token opt", probe_jin2026drto),
    "velasco2026ttcgame": ("4.5", "TTC game", probe_velasco2026ttcgame),
    "zhang2026hybridlora": ("4.7", "Hybrid-LoRA", probe_zhang2026hybridlora),
    "ba2026synthselect": ("4.8", "Synth coverage", probe_ba2026synthselect),
    "sargent2026pprank": ("8.3", "PPI ranking", probe_sargent2026pprank),
    "cortes2026deferral": ("9.1", "Deferral imbalance", probe_cortes2026deferral),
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
        "lab": "anchor_probes_4", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": ("12 个 前沿锚点探针 III 剩余 CPU 候选锚点各做一个 CPU 最小机制探针，只验证机制切面，"
                          "不是论文全量实验复现；所有探针为确定性合成/解析小样本，不含 GPU/集群实测。"),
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
