"""7.2 多模态架构：线性/MLP 投影、Q-Former-lite 与参数量核算。"""

from __future__ import annotations

import torch
import torch.nn as nn


class LinearProjector(nn.Module):
    def __init__(self, d_in: int, d_out: int):
        super().__init__()
        self.proj = nn.Linear(d_in, d_out)

    def forward(self, v: torch.Tensor) -> torch.Tensor:
        return self.proj(v)


class MLPProjector(nn.Module):
    """LLaVA 式两层 MLP：d_in -> d_out -> d_out，中间 GELU。"""

    def __init__(self, d_in: int, d_out: int):
        super().__init__()
        self.fc1 = nn.Linear(d_in, d_out)
        self.act = nn.GELU()
        self.fc2 = nn.Linear(d_out, d_out)

    def forward(self, v: torch.Tensor) -> torch.Tensor:
        return self.fc2(self.act(self.fc1(v)))


class QFormerLite(nn.Module):
    """固定数量查询通过交叉注意力从可变视觉 token 中抽取 M 个 d 维查询表示。"""

    def __init__(self, num_queries: int = 8, d: int = 512, n_heads: int = 4, d_in: int | None = None):
        super().__init__()
        d_in = d if d_in is None else d_in
        self.queries = nn.Parameter(torch.randn(1, num_queries, d) * 0.02)
        self.in_proj = nn.Linear(d_in, d) if d_in != d else nn.Identity()
        self.attn = nn.MultiheadAttention(d, n_heads, batch_first=True)
        self.norm1 = nn.LayerNorm(d)
        self.ffn = nn.Sequential(nn.Linear(d, 2 * d), nn.GELU(), nn.Linear(2 * d, d))
        self.norm2 = nn.LayerNorm(d)

    def forward(self, v: torch.Tensor) -> torch.Tensor:
        v = self.in_proj(v)
        q = self.queries.expand(v.shape[0], -1, -1)
        q = q + self.attn(q, v, v)[0]
        q = self.norm1(q)
        q = q + self.ffn(q)
        return self.norm2(q)


def count_params(module: nn.Module) -> int:
    return sum(p.numel() for p in module.parameters())