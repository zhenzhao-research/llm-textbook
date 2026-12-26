#!/usr/bin/env python3
"""3.6 median 口径敏感性：区分单次冻结运行的 median 与 7 轮 median-per-round。"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from llmbook.config import GPTConfig
from llmbook.perf.roofline import decode_step_estimate, training_step_estimate
from llmbook.utils.jsonio import write_json

MAIN = ROOT / "outputs/v03/ch06.json"
STAB = ROOT / "outputs/v03/ch06_calibration_stability.json"
OUT = ROOT / "outputs/v03/ch06_calibration_sensitivity.json"
DECODE_BATCHES = [1, 2, 4, 8, 16, 32, 64, 128]
DECODE_CONTEXT = 64
DTYPE_BYTES = 2
HEADLINE = (8, 512)
BW_GB = 0.05
PEAK_SHAPE = 128


def _cfg() -> GPTConfig:
    return GPTConfig(
        vocab_size=32000, d_model=768, n_layer=12, n_head=12, d_ff=3072, max_seq_len=1024,
    )


def _sweep(cfg: GPTConfig, peak_tflops: float, bw_gbps: float) -> tuple[list[dict[str, Any]], int | None, dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    first_compute: int | None = None
    for batch in DECODE_BATCHES:
        d = decode_step_estimate(
            cfg, batch, DECODE_CONTEXT, dtype_bytes=DTYPE_BYTES,
            peak_flops=peak_tflops * 1e12, bw=bw_gbps * 1e9,
        )
        rows.append({"batch": batch, "bound": d["bound"], "ai": d["ai"], "est_time_s": d["est_time_s"]})
        if first_compute is None and d["bound"] == "compute":
            first_compute = batch
    est = training_step_estimate(
        cfg, HEADLINE[0], HEADLINE[1], dtype_bytes=DTYPE_BYTES,
        peak_flops=peak_tflops * 1e12, bw=bw_gbps * 1e9,
    )
    return rows, first_compute, est


def _summary(xs: list[float]) -> dict[str, float]:
    return {
        "min": min(xs), "median": statistics.median(xs), "mean": statistics.mean(xs), "max": max(xs),
        "stdev": statistics.stdev(xs) if len(xs) > 1 else 0.0,
    }


def main() -> dict[str, Any]:
    cfg = _cfg()
    main = json.loads(MAIN.read_text(encoding="utf-8"))
    stab = json.loads(STAB.read_text(encoding="utf-8"))
    hw = main["hardware"]

    # (A) 单次冻结运行：peak 口径 vs 同一次运行的 median 口径。
    frozen = {}
    per_setting = [
        ("peak", float(hw["peak_tflops"]), float(hw["bw_gbps_peak"])),
        ("median_frozen_run", float(hw["median_tflops"]), float(hw["bw_gbps_median"])),
    ]
    for label, peak, bw in per_setting:
        rows, first, est = _sweep(cfg, peak, bw)
        frozen[label] = {
            "peak_tflops": peak, "bw_gbps": bw,
            "ridge_point": peak / bw * 1000.0,
            "first_compute_batch": first,
            "decode": rows,
            "headline_est_time_s": est["est_time_s"],
            "headline_bound": est["bound"],
        }

    # (B) 7 轮每轮用“轮内 median matmul / 轮内 median 带宽”重新判定 decode 与 headline。
    med_rounds: list[dict[str, Any]] = []
    for r in stab["rounds"]:
        mt = statistics.median(float(x) for x in r["matmul_samples_tflops"])
        bm = statistics.median(float(x) for x in r["bw_samples_gbps"])
        rows, first, est = _sweep(cfg, mt, bm)
        med_rounds.append({
            "round": r["round"], "median_tflops": mt, "bw_median_gbps": bm,
            "ridge_point": mt / bm * 1000.0,
            "first_compute_batch": first,
            "decode": rows,
            "headline_est_time_s": est["est_time_s"],
        })

    peaks = stab["rounds"]
    peak_firsts = [int(r["first_compute_batch_decode_t64"]) for r in peaks]
    med_firsts = [int(r["first_compute_batch"]) for r in med_rounds]

    def counts(xs: list[int]) -> dict[str, int]:
        return {str(x): xs.count(x) for x in sorted(set(xs))}

    # 合并 14 次判定（7 peak + 7 median-per-round）检查稳健点。
    b4_med = [
        next(x["bound"] for x in r["decode"] if x["batch"] == 4)
        for r in med_rounds
    ]
    b16_med = [
        next(x["bound"] for x in r["decode"] if x["batch"] == 16)
        for r in med_rounds
    ]
    b8_med = [
        next(x["bound"] for x in r["decode"] if x["batch"] == 8)
        for r in med_rounds
    ]
    peak_b4 = [next(x["bound"] for x in r["decode"] if x["batch"] == 4) for r in peaks]
    peak_b8 = [next(x["bound"] for x in r["decode"] if x["batch"] == 8) for r in peaks]
    peak_b16 = [next(x["bound"] for x in r["decode"] if x["batch"] == 16) for r in peaks]
    robust = {
        "median_calibration_first_compute_counts": counts(med_firsts),
        "peak_calibration_first_compute_counts": counts(peak_firsts),
        "median_calibration_batch_bounds": {
            "B4": {b: b4_med.count(b) for b in sorted(set(b4_med))},
            "B8": {b: b8_med.count(b) for b in sorted(set(b8_med))},
            "B16": {b: b16_med.count(b) for b in sorted(set(b16_med))},
        },
        "combined_race_bounds_14_sweeps": {
            "B4": {b: (b4_med + peak_b4).count(b) for b in sorted(set(b4_med + peak_b4))},
            "B8": {b: (b8_med + peak_b8).count(b) for b in sorted(set(b8_med + peak_b8))},
            "B16": {b: (b16_med + peak_b16).count(b) for b in sorted(set(b16_med + peak_b16))},
        },
        "note": "单次冻结 median 脊点 2.663 是低尾样本；7 轮 median-per-round 脊点中位约 6.66，不能把 2.66 当作典型 median。稳健结论是 B4 多为 memory、B16 全为 compute。",
    }

    data = {
        "schema": "llmbook.calib_median_sensitivity.v1",
        "inputs": {
            "main_json": str(MAIN.relative_to(ROOT)),
            "stability_json": str(STAB.relative_to(ROOT)),
            "bw_gb": BW_GB, "matmul_shape": PEAK_SHAPE, "dtype_bytes": DTYPE_BYTES,
            "headline": {"batch": HEADLINE[0], "seq": HEADLINE[1]},
            "decode_context": DECODE_CONTEXT,
        },
        "frozen_single_run": frozen,
        "seven_round_median_calibration": {
            "rounds": med_rounds,
            "ridge_point": _summary([r["ridge_point"] for r in med_rounds]),
            "first_compute_batch": robust["median_calibration_first_compute_counts"],
            "headline_est_time_s": _summary([r["headline_est_time_s"] for r in med_rounds]),
        },
        "seven_round_peak_calibration": {
            "first_compute_batch": robust["peak_calibration_first_compute_counts"],
        },
        "robustness": robust,
        "note": "全部为 CPU 共享主机上的解析/标定敏感性分析；不是 GPU/通信实测。",
    }
    write_json(OUT, data)
    print(f"3.6 median sensitivity done: frozen_median_ridge={frozen['median_frozen_run']['ridge_point']:.4f} "
          f"first={frozen['median_frozen_run']['first_compute_batch']}; "
          f"7round_median_ridge={_summary([r['ridge_point'] for r in med_rounds])['median']:.4f} "
          f"first_counts={robust['median_calibration_first_compute_counts']}")
    return data


if __name__ == "__main__":
    main()