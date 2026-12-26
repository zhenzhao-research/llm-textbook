"""8.2 统计与实验设计：区间、配对检验、多重比较与 pass@k（numpy/scipy）。"""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import binomtest, chi2, norm


def wilson_interval(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """二项比例的 Wilson 得分区间，天然落在 [0,1]。"""
    if n <= 0 or not (0 <= k <= n):
        raise ValueError("需 n>0 且 0<=k<=n")
    z = norm.ppf(1 - alpha / 2)
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z / denom * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return float(max(0.0, center - half)), float(min(1.0, center + half))


def bootstrap_ci(scores: np.ndarray, B: int = 2000, alpha: float = 0.05, paired: bool = False,
                 other: np.ndarray | None = None) -> tuple[float, float]:
    """百分位 bootstrap。paired=True 时必须给 other，对配对差整体重抽。"""
    a = np.asarray(scores, dtype=np.float64)
    rng = np.random.default_rng(0)
    if paired:
        if other is None:
            raise ValueError("paired=True 需要 other")
        diff = a - np.asarray(other, dtype=np.float64)
        idx = rng.integers(0, len(diff), size=(B, len(diff)))
        stats_ = diff[idx].mean(axis=1)
        stat = float(diff.mean())
    else:
        idx = rng.integers(0, len(a), size=(B, len(a)))
        stats_ = a[idx].mean(axis=1)
        stat = float(a.mean())
    lo, hi = np.quantile(stats_, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def mcnemar(a: np.ndarray, b: np.ndarray, continuity: bool = True) -> tuple[float, float]:
    """配对二分类的 McNemar 检验。返回 (卡方统计量, 精确二项双侧 p 值)。"""
    a = np.asarray(a, dtype=bool); b = np.asarray(b, dtype=bool)
    if a.shape != b.shape:
        raise ValueError("a/b 形状需一致")
    n01 = int(np.sum(a & ~b))   # A 对 B 错
    n10 = int(np.sum(~a & b))   # A 错 B 对
    m = n01 + n10
    if m == 0:
        return 0.0, 1.0
    diff = abs(n01 - n10)
    stat = (max(diff - 1.0, 0.0) ** 2) / m if continuity else (diff ** 2) / m
    p = float(binomtest(min(n01, n10), m, 0.5, alternative="two-sided").pvalue)
    p = min(1.0, p)
    return float(stat), p


def paired_permutation_test(a: np.ndarray, b: np.ndarray, B: int = 10000, seed: int = 0) -> tuple[float, float]:
    """配对置换：在每对内部随机交换 A/B 标签，双侧检验均值差为 0。"""
    a = np.asarray(a, dtype=np.float64); b = np.asarray(b, dtype=np.float64)
    diff = a - b
    obs = abs(float(diff.mean()))
    rng = np.random.default_rng(seed)
    signs = rng.choice([-1.0, 1.0], size=(B, len(diff)))
    perm = np.abs((signs * diff[None, :]).mean(axis=1))
    p = float((1 + np.sum(perm >= obs - 1e-12)) / (B + 1))
    return obs, p


def holm(pvals: list[float], alpha: float = 0.05) -> list[bool]:
    """Holm step-down：控制族错误率 FWER，返回原顺序的拒绝标记。"""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    reject = [False] * m
    for rank, i in enumerate(order):
        if pvals[i] <= alpha / (m - rank):
            reject[i] = True
        else:
            break
    return reject


def bh_fdr(pvals: list[float], q: float = 0.05) -> list[bool]:
    """Benjamini-Hochberg step-up：控制 FDR，返回原顺序的拒绝标记。"""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    k_star = 0
    for rank, i in enumerate(order, start=1):
        if pvals[i] <= q * rank / m:
            k_star = rank
    reject = [False] * m
    for rank, i in enumerate(order, start=1):
        if rank <= k_star:
            reject[i] = True
    return reject


def pass_at_k(c: int, n: int, k: int) -> float:
    """无偏 pass@k 估计：1 - C(n-c,k)/C(n,k)。"""
    if not (1 <= k <= n) or not (0 <= c <= n):
        raise ValueError("需 1<=k<=n 且 0<=c<=n")
    if n - c < k:
        return 1.0
    return float(1.0 - math.comb(n - c, k) / math.comb(n, k))


def required_sample_size(h: float, p: float = 0.5, alpha: float = 0.05) -> int:
    """按目标半宽 h 反推样本量 n=ceil(z² p(1-p)/h²)；p 未知取 0.5 最坏。"""
    if h <= 0 or not (0 < p < 1):
        raise ValueError("需 h>0 且 0<p<1")
    z = norm.ppf(1 - alpha / 2)
    return int(math.ceil(z * z * p * (1 - p) / (h * h)))