"""5.1 Lab：KV cache 与吞吐估算器 + CPU 标定。

运行：python -m labs.v05.ch01_inference
输出：outputs/v05/ch01.json，plots/v05_ch01_scaling.svg
CPU 预算：≤ 10 分钟。
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from torch import nn

from llmbook.config import GPTConfig
from llmbook.inference.kvcache import kv_cache_bytes
from llmbook.perf.bench import bench_cpu_bandwidth, bench_cpu_matmul
from llmbook.perf.roofline import inference_estimate
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42


def _median(xs):
    import statistics
    return float(statistics.median(xs))


def _measure_tiny_prefill(cfg: GPTConfig, n_in: int, repeat: int = 3) -> float:
    """用 4 层 TransformerEncoderLayer 合成小模型测 prefill 墙钟时间（ms）。"""
    torch.manual_seed(SEED)
    layer = nn.TransformerEncoderLayer(
        d_model=cfg.d_model, nhead=cfg.n_head, dim_feedforward=cfg.d_ff,
        dropout=0.0, activation="relu", batch_first=True, norm_first=True,
    )
    model = nn.TransformerEncoder(layer, num_layers=cfg.n_layer, enable_nested_tensor=False).eval()
    x = torch.randn(1, n_in, cfg.d_model)
    with torch.no_grad():
        _ = model(x)  # 预热
        times = []
        for _ in range(repeat):
            t = time.perf_counter()
            _ = model(x)
            times.append((time.perf_counter() - t) * 1000.0)
    return _median(times)


def main() -> dict:
    t0 = time.perf_counter()

    # ---------- 1. KV cache 公式与教材手算例 ----------
    kv_fp16 = kv_cache_bytes(32, 32, 128, 4096, 4, 2)
    kv_int8 = kv_cache_bytes(32, 32, 128, 4096, 4, 1)
    kv_b1 = kv_cache_bytes(32, 32, 128, 4096, 1, 2)

    # ---------- 2. CPU 标定 ----------
    bw = bench_cpu_bandwidth(gb=0.05, repeat=3)
    mm = bench_cpu_matmul(shape=256, repeat=3)
    measured_bw = float(bw["median_gbps"])
    measured_tflops = float(mm["median_tflops"])

    # ---------- 3. 估算器主结果 ----------
    cfg = GPTConfig(n_layer=4, d_model=128, n_head=4, d_ff=512, vocab_size=1000, max_seq_len=512)
    base = inference_estimate(
        cfg, n_in=256, n_out=64, B=1, dtype_bytes=2,
        bw_gbps=measured_bw, flops_peak_tps=measured_tflops, seed=SEED,
    )

    # 与合成小模型实测时间对比（只作量级检查，不外推大模型）
    tiny_measured_ms = _measure_tiny_prefill(cfg, n_in=256, repeat=3)
    est_prefill_ms = base["ttft_ms_est"]
    err = abs(est_prefill_ms - tiny_measured_ms) / max(tiny_measured_ms, 1e-9)

    # ---------- 4. 扫描 n_in 与 batch ----------
    sweep = []
    for n_in in (64, 128, 256, 512):
        for B in (1, 4):
            est = inference_estimate(
                cfg, n_in=n_in, n_out=64, B=B, dtype_bytes=2,
                bw_gbps=measured_bw, flops_peak_tps=measured_tflops, seed=SEED,
            )
            sweep.append({
                "n_in": n_in, "B": B,
                "kv_cache_bytes": est["kv_cache_bytes"],
                "ai_prefill": est["ai_prefill"],
                "ai_decode": est["ai_decode"],
                "bound_prefill": est["bound_prefill"],
                "bound_decode": est["bound_decode"],
                "ttft_ms_est": est["ttft_ms_est"],
                "tpot_ms_est": est["tpot_ms_est"],
                "tokens_per_s_est": est["tokens_per_s_est"],
            })

    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4))
    for B in (1, 4):
        rows = [r for r in sweep if r["B"] == B]
        ns = [r["n_in"] for r in rows]
        axes[0].plot(ns, [r["ttft_ms_est"] for r in rows], marker="o", label=f"B={B}")
        axes[1].plot(ns, [r["tpot_ms_est"] for r in rows], marker="o", label=f"B={B}")
    axes[0].set_xlabel("n_in")
    axes[0].set_ylabel("TTFT estimate (ms)")
    axes[0].set_title("Prefill TTFT vs context length")
    axes[0].legend()
    axes[0].grid(alpha=0.3)
    axes[1].set_xlabel("n_in")
    axes[1].set_ylabel("TPOT estimate (ms)")
    axes[1].set_title("Decode TPOT vs context length")
    axes[1].legend()
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig_path = plots_dir / "v05_ch01_scaling.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    required_fields = [
        "params_M", "weights_bytes", "kv_cache_bytes", "prefill_flops",
        "decode_flops_per_step", "mem_read_per_step", "ai_prefill", "ai_decode",
        "bound_prefill", "bound_decode", "ttft_ms_est", "tpot_ms_est",
        "tokens_per_s_est", "batch", "seq_len_in", "seq_len_out",
        "dtype_bytes", "bw_gbps", "flops_peak_tps", "seed",
    ]
    missing = [f for f in required_fields if f not in base]
    assertions = [
        {"name": "kv_fp16_example_8GiB", "expected": 8 * 1024**3, "actual": kv_fp16, "passed": kv_fp16 == 8 * 1024**3},
        {"name": "kv_int8_example_4GiB", "expected": 4 * 1024**3, "actual": kv_int8, "passed": kv_int8 == 4 * 1024**3},
        {"name": "kv_scales_with_batch", "expected": "B4 == 4*B1", "actual": [kv_fp16, 4 * kv_b1], "passed": kv_fp16 == 4 * kv_b1},
        {"name": "decode_is_memory_bound", "expected": "memory", "actual": base["bound_decode"], "passed": base["bound_decode"] == "memory"},
        {"name": "prefill_is_compute_bound", "expected": "compute", "actual": base["bound_prefill"], "passed": base["bound_prefill"] == "compute"},
        {"name": "all_contract_fields_present", "expected": "none missing", "actual": missing, "passed": len(missing) == 0},
        {"name": "tokens_per_s_positive", "expected": ">0", "actual": base["tokens_per_s_est"], "passed": base["tokens_per_s_est"] > 0},
        {"name": "est_vs_measured_error_finite", "expected": "finite", "actual": err, "passed": err == err and err >= 0},
    ]
    runtime = time.perf_counter() - t0
    result = {
        "chapter": "5.1",
        "seed": SEED,
        "config": {
            "model": {"n_layer": cfg.n_layer, "d_model": cfg.d_model, "n_head": cfg.n_head,
                      "d_ff": cfg.d_ff, "vocab_size": cfg.vocab_size, "tie_embeddings": cfg.tie_embeddings},
            "base_case": {"n_in": 256, "n_out": 64, "B": 1, "dtype_bytes": 2},
            "kv_example": {"L": 32, "h": 32, "d_h": 128, "n": 4096, "B": 4, "dtype_bytes": 2},
        },
        "metrics": {
            **base,
            "kv_example_fp16_bytes": kv_fp16,
            "kv_example_int8_bytes": kv_int8,
            "measured_bw_gbps": measured_bw,
            "measured_flops_tps": measured_tflops,
            "bench_bw": bw,
            "bench_matmul": mm,
            "tiny_prefill_measured_ms": tiny_measured_ms,
            "est_vs_measured_error": {
                "prefill_abs_rel_error": err,
                "note": "合成 4 层 TransformerEncoderLayer 墙钟时间，仅作量级检查；PyTorch 调度/内核开销与公式模型不同。",
            },
            "sweep": sweep,
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v05/ch01.json", result)
    print(f"[5.1] wrote outputs/v05/ch01.json in {runtime:.3f}s; all_passed={all(a['passed'] for a in assertions)}")
    return result


if __name__ == "__main__":
    main()