"""4.7 参数高效微调：LoRA 层、注入、合并与等价性校验。"""

from __future__ import annotations

import copy
from typing import Iterable

import torch
import torch.nn as nn
from torch import Tensor


class LoRALayer(nn.Module):
    """冻结线性层 + 低秩旁路：h = W0 x + (alpha/r) B A x。"""

    def __init__(self, base: nn.Linear, r: int = 4, alpha: float = 8.0):
        super().__init__()
        if r <= 0:
            raise ValueError("r 必须为正整数")
        self.base = base
        for p in self.base.parameters():
            p.requires_grad = False
        self.r = int(r)
        self.alpha = float(alpha)
        self.scaling = self.alpha / self.r
        self.A = nn.Parameter(torch.randn(r, base.in_features) * 0.02)
        self.B = nn.Parameter(torch.zeros(base.out_features, r))

    def lora_weight(self) -> Tensor:
        return (self.B @ self.A) * self.scaling

    def forward(self, x: Tensor) -> Tensor:
        return self.base(x) + (x @ self.A.t() @ self.B.t()) * self.scaling


def inject_lora(model: nn.Module, target_modules: Iterable[str] | None = None,
                r: int = 4, alpha: float = 8.0) -> nn.Module:
    """原地把匹配名称（或所有 nn.Linear）替换为 LoRALayer，返回原模型。"""
    names = set(target_modules) if target_modules is not None else None
    for name, child in list(model.named_children()):
        if isinstance(child, nn.Linear) and (names is None or name in names):
            setattr(model, name, LoRALayer(child, r=r, alpha=alpha))
        elif not isinstance(child, LoRALayer):
            inject_lora(child, target_modules, r=r, alpha=alpha)
    return model


def merge_lora(model: nn.Module) -> nn.Module:
    """返回合并后的新模型：把 LoRALayer 替换为等价 nn.Linear，不改动原模型。"""
    model = copy.deepcopy(model)

    def rec(module: nn.Module) -> None:
        for name, child in list(module.named_children()):
            if isinstance(child, LoRALayer):
                new_base = child.base
                with torch.no_grad():
                    new_base.weight.add_(child.lora_weight())
                setattr(module, name, new_base)
            else:
                rec(child)

    rec(model)
    return model


@torch.no_grad()
def verify_merge_equivalence(model: nn.Module, batch: Tensor, tol: float = 1e-4) -> float:
    """合并前后同一输入的最大绝对输出差。"""
    was_training = model.training
    model.eval()
    merged = merge_lora(model).eval()
    x = batch.float()
    diff = (model(x) - merged(x)).abs().max().item()
    model.train(was_training)
    if diff > tol:
        raise AssertionError(f"merge max diff {diff:.3e} > tol {tol}")
    return float(diff)


def count_parameters(model: nn.Module) -> dict[str, int]:
    total = sum(p.numel() for p in model.parameters())
    trainable = sum(p.numel() for p in model.parameters() if p.requires_grad)
    return {"total": int(total), "trainable": int(trainable),
            "trainable_fraction": float(trainable / max(1, total))}