"""8.4 机制可解释性：logit lens、激活缓存与逐层投影。

约定：residuals[0] 为 token embedding（block 0 之前），residuals[l+1] 为第 l 个 block 输出。
logit lens 对第 l 层（l∈[0,L]）使用“下一子层”的 Pre-LN 归一化：
l<L 用 blocks[l].norm1，l==L 用 norm_f，再经 lm_head 投影（无偏置）。
"""
from __future__ import annotations

import numpy as np
import torch


def _ids(tokens) -> torch.Tensor:
    if isinstance(tokens, torch.Tensor):
        t = tokens.long()
        return t.unsqueeze(0) if t.ndim == 1 else t
    return torch.tensor(list(tokens), dtype=torch.long).unsqueeze(0)


def forward_with_cache(model, tokens):
    """返回 {"residuals": list[np.ndarray(T,d)], "logits": np.ndarray(T,V)}。"""
    model.eval()
    ids = _ids(tokens)
    pos = torch.arange(ids.shape[1])
    with torch.no_grad():
        x = model.tok_emb(ids)
        res = [x[0].detach().cpu().numpy().copy()]
        for block in model.blocks:
            x = block(x, mask="causal", positions=pos)
            res.append(x[0].detach().cpu().numpy().copy())
        logits = model.lm_head(model.norm_f(x))[0].detach().cpu().numpy().copy()
    return {"residuals": res, "logits": logits}


def forward_full(model, tokens, need_weights: bool = False):
    """手动前向，支持同时缓存残差流、注意力权重与逐头输出贡献（供 patching/heads 复用）。

    返回 residuals（T×d 的 torch 张量列表，保留计算图外）、logits [1,T,V]、
    weights（list，每层 [1,h,T,T]）与 heads（list，每层 [h,T,d]，经 W_o 切片后的贡献）。
    """
    model.eval()
    ids = _ids(tokens)
    T = ids.shape[1]
    pos = torch.arange(T)
    residuals, weights, head_contribs = [], [], []
    with torch.no_grad():
        x = model.tok_emb(ids)
        residuals.append(x)
        for block in model.blocks:
            h = block.norm1(x)
            out, w, hc = _attention_parts(block, h, pos)
            x = x + out
            h2 = block.norm2(x)
            x = x + block.ffn(h2)
            residuals.append(x)
            weights.append(w)
            head_contribs.append(hc)
        logits = model.lm_head(model.norm_f(x))
    return {"residuals": residuals, "logits": logits,
            "weights": weights if need_weights else None,
            "heads": head_contribs if need_weights else None}


def _attention_parts(block, h, pos):
    """复算 block.attn：返回 (总输出 [1,T,d], 权重 [1,h,T,T], 每头贡献 [h,T,d])。"""
    attn = block.attn
    from llmbook.nn.attention import scaled_dot_product_attention
    from llmbook.nn.rope import apply_rope
    q = attn._split_heads(attn.W_q(h))
    k = attn._split_heads(attn.W_k(h))
    v = attn._split_heads(attn.W_v(h))
    if getattr(attn, "rope_base", None) is not None:
        q = apply_rope(q.transpose(1, 2), positions=pos, base=attn.rope_base).transpose(1, 2)
        k = apply_rope(k.transpose(1, 2), positions=pos, base=attn.rope_base).transpose(1, 2)
    merged, weights = scaled_dot_product_attention(q, k, v, mask="causal", is_causal=False)
    # merged [1,h,T,dh] -> 拼回 [T, h*dh]，每个头经 W_o 对应列块得到贡献
    merged_h = merged[0].transpose(0, 1).contiguous()  # [T, h*dh]? 需要 [h,T,dh]
    T = h.shape[1]
    hc = []
    for hh in range(attn.n_heads):
        m_h = merged[0, hh]  # [T,dh]
        w_slice = attn.W_o.weight[:, hh * attn.d_head:(hh + 1) * attn.d_head]  # [d,dh]
        hc.append(m_h @ w_slice.T)  # [T,d]
    hc = torch.stack(hc, dim=0)  # [h,T,d]
    full_merged = merged.transpose(1, 2).contiguous().view(1, T, attn.d_model)
    out = attn.W_o(full_merged)
    return out, weights, hc


def logit_lens(model, tokens: list[int], layer: int) -> list[np.ndarray]:
    """第 layer 层残差经对应 LN 与 unembedding 投影，返回逐位置的词表 logits 列表（长度 T）。"""
    L = len(model.blocks)
    if not (0 <= layer <= L):
        raise ValueError(f"layer 应在 [0,{L}]")
    res = forward_with_cache(model, tokens)["residuals"]
    h = torch.tensor(res[layer], dtype=torch.float32)
    with torch.no_grad():
        norm = model.blocks[layer].norm1 if layer < L else model.norm_f
        logits = model.lm_head(norm(h))
    arr = logits.detach().cpu().numpy()
    return [arr[i] for i in range(arr.shape[0])]


def layer_entropies(logits: np.ndarray) -> np.ndarray:
    """最后一位置逐层 softmax 熵（nats）。"""
    z = logits - logits.max(axis=-1, keepdims=True)
    logp = z - np.log(np.exp(z).sum(axis=-1, keepdims=True))
    p = np.exp(logp)
    return -(p * logp).sum(axis=-1)


def all_layers_logits(model, tokens: list[int]) -> list[np.ndarray]:
    """返回 [L+1, T, V]，第 l 项为对 residuals[l] 做 logit lens 的结果。"""
    L = len(model.blocks)
    ids = _ids(tokens)
    pos = torch.arange(ids.shape[1])
    out = []
    with torch.no_grad():
        x = model.tok_emb(ids)
        for l in range(L + 1):
            norm = model.blocks[l].norm1 if l < L else model.norm_f
            out.append(model.lm_head(norm(x))[0].detach().cpu().numpy().copy())
            if l < L:
                x = model.blocks[l](x, mask="causal", positions=pos)
    return out