"""8.4 注意力头分析：归纳头（induction head）与前 token 头的模式打分。"""
from __future__ import annotations

import torch

from llmbook.interp.logit_lens import forward_full


def collect_attention(model, tokens: list[int]) -> torch.Tensor:
    """单条序列的注意力权重，形状 [L, h, T, T]。"""
    w = forward_full(model, tokens, need_weights=True)["weights"]
    return torch.stack([wi[0] for wi in w], dim=0)


def head_pattern_scores(model, sequences: list[list[int]]) -> dict:
    """在给定序列集合上逐头计算 induction score 与 prev-token score（所有 query 位置平均）。

    induction：对位置 i，若前文 j≤i-2 有 seq[j]==seq[i]，则把权重加在 j+1 上（复制“后一 token”）；
    只对存在匹配的 query 位置取平均。prev-token：注意力落在 i-1 的权重均值（i≥1）。
    """
    if not sequences:
        raise ValueError("sequences 为空")
    L = len(model.blocks); H = model.blocks[0].attn.n_heads
    ind_sum = torch.zeros(L, H, dtype=torch.float64)
    prev_sum = torch.zeros(L, H, dtype=torch.float64)
    n_ind = 0; n_prev = 0
    for seq in sequences:
        seq_t = torch.tensor(seq, dtype=torch.long)
        w = collect_attention(model, seq).double()  # [L,H,T,T]
        T = len(seq)
        for i in range(2, T):
            matches = [j + 1 for j in range(i - 1) if seq_t[j].item() == seq_t[i].item()]
            if matches:
                ind_sum[:, :] += w[:, :, i, matches].sum(dim=-1)
                n_ind += 1
        for i in range(1, T):
            prev_sum[:, :] += w[:, :, i, i - 1]
            n_prev += 1
    if n_ind == 0:
        raise ValueError("序列中没有可用于归纳打分的重复 token")
    return {"induction": (ind_sum / n_ind), "prev_token": (prev_sum / n_prev),
            "n_induction_queries": n_ind, "n_prev_queries": n_prev}


def detect_induction_heads(model, sequences: list[list[int]]) -> list[dict]:
    """返回按 induction score 降序排列的全部头信息。"""
    sc = head_pattern_scores(model, sequences)
    L, H = sc["induction"].shape
    rows = []
    for l in range(L):
        for h in range(H):
            rows.append({"layer": l, "head": h,
                         "induction_score": float(sc["induction"][l, h]),
                         "prev_token_score": float(sc["prev_token"][l, h])})
    rows.sort(key=lambda r: -r["induction_score"])
    for rank, r in enumerate(rows, start=1):
        r["rank"] = rank
    return rows


def top_attended_positions(tokens: list[int], attn_row: torch.Tensor, query_pos: int, k: int = 3) -> list[tuple[int, int, float]]:
    """单个 query 位置注意力最大的前 k 个 key 位置：[ (position, token, weight) ]。"""
    row = attn_row[query_pos].double()
    vals, idx = torch.topk(row, k=min(k, len(tokens)))
    return [(int(i), int(tokens[int(i)]), float(v)) for v, i in zip(vals.tolist(), idx.tolist())]