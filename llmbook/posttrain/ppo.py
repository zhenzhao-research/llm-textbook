"""4.2 奖励建模与简化 PPO/GAE 的 CPU 参考实现。"""

from __future__ import annotations

from typing import Optional

import torch
from torch import Tensor


def _t(x) -> Tensor:
    return x if isinstance(x, Tensor) else torch.as_tensor(x)


def bt_loss(reward_w: Tensor, reward_l: Tensor) -> Tensor:
    """Bradley–Terry 偏好负对数似然：−log σ(r_w − r_l)。"""
    rw = _t(reward_w).to(dtype=torch.float32)
    rl = _t(reward_l).to(dtype=torch.float32)
    if rw.shape != rl.shape:
        raise ValueError("winner/loser 奖励形状必须一致")
    return -torch.nn.functional.logsigmoid(rw - rl).mean()


def compute_advantage(rewards: Tensor, baseline: Tensor | float) -> Tensor:
    """单步/序列级优势 A = R − b；baseline 可为标量或同形状张量。"""
    r = _t(rewards).to(dtype=torch.float32)
    return r - _t(baseline).to(dtype=torch.float32)


def gae(
    rewards: Tensor,
    values: Tensor,
    dones: Tensor,
    gamma: float = 0.99,
    lam: float = 0.95,
    last_value: float = 0.0,
) -> tuple[Tensor, Tensor]:
    """广义优势估计（单条轨迹或 [T] 批量同形）。

    返回 (advantages, returns)，其中 returns = advantages + values。
    dones[t]=1 表示在 t 步之后终止，bootstrap 被切断。
    """
    r = _t(rewards).to(dtype=torch.float32).reshape(-1)
    v = _t(values).to(dtype=torch.float32).reshape(-1)
    d = _t(dones).to(dtype=torch.float32).reshape(-1)
    if not (r.numel() == v.numel() == d.numel()):
        raise ValueError("rewards/values/dones 长度必须一致")
    adv = torch.zeros_like(r)
    gae_acc = 0.0
    next_value = float(last_value)
    for t in range(r.numel() - 1, -1, -1):
        not_done = 1.0 - d[t]
        delta = r[t] + gamma * next_value * not_done - v[t]
        gae_acc = delta + gamma * lam * not_done * gae_acc
        adv[t] = gae_acc
        next_value = float(v[t])
    return adv, adv + v


def ppo_loss(
    logp_new: Tensor,
    logp_old: Tensor,
    adv: Tensor,
    clip_eps: float = 0.2,
    mask: Optional[Tensor] = None,
) -> Tensor:
    """PPO clipped surrogate 的负目标（越小越好）。

    logp_new/logp_old: [B,T] 或 [B]；adv 支持 [B] 或与 logp 同形。
    """
    lp = _t(logp_new).to(dtype=torch.float32)
    old = _t(logp_old).to(dtype=torch.float32)
    if lp.shape != old.shape:
        raise ValueError("logp_new 与 logp_old 形状必须一致")
    a = _t(adv).to(device=lp.device, dtype=torch.float32)
    if a.ndim == 1 and lp.ndim == 2 and a.shape[0] == lp.shape[0]:
        a = a[:, None].expand_as(lp)
    if a.shape != lp.shape:
        raise ValueError("adv 形状需与 logp 一致或为 [B]")
    ratio = torch.exp(lp - old)
    clipped = torch.clamp(ratio, 1.0 - clip_eps, 1.0 + clip_eps)
    surrogate = torch.minimum(ratio * a, clipped * a)
    if mask is None:
        return -surrogate.mean()
    m = _t(mask).to(device=lp.device, dtype=torch.float32)
    if m.shape != lp.shape:
        raise ValueError("mask 形状必须与 logp 一致")
    return -(surrogate * m).sum() / m.sum().clamp_min(1.0)


def kl_penalty(
    logp_new: Tensor,
    logp_ref: Tensor,
    beta: float = 1.0,
    mask: Optional[Tensor] = None,
) -> Tensor:
    """β·E[log πθ − log πref]；beta=1 时返回标量 KL 惩罚。"""
    lp = _t(logp_new).to(dtype=torch.float32)
    ref = _t(logp_ref).to(dtype=torch.float32)
    if lp.shape != ref.shape:
        raise ValueError("logp_new 与 logp_ref 形状必须一致")
    diff = lp - ref
    if mask is not None:
        m = _t(mask).to(device=lp.device, dtype=torch.float32)
        if m.shape != lp.shape:
            raise ValueError("mask 形状必须与 logp 一致")
        diff = diff * m
        mean = diff.sum() / m.sum().clamp_min(1.0)
    else:
        mean = diff.mean()
    return beta * mean