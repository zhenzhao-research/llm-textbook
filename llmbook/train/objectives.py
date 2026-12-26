"""2.4 预训练目标：CLM / MLM / FIM 的掩码、目标损失与 packing 边界。

统一约定：
- 每个掩码函数返回 `input_ids`、`targets`、`loss_mask` 三个等长列表；
  `loss_on_targets(logits, targets, mask)` 在 `mask=True` 的位置计算平均交叉熵。
- `mask_clm` 的 `targets` 相对 `input_ids` 右移一位，因此标签位置与输入位置一一对齐。
- `mask_fim` 采用标准 PSM/SPM 重排（Bavarian 等，2022）：待生成的中间段 C 被移到
  序列末尾，后缀 S 作为条件出现在 `<MID>` 之前；待生成的 C 本身在输入中不可见。
- `pack_sequences` 生成块对角 `attention_mask` 与分段 `segment_ids`；`labels` 不跨段，
  `packing_leakage_check` 用于核验没有跨文档可见对或跨段标签。
"""

from __future__ import annotations

import random
from typing import Any, Mapping, Sequence

import torch
import torch.nn.functional as F
from torch import Tensor


def _validate_tokens(tokens: Sequence[int], *, min_len: int = 2) -> list[int]:
    if not isinstance(tokens, (list, tuple)):
        tokens = list(tokens)
    if len(tokens) < min_len:
        raise ValueError(f"tokens 长度必须 >= {min_len}，收到 {len(tokens)}")
    out: list[int] = []
    for i, t in enumerate(tokens):
        if isinstance(t, bool) or not isinstance(t, int):
            raise TypeError(f"tokens[{i}] 必须是整数，收到 {type(t).__name__}")
        if t < 0:
            raise ValueError(f"tokens[{i}] 必须非负，收到 {t}")
        out.append(int(t))
    return out


def mask_clm(tokens: list[int]) -> dict[str, Any]:
    """因果语言模型掩码：输入 tokens[:-1]，标签 tokens[1:]，所有位置计损失。"""
    toks = _validate_tokens(tokens, min_len=2)
    input_ids = toks[:-1]
    targets = toks[1:]
    loss_mask = [True] * len(targets)
    return {
        "objective": "clm",
        "input_ids": input_ids,
        "targets": targets,
        "loss_mask": loss_mask,
        "n_targets": len(targets),
        "visibility": "causal_lower_triangular",
    }


def mask_mlm(
    tokens: list[int],
    mask_prob: float = 0.15,
    *,
    seed: int = 42,
    mask_token_id: int = 0,
) -> dict[str, Any]:
    """掩码语言模型掩码：随机选位置替换为 [MASK]，只在被选位置计损失。

    本实现采用简化的 mask-only 替换（不拆分 80/10/10），便于把注意力从“目标是什么”
    隔离到“哪些位置可见、哪些位置计损失”；位置由 seed 决定，可复现。
    """
    toks = _validate_tokens(tokens, min_len=1)
    if not (0.0 < mask_prob <= 1.0):
        raise ValueError("mask_prob 必须在 (0, 1] 内")
    if isinstance(mask_token_id, bool) or not isinstance(mask_token_id, int) or mask_token_id < 0:
        raise ValueError("mask_token_id 必须是非负整数")
    n = len(toks)
    k = max(1, min(n, int(round(n * mask_prob))))
    rng = random.Random(int(seed))
    positions = sorted(rng.sample(range(n), k))
    pos_set = set(positions)
    input_ids = [mask_token_id if i in pos_set else tok for i, tok in enumerate(toks)]
    targets = [tok if i in pos_set else -100 for i, tok in enumerate(toks)]
    loss_mask = [i in pos_set for i in range(n)]
    return {
        "objective": "mlm",
        "input_ids": input_ids,
        "targets": targets,
        "loss_mask": loss_mask,
        "masked_positions": positions,
        "n_targets": len(positions),
        "mask_token_id": mask_token_id,
        "visibility": "bidirectional_no_self_leak_from_input",
    }


def mask_fim(
    tokens: list[int],
    *,
    seed: int = 42,
    prefix_frac: float = 0.5,
    suffix_frac: float = 0.25,
    fim_prefix_id: int | None = None,
    fim_suffix_id: int | None = None,
    fim_middle_id: int | None = None,
    mode: str = "psm",
) -> dict[str, Any]:
    """Fill-in-the-middle 掩码，支持 PSM（默认）与 SPM 两种标准重排。

    PSM：原序列切成 P | C | S，重排为 P + S + <MID> + C；输入为 seq[:-1]，
    标签为 seq[1:]，只在 C（含 <MID> 预测 C[0] 的位置）计损失。
    SPM：重排为 S + P + <MID> + C，其余相同。
    `seed` 保留以便未来随机切分扩展；当前按 `prefix_frac` / `suffix_frac` 确定性切分。
    """
    toks = _validate_tokens(tokens, min_len=3)
    if not (0.0 < prefix_frac < 1.0 and 0.0 < suffix_frac < 1.0):
        raise ValueError("prefix_frac 与 suffix_frac 必须在 (0, 1) 内")
    if prefix_frac + suffix_frac >= 1.0:
        raise ValueError("prefix_frac + suffix_frac 必须 < 1，给中间段留至少 1 个 token")
    if mode not in {"psm", "spm"}:
        raise ValueError("mode 仅支持 'psm' 或 'spm'")
    n = len(toks)
    n_prefix = max(1, min(n - 2, int(round(n * prefix_frac))))
    n_suffix = max(1, min(n - n_prefix - 1, int(round(n * suffix_frac))))
    prefix = toks[:n_prefix]
    suffix = toks[n - n_suffix:]
    middle = toks[n_prefix:n - n_suffix]
    if len(middle) < 1:  # pragma: no cover - 由上面的边界约束保证
        raise ValueError("中间段为空")

    if fim_prefix_id is None or fim_suffix_id is None or fim_middle_id is None:
        base = max(toks) + 1
        fim_prefix_id = base if fim_prefix_id is None else fim_prefix_id
        fim_suffix_id = base + 1 if fim_suffix_id is None else fim_suffix_id
        fim_middle_id = base + 2 if fim_middle_id is None else fim_middle_id
    specials = (fim_prefix_id, fim_suffix_id, fim_middle_id)
    if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in specials):
        raise ValueError("FIM 特殊 token id 必须是非负整数")
    if len(set(specials)) != 3:
        raise ValueError("FIM 三个特殊 token id 必须互不相同")

    if mode == "psm":
        context = prefix + suffix + [fim_middle_id]
    else:
        context = suffix + prefix + [fim_middle_id]
    seq = context + middle
    input_ids = seq[:-1]
    targets = seq[1:]
    n_context = len(context)
    # targets = seq[1:]；C[0] 由输入中的 <MID> 位置预测，因此 C 目标从索引 n_context-1 开始。
    loss_mask = [False] * (n_context - 1) + [True] * len(middle)
    assert len(input_ids) == len(targets) == len(loss_mask) == n
    return {
        "objective": "fim",
        "mode": mode,
        "input_ids": input_ids,
        "targets": targets,
        "loss_mask": loss_mask,
        "prefix": prefix,
        "middle": middle,
        "suffix": suffix,
        "n_targets": len(middle),
        "special_ids": {
            "fim_prefix": fim_prefix_id,
            "fim_suffix": fim_suffix_id,
            "fim_middle": fim_middle_id,
        },
        "visibility": "causal_after_reordering_context_then_middle",
    }


def collate_masked_examples(
    examples: Sequence[Mapping[str, Any]],
    *,
    pad_token_id: int = 0,
) -> dict[str, Any]:
    """把等价格式的掩码样例 padding 成 batch 张量，便于直接喂给模型。"""
    if not examples:
        raise ValueError("examples 不能为空")
    if pad_token_id < 0:
        raise ValueError("pad_token_id 必须非负")
    lengths: list[int] = []
    for i, ex in enumerate(examples):
        for key in ("input_ids", "targets", "loss_mask"):
            if key not in ex:
                raise KeyError(f"examples[{i}] 缺少 {key}")
        if not (len(ex["input_ids"]) == len(ex["targets"]) == len(ex["loss_mask"])):
            raise ValueError(f"examples[{i}] 的 input_ids/targets/loss_mask 长度不一致")
        lengths.append(len(ex["input_ids"]))
    width = max(lengths)
    b = len(examples)
    input_ids = torch.full((b, width), int(pad_token_id), dtype=torch.long)
    targets = torch.full((b, width), -100, dtype=torch.long)
    loss_mask = torch.zeros((b, width), dtype=torch.bool)
    for i, ex in enumerate(examples):
        n = len(ex["input_ids"])
        input_ids[i, :n] = torch.tensor(ex["input_ids"], dtype=torch.long)
        targets[i, :n] = torch.tensor(ex["targets"], dtype=torch.long)
        loss_mask[i, :n] = torch.tensor(ex["loss_mask"], dtype=torch.bool)
    return {
        "input_ids": input_ids,
        "targets": targets,
        "loss_mask": loss_mask,
        "n_targets": int(loss_mask.sum().item()),
        "lengths": lengths,
    }


def loss_on_targets(logits: Tensor, targets: Tensor, mask: Tensor) -> Tensor:
    """只在 mask=True 的位置计算平均 token 交叉熵（nats/token）。"""
    if logits.ndim == 2:
        logits = logits.unsqueeze(0)
    if logits.ndim != 3:
        raise ValueError(f"logits 需要 [B,T,V] 或 [T,V]，收到 {tuple(logits.shape)}")
    if targets.ndim == 1:
        targets = targets.unsqueeze(0)
    if mask.ndim == 1:
        mask = mask.unsqueeze(0)
    if targets.shape != logits.shape[:2] or mask.shape != targets.shape:
        raise ValueError(
            f"形状不匹配：logits {tuple(logits.shape)}，targets {tuple(targets.shape)}，mask {tuple(mask.shape)}"
        )
    valid = mask.to(dtype=torch.bool)
    flat_logits = logits.reshape(-1, logits.shape[-1])
    flat_targets = targets.reshape(-1).to(dtype=torch.long)
    flat_valid = valid.reshape(-1)
    if not bool(flat_valid.any()):
        return logits.sum() * 0.0
    return F.cross_entropy(flat_logits[flat_valid], flat_targets[flat_valid])


def pack_sequences(
    sequences: Sequence[Sequence[int]],
    *,
    max_len: int,
    pad_token_id: int = 0,
    eos_token_id: int | None = None,
) -> dict[str, Any]:
    """把多条序列贪心装进定长行，并生成块对角注意力 mask 与不跨段的标签。

    返回：
    - `input_ids` [B,L]、`labels` [B,L]（跨段/末位/padding 为 -100）
    - `loss_mask` [B,L] bool
    - `segment_ids` [B,L]（padding 为 -1）
    - `attention_mask` [B,L,L] bool（同段 True；padding 行仅对角线 True，防全屏蔽 NaN）
    """
    if max_len < 2:
        raise ValueError("max_len 必须 >= 2")
    if pad_token_id < 0:
        raise ValueError("pad_token_id 必须非负")
    if not sequences:
        raise ValueError("sequences 不能为空")
    seqs: list[list[int]] = []
    for i, s in enumerate(sequences):
        ids = _validate_tokens(s, min_len=1)
        if eos_token_id is not None:
            if isinstance(eos_token_id, bool) or not isinstance(eos_token_id, int) or eos_token_id < 0:
                raise ValueError("eos_token_id 必须非负整数")
            ids = ids + [int(eos_token_id)]
        if len(ids) > max_len:
            raise ValueError(f"sequences[{i}] 长度 {len(ids)} 超过 max_len={max_len}")
        seqs.append(ids)

    rows: list[list[list[int]]] = []
    rows_seg: list[list[int]] = []
    current: list[list[int]] = []
    used = 0
    for ids in seqs:
        if used + len(ids) > max_len and current:
            rows.append(current)
            current, used = [], 0
        current.append(ids)
        used += len(ids)
    if current:
        rows.append(current)

    b = len(rows)
    input_ids = torch.full((b, max_len), int(pad_token_id), dtype=torch.long)
    labels = torch.full((b, max_len), -100, dtype=torch.long)
    segment_ids = torch.full((b, max_len), -1, dtype=torch.long)
    attention_mask = torch.zeros((b, max_len, max_len), dtype=torch.bool)
    doc_id = 0
    n_tokens = 0
    for bi, row in enumerate(rows):
        pos = 0
        for ids in row:
            n = len(ids)
            input_ids[bi, pos:pos + n] = torch.tensor(ids, dtype=torch.long)
            segment_ids[bi, pos:pos + n] = doc_id
            n_tokens += n
            if n >= 2:
                labels[bi, pos:pos + n - 1] = torch.tensor(ids[1:], dtype=torch.long)
            doc_id += 1
            pos += n
        seg = segment_ids[bi]
        valid = seg >= 0
        attention_mask[bi] = valid[:, None] & valid[None, :] & (seg[:, None] == seg[None, :])
        # padding 行只允许看自己，避免全屏蔽 softmax 产生 NaN 污染后续层的矩阵乘；
        # 非 padding 位置仍看不到任何 padding。
        for pad_pos in (~valid).nonzero(as_tuple=False).flatten().tolist():
            attention_mask[bi, pad_pos, pad_pos] = True
    loss_mask = labels != -100
    return {
        "input_ids": input_ids,
        "labels": labels,
        "loss_mask": loss_mask,
        "segment_ids": segment_ids,
        "attention_mask": attention_mask,
        "n_docs": len(seqs),
        "n_rows": b,
        "n_tokens": n_tokens,
        "n_targets": int(loss_mask.sum().item()),
        "max_len": max_len,
    }


def packing_leakage_check(packed: Mapping[str, Any]) -> dict[str, Any]:
    """核验 packing 的 mask 与 labels 没有跨文档泄漏。"""
    for key in ("attention_mask", "segment_ids", "labels", "loss_mask"):
        if key not in packed:
            raise KeyError(f"packed 缺少 {key}")
    attn = packed["attention_mask"]
    seg = packed["segment_ids"]
    labels = packed["labels"]
    loss_mask = packed["loss_mask"]
    if not (attn.ndim == 3 and seg.ndim == 2 and labels.shape == seg.shape == loss_mask.shape):
        raise ValueError("packed 张量形状不符合 packing 约定")
    b, t = seg.shape
    cross_visible = 0
    pad_visible_nonpad = 0
    for i in range(b):
        for q in range(t):
            sq = int(seg[i, q].item())
            if sq < 0:
                continue
            visible = attn[i, q].bool()
            for k in range(t):
                if not bool(visible[k].item()):
                    continue
                sk = int(seg[i, k].item())
                if sk < 0:
                    pad_visible_nonpad += 1
                elif sk != sq:
                    cross_visible += 1
    cross_labels = 0
    for i in range(b):
        for pos in range(t):
            if not bool(loss_mask[i, pos].item()):
                continue
            if pos + 1 >= t or int(seg[i, pos].item()) != int(seg[i, pos + 1].item()) or int(seg[i, pos].item()) < 0:
                cross_labels += 1
    return {
        "cross_visible_pairs": cross_visible,
        "pad_visible_to_nonpad": pad_visible_nonpad,
        "cross_segment_labels": cross_labels,
        "leakage_free": cross_visible == 0 and pad_visible_nonpad == 0 and cross_labels == 0,
        "n_docs": int(packed.get("n_docs", 0)),
        "n_targets": int(loss_mask.sum().item()),
    }


__all__ = [
    "mask_clm",
    "mask_mlm",
    "mask_fim",
    "collate_masked_examples",
    "loss_on_targets",
    "pack_sequences",
    "packing_leakage_check",
]