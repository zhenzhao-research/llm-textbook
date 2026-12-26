"""4.1 指令微调（SFT）的响应段损失、对话模板与 mini CPU 训练闭环。"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Mapping, Sequence

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch import Tensor


def build_conversation(turns: Sequence[Mapping[str, str]], tokenizer: Any) -> dict[str, Any]:
    """把多轮对话编码为 input_ids / labels / response_mask。

    turns 每项含 role（system/user/assistant）与 content。只对 assistant 段
    （包括其结束符）置 mask=True；system、user 与模板控制符都为 False。
    返回值中的 labels 与 input_ids 等长，prompt 位置填 -100，方便直接调用
    `sft_loss(logits, labels, response_mask=None)`。
    """
    ids: list[int] = []
    labels: list[int] = []
    mask: list[bool] = []
    eos = getattr(tokenizer, "eos_id", None)
    if eos is None:
        eos = tokenizer.encode("<eos>")[-1]
    for turn in turns:
        role = str(turn.get("role", "user"))
        content = str(turn.get("content", ""))
        prefix = tokenizer.encode(f"<{role}>")
        body = tokenizer.encode(content)
        is_assistant = role == "assistant"
        ids.extend(prefix)
        labels.extend([-100] * len(prefix))
        mask.extend([False] * len(prefix))
        ids.extend(body)
        if is_assistant:
            labels.extend(body)
            mask.extend([True] * len(body))
        else:
            labels.extend([-100] * len(body))
            mask.extend([False] * len(body))
        if is_assistant:
            ids.append(eos)
            labels.append(eos)
            mask.append(True)
    return {
        "input_ids": torch.tensor(ids, dtype=torch.long),
        "labels": torch.tensor(labels, dtype=torch.long),
        "response_mask": torch.tensor(mask, dtype=torch.bool),
    }


def collate_conversations(
    examples: Sequence[Mapping[str, Any]],
    pad_id: int = 0,
) -> dict[str, Tensor]:
    """右侧 padding 并构造移位标签 [B,T-1] 与损失 mask [B,T-1]。"""
    if not examples:
        raise ValueError("examples 不能为空")
    max_len = max(len(ex["input_ids"]) for ex in examples)
    b = len(examples)
    input_ids = torch.full((b, max_len), pad_id, dtype=torch.long)
    labels = torch.full((b, max_len), -100, dtype=torch.long)
    mask = torch.zeros((b, max_len), dtype=torch.bool)
    for i, ex in enumerate(examples):
        n = len(ex["input_ids"])
        input_ids[i, :n] = torch.as_tensor(ex["input_ids"], dtype=torch.long)
        labels[i, :n] = torch.as_tensor(ex["labels"], dtype=torch.long)
        mask[i, :n] = torch.as_tensor(ex["response_mask"], dtype=torch.bool)
    return {
        "input_ids": input_ids,
        "labels": labels[:, 1:].contiguous(),
        "response_mask": mask[:, 1:].contiguous(),
    }


def sft_loss(
    logits: Tensor,
    labels: Tensor,
    response_mask: Tensor | None = None,
    ignore_index: int = -100,
) -> Tensor:
    """响应段（或显式 mask 段）的平均交叉熵。

    logits: [B,T,V]；labels: [B,T]；response_mask: [B,T] 布尔，True 才计入。
    labels==ignore_index 的位置始终不计入；若 mask 为空则退化为普通移位 LM 损失。
    """
    if logits.ndim != 3:
        raise ValueError("logits 需要 [B,T,V]")
    if labels.shape != logits.shape[:2]:
        raise ValueError("labels 形状必须与 logits[:2] 一致")
    if response_mask is not None and response_mask.shape != labels.shape:
        raise ValueError("response_mask 形状必须与 labels 一致")
    valid = labels.ne(ignore_index)
    if response_mask is not None:
        valid = valid & response_mask.bool()
    if valid.sum() == 0:
        return logits.sum() * 0.0
    token_loss = F.cross_entropy(
        logits.reshape(-1, logits.size(-1)),
        labels.reshape(-1),
        ignore_index=ignore_index,
        reduction="none",
    ).reshape_as(labels)
    return token_loss[valid].mean()


def sequence_sft_loss(
    model: nn.Module,
    batch: Mapping[str, Tensor],
    response_only: bool = True,
) -> Tensor:
    """按 batch 计算 shifted SFT loss；response_only=False 时退化为全序列 LM。"""
    input_ids = batch["input_ids"]
    logits = model(input_ids)[:, :-1, :]
    labels = batch["labels"]
    mask = batch.get("response_mask") if response_only else None
    return sft_loss(logits, labels, mask)


class TinyCausalLM(nn.Module):
    """字符级 GRU 语言模型；用于 CPU 上验证 mask/packing 与格式遵循，不是 MiniGPT。"""

    def __init__(self, vocab_size: int, d_model: int = 48, hidden: int = 64):
        super().__init__()
        self.embed = nn.Embedding(vocab_size, d_model)
        self.gru = nn.GRU(d_model, hidden, batch_first=True)
        self.head = nn.Linear(hidden, vocab_size)

    def forward(self, input_ids: Tensor) -> Tensor:
        x = self.embed(input_ids)
        y, _ = self.gru(x)
        return self.head(y)


@dataclass
class SFTConfig:
    steps: int = 180
    batch_size: int = 16
    lr: float = 3e-3
    response_only: bool = True
    seed: int = 42


def evaluate_format_compliance(
    model: nn.Module,
    examples: Sequence[Mapping[str, Any]],
    pad_id: int = 0,
) -> dict[str, float]:
    """逐样本贪婪续写，比较助手回答 token 的精确匹配率与平均 NLL。"""
    model.eval()
    exact = 0
    total_tokens = 0
    nll_sum = 0.0
    with torch.no_grad():
        for ex in examples:
            ids = torch.as_tensor(ex["input_ids"], dtype=torch.long)
            labels = torch.as_tensor(ex["labels"], dtype=torch.long)
            mask = torch.as_tensor(ex["response_mask"], dtype=torch.bool)
            first_resp = int(torch.nonzero(mask, as_tuple=False)[0].item())
            prompt = ids[:first_resp].unsqueeze(0)
            logits = model(prompt)[0, -1]
            pred = int(logits.argmax().item())
            gold = int(ids[first_resp].item())
            exact += int(pred == gold)
            logits_all = model(ids.unsqueeze(0))[0, :-1]
            tgt = ids[1:]
            m = mask[1:]
            if m.any():
                nll = F.cross_entropy(logits_all[m], tgt[m], reduction="sum")
                nll_sum += float(nll)
                total_tokens += int(m.sum())
    n = max(1, len(examples))
    return {
        "first_token_accuracy": exact / n,
        "response_nll": nll_sum / max(1, total_tokens),
    }


def train_sft(
    train_examples: Sequence[Mapping[str, Any]],
    valid_examples: Sequence[Mapping[str, Any]],
    vocab_size: int,
    cfg: SFTConfig | None = None,
    pad_id: int = 0,
) -> tuple[TinyCausalLM, dict[str, Any]]:
    """固定步数 SFT，返回模型与训练/验证曲线及最终格式指标。"""
    cfg = cfg or SFTConfig()
    torch.manual_seed(cfg.seed)
    model = TinyCausalLM(vocab_size=vocab_size)
    opt = torch.optim.Adam(model.parameters(), lr=cfg.lr)
    history: list[dict[str, float]] = []
    train_tensor = collate_conversations(train_examples, pad_id=pad_id)
    gen = torch.Generator().manual_seed(cfg.seed)
    n = len(train_examples)
    for step in range(1, cfg.steps + 1):
        idx = torch.randint(0, n, (min(cfg.batch_size, n),), generator=gen)
        input_ids = train_tensor["input_ids"][idx]
        labels = train_tensor["labels"][idx]
        mask = train_tensor["response_mask"][idx]
        opt.zero_grad()
        logits = model(input_ids)[:, :-1, :]
        if cfg.response_only:
            loss = sft_loss(logits, labels, mask)
        else:
            full_labels = input_ids[:, 1:].clone()
            full_labels[full_labels.eq(pad_id)] = -100
            loss = sft_loss(logits, full_labels, None)
        loss.backward()
        opt.step()
        if step == 1 or step % max(1, cfg.steps // 6) == 0 or step == cfg.steps:
            history.append({"step": float(step), "loss": float(loss.detach())})
    train_metrics = evaluate_format_compliance(model, train_examples, pad_id=pad_id)
    valid_metrics = evaluate_format_compliance(model, valid_examples, pad_id=pad_id)
    return model, {
        "history": history,
        "train": train_metrics,
        "valid": valid_metrics,
        "response_only": cfg.response_only,
    }