"""5.5 CPU Lab：单位 token 成本模型、容量规划与压测模板。

运行：python -m labs.v05.ch05_deploy_cost
输出：outputs/v05/ch05.json，plots/v05_ch05_cost.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.inference.cost import capacity_plan, unit_cost
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
HOURS = 24.0
PRICE = 2.0


def main() -> dict:
    t0 = time.perf_counter()
    configs = [
        {"name": "fp16_batch8", "tokens_per_s": 800, "success_rate": 0.98, "retry_rate": 0.02},
        {"name": "int8_batch16", "tokens_per_s": 1600, "success_rate": 0.97, "retry_rate": 0.03},
        {"name": "compiled_batch32", "tokens_per_s": 2400, "success_rate": 0.99, "retry_rate": 0.01},
        {"name": "fp16_batch8_no_quant", "tokens_per_s": 800, "success_rate": 0.98, "retry_rate": 0.15},
    ]
    cost_rows = []
    for cfg in configs:
        tokens = cfg["tokens_per_s"] * 3600.0 * HOURS
        c = unit_cost(int(tokens), HOURS, PRICE, cfg["success_rate"], cfg["retry_rate"])
        cost_rows.append({**cfg, **c})

    peak_arrivals = [0.5, 1.0, 2.0, 4.0]
    tpot_s, avg_out, slo = 0.05, 50, 0.70
    cap_rows = [{"arrival_rate_peak": a,
                 **capacity_plan(a, tpot_s, slo, avg_output_tokens=avg_out)}
                for a in peak_arrivals]
    cap_under = capacity_plan(4.0, tpot_s, slo, replicas=3, avg_output_tokens=avg_out)

    stress_template = {
        "baseline": {"rps_mean": 0.8, "rps_peak": 2.0, "input_len": 512, "output_len": 128},
        "scenarios": [
            {"name": "steady", "concurrency": 16, "duration_min": 20,
             "pass": "TTFT p95 <= 800ms, TPOT p95 <= 80ms, error_rate <= 0.5%"},
            {"name": "burst", "concurrency": 64, "duration_min": 5,
             "pass": "TTFT p95 <= 1500ms, TPOT p95 <= 120ms, error_rate <= 1%"},
            {"name": "long_context", "concurrency": 8, "input_len": 4096, "output_len": 64,
             "pass": "no OOM, TTFT p95 <= 2500ms"},
        ],
        "metrics": ["ttft_p50", "ttft_p95", "tpot_p50", "tpot_p95", "throughput_tokens_s",
                    "error_rate", "gpu_mem_peak", "queue_depth"],
        "rollback_thresholds": {
            "ttft_p95_ms": 1500, "tpot_p95_ms": 120, "error_rate": 0.01,
            "gpu_mem_peak_ratio": 0.95, "action": "halt canary and route traffic to previous version",
        },
    }

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar([r["name"] for r in cost_rows], [r["cost_per_1k_tokens"] for r in cost_rows])
    axes[0].tick_params(axis="x", rotation=20)
    axes[0].set_title("cost per 1k successful output tokens (USD)")
    axes[0].set_ylabel("USD / 1k tokens")
    axes[1].plot([r["arrival_rate_peak"] for r in cap_rows],
                 [r["replicas"] for r in cap_rows], marker="o", label="replicas")
    axes[1].plot([r["arrival_rate_peak"] for r in cap_rows],
                 [r["offered_load"] for r in cap_rows], marker="s", label="offered load")
    axes[1].set_title("capacity plan at SLO=0.70")
    axes[1].set_xlabel("peak arrival rate (req/s)")
    axes[1].set_ylabel("requests / replicas")
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8) if ax is axes[1] else None
    fig.tight_layout()
    fig_path = ROOT / "plots/v05_ch05_cost.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    by_name = {r["name"]: r for r in cost_rows}
    base = by_name["fp16_batch8"]
    quant = by_name["int8_batch16"]
    retry = by_name["fp16_batch8_no_quant"]
    assertions = [
        {"name": "quantization_reduces_unit_cost", "expected": "int8 < fp16",
         "actual": f"{quant['cost_per_1k_tokens']:.3f} < {base['cost_per_1k_tokens']:.3f}",
         "passed": bool(quant["cost_per_1k_tokens"] < base["cost_per_1k_tokens"])},
        {"name": "retries_raise_unit_cost", "expected": "retry15% > retry2%",
         "actual": f"{retry['cost_per_1k_tokens']:.3f} > {base['cost_per_1k_tokens']:.3f}",
         "passed": bool(retry["cost_per_1k_tokens"] > base["cost_per_1k_tokens"])},
        {"name": "capacity_plan_meets_slo", "expected": "all slo_met=true",
         "actual": str([r["slo_met"] for r in cap_rows]),
         "passed": bool(all(r["slo_met"] for r in cap_rows))},
        {"name": "underprovisioned_plan_flags_slo", "expected": "slo_met=false",
         "actual": str(cap_under["slo_met"]), "passed": bool(not cap_under["slo_met"])},
    ]
    data = {
        "chapter": "5.5", "lab": "lab_deploy_cost", "seed": SEED,
        "config": {"hours": HOURS, "hourly_cost": PRICE, "peak_arrivals": peak_arrivals,
                   "tpot_s": tpot_s, "avg_output_tokens": avg_out, "slo": slo},
        "metrics": {"cost_rows": cost_rows, "capacity_rows": cap_rows,
                    "underprovisioned": cap_under, "stress_template": stress_template},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v05_ch05_cost.svg"],
    }
    write_json(ROOT / "outputs/v05/ch05.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for r in cost_rows:
        print(r["name"], round(r["cost_per_1k_tokens"], 4))
    print([(r["arrival_rate_peak"], r["replicas_required"], r["utilization"], r["slo_met"]) for r in cap_rows])
    return data


if __name__ == "__main__":
    main()