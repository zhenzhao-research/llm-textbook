"""7.1 视觉表征：patch embedding、SmallViT、InfoNCE 与 SigLIP 损失。"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def patchify(x: torch.Tensor, patch: int) -> torch.Tensor:
    """(B,C,H,W) -> (B, N, C*P*P)，N=(H/P)*(W/P)。"""
    if x.dim() != 4:
        raise ValueError("x 需为 BCHW")
    b, c, h, w = x.shape
    if h % patch or w % patch:
        raise ValueError("H,W 必须能被 patch 整除")
    # unfold 后按 patch 内通道优先展平
    u = x.unfold(2, patch, patch).unfold(3, patch, patch)  # B,C,nh,nw,P,P
    return u.permute(0, 2, 3, 1, 4, 5).reshape(b, (h // patch) * (w // patch), c * patch * patch)


class SmallViT(nn.Module):
    def __init__(self, in_ch: int = 1, patch: int = 4, d: int = 32, depth: int = 2, n_heads: int = 4,
                 n_classes: int = 4, img_size: int = 16, use_cls: bool = True):
        super().__init__()
        if img_size % patch:
            raise ValueError("img_size 必须能被 patch 整除")
        self.patch, self.d, self.use_cls = patch, d, use_cls
        self.n_patches = (img_size // patch) ** 2
        self.proj = nn.Linear(in_ch * patch * patch, d)
        self.cls = nn.Parameter(torch.zeros(1, 1, d)) if use_cls else None
        n_tokens = self.n_patches + (1 if use_cls else 0)
        self.pos = nn.Parameter(torch.randn(1, n_tokens, d) * 0.02)
        layer = nn.TransformerEncoderLayer(d, n_heads, dim_feedforward=2 * d, dropout=0.0, batch_first=True)
        self.encoder = nn.TransformerEncoder(layer, depth)
        self.norm = nn.LayerNorm(d)
        self.head = nn.Linear(d, n_classes)

    def patch_embed(self, x: torch.Tensor) -> torch.Tensor:
        return self.proj(patchify(x, self.patch))

    def forward(self, x: torch.Tensor, return_embed: bool = False):
        t = self.patch_embed(x)
        b = t.shape[0]
        if self.cls is not None:
            t = torch.cat([self.cls.expand(b, -1, -1), t], dim=1)
        t = t + self.pos
        t = self.encoder(t)
        pooled = self.norm(t[:, 0] if self.cls is not None else t.mean(dim=1))
        logits = self.head(pooled)
        if return_embed:
            return logits, F.normalize(pooled, dim=-1)
        return logits


def info_nce_loss(img_emb: torch.Tensor, txt_emb: torch.Tensor, tau: float = 0.1,
                  logits_only: bool = False) -> torch.Tensor:
    """对称 InfoNCE（CLIP 式）：对角为正例，批量内其余为负例。"""
    if tau <= 0:
        raise ValueError("tau 必须为正")
    a = F.normalize(img_emb, dim=-1)
    b = F.normalize(txt_emb, dim=-1)
    s = a @ b.T / tau
    labels = torch.arange(len(a), device=a.device)
    loss = 0.5 * (F.cross_entropy(s, labels) + F.cross_entropy(s.T, labels))
    return s if logits_only else loss


def siglip_loss(img_emb: torch.Tensor, txt_emb: torch.Tensor, tau: float = 0.1) -> torch.Tensor:
    """成对 sigmoid 损失：正例对角为 1，其余为 0。"""
    a = F.normalize(img_emb, dim=-1)
    b = F.normalize(txt_emb, dim=-1)
    logits = a @ b.T / tau
    target = torch.eye(len(a), device=a.device)
    return F.binary_cross_entropy_with_logits(logits, target, reduction="mean")
