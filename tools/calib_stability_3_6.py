#!/usr/bin/env python3
"""3.6 标定稳定性：多轮 CPU 带宽/算力标定与 headline 估算分布。"""
from __future__ import annotations

import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.config import GPTConfig
from llmbook.perf.bench import bench_cpu_bandwidth, bench_cpu_matmul
from llmbook.perf.roofline import decode_step_estimate, training_step_estimate
from llmbook.utils.jsonio import write_json

OUT = ROOT / "outputs/v03/ch06_calibration_stability.json"
ROUNDS = 7
REPEAT = 5
BW_GB = 0.05
PEAK_SHAPE = 128
DTYPE_BYTES = 2
HEADLINE = (8, 512)
DECODE_BATCHES = [1, 2, 4, 8, 16, 32, 64, 128]
DECODE_CONTEXT = 64


def _stats(xs: list[float]) -> dict[str, float]:
    return {
        "min": min(xs),
        "median": statistics.median(xs),
        "mean": statistics.mean(xs),
        "max": max(xs),
        "stdev": statistics.stdev(xs) if len(xs) > 1 else 0.0,
        "cv": (statistics.stdev(xs) / statistics.mean(xs)) if len(xs) > 1 and statistics.mean(xs) else 0.0,
    }


def main() -> dict[str, Any]:
    cfg = GPTConfig(
        vocab_size=32000, d_model=768, n_layer=12, n_head=12, d_ff=3072, max_seq_len=1024,
    )
    rounds: list[dict[str, Any]] = []
    for r in range(1, ROUNDS + 1):
        bw = bench_cpu_bandwidth(gb=BW_GB, repeat=REPEAT)
        mm = bench_cpu_matmul(shape=PEAK_SHAPE, repeat=REPEAT)
        bw_gbps = float(bw["peak_gbps"])
        peak_tflops = float(mm["peak_tflops"])
        ridge = peak_tflops / bw_gbps * 1000.0  # TFLOP/s / (GB/s) = 1000 FLOP/B
        peak_flops = peak_tflops * 1e12
        bw_bytes = bw_gbps * 1e9
        est = training_step_estimate(
            cfg, HEADLINE[0], HEADLINE[1], dtype_bytes=DTYPE_BYTES,
            peak_flops=peak_flops, bw=bw_bytes,
        )
        dec = []
        for batch in DECODE_BATCHES:
            d = decode_step_estimate(
                cfg, batch, DECODE_CONTEXT, dtype_bytes=DTYPE_BYTES,
                peak_flops=peak_flops, bw=bw_bytes,
            )
            dec.append({"batch": batch, "bound": d["bound"], "ai": d["ai"], "est_time_s": d["est_time_s"]})
        first_compute = next((x["batch"] for x in dec if x["bound"] == "compute"), None)
        rounds.append({
            "round": r,
            "bw_gbps_median": float(bw["median_gbps"]),
            "bw_gbps_peak": bw_gbps,
            "bw_samples_gbps": bw["samples_gbps"],
            "peak_tflops": peak_tflops,
            "median_tflops": float(mm["median_tflops"]),
            "matmul_samples_tflops": mm["samples_tflops"],
            "ridge_point": ridge,
            "headline_est_time_s": est["est_time_s"],
            "headline_compute_time_s": est["compute_time_s"],
            "headline_memory_time_s": est["memory_time_s"],
            "headline_bound": est["bound"],
            "first_compute_batch_decode_t64": first_compute,
            "decode": dec,
        })

    def col(key: str) -> list[float]:
        return [float(x[key]) for x in rounds]

    summary = {
        "rounds": ROUNDS,
        "repeat_per_round": REPEAT,
        "total_bw_samples": ROUNDS * REPEAT,
        "total_matmul_samples": ROUNDS * REPEAT,
        "bw_gbps_peak": _stats(col("bw_gbps_peak")),
        "bw_gbps_median": _stats(col("bw_gbps_median")),
        "peak_tflops": _stats(col("peak_tflops")),
        "median_tflops": _stats(col("median_tflops")),
        "ridge_point": _stats(col("ridge_point")),
        "headline_est_time_s": _stats(col("headline_est_time_s")),
        "first_compute_batch_counts": {
            str(b): sum(1 for x in rounds if x["first_compute_batch_decode_t64"] == b)
            for b in sorted({x["first_compute_batch_decode_t64"] for x in rounds})
        },
    }
    data = {
        "schema": "llmbook.calib_stability.v1",
        "calibration": {"bw_gb": BW_GB, "matmul_shape": PEAK_SHAPE, "dtype_bytes": DTYPE_BYTES,
                        "headline_batch": HEADLINE[0], "headline_seq": HEADLINE[1],
                        "decode_context": DECODE_CONTEXT},
        "summary": summary,
        "rounds": rounds,
        "note": "CPU 共享主机标定会受负载影响；本表给出 7 轮稳定性区间，不替代 GPU 实测。",
    }
    write_json(OUT, data)
    print(f"3.6 calibration stability done: rounds={ROUNDS}, ridge={summary['ridge_point']['median']:.4f} "
          f"[{summary['ridge_point']['min']:.4f},{summary['ridge_point']['max']:.4f}], "
          f"est={summary['headline_est_time_s']['median']:.3f}s")
    return data


if __name__ == "__main__":
    main()
