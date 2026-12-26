"""卷 3 卷末项目：7B 级稠密 Transformer 训练/推理方案设计。

运行：python -m projects.v03_7b_design.run_project
输出：projects/v03_7b_design/results.json
      projects/v03_7b_design/figure.svg
说明：复用 llmbook 的 config / perf.memory / perf.roofline 模块；不训练模型。
参考加速器参数（A100-80GB 级：fp16 dense 312 TFLOP/s、HBM 2039 GB/s、80 GB）
是显式声明的设计假设，不是本机实测；所有时间均为解析上/下界，不是 benchmark。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.config import GPTConfig, param_count
from llmbook.nn.mla import gqa_kv_bytes, mha_kv_bytes
from llmbook.perf.memory import activation_bytes, weight_bytes
from llmbook.perf.roofline import (
    decode_step_estimate,
    estimate_intensity,
    roofline_bound,
    training_step_estimate,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = Path(__file__).resolve().parent
SEED = 42

# 显式设计假设（不是本机实测；fp16 dense tensor peak / HBM2e / 80GB）
REF = {
    "name": "A100-80GB-class reference accelerator (illustrative, not measured)",
    "peak_flops": 312.0e12,
    "bw_bytes_per_s": 2039.0e9,
    "hbm_bytes": 80.0e9,
    "dtype_bytes": 2,
    "workspace_reserve_bytes": 2.0e9,
}

# 7B 方案配置：Llama 式 decoder-only，RoPE + SwiGLU + RMSNorm + tied embedding
CFG = GPTConfig(
    vocab_size=32000, d_model=4096, n_layer=32, n_head=32, d_ff=12288, max_seq_len=32768,
)
L, D, H, D_FF, V = CFG.n_layer, CFG.d_model, CFG.n_head, CFG.d_ff, CFG.vocab_size
D_HEAD = D // H
P = param_count(CFG)
KV_LAYOUTS = {
    "mha": {"n_kv_heads": H, "kv_rank": None, "rope_key_dim": 0},
    "gqa_g4": {"n_kv_heads": 4, "kv_rank": None, "rope_key_dim": 0},
    "mla_r512": {"n_kv_heads": None, "kv_rank": 512, "rope_key_dim": 0},
    "mla_r512_rope64": {"n_kv_heads": None, "kv_rank": 512, "rope_key_dim": 64},
}

TRAIN_TOKENS = 1_000_000_000_000
MICRO_BATCH = 1
TRAIN_SEQ = 4096
GLOBAL_BATCH_TOKENS = 1_048_576
PLANNED_MFU = 0.40
CONSERVATIVE_MFU = 0.35
CLUSTER_GPUS = 1024
FSDP_SHARDS = 8
TOKEN_SCENARIOS = [200_000_000_000, 1_000_000_000_000, 2_000_000_000_000]
INFER_CONTEXTS = [2048, 8192, 32768]
INFER_BATCHES = [1, 16, 64]


def gb(n: float) -> float:
    return round(float(n) / 1e9, 4)


def kv_per_sequence(layout: str, seq_len: int, dtype_bytes: int = 2) -> int:
    """单条序列、全部层的 KV 字节（mha/gqa 复用 llmbook.nn.mla，MLA 按 3.2 口径）。"""
    spec = KV_LAYOUTS[layout]
    if layout == "mha":
        per_layer = mha_kv_bytes(D, 1, seq_len, dtype_bytes)
    elif spec["n_kv_heads"] is not None:
        per_layer = gqa_kv_bytes(D, H, spec["n_kv_heads"], 1, seq_len, dtype_bytes)
    else:
        per_layer = 1 * seq_len * (spec["kv_rank"] + spec["rope_key_dim"]) * dtype_bytes
    return int(L * per_layer)


def decode_variant(layout: str, batch: int, context: int) -> dict[str, Any]:
    kv_one = kv_per_sequence(layout, context)
    kv_total = kv_one * batch
    w = weight_bytes(P, 2)
    mem_bytes = float(w + kv_total)
    flops = float(2 * P * batch)  # 与 3.6 decode_step_estimate 同口径（略去 attention）
    flops_attn = float(batch * (2 * P + 4 * L * context * D))
    ai = estimate_intensity(flops, mem_bytes)
    rf = roofline_bound(ai, REF["peak_flops"], REF["bw_bytes_per_s"])
    compute_t = flops / REF["peak_flops"]
    memory_t = mem_bytes / REF["bw_bytes_per_s"]
    est_t = max(compute_t, memory_t)
    return {
        "layout": layout, "batch": batch, "context_len": context,
        "kv_per_sequence_bytes": kv_one, "kv_total_bytes": kv_total,
        "kv_total_gb": gb(kv_total), "bytes_moved": mem_bytes,
        "bytes_gb": gb(mem_bytes), "decode_flops": flops,
        "decode_flops_attention_aware": flops_attn,
        "attention_flop_share": (flops_attn - flops) / flops_attn,
        "ai": ai, "bound": rf["bound"], "attainable_mfu": rf["attainable_mfu"],
        "compute_time_s": compute_t, "memory_time_s": memory_t,
        "est_time_s": est_t, "aggregate_tokens_per_s": batch / est_t,
    }


def capacity_max_batch(layout: str, context: int) -> int:
    usable = REF["hbm_bytes"] - weight_bytes(P, 2) - REF["workspace_reserve_bytes"]
    return int(usable // kv_per_sequence(layout, context))


def build_figure(results: dict[str, Any], path: Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.9))
    ax = axes[0]
    names = list(KV_LAYOUTS)
    labels = ["MHA", "GQA-g4", "MLA-r512", "MLA-r512+RoPE64"]
    colors = ["#dc2626", "#2563eb", "#16a34a", "#7c3aed"]
    ctx = results["inference"]["headline_context"]
    kv_gb = [kv_per_sequence(n, ctx) / 1e9 for n in names]
    max_batch = [capacity_max_batch(n, ctx) for n in names]
    x = np.arange(len(names))
    bars = ax.bar(x, kv_gb, color=colors, alpha=0.85)
    for b, v in zip(bars, kv_gb):
        ax.text(b.get_x() + b.get_width() / 2, v * 1.03, f"{v:.2f} GB", ha="center", fontsize=8)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8.5)
    ax.set_yscale("log")
    ax.set_ylabel("KV cache per sequence (GB, log)")
    ax.set_title(f"KV per sequence at context={ctx}", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25, which="both")
    for i, mb in enumerate(max_batch):
        ax.text(i, kv_gb[i] * 2.2, f"max B≈{mb}", ha="center", fontsize=7.5, color="#334155")

    ax = axes[1]
    for name, label, color in zip(names, labels, colors):
        rows = results["inference"]["batch_curves"][name]
        bs = [r["batch"] for r in rows]
        ts = [r["est_time_s"] * 1e3 for r in rows]
        ax.plot(bs, ts, marker="o", color=color, label=label)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("decode batch size (context=8192)")
    ax.set_ylabel("estimated decode step time (ms, log)")
    ax.set_title("Decode latency vs batch: KV layout comparison", fontsize=10.5)
    ax.grid(alpha=0.25, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    peak, bw, hbm = REF["peak_flops"], REF["bw_bytes_per_s"], REF["hbm_bytes"]
    ridge = peak / bw
    weights_bytes = weight_bytes(P, 2)

    # ---- 训练：roofline + 时间/算力预算 ----
    micro = training_step_estimate(
        CFG, MICRO_BATCH, TRAIN_SEQ, dtype_bytes=2, peak_flops=peak, bw=bw,
    )
    tokens_per_micro = MICRO_BATCH * TRAIN_SEQ
    micro_steps = int(round(TRAIN_TOKENS / tokens_per_micro))
    grad_accum = GLOBAL_BATCH_TOKENS // tokens_per_micro
    total_train_flops = micro["train_flops"] * micro_steps
    gpu_seconds_peak = total_train_flops / peak
    gpu_years_peak = gpu_seconds_peak / (365.25 * 86400)
    gpu_years_mfu = gpu_years_peak / PLANNED_MFU
    gpu_years_cons = gpu_years_peak / CONSERVATIVE_MFU
    days_cluster_mfu = gpu_seconds_peak / PLANNED_MFU / CLUSTER_GPUS / 86400
    days_cluster_cons = gpu_seconds_peak / CONSERVATIVE_MFU / CLUSTER_GPUS / 86400
    token_scenarios = []
    for tok in TOKEN_SCENARIOS:
        steps = int(round(tok / tokens_per_micro))
        flops = micro["train_flops"] * steps
        gyr = flops / peak / (365.25 * 86400) / PLANNED_MFU
        token_scenarios.append({
            "tokens": tok, "tokens_per_param": tok / P,
            "total_train_flops": flops,
            "gpu_years_at_40pct_mfu": gyr,
            "days_on_1024_gpus_at_40pct_mfu": gyr * 365.25 / CLUSTER_GPUS,
        })

    # ---- 训练显存账（单卡不切分 -> 8 路 FSDP/ZeRO-3） ----
    act_full = activation_bytes(L, MICRO_BATCH, TRAIN_SEQ, D, D_FF, H, recompute=False)
    act_recomp = activation_bytes(L, MICRO_BATCH, TRAIN_SEQ, D, D_FF, H, recompute=True)
    states_bytes = P * (2 + 2 + 4 + 4 + 4)  # fp16 weight/grad + fp32 master + Adam m/v
    head_no_attn_per_layer = MICRO_BATCH * TRAIN_SEQ * (8 * D + 4 * D_FF)
    act_no_attn_recomp_bytes = int(round(0.25 * 2 * (L * head_no_attn_per_layer + 2 * MICRO_BATCH * TRAIN_SEQ * D)))
    unsharded_full = weights_bytes + act_full["bytes"] + states_bytes
    unsharded_recomp = weights_bytes + act_recomp["bytes"] + states_bytes
    fsdp_state_per_gpu = (weights_bytes + states_bytes) / FSDP_SHARDS
    fsdp_total_per_gpu = fsdp_state_per_gpu + act_recomp["bytes"]
    fsdp_total_flash = fsdp_state_per_gpu + act_no_attn_recomp_bytes

    # ---- 推理：KV 布局、容量、decode roofline ----
    headline_context = 8192
    variants = {}
    for layout in KV_LAYOUTS:
        kv_one = kv_per_sequence(layout, headline_context)
        variants[layout] = {
            "kv_per_sequence_bytes": kv_one,
            "kv_per_sequence_gb": gb(kv_one),
            "max_batch_fit_80gb": capacity_max_batch(layout, headline_context),
            "kv_reduction_vs_mha": kv_per_sequence("mha", headline_context) / kv_one,
        }
    batch_curves = {}
    for layout in KV_LAYOUTS:
        batch_curves[layout] = [decode_variant(layout, b, headline_context) for b in [1, 16, 64]]
    context_scan = []
    for ctx in INFER_CONTEXTS:
        for layout in ("mha", "gqa_g4", "mla_r512"):
            row = decode_variant(layout, 1, ctx)
            context_scan.append({
                "context_len": ctx, "layout": layout,
                "kv_per_sequence_gb": gb(kv_per_sequence(layout, ctx)),
                "max_batch_fit_80gb": capacity_max_batch(layout, ctx),
                "decode_ai_b1": row["ai"], "est_time_ms_b1": row["est_time_s"] * 1e3,
                "bound": row["bound"],
            })
    base_decode = decode_step_estimate(
        CFG, 1, headline_context, dtype_bytes=2, peak_flops=peak, bw=bw,
    )

    checks = [
        ("param_count_matches_7b_class", 6.5e9 <= P <= 7.5e9, {"params": P}),
        ("training_micro_step_is_compute_bound", micro["bound"] == "compute" and micro["ai"] > ridge,
         {"ai": micro["ai"], "ridge": ridge, "bound": micro["bound"]}),
        ("unsharded_training_memory_exceeds_80gb", unsharded_recomp > hbm,
         {"unsharded_recomp_gb": gb(unsharded_recomp), "hbm_gb": gb(hbm)}),
        ("fsdp8_with_recompute_fits_80gb", fsdp_total_per_gpu < hbm,
         {"fsdp8_recomp_gb": gb(fsdp_total_per_gpu), "hbm_gb": gb(hbm)}),
        ("kv_reduction_exact_for_gqa_g4", abs(variants["gqa_g4"]["kv_reduction_vs_mha"] - 8.0) < 1e-12,
         {"reduction": variants["gqa_g4"]["kv_reduction_vs_mha"]}),
        ("gqa64_fits_80gb_but_mha_does_not",
         variants["gqa_g4"]["max_batch_fit_80gb"] >= 64 and variants["mha"]["max_batch_fit_80gb"] < 64,
         {"max_batch_mha": variants["mha"]["max_batch_fit_80gb"],
          "max_batch_gqa": variants["gqa_g4"]["max_batch_fit_80gb"]}),
        ("decode_memory_bound_all_variants_at_8k", all(
            row["bound"] == "memory" for rows in batch_curves.values() for row in rows),
         {"max_ai": max(row["ai"] for rows in batch_curves.values() for row in rows), "ridge": ridge}),
        ("gqa_faster_than_mha_at_batch1_8k",
         batch_curves["gqa_g4"][0]["est_time_s"] < batch_curves["mha"][0]["est_time_s"],
         {"mha_s": batch_curves["mha"][0]["est_time_s"], "gqa_s": batch_curves["gqa_g4"][0]["est_time_s"]}),
        ("mla_most_kv_efficient", variants["mla_r512"]["kv_per_sequence_bytes"]
         < variants["gqa_g4"]["kv_per_sequence_bytes"] < variants["mha"]["kv_per_sequence_bytes"],
         {"mha": variants["mha"]["kv_per_sequence_bytes"],
          "gqa": variants["gqa_g4"]["kv_per_sequence_bytes"],
          "mla": variants["mla_r512"]["kv_per_sequence_bytes"]}),
    ]
    assertions = [{"name": n, "passed": bool(ok), "actual": a} for n, ok, a in checks]

    results: dict[str, Any] = {
        "project": "vol03_7b_design", "seed": SEED,
        "reference_hardware": {
            **REF, "ridge_point": ridge,
            "note": "假设的 A100-80GB 级参考加速器；不是本机实测，不是采购建议",
        },
        "model": {
            "n_layer": L, "d_model": D, "n_head": H, "d_head": D_HEAD, "d_ff": D_FF,
            "vocab_size": V, "max_seq_len": CFG.max_seq_len, "tie_embeddings": True,
            "params": P, "weights_fp16_gb": gb(weights_bytes),
            "tokens_per_param_at_1t": TRAIN_TOKENS / P,
        },
        "training": {
            "tokens": TRAIN_TOKENS, "micro_batch": MICRO_BATCH, "seq_len": TRAIN_SEQ,
            "tokens_per_micro": tokens_per_micro, "micro_steps": micro_steps,
            "global_batch_tokens": GLOBAL_BATCH_TOKENS, "grad_accum": grad_accum,
            "micro_step": {k: micro[k] for k in (
                "train_flops", "bytes_moved", "ai", "bound", "mfu", "compute_time_s",
                "memory_time_s", "est_time_s", "ridge_point", "mem_weights_bytes",
                "mem_activations_bytes", "flops_per_token")},
            "total_train_flops": total_train_flops,
            "gpu_years_at_peak": gpu_years_peak,
            "gpu_years_at_40pct_mfu": gpu_years_mfu,
            "gpu_years_at_35pct_mfu": gpu_years_cons,
            "cluster_gpus": CLUSTER_GPUS,
            "days_on_cluster_at_40pct_mfu": days_cluster_mfu,
            "days_on_cluster_at_35pct_mfu": days_cluster_cons,
            "token_scenarios": token_scenarios,
        },
        "memory": {
            "activation_full_bytes": act_full["bytes"], "activation_full_gb": gb(act_full["bytes"]),
            "activation_recompute_bytes": act_recomp["bytes"],
            "activation_recompute_gb": gb(act_recomp["bytes"]),
            "activation_recompute_no_attention_score_bytes": act_no_attn_recomp_bytes,
            "activation_recompute_no_attention_score_gb": gb(act_no_attn_recomp_bytes),
            "optimizer_grad_states_bytes": states_bytes,
            "optimizer_grad_states_gb": gb(states_bytes),
            "unsharded_full_gb": gb(unsharded_full),
            "unsharded_recomp_gb": gb(unsharded_recomp),
            "fsdp_shards": FSDP_SHARDS,
            "fsdp_state_per_gpu_gb": gb(fsdp_state_per_gpu),
            "fsdp_total_per_gpu_recompute_gb": gb(fsdp_total_per_gpu),
            "fsdp_total_per_gpu_flash_recompute_gb": gb(fsdp_total_flash),
            "note": "states=16B/param（fp16权重2+梯度2+fp32主权重4+Adam m/v 8）；激活公式含T^2项，FlashAttention会消除score项但本账保守未消除，仅另列no-attention-score下界",
        },
        "inference": {
            "headline_context": headline_context,
            "variants_8k": variants,
            "batch_curves": batch_curves,
            "context_scan": context_scan,
            "decode_step_estimate_check_b1_8k": base_decode,
            "note": "decode flops=2PB 与3.6同口径；attention-aware flops 另列，T=8192 时 attention 项约占 23.2%，但全部变体仍 memory-bound；MLA 为简化潜变量口径，rope64 列加回64维RoPE key，不含对齐/元数据",
        },
        "design_choices": {
            "training": "8-way FSDP/ZeRO-3 + activation checkpointing + FlashAttention + 1M-token global batch grad accumulation；40% MFU 假设下 1024 卡约 4.5 天",
            "inference_baseline": "GQA-g4：KV 降为 MHA 的 1/8，8K 下单序列 0.537GB，80GB 可容纳 batch≈64–118；B=64 步时≈23.8ms（理论），较 MHA 的 141.8ms 低约 6 倍，且 MHA 在 B=64 放不下",
            "inference_optional": "MLA-r512：KV 为 MHA 的 1/16（简化 latent），B=64 步时≈15.4ms，但需 decoupled RoPE/矩阵吸收工程与质量验证，作为二期选项",
        },
        "assertions": assertions,
        "runtime_sec": time.perf_counter() - t0,
    }
    write_json(OUT_DIR / "results.json", results)
    build_figure(results, OUT_DIR / "figure.svg")
    print("project vol03_7b_design done:", round(results["runtime_sec"], 3), "s")
    print("params", P, "ridge", round(ridge, 2), "train_ai", round(micro["ai"], 2))
    print("mha/gqa/mla kv GB @8k:", variants["mha"]["kv_per_sequence_gb"], variants["gqa_g4"]["kv_per_sequence_gb"], variants["mla_r512"]["kv_per_sequence_gb"])
    print("times ms B64:", {k: round(v[2]["est_time_s"] * 1e3, 3) for k, v in batch_curves.items()})
    print("days 1024@40%:", round(days_cluster_mfu, 2), "unsharded_recomp GB:", round(gb(unsharded_recomp), 2), "fsdp8 GB:", round(gb(fsdp_total_per_gpu), 2))
    print("assertions", sum(a["passed"] for a in assertions), "/", len(assertions))
    return results


if __name__ == "__main__":
    main()
