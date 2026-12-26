"""8.4 激活修补（activation patching）：把干净样本的残差或单头输出替换进污染样本。"""
from __future__ import annotations

import math

import torch

from llmbook.interp.logit_lens import _attention_parts, _ids, forward_full


def _tokens(d: dict):
    if "tokens" not in d or "target_token" not in d:
        raise ValueError("clean/corrupt 需含 tokens 与 target_token")
    return d["tokens"], int(d["target_token"]), int(d.get("target_position", -1))


def _positions(d: dict, T: int) -> list[int]:
    ps = d.get("patch_positions", None)
    if ps is None:
        return list(range(T))
    return [p % T for p in ps]


def _score(model, tokens_scores: torch.Tensor, target_position: int, target_token: int) -> float:
    return float(tokens_scores[0, target_position, target_token])


def activation_patching(model, clean: dict, corrupt: dict, patch_layer: int, patch_head: int | None = None) -> float:
    """把 clean 在第 patch_layer 个 block 输出（或该层第 patch_head 个头的输出）在 patch_positions
    上替换到 corrupt，返回恢复量 R=(s_patched-s_corrupt)/(s_clean-s_corrupt)。
    分母为 0 时返回 NaN（不可比）。patch_positions 缺省为全部位置。"""
    L = len(model.blocks)
    if not (0 <= patch_layer < L):
        raise ValueError(f"patch_layer 应在 [0,{L - 1}]")
    c_tok, c_target, c_pos = _tokens(clean)
    x_tok, x_target, x_pos = _tokens(corrupt)
    if len(c_tok) != len(x_tok):
        raise ValueError("clean/corrupt 序列长度需相同")
    T = len(c_tok)
    cd = forward_full(model, c_tok, need_weights=True)
    xd = forward_full(model, x_tok, need_weights=False)
    s_clean = _score(model, cd["logits"], c_pos % T, c_target)
    s_corrupt = _score(model, xd["logits"], x_pos % T, x_target)
    denom = s_clean - s_corrupt
    if abs(denom) < 1e-9:
        return float("nan")

    positions = torch.tensor(_positions(clean, T) if "patch_positions" in clean else _positions(corrupt, T), dtype=torch.long)
    pos = torch.arange(T)
    with torch.no_grad():
        ids = _ids(x_tok)
        x = model.tok_emb(ids)
        for li, block in enumerate(model.blocks):
            if li != patch_layer:
                x = block(x, mask="causal", positions=pos)
                continue
            if patch_head is None:
                h = block.norm1(x)
                out, _, _ = _attention_parts(block, h, pos)
                x = x + out
                x = x + block.ffn(block.norm2(x))
                # 替换 block 后的残差流
                x = x.clone()
                x[:, positions, :] = cd["residuals"][li + 1][:, positions, :]
            else:
                if not (0 <= patch_head < block.attn.n_heads):
                    raise ValueError("patch_head 越界")
                h = block.norm1(x)
                _, _, hc = _attention_parts(block, h, pos)
                hc = hc.clone()
                hc[patch_head, positions, :] = cd["heads"][li][patch_head, positions, :]
                out = hc.sum(dim=0).unsqueeze(0)
                x = x + out
                x = x + block.ffn(block.norm2(x))
        logits = model.lm_head(model.norm_f(x))
    s_patched = _score(model, logits, x_pos % T, x_target)
    return float((s_patched - s_corrupt) / denom)


def patching_curve(model, clean: dict, corrupt: dict, include_heads: bool = False) -> dict:
    """逐层（及可选逐头）patching 恢复量曲线。"""
    L = len(model.blocks)
    layers = [activation_patching(model, clean, corrupt, l, None) for l in range(L)]
    out = {"layers": layers}
    if include_heads:
        out["heads"] = [[activation_patching(model, clean, corrupt, l, h)
                         for h in range(model.blocks[l].attn.n_heads)] for l in range(L)]
    return out