"""7.3 扩散模型与流匹配：前向调度、DDPM 损失、score 换算、CFG 与 FM 路径。"""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F


class ForwardSchedule:
    def __init__(self, beta_start: float = 1e-4, beta_end: float = 0.05, T: int = 40):
        if not (0 < beta_start <= beta_end < 1) or T < 1:
            raise ValueError("需 0<beta_start<=beta_end<1 且 T>=1")
        self.T = T
        self.betas = torch.linspace(beta_start, beta_end, T)
        self.alphas = 1.0 - self.betas
        self.alpha_bar = torch.cumprod(self.alphas, dim=0)
        self.alpha_bar_prev = torch.cat([torch.tensor([1.0]), self.alpha_bar[:-1]])

    def q_sample(self, x0: torch.Tensor, t: torch.Tensor, eps: torch.Tensor) -> torch.Tensor:
        ab = self.alpha_bar[t].view(-1, *([1] * (x0.dim() - 1)))
        return ab.sqrt() * x0 + (1 - ab).sqrt() * eps

    def score_from_eps(self, eps: torch.Tensor, t: torch.Tensor) -> torch.Tensor:
        ab = self.alpha_bar[t].view(-1, *([1] * (eps.dim() - 1)))
        return -eps / (1 - ab).sqrt()


def score_from_eps(eps: torch.Tensor, alpha_bar: torch.Tensor) -> torch.Tensor:
    """由噪声预测换算 score：score = -eps / sqrt(1 - alpha_bar)。"""
    ab = alpha_bar.reshape(-1, *([1] * (eps.dim() - 1))) if alpha_bar.dim() == 1 else alpha_bar
    return -eps / (1 - ab).sqrt()


def ddpm_loss(eps_model, x0: torch.Tensor, t: torch.Tensor, eps: torch.Tensor, schedule: ForwardSchedule,
              cond: torch.Tensor | None = None) -> torch.Tensor:
    xt = schedule.q_sample(x0, t, eps)
    pred = eps_model(xt, t, cond) if cond is not None else eps_model(xt, t)
    return F.mse_loss(pred, eps)


def cfg_combine(eps_uncond: torch.Tensor, eps_cond: torch.Tensor, w: float) -> torch.Tensor:
    """w=0 退化为无条件；w=1 为条件预测；w>1 放大条件-无条件差。"""
    return eps_uncond + w * (eps_cond - eps_uncond)


def flow_path(x0: torch.Tensor, x1: torch.Tensor, t: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """OT 直线路径 x_t=(1-t)x0+t*x1，条件速度 u=x1-x0（常数）。"""
    tt = t.view(-1, *([1] * (x0.dim() - 1)))
    return (1 - tt) * x0 + tt * x1, x1 - x0


def fm_loss(velocity_model, x0: torch.Tensor, x1: torch.Tensor, t: torch.Tensor,
            cond: torch.Tensor | None = None) -> torch.Tensor:
    xt, u = flow_path(x0, x1, t)
    pred = velocity_model(xt, t, cond) if cond is not None else velocity_model(xt, t)
    return F.mse_loss(pred, u)


class TimeMLP(nn.Module):
    """带正弦时间嵌入的小型去噪/速度网络，可选条件向量。"""

    def __init__(self, x_dim: int = 2, cond_dim: int = 0, hidden: int = 96, time_dim: int = 16):
        super().__init__()
        self.time_dim = time_dim
        self.cond_dim = cond_dim
        in_dim = x_dim + time_dim + cond_dim
        self.net = nn.Sequential(nn.Linear(in_dim, hidden), nn.SiLU(), nn.Linear(hidden, hidden),
                                 nn.SiLU(), nn.Linear(hidden, x_dim))

    def time_embed(self, t: torch.Tensor) -> torch.Tensor:
        half = self.time_dim // 2
        freqs = torch.exp(torch.linspace(0, 3.0, half, device=t.device))
        ang = (t.float().view(-1, 1) * 10.0) * freqs.view(1, -1)
        return torch.cat([torch.sin(ang), torch.cos(ang)], dim=-1)

    def forward(self, x: torch.Tensor, t: torch.Tensor, cond: torch.Tensor | None = None) -> torch.Tensor:
        parts = [x, self.time_embed(t)]
        if self.cond_dim:
            if cond is None:
                cond = torch.zeros(x.shape[0], self.cond_dim, device=x.device)
            parts.append(cond)
        return self.net(torch.cat(parts, dim=-1))


def make_ring_data(n: int, n_modes: int = 8, radius: float = 2.0, noise: float = 0.12,
                   seed: int = 42) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    g = torch.Generator().manual_seed(seed)
    labels = torch.arange(n) % n_modes
    angles = labels.float() * (2 * math.pi / n_modes)
    centers = torch.stack([radius * torch.cos(angles), radius * torch.sin(angles)], dim=1)
    x = centers + noise * torch.randn(n, 2, generator=g)
    return x, labels, centers


def ddim_sample(eps_model: TimeMLP, schedule: ForwardSchedule, n: int, cond: torch.Tensor | None = None,
                w: float | None = None, seed: int = 42) -> torch.Tensor:
    """确定性 DDIM 风格反演（η=0），CFG 由 w 控制。"""
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, 2, generator=g)
    null = torch.zeros_like(cond) if cond is not None else None
    for step in reversed(range(schedule.T)):
        t = torch.full((n,), step, dtype=torch.long)
        if cond is not None and w is not None:
            eps = cfg_combine(eps_model(x, t, null), eps_model(x, t, cond), w)
        else:
            eps = eps_model(x, t, cond)
        ab = schedule.alpha_bar[step]
        x0_hat = (x - (1 - ab).sqrt() * eps) / ab.sqrt()
        if step > 0:
            ab_prev = schedule.alpha_bar_prev[step]
            x = ab_prev.sqrt() * x0_hat + (1 - ab_prev).sqrt() * eps
        else:
            x = x0_hat
    return x


def sample_ode(velocity_model: TimeMLP, x1: torch.Tensor, steps: int = 20,
               cond: torch.Tensor | None = None, w: float | None = None) -> torch.Tensor:
    """Euler 积分从 t=1 噪声到 t=0 数据。"""
    x = x1.clone()
    null = torch.zeros_like(cond) if cond is not None else None
    dt = -1.0 / steps
    for i in range(steps):
        tval = 1.0 + i * dt
        t = torch.full((len(x),), tval)
        if cond is not None and w is not None:
            v = cfg_combine(velocity_model(x, t, null), velocity_model(x, t, cond), w)
        else:
            v = velocity_model(x, t, cond)
        x = x + dt * v
    return x