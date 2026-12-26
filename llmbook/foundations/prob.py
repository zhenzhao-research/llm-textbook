"""0.2 概率、信息论与采样工具（numpy）。"""

from __future__ import annotations

import numpy as np


def _norm(p: np.ndarray) -> np.ndarray:
    p = np.asarray(p, dtype=np.float64)
    return p / np.maximum(p.sum(), 1e-300)


def entropy(p: np.ndarray) -> float:
    p = _norm(p)
    return float(-np.sum(p * np.log(np.maximum(p, 1e-300))))


def cross_entropy(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    """H(p,q) = -Σ p log q；q 加 eps 防止 log 0。"""
    p = _norm(p); q = _norm(q)
    return float(-np.sum(p * np.log(q + eps)))


def kl_divergence(p: np.ndarray, q: np.ndarray, eps: float = 1e-12) -> float:
    """KL(p||q) = Σ p (log p - log q)，非对称。"""
    p = _norm(p); q = _norm(q)
    return float(np.sum(p * (np.log(p + eps) - np.log(q + eps))))


def perplexity(probs: np.ndarray, targets: np.ndarray, eps: float = 1e-12) -> float:
    """probs: (N,V) 概率；targets: (N,)；返回 exp(平均 NLL)。"""
    probs = np.asarray(probs, dtype=np.float64)
    targets = np.asarray(targets, dtype=np.int64)
    nll = -np.log(probs[np.arange(len(targets)), targets] + eps)
    return float(np.exp(nll.mean()))


def temperature_sample(logits: np.ndarray, T: float, top_p: float, rng: np.random.Generator) -> int:
    """温度缩放 -> softmax -> top-p（nucleus）截断 -> 重归一化 -> 采样。"""
    if T <= 0:
        raise ValueError("T 需 > 0")
    z = np.asarray(logits, dtype=np.float64) / T
    z = z - z.max()
    ex = np.exp(z)
    p = ex / ex.sum()
    order = np.argsort(-p)
    keep = []
    cum = 0.0
    for idx in order:
        keep.append(idx)
        cum += p[idx]
        if cum >= top_p:
            break
    keep = np.array(keep)
    q = np.zeros_like(p)
    q[keep] = p[keep]
    q = q / q.sum()
    return int(rng.choice(len(p), p=q))
