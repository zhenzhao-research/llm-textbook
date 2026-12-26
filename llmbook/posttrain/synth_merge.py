"""4.8 合成数据、拒绝采样、任务向量与模型合并。"""

from __future__ import annotations

from collections import Counter
from typing import Any, Callable, Mapping, Sequence

import torch
from torch import Tensor


def rejection_sample(
    teacher: Callable[[Any, int], list[str]],
    problems: Sequence[Any],
    scorer: Callable[[str, Any], float],
    k: int = 4,
    threshold: float = 0.5,
) -> list[dict[str, Any]]:
    """每条问题采 k 个教师候选，保留 scorer ≥ threshold 的回答。"""
    out = []
    for prob in problems:
        for answer in teacher(prob, k):
            score = float(scorer(answer, prob))
            if score >= threshold:
                out.append({"problem": prob, "response": answer, "score": score})
    return out


def task_vector(base_state: Mapping[str, Tensor], ft_state: Mapping[str, Tensor]) -> dict[str, Tensor]:
    """τ = θ_ft − θ_base，只保留浮点权重。"""
    vec = {}
    for k, v in ft_state.items():
        if k in base_state and v.is_floating_point():
            vec[k] = v.detach().clone() - base_state[k].detach().clone()
    return vec


def merge_task_vectors(
    base_state: Mapping[str, Tensor],
    vecs: Sequence[Mapping[str, Tensor]],
    lambdas: Sequence[float],
) -> dict[str, Tensor]:
    """W = W0 + Σ λ_i τ_i（按参数名逐元素相加）。"""
    if len(vecs) != len(lambdas):
        raise ValueError("vecs 与 lambdas 长度必须一致")
    out = {k: v.detach().clone() for k, v in base_state.items()}
    for vec, lam in zip(vecs, lambdas):
        for k, delta in vec.items():
            if k in out:
                out[k] = out[k] + float(lam) * delta
    return out


def eval_tasks(model: torch.nn.Module, eval_sets: Mapping[str, tuple[Tensor, Tensor]]) -> dict[str, float]:
    """返回每个任务的准确率。"""
    model.eval()
    res = {}
    with torch.no_grad():
        for name, (x, y) in eval_sets.items():
            res[name] = float((model(x).argmax(-1) == y).float().mean())
    return res


def ngram_diversity(texts: Sequence[str], n: int = 2) -> float:
    """不同 n-gram 占全部 n-gram 的比例（去重多样性）。"""
    grams = []
    for t in texts:
        toks = list(t)
        grams.extend(tuple(toks[i:i + n]) for i in range(max(0, len(toks) - n + 1)))
    if not grams:
        return 0.0
    return len(set(grams)) / len(grams)