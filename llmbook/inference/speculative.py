"""5.2 投机解码：接受概率、拒绝采样验证与期望加速比。"""

from __future__ import annotations

import random
from typing import Sequence

import torch
from torch import Tensor


def acceptance_prob(p_target: Tensor, p_draft: Tensor, token: int) -> float:
    """单候选接受概率 r = min(1, p_target(x) / p_draft(x))。"""
    pt = float(p_target[token])
    pd = float(p_draft[token])
    if pd <= 0.0:
        return 1.0 if pt > 0.0 else 0.0
    return min(1.0, pt / pd)


def expected_accept_len(accept_probs: Sequence[float]) -> float:
    """每轮期望产出 token 数：1 + a1 + a1a2 + ...（含教师补出的 1 个）。"""
    total = 1.0
    prefix = 1.0
    for a in accept_probs:
        prefix *= float(a)
        total += prefix
    return total


def expected_speedup(
    accept_probs: Sequence[float],
    draft_cost: float = 0.15,
    verify_cost: float = 1.0,
) -> float:
    """期望产出 / (候选长度×草稿成本 + 验证成本)。"""
    if draft_cost < 0 or verify_cost < 0:
        raise ValueError("cost 不能为负")
    cost = len(accept_probs) * draft_cost + verify_cost
    if cost <= 0:
        raise ValueError("总成本必须为正")
    return expected_accept_len(accept_probs) / cost


def _residual_sample(p_target: Tensor, p_draft: Tensor, generator: torch.Generator) -> int:
    residual = torch.clamp(p_target - p_draft, min=0.0)
    if residual.sum() <= 0:
        residual = p_target
    probs = residual / residual.sum()
    return int(torch.multinomial(probs, 1, generator=generator).item())


def verify_step(
    p_target: Tensor,
    p_draft: Tensor,
    draft_tokens: Sequence[int],
    generator: torch.Generator | None = None,
    u_values: Sequence[float] | None = None,
) -> tuple[list[int], int]:
    """顺序验证草稿链；返回 (accepted_tokens, 教师补出的 residual token)。"""
    g = generator or torch.Generator().manual_seed(0)
    accepted: list[int] = []
    for i, tok in enumerate(draft_tokens):
        u = float(u_values[i]) if u_values is not None else float(torch.rand(1, generator=g).item())
        if u <= acceptance_prob(p_target, p_draft, tok):
            accepted.append(int(tok))
        else:
            return accepted, _residual_sample(p_target, p_draft, g)
    return accepted, _residual_sample(p_target, p_draft, g)


def simulate_rounds(
    p_target: Tensor,
    p_draft: Tensor,
    m: int,
    rounds: int = 1000,
    seed: int = 42,
) -> dict[str, float]:
    """固定教师/草稿分布，模拟 rounds 轮验证，统计接受率与产出。"""
    pt = torch.as_tensor(p_target, dtype=torch.float32)
    pd = torch.as_tensor(p_draft, dtype=torch.float32)
    pt = pt / pt.sum()
    pd = pd / pd.sum()
    g = torch.Generator().manual_seed(seed)
    total_accepted = 0
    total_tokens = 0
    all_accepted = 0
    for _ in range(rounds):
        draft = torch.multinomial(pd, m, replacement=True, generator=g).tolist()
        acc, bonus = verify_step(pt, pd, draft, generator=g)
        total_accepted += len(acc)
        total_tokens += len(acc) + 1
        all_accepted += int(len(acc) == m)
    return {
        "accept_rate": total_tokens / (rounds * (m + 1)),
        "accepted_len_mean": total_accepted / rounds,
        "tokens_per_round": total_tokens / rounds,
        "full_chain_accept_rate": all_accepted / rounds,
    }