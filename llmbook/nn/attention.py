"""1.3 Attention 机制的 CPU 参考实现。

统一符号：B=batch, n=序列长度, h=头数, d_h=单头维度, d_model=h·d_h。
mask 语义：
- bool 张量：True 表示该位置可见（保留），False 表示屏蔽；
- float 张量：加法 mask（0 保留，负无穷/大负数屏蔽）；
- MultiHeadAttention.forward 额外接受字符串 "causal" 表示标准因果 mask。
"""

from __future__ import annotations

import math
from typing import Optional, Union

import torch
from torch import Tensor, nn
import torch.nn.functional as F

Mask = Optional[Union[Tensor, str]]


def causal_mask(n: int, device: Optional[torch.device] = None) -> Tensor:
    """返回 [n,n] bool 下三角 mask，True=可见。"""
    return torch.tril(torch.ones(n, n, dtype=torch.bool, device=device))


def _apply_mask(scores: Tensor, mask: Optional[Tensor], is_causal: bool) -> Tensor:
    """对打分张量施加 bool / 加法 / 因果 mask；返回加过 mask 的 scores。"""
    n_q, n_k = scores.shape[-2], scores.shape[-1]
    keep_bool: Optional[Tensor] = None
    if is_causal:
        if n_q != n_k:
            raise ValueError("is_causal=True 仅支持 n_q == n_k")
        keep_bool = causal_mask(n_q, device=scores.device)
    if mask is not None:
        if isinstance(mask, str):
            if mask != "causal":
                raise ValueError(f"未知字符串 mask: {mask!r}")
            if n_q != n_k:
                raise ValueError("mask='causal' 仅支持 n_q == n_k")
            m = causal_mask(n_q, device=scores.device)
            keep_bool = m if keep_bool is None else (keep_bool & m)
        elif mask.dtype == torch.bool:
            m = mask.to(scores.device)
            if m.shape[-2:] != (n_q, n_k):
                raise ValueError(f"mask 形状 {tuple(m.shape)} 与打分 {(n_q, n_k)} 不匹配")
            keep_bool = m if keep_bool is None else (keep_bool & m)
        else:
            m = mask.to(device=scores.device, dtype=scores.dtype)
            if m.shape[-2:] != (n_q, n_k):
                raise ValueError(f"mask 形状 {tuple(m.shape)} 与打分 {(n_q, n_k)} 不匹配")
            scores = scores + m
    if keep_bool is not None:
        scores = scores.masked_fill(~keep_bool, float("-inf"))
    return scores


def scaled_dot_product_attention(
    q: Tensor,
    k: Tensor,
    v: Tensor,
    mask: Optional[Tensor] = None,
    is_causal: bool = False,
    dropout_p: float = 0.0,
    training: bool = False,
    scale: bool = True,
) -> tuple[Tensor, Tensor]:
    """单头缩放点积注意力。

    输入 q [..., n_q, d_h], k [..., n_k, d_h], v [..., n_k, d_v]；
    返回 (out, A)，out [..., n_q, d_v]，A [..., n_q, n_k]。
    注意：全屏蔽行在 softmax 后为 NaN，这是有意保留的数值行为（1.3 常见误区）。
    """
    d_h = q.shape[-1]
    scores = torch.matmul(q, k.transpose(-2, -1))
    if scale:
        scores = scores / math.sqrt(d_h)
    scores = _apply_mask(scores, mask, is_causal)
    attn = torch.softmax(scores, dim=-1)
    if dropout_p > 0.0 and training:
        attn = F.dropout(attn, p=dropout_p, training=True)
    out = torch.matmul(attn, v)
    return out, attn


def softmax_grad(attn: Tensor, grad_attn: Tensor) -> Tensor:
    """行 softmax 的梯度：G_S = A ⊙ (G_A − ((A ⊙ G_A)1_n)1_nᵀ)。

    对每个 query 行 i：G_S[i,j] = A[i,j] * (G_A[i,j] - Σ_k A[i,k] G_A[i,k])。
    直接按行求和并广播，与 v2.3 §5 的修正公式一致。
    """
    inner = (attn * grad_attn).sum(dim=-1, keepdim=True)
    return attn * (grad_attn - inner)


def attention_gradients(
    q: Tensor,
    k: Tensor,
    v: Tensor,
    grad_out: Tensor,
    mask: Optional[Tensor] = None,
    is_causal: bool = False,
) -> dict[str, Tensor]:
    """单头注意力的解析梯度（[n,d_h] 二维输入），供 gradcheck / 手算对照。"""
    out, attn = scaled_dot_product_attention(q, k, v, mask=mask, is_causal=is_causal)
    # 这里不直接使用 out，仅用 attn 与 grad_out；保留 out 便于调用方校验
    del out
    grad_attn = torch.matmul(grad_out, v.transpose(-2, -1))
    grad_v = torch.matmul(attn.transpose(-2, -1), grad_out)
    grad_scores = softmax_grad(attn, grad_attn)
    d_h = q.shape[-1]
    grad_q = torch.matmul(grad_scores, k) / math.sqrt(d_h)
    grad_k = torch.matmul(grad_scores.transpose(-2, -1), q) / math.sqrt(d_h)
    return {"q": grad_q, "k": grad_k, "v": grad_v, "attn": attn}


class ScaledDotProductAttention(nn.Module):
    """单头注意力模块，返回 out 或 (out, weights)。"""

    def __init__(self, dropout: float = 0.0):
        super().__init__()
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout 必须在 [0,1) 内")
        self.dropout = float(dropout)

    def forward(
        self,
        q: Tensor,
        k: Tensor,
        v: Tensor,
        mask: Optional[Tensor] = None,
        is_causal: bool = False,
        return_weights: bool = False,
        scale: bool = True,
    ):
        out, weights = scaled_dot_product_attention(
            q, k, v, mask=mask, is_causal=is_causal,
            dropout_p=self.dropout, training=self.training, scale=scale,
        )
        if return_weights:
            return out, weights
        return out


class MultiHeadAttention(nn.Module):
    """多头注意力：Q/K/V 四个无偏置线性投影 + 分头 + 拼接 + 输出投影 W_O。

    输入 [B, n, d_model]；默认 x_k=x_v=x_q（自注意力）。
    forward 返回 out [B, n_q, d_model] 或 (out, weights)，
    weights 形状 [B, h, n_q, n_k]（所有头，不取平均）。
    """

    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.0):
        super().__init__()
        if d_model <= 0 or n_heads <= 0 or d_model % n_heads != 0:
            raise ValueError("d_model 必须为正整数且能被 n_heads 整除")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout 必须在 [0,1) 内")
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.d_head = self.d_model // self.n_heads
        self.dropout = float(dropout)
        self.W_q = nn.Linear(self.d_model, self.d_model, bias=False)
        self.W_k = nn.Linear(self.d_model, self.d_model, bias=False)
        self.W_v = nn.Linear(self.d_model, self.d_model, bias=False)
        self.W_o = nn.Linear(self.d_model, self.d_model, bias=False)
        self._init_weights()

    def _init_weights(self) -> None:
        for linear in (self.W_q, self.W_k, self.W_v, self.W_o):
            nn.init.xavier_uniform_(linear.weight)

    def _split_heads(self, x: Tensor) -> Tensor:
        # [B,n,d_model] -> [B,h,n,d_h]
        b, n, _ = x.shape
        return x.view(b, n, self.n_heads, self.d_head).transpose(1, 2)

    def forward(
        self,
        x_q: Tensor,
        x_k: Optional[Tensor] = None,
        x_v: Optional[Tensor] = None,
        mask: Mask = None,
        return_weights: bool = False,
    ):
        if x_q.ndim != 3 or x_q.shape[-1] != self.d_model:
            raise ValueError(f"x_q 需要形状 [B,n,d_model={self.d_model}]，收到 {tuple(x_q.shape)}")
        if x_k is None:
            x_k = x_q
        if x_v is None:
            x_v = x_k
        if x_k.ndim != 3 or x_k.shape[-1] != self.d_model:
            raise ValueError("x_k 形状必须为 [B,n_k,d_model]")
        if x_v.ndim != 3 or x_v.shape[-1] != self.d_model:
            raise ValueError("x_v 形状必须为 [B,n_k,d_model]")
        if x_q.shape[0] != x_k.shape[0] or x_k.shape[1] != x_v.shape[1]:
            raise ValueError("batch 或序列长度维度不匹配")

        q = self._split_heads(self.W_q(x_q))
        k = self._split_heads(self.W_k(x_k))
        v = self._split_heads(self.W_v(x_v))
        weights = None
        out, weights = scaled_dot_product_attention(
            q, k, v, mask=mask, is_causal=False,
            dropout_p=self.dropout, training=self.training,
        )
        if isinstance(mask, str) and mask == "causal":
            # _apply_mask 已处理字符串 mask；但 is_causal 为 False 时 mask 直接传给
            # _apply_mask 仍会生效。这里保持代码路径单一，无需重复处理。
            pass
        # [B,h,n_q,d_h] -> [B,n_q,d_model]
        b, n_q, _ = x_q.shape
        merged = out.transpose(1, 2).contiguous().view(b, n_q, self.d_model)
        out = self.W_o(merged)
        if return_weights:
            return out, weights
        return out


def tiled_attention(
    q: Tensor,
    k: Tensor,
    v: Tensor,
    tile: int,
    online: bool = True,
    *,
    causal: bool = True,
) -> Tensor:
    """分块注意力数值模拟：不物化完整 T×T score 矩阵。

    q `[..., n_q, d_h]`、k `[..., n_k, d_h]`、v `[..., n_k, d_v]`。
    `online=True` 按块维护 running max `m`、running sum `l` 与未归一化输出累加器
    `acc`；`online=False` 为同一分块粒度的两遍实现（先求全局行最大值，再累加），
    两者与全局 softmax 数学等价，只用于数值对照。`causal=True` 时要求 n_q==n_k。
    返回与 q 相同的 `[..., n_q, d_v]`（保留 q 的 dtype；内部用 fp32 累加）。
    """
    if not isinstance(tile, int) or isinstance(tile, bool) or tile <= 0:
        raise ValueError("tile 必须为正整数")
    if q.ndim < 2 or k.ndim != q.ndim or v.ndim != q.ndim:
        raise ValueError("q/k/v 必须具有相同维数且至少为 2")
    if q.shape[:-2] != k.shape[:-2] or q.shape[:-2] != v.shape[:-2]:
        raise ValueError("q/k/v 的前导维度必须一致")
    if q.shape[-1] != k.shape[-1] or k.shape[-2] != v.shape[-2]:
        raise ValueError("q/k 的 d_h 必须一致，k/v 的序列长度必须一致")
    n_q, n_k = q.shape[-2], k.shape[-2]
    if causal and n_q != n_k:
        raise ValueError("causal=True 要求 n_q == n_k")
    d_h, d_v = q.shape[-1], v.shape[-1]
    work_dtype = torch.float64 if q.dtype == torch.float64 else torch.float32
    q_w = q.to(work_dtype)
    k_w = k.to(work_dtype)
    v_w = v.to(work_dtype)
    leading = q_w.shape[:-2]
    q_flat = q_w.reshape(-1, n_q, d_h)
    k_flat = k_w.reshape(-1, n_k, d_h)
    v_flat = v_w.reshape(-1, n_k, d_v)
    n_batch = q_flat.shape[0]
    out_flat = torch.zeros(n_batch, n_q, d_v, dtype=work_dtype, device=q.device)
    scale = 1.0 / math.sqrt(d_h)
    eps = 1e-12

    for b in range(n_batch):
        qb, kb, vb = q_flat[b], k_flat[b], v_flat[b]
        for qs in range(0, n_q, tile):
            qe = min(qs + tile, n_q)
            q_blk = qb[qs:qe]  # [nq, d_h]
            q_idx = torch.arange(qs, qe, device=q.device).unsqueeze(1)  # [nq,1]
            if online:
                m = torch.full((qe - qs,), float("-inf"), dtype=work_dtype, device=q.device)
                l = torch.zeros(qe - qs, dtype=work_dtype, device=q.device)
                acc = torch.zeros(qe - qs, d_v, dtype=work_dtype, device=q.device)
                for ks in range(0, n_k, tile):
                    ke = min(ks + tile, n_k)
                    k_blk = kb[ks:ke]
                    v_blk = vb[ks:ke]
                    scores = (q_blk @ k_blk.transpose(-2, -1)) * scale
                    if causal:
                        k_idx = torch.arange(ks, ke, device=q.device).unsqueeze(0)
                        scores = scores.masked_fill(k_idx > q_idx, float("-inf"))
                    block_max = scores.max(dim=-1).values
                    m_new = torch.maximum(m, block_max)
                    # 全屏蔽块（例如因果掩码下位于对角线之后的块）不应产生 NaN
                    m_safe = torch.where(torch.isneginf(m_new), torch.zeros_like(m_new), m_new)
                    alpha = torch.where(
                        torch.isneginf(m), torch.zeros_like(m), torch.exp(m - m_safe)
                    )
                    p = torch.exp(scores - m_safe.unsqueeze(-1))
                    p = torch.where(torch.isneginf(scores), torch.zeros_like(p), p)
                    l = l * alpha + p.sum(dim=-1)
                    acc = acc * alpha.unsqueeze(-1) + p @ v_blk
                    m = m_new
                out_flat[b, qs:qe] = acc / l.clamp_min(eps).unsqueeze(-1)
            else:
                m = torch.full((qe - qs,), float("-inf"), dtype=work_dtype, device=q.device)
                for ks in range(0, n_k, tile):
                    ke = min(ks + tile, n_k)
                    scores = (q_blk @ kb[ks:ke].transpose(-2, -1)) * scale
                    if causal:
                        k_idx = torch.arange(ks, ke, device=q.device).unsqueeze(0)
                        scores = scores.masked_fill(k_idx > q_idx, float("-inf"))
                    m = torch.maximum(m, scores.max(dim=-1).values)
                m_safe = torch.where(torch.isneginf(m), torch.zeros_like(m), m)
                l = torch.zeros(qe - qs, dtype=work_dtype, device=q.device)
                acc = torch.zeros(qe - qs, d_v, dtype=work_dtype, device=q.device)
                for ks in range(0, n_k, tile):
                    ke = min(ks + tile, n_k)
                    scores = (q_blk @ kb[ks:ke].transpose(-2, -1)) * scale
                    if causal:
                        k_idx = torch.arange(ks, ke, device=q.device).unsqueeze(0)
                        scores = scores.masked_fill(k_idx > q_idx, float("-inf"))
                    p = torch.exp(scores - m_safe.unsqueeze(-1))
                    p = torch.where(torch.isneginf(scores), torch.zeros_like(p), p)
                    l = l + p.sum(dim=-1)
                    acc = acc + p @ vb[ks:ke]
                out_flat[b, qs:qe] = acc / l.clamp_min(eps).unsqueeze(-1)

    return out_flat.reshape(*leading, n_q, d_v).to(q.dtype)