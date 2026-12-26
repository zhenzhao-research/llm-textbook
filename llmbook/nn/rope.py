"""RoPE（旋转位置编码）CPU 参考实现（1.4 / 1.5 共用）。

输入 x: [B,n,h,d_h]；positions: [n]（默认 arange(n)）。
只作用于 Q/K，不作用于 V；d_h 必须为偶数。
"""

from __future__ import annotations

import torch
from torch import Tensor


def apply_rope(x: Tensor, positions: Tensor | None = None, base: float = 10000.0) -> Tensor:
    """对 [B,n,h,d_h] 张量施加 RoPE，返回同形状张量。

    相邻维度成对 (x_{2j}, x_{2j+1}) 旋转：
      y_{2j}   = x_{2j} cosθ_j − x_{2j+1} sinθ_j
      y_{2j+1} = x_{2j} sinθ_j + x_{2j+1} cosθ_j
    其中 θ_j = position / base^(2j/d_h)。
    """
    if x.ndim != 4:
        raise ValueError(f"x 需要 4 维 [B,n,h,d_h]，收到 {tuple(x.shape)}")
    d_h = x.shape[-1]
    if d_h % 2 != 0:
        raise ValueError("RoPE 要求 d_h 为偶数")
    n = x.shape[1]
    compute_dtype = torch.float64 if x.dtype == torch.float64 else torch.float32
    if positions is None:
        pos = torch.arange(n, device=x.device, dtype=compute_dtype)
    else:
        pos = positions.to(device=x.device, dtype=compute_dtype)
        if pos.ndim != 1 or pos.numel() != n:
            raise ValueError("positions 需要长度为 n 的一维张量")
    inv_freq = base ** (-torch.arange(0, d_h, 2, device=x.device, dtype=compute_dtype) / d_h)
    angles = pos[:, None] * inv_freq[None, :]  # [n,d_h/2]
    cos = angles.cos().to(dtype=x.dtype)[None, :, None, :]
    sin = angles.sin().to(dtype=x.dtype)[None, :, None, :]
    x_even = x[..., 0::2]
    x_odd = x[..., 1::2]
    out = torch.empty_like(x)
    out[..., 0::2] = x_even * cos - x_odd * sin
    out[..., 1::2] = x_even * sin + x_odd * cos
    return out


def sinusoidal_encoding(n: int, d_model: int, base: float = 10000.0) -> Tensor:
    """正弦/余弦位置编码，返回 [n,d_model]。"""
    if d_model % 2 != 0:
        raise ValueError("d_model 需要偶数")
    pos = torch.arange(n, dtype=torch.float64)[:, None]
    div = base ** (torch.arange(0, d_model, 2, dtype=torch.float64) / d_model)
    angles = pos / div[None, :]
    pe = torch.empty(n, d_model, dtype=torch.float64)
    pe[:, 0::2] = torch.sin(angles)
    pe[:, 1::2] = torch.cos(angles)
    return pe