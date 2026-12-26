"""4.5 测试时计算：best-of-N、自洽投票、ORM/PRM 打分。"""

from __future__ import annotations

from collections import Counter
from typing import Callable, Iterable, Sequence

import torch


def sample_n(probs: torch.Tensor, n: int, generator: torch.Generator | None = None) -> list[int]:
    """按类别分布 probs 独立采样 n 个候选索引。"""
    p = torch.as_tensor(probs, dtype=torch.float32)
    if p.ndim != 1 or p.sum() <= 0:
        raise ValueError("probs 必须是一维正分布")
    p = p / p.sum()
    return torch.multinomial(p, n, replacement=True, generator=generator).tolist()


def orm_score(answer: str, gold: str) -> float:
    """结果奖励模型/验证器：归一化后精确匹配得 1，否则 0。"""
    return float(answer.strip().lower() == gold.strip().lower())


def prm_score(steps: Sequence[str], verifier: Callable[[str], bool]) -> float:
    """步骤奖励模型：每一步是否通过 verifier 的平均值。"""
    if not steps:
        return 0.0
    return sum(1.0 for s in steps if verifier(s)) / len(steps)


def best_of_n(samples: Sequence[str], scorer: Callable[[str], float]) -> str:
    """选择打分最高的样本；分数相同取先出现者。"""
    if not samples:
        raise ValueError("samples 不能为空")
    return max(samples, key=scorer)


def majority_vote(answers: Iterable[str]) -> str:
    """答案级多数投票；平票按字典序最小者保证确定性。"""
    counts = Counter(a.strip().lower() for a in answers)
    if not counts:
        raise ValueError("answers 不能为空")
    best = max(counts.values())
    return sorted(k for k, v in counts.items() if v == best)[0]