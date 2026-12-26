"""5.6 CPU Lab：端侧小模型延迟/内存实测（合成回退，不下载权重）。

运行：python -m labs.v05.ch06_edge
输出：outputs/v05/ch06.json，plots/v05_ch06_edge.svg
"""

from __future__ import annotations

import resource
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch

from llmbook.inference.edge import kv_cache_bytes, memory_budget
from llmbook.posttrain.sft import TinyCausalLM
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
CTX = [32, 128, 512]


def rss_mb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    torch.set_num_threads(1)
    base_rss = rss_mb()
    model = TinyCausalLM(vocab_size=64, d_model=64, hidden=64).eval()
    n_params = sum(p.numel() for p in model.parameters())
    alloc_rss = rss_mb()
    rows = []
    for seq in CTX:
        x = torch.randint(0, 64, (1, seq))
        # warmup
        with torch.no_grad():
            model(x)
        runs = 10
        ts = time.perf_counter()
        with torch.no_grad():
            for _ in range(runs):
                model(x)
        elapsed = (time.perf_counter() - ts) / runs
        kv = kv_cache_bytes(n_layers=1, d_model=64, seq_len=seq, batch=1, dtype_bytes=2,
                            n_heads=4, n_kv_heads=2)
        budget = memory_budget(n_params, weight_bits=16, kv_bytes=kv, activation_bytes=256 * 1024,
                               runtime_bytes=8 * 1024 * 1024)
        rows.append({
            "seq_len": seq, "kv_bytes": kv, "kv_mb": kv / 1e6,
            "forward_ms": elapsed * 1000.0, "tpot_ms_proxy": elapsed * 1000.0,
            "budget_total_mb": budget["total_bytes"] / 1e6,
            "peak_mem_mb": max(0.0, alloc_rss - base_rss) + budget["total_bytes"] / 1e6,
        })

    model_configs = []
    for params_b in (1.5, 7.0):
        for bits in (4, 16):
            kv = kv_cache_bytes(n_layers=32, d_model=4096 if params_b > 3 else 2048,
                                seq_len=2048, batch=1, dtype_bytes=2, n_heads=32, n_kv_heads=8)
            b = memory_budget(int(params_b * 1e9), weight_bits=bits, kv_bytes=kv,
                              activation_bytes=128 * 1024 * 1024, runtime_bytes=256 * 1024 * 1024,
                              device_memory_bytes=8 * 1024 ** 3)
            model_configs.append({"params_b": params_b, "bits": bits,
                                  "weight_gb": b["weight_bytes"] / 1e9,
                                  "kv_gb": b["kv_bytes"] / 1e9,
                                  "total_gb": b["total_gb"], "fits_8gb": b["fits"]})

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].plot([r["seq_len"] for r in rows], [r["kv_mb"] for r in rows], marker="o", label="KV cache")
    axes[0].plot([r["seq_len"] for r in rows], [r["peak_mem_mb"] for r in rows], marker="s", label="budget total")
    axes[0].set_xscale("log", base=2)
    axes[0].set_xticks(CTX)
    axes[0].set_xticklabels([str(c) for c in CTX])
    axes[0].set_xlabel("context length")
    axes[0].set_ylabel("memory (MB)")
    axes[0].set_title("edge memory budget (synthetic fallback)")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=8)
    axes[1].plot([r["seq_len"] for r in rows], [r["forward_ms"] for r in rows], marker="o")
    axes[1].set_xscale("log", base=2)
    axes[1].set_xticks(CTX)
    axes[1].set_xticklabels([str(c) for c in CTX])
    axes[1].set_xlabel("context length")
    axes[1].set_ylabel("forward latency (ms)")
    axes[1].set_title("CPU forward latency probe")
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig_path = ROOT / "plots/v05_ch06_edge.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    fits = {(c["params_b"], c["bits"]): c["fits_8gb"] for c in model_configs}
    assertions = [
        {"name": "kv_scales_linearly", "expected": "kv(512) / kv(32) == 16",
         "actual": f"{rows[-1]['kv_bytes'] / rows[0]['kv_bytes']:.2f}",
         "passed": bool(abs(rows[-1]["kv_bytes"] / rows[0]["kv_bytes"] - 16.0) < 1e-9)},
        {"name": "long_context_increases_budget", "expected": "budget(512) > budget(32)",
         "actual": f"{rows[-1]['budget_total_mb']:.2f} > {rows[0]['budget_total_mb']:.2f}",
         "passed": bool(rows[-1]["budget_total_mb"] > rows[0]["budget_total_mb"])},
        {"name": "seven_b_4bit_fits_8gb", "expected": "True",
         "actual": str(fits[(7.0, 4)]), "passed": bool(fits[(7.0, 4)])},
        {"name": "seven_b_fp16_does_not_fit_8gb", "expected": "False",
         "actual": str(fits[(7.0, 16)]), "passed": bool(not fits[(7.0, 16)])},
    ]
    data = {
        "chapter": "5.6", "lab": "lab_edge_deploy", "seed": SEED,
        "config": {"ctx_lengths": CTX, "model_params": n_params, "fallback_used": True,
                   "rss_delta_mb": alloc_rss - base_rss, "download_attempted": False},
        "metrics": {"rows": rows, "model_configs": model_configs,
                    "private_deployment_checklist": [
                        "数据不出域：输入/输出/日志是否落盘或回传云端",
                        "模型与适配器来源校验、版本与哈希",
                        "更新通道与回滚责任，离线设备的签名验证",
                        "日志留存、脱敏与访问权限，合规要求按实际法规复核",
                    ]},
        "assertions": assertions,
        "runtime_sec": round(time.perf_counter() - t0, 3),
        "figures": ["plots/v05_ch06_edge.svg"],
    }
    write_json(ROOT / "outputs/v05/ch06.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    print(rows)
    print(model_configs)
    return data


if __name__ == "__main__":
    main()