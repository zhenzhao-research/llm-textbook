"""7.4 图像与视频生成系统：潜空间占位、DiT-lite、文本条件嵌入、步数采样与 toy 距离代理。"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


class LatentDummy(nn.Module):
    """下采样占位器（用平均池化模拟 VAE 编码器）：仅演示潜空间 token 数与计算压缩比，不是生成式 VAE。"""

    def __init__(self, f: int = 4):
        super().__init__()
        if f < 2 or 16 % f != 0:
            raise ValueError("f 需整除 16 且 >=2")
        self.f = f

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """x: (B,C,16,16) -> (B,C,16/f,16/f)"""
        return F.avg_pool2d(x, self.f)

    def reconstruct(self, z: torch.Tensor) -> torch.Tensor:
        return F.interpolate(z, scale_factor=self.f, mode="nearest")

    def token_count(self, img_size: int = 16, patch: int = 1) -> int:
        g = img_size // self.f
        return (g // patch) ** 2

    @staticmethod
    def flops_ratio(f: int) -> float:
        """在潜空间做同核卷积的乘加量相对像素空间的比例 ≈ 1/f^2。"""
        return 1.0 / (f * f)


class DiTLite(nn.Module):
    """小型 DiT 风格速度网络：输入潜变量 token 序列，AdaLN 注入时间与文本条件。"""

    def __init__(self, d: int = 32, depth: int = 2, n_heads: int = 4, in_dim: int = 2,
                 vocab: int = 64, time_dim: int = 16):
        super().__init__()
        if d % n_heads != 0:
            raise ValueError("d 需被 n_heads 整除")
        self.d, self.depth, self.n_heads, self.in_dim = d, depth, n_heads, in_dim
        self.time_dim = time_dim
        self.in_proj = nn.Linear(in_dim, d)
        self.time_mlp = nn.Sequential(nn.Linear(time_dim, d), nn.SiLU(), nn.Linear(d, d))
        self.text_embed = nn.Embedding(vocab, d)
        self.blocks = nn.ModuleList([
            nn.TransformerEncoderLayer(d, n_heads, 2 * d, dropout=0.0, batch_first=True, norm_first=True)
            for _ in range(depth)])
        self.ada_dims = nn.ModuleList([nn.Sequential(nn.SiLU(), nn.Linear(d, 2 * d)) for _ in range(depth)])
        self.final_norm = nn.LayerNorm(d)
        self.out_proj = nn.Linear(d, in_dim)

    @staticmethod
    def time_embed(t: torch.Tensor, time_dim: int = 16) -> torch.Tensor:
        half = time_dim // 2
        freqs = torch.exp(torch.linspace(0, 3.0, half, device=t.device))
        ang = (t.float().view(-1, 1) * 10.0) * freqs.view(1, -1)
        return torch.cat([torch.sin(ang), torch.cos(ang)], dim=-1)

    def forward(self, x: torch.Tensor, t: torch.Tensor, text_ids: torch.Tensor) -> torch.Tensor:
        h = self.in_proj(x)
        cond = self.time_mlp(self.time_embed(t, self.time_dim)) + self.text_embed(text_ids)
        for ada, block in zip(self.ada_dims, self.blocks):
            scale, shift = ada(cond).chunk(2, dim=-1)
            h = h * (1 + scale.unsqueeze(1)) + shift.unsqueeze(1)
            h = block(h)
        return self.out_proj(self.final_norm(h))


def text_condition_embed(ids: torch.Tensor, d: int, vocab: int = 64, seed: int = 0) -> torch.Tensor:
    """把文本 token id 映射为长度为 d 的条件向量。"""
    g = torch.Generator().manual_seed(seed)
    table = nn.Parameter(torch.randn(vocab, d, generator=g) * 0.1)
    return F.embedding(ids, table)


def sample_steps(model: DiTLite, n_steps: int, n: int, text_ids: torch.Tensor,
                 seed: int = 42, in_dim: int = 2, n_tokens: int = 1) -> torch.Tensor:
    """Euler 积分从 t=1 噪声到 t=0 数据，返回 (n, n_tokens*in_dim) 展平样本。"""
    g = torch.Generator().manual_seed(seed)
    x = torch.randn(n, n_tokens, in_dim, generator=g)
    dt = -1.0 / n_steps
    for i in range(n_steps):
        tval = 1.0 + i * dt
        t = torch.full((n,), tval)
        v = model(x, t, text_ids)
        x = x + dt * v
    return x.reshape(n, n_tokens * in_dim)


def pairwise_distance(samples: torch.Tensor, ref: torch.Tensor) -> float:
    """能量距离（energy distance）toy 代理：0 表示两分布重合，正值越大越远；不是 FID。"""
    def mean_dist(a: torch.Tensor, b: torch.Tensor) -> torch.Tensor:
        return torch.cdist(a, b).mean()
    val = 2 * mean_dist(samples, ref) - mean_dist(samples, samples) - mean_dist(ref, ref)
    return float(torch.clamp(val, min=0.0).sqrt().item())