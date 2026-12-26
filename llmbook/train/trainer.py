"""1.6 训练闭环：滑动窗口、token 交叉熵、AdamW、warmup+cosine、裁剪与 checkpoint。"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F
from torch import Tensor, nn


def token_cross_entropy(logits: Tensor, targets: Tensor, ignore_index: int = -100) -> Tensor:
    """token 级交叉熵；targets==ignore_index 的位置不计入损失（padding 语义）。

    logits: [B,T,V]；targets: [B,T]。全部位置都被忽略时返回与计算图相连的 0。
    """
    if logits.ndim != 3 or targets.ndim != 2:
        raise ValueError("logits 需要 [B,T,V]，targets 需要 [B,T]")
    if logits.shape[:2] != targets.shape:
        raise ValueError(f"形状不匹配：logits {tuple(logits.shape)}，targets {tuple(targets.shape)}")
    b, t, v = logits.shape
    flat_logits = logits.reshape(b * t, v)
    flat_targets = targets.reshape(b * t)
    valid = flat_targets != ignore_index
    if not bool(valid.any()):
        return logits.sum() * 0.0
    return F.cross_entropy(flat_logits[valid], flat_targets[valid])


class Trainer:
    """因果语言模型训练器。

    `train_epoch(max_steps=None)` 默认跑 `steps_per_epoch` 步；一步 = 一个 batch 的
    前向、token CE、反向、梯度裁剪、AdamW 更新。`evaluate()` 用确定性不重叠窗口。
    """

    def __init__(
        self,
        model: nn.Module,
        train_tokens: Tensor,
        valid_tokens: Tensor,
        *,
        seq_len: int = 64,
        batch_size: int = 16,
        lr: float = 3e-3,
        min_lr: float | None = None,
        weight_decay: float = 0.01,
        grad_clip: float = 1.0,
        warmup_steps: int = 20,
        total_steps: int = 200,
        seed: int = 42,
        device: str = "cpu",
    ) -> None:
        if seq_len <= 1 or batch_size < 1:
            raise ValueError("seq_len 必须 >1，batch_size 必须 >=1")
        if lr <= 0 or total_steps <= 0 or warmup_steps < 0 or grad_clip <= 0:
            raise ValueError("lr/total_steps/grad_clip 必须为正，warmup_steps 必须非负")
        for name, tokens in (("train_tokens", train_tokens), ("valid_tokens", valid_tokens)):
            if not isinstance(tokens, Tensor) or tokens.ndim != 1:
                raise ValueError(f"{name} 需要一维 Tensor")
            if tokens.numel() <= seq_len:
                raise ValueError(f"{name} 长度必须大于 seq_len")
        if int(train_tokens.max()) >= 10**9 or int(train_tokens.min()) < 0:
            raise ValueError("tokens 必须是非负整数")
        self.model = model.to(device)
        self.train_tokens = train_tokens.to(device=device, dtype=torch.long)
        self.valid_tokens = valid_tokens.to(device=device, dtype=torch.long)
        self.seq_len = int(seq_len)
        self.batch_size = int(batch_size)
        self.lr = float(lr)
        self.min_lr = float(min_lr) if min_lr is not None else float(lr) * 0.1
        if self.min_lr > self.lr:
            raise ValueError("min_lr 不能大于 lr")
        self.weight_decay = float(weight_decay)
        self.grad_clip = float(grad_clip)
        self.warmup_steps = int(warmup_steps)
        self.total_steps = int(total_steps)
        self.seed = int(seed)
        self.device = str(device)
        self.step_count = 0
        self.optimizer = torch.optim.AdamW(
            self.model.parameters(), lr=self.lr, betas=(0.9, 0.95), weight_decay=self.weight_decay,
        )
        self._train_gen = torch.Generator(device="cpu")
        self._train_gen.manual_seed(self.seed)
        self.steps_per_epoch = max(1, self.train_tokens.numel() // (self.batch_size * self.seq_len))

    def current_lr(self, step: int | None = None) -> float:
        step = self.step_count if step is None else int(step)
        if step >= self.total_steps:
            return self.min_lr
        warm = min(self.warmup_steps, self.total_steps)
        if warm > 0 and step < warm:
            start = self.lr * 0.1
            return start + (self.lr - start) * (step / warm)
        denom = max(1, self.total_steps - warm)
        progress = min(1.0, max(0.0, (step - warm) / denom))
        return self.min_lr + 0.5 * (self.lr - self.min_lr) * (1.0 + math.cos(math.pi * progress))

    def _sample_train_batch(self) -> tuple[Tensor, Tensor]:
        max_start = self.train_tokens.numel() - self.seq_len - 1
        if max_start < 0:
            raise ValueError("train_tokens 太短，无法构造右移一位的目标")
        starts = torch.randint(0, max_start + 1, (self.batch_size,), generator=self._train_gen)
        offsets = torch.arange(self.seq_len)
        idx = starts[:, None] + offsets[None, :]
        x = self.train_tokens[idx]
        y = self.train_tokens[idx + 1]
        return x, y

    def train_epoch(self, max_steps: int | None = None) -> dict[str, float | int]:
        steps = self.steps_per_epoch if max_steps is None else int(max_steps)
        if steps < 1:
            raise ValueError("max_steps 必须 >=1")
        self.model.train()
        losses: list[float] = []
        grad_norms: list[float] = []
        last_lr = self.lr
        for _ in range(steps):
            x, y = self._sample_train_batch()
            logits = self.model(x)
            loss = token_cross_entropy(logits, y)
            self.optimizer.zero_grad(set_to_none=True)
            loss.backward()
            grad_norm = torch.nn.utils.clip_grad_norm_(self.model.parameters(), self.grad_clip)
            last_lr = self.current_lr()
            for group in self.optimizer.param_groups:
                group["lr"] = last_lr
            self.optimizer.step()
            self.step_count += 1
            losses.append(float(loss.detach().item()))
            grad_norms.append(float(grad_norm.detach().item()))
        return {
            "loss": sum(losses) / len(losses),
            "grad_norm": sum(grad_norms) / len(grad_norms),
            "lr": last_lr,
            "steps": steps,
        }

    def evaluate(self, max_batches: int | None = None) -> float:
        was_training = self.model.training
        self.model.eval()
        total_loss = 0.0
        total_tokens = 0
        batches = 0
        n = self.valid_tokens.numel()
        with torch.no_grad():
            for start in range(0, n - self.seq_len - 1, self.seq_len * self.batch_size):
                starts = torch.arange(start, min(start + self.seq_len * self.batch_size, n - self.seq_len - 1), self.seq_len)
                if starts.numel() == 0:
                    break
                x = torch.stack([self.valid_tokens[s:s + self.seq_len] for s in starts])
                y = torch.stack([self.valid_tokens[s + 1:s + self.seq_len + 1] for s in starts])
                logits = self.model(x)
                loss_sum = F.cross_entropy(
                    logits.reshape(-1, logits.shape[-1]), y.reshape(-1), reduction="sum",
                )
                total_loss += float(loss_sum.item())
                total_tokens += int(y.numel())
                batches += 1
                if max_batches is not None and batches >= max_batches:
                    break
        if was_training:
            self.model.train()
        if total_tokens == 0:
            raise RuntimeError("valid_tokens 无法构造任何评估窗口")
        return total_loss / total_tokens

    def save_checkpoint(self, path: str | Path, extra: dict[str, Any] | None = None) -> str:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "model_state": self.model.state_dict(),
            "optimizer_state": self.optimizer.state_dict(),
            "step_count": self.step_count,
            "seed": self.seed,
            "config": getattr(self.model, "cfg", None),
            "extra": extra or {},
        }
        torch.save(payload, path)
        return str(path)

    def load_checkpoint(self, path: str | Path) -> dict[str, Any]:
        payload = torch.load(Path(path), map_location=self.device, weights_only=False)
        self.model.load_state_dict(payload["model_state"])
        if "optimizer_state" in payload:
            self.optimizer.load_state_dict(payload["optimizer_state"])
        self.step_count = int(payload.get("step_count", 0))
        return dict(payload.get("extra") or {})


__all__ = ["Trainer", "token_cross_entropy"]