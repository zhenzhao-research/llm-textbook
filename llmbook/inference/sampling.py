"""1.7 解码与生成：贪心、beam search、top-k/top-p、温度与重复惩罚。"""

from __future__ import annotations

from typing import Sequence

import torch
import torch.nn.functional as F
from torch import Tensor


def _validate_logits(logits: Tensor) -> Tensor:
    if logits.ndim != 1:
        raise ValueError(f"logits 需要一维 [V]，收到 {tuple(logits.shape)}")
    if logits.numel() == 0:
        raise ValueError("logits 不能为空")
    return logits.to(dtype=torch.float32)


def next_token_logits(model, tokens: Sequence[int] | Tensor) -> Tensor:
    """取模型在给定前缀后的下一 token logits（[V]），并自动裁剪到最大上下文。"""
    if isinstance(tokens, Tensor):
        seq = tokens.to(dtype=torch.long).reshape(-1)
    else:
        seq = torch.tensor(list(tokens), dtype=torch.long)
    if seq.numel() == 0:
        raise ValueError("tokens 不能为空")
    cfg = getattr(model, "cfg", None)
    max_seq_len = getattr(cfg, "max_seq_len", None) if cfg is not None else getattr(model, "max_seq_len", None)
    if max_seq_len is not None and int(max_seq_len) > 0:
        seq = seq[-int(max_seq_len):]
    device = next(model.parameters()).device if hasattr(model, "parameters") else torch.device("cpu")
    batch = seq.to(device=device).unsqueeze(0)
    was_training = model.training if hasattr(model, "training") else False
    if hasattr(model, "eval"):
        model.eval()
    with torch.no_grad():
        out = model(batch)
    if was_training and hasattr(model, "train"):
        model.train()
    if isinstance(out, tuple):
        out = out[0]
    if isinstance(out, dict):
        out = out["logits"]
    if out.ndim == 3:
        out = out[0, -1, :]
    elif out.ndim == 2:
        out = out[-1, :]
    if out.ndim != 1:
        raise ValueError(f"模型输出形状无法解释为 logits: {tuple(out.shape)}")
    return out.detach().to(device="cpu", dtype=torch.float32)


def _validate_generator(generator: torch.Generator | None) -> torch.Generator | None:
    if generator is None:
        return None
    if generator.device.type != "cpu":
        raise ValueError("采样 generator 需位于 CPU（本包模型与采样均为 CPU 路径）")
    return generator


def top_k_sample(
    logits: Tensor,
    k: int,
    T: float = 1.0,
    generator: torch.Generator | None = None,
) -> int:
    """温度缩放后的 top-k 采样：保留概率最高的 k 个 token，重新归一化后采样。"""
    logits = _validate_logits(logits)
    if not isinstance(k, int) or k < 1:
        raise ValueError("k 必须是正整数")
    if not isinstance(T, (int, float)) or T <= 0:
        raise ValueError("温度 T 必须 > 0；T→0 的贪心行为请用 greedy_decode")
    generator = _validate_generator(generator)
    scaled = logits / float(T)
    k_eff = min(k, scaled.numel())
    top_vals, top_idx = torch.topk(scaled, k=k_eff, largest=True, sorted=True)
    probs = torch.softmax(top_vals, dim=-1)
    draw = torch.multinomial(probs, num_samples=1, generator=generator)
    return int(top_idx[draw].item())


def top_p_sample(
    logits: Tensor,
    p: float,
    T: float = 1.0,
    generator: torch.Generator | None = None,
) -> int:
    """温度缩放后的 nucleus（top-p）采样：取累计概率达到 p 的最小前缀并重归一化。"""
    logits = _validate_logits(logits)
    if not isinstance(p, (int, float)) or not (0.0 < p <= 1.0):
        raise ValueError("p 必须在 (0,1] 内")
    if not isinstance(T, (int, float)) or T <= 0:
        raise ValueError("温度 T 必须 > 0")
    generator = _validate_generator(generator)
    probs = torch.softmax(logits / float(T), dim=-1)
    sorted_probs, sorted_idx = torch.sort(probs, descending=True, stable=True)
    cumulative = torch.cumsum(sorted_probs, dim=-1)
    # 找到累计概率第一次 >= p 的位置；该位置及其之前的所有 token 构成最小前缀。
    cutoff = int(torch.nonzero(cumulative >= float(p), as_tuple=False)[0].item())
    kept = sorted_probs[: cutoff + 1].clone()
    kept = kept / kept.sum()
    draw = torch.multinomial(kept, num_samples=1, generator=generator)
    return int(sorted_idx[draw].item())


def repetition_penalty(logits: Tensor, history: Sequence[int], penalty: float) -> Tensor:
    """对历史中出现过的 token 施加重复惩罚（返回新张量，不修改输入）。

    采用常见启发式：正 logit 除以 penalty，非正 logit 乘以 penalty；penalty=1 不改变。
    该操作不是对概率分布的无偏校正，只作为解码期的经验偏置。
    """
    logits = _validate_logits(logits).clone()
    if not isinstance(penalty, (int, float)) or penalty <= 0:
        raise ValueError("penalty 必须 > 0")
    if penalty == 1.0:
        return logits
    seen = {int(t) for t in history if 0 <= int(t) < logits.numel()}
    if not seen:
        return logits
    idx = torch.tensor(sorted(seen), dtype=torch.long)
    vals = logits[idx]
    logits[idx] = torch.where(vals > 0, vals / float(penalty), vals * float(penalty))
    return logits


def greedy_decode(
    model,
    prompt: Sequence[int] | Tensor,
    max_len: int,
    eos_id: int | None = None,
) -> list[int]:
    """自回归贪心解码；`max_len` 为最多生成的新 token 数，返回 prompt + 生成序列。"""
    if not isinstance(max_len, int) or max_len < 0:
        raise ValueError("max_len 必须是非负整数")
    seq = [int(x) for x in (prompt.tolist() if isinstance(prompt, Tensor) else prompt)]
    if not seq:
        raise ValueError("prompt 不能为空")
    for _ in range(max_len):
        logits = next_token_logits(model, seq)
        next_id = int(torch.argmax(logits).item())
        seq.append(next_id)
        if eos_id is not None and next_id == eos_id:
            break
    return seq


def beam_search(
    model,
    prompt: Sequence[int] | Tensor,
    max_len: int,
    beam_size: int = 3,
    eos_id: int | None = None,
    length_penalty: float = 0.0,
) -> list[int]:
    """束搜索；`length_penalty` 为长度归一化指数（score = logprob / L^alpha）。

    返回分数最高的完整序列（含 prompt 与可能的 `<eos>`）。束搜索是近似搜索，不保证全局最优。
    """
    if not isinstance(max_len, int) or max_len < 0:
        raise ValueError("max_len 必须是非负整数")
    if not isinstance(beam_size, int) or beam_size < 1:
        raise ValueError("beam_size 必须 >= 1")
    if not isinstance(length_penalty, (int, float)) or length_penalty < 0:
        raise ValueError("length_penalty 必须 >= 0")
    prompt_list = [int(x) for x in (prompt.tolist() if isinstance(prompt, Tensor) else prompt)]
    if not prompt_list:
        raise ValueError("prompt 不能为空")

    beams: list[tuple[list[int], float, bool]] = [(list(prompt_list), 0.0, False)]

    def rank_key(item: tuple[list[int], float, bool]):
        toks, score, _ = item
        length = max(1, len(toks) - len(prompt_list))
        return score / (length ** float(length_penalty))

    for _ in range(max_len):
        candidates: list[tuple[list[int], float, bool]] = []
        for toks, score, finished in beams:
            if finished:
                candidates.append((toks, score, True))
                continue
            logits = next_token_logits(model, toks)
            log_probs = F.log_softmax(logits, dim=-1)
            k = min(beam_size, log_probs.numel())
            vals, idx = torch.topk(log_probs, k=k, largest=True, sorted=True)
            for val, token_id in zip(vals.tolist(), idx.tolist()):
                new_toks = toks + [int(token_id)]
                is_finished = eos_id is not None and int(token_id) == int(eos_id)
                candidates.append((new_toks, score + float(val), is_finished))
        candidates.sort(key=lambda x: (-rank_key(x), x[0]))
        beams = candidates[:beam_size]
        if all(finished for _, _, finished in beams):
            break

    finished_beams = [b for b in beams if b[2]]
    pool = finished_beams if finished_beams else beams
    best = max(pool, key=lambda x: (rank_key(x), -len(x[0])))
    return best[0]


def sequence_logprob(model, tokens: Sequence[int] | Tensor, prompt_len: int) -> float:
    """返回生成后缀 `tokens[prompt_len:]` 的模型对数概率（用于样本对照）。"""
    seq = [int(x) for x in (tokens.tolist() if isinstance(tokens, Tensor) else tokens)]
    if prompt_len < 1 or prompt_len > len(seq):
        raise ValueError("prompt_len 必须在 [1, len(tokens)] 内")
    total = 0.0
    for pos in range(prompt_len, len(seq)):
        logits = next_token_logits(model, seq[:pos])
        lp = F.log_softmax(logits, dim=-1)
        total += float(lp[seq[pos]].item())
    return total