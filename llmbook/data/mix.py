"""2.3 领域配比：权重归一化、最大余数配额与确定性加权采样。"""

from __future__ import annotations

import math
import random


def normalize_weights(weights: dict[str, float], domains: list[str] | tuple[str, ...] | None = None) -> dict[str, float]:
    """校验并归一化领域权重；缺少的领域补 0，未知领域报错。"""
    names = list(weights) if domains is None else list(domains)
    if not names:
        raise ValueError("domains 不能为空")
    unknown = set(weights) - set(names)
    if unknown:
        raise ValueError(f"weights 含未知领域: {sorted(unknown)}")
    vals = {k: float(weights.get(k, 0.0)) for k in names}
    if any(v < 0 for v in vals.values()):
        raise ValueError("权重必须非负")
    total = sum(vals.values())
    if total <= 0:
        raise ValueError("权重之和必须为正")
    return {k: vals[k] / total for k in names}


def allocate_counts(weights: dict[str, float], n_total: int, domains: list[str] | None = None) -> dict[str, int]:
    """最大余数法分配整数条数，保证合计恰好等于 n_total。"""
    if n_total < 0:
        raise ValueError("n_total 必须非负")
    names = list(weights) if domains is None else list(domains)
    w = normalize_weights(weights, names)
    raw = {k: w[k] * n_total for k in names}
    counts = {k: int(math.floor(raw[k])) for k in names}
    left = n_total - sum(counts.values())
    order = sorted(names, key=lambda k: (-(raw[k] - math.floor(raw[k])), k))
    for k in order[:left]:
        counts[k] += 1
    return counts


def mix_datasets(
    domains: dict[str, list[str]],
    weights: dict[str, float],
    n_docs: int | None = None,
    *,
    seed: int = 42,
) -> list[str]:
    """按归一化权重有放回抽取文档并返回文本列表。

    `n_docs=None` 时取各领域总文档数；领域语料为空且被分到正配额时报错。
    有放回对应“重复采样”语义：返回列表可能包含同一文档的多次副本。
    """
    if not domains:
        raise ValueError("domains 不能为空")
    names = list(domains)
    w = normalize_weights(weights, names)
    if n_docs is None:
        n_docs = sum(len(v) for v in domains.values())
    if n_docs < 0:
        raise ValueError("n_docs 必须非负")
    counts = allocate_counts(w, n_docs, names)
    for name, c in counts.items():
        if c > 0 and not domains[name]:
            raise ValueError(f"领域 {name} 被分配到 {c} 条但语料为空")
    rng = random.Random(seed)
    out: list[str] = []
    for name in names:
        bucket = domains[name]
        for _ in range(counts[name]):
            out.append(bucket[rng.randrange(len(bucket))])
    rng.shuffle(out)
    return out


__all__ = ["allocate_counts", "mix_datasets", "normalize_weights"]