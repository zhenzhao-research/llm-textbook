"""3.6 Lab：Roofline / MFU / 显存与时间估算（seed=42，CPU 标定）。

运行：python -m labs.v03.ch06_roofline
输出：outputs/v03/ch06.json，plots/v03_ch06_roofline.svg
CPU 预算：≤ 8 分钟（本机实测约 1 秒；不训练模型）。

步骤：① 用 12 层 d=768 GPT 配置核算训练步 FLOPs/字节；② 用 `bench_cpu_bandwidth`
与 `bench_cpu_matmul` 标定共享 CPU 的带宽与 fp32 峰值；③ 扫训练 (B,T) 与 decode
batch，记录 AI / bound / attainable MFU / est_time_s；④ 画 roofline 曲线与配置点。
边界：CPU 实测只用于标定当前云主机，不是 GPU 峰值；decode sweep 用 CPU ridge
展示“小 batch 访存受限、大 batch 转向算力受限”，训练估算为解析闭式而非实测训练。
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
from llmbook.perf.bench import bench_cpu_bandwidth, bench_cpu_matmul
from llmbook.perf.flops import roofline
from llmbook.perf.memory import activation_bytes, count_io, kv_bytes, weight_bytes
from llmbook.perf.roofline import (
    decode_step_estimate,
    estimate_intensity,
    roofline_bound,
    training_step_estimate,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
DTYPE_BYTES = 2
PEAK_SHAPE = 128
BW_GB = 0.05
REPEAT = 3
TRAIN_CONFIGS = [(1, 128), (1, 1024), (8, 512), (32, 1024), (64, 1024)]
HEADLINE_TRAIN = (8, 512)
DECODE_BATCHES = [1, 2, 4, 8, 16, 32, 64, 128]
DECODE_CONTEXT = 64


def _draw(path: Path, data: dict[str, Any]) -> None:
    peak = data["hardware"]["peak_flops"]
    bw = data["hardware"]["bw_bytes_per_s"]
    ridge = peak / bw
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0))
    ax = axes[0]
    ai_grid = np.logspace(-2, 4, 400)
    ax.loglog(ai_grid, np.full_like(ai_grid, peak / 1e12), color="#64748b", ls="--", label="peak FLOP/s")
    ax.loglog(ai_grid, ai_grid * bw / 1e12, color="#f97316", ls="-.", label="BW x AI")
    attainable = np.minimum(peak, ai_grid * bw) / 1e12
    ax.loglog(ai_grid, attainable, color="#2563eb", lw=2.2, label="roofline attainable")
    tr_ai = [r["ai"] for r in data["metrics"]["training_configs"]]
    tr_y = [min(peak, r["ai"] * bw) / 1e12 for r in data["metrics"]["training_configs"]]
    ax.scatter(tr_ai, tr_y, marker="s", s=36, color="#16a34a", label="training configs", zorder=5)
    dec_ai = [r["ai"] for r in data["metrics"]["decode_sweep"]]
    dec_y = [min(peak, r["ai"] * bw) / 1e12 for r in data["metrics"]["decode_sweep"]]
    ax.scatter(dec_ai, dec_y, marker="o", s=28, color="#dc2626", label="decode batch sweep", zorder=5)
    ax.axvline(ridge, color="#94a3b8", ls=":", lw=1.2)
    ax.text(ridge * 1.08, min(attainable) * 1.5, f"ridge={ridge:.2f}", fontsize=8, color="#475569")
    ax.set_xlabel("arithmetic intensity (FLOP/byte)")
    ax.set_ylabel("attainable performance (TFLOP/s)")
    ax.set_title("Roofline on the calibrated CPU host", fontsize=10.5)
    ax.grid(alpha=0.25, which="both")
    ax.legend(fontsize=7.5, loc="upper left")

    ax = axes[1]
    batches = [r["batch"] for r in data["metrics"]["decode_sweep"]]
    ais = [r["ai"] for r in data["metrics"]["decode_sweep"]]
    mfus = [r["mfu"] for r in data["metrics"]["decode_sweep"]]
    ax.plot(batches, ais, marker="o", color="#2563eb", label="decode AI")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel(f"decode batch size (context={data['config']['decode_context']})")
    ax.set_ylabel("decode AI (FLOP/byte, log)", color="#2563eb")
    ax.tick_params(axis="y", labelcolor="#2563eb")
    ax.axhline(ridge, color="#dc2626", ls="--", lw=1.2, label=f"ridge={ridge:.2f}")
    ax.grid(alpha=0.25, which="both")
    ax2 = ax.twinx()
    ax2.plot(batches, mfus, marker="s", color="#16a34a", label="attainable MFU")
    ax2.set_ylabel("attainable MFU", color="#16a34a")
    ax2.tick_params(axis="y", labelcolor="#16a34a")
    ax2.set_ylim(0, 1.08)
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [l.get_label() for l in lines], fontsize=7.5, loc="center right")
    ax.set_title("Decode batch sweep: memory -> compute", fontsize=10.5)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    cfg = GPTConfig(
        vocab_size=32000, d_model=768, n_layer=12, n_head=12, d_ff=3072, max_seq_len=1024,
    )
    bw_bench = bench_cpu_bandwidth(gb=BW_GB, repeat=REPEAT)
    mm_bench = bench_cpu_matmul(shape=PEAK_SHAPE, repeat=REPEAT)
    bw_gbps = float(bw_bench["peak_gbps"])
    peak_tflops = float(mm_bench["peak_tflops"])
    bw_bytes = bw_gbps * 1e9
    peak_flops = peak_tflops * 1e12
    ridge = peak_flops / bw_bytes

    training_configs: list[dict[str, Any]] = []
    for batch, seq in TRAIN_CONFIGS:
        est = training_step_estimate(
            cfg, batch, seq, dtype_bytes=DTYPE_BYTES, peak_flops=peak_flops, bw=bw_bytes,
        )
        training_configs.append({
            "batch": batch, "seq_len": seq,
            "ai": est["ai"], "bound": est["bound"], "ridge_point": est["ridge_point"],
            "mfu": est["mfu"], "est_time_s": est["est_time_s"],
            "train_flops": est["train_flops"], "bytes_moved": est["bytes_moved"],
            "mem_weights_bytes": est["mem_weights_bytes"],
            "mem_activations_bytes": est["mem_activations_bytes"],
            "flops_per_token": est["flops_per_token"],
            "compute_time_s": est["compute_time_s"], "memory_time_s": est["memory_time_s"],
        })
    headline = next(r for r in training_configs if (r["batch"], r["seq_len"]) == HEADLINE_TRAIN)

    decode_sweep: list[dict[str, Any]] = []
    for batch in DECODE_BATCHES:
        est = decode_step_estimate(
            cfg, batch, DECODE_CONTEXT, dtype_bytes=DTYPE_BYTES,
            peak_flops=peak_flops, bw=bw_bytes,
        )
        decode_sweep.append({
            "batch": batch, "context_len": DECODE_CONTEXT,
            "ai": est["ai"], "bound": est["bound"], "mfu": est["mfu"],
            "est_time_s": est["est_time_s"], "decode_flops": est["decode_flops"],
            "mem_weights_bytes": est["mem_weights_bytes"],
            "mem_kv_bytes": est["mem_kv_bytes"], "bytes_moved": est["bytes_moved"],
            "ridge_point": est["ridge_point"],
        })

    # 独立小检查：内存闭式与 roofline 边界
    wcheck = weight_bytes(1_000_000, 2)
    acheck = activation_bytes(2, 1, 16, 32, 64, 4, recompute=True)
    kvcheck = kv_bytes(2, 4, 8, 16, 1, 2)
    io_check = count_io(16, 4, seq_len=64, n_heads=4, d_head=16, dtype_bytes=4)
    below = roofline_bound(ridge * 0.5, peak_flops, bw_bytes)
    at_ridge = roofline_bound(ridge, peak_flops, bw_bytes)
    invalid_raised = 0
    for call in (lambda: estimate_intensity(1.0, 0.0), lambda: roofline_bound(-1.0, 1.0, 1.0)):
        try:
            call()
        except ValueError:
            invalid_raised += 1

    assertions = [
        {
            "name": "cpu_bench_positive_and_consistent",
            "expected": "bandwidth and matmul peaks positive, peak >= median",
            "actual": {"bw_peak_gbps": bw_gbps, "bw_median_gbps": bw_bench["median_gbps"],
                       "peak_tflops": peak_tflops, "median_tflops": mm_bench["median_tflops"]},
            "passed": bw_gbps > 0 and peak_tflops > 0
            and bw_bench["peak_gbps"] >= bw_bench["median_gbps"]
            and mm_bench["peak_tflops"] >= mm_bench["median_tflops"],
        },
        {
            "name": "roofline_ridge_and_side_classification",
            "expected": "AI<ridge => memory & MFU<1; AI==ridge => compute & MFU=1",
            "actual": {"ridge": ridge, "below": below["bound"], "at_ridge": at_ridge["bound"],
                       "below_mfu": below["attainable_mfu"], "ridge_mfu": at_ridge["attainable_mfu"]},
            "passed": below["bound"] == "memory" and below["attainable_mfu"] < 1.0
            and at_ridge["bound"] == "compute" and abs(at_ridge["attainable_mfu"] - 1.0) < 1e-12,
        },
        {
            "name": "headline_training_estimate_matches_closed_form",
            "expected": "AI>ridge, compute-bound, MFU=1; est_time == compute_time > memory_time",
            "actual": {"ai": headline["ai"], "ridge": ridge, "bound": headline["bound"],
                       "mfu": headline["mfu"], "est_time_s": headline["est_time_s"]},
            "passed": headline["ai"] > ridge and headline["bound"] == "compute"
            and abs(headline["mfu"] - 1.0) < 1e-12
            and abs(headline["est_time_s"] - headline["compute_time_s"]) < 1e-9
            and headline["compute_time_s"] > headline["memory_time_s"],
        },
        {
            "name": "decode_batch_sweep_crosses_ridge",
            "expected": "batch=1 memory-bound (MFU<1), batch=128 compute-bound (MFU=1), AI increasing",
            "actual": {"b1": decode_sweep[0], "b64": decode_sweep[-1]},
            "passed": decode_sweep[0]["bound"] == "memory" and decode_sweep[0]["mfu"] < 1.0
            and decode_sweep[-1]["bound"] == "compute" and abs(decode_sweep[-1]["mfu"] - 1.0) < 1e-12
            and all(decode_sweep[i]["ai"] < decode_sweep[i + 1]["ai"] for i in range(len(decode_sweep) - 1)),
        },
        {
            "name": "memory_closed_forms",
            "expected": "weight_bytes=2e6; recompute activation=1/4; kv formula; io formula",
            "actual": {"weight": wcheck, "act_recompute_bytes": acheck["bytes"], "kv": kvcheck["bytes"],
                       "io_tiled": io_check["io_bytes_tiled"]},
            "passed": wcheck == 2_000_000
            and acheck["bytes"] == int(round(acheck["elements"] * 2))
            and kvcheck["bytes"] == 2 * 1 * 2 * 16 * 4 * 8 * 2
            and io_check["io_bytes_tiled"] == io_check["q_bytes"] + io_check["out_bytes"] + 4 * (io_check["k_bytes"] + io_check["v_bytes"]),
        },
        {
            "name": "invalid_inputs_rejected",
            "expected": "estimate_intensity(bytes=0) and roofline_bound(ai<0) raise ValueError",
            "actual": invalid_raised,
            "passed": invalid_raised == 2,
        },
    ]

    data = {
        "chapter": "3.6",
        "lab": "roofline_mfu",
        "seed": SEED,
        "config": {
            "vocab_size": 32000, "d_model": 768, "n_layer": 12, "n_head": 12, "d_ff": 3072,
            "max_seq_len": 1024, "dtype_bytes": DTYPE_BYTES, "params": param_count(cfg),
            "train_configs": TRAIN_CONFIGS, "headline_train": list(HEADLINE_TRAIN),
            "decode_batches": DECODE_BATCHES, "decode_context": DECODE_CONTEXT,
            "cpu_bench": {"bandwidth_gb": BW_GB, "matmul_shape": PEAK_SHAPE, "repeat": REPEAT},
        },
        "hardware": {
            "source": "bench_cpu_bandwidth + bench_cpu_matmul on current CPU host (shared VM)",
            "bw_gbps_peak": bw_gbps, "bw_gbps_median": bw_bench["median_gbps"],
            "peak_tflops": peak_tflops, "median_tflops": mm_bench["median_tflops"],
            "bw_bytes_per_s": bw_bytes, "peak_flops": peak_flops, "ridge_point": ridge,
            "cpu_bench_raw": {"bandwidth": bw_bench, "matmul": mm_bench},
            "measured_matmul_mfu_median_over_peak": mm_bench["median_tflops"] / peak_tflops,
        },
        "metrics": {
            "ai": headline["ai"],
            "bound": headline["bound"],
            "mfu": headline["mfu"],
            "est_time_s": headline["est_time_s"],
            "mem_weights": headline["mem_weights_bytes"],
            "mem_activations": headline["mem_activations_bytes"],
            "mem_weights_MB": headline["mem_weights_bytes"] / 1e6,
            "mem_activations_MB": headline["mem_activations_bytes"] / 1e6,
            "headline_train": {"batch": headline["batch"], "seq_len": headline["seq_len"]},
            "training_configs": training_configs,
            "decode_sweep": decode_sweep,
            "decode_b1": decode_sweep[0],
            "decode_b64": next(r for r in decode_sweep if r["batch"] == 64),
            "decode_b128": decode_sweep[-1],
            "ridge_point": ridge,
            "boundary_note": (
                "CPU 实测只标定当前共享云主机（numpy 带宽 + torch fp32 方阵乘峰值），不是 GPU 性能；"
                "峰值采样受调度噪声影响，故同时保留 median。训练时间/内存是解析估算，未实际训练；"
                "激活口径沿用 2.6 的 saved-for-backward 近似，未计优化器状态/通信/碎片；"
                "MFU 是 roofline 可达上界而非实测 MFU。"
            ),
            "formula_notes": {
                "training_flops": "3*B*(2*P*T + 4*L*T^2*d)",
                "training_bytes": "P*dtype_bytes + saved_activations",
                "decode_flops": "2*P*B",
                "decode_bytes": "P*dtype_bytes + 2*B*L*T*h*d_head*dtype_bytes",
                "roofline": "attainable = min(peak_flops, bw*AI); MFU_bound = attainable/peak_flops",
            },
        },
        "assertions": assertions,
        "runtime_sec": time.perf_counter() - t0,
        "figures": [],
    }
    plot_rel = "plots/v03_ch06_roofline.svg"
    _draw(ROOT / plot_rel, data)
    data["figures"] = [plot_rel]
    write_json(ROOT / "outputs" / "v03" / "ch06.json", data)
    print(f"3.6 Lab done: ridge={ridge:.4f} FLOP/B peak={peak_tflops:.4f} TFLOP/s bw={bw_gbps:.2f} GB/s")
    print(f"  headline B={headline['batch']} T={headline['seq_len']} AI={headline['ai']:.1f} "
          f"bound={headline['bound']} mfu={headline['mfu']:.2f} est_time={headline['est_time_s']:.2f}s "
          f"memW={headline['mem_weights_bytes']/1e6:.1f}MB memA={headline['mem_activations_bytes']/1e6:.1f}MB")
    for r in decode_sweep:
        print(f"  decode B={r['batch']:2d} AI={r['ai']:.3f} bound={r['bound']:7s} "
              f"mfu={r['mfu']:.3f} est_time={r['est_time_s']:.4f}s")
    print("assertions", sum(a["passed"] for a in assertions), "/", len(assertions))
    return data


if __name__ == "__main__":
    main()