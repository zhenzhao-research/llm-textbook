"""9.1 风控/反欺诈基础工具：PR-AUC、ROC-AUC、重采样先验校正、基线逻辑回归、标签延迟与成本路由。"""
from __future__ import annotations

import numpy as np


def roc_auc(y_true, scores) -> float:
    """秩和 ROC-AUC；正类为 1。"""
    y = np.asarray(y_true, dtype=int); s = np.asarray(scores, dtype=float)
    pos = s[y == 1]; neg = s[y == 0]
    n1, n0 = len(pos), len(neg)
    if n1 == 0 or n0 == 0:
        raise ValueError("需要正负两类样本")
    order = np.argsort(s, kind="mergesort")
    ranks = np.empty(len(s), dtype=float)
    vals = s[order]; i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    pos_mask = y == 1
    return float((ranks[pos_mask].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def pr_auc(y_true, scores) -> float:
    """平均精度（average precision）：Σ (R_n − R_{n−1})·P_n，阈值按分数降序移动。"""
    y = np.asarray(y_true, dtype=int); s = np.asarray(scores, dtype=float)
    if len(y) != len(s):
        raise ValueError("长度不一致")
    total_pos = int((y == 1).sum())
    if total_pos == 0:
        raise ValueError("无正样本")
    order = np.argsort(-s, kind="mergesort")
    ys = y[order]
    tp = np.cumsum(ys); fp = np.cumsum(1 - ys)
    precision = tp / (tp + fp)
    recall = tp / total_pos
    ap = 0.0; prev_r = 0.0
    # 同分数视为一个阈值：只在其最后一项计入 recall 增量
    ss = s[order]
    for i in range(len(ys)):
        if i + 1 < len(ys) and ss[i + 1] == ss[i]:
            continue
        ap += (recall[i] - prev_r) * precision[i]
        prev_r = recall[i]
    return float(ap)


def _sigmoid(z):
    z = np.clip(z, -35, 35)
    return 1.0 / (1.0 + np.exp(-z))


def fit_baseline(X, y, l2: float = 1.0, steps: int = 80, lr: float = 0.5) -> dict:
    """L2 正则逻辑回归（带截距，按特征标准化后梯度下降），返回模型字典。"""
    X = np.asarray(X, dtype=float); y = np.asarray(y, dtype=float)
    if X.ndim != 2 or X.shape[0] != len(y):
        raise ValueError("X 需 [n,d] 且与 y 对齐")
    mean = X.mean(axis=0); std = X.std(axis=0); std[std < 1e-9] = 1.0
    Z = (X - mean) / std
    n, d = Z.shape
    w = np.zeros(d); b = 0.0
    for _ in range(steps):
        p = _sigmoid(Z @ w + b)
        g = (p - y) / n
        gw = Z.T @ g + l2 * w / n
        gb = g.sum()
        w -= lr * gw; b -= lr * gb
    return {"coef": w, "intercept": float(b), "mean": mean, "std": std}


def predict_proba(model: dict, X) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    Z = (X - model["mean"]) / model["std"]
    return _sigmoid(Z @ model["coef"] + model["intercept"])


def logit(p) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


def prior_shift(probs, sample_rate: float, target_rate: float) -> np.ndarray:
    """把在 sample_rate 基率下估计的概率校正到 target_rate 基率（仅改先验 log-odds）。"""
    if not (0 < sample_rate < 1 and 0 < target_rate < 1):
        raise ValueError("基率需在 (0,1)")
    delta = np.log((target_rate / (1 - target_rate)) / (sample_rate / (1 - sample_rate)))
    return _sigmoid(logit(probs) + delta)


def simulate_label_delay(event_times, labels, delays, observation_time: float) -> dict:
    """标签延迟：事件在 event_time 发生，delay 天后 label 才成熟。返回成熟掩码与观察标签（未成熟为 NaN）。"""
    t = np.asarray(event_times, dtype=float); y = np.asarray(labels, dtype=int); d = np.asarray(delays, dtype=float)
    if not (len(t) == len(y) == len(d)):
        raise ValueError("长度需一致")
    mature = (t + d) <= float(observation_time)
    observed = np.where(mature, y.astype(float), np.nan)
    return {"mature_mask": mature, "n_mature": int(mature.sum()), "mature_rate": float(mature.mean()),
            "observed_labels": observed}


def threshold_costs(y_true, probs, threshold: float, c_fp: float, c_fn: float) -> dict:
    y = np.asarray(y_true, dtype=int); p = np.asarray(probs, dtype=float)
    pred = (p >= threshold).astype(int)
    fp = int(((pred == 1) & (y == 0)).sum()); fn = int(((pred == 0) & (y == 1)).sum())
    tp = int(((pred == 1) & (y == 1)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    return {"threshold": float(threshold), "TP": tp, "FP": fp, "FN": fn, "TN": tn,
            "FNR": fn / (fn + tp) if (fn + tp) else float("nan"),
            "FPR": fp / (fp + tn) if (fp + tn) else float("nan"),
            "expected_cost": float(fp * c_fp + fn * c_fn),
            "cost_per_item": float((fp * c_fp + fn * c_fn) / max(1, len(y)))}


def expected_cost_sweep(y_true, probs, c_fp: float = 5.0, c_fn: float = 50.0, n_grid: int = 99) -> dict:
    """扫描阈值，返回最优阈值（最小期望成本）、准确率最优阈值与完整曲线。"""
    ts = np.linspace(0.01, 0.99, n_grid)
    rows = [threshold_costs(y_true, probs, float(t), c_fp, c_fn) for t in ts]
    accs = [(r["TP"] + r["TN"]) / max(1, r["TP"] + r["TN"] + r["FP"] + r["FN"]) for r in rows]
    best_cost = min(rows, key=lambda r: r["expected_cost"])
    best_acc_i = int(np.argmax(accs))
    acc_row = dict(rows[best_acc_i]); acc_row["accuracy"] = float(accs[best_acc_i])
    out = dict(best_cost); out["accuracy"] = float((best_cost["TP"] + best_cost["TN"]) / max(1, len(y_true)))
    return {"best_cost_threshold": out, "best_accuracy_threshold": acc_row, "curve": rows}


def assistant_routing(y_true, probs, capacity: float, threshold: float = 0.5, c_fp: float = 5.0,
                      c_fn: float = 50.0, c_human: float = 2.0) -> dict:
    """人机路由：按到阈值的距离 |p−threshold| 从小到大（最不确定）优先转人工，最多 capacity 比例；
    其余按 threshold 自动判定；假设人工完全正确（上界口径）。容量约束下报告覆盖率、自动漏放率与期望成本。"""
    y = np.asarray(y_true, dtype=int); p = np.asarray(probs, dtype=float)
    n = len(y)
    if not (0 <= capacity <= 1):
        raise ValueError("capacity 需在 [0,1]")
    k = int(round(capacity * n))
    uncertainty = -np.abs(p - threshold)
    order = np.argsort(-uncertainty, kind="mergesort")  # 距离小（值大）在前
    routed = np.zeros(n, dtype=bool)
    if k > 0:
        routed[order[:k]] = True
    auto = ~routed
    pred_auto = (p >= threshold).astype(int)
    fp_auto = int((auto & (pred_auto == 1) & (y == 0)).sum())
    fn_auto = int((auto & (pred_auto == 0) & (y == 1)).sum())
    tp_auto = int((auto & (pred_auto == 1) & (y == 1)).sum())
    tn_auto = int((auto & (pred_auto == 0) & (y == 0)).sum())
    n_auto = int(auto.sum()); n_pos = int((y == 1).sum())
    cost = fp_auto * c_fp + fn_auto * c_fn + int(routed.sum()) * c_human
    return {"capacity": float(capacity), "routed_fraction": float(routed.mean()),
            "auto_coverage": float(auto.mean()), "n_routed": int(routed.sum()),
            "auto_FNR": fn_auto / max(1, fn_auto + tp_auto),
            "auto_FPR": fp_auto / max(1, fp_auto + tn_auto),
            "miss_rate_overall": fn_auto / max(1, n_pos), "auto_miss_rate": fn_auto / max(1, n_pos),
            "expected_cost": float(cost), "cost_per_item": float(cost / n),
            "auto_tp": tp_auto, "auto_fp": fp_auto, "auto_fn": fn_auto, "auto_tn": tn_auto}


def routing_curve(y_true, probs, capacities, threshold: float = 0.5, c_fp: float = 5.0, c_fn: float = 50.0,
                  c_human: float = 2.0) -> list[dict]:
    return [assistant_routing(y_true, probs, c, threshold, c_fp, c_fn, c_human) for c in capacities]