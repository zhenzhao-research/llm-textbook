"""4.4 RLVR 的组内优势与 token 级 GRPO 代理目标（CPU 参考实现）。

约定：
- rewards: 一维 [B]，group_ids: 与 rewards 等长；同组内做均值/标准差。
- grpo_advantages 默认使用总体标准差（unbiased=False），G=1 时优势为 0。
- grpo_loss 返回标量损失（取负号，供优化器最小化）。
- kl_penalty 返回逐 token 的标准 KL 估计 log πθ − log πref；
  需要标量时由调用方按 mask 求均值。
"""

from __future__ import annotations

from typing import Optional, Sequence

import torch
from torch import Tensor


def _as_tensor(x) -> Tensor:
    if isinstance(x, Tensor):
        return x
    return torch.as_tensor(x)


def grpo_advantages(rewards, group_ids, eps: float = 1e-8) -> Tensor:
    """按 group_ids 分组计算 (R_i − mean(R_group)) / (std(R_group) + eps)。

    支持 rewards 形状 [B]（group_ids 同形）；返回与 rewards 同为浮点张量。
    标准差使用总体标准差（unbiased=False）；单元素组返回 0。
    """
    r = _as_tensor(rewards).detach().to(dtype=torch.float32).reshape(-1)
    g = _as_tensor(group_ids).reshape(-1)
    if g.numel() != r.numel():
        raise ValueError("rewards 与 group_ids 长度必须一致")
    adv = torch.zeros_like(r)
    # 保持稳定顺序，避免集合遍历顺序影响浮点累加
    unique_groups = list(dict.fromkeys(g.tolist()))
    for gid in unique_groups:
        mask = g == gid
        rg = r[mask]
        if rg.numel() <= 1:
            adv[mask] = 0.0
            continue
        mean = rg.mean()
        std = rg.std(unbiased=False)
        adv[mask] = (rg - mean) / (std + eps)
    return adv


def grpo_loss(
    logp: Tensor,
    logp_old: Tensor,
    advantages: Tensor,
    clip_eps: float = 0.2,
    mask: Optional[Tensor] = None,
) -> Tensor:
    """token 级 PPO/GRPO 裁剪代理目标的负值。

    logp, logp_old: [B,T]；advantages: [B] 或 [B,T]（[B] 按 token 广播）；
    mask: [B,T]（True/1 表示计入）。返回 -Σ(min(ρA, clip(ρ)A)·mask)/Σmask。
    """
    logp = _as_tensor(logp).to(dtype=torch.float32)
    logp_old = _as_tensor(logp_old).to(dtype=torch.float32)
    if logp.shape != logp_old.shape:
        raise ValueError("logp 与 logp_old 形状必须一致")
    if logp.ndim != 2:
        raise ValueError("logp 需要形状 [B,T]")
    adv = _as_tensor(advantages).to(device=logp.device, dtype=torch.float32)
    if adv.ndim == 1:
        if adv.shape[0] != logp.shape[0]:
            raise ValueError("一维 advantages 的 B 必须与 logp 对齐")
        adv = adv[:, None].expand_as(logp)
    elif adv.ndim == 2:
        if adv.shape != logp.shape:
            raise ValueError("二维 advantages 形状必须与 logp 相同")
    else:
        raise ValueError("advantages 只能是一维 [B] 或二维 [B,T]")
    if clip_eps <= 0:
        raise ValueError("clip_eps 必须为正数")
    ratio = torch.exp(logp - logp_old)
    clipped = torch.clamp(ratio, 1.0 - clip_eps, 1.0 + clip_eps)
    surrogate = torch.minimum(ratio * adv, clipped * adv)
    if mask is None:
        return -surrogate.mean()
    m = _as_tensor(mask).to(device=logp.device, dtype=torch.float32)
    if m.shape != logp.shape:
        raise ValueError("mask 形状必须与 logp 一致")
    denom = m.sum().clamp_min(1.0)
    return -(surrogate * m).sum() / denom


def kl_penalty(logp: Tensor, logp_ref: Tensor) -> Tensor:
    """逐 token 标准 KL 估计：log πθ(y_t|·) − log πref(y_t|·)。

    返回值形状与输入一致；注意它是 KL 的无偏样本估计，而非二次近似。
    调用方应按 mask 对有效 token 求均值，得到 E_{y∼πθ}[log(πθ/πref)]。
    """
    logp = _as_tensor(logp).to(dtype=torch.float32)
    logp_ref = _as_tensor(logp_ref).to(dtype=torch.float32)
    if logp.shape != logp_ref.shape:
        raise ValueError("logp 与 logp_ref 形状必须一致")
    return logp - logp_ref


def grpo_token_loss(
    logp: Tensor,
    logp_old: Tensor,
    logp_ref: Tensor,
    advantages: Tensor,
    clip_eps: float = 0.2,
    beta: float = 0.0,
    mask: Optional[Tensor] = None,
) -> Tensor:
    """面向 4.4 Lab B 的组合目标：clip 代理损失 + β·KL（按 token 平均）。

    返回标量。β=0 时退化为 grpo_loss；KL 以 π_ref 为参考，不是 π_old。
    """
    if logp.shape != logp_ref.shape:
        raise ValueError("logp 与 logp_ref 形状必须一致")
    policy_loss = grpo_loss(logp, logp_old, advantages, clip_eps=clip_eps, mask=mask)
    if beta == 0.0:
        return policy_loss
    kl = kl_penalty(logp, logp_ref)
    if mask is None:
        kl_mean = kl.mean()
    else:
        m = _as_tensor(mask).to(device=kl.device, dtype=torch.float32)
        if m.shape != kl.shape:
            raise ValueError("mask 形状必须与 logp 一致")
        kl_mean = (kl * m).sum() / m.sum().clamp_min(1.0)
    return policy_loss + beta * kl_mean


@torch.no_grad()
def categorical_entropy(logits: Tensor) -> Tensor:
    """按最后一维返回分类分布的熵（自然对数，nats）。"""
    logp = torch.log_softmax(logits, dim=-1)
    p = logp.exp()
    return -(p * logp).sum(dim=-1)