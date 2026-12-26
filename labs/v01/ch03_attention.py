"""1.3 Attention Lab：mask、梯度检查、缩放对照与注意力热图。

运行：python -m labs.v01.ch03_attention
输出：outputs/v01/ch03.json，plots/v01_ch03_attention_single_head.svg，
      plots/v01_ch03_attention_heads.svg
CPU 预算：≤ 10 分钟（B0 实测见 JSON runtime_sec）。
"""

from __future__ import annotations

import math
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.nn.attention import (
    MultiHeadAttention,
    ScaledDotProductAttention,
    causal_mask,
    scaled_dot_product_attention,
    softmax_grad,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def _num_grad_attention(q, k, v, grad_out, eps=1e-6):
    """中心差分数值梯度，返回 q/k/v 的数值梯度（逐元素）。"""
    q = q.detach().clone()
    k = k.detach().clone()
    v = v.detach().clone()

    def loss(qq, kk, vv):
        out, _ = scaled_dot_product_attention(qq, kk, vv, is_causal=True)
        return (out * grad_out).sum()

    grads = []
    for pos, tensor in enumerate((q, k, v)):
        g = torch.zeros_like(tensor)
        for idx in torch.cartesian_prod(*[torch.arange(s) for s in tensor.shape]):
            idx = tuple(int(i) for i in idx.tolist())
            plus = tensor.clone()
            minus = tensor.clone()
            plus[idx] += eps
            minus[idx] -= eps
            if pos == 0:
                lp = loss(plus, k, v)
                lm = loss(minus, k, v)
            elif pos == 1:
                lp = loss(q, plus, v)
                lm = loss(q, minus, v)
            else:
                lp = loss(q, k, plus)
                lm = loss(q, k, minus)
            g[idx] = (lp - lm) / (2 * eps)
        grads.append(g)
    return tuple(grads)


def main() -> dict:
    t_start = time.perf_counter()
    torch.manual_seed(SEED)

    # ---------- 1. 单头注意力：手算/自动微分/数值梯度对照 ----------
    n, d_h = 4, 3
    q = torch.randn(n, d_h, dtype=torch.float64, requires_grad=True)
    k = torch.randn(n, d_h, dtype=torch.float64, requires_grad=True)
    v = torch.randn(n, d_h, dtype=torch.float64, requires_grad=True)
    grad_out = torch.randn(n, d_h, dtype=torch.float64)

    out, attn = scaled_dot_product_attention(q, k, v, is_causal=True)
    loss = (out * grad_out).sum()
    loss.backward()
    analytic = (q.grad.detach().clone(), k.grad.detach().clone(), v.grad.detach().clone())
    numeric = _num_grad_attention(q, k, v, grad_out)
    max_abs = 0.0
    max_rel = 0.0
    for a, num in zip(analytic, numeric):
        diff = (a - num).abs()
        max_abs = max(max_abs, float(diff.max()))
        rel = (diff / torch.clamp(num.abs(), min=1.0)).max()
        max_rel = max(max_rel, float(rel))

    # torch.autograd.gradcheck 独立复核（对 (q,k,v) 一起）
    q2 = q.detach().clone().requires_grad_(True)
    k2 = k.detach().clone().requires_grad_(True)
    v2 = v.detach().clone().requires_grad_(True)
    gradcheck_passed = bool(torch.autograd.gradcheck(
        lambda qq, kk, vv: scaled_dot_product_attention(qq, kk, vv, is_causal=True)[0],
        (q2, k2, v2), eps=1e-6, atol=1e-5, rtol=1e-4,
    ))

    # softmax 梯度公式对照
    logits = torch.randn(3, 5, dtype=torch.float64, requires_grad=True)
    A = torch.softmax(logits, dim=-1)
    G = torch.randn(3, 5, dtype=torch.float64)
    (A * G).sum().backward()
    grad_formula = softmax_grad(A.detach(), G)
    softmax_grad_error = float((grad_formula - logits.grad).abs().max())

    # ---------- 2. 多头：mask、行和、热图 ----------
    B, n_h, d_model, n_head = 2, 9, 16, 4
    mha = MultiHeadAttention(d_model=d_model, n_heads=n_head)
    mha.eval()
    x = torch.randn(B, n_h, d_model)
    out_mha, weights = mha(x, mask="causal", return_weights=True)
    mask = causal_mask(n_h)
    upper_max = float(weights.masked_select(~mask).abs().max().detach()) if (~mask).any() else 0.0
    row_sum_err = float((weights.sum(dim=-1) - 1.0).abs().max().detach())

    # 单头热图（取第 0 个 batch 的相同输入，单头 d_h=8）
    qh = x[0, :, :8]
    kh = x[0, :, :8]
    vh = x[0, :, :8]
    single = ScaledDotProductAttention()
    _, w_single = single(qh, kh, vh, is_causal=True, return_weights=True)

    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(4.2, 3.6))
    im = ax.imshow(w_single.detach().numpy(), vmin=0, vmax=1, cmap="Blues")
    ax.set_title("Single-head causal attention")
    ax.set_xlabel("Key position")
    ax.set_ylabel("Query position")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    single_path = plots_dir / "v01_ch03_attention_single_head.svg"
    fig.savefig(single_path)
    plt.close(fig)

    fig, axes = plt.subplots(1, n_head, figsize=(3.02 * n_head, 2.8), sharey=True)
    w_np = weights[0].detach().numpy()
    for h_idx, ax in enumerate(axes):
        im = ax.imshow(w_np[h_idx], vmin=0, vmax=1, cmap="Blues")
        ax.set_title(f"Head {h_idx}")
        ax.set_xlabel("Key pos")
        if h_idx == 0:
            ax.set_ylabel("Query pos")
    fig.suptitle("Multi-head causal attention weights (batch 0)")
    fig.tight_layout()
    heads_path = plots_dir / "v01_ch03_attention_heads.svg"
    fig.savefig(heads_path)
    plt.close(fig)

    # ---------- 3. 缩放 vs 未缩放：打分宽度与梯度范数 ----------
    # 构造 query/key 对齐的自匹配序列（类似重复 token 检索）：未缩放点积达到 ~d_s 量级，
    # softmax 饱和到近 one-hot；缩放后打分回到 ~sqrt(d_s)，梯度保留。
    torch.manual_seed(7)
    n_s, d_s = 8, 64
    qs = torch.randn(n_s, d_s, dtype=torch.float64)
    ks = qs.clone()
    vs = torch.randn(n_s, d_s, dtype=torch.float64)
    cm = causal_mask(n_s)

    def score_stats(do_scale: bool):
        qq = qs.clone().requires_grad_(True)
        raw = qq @ ks.T
        scores = raw / (math.sqrt(d_s) if do_scale else 1.0)
        scores = scores.masked_fill(~cm, float("-inf"))
        aa = torch.softmax(scores, dim=-1)
        oo = aa @ vs
        ll = (oo ** 2).mean()
        ll.backward()
        return float(raw.detach().std(unbiased=False)), float(qq.grad.norm())

    std_unscaled, grad_unscaled = score_stats(False)
    std_scaled = std_unscaled / math.sqrt(d_s)
    _, grad_scaled = score_stats(True)

    runtime = time.perf_counter() - t_start
    assertions = [
        {"name": "gradcheck_passed", "expected": True, "actual": gradcheck_passed, "passed": gradcheck_passed},
        {"name": "manual_grad_max_rel_error", "expected": "<1e-4", "actual": max_rel, "passed": max_rel < 1e-4},
        {"name": "softmax_grad_max_error", "expected": "<1e-10", "actual": softmax_grad_error, "passed": softmax_grad_error < 1e-10},
        {"name": "causal_upper_weights_zero", "expected": "==0", "actual": upper_max, "passed": upper_max == 0.0},
        {"name": "attention_row_sum_error", "expected": "<1e-6", "actual": row_sum_err, "passed": row_sum_err < 1e-6},
        {"name": "unscaled_score_std_gt_scaled", "expected": ">", "actual": [std_unscaled, std_scaled], "passed": std_unscaled > std_scaled},
        {"name": "unscaled_grad_norm_lt_scaled", "expected": "<", "actual": [grad_unscaled, grad_scaled], "passed": grad_unscaled < grad_scaled},
    ]
    result = {
        "chapter": "1.3",
        "seed": SEED,
        "config": {"n": n, "d_h": d_h, "B": B, "n_h": n_h, "d_model": d_model, "n_head": n_head, "d_s": d_s},
        "metrics": {
            "gradcheck_passed": gradcheck_passed,
            "gradcheck_max_rel_error": max_rel,
            "gradcheck_max_abs_error": max_abs,
            "softmax_grad_max_error": softmax_grad_error,
            "causal_upper_weights_max": upper_max,
            "weights_row_sum_max_error": row_sum_err,
            "mha_out_shape": list(out_mha.shape),
            "weights_shape": list(weights.shape),
            "score_std_unscaled": std_unscaled,
            "score_std_scaled": std_scaled,
            "grad_norm_unscaled": grad_unscaled,
            "grad_norm_scaled": grad_scaled,
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [
            str(single_path.relative_to(ROOT)),
            str(heads_path.relative_to(ROOT)),
        ],
    }
    write_json(ROOT / "outputs/v01/ch03.json", result)
    print(f"[1.3] wrote outputs/v01/ch03.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()