"""1.5 Transformer Block：归一化、RoPE 多头注意力、FFN、Pre/Post-LN 残差块。"""

from __future__ import annotations

import math
from typing import Optional

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from llmbook.config import GPTConfig
from llmbook.nn.attention import MultiHeadAttention, scaled_dot_product_attention
from llmbook.nn.rope import apply_rope


class RMSNorm(nn.Module):
    """RMSNorm：不减均值，只按均方根归一化，保留逐通道可学习缩放。"""

    def __init__(self, d_model: int, eps: float = 1e-6) -> None:
        super().__init__()
        if d_model <= 0:
            raise ValueError("d_model 必须为正整数")
        self.d_model = int(d_model)
        self.eps = float(eps)
        self.weight = nn.Parameter(torch.ones(d_model))

    def forward(self, x: Tensor) -> Tensor:
        if x.shape[-1] != self.d_model:
            raise ValueError(f"最后一维应为 {self.d_model}，收到 {tuple(x.shape)}")
        rms = torch.rsqrt(x.pow(2).mean(dim=-1, keepdim=True) + self.eps)
        return x * rms * self.weight


def build_norm(norm: str, d_model: int) -> nn.Module:
    """`rmsnorm` 返回 RMSNorm；`layernorm` 返回无偏置 LayerNorm（与参数量口径一致）。"""
    norm = norm.lower()
    if norm == "rmsnorm":
        return RMSNorm(d_model)
    if norm == "layernorm":
        return nn.LayerNorm(d_model, bias=False)
    raise ValueError(f"未知 norm: {norm!r}（支持 rmsnorm / layernorm）")


class RotaryMultiHeadAttention(MultiHeadAttention):
    """在 Q/K 上施加 RoPE 的多头自注意力；Q/K/V/O 投影与基类一致，不改变参数量。"""

    def __init__(
        self,
        d_model: int,
        n_heads: int,
        dropout: float = 0.0,
        rope_base: float = 10000.0,
    ) -> None:
        super().__init__(d_model=d_model, n_heads=n_heads, dropout=dropout)
        if self.d_head % 2 != 0:
            raise ValueError("RoPE 要求每个头的维度 d_head 为偶数")
        self.rope_base = float(rope_base)

    def forward(
        self,
        x_q: Tensor,
        x_k: Optional[Tensor] = None,
        x_v: Optional[Tensor] = None,
        mask=None,
        return_weights: bool = False,
        positions: Optional[Tensor] = None,
    ):
        if x_q.ndim != 3 or x_q.shape[-1] != self.d_model:
            raise ValueError(f"x_q 需要形状 [B,n,d_model={self.d_model}]，收到 {tuple(x_q.shape)}")
        if x_k is not None or x_v is not None:
            raise ValueError("RotaryMultiHeadAttention 仅实现自注意力（x_k/x_v 必须为 None）")
        q = self._split_heads(self.W_q(x_q))  # [B,h,n,d_h]
        k = self._split_heads(self.W_k(x_q))
        v = self._split_heads(self.W_v(x_q))
        # apply_rope 的输入约定是 [B,n,h,d_h]；注意力内部是 [B,h,n,d_h]。
        q = apply_rope(q.transpose(1, 2), positions=positions, base=self.rope_base).transpose(1, 2)
        k = apply_rope(k.transpose(1, 2), positions=positions, base=self.rope_base).transpose(1, 2)
        out, weights = scaled_dot_product_attention(
            q, k, v, mask=mask, is_causal=False,
            dropout_p=self.dropout, training=self.training,
        )
        b, n_q, _ = x_q.shape
        merged = out.transpose(1, 2).contiguous().view(b, n_q, self.d_model)
        out = self.W_o(merged)
        if return_weights:
            return out, weights
        return out


class SwiGLU(nn.Module):
    """SwiGLU 门控 FFN：W_down(SiLU(W_gate x) ⊙ W_up x)，三个无偏置线性层。"""

    def __init__(self, d_model: int, d_ff: int) -> None:
        super().__init__()
        self.w_gate = nn.Linear(d_model, d_ff, bias=False)
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: Tensor) -> Tensor:
        return self.w_down(F.silu(self.w_gate(x)) * self.w_up(x))


class StandardFFN(nn.Module):
    """标准两层 FFN（GELU），只用于对照；`param_count` 默认按 SwiGLU 口径。"""

    def __init__(self, d_model: int, d_ff: int) -> None:
        super().__init__()
        self.w_up = nn.Linear(d_model, d_ff, bias=False)
        self.w_down = nn.Linear(d_ff, d_model, bias=False)

    def forward(self, x: Tensor) -> Tensor:
        return self.w_down(F.gelu(self.w_up(x)))


class TransformerBlock(nn.Module):
    """GPT 风格 Transformer block。

    pre_norm=True:  x' = x + Attn(Norm(x)); y = x' + FFN(Norm(x'))
    pre_norm=False: x' = Norm(x + Attn(x)); y = Norm(x' + FFN(x'))
    `mask` 使用 1.3 约定的 `"causal"` 字符串；`positions` 传给 RoPE 注意力。
    """

    def __init__(
        self,
        d_model: int,
        n_head: int,
        d_ff: int,
        dropout: float = 0.0,
        norm: str = "rmsnorm",
        ffn: str = "swiglu",
        pre_norm: bool = True,
        use_rope: bool = True,
        rope_base: float = 10000.0,
    ) -> None:
        super().__init__()
        self.d_model = int(d_model)
        self.pre_norm = bool(pre_norm)
        self.use_rope = bool(use_rope)
        self.norm1 = build_norm(norm, d_model)
        self.norm2 = build_norm(norm, d_model)
        if use_rope:
            self.attn = RotaryMultiHeadAttention(
                d_model=d_model, n_heads=n_head, dropout=dropout, rope_base=rope_base,
            )
        else:
            self.attn = MultiHeadAttention(d_model=d_model, n_heads=n_head, dropout=dropout)
        ffn_kind = ffn.lower()
        if ffn_kind == "swiglu":
            self.ffn = SwiGLU(d_model, d_ff)
        elif ffn_kind == "standard":
            self.ffn = StandardFFN(d_model, d_ff)
        else:
            raise ValueError(f"未知 ffn: {ffn!r}（支持 swiglu / standard）")
        self.dropout = nn.Dropout(dropout)

    def _attn(self, x: Tensor, mask, positions: Optional[Tensor]) -> Tensor:
        if self.use_rope:
            return self.attn(x, mask=mask, positions=positions)
        return self.attn(x, mask=mask)

    def forward(self, x: Tensor, mask=None, positions: Optional[Tensor] = None) -> Tensor:
        if x.shape[-1] != self.d_model:
            raise ValueError(f"特征维应为 {self.d_model}，收到 {tuple(x.shape)}")
        if self.pre_norm:
            h = self.norm1(x)
            x = x + self.dropout(self._attn(h, mask, positions))
            h = self.norm2(x)
            x = x + self.dropout(self.ffn(h))
            return x
        # Post-LN：先做子层与残差相加，再对结果归一化。
        x = self.norm1(x + self.dropout(self._attn(x, mask, positions)))
        x = self.norm2(x + self.dropout(self.ffn(x)))
        return x


__all__ = [
    "GPTConfig",
    "RMSNorm",
    "build_norm",
    "RotaryMultiHeadAttention",
    "SwiGLU",
    "StandardFFN",
    "TransformerBlock",
]