"""3.5 蒸馏与结构化剪枝（MiniGPT 教学实现）。

- `distill_loss(student_logits, teacher_logits, labels, T, alpha)`：
  `alpha * CE(student, labels) + (1-alpha) * T^2 * KL(softmax(student/T) || softmax(teacher/T))`；
  KL 按 token 平均，teacher 端自动 detach。
- `prune_heads(model, ratio, criterion="magnitude")`：按头重要性裁剪 MiniGPT 的
  RoPE 注意力头（真正缩小 Q/K/V/O 投影维度，而非只置零）；原地修改并返回统计。
- `prune_ffn_channels(model, ratio, criterion="magnitude")`：按通道重要性裁剪
  SwiGLU 的中间维度（w_gate/w_up 行与 w_down 列同步切片）；原地修改并返回统计。

边界：`prune_heads` 只支持 `use_rope=True` 的 MiniGPT；剪枝后 `model.cfg.n_head`
仍是原始配置（cfg 是构造时 dataclass），实际每层头数见统计与 `block.attn.n_heads`。
"""

from __future__ import annotations

from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from llmbook.nn.block import SwiGLU
from llmbook.nn.rope import apply_rope


def distill_loss(
    student_logits: Tensor,
    teacher_logits: Tensor,
    labels: Tensor,
    T: float = 2.0,
    alpha: float = 0.5,
) -> Tensor:
    """CE + T^2·KL(student||teacher) 的 token 级蒸馏损失。"""
    if student_logits.ndim != 3 or teacher_logits.ndim != 3:
        raise ValueError("student_logits / teacher_logits 需要 [B,T,V]")
    if student_logits.shape != teacher_logits.shape:
        raise ValueError(f"student/teacher logits 形状不一致：{tuple(student_logits.shape)} vs {tuple(teacher_logits.shape)}")
    if labels.ndim != 2 or labels.shape != student_logits.shape[:2]:
        raise ValueError("labels 需要 [B,T] 且与 logits 前两维一致")
    if not isinstance(T, (int, float)) or isinstance(T, bool) or T <= 0:
        raise ValueError("T（温度）必须为正数")
    if not isinstance(alpha, (int, float)) or isinstance(alpha, bool) or not (0.0 <= alpha <= 1.0):
        raise ValueError("alpha 必须在 [0,1] 内")
    T = float(T)
    alpha = float(alpha)
    b, t, v = student_logits.shape
    valid = labels.reshape(-1) != -100
    if bool(valid.any()):
        ce = F.cross_entropy(
            student_logits.reshape(b * t, v)[valid], labels.reshape(-1)[valid],
        )
    else:
        ce = student_logits.sum() * 0.0
    s_logp = F.log_softmax(student_logits / T, dim=-1)
    with torch.no_grad():
        t_logp = F.log_softmax(teacher_logits / T, dim=-1)
    kl_per_token = (s_logp.exp() * (s_logp - t_logp)).sum(dim=-1).mean()
    return alpha * ce + (1.0 - alpha) * (T * T) * kl_per_token


class PrunedRotaryMultiHeadAttention(nn.Module):
    """保留部分 RoPE 注意力头的投影层；残差宽度仍为 d_model，头维 d_head 不变。"""

    def __init__(self, d_model: int, d_head: int, n_heads: int, rope_base: float = 10000.0) -> None:
        super().__init__()
        if d_model <= 0 or d_head <= 0 or n_heads <= 0:
            raise ValueError("d_model/d_head/n_heads 必须为正")
        if d_head % 2 != 0:
            raise ValueError("RoPE 要求 d_head 为偶数")
        self.d_model = int(d_model)
        self.d_head = int(d_head)
        self.n_heads = int(n_heads)
        self.q_dim = self.n_heads * self.d_head
        self.rope_base = float(rope_base)
        self.W_q = nn.Linear(self.d_model, self.q_dim, bias=False)
        self.W_k = nn.Linear(self.d_model, self.q_dim, bias=False)
        self.W_v = nn.Linear(self.d_model, self.q_dim, bias=False)
        self.W_o = nn.Linear(self.q_dim, self.d_model, bias=False)

    @classmethod
    def from_attention(cls, attn: nn.Module, keep_heads: list[int]) -> "PrunedRotaryMultiHeadAttention":
        n_orig = int(attn.n_heads)
        d_head = int(attn.d_head)
        d_model = int(attn.d_model)
        if not keep_heads:
            raise ValueError("至少保留一个注意力头")
        if any(int(h) != h or not (0 <= int(h) < n_orig) for h in keep_heads):
            raise ValueError("keep_heads 必须是合法且不重复的头索引")
        keep = [int(h) for h in keep_heads]
        if len(set(keep)) != len(keep):
            raise ValueError("keep_heads 不能重复")
        obj = cls(d_model, d_head, len(keep), rope_base=getattr(attn, "rope_base", 10000.0))
        idx = torch.tensor(keep, dtype=torch.long)
        def rows_by_head(weight: Tensor) -> Tensor:
            w = weight.detach().reshape(n_orig, d_head, d_model)
            return w.index_select(0, idx).reshape(len(keep) * d_head, d_model)
        def cols_by_head(weight: Tensor) -> Tensor:
            w = weight.detach().reshape(d_model, n_orig, d_head)
            return w.index_select(1, idx.to(weight.device)).reshape(d_model, len(keep) * d_head)
        with torch.no_grad():
            obj.W_q.weight.copy_(rows_by_head(attn.W_q.weight))
            obj.W_k.weight.copy_(rows_by_head(attn.W_k.weight))
            obj.W_v.weight.copy_(rows_by_head(attn.W_v.weight))
            obj.W_o.weight.copy_(cols_by_head(attn.W_o.weight))
        return obj

    def forward(
        self,
        x: Tensor,
        mask=None,
        positions: Tensor | None = None,
        return_weights: bool = False,
    ):
        if x.ndim != 3 or x.shape[-1] != self.d_model:
            raise ValueError(f"x 需要 [B,T,{self.d_model}]，收到 {tuple(x.shape)}")
        b, t, _ = x.shape
        q = self.W_q(x).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        k = self.W_k(x).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        v = self.W_v(x).view(b, t, self.n_heads, self.d_head).transpose(1, 2)
        from llmbook.nn.attention import scaled_dot_product_attention
        q = apply_rope(q.transpose(1, 2), positions=positions, base=self.rope_base).transpose(1, 2)
        k = apply_rope(k.transpose(1, 2), positions=positions, base=self.rope_base).transpose(1, 2)
        out, weights = scaled_dot_product_attention(q, k, v, mask=mask)
        merged = out.transpose(1, 2).contiguous().view(b, t, self.n_heads * self.d_head)
        out = self.W_o(merged)
        if return_weights:
            return out, weights
        return out


def count_parameters(model: nn.Module) -> int:
    """唯一参数计数（tied embedding 只计一次）。"""
    return int(sum(p.numel() for p in model.parameters()))


def _head_scores(attn: nn.Module) -> Tensor:
    h, dh, d = int(attn.n_heads), int(attn.d_head), int(attn.d_model)
    def row_norm(w: Tensor) -> Tensor:
        return w.detach().reshape(h, dh, d).norm(dim=(1, 2))
    def col_norm(w: Tensor) -> Tensor:
        return w.detach().reshape(d, h, dh).norm(dim=(0, 2))
    return row_norm(attn.W_q.weight) + row_norm(attn.W_k.weight) + row_norm(attn.W_v.weight) + col_norm(attn.W_o.weight)


def prune_heads(model: nn.Module, ratio: float, criterion: str = "magnitude") -> dict[str, Any]:
    """按头重要性裁剪每层注意力头（原地修改），返回剪枝统计。"""
    if not hasattr(model, "blocks"):
        raise TypeError("model 需要具有 blocks 列表（MiniGPT 兼容）")
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)) or not (0.0 <= ratio < 1.0):
        raise ValueError("ratio 必须在 [0,1) 内")
    if criterion not in {"magnitude", "random"}:
        raise ValueError("criterion 只支持 'magnitude' 或 'random'")
    ratio = float(ratio)
    total_before = count_parameters(model)
    layers: list[dict[str, Any]] = []
    for layer_idx, block in enumerate(model.blocks):
        if not getattr(block, "use_rope", False):
            raise ValueError("prune_heads 只支持 use_rope=True 的 MiniGPT block")
        attn = block.attn
        h = int(attn.n_heads)
        n_prune = min(h - 1, int(round(h * ratio)))
        if n_prune <= 0:
            kept = list(range(h))
        else:
            if criterion == "magnitude":
                scores = _head_scores(attn)
            else:
                gen = torch.Generator().manual_seed(1234 + layer_idx)
                scores = torch.rand(h, generator=gen)
            order = torch.argsort(scores, descending=True)
            kept = sorted(int(i) for i in order[: h - n_prune].tolist())
        if len(kept) == h:
            layers.append({
                "layer": layer_idx, "heads_before": h, "heads_after": h, "kept_heads": kept,
                "pruned_heads": [],
            })
            continue
        new_attn = PrunedRotaryMultiHeadAttention.from_attention(attn, kept)
        block.attn = new_attn
        layers.append({
            "layer": layer_idx,
            "heads_before": h,
            "heads_after": len(kept),
            "kept_heads": kept,
            "pruned_heads": [i for i in range(h) if i not in kept],
        })
    after = count_parameters(model)
    return {
        "criterion": criterion,
        "ratio_requested": ratio,
        "params_before": total_before,
        "params_after": after,
        "layers": layers,
        "note": "model.cfg.n_head 保持原值；实际每层头数见 layers[i].heads_after 与 block.attn.n_heads",
    }


def prune_ffn_channels(model: nn.Module, ratio: float, criterion: str = "magnitude") -> dict[str, Any]:
    """按通道重要性裁剪 SwiGLU 中间维度（原地修改），返回剪枝统计。"""
    if not hasattr(model, "blocks"):
        raise TypeError("model 需要具有 blocks 列表（MiniGPT 兼容）")
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)) or not (0.0 <= ratio < 1.0):
        raise ValueError("ratio 必须在 [0,1) 内")
    if criterion not in {"magnitude", "random"}:
        raise ValueError("criterion 只支持 'magnitude' 或 'random'")
    ratio = float(ratio)
    before_all = count_parameters(model)
    layers: list[dict[str, Any]] = []
    for layer_idx, block in enumerate(model.blocks):
        ffn = block.ffn
        if not isinstance(ffn, SwiGLU):
            raise TypeError("prune_ffn_channels 只支持 SwiGLU FFN")
        h = int(ffn.w_gate.out_features)
        n_prune = min(h - 1, int(round(h * ratio)))
        if n_prune <= 0:
            layers.append({"layer": layer_idx, "channels_before": h, "channels_after": h,
                           "kept_channels": list(range(h)), "pruned_channels": []})
            continue
        if criterion == "magnitude":
            score = (
                ffn.w_gate.weight.detach().norm(dim=1)
                + ffn.w_up.weight.detach().norm(dim=1)
                + ffn.w_down.weight.detach().norm(dim=0)
            )
        else:
            gen = torch.Generator().manual_seed(4321 + layer_idx)
            score = torch.rand(h, generator=gen)
        order = torch.argsort(score, descending=True)
        kept = sorted(int(i) for i in order[: h - n_prune].tolist())
        new_ffn = SwiGLU(ffn.w_gate.in_features, len(kept))
        idx = torch.tensor(kept, dtype=torch.long)
        with torch.no_grad():
            new_ffn.w_gate.weight.copy_(ffn.w_gate.weight.detach()[idx])
            new_ffn.w_up.weight.copy_(ffn.w_up.weight.detach()[idx])
            new_ffn.w_down.weight.copy_(ffn.w_down.weight.detach()[:, idx])
        block.ffn = new_ffn
        layers.append({
            "layer": layer_idx, "channels_before": h, "channels_after": len(kept),
            "kept_channels": kept, "pruned_channels": [i for i in range(h) if i not in kept],
        })
    after = count_parameters(model)
    return {
        "criterion": criterion,
        "ratio_requested": ratio,
        "params_before": before_all,
        "params_after": after,
        "layers": layers,
    }


__all__ = [
    "distill_loss",
    "PrunedRotaryMultiHeadAttention",
    "prune_heads",
    "prune_ffn_channels",
    "count_parameters",
]