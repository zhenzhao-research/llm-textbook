"""5.3 CPU Lab：static vs continuous batching 离散事件模拟。

运行：python -m labs.v05.ch03_scheduler
输出：outputs/v05/ch03.json，plots/v05_ch03_scheduler.svg
"""

from __future__ import annotations

import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.inference.scheduler import Request, simulate
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_REQ = 48
BATCH_SIZE = 8
CHUNK = 64
RATES = [0.4, 0.8, 1.6, 3.2]


def make_requests(rate: float, seed: int) -> list[Request]:
    rng = random.Random(seed)
    t = 0.0
    reqs = []
    for i in range(N_REQ):
        t += rng.expovariate(rate)
        n_in = int(rng.choice([32, 64, 128, 256]))
        n_out = int(rng.choice([8, 16, 32, 64, 128]))
        reqs.append(Request(id=i, n_in=n_in, n_out=n_out, arrive_at=round(t, 3)))
    return reqs


def main() -> dict:
    t0 = time.perf_counter()
    grid = []
    for rate in RATES:
        reqs = make_requests(rate, SEED + int(rate * 100))
        for policy in ("static", "continuous"):
            res = simulate(reqs, policy=policy, batch_size=BATCH_SIZE, chunk=CHUNK)
            grid.append({
                "arrival_rate": rate, "policy": policy,
                "ttft_mean": res["ttft_mean"], "ttft_p99": res["ttft_p99"],
                "tpot_mean": res["tpot_mean"], "tokens_per_s": res["tokens_per_s"],
                "utilization": res["utilization"], "preemptions": res["preemptions"],
            })

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for policy, marker in (("static", "o"), ("continuous", "s")):
        rows = [r for r in grid if r["policy"] == policy]
        axes[0].plot([r["arrival_rate"] for r in rows], [r["ttft_p99"] for r in rows],
                     marker=marker, label=policy)
        axes[1].plot([r["arrival_rate"] for r in rows], [r["utilization"] for r in rows],
                     marker=marker, label=policy)
    axes[0].set_title("TTFT p99 vs arrival rate")
    axes[0].set_xlabel("arrival rate (requests / step)")
    axes[0].set_ylabel("TTFT p99 (steps)")
    axes[1].set_title("slot utilization")
    axes[1].set_xlabel("arrival rate (requests / step)")
    axes[1].set_ylabel("utilization")
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v05_ch03_scheduler.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    hi = RATES[-1]
    s_hi = next(r for r in grid if r["arrival_rate"] == hi and r["policy"] == "static")
    c_hi = next(r for r in grid if r["arrival_rate"] == hi and r["policy"] == "continuous")
    assertions = [
        {"name": "continuous_utilization_higher_high_load", "expected": "continuous > static",
         "actual": f"{c_hi['utilization']:.3f} vs {s_hi['utilization']:.3f}",
         "passed": bool(c_hi["utilization"] > s_hi["utilization"])},
        {"name": "continuous_ttft_p99_lower_high_load", "expected": "continuous p99 < static p99",
         "actual": f"{c_hi['ttft_p99']:.2f} < {s_hi['ttft_p99']:.2f}",
         "passed": bool(c_hi["ttft_p99"] < s_hi["ttft_p99"])},
        {"name": "continuous_tokens_throughput_higher", "expected": "continuous > static",
         "actual": f"{c_hi['tokens_per_s']:.3f} vs {s_hi['tokens_per_s']:.3f}",
         "passed": bool(c_hi["tokens_per_s"] > s_hi["tokens_per_s"])},
        {"name": "no_preemptions_in_simulator", "expected": "all zero",
         "actual": str(sorted({r["preemptions"] for r in grid})),
         "passed": bool(all(r["preemptions"] == 0 for r in grid))},
    ]
    data = {
        "chapter": "5.3", "lab": "lab_scheduler_sim", "seed": SEED,
        "config": {"n_requests": N_REQ, "batch_size": BATCH_SIZE, "chunk": CHUNK,
                   "arrival_rates": RATES, "prefill_rate": 128.0,
                   "length_distribution": {"n_in": [32, 64, 128, 256], "n_out": [8, 16, 32, 64, 128]}},
        "metrics": {"grid": grid, "high_load": {"static": s_hi, "continuous": c_hi}},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v05_ch03_scheduler.svg"],
    }
    write_json(ROOT / "outputs/v05/ch03.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for r in grid:
        print(r["arrival_rate"], r["policy"], "ttft", round(r["ttft_mean"], 2), "p99", round(r["ttft_p99"], 2),
              "tps", round(r["tokens_per_s"], 2), "util", round(r["utilization"], 2))
    return data


if __name__ == "__main__":
    main()