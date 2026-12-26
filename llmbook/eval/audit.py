"""8.1 评测科学的最小审计函数（n-gram 污染检查与基准卡片；B1.0 已配独立 Lab）。"""

from __future__ import annotations

from typing import Iterable, Sequence


def _tokens(x) -> list[str]:
    if isinstance(x, str):
        return x.split()
    return [str(t) for t in x]


def _ngrams(tokens: Sequence[str], n: int) -> set[tuple[str, ...]]:
    if n <= 0:
        raise ValueError("n 必须为正")
    if len(tokens) < n:
        return set()
    return {tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)}


def ngram_overlap(sample: Sequence, corpus: Sequence, n: int) -> float:
    """计算样本与训练语料的 n-gram 命中率均值。

    sample: 样本序列（每个元素可为 str 或 token 列表）；
    corpus: 文档序列（每个元素为 str 或 token 列表）。
    """
    corpus_sets: list[set[tuple[str, ...]]] = []
    for doc in corpus:
        corpus_sets.append(_ngrams(_tokens(doc), n))
    if not sample:
        return 0.0
    vals = []
    for item in sample:
        grams = _ngrams(_tokens(item), n)
        if not grams:
            vals.append(0.0)
            continue
        hit = sum(1 for g in grams if any(g in cs for cs in corpus_sets))
        vals.append(hit / len(grams))
    return float(sum(vals) / len(vals))


def contamination_report(
    test: Sequence,
    train: Sequence,
    n_values: Iterable[int] = (8, 13),
) -> dict:
    """输出各 n 值下重叠率与高重叠疑似样本（阈值 0.5）。"""
    corpus_sets = {int(n): [_ngrams(_tokens(d), int(n)) for d in train] for n in n_values}
    report: dict = {"n_values": [int(n) for n in n_values], "per_n": {}, "flagged": []}
    for n, sets in corpus_sets.items():
        per_item = []
        for idx, item in enumerate(test):
            grams = _ngrams(_tokens(item), n)
            overlap = 0.0 if not grams else sum(
                1 for g in grams if any(g in cs for cs in sets)
            ) / len(grams)
            per_item.append(overlap)
            if overlap >= 0.5:
                report["flagged"].append({"index": idx, "n": n, "overlap": float(overlap)})
        report["per_n"][str(n)] = {
            "mean_overlap": float(sum(per_item) / len(per_item)) if per_item else 0.0,
            "max_overlap": float(max(per_item)) if per_item else 0.0,
        }
    # 去重后按样本索引排序
    seen = set()
    unique = []
    for row in report["flagged"]:
        key = (row["index"], row["n"])
        if key not in seen:
            seen.add(key)
            unique.append(row)
    report["flagged"] = unique
    return report


def benchmark_card(category: str, strengths: Sequence[str], gaps: Sequence[str]) -> dict:
    """生成能力-局限卡片；类别限定为六类评测地图。"""
    allowed = {"knowledge", "reasoning", "math", "code", "agent", "multimodal"}
    if category not in allowed:
        raise ValueError(f"category 必须是 {sorted(allowed)} 之一")
    return {
        "category": category,
        "strengths": list(strengths),
        "gaps": list(gaps),
        "scores_included": False,
    }