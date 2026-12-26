"""2.5 优化动力学：warmup / cosine / WSD 调度、梯度累积与 spike 诊断。

本模块只做 CPU 可验证的轻量组件，不重新实现优化器；`Trainer` 仍是卷 1 的默认
cosine 训练器。这里新增：
- `build_schedule`：独立返回每一步学习率（支持 cosine、WSD、constant）；
- `train_with_accum`：一次优化器更新内累积 `n_accum` 个 micro-batch，按平均损失反传，
  记录裁剪前全局梯度范数并在超过 `clip_norm` 时裁剪；
- `detect_spike`：基于前 `window` 步中位数的损失/梯度尖峰检测；
- `z_loss`：logits 的 log-sum-exp 平方惩罚（调用方决定系数）。
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Mapping
from statistics import median
from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from llmbook.train.trainer import token_cross_entropy


def _validate_schedule_args(warmup: int, total_steps: int, eta_max: float, eta_min: float) -> None:
    if isinstance(total_steps, bool) or int(total_steps) != total_steps or total_steps < 1:
        raise ValueError("total_steps 必须为正整数")
    if isinstance(warmup, bool) or int(warmup) != warmup or warmup < 0 or warmup > total_steps:
        raise ValueError("warmup 必须是 [0, total_steps] 内的整数")
    if not math.isfinite(eta_max) or eta_max <= 0.0:
        raise ValueError("eta_max 必须为正有限数")
    if not math.isfinite(eta_min) or eta_min < 0.0:
        raise ValueError("eta_min 必须为非负有限数")
    if eta_min > eta_max:
        raise ValueError("eta_min 不能大于 eta_max")


def build_schedule(
    name: str,
    warmup: int,
    total_steps: int,
    eta_max: float,
    eta_min: float,
) -> list[float]:
    """返回长度 `total_steps` 的逐步学习率列表（step 0..total_steps-1）。

    - 三种调度均先线性 warmup：从 `0.1 * eta_max` 升到 `eta_max`（与 1.6 Trainer 一致）。
    - `cosine`：warmup 后按 `eta_min + 0.5(eta_max-eta_min)(1+cos(pi*p))` 衰减，
      最后一步恰为 `eta_min`。
    - `wsd`：warmup 后保持 `eta_max`，最后 10% 步（至少 1 步）线性降到 `eta_min`。
    - `constant`：warmup 后恒为 `eta_max`（无末尾衰减，只作对照）。
    """
    _validate_schedule_args(int(warmup), int(total_steps), float(eta_max), float(eta_min))
    name = str(name).lower()
    if name not in {"cosine", "wsd", "constant"}:
        raise ValueError("未知调度名，仅支持 cosine / wsd / constant")
    T = int(total_steps)
    w = int(warmup)
    hi, lo = float(eta_max), float(eta_min)
    start = hi * 0.1
    out: list[float] = []
    decay_start = max(w, T - max(1, int(round(0.1 * T))))
    denom_cos = max(1, T - w - 1)
    denom_decay = max(1, T - 1 - decay_start)
    for s in range(T):
        if w > 0 and s < w:
            lr = start + (hi - start) * (s / w)
        elif name == "cosine":
            p = min(1.0, max(0.0, (s - w) / denom_cos))
            lr = lo + 0.5 * (hi - lo) * (1.0 + math.cos(math.pi * p))
        elif name == "wsd":
            if s < decay_start:
                lr = hi
            else:
                p = min(1.0, max(0.0, (s - decay_start) / denom_decay))
                lr = hi + (lo - hi) * p
        else:  # constant
            lr = hi
        out.append(float(lr))
    return out


def _next_batch(loader: Iterable[tuple[Tensor, Tensor]] | Callable[[], tuple[Tensor, Tensor]]) -> tuple[Tensor, Tensor]:
    batch = loader() if callable(loader) else next(iter(loader))  # type: ignore[arg-type]
    if not (isinstance(batch, (tuple, list)) and len(batch) == 2):
        raise ValueError("loader 必须产出 (x, y) 二元组")
    x, y = batch
    if not (isinstance(x, Tensor) and isinstance(y, Tensor)):
        raise TypeError("x 和 y 必须是 Tensor")
    return x, y


def train_with_accum(
    model: nn.Module,
    loader: Iterable[tuple[Tensor, Tensor]] | Callable[[], tuple[Tensor, Tensor]],
    n_accum: int,
    clip_norm: float,
    *,
    optimizer: torch.optim.Optimizer | None = None,
    lr: float = 1e-3,
    loss_scale: float = 1.0,
) -> dict[str, Any]:
    """执行一次优化器更新：累积 `n_accum` 个 micro-batch 的平均损失并反传。

    `loader` 可以是可迭代对象（每次调用消费 `n_accum` 个 batch，用尽即报错），
    也可以是无参 callable（每步返回一个 `(x, y)` micro-batch，适合循环实验）。
    返回 `loss`（未乘 `loss_scale` 的平均原始损失）、`grad_norm`（裁剪前全局 L2 范数）、
    `clipped`、`post_clip_norm`、`micro_losses`、`n_accum` 与 `loss_scale`。
    `loss_scale` 仅用于 Lab 的坏 batch/大梯度注入，默认 1.0。
    """
    if isinstance(n_accum, bool) or int(n_accum) != n_accum or n_accum < 1:
        raise ValueError("n_accum 必须为正整数")
    if not math.isfinite(clip_norm) or clip_norm <= 0.0:
        raise ValueError("clip_norm 必须为正有限数")
    if not math.isfinite(float(loss_scale)) or float(loss_scale) <= 0.0:
        raise ValueError("loss_scale 必须为正有限数")
    loss_scale = float(loss_scale)
    n_accum = int(n_accum)
    if optimizer is None:
        optimizer = torch.optim.AdamW(model.parameters(), lr=float(lr), betas=(0.9, 0.95))
    if isinstance(loader, Iterable) and not callable(loader):
        iterator = iter(loader)
    else:
        iterator = None
    model.train()
    optimizer.zero_grad(set_to_none=True)
    micro_losses: list[float] = []
    total = 0.0
    for _ in range(n_accum):
        if iterator is not None:
            try:
                x, y = next(iterator)
            except StopIteration as exc:
                raise ValueError(f"loader 提前耗尽：需要 {n_accum} 个 micro-batch") from exc
        else:
            x, y = _next_batch(loader)
        logits = model(x)
        loss = token_cross_entropy(logits, y)
        if not bool(torch.isfinite(loss)):
            raise FloatingPointError("micro-batch 损失非有限，训练发散")
        (loss * loss_scale / n_accum).backward()
        loss_value = float(loss.detach().item())
        total += loss_value
        micro_losses.append(loss_value)
    params = [p for p in model.parameters() if p.requires_grad]
    grad_norm = float(torch.nn.utils.clip_grad_norm_(params, float(clip_norm)).detach().item())
    clipped = grad_norm > float(clip_norm)
    post_clip_norm = min(grad_norm, float(clip_norm))
    optimizer.step()
    return {
        "loss": total / n_accum,
        "grad_norm": grad_norm,
        "clipped": bool(clipped),
        "post_clip_norm": float(post_clip_norm),
        "micro_losses": micro_losses,
        "n_accum": n_accum,
        "loss_scale": loss_scale,
    }


def detect_spike(
    losses: Iterable[float],
    grad_norms: Iterable[float],
    *,
    loss_ratio: float = 1.5,
    grad_ratio: float = 3.0,
    min_grad: float = 1e-3,
    window: int = 5,
) -> dict[str, Any]:
    """用前 `window` 步中位数作基线，标记损失或梯度范数的尖峰。

    判据（严格大于）：`loss[i] > loss_ratio * median(loss[i-window:i])` 或
    `grad[i] > max(min_grad, grad_ratio * median(grad[i-window:i]))`。
    前 `window` 步没有足够历史时用已有历史（i=0 不标记）。
    """
    l = [float(x) for x in losses]
    g = [float(x) for x in grad_norms]
    if not l or len(l) != len(g):
        raise ValueError("losses 与 grad_norms 必须等长且非空")
    if window < 1:
        raise ValueError("window 必须 >= 1")
    if loss_ratio <= 1.0 or grad_ratio <= 1.0:
        raise ValueError("loss_ratio 与 grad_ratio 必须 > 1")
    loss_spikes: list[int] = []
    grad_spikes: list[int] = []
    for i in range(1, len(l)):
        lo = max(0, i - window)
        l_base = median(l[lo:i])
        g_base = median(g[lo:i])
        if math.isfinite(l[i]) and l[i] > loss_ratio * max(l_base, 1e-12):
            loss_spikes.append(i)
        if math.isfinite(g[i]) and g[i] > max(min_grad, grad_ratio * max(g_base, 1e-12)):
            grad_spikes.append(i)
    return {
        "loss_spikes": loss_spikes,
        "grad_spikes": grad_spikes,
        "spike_steps": sorted(set(loss_spikes) | set(grad_spikes)),
        "n_spikes": len(set(loss_spikes) | set(grad_spikes)),
        "loss_ratio": float(loss_ratio),
        "grad_ratio": float(grad_ratio),
        "min_grad": float(min_grad),
        "window": int(window),
        "method": "preceding_window_median_threshold",
    }


def z_loss(logits: Tensor) -> Tensor:
    """z-loss：对每个 token 的 log-sum-exp(logits) 取平方后求 batch/token 平均。

    返回未乘系数的标量；实际目标为 `ce + coef * z_loss`，典型 coef 为 1e-4 量级。
    """
    if logits.ndim < 2:
        raise ValueError("logits 至少需要 [..., V] 两维")
    lse = torch.logsumexp(logits.float(), dim=-1)
    return (lse * lse).mean()


__all__ = ["build_schedule", "train_with_accum", "detect_spike", "z_loss"]