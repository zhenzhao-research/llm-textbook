"""5.4 CPU Lab：推理并行策略估算（TP/PP/副本/EP 路由量级）。

运行：python -m labs.v05.ch04_distributed
输出：outputs/v05/ch04.json，plots/v05_ch04_parallel.svg
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from llmbook.perf.parallel import (
    compare_strategies,
    estimate_comm_tp,
    estimate_kv_transfer,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
CFG = {
    "n_layers": 48, "d_model": 4096, "params": 6 * 48 * 4096 * 4096,
    "dtype_bytes": 2, "batch": 8, "seq_len": 1,
    "kv_bytes": 2 * 8 * 1 * 48 * 4096 * 2,
}


def main() -> dict:
    t0 = time.perf_counter()
    runs = []
    for ws in (2, 4, 8):
        res = compare_strategies(CFG, ws)
        res["world_size"] = ws
        # EP 路由：稠密教学近似（每层 dispatch+combine）
        res["ep_comm_bytes_per_step"] = 2.0 * CFG["batch"] * CFG["seq_len"] * CFG["d_model"] * \
            CFG["dtype_bytes"] * (ws - 1) / ws * CFG["n_layers"]
        runs.append(res)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    names = ["tp", "pp", "replica"]
    width = 0.25
    xs = [2, 4, 8]
    for i, name in enumerate(names):
        axes[0].bar([x + (i - 1) * width for x in xs],
                    [r["strategies"][name]["mem_per_replica_gb"] for r in runs],
                    width=width, label=name)
        axes[1].plot(xs, [r["strategies"][name]["comm_bytes_per_step"] / 1e6 for r in runs],
                     marker="o", label=name)
    axes[0].set_title("memory per replica (GB, teaching estimate)")
    axes[0].set_xlabel("world size")
    axes[0].set_ylabel("GB")
    axes[1].set_title("communication per decode step (MB)")
    axes[1].set_xlabel("world size")
    axes[1].set_ylabel("MB")
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig_path = ROOT / "plots/v05_ch04_parallel.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    r8 = runs[-1]
    tp8 = r8["strategies"]["tp"]
    pp8 = r8["strategies"]["pp"]
    rep8 = r8["strategies"]["replica"]
    assertions = [
        {"name": "tp_reduces_memory", "expected": "tp mem < replica mem",
         "actual": f"{tp8['mem_per_replica_gb']:.3f} < {rep8['mem_per_replica_gb']:.3f}",
         "passed": bool(tp8["mem_per_replica_gb"] < rep8["mem_per_replica_gb"])},
        {"name": "tp_comm_grows_with_degree", "expected": "ws8 > ws2",
         "actual": f"{runs[-1]['strategies']['tp']['comm_bytes_per_step']:.0f} > {runs[0]['strategies']['tp']['comm_bytes_per_step']:.0f}",
         "passed": bool(runs[-1]["strategies"]["tp"]["comm_bytes_per_step"] > runs[0]["strategies"]["tp"]["comm_bytes_per_step"])},
        {"name": "pp_efficiency_proxy_below_one", "expected": "< 1.0",
         "actual": f"{pp8['efficiency_proxy']:.3f}", "passed": bool(pp8["efficiency_proxy"] < 1.0)},
        {"name": "kv_transfer_scales_with_replicas", "expected": "ratio == ws-1",
         "actual": f"{r8['kv_transfer_all_replicas']['transfer_ratio_to_one_replica']:.1f}",
         "passed": bool(abs(r8["kv_transfer_all_replicas"]["transfer_ratio_to_one_replica"] - 7.0) < 1e-9)},
    ]
    data = {
        "chapter": "5.4", "lab": "lab_distributed_inference", "seed": SEED,
        "config": {**CFG, "world_sizes": [2, 4, 8]},
        "metrics": {"runs": runs, "tp_comm_world8": estimate_comm_tp(8, CFG["d_model"], CFG["n_layers"], 2, 8, 1),
                    "kv_transfer_world8": estimate_kv_transfer(8, CFG["kv_bytes"])},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v05_ch04_parallel.svg"],
    }
    write_json(ROOT / "outputs/v05/ch04.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for r in runs:
        print(r["world_size"], {k: (round(v["mem_per_replica_gb"], 2), round(v["comm_bytes_per_step"]/1e6, 2)) for k, v in r["strategies"].items()})
    return data


if __name__ == "__main__":
    main()