"""3.4 量化教学实现：逐张量/分组仿射量化与简化 GPTQ。

约定与边界：
- `quantize_tensor(x, bits, group_size, sym)` 沿最后一维分组，支持任意前导维；
- `bits` 为 2–16；`sym=True` 用有符号整数范围 `[-qmax,qmax]`，
  `sym=False` 用 `[0,2^bits-1]`；
- 返回的 `q` 是 `int32` 概念整数（不代表实际存储位宽），`scale`/`zero` 已按组
  广播到与 `x` 同形，使 `dequantize_tensor(q, scale, zero)` 只需三个参数；
- 字节比例按 `bits/16` 计（16-bit 基线），不含 scale/zero/对齐元数据；
- `gptq_quantize` 是教学用逐列 Hessian 补偿：组内先由组初值算 scale/zero，
  再逐列量化并按 `[W_k;W_v]` 之外的单权重矩阵的逆 Hessian 上三角因子做补偿；
  不是某个库的 bit-exact GPTQ，也不处理 act-order/true-sequential 等工程细节。
"""

from __future__ import annotations

import math

import torch
from torch import Tensor


def _validate_bits(bits: int) -> tuple[int, int, int]:
    if isinstance(bits, bool) or int(bits) != bits or not (2 <= int(bits) <= 16):
        raise ValueError("bits 必须为 2–16 的整数")
    bits = int(bits)
    qmax = (1 << (bits - 1)) - 1
    return bits, -qmax, qmax


def _validate_group_size(group_size: int | None, cols: int) -> int:
    if group_size is None:
        return cols
    if isinstance(group_size, bool) or int(group_size) != group_size or int(group_size) <= 0:
        raise ValueError("group_size 必须为正整数或 None")
    return min(int(group_size), cols)


def quantize_tensor(x: Tensor, bits: int = 4, group_size: int | None = 64, sym: bool = True):
    """分组仿射量化，返回 `(q, scale, zero)`。

    `scale` 与 `zero` 的形状与 x 相同（组内广播），这是为了让三参数
    `dequantize_tensor(q, scale, zero)` 可直接还原；因此本函数的数据结构
    不是紧凑打包格式，`q` 也不做位压缩。
    """
    if not isinstance(x, Tensor):
        raise TypeError("x 必须是 Tensor")
    if not torch.isfinite(x).all():
        raise ValueError("x 含有 NaN/Inf")
    if x.is_complex():
        raise ValueError("x 必须是实数张量")
    bits_i, qmin_sym, qmax_sym = _validate_bits(bits)
    original_shape = tuple(x.shape)
    if x.ndim == 0:
        raise ValueError("x 至少需要 1 维")
    x2 = x.float().reshape(-1, x.shape[-1]) if x.ndim > 1 else x.float().reshape(1, -1)
    rows, cols = x2.shape
    if cols == 0 or rows == 0:
        raise ValueError("x 不能为空")
    gs = _validate_group_size(group_size, cols)
    n_groups = math.ceil(cols / gs)
    padded_cols = n_groups * gs
    if padded_cols != cols:
        pad = torch.zeros(rows, padded_cols - cols, dtype=torch.float32, device=x.device)
        xp = torch.cat([x2, pad], dim=-1)
    else:
        xp = x2
    xg = xp.reshape(rows, n_groups, gs)
    if sym:
        qmax = max(1, qmax_sym)
        qmin = -qmax
        max_abs = xg.abs().amax(dim=-1)
        scale = max_abs / qmax
        scale = torch.where(scale > 0, scale, torch.ones_like(scale))
        zero = torch.zeros_like(scale)
        q = torch.clamp(torch.round(xg / scale.unsqueeze(-1)), qmin, qmax)
    else:
        qmin, qmax = 0, (1 << bits_i) - 1
        xmin = xg.amin(dim=-1)
        xmax = xg.amax(dim=-1)
        scale = (xmax - xmin) / (qmax - qmin)
        scale = torch.where(scale > 0, scale, torch.ones_like(scale))
        zero = torch.clamp(torch.round(qmin - xmin / scale), qmin, qmax)
        q = torch.clamp(torch.round(xg / scale.unsqueeze(-1) + zero.unsqueeze(-1)), qmin, qmax)
    # 去掉 padding，按组广播回原形状
    q = q.reshape(rows, padded_cols)[:, :cols]
    scale_full = scale.repeat_interleave(gs, dim=-1)[:, :cols]
    zero_full = zero.repeat_interleave(gs, dim=-1)[:, :cols]
    return (
        q.reshape(original_shape).to(torch.int32),
        scale_full.reshape(original_shape),
        zero_full.reshape(original_shape),
    )


def dequantize_tensor(q: Tensor, scale: Tensor, zero: Tensor) -> Tensor:
    """反量化：`(q - zero) * scale`；q/scale/zero 必须同形。"""
    if not (isinstance(q, Tensor) and isinstance(scale, Tensor) and isinstance(zero, Tensor)):
        raise TypeError("q/scale/zero 必须是 Tensor")
    if q.shape != scale.shape or q.shape != zero.shape:
        raise ValueError(f"q/scale/zero 形状必须一致，收到 {tuple(q.shape)}/{tuple(scale.shape)}/{tuple(zero.shape)}")
    return (q.float() - zero.float()) * scale.float()


def _naive_quant(weight: Tensor, bits: int, group_size: int, sym: bool) -> Tensor:
    q, scale, zero = quantize_tensor(weight, bits=bits, group_size=group_size, sym=sym)
    return dequantize_tensor(q, scale, zero)


def gptq_quantize(
    weight: Tensor,
    activations: Tensor,
    bits: int = 4,
    group_size: int | None = 64,
    damp: float = 0.01,
    sym: bool = True,
) -> dict:
    """教学版 GPTQ：按组固定 scale/zero，逐列量化 + 逆 Hessian 上三角补偿。

    目标近似最小化 `tr((W-W_hat) H (W-W_hat)^T)`，`H = X^T X / n`。
    返回朴素量化与 GPTQ 的权重、输出残差（输出以 `W @ X.T` 计算，MSE 为
    对输出元素的均方误差），以及 `dequantized` 权重。
    """
    if weight.ndim != 2 or activations.ndim != 2:
        raise ValueError("weight 需要 [out,in]，activations 需要 [n,in]")
    if weight.shape[1] != activations.shape[1]:
        raise ValueError("weight 与 activations 的输入维度必须一致")
    if not (torch.isfinite(weight).all() and torch.isfinite(activations).all()):
        raise ValueError("weight/activations 含 NaN/Inf")
    if not (0 <= damp < 1):
        raise ValueError("damp 必须在 [0,1) 内")
    W = weight.detach().float().clone()
    X = activations.detach().float()
    out_f, in_f = W.shape
    gs = _validate_group_size(group_size, in_f)
    bits_i, qmin_sym, qmax_sym = _validate_bits(bits)

    # 朴素基线：所有组独立量化
    W_naive = _naive_quant(W, bits_i, gs, sym)

    # Hessian 与上三角 Cholesky 因子
    H = (X.T @ X) / max(1, X.shape[0])
    diag_mean = float(torch.diagonal(H).mean().item())
    H = H + (damp * max(diag_mean, 1e-8)) * torch.eye(in_f, dtype=torch.float32, device=W.device)
    try:
        Hinv = torch.linalg.inv(H)
        # 取上三角因子 U，使 U^T U ≈ H^{-1}（数值上不要求严格正交）
        U = torch.linalg.cholesky(Hinv, upper=True)
    except RuntimeError as exc:
        raise ValueError("Hessian 不是正定矩阵；可增大 damp") from exc

    W_work = W.clone()
    W_hat = torch.zeros_like(W)
    for gs0 in range(0, in_f, gs):
        ge = min(gs0 + gs, in_f)
        # 用组开始时的权重确定整组的 scale/zero（后续列补偿不改变 scale）
        _, scale_full, zero_full = quantize_tensor(W_work[:, gs0:ge], bits=bits_i, group_size=ge - gs0, sym=sym)
        scale = scale_full[:, 0]  # [out]
        zero = zero_full[:, 0]
        if sym:
            qmin, qmax = -max(1, qmax_sym), max(1, qmax_sym)
        else:
            qmin, qmax = 0, (1 << bits_i) - 1
        for j in range(gs0, ge):
            col = W_work[:, j]
            if sym:
                q = torch.clamp(torch.round(col / scale), qmin, qmax)
                deq = q * scale
            else:
                q = torch.clamp(torch.round(col / scale + zero), qmin, qmax)
                deq = (q - zero) * scale
            W_hat[:, j] = deq
            # 补偿未量化列（仅组内或后续列都更新；这里更新 j+1..in_f-1）
            if j + 1 < in_f:
                err = (col - deq) / U[j, j].clamp_min(1e-8)
                W_work[:, j + 1 :] -= err.unsqueeze(1) * U[j, j + 1 :].unsqueeze(0)

    # 输出残差：W @ X.T
    out_ref = W @ X.T
    out_naive = W_naive @ X.T
    out_gptq = W_hat @ X.T
    return {
        "dequantized": W_hat,
        "naive_dequantized": W_naive,
        "bits": bits_i,
        "group_size": gs,
        "sym": bool(sym),
        "gptq_weight_mse": float(((W_hat - W) ** 2).mean().item()),
        "naive_weight_mse": float(((W_naive - W) ** 2).mean().item()),
        "gptq_output_mse": float(((out_gptq - out_ref) ** 2).mean().item()),
        "naive_output_mse": float(((out_naive - out_ref) ** 2).mean().item()),
        "gptq_output_cosine": float(
            torch.nn.functional.cosine_similarity(out_ref.reshape(1, -1), out_gptq.reshape(1, -1), dim=-1).item()
        ),
        "naive_output_cosine": float(
            torch.nn.functional.cosine_similarity(out_ref.reshape(1, -1), out_naive.reshape(1, -1), dim=-1).item()
        ),
    }


__all__ = ["quantize_tensor", "dequantize_tensor", "gptq_quantize"]