"""3.2 注意力变体：MQA/GQA 头共享与 MLA 低秩 KV 压缩（CPU 教学实现）。

约定：
- 输入 x 形状 `[B, T, d_model]`，因果自注意力，无偏置；
- MHA 对照复用 `llmbook.nn.attention.MultiHeadAttention`；
- GQA/MQA 只减少 K/V 头数，查询头数 h 不变；n_kv_heads=1 即 MQA；
- MLA 把 KV 压到低秩隐层 c（共享），缓存只存 c；为便于和 MHA 做“同一
  参考模型”的数值对照，提供 `MLAAttention.from_mha`，用 `[W_k; W_v]` 的
  SVD 初始化低秩投影。该构造是教学对照，不是对真实 MLA 训练流程的复现。
- KV 字节只统计缓存张量本身，不含 scaling/元数据/框架对齐开销。
"""

from __future__ import annotations

import math

import torch
from torch import Tensor, nn

from llmbook.nn.attention import MultiHeadAttention, scaled_dot_product_attention


def _validate_heads(d_model: int, n_heads: int) -> int:
    if int(d_model) != d_model or int(n_heads) != n_heads:
        raise ValueError("d_model 与 n_heads 必须为整数")
    d_model, n_heads = int(d_model), int(n_heads)
    if d_model <= 0 or n_heads <= 0 or d_model % n_heads != 0:
        raise ValueError("d_model 必须为正且能被 n_heads 整除")
    return d_model // n_heads


class GroupedQueryAttention(nn.Module):
    """GQA/MQA：h 个查询头共享 g 个 KV 头（g 整除 h；g=1 为 MQA）。"""

    def __init__(self, d_model: int, n_heads: int, n_kv_heads: int | None = None) -> None:
        super().__init__()
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.d_head = _validate_heads(self.d_model, self.n_heads)
        if n_kv_heads is None:
            n_kv_heads = self.n_heads
        if int(n_kv_heads) != n_kv_heads or int(n_kv_heads) <= 0:
            raise ValueError("n_kv_heads 必须为正整数")
        self.n_kv_heads = int(n_kv_heads)
        if self.n_heads % self.n_kv_heads != 0:
            raise ValueError("n_heads 必须能被 n_kv_heads 整除")
        self.group_size = self.n_heads // self.n_kv_heads
        kv_dim = self.n_kv_heads * self.d_head
        self.W_q = nn.Linear(self.d_model, self.d_model, bias=False)
        self.W_k = nn.Linear(self.d_model, kv_dim, bias=False)
        self.W_v = nn.Linear(self.d_model, kv_dim, bias=False)
        self.W_o = nn.Linear(self.d_model, self.d_model, bias=False)
        for linear in (self.W_q, self.W_k, self.W_v, self.W_o):
            nn.init.xavier_uniform_(linear.weight)

    @classmethod
    def from_mha(cls, mha: MultiHeadAttention, n_kv_heads: int) -> "GroupedQueryAttention":
        """把 MHA 的 K/V 头按组取平均，构造同 Q/O 权重的 GQA 对照。"""
        if not isinstance(mha, MultiHeadAttention):
            raise TypeError("mha 必须是 MultiHeadAttention")
        obj = cls(mha.d_model, mha.n_heads, n_kv_heads)
        with torch.no_grad():
            obj.W_q.weight.copy_(mha.W_q.weight)
            obj.W_o.weight.copy_(mha.W_o.weight)
            if obj.n_kv_heads == obj.n_heads:
                obj.W_k.weight.copy_(mha.W_k.weight)
                obj.W_v.weight.copy_(mha.W_v.weight)
                return obj
            h, dh, d = mha.n_heads, mha.d_head, mha.d_model
            for src, dst in ((mha.W_k, obj.W_k), (mha.W_v, obj.W_v)):
                grouped = src.weight.detach().reshape(obj.n_kv_heads, obj.group_size, dh, d)
                dst.weight.copy_(grouped.mean(dim=1).reshape(obj.n_kv_heads * dh, d))
        return obj

    def forward(self, x: Tensor, mask=None, *, return_weights: bool = False):
        if x.ndim != 3 or x.shape[-1] != self.d_model:
            raise ValueError(f"x 需要 [B,T,{self.d_model}]，收到 {tuple(x.shape)}")
        b, t, _ = x.shape
        q = self.W_q(x).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        k = self.W_k(x).view(b, t, self.n_kv_heads, self.d_head).transpose(1, 2)
        v = self.W_v(x).view(b, t, self.n_kv_heads, self.d_head).transpose(1, 2)
        if self.n_kv_heads != self.n_heads:
            k = k.repeat_interleave(self.group_size, dim=1)
            v = v.repeat_interleave(self.group_size, dim=1)
        out, weights = scaled_dot_product_attention(q, k, v, mask=mask)
        out = out.transpose(1, 2).contiguous().view(b, t, self.d_model)
        out = self.W_o(out)
        if return_weights:
            return out, weights
        return out

    def kv_meta(self, batch: int, seq_len: int, bytes_per_element: int = 2) -> dict:
        b, t, w = int(batch), int(seq_len), int(bytes_per_element)
        if b <= 0 or t <= 0 or w <= 0:
            raise ValueError("batch/seq_len/bytes_per_element 必须为正")
        kv_dim = self.n_kv_heads * self.d_head
        kv_bytes = 2 * b * t * kv_dim * w
        return {
            "scheme": "mqa" if self.n_kv_heads == 1 else "gqa",
            "n_heads": self.n_heads,
            "n_kv_heads": self.n_kv_heads,
            "group_size": self.group_size,
            "d_head": self.d_head,
            "kv_dim_per_token": kv_dim,
            "kv_elements": 2 * b * t * kv_dim,
            "kv_bytes": kv_bytes,
        }


class MLAAttention(nn.Module):
    """简化 MLA：x -> q 与共享低秩隐层 c -> 解压 K/V -> 因果注意力。

    缓存只保存 c（每个 token `kv_rank` 个元素），不存展开后的 K/V；不包含
    decoupled RoPE key、Q 低秩投影或矩阵吸收优化。这里的 `kv_bytes` 是
    “压缩潜变量缓存”口径，用于教学比较，不等同于某个推理框架的精确占用。
    """

    def __init__(self, d_model: int, n_heads: int, kv_rank: int) -> None:
        super().__init__()
        self.d_model = int(d_model)
        self.n_heads = int(n_heads)
        self.d_head = _validate_heads(self.d_model, self.n_heads)
        if int(kv_rank) != kv_rank or int(kv_rank) <= 0:
            raise ValueError("kv_rank 必须为正整数")
        self.kv_rank = int(kv_rank)
        if self.kv_rank > self.d_model:
            raise ValueError("kv_rank 不能大于 d_model")
        self.W_q = nn.Linear(self.d_model, self.d_model, bias=False)
        self.W_dkv = nn.Linear(self.d_model, self.kv_rank, bias=False)
        self.W_uk = nn.Linear(self.kv_rank, self.d_model, bias=False)
        self.W_uv = nn.Linear(self.kv_rank, self.d_model, bias=False)
        self.W_o = nn.Linear(self.d_model, self.d_model, bias=False)
        for linear in (self.W_q, self.W_dkv, self.W_uk, self.W_uv, self.W_o):
            nn.init.xavier_uniform_(linear.weight)

    @classmethod
    def from_mha(cls, mha: MultiHeadAttention, kv_rank: int) -> "MLAAttention":
        """用 `[W_k; W_v]` 的截断 SVD 初始化 MLA，作同一参考模型的低秩对照。"""
        if not isinstance(mha, MultiHeadAttention):
            raise TypeError("mha 必须是 MultiHeadAttention")
        if int(kv_rank) != kv_rank or not (0 < int(kv_rank) <= mha.d_model):
            raise ValueError("kv_rank 必须在 [1, d_model] 内")
        obj = cls(mha.d_model, mha.n_heads, int(kv_rank))
        with torch.no_grad():
            obj.W_q.weight.copy_(mha.W_q.weight)
            obj.W_o.weight.copy_(mha.W_o.weight)
            stacked = torch.cat([mha.W_k.weight.detach(), mha.W_v.weight.detach()], dim=0)
            u, s, vh = torch.linalg.svd(stacked, full_matrices=False)
            r = obj.kv_rank
            obj.W_dkv.weight.copy_(vh[:r])
            obj.W_uk.weight.copy_(u[: mha.d_model, :r] * s[:r].unsqueeze(0))
            obj.W_uv.weight.copy_(u[mha.d_model :, :r] * s[:r].unsqueeze(0))
        return obj

    def forward(self, x: Tensor, mask=None):
        if x.ndim != 3 or x.shape[-1] != self.d_model:
            raise ValueError(f"x 需要 [B,T,{self.d_model}]，收到 {tuple(x.shape)}")
        b, t, _ = x.shape
        q = self.W_q(x).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        latent = self.W_dkv(x)  # [B,T,r]：真正需要缓存的张量
        k = self.W_uk(latent).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        v = self.W_uv(latent).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        out, _ = scaled_dot_product_attention(q, k, v, mask=mask)
        out = out.transpose(1, 2).contiguous().view(b, t, self.d_model)
        out = self.W_o(out)
        return out, self.kv_meta(b, t)

    def kv_meta(self, batch: int, seq_len: int, bytes_per_element: int = 2) -> dict:
        b, t, w = int(batch), int(seq_len), int(bytes_per_element)
        if b <= 0 or t <= 0 or w <= 0:
            raise ValueError("batch/seq_len/bytes_per_element 必须为正")
        return {
            "scheme": "mla",
            "kv_rank": self.kv_rank,
            "d_model": self.d_model,
            "n_heads": self.n_heads,
            "d_head": self.d_head,
            "kv_elements_per_token": self.kv_rank,
            "kv_elements": b * t * self.kv_rank,
            "kv_bytes": b * t * self.kv_rank * w,
            "note": "仅缓存低秩潜变量 c；不含 RoPE key、对齐与框架元数据",
        }


def mha_kv_bytes(d_model: int, batch: int, seq_len: int, bytes_per_element: int = 2) -> int:
    """标准 MHA 的 K/V 缓存字节：2·B·T·d_model·字节宽度。"""
    for name, value in (("d_model", d_model), ("batch", batch), ("seq_len", seq_len),
                        ("bytes_per_element", bytes_per_element)):
        if int(value) != value or int(value) <= 0:
            raise ValueError(f"{name} 必须为正整数")
    return int(2 * int(batch) * int(seq_len) * int(d_model) * int(bytes_per_element))


def gqa_kv_bytes(d_model: int, n_heads: int, n_kv_heads: int, batch: int, seq_len: int,
                 bytes_per_element: int = 2) -> int:
    """GQA/MQA 的 K/V 缓存字节：2·B·T·(n_kv_heads·d_head)·字节宽度。"""
    d_head = _validate_heads(int(d_model), int(n_heads))
    if int(n_kv_heads) != n_kv_heads or not (0 < int(n_kv_heads) <= int(n_heads)):
        raise ValueError("n_kv_heads 必须在 [1, n_heads] 内")
    if int(n_heads) % int(n_kv_heads) != 0:
        raise ValueError("n_heads 必须能被 n_kv_heads 整除")
    if int(batch) <= 0 or int(seq_len) <= 0 or int(bytes_per_element) <= 0:
        raise ValueError("batch/seq_len/bytes_per_element 必须为正")
    return int(2 * int(batch) * int(seq_len) * int(n_kv_heads) * d_head * int(bytes_per_element))


__all__ = [
    "GroupedQueryAttention",
    "MLAAttention",
    "mha_kv_bytes",
    "gqa_kv_bytes",
]