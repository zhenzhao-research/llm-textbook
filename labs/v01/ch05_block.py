"""1.5 Transformer Block 与模型配置 Lab：参数核算、激活显存、Pre/Post-LN 对照。

运行：python -m labs.v01.ch05_block
输出：outputs/v01/ch05.json，plots/v01_ch05_block_structure.svg
CPU 预算：≤ 10 分钟（实测见 JSON runtime_sec）。
"""

from __future__ import annotations

import math
import statistics
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

import torch
import torch.nn as nn

from llmbook.config import GPTConfig, param_count
from llmbook.nn.block import RMSNorm, TransformerBlock
from llmbook.nn.gpt import MiniGPT
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def parameter_accounting(cfg: GPTConfig) -> dict:
    torch.manual_seed(SEED)
    model = MiniGPT(cfg)
    bd = model.parameter_breakdown()
    actual = model.num_parameters()
    formula = param_count(cfg)
    norm_gains = 2 * cfg.d_model * cfg.n_layer
    return {
        "config": {
            "n_layer": cfg.n_layer, "d_model": cfg.d_model, "n_head": cfg.n_head,
            "d_ff": cfg.d_ff, "vocab_size": cfg.vocab_size, "max_seq_len": cfg.max_seq_len,
            "tie_embeddings": cfg.tie_embeddings,
        },
        "breakdown": bd,
        "actual_total": actual,
        "formula_param_count": formula,
        "formula_plus_block_norm_gains": formula + norm_gains,
        "block_norm_gains_added": norm_gains,
        "relative_error_vs_formula": abs(actual - formula) / actual,
        "formula_terms": {
            "attention_per_layer": 4 * cfg.d_model ** 2,
            "ffn_per_layer": 3 * cfg.d_model * cfg.d_ff,
            "token_embedding": cfg.vocab_size * cfg.d_model,
            "final_norm": cfg.d_model,
            "block_norm_gains": norm_gains,
        },
    }


def estimate_saved_activation_bytes(cfg: GPTConfig, batch: int, seq_len: int, dtype_bytes: int = 4) -> dict:
    d, df, h, L = cfg.d_model, cfg.d_ff, cfg.n_head, cfg.n_layer
    per_layer_elements = batch * seq_len * (8 * d + 4 * df) + batch * h * seq_len * seq_len
    total_elements = L * per_layer_elements + 2 * batch * seq_len * d
    return {
        "per_layer_elements": per_layer_elements,
        "total_elements": total_elements,
        "bytes": total_elements * dtype_bytes,
        "formula": "L*[B*T*(8d+4d_ff)+B*h*T^2] + 2*B*T*d",
    }


def measured_saved_activation_bytes(model: MiniGPT, input_ids: torch.Tensor) -> tuple[int, int]:
    param_ptrs = {p.untyped_storage().data_ptr() for p in model.parameters()}
    seen: dict[int, int] = {}

    def pack(tensor: torch.Tensor):
        try:
            ptr = tensor.untyped_storage().data_ptr()
        except Exception:
            return tensor
        if ptr not in param_ptrs:
            seen[ptr] = tensor.numel() * tensor.element_size()
        return tensor

    def unpack(tensor: torch.Tensor):
        return tensor

    model.eval()
    with torch.autograd.graph.saved_tensors_hooks(pack, unpack):
        logits = model(input_ids)
        loss = logits.float().square().mean()
    loss.backward()
    return int(sum(seen.values())), len(seen)


def stability_probe(d_model: int = 64, n_head: int = 4, d_ff: int = 128, n_layer: int = 4, seq_len: int = 32) -> dict:
    torch.manual_seed(SEED)
    pre = nn.ModuleList([
        TransformerBlock(d_model, n_head, d_ff, pre_norm=True, norm="rmsnorm", ffn="swiglu", use_rope=True)
        for _ in range(n_layer)
    ])
    post = nn.ModuleList([
        TransformerBlock(d_model, n_head, d_ff, pre_norm=False, norm="rmsnorm", ffn="swiglu", use_rope=True)
        for _ in range(n_layer)
    ])
    post.load_state_dict(pre.state_dict())  # 同权重对照
    x = torch.randn(8, seq_len, d_model)

    def forward_stds(stack: nn.ModuleList) -> list[float]:
        h = x
        stds = []
        with torch.no_grad():
            for block in stack:
                h = block(h, mask="causal")
                stds.append(float(h.std().item()))
        return stds

    def input_grad_norm(stack: nn.ModuleList) -> tuple[float, float]:
        xg = torch.randn(8, seq_len, d_model, requires_grad=True)
        h = xg
        for block in stack:
            h = block(h, mask="causal")
        loss = h.pow(2).mean()
        loss.backward()
        g = float(xg.grad.norm().item())
        pnorm = math.sqrt(sum(float(p.grad.pow(2).sum().item()) for p in stack.parameters() if p.grad is not None))
        return g, pnorm

    std_pre = forward_stds(pre)
    std_post = forward_stds(post)
    grad_pre, pgrad_pre = input_grad_norm(pre)
    grad_post, pgrad_post = input_grad_norm(post)
    return {
        "pre_ln_layer_output_std": std_pre,
        "post_ln_layer_output_std": std_post,
        "pre_ln_std_cv": statistics.pstdev(std_pre) / statistics.fmean(std_pre),
        "post_ln_std_cv": statistics.pstdev(std_post) / statistics.fmean(std_post),
        "pre_ln_input_grad_norm": grad_pre,
        "post_ln_input_grad_norm": grad_post,
        "pre_ln_param_grad_norm": pgrad_pre,
        "post_ln_param_grad_norm": pgrad_post,
        "gradient_norm_ratio_pre_over_post": grad_pre / max(grad_post, 1e-300),
        "setup": "same weights, 4 blocks, d=64, 4 heads, d_ff=128, SwiGLU, RMSNorm, RoPE, causal, input std=1",
    }


def draw_block_structure(path: Path) -> None:
    fig, ax = plt.subplots(figsize=(6.2, 7.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 12)
    ax.axis("off")

    def box(x, y, w, h, text, fc):
        patch = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.08,rounding_size=0.12",
                               fc=fc, ec="#333333", linewidth=1.2)
        ax.add_patch(patch)
        ax.text(x, y, text, ha="center", va="center", fontsize=9.5)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="->", mutation_scale=12, linewidth=1.3, color="#333333"))

    box(3.2, 11.1, 4.6, 0.7, "x  (B, T, d_model)", "#eef2f7")
    box(3.2, 9.7, 4.2, 0.65, "RMSNorm", "#dbeafe")
    box(3.2, 8.25, 4.8, 0.8, "RoPE Multi-Head Attention (causal)", "#c7d2fe")
    ax.text(6.45, 8.6, "+ x", fontsize=9, color="#b91c1c")
    box(3.2, 6.7, 4.2, 0.65, "RMSNorm", "#dbeafe")
    box(3.2, 5.15, 4.8, 0.85, "SwiGLU FFN\nW_down(SiLU(W_gate x) ⊙ W_up x)", "#bbf7d0")
    ax.text(6.45, 5.5, "+ x", fontsize=9, color="#b91c1c")
    box(3.2, 3.7, 4.6, 0.65, "output  (B, T, d_model)", "#eef2f7")
    for y1, y2 in ((10.75, 10.05), (9.35, 8.7), (7.85, 7.05), (6.35, 5.62), (4.72, 4.05)):
        arrow(3.2, y1, 3.2, y2)
    # residual bypasses
    ax.plot([0.75, 0.75], [11.1, 8.25], color="#b91c1c", linestyle="--", linewidth=1.2)
    ax.plot([0.75, 0.9], [8.25, 8.25], color="#b91c1c", linestyle="--", linewidth=1.2)
    ax.plot([6.95, 6.95], [11.1, 5.15], color="#b91c1c", linestyle="--", linewidth=1.1, alpha=0.65)
    ax.plot([0.75, 0.75], [8.25, 5.15], color="#b91c1c", linestyle="--", linewidth=1.2)
    ax.plot([0.75, 0.9], [5.15, 5.15], color="#b91c1c", linestyle="--", linewidth=1.2)
    ax.set_title("Pre-LN Transformer block (one layer)", fontsize=11)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main() -> dict:
    t0 = time.perf_counter()
    cfg = GPTConfig(n_layer=4, d_model=128, n_head=4, d_ff=512, vocab_size=1000, max_seq_len=64)

    # 归一化数值对齐
    torch.manual_seed(SEED)
    x = torch.randn(2, 8, cfg.d_model, dtype=torch.float64)
    rms = RMSNorm(cfg.d_model).to(torch.float64)
    with torch.no_grad():
        rms.weight.copy_(torch.randn(cfg.d_model, dtype=torch.float64).abs() + 0.5)
    rms_ref = x * torch.rsqrt(x.pow(2).mean(-1, keepdim=True) + rms.eps) * rms.weight
    rms_err = float((rms(x) - rms_ref).abs().max().item())
    ln = nn.LayerNorm(cfg.d_model, bias=False).to(torch.float64)
    ln_ref = torch.nn.functional.layer_norm(x, (cfg.d_model,), ln.weight, None, ln.eps)
    ln_err = float((ln(x) - ln_ref).abs().max().item())

    params = parameter_accounting(cfg)
    B, T = 2, 64
    torch.manual_seed(SEED)
    model = MiniGPT(cfg)
    input_ids = torch.randint(0, cfg.vocab_size, (B, T))
    actual_bytes, n_saved = measured_saved_activation_bytes(model, input_ids)
    estimate = estimate_saved_activation_bytes(cfg, B, T)
    stability = stability_probe()

    fig_path = ROOT / "plots" / "v01_ch05_block_structure.svg"
    fig_path.parent.mkdir(exist_ok=True)
    draw_block_structure(fig_path)

    pred = estimate["bytes"]
    ratio = pred / actual_bytes
    assertions = [
        {"name": "rmsnorm_matches_reference", "expected": "<1e-10", "actual": rms_err, "passed": rms_err < 1e-10},
        {"name": "layernorm_matches_torch", "expected": "<1e-12", "actual": ln_err, "passed": ln_err < 1e-12},
        {"name": "param_actual_eq_formula_plus_norm_gains", "expected": params["formula_plus_block_norm_gains"],
         "actual": params["actual_total"], "passed": params["actual_total"] == params["formula_plus_block_norm_gains"]},
        {"name": "param_relative_error_vs_formula", "expected": "<0.05", "actual": params["relative_error_vs_formula"],
         "passed": params["relative_error_vs_formula"] < 0.05},
        {"name": "activation_estimate_within_factor_2", "expected": "0.5 <= estimate/actual <= 2.0",
         "actual": ratio, "passed": 0.5 <= ratio <= 2.0},
        {"name": "pre_ln_has_larger_input_grad_at_init", "expected": "pre > post", "actual": [stability["pre_ln_input_grad_norm"], stability["post_ln_input_grad_norm"]],
         "passed": stability["pre_ln_input_grad_norm"] > stability["post_ln_input_grad_norm"]},
        {"name": "post_ln_output_std_near_one", "expected": "|std-1| < 0.1", "actual": stability["post_ln_layer_output_std"],
         "passed": all(abs(v - 1.0) < 0.1 for v in stability["post_ln_layer_output_std"])},
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "1.5",
        "seed": SEED,
        "config": {
            "gpt_config": params["config"], "batch": B, "seq_len": T,
            "dtype": "float32", "activation_measure": "CPU saved-for-backward tensor bytes via saved_tensors_hooks, parameter storages excluded",
        },
        "metrics": {
            "normalization": {"rmsnorm_max_abs_error_vs_manual": rms_err, "layernorm_max_abs_error_vs_torch": ln_err},
            "parameters": params,
            "activation_memory": {
                "actual_saved_bytes": actual_bytes,
                "actual_saved_mb": actual_bytes / 1e6,
                "unique_saved_tensors": n_saved,
                "estimated_bytes": estimate["bytes"],
                "estimated_mb": estimate["bytes"] / 1e6,
                "estimate_over_actual": ratio,
                "estimator_formula": estimate["formula"],
            },
            "pre_post_ln": stability,
            "boundary_note": "激活显存为 CPU 上 saved-for-backward 张量字节数，不等同于 GPU 峰值显存；Pre/Post-LN 对照是同样权重、随机输入下的初始化探针，不代表训练后的梯度行为。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v01/ch05.json", result)
    print(f"[1.5] wrote outputs/v01/ch05.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()