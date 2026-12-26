"""4.3 DPO 与偏好优化家族的损失与隐含奖励。"""

from __future__ import annotations

from typing import Iterable

import torch
import torch.nn.functional as F
from torch import Tensor


def _t(x) -> Tensor:
    return x if isinstance(x, Tensor) else torch.as_tensor(x)


def implicit_reward(logp: Tensor, logp_ref: Tensor, beta: float = 0.1) -> Tensor:
    """r̂ = β·(log πθ − log πref)，省略与 y 无关的 log Z(x)。"""
    lp = _t(logp).to(dtype=torch.float32)
    ref = _t(logp_ref).to(dtype=torch.float32)
    if lp.shape != ref.shape:
        raise ValueError("logp 与 logp_ref 形状必须一致")
    if beta <= 0:
        raise ValueError("beta 必须为正数")
    return beta * (lp - ref)


def dpo_loss(
    logp_w: Tensor,
    logp_l: Tensor,
    logp_ref_w: Tensor,
    logp_ref_l: Tensor,
    beta: float = 0.1,
) -> Tensor:
    """DPO 负对数似然：−log σ(β·[log πw/refw − log πl/refl])。"""
    if beta <= 0:
        raise ValueError("beta 必须为正数")
    rw = implicit_reward(logp_w, logp_ref_w, beta)
    rl = implicit_reward(logp_l, logp_ref_l, beta)
    if rw.shape != rl.shape:
        raise ValueError("winner/loser 形状必须一致")
    return -F.logsigmoid(rw - rl).mean()


def dpo_objective(
    logp_w: Tensor,
    logp_l: Tensor,
    logp_ref_w: Tensor,
    logp_ref_l: Tensor,
    beta: float = 0.1,
) -> dict[str, Tensor]:
    """返回损失、平均隐含奖励差与偏好正确率（reward diff > 0）。"""
    rw = implicit_reward(logp_w, logp_ref_w, beta)
    rl = implicit_reward(logp_l, logp_ref_l, beta)
    diff = rw - rl
    return {
        "loss": -F.logsigmoid(diff).mean(),
        "reward_diff": diff.mean(),
        "accuracy": (diff > 0).to(dtype=torch.float32).mean(),
    }


def beta_sweep(
    logp_w: Tensor,
    logp_l: Tensor,
    logp_ref_w: Tensor,
    logp_ref_l: Tensor,
    betas: Iterable[float],
) -> list[dict[str, float]]:
    """给定固定 logprob，扫描 β 并记录损失、奖励差与 log-ratio。"""
    out: list[dict[str, float]] = []
    lw, ll = _t(logp_w).float(), _t(logp_l).float()
    rw, rl = _t(logp_ref_w).float(), _t(logp_ref_l).float()
    for beta in betas:
        obj = dpo_objective(lw, ll, rw, rl, beta=float(beta))
        out.append({
            "beta": float(beta),
            "loss": float(obj["loss"]),
            "reward_diff": float(obj["reward_diff"]),
            "accuracy": float(obj["accuracy"]),
            "mean_log_ratio": float((lw - rw - (ll - rl)).mean()),
        })
    return out