"""1.6 从零训练 GPT：MiniGPT 模型（token embedding + RoPE blocks + tied LM head）。"""

from __future__ import annotations

import math

import torch
from torch import Tensor, nn

from llmbook.config import GPTConfig
from llmbook.nn.block import TransformerBlock, build_norm


class MiniGPT(nn.Module):
    """最小的 decoder-only GPT。

    结构：token embedding → L 个 Pre-LN block（RMSNorm + RoPE MHA + SwiGLU）→ final RMSNorm
    → 无偏置线性输出头（默认与 token embedding 共享权重）。
    """

    def __init__(
        self,
        cfg: GPTConfig,
        norm: str = "rmsnorm",
        ffn: str = "swiglu",
        use_rope: bool = True,
        dropout: float = 0.0,
        init_std: float = 0.02,
    ) -> None:
        super().__init__()
        if not isinstance(cfg, GPTConfig):
            raise TypeError("cfg 必须是 GPTConfig")
        self.cfg = cfg
        self.norm_kind = norm
        self.ffn_kind = ffn
        self.use_rope = bool(use_rope)
        self.tok_emb = nn.Embedding(cfg.vocab_size, cfg.d_model)
        self.blocks = nn.ModuleList([
            TransformerBlock(
                d_model=cfg.d_model,
                n_head=cfg.n_head,
                d_ff=cfg.d_ff,
                dropout=dropout,
                norm=norm,
                ffn=ffn,
                pre_norm=True,
                use_rope=use_rope,
            )
            for _ in range(cfg.n_layer)
        ])
        self.norm_f = build_norm(norm, cfg.d_model)
        self.lm_head = nn.Linear(cfg.d_model, cfg.vocab_size, bias=False)
        if cfg.tie_embeddings:
            self.lm_head.weight = self.tok_emb.weight

        self.apply(self._init_weights)
        # GPT-2 式残差投影缩放：每个子层的输出投影乘以 1/sqrt(2L)。
        scale = 1.0 / math.sqrt(2.0 * max(1, cfg.n_layer))
        for name, param in self.named_parameters():
            if name.endswith("attn.W_o.weight") or name.endswith("ffn.w_down.weight"):
                with torch.no_grad():
                    param.mul_(scale)

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, (nn.Linear, nn.Embedding)):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if isinstance(module, nn.Linear) and module.bias is not None:
                nn.init.zeros_(module.bias)

    def forward(self, input_ids: Tensor, positions: Tensor | None = None) -> Tensor:
        if input_ids.ndim != 2:
            raise ValueError(f"input_ids 需要 [B,T]，收到 {tuple(input_ids.shape)}")
        b, t = input_ids.shape
        if t == 0:
            raise ValueError("序列长度不能为 0")
        if t > self.cfg.max_seq_len:
            raise ValueError(f"序列长度 {t} 超过 max_seq_len={self.cfg.max_seq_len}")
        x = self.tok_emb(input_ids)  # [B,T,d]
        if positions is None:
            positions = torch.arange(t, device=input_ids.device)
        else:
            if positions.ndim != 1 or positions.numel() != t:
                raise ValueError(f"positions 需要 [T] 且 T={t}，收到 {tuple(positions.shape)}")
            positions = positions.to(device=input_ids.device, dtype=torch.float32)
        for block in self.blocks:
            x = block(x, mask="causal", positions=positions)
        x = self.norm_f(x)
        logits = self.lm_head(x)
        return logits  # [B,T,V]

    def parameter_breakdown(self) -> dict[str, int]:
        """按模块归类统计可训练参数（tied 权重只计一次）。"""
        groups = {
            "token_embedding": 0,
            "attention": 0,
            "ffn": 0,
            "block_norm": 0,
            "final_norm": 0,
            "output_head": 0,
        }
        seen: set[int] = set()
        for name, param in self.named_parameters():
            if id(param) in seen:
                continue
            seen.add(id(param))
            n = int(param.numel())
            if name.startswith("tok_emb."):
                groups["token_embedding"] += n
            elif name.startswith("lm_head."):
                groups["output_head"] += n
            elif ".attn." in name:
                groups["attention"] += n
            elif ".ffn." in name:
                groups["ffn"] += n
            elif name.startswith("blocks.") and (".norm1." in name or ".norm2." in name):
                groups["block_norm"] += n
            elif name.startswith("norm_f."):
                groups["final_norm"] += n
            else:
                raise AssertionError(f"未归类的参数: {name}")
        return groups

    def num_parameters(self) -> int:
        return int(sum(p.numel() for p in self.parameters()))


__all__ = ["MiniGPT"]