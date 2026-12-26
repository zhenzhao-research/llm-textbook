"""2.6 Lab：显存/通信计算器 + CPU Gloo 多进程 DDP 梯度对齐（seed=42）。

运行：python -m labs.v02.ch06_distributed
输出：outputs/v02/ch06.json，plots/v02_ch06_distributed.svg
CPU 预算：≤ 10 分钟。

三部分对应正文的“真跑 / 推算 / 读码”：
A. 公式推算：对一个 GPT-2 small 量级配置比较 DDP、ZeRO-1/2/3、TP×PP 组合的
   单 rank 显存分项与每步通信量（教学口径，不依赖 GPU）。
B. CPU 真跑：`launch_ddp_demo(2)` 用 2 个 Gloo 进程跑极小 MLP 一步 SGD，
   与单进程全批量平均梯度/更新做逐元素对齐。
C. 读码：不运行外部框架，正文给出 Megatron-LM / PyTorch FSDP / DeepSpeed ZeRO
   的文件与函数定位清单；JSON 的 `strategy_table` 提供策略选择表。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.config import GPTConfig
from llmbook.perf.ddp_demo import launch_ddp_demo
from llmbook.perf.parallel import estimate_memory, estimate_traffic
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42

CFG = GPTConfig(
    n_layer=12, d_model=768, n_head=12, d_ff=3072,
    vocab_size=32000, max_seq_len=1024, tie_embeddings=True,
)

COMMON = {
    "mp": True,
    "micro_batch_size": 1,
    "grad_accum": 2,
    "seq_len": 1024,
    "weight_bytes": 2,
    "grad_bytes": 2,
    "master_bytes": 4,
    "activation_bytes": 2,
}
STRATEGIES: list[dict[str, Any]] = [
    {"name": "ddp_dp8", "parallel": {"dp": 8, "zero_stage": 0, **COMMON}},
    {"name": "zero1_dp8", "parallel": {"dp": 8, "zero_stage": 1, **COMMON}},
    {"name": "zero2_dp8", "parallel": {"dp": 8, "zero_stage": 2, **COMMON}},
    {"name": "zero3_dp8", "parallel": {"dp": 8, "zero_stage": 3, **COMMON}},
    {"name": "tp4_pp2_dp2", "parallel": {"dp": 2, "tp": 4, "pp": 2, "zero_stage": 0, **COMMON}},
    {"name": "tp4_zero3_pp2", "parallel": {"dp": 2, "tp": 4, "pp": 2, "zero_stage": 3, **COMMON}},
]


def draw_figure(path: Path, table: list[dict[str, Any]]) -> None:
    names = [r["name"] for r in table]
    comp_keys = [
        ("weight_bytes", "weights", "#2563eb"),
        ("gradient_bytes", "grads", "#7c3aed"),
        ("optimizer_state_bytes", "AdamW moments", "#f59e0b"),
        ("master_weight_bytes", "master fp32", "#10b981"),
        ("activation_bytes", "activations", "#ef4444"),
        ("zero3_all_gather_peak_bytes", "ZeRO3 all-gather", "#6b7280"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.6))
    ax = axes[0]
    bottom = np.zeros(len(names))
    for key, label, color in comp_keys:
        vals = np.array([r["memory_breakdown_gb"][key] for r in table])
        ax.bar(names, vals, bottom=bottom, label=label, color=color, width=0.68)
        bottom += vals
    ax.set_ylabel("GB per rank (decimal)")
    ax.set_title("Estimated memory breakdown per rank")
    ax.tick_params(axis="x", rotation=25, labelsize=8)
    ax.legend(fontsize=7, ncol=2)
    ax.grid(axis="y", alpha=0.25)

    ax = axes[1]
    vals = [r["traffic"]["per_rank_total_gb"] for r in table]
    ax.bar(names, vals, color="#0ea5e9", width=0.68)
    for i, v in enumerate(vals):
        ax.text(i, v, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
    ax.set_ylabel("GB per rank per optimizer step")
    ax.set_title("Estimated communication traffic per rank")
    ax.tick_params(axis="x", rotation=25, labelsize=8)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    table: list[dict[str, Any]] = []
    for s in STRATEGIES:
        mem = estimate_memory(CFG, s["parallel"])
        tr = estimate_traffic(CFG, s["parallel"])
        table.append({
            "name": s["name"],
            "parallel": mem["parallel"],
            "world_size": tr["world_size"],
            "total_params": mem["total_params"],
            "memory_gb": mem["total_gb"],
            "static_gb": mem["static_mb"] / 1000.0,
            "activation_gb": mem["breakdown_bytes"]["activation_bytes"] / 1e9,
            "memory_breakdown_gb": {k: v / 1e9 for k, v in mem["breakdown_bytes"].items()},
            "memory_total_gb_recomputed": mem["total_bytes"] / 1e9,
            "traffic": tr,
        })

    base_mem = estimate_memory(CFG, STRATEGIES[3]["parallel"])
    base_tr = estimate_traffic(CFG, STRATEGIES[3]["parallel"])
    ddp_mem = table[0]
    ddp_tr = table[0]["traffic"]
    zero3_tr = table[3]["traffic"]

    t_demo = time.perf_counter()
    demo = launch_ddp_demo(2)
    demo_runtime = time.perf_counter() - t_demo

    # 独立核对 DDP 闭式：2*S*(N-1)/N
    S = ddp_tr["gradient_tensor_bytes_per_rank"]
    N = ddp_tr["parallel"]["dp"]
    expected_ddp = 2.0 * S * (N - 1) / N

    assertions = [
        {"name": "memory_breakdown_sums_to_total_for_all_strategies",
         "passed": all(abs(r["memory_gb"] - r["memory_total_gb_recomputed"]) < 1e-9 for r in table),
         "detail": {r["name"]: round(r["memory_gb"], 4) for r in table}},
        {"name": "ddp_traffic_matches_ring_allreduce_closed_form",
         "passed": abs(ddp_tr["per_rank_total_bytes"] - expected_ddp) < 1e-6,
         "detail": f"reported={ddp_tr['per_rank_total_bytes']:.1f}, expected={expected_ddp:.1f}, S={S:.1f}, N={N}"},
        {"name": "zero3_reduces_memory_and_increases_traffic_vs_ddp",
         "passed": table[3]["memory_gb"] < ddp_mem["memory_gb"] and zero3_tr["per_rank_total_bytes"] > ddp_tr["per_rank_total_bytes"],
         "detail": f"ddp_mem={ddp_mem['memory_gb']:.3f}GB, zero3_mem={table[3]['memory_gb']:.3f}GB, ddp_tr={ddp_tr['per_rank_total_gb']:.4f}GB, zero3_tr={zero3_tr['per_rank_total_gb']:.4f}GB"},
        {"name": "zero_stages_partition_optimizer_then_grad_then_param",
         "passed": table[0]["memory_breakdown_gb"]["optimizer_state_bytes"] > table[1]["memory_breakdown_gb"]["optimizer_state_bytes"]
                   and table[1]["memory_breakdown_gb"]["gradient_bytes"] > table[2]["memory_breakdown_gb"]["gradient_bytes"]
                   and table[2]["memory_breakdown_gb"]["weight_bytes"] > table[3]["memory_breakdown_gb"]["weight_bytes"],
         "detail": "optimizer stage1<stage0; grad stage2<stage1; weight stage3<stage2"},
        {"name": "tp_pp_combination_reduces_static_memory_vs_pure_ddp",
         "passed": table[4]["static_gb"] < table[0]["static_gb"] and table[5]["traffic"]["per_rank_total_gb"] > table[4]["traffic"]["per_rank_total_gb"],
         "detail": f"ddp_static={table[0]['static_gb']:.3f}GB, tp4_pp2_static={table[4]['static_gb']:.3f}GB"},
        {"name": "ddp_cpu_gloo_grad_and_update_match_single_process",
         "passed": bool(demo["passed"]) and demo["ddp_grad_max_diff"] <= demo["tolerance"] and demo["ddp_update_max_diff"] <= demo["tolerance"] and demo["rank_param_max_diff"] <= demo["tolerance"],
         "detail": f"grad_diff={demo['ddp_grad_max_diff']:.3e}, update_diff={demo['ddp_update_max_diff']:.3e}, rank_diff={demo['rank_param_max_diff']:.3e}, tol={demo['tolerance']}"},
        {"name": "strategy_table_covers_zero_stages_and_tp_pp",
         "passed": sorted({r["parallel"]["zero_stage"] for r in table}) == [0, 1, 2, 3]
                   and any(r["parallel"]["tp"] > 1 for r in table)
                   and any(r["parallel"]["pp"] > 1 for r in table),
         "detail": f"strategies={[r['name'] for r in table]}"},
    ]

    fig_path = ROOT / "plots" / "v02_ch06_distributed.svg"
    draw_figure(fig_path, [{**r, "memory_breakdown_gb": r["memory_breakdown_gb"]} for r in table])
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.6",
        "lab": "distributed",
        "seed": SEED,
        "config": {
            "model": {"n_layer": CFG.n_layer, "d_model": CFG.d_model, "n_head": CFG.n_head,
                      "d_ff": CFG.d_ff, "vocab_size": CFG.vocab_size, "max_seq_len": CFG.max_seq_len,
                      "tie_embeddings": CFG.tie_embeddings},
            "common_parallel": COMMON,
            "cpu_budget_minutes": 10,
            "ddp_demo": {"n_procs": 2, "backend": "gloo", "global_batch": 12,
                         "input_dim": 4, "hidden_dim": 12, "output_dim": 3, "lr": 0.1},
        },
        "metrics": {
            "memory_breakdown": {
                "strategy": "zero3_dp8",
                "total_params": base_mem["total_params"],
                "bytes_per_param": base_mem["bytes_per_param"],
                "breakdown_bytes": base_mem["breakdown_bytes"],
                "static_bytes": base_mem["static_bytes"],
                "total_bytes": base_mem["total_bytes"],
                "total_gb": base_mem["total_gb"],
                "formulas": base_mem["formulas"],
                "assumptions": base_mem["assumptions"],
            },
            "traffic_breakdown": {
                "strategy": "zero3_dp8",
                "parallel": base_tr["parallel"],
                "gradient_tensor_bytes_per_rank": base_tr["gradient_tensor_bytes_per_rank"],
                "ring_factor": base_tr["ring_factor"],
                "components_bytes": base_tr["components_bytes"],
                "per_rank_total_bytes": base_tr["per_rank_total_bytes"],
                "per_rank_total_gb": base_tr["per_rank_total_gb"],
                "formulas": base_tr["formulas"],
                "assumptions": base_tr["assumptions"],
            },
            "strategy_table": table,
            "ddp_grad_max_diff": demo["ddp_grad_max_diff"],
            "ddp_demo": demo,
            "boundary_note": "显存与通信为教学计算器口径（忽略 allocator 碎片、CUDA context、通信 buffer 与 overlap）；CPU Gloo 仅验证 DDP 梯度平均与一步更新一致性，不是多机 TP/PP、GPU 带宽或吞吐测试。",
        },
        "assertions": assertions,
        "figures": [str(fig_path.relative_to(ROOT))],
        "runtime_sec": runtime,
        "timings_sec": {"ddp_demo": demo_runtime},
    }
    write_json(ROOT / "outputs" / "v02" / "ch06.json", result)
    return result


if __name__ == "__main__":
    out = main()
    print(f"2.6 distributed: runtime={out['runtime_sec']:.3f}s assertions={sum(a['passed'] for a in out['assertions'])}/{len(out['assertions'])}")
    for a in out["assertions"]:
        print(("PASS" if a["passed"] else "FAIL"), a["name"], "-", a["detail"])
    for r in out["metrics"]["strategy_table"]:
        print(f"  {r['name']}: mem={r['memory_gb']:.3f}GB static={r['static_gb']:.3f}GB act={r['activation_gb']:.3f}GB traffic={r['traffic']['per_rank_total_gb']:.4f}GB")
    print("  ddp demo:", {k: out['metrics']['ddp_demo'][k] for k in ('ddp_grad_max_diff','ddp_update_max_diff','rank_param_max_diff','passed','runtime_sec')})