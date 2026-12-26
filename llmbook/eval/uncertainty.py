"""8.7 幻觉、不确定性与鲁棒性：ECE/Brier、语义熵、选择性预测与扰动一致性网格。"""
from __future__ import annotations

import math
import re

import numpy as np


def ece(conf: np.ndarray, correct: np.ndarray, n_bins: int = 10) -> float:
    """期望校准误差 ECE = Σ_b (n_b/N)|acc_b − conf_b|；等宽分箱，conf 截断到 [0,1]。"""
    conf = np.clip(np.asarray(conf, dtype=float), 0.0, 1.0)
    correct = np.asarray(correct, dtype=float)
    if conf.shape != correct.shape or conf.ndim != 1 or len(conf) == 0:
        raise ValueError("conf/correct 需为同长度非空一维数组")
    if n_bins < 1:
        raise ValueError("n_bins 需 ≥1")
    total = 0.0
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    for b in range(n_bins):
        if b < n_bins - 1:
            mask = (conf >= edges[b]) & (conf < edges[b + 1])
        else:
            mask = (conf >= edges[b]) & (conf <= edges[b + 1])
        n_b = int(mask.sum())
        if n_b == 0:
            continue
        total += (n_b / len(conf)) * abs(float(correct[mask].mean()) - float(conf[mask].mean()))
    return float(total)


def brier_score(probs: np.ndarray, y: np.ndarray) -> float:
    """Brier = mean Σ_c (p_c − y_c)²。支持 [N,C] 概率 + 整数标签，或 [N] 正类概率 + 0/1 标签，
    也接受 [N,C] one-hot 标签。"""
    p = np.asarray(probs, dtype=float)
    yy = np.asarray(y)
    if p.ndim == 1:
        if yy.ndim != 1 or yy.shape != p.shape:
            raise ValueError("二分类需同长度一维概率与 0/1 标签")
        return float(np.mean((p - yy.astype(float)) ** 2))
    if p.ndim != 2:
        raise ValueError("probs 需为 [N,C] 或 [N]")
    n, c = p.shape
    if yy.ndim == 1:
        if yy.shape[0] != n:
            raise ValueError("标签长度不一致")
        yy = yy.astype(int)
        if yy.min() < 0 or yy.max() >= c:
            raise ValueError("整数标签越界")
        onehot = np.eye(c)[yy]
    elif yy.ndim == 2 and yy.shape == (n, c):
        onehot = yy.astype(float)
    else:
        raise ValueError("y 形状不合法")
    return float(np.mean(np.sum((p - onehot) ** 2, axis=1)))


_PUNCT = re.compile(r"[\s，。！？、；：,.!?;:\"'“”‘’（）()\[\]【】…—-]+")


def _normalize(text: str) -> str:
    return _PUNCT.sub("", text.lower())


def _ngrams(text: str, n: int = 2) -> set[str]:
    s = _normalize(text)
    if len(s) < n:
        return {s} if s else set()
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def semantic_similarity(a: str, b: str, n: int = 2) -> float:
    """字符 n-gram Jaccard 相似度（无外部 embedding；固定规则，可复现）。"""
    ga, gb = _ngrams(a, n), _ngrams(b, n)
    if not ga and not gb:
        return 1.0
    if not ga or not gb:
        return 0.0
    return len(ga & gb) / len(ga | gb)


def semantic_entropy(answers: list[str], sim_threshold: float) -> tuple[float, dict]:
    """贪心语义聚类后计算 H_sem = −Σ p_c log p_c（nats）。

    聚类规则：按出现顺序遍历答案，若与某簇代表（该簇首个答案）的字符 bigram
    Jaccard ≥ sim_threshold 则归入该簇（取首个满足的簇），否则新建簇。
    聚类依赖顺序与阈值，报告中应固定并说明。"""
    if not answers:
        raise ValueError("answers 为空")
    reps: list[str] = []
    clusters: list[list[int]] = []
    for i, a in enumerate(answers):
        placed = False
        for ci, rep in enumerate(reps):
            if semantic_similarity(a, rep) >= sim_threshold:
                clusters[ci].append(i); placed = True; break
        if not placed:
            reps.append(a); clusters.append([i])
    n = len(answers)
    probs = [len(c) / n for c in clusters]
    ent = float(-sum(p * math.log(p) for p in probs if p > 0))
    info = {"n": n, "n_clusters": len(clusters), "cluster_sizes": [len(c) for c in clusters],
            "cluster_probs": probs, "threshold": float(sim_threshold),
            "representatives": reps, "clusters": clusters}
    return ent, info


def selective_curve(conf: np.ndarray, correct: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """按置信度降序排序，返回 (覆盖率, 风险)：覆盖前 k 个时 risk_k = 1 − mean(correct[:k])。"""
    conf = np.asarray(conf, dtype=float); correct = np.asarray(correct, dtype=float)
    if conf.shape != correct.shape or conf.ndim != 1 or len(conf) == 0:
        raise ValueError("conf/correct 需为同长度非空一维数组")
    order = np.argsort(-conf, kind="mergesort")
    c_sorted = correct[order]
    n = len(c_sorted)
    coverage = np.arange(1, n + 1) / n
    risk = 1.0 - np.cumsum(c_sorted) / np.arange(1, n + 1)
    return coverage, risk


def aurc(conf: np.ndarray, correct: np.ndarray) -> float:
    """覆盖-风险曲线下面积（与 selective_curve 配套，数值越低越好）。"""
    cov, risk = selective_curve(conf, correct)
    return float(np.trapezoid(risk, cov))


_PARAPHRASE = [("很好", "不错"), ("因为", "由于"), ("可以", "能够"), ("增加", "提升"), ("降低", "下降"),
               ("但是", "不过"), ("所以", "因此"), ("通常", "一般"), ("首先", "第一"), ("最后", "最终")]


def _perturb(text: str, kind: str) -> str:
    if kind == "prefix_noise":
        return "嗯，简单来说，" + text
    if kind == "punctuation":
        return _PUNCT.sub("", text)
    if kind == "paraphrase":
        out = text
        for a, b in _PARAPHRASE:
            out = out.replace(a, b)
        return out
    if kind == "spacing":
        return " ".join(text)
    raise ValueError(f"未知扰动类型: {kind}")


def robustness_grid(answers: list[str], perturbations: list[str]) -> dict:
    """对每条答案施加低风险表面扰动，测与原文的规范化一致率、平均语义相似度。
    这是答案层面的表面一致性代理，不等价于对输入问题做对抗鲁棒性评测。"""
    if not answers:
        raise ValueError("answers 为空")
    out = {"n": len(answers), "perturbations": {}}
    for kind in perturbations:
        exact = 0; sims = []
        examples = []
        for a in answers:
            b = _perturb(a, kind)
            exact += int(_normalize(a) == _normalize(b))
            sims.append(semantic_similarity(a, b))
            if len(examples) < 2:
                examples.append({"base": a, "perturbed": b, "similarity": round(semantic_similarity(a, b), 3)})
        out["perturbations"][kind] = {"exact_match_rate": exact / len(answers),
                                      "mean_similarity": float(np.mean(sims)), "examples": examples}
    return out