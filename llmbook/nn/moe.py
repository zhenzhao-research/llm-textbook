"""3.1 混合专家（MoE）CPU 参考实现：top-k 路由、容量截断、负载均衡损失。

约定：
- `route(logits, top_k)`：只在选中的 top-k logits 上做 softmax（不是先对全部
  专家 softmax 再截断）；返回的 `mask` 是 [N,E] 的选中布尔矩阵。
- `MoELayer.forward(x)`：x 可为 [B,T,d] 或 [N,d]；返回 (out, gate_stats)。
- `load_balance_loss`：Switch 式辅助损失 `E * sum_e f_e * P_e`，其中 f_e 是
  被路由到专家 e 的 assignment 比例，P_e 是该专家的平均路由概率；均匀时为 1。
"""

from __future__ import annotations

import math
from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn

from llmbook.nn.block import SwiGLU


def route(logits: Tensor, top_k: int) -> tuple[Tensor, Tensor, Tensor]:
    """对路由 logits 取 top-k，并在选中项上重新归一化。

    logits: [..., E]；返回 idx [...,k]、weight [...,k]、mask [...,E]（bool）。
    """
    if logits.ndim < 1 or logits.shape[-1] <= 0:
        raise ValueError("logits 最后一维必须是非空专家数")
    e = int(logits.shape[-1])
    k = int(top_k)
    if k < 1 or k > e:
        raise ValueError(f"top_k 必须在 [1, {e}]，收到 {k}")
    lead = logits.shape[:-1]
    flat = logits.reshape(-1, e)
    topv, topi = torch.topk(flat, k=k, dim=-1, largest=True, sorted=True)
    weight = torch.softmax(topv, dim=-1)  # 只在选中的 k 个 logits 上归一化
    mask = torch.zeros_like(flat, dtype=torch.bool).scatter_(1, topi, True)
    out_lead = (lead if len(lead) > 0 else tuple())
    return (
        topi.reshape(*out_lead, k),
        weight.reshape(*out_lead, k),
        mask.reshape(*out_lead, e),
    )


def capacity_mask(idx: Tensor, num_experts: int, capacity: int | float | None) -> Tensor:
    """按 token 顺序为每个专家保留前 `capacity` 个 assignment。

    idx: [N,k]。返回与 idx 同形状的 bool 接受掩码；capacity=None 全部接受。
    丢弃是按 token 顺序的确定性规则（真实系统通常用选路置信度或随机丢弃）。
    """
    if idx.ndim != 2:
        raise ValueError("idx 需要 [N,k]")
    e = int(num_experts)
    if capacity is None:
        return torch.ones_like(idx, dtype=torch.bool)
    cap = int(math.floor(float(capacity)))
    if cap < 0:
        raise ValueError("capacity 不能为负")
    accepted = torch.zeros_like(idx, dtype=torch.bool)
    for expert in range(e):
        rows, slots = torch.nonzero(idx == expert, as_tuple=True)
        if rows.numel() == 0:
            continue
        take = min(cap, int(rows.numel()))
        if take > 0:
            accepted[rows[:take], slots[:take]] = True
    return accepted


def load_balance_loss(
    probs: Tensor,
    idx: Tensor,
    num_experts: int,
    *,
    top_k: int | None = None,
) -> Tensor:
    """Switch 风格负载均衡损失：`E * sum_e f_e * P_e`。

    probs: [N,E] 全部专家的路由 softmax 概率。
    idx: [N,k] 选中的专家索引。
    f_e 按 assignment 计数归一化；P_e 是每 token 概率的平均值。
    当 top_k=1 且均匀路由时，f_e=1/E、P_e=1/E，损失为 1。
    """
    if probs.ndim != 2 or idx.ndim != 2:
        raise ValueError("probs 与 idx 都必须是二维")
    n, e = probs.shape
    if e != int(num_experts):
        raise ValueError("probs 专家数与 num_experts 不一致")
    k = int(idx.shape[1] if top_k is None else top_k)
    if idx.shape[0] != n or idx.shape[1] != k or k < 1:
        raise ValueError("idx 形状与 probs/top_k 不一致")
    counts = torch.zeros(e, device=probs.device, dtype=probs.dtype)
    counts.scatter_add_(0, idx.reshape(-1), torch.ones(n * k, device=probs.device, dtype=probs.dtype))
    f = counts / float(n * k)
    p = probs.mean(dim=0)
    return float(e) * torch.sum(f * p)


def _expert_param_count(d_model: int, ffn_dim: int) -> int:
    return 3 * d_model * ffn_dim


class MoELayer(nn.Module):
    """带 top-k 路由与容量截断的稀疏 FFN 层，故意保持最小实现便于读码。

    参数
    ----
    num_experts : 专家数 N_e。
    top_k : 每 token 激活的专家数 k。
    d_model : 输入/输出维度。
    ffn_dim : 每个专家 SwiGLU 的中间维度。
    capacity_factor : 默认 None（不做容量截断）；设为正数则在 forward 中限制每个
        专家最多接收 ceil(capacity_factor * N * k / E) 个 assignment。
    """

    def __init__(
        self,
        num_experts: int,
        top_k: int,
        d_model: int,
        ffn_dim: int,
        *,
        capacity_factor: float | None = None,
    ) -> None:
        super().__init__()
        for name, v in (("num_experts", num_experts), ("top_k", top_k), ("d_model", d_model), ("ffn_dim", ffn_dim)):
            if not isinstance(v, int) or v <= 0:
                raise ValueError(f"{name} 必须为正整数，收到 {v!r}")
        if top_k > num_experts:
            raise ValueError("top_k 不能大于 num_experts")
        if capacity_factor is not None and (not math.isfinite(float(capacity_factor)) or float(capacity_factor) <= 0):
            raise ValueError("capacity_factor 必须为正的有限数或 None")
        self.num_experts = int(num_experts)
        self.top_k = int(top_k)
        self.d_model = int(d_model)
        self.ffn_dim = int(ffn_dim)
        self.capacity_factor = None if capacity_factor is None else float(capacity_factor)
        self.router = nn.Linear(d_model, num_experts, bias=False)
        self.experts = nn.ModuleList([SwiGLU(d_model, ffn_dim) for _ in range(num_experts)])
        self._last_stats: dict[str, Any] | None = None
        self._last_aux_loss: Tensor | None = None

    def param_counts(self) -> dict[str, int]:
        """返回单层路由/专家/总/激活参数（单 token 前向口径）。"""
        router_params = self.d_model * self.num_experts
        per_expert = _expert_param_count(self.d_model, self.ffn_dim)
        total = router_params + self.num_experts * per_expert
        active = router_params + self.top_k * per_expert
        return {
            "router_params": router_params,
            "per_expert_params": per_expert,
            "total_params": total,
            "active_params": active,
            "active_ratio": float(active / total),
        }

    def forward(self, x: Tensor, capacity_factor: float | None = None) -> tuple[Tensor, dict[str, Any]]:
        if x.ndim not in (2, 3):
            raise ValueError(f"x 需要 [B,T,d] 或 [N,d]，收到 {tuple(x.shape)}")
        if x.shape[-1] != self.d_model:
            raise ValueError(f"x 最后一维应为 d_model={self.d_model}，收到 {x.shape[-1]}")
        orig_shape = x.shape
        d = self.d_model
        x_flat = x.reshape(-1, d)
        n_tokens = int(x_flat.shape[0])
        if n_tokens == 0:
            raise ValueError("token 数不能为 0")

        logits = self.router(x_flat)
        probs = torch.softmax(logits, dim=-1)
        idx, weight, sel_mask = route(logits, self.top_k)
        aux_loss = load_balance_loss(probs, idx, self.num_experts)

        cf = self.capacity_factor if capacity_factor is None else float(capacity_factor)
        if cf is None:
            cap = None
        else:
            if not math.isfinite(cf) or cf <= 0:
                raise ValueError("capacity_factor 必须为正")
            cap = max(1, int(math.ceil(cf * n_tokens * self.top_k / self.num_experts)))
        accepted = capacity_mask(idx, self.num_experts, cap)

        out_flat = torch.zeros_like(x_flat)
        for e in range(self.num_experts):
            rows, slots = torch.nonzero((idx == e) & accepted, as_tuple=True)
            if rows.numel() == 0:
                continue
            y = self.experts[e](x_flat[rows])
            w = weight[rows, slots].unsqueeze(-1)
            out_flat = out_flat.index_add(0, rows, y * w)
        out = out_flat.reshape(orig_shape)

        raw_counts = torch.zeros(self.num_experts, device=x_flat.device, dtype=torch.float32)
        kept_counts = torch.zeros(self.num_experts, device=x_flat.device, dtype=torch.float32)
        raw_counts.scatter_add_(0, idx.reshape(-1), torch.ones(n_tokens * self.top_k, dtype=torch.float32))
        kept_counts.scatter_add_(0, idx.reshape(-1), accepted.reshape(-1).to(torch.float32))
        assignments = n_tokens * self.top_k
        kept_assignments = int(accepted.sum().item())
        dropped_assignments = assignments - kept_assignments
        overflow_tokens = int((~accepted.any(dim=-1)).sum().item())
        raw_util = raw_counts / float(assignments)
        kept_util = kept_counts / float(assignments)

        def _entropy(distribution: Tensor) -> float:
            p = distribution.clamp_min(1e-12)
            return float(-(p * p.log()).sum().item())

        assignment_entropy = _entropy(kept_counts / max(1.0, float(kept_assignments)))
        router_entropy = float(-(probs * probs.clamp_min(1e-12).log()).sum(dim=-1).mean().item())
        log_e = math.log(self.num_experts)
        pc = self.param_counts()
        stats: dict[str, Any] = {
            "num_experts": self.num_experts,
            "top_k": self.top_k,
            "tokens": n_tokens,
            "assignments": assignments,
            "capacity_factor": cf,
            "capacity": cap,
            "kept_assignments": kept_assignments,
            "dropped_assignments": dropped_assignments,
            "overflow_tokens": overflow_tokens,
            "capacity_overflow": dropped_assignments,
            "overflow_rate": float(overflow_tokens / n_tokens),
            "tokens_per_expert_raw": [float(v) for v in raw_counts.tolist()],
            "tokens_per_expert_kept": [float(v) for v in kept_counts.tolist()],
            "utilization": [float(v) for v in kept_util.tolist()],
            "raw_utilization": [float(v) for v in raw_util.tolist()],
            "experts_used_raw": int((raw_counts > 0).sum().item()),
            "experts_used": int((kept_counts > 0).sum().item()),
            "entropy": float(assignment_entropy / log_e) if log_e > 0 else 0.0,
            "assignment_entropy": assignment_entropy,
            "router_entropy": router_entropy,
            "router_entropy_normalized": float(router_entropy / log_e) if log_e > 0 else 0.0,
            "load_balance_loss": float(aux_loss.item()),
            "active_params": pc["active_params"],
            "total_params": pc["total_params"],
            "active_ratio": pc["active_ratio"],
            "param_counts": pc,
            "note": "entropy 是 kept 专家 assignment 分布的归一化熵（均匀=1）；router_entropy 是每 token 全专家 softmax 的平均熵；load_balance_loss 是 Switch 式 E*sum(f_e P_e)（均匀=1）。",
        }
        sums = weight.sum(dim=-1)
        stats["route_weight_row_sum_max_abs_dev"] = float((sums - 1.0).abs().max().item()) if n_tokens else 0.0
        self._last_stats = stats
        self._last_aux_loss = aux_loss
        return out, stats

    @property
    def last_stats(self) -> dict[str, Any] | None:
        return self._last_stats

    @property
    def last_aux_loss(self) -> Tensor | None:
        """最近一次 forward 的可微负载均衡损失（用于训练，不放入 JSON）。"""
        return self._last_aux_loss


__all__ = ["route", "capacity_mask", "load_balance_loss", "MoELayer"]