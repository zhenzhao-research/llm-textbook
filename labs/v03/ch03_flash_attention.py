"""3.3 Lab：NumPy/PyTorch 分块注意力数值模拟与虚拟访存分析（seed=42，CPU）。

运行：python -m labs.v03.ch03_flash_attention
输出：outputs/v03/ch03.json，plots/v03_ch03_flash_attention.svg
CPU 预算：≤ 6 分钟（本机实测数秒）。

A 类真跑：合成 Q/K/V [B=2,H=4,T=64,d_h=16]，比较全局 softmax、online 分块
（running max/sum/acc）与两遍分块实现；扫描 tile∈{4,8,16,32,64} 记录最大误差、
余弦与 `perf.memory.count_io` 的虚拟 HBM 字节。B 类读码/GPU kernel 不在本 Lab 执行。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.nn.attention import scaled_dot_product_attention, tiled_attention
from llmbook.perf.memory import count_io
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
B, H, T, D_HEAD = 2, 4, 64, 16
TILE_SIZES = [4, 8, 16, 32, 64]
HEADLINE_TILE = 16
DTYPE_BYTES = 4  # float32，便于虚拟 IO 字节与数值误差在同一精度下对照


def _cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(F.cosine_similarity(a.reshape(1, -1), b.reshape(1, -1), dim=-1).item())


def _draw(path: Path, scan: list[dict[str, Any]]) -> None:
    tiles = [r["tile"] for r in scan]
    errs = [max(r["online"]["max_abs_err"], 1e-12) for r in scan]
    io_naive = [r["io_bytes_naive"] / 1024.0 for r in scan]
    io_tiled = [r["io_bytes_tiled"] / 1024.0 for r in scan]
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.8))
    ax = axes[0]
    ax.plot(tiles, errs, marker="o", color="#dc2626")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("tile size")
    ax.set_ylabel("max abs error vs global softmax (log)")
    ax.set_title("Tiled attention numerical parity", fontsize=10.5)
    ax.grid(alpha=0.25, which="both")
    for x, y in zip(tiles, errs):
        ax.annotate(f"{y:.2e}", (x, y), textcoords="offset points", xytext=(0, 8),
                    ha="center", fontsize=7)

    ax = axes[1]
    ax.plot(tiles, io_naive, marker="s", color="#64748b", label="naive (score/prob materialized)")
    ax.plot(tiles, io_tiled, marker="o", color="#2563eb", label="tiled (online, no score HBM roundtrip)")
    ax.set_xscale("log", base=2)
    ax.set_xlabel("tile size")
    ax.set_ylabel("virtual HBM traffic (KiB, B*H, one layer)")
    ax.set_title("Virtual IO vs tile size", fontsize=10.5)
    ax.grid(alpha=0.25, which="both")
    ax.legend(fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    g = torch.Generator().manual_seed(SEED)
    q = torch.randn(B, H, T, D_HEAD, generator=g)
    k = torch.randn(B, H, T, D_HEAD, generator=g)
    v = torch.randn(B, H, T, D_HEAD, generator=g)
    with torch.no_grad():
        ref_out, ref_attn = scaled_dot_product_attention(q, k, v, mask="causal")
        online_headline = tiled_attention(q, k, v, tile=HEADLINE_TILE, online=True)
        two_pass_headline = tiled_attention(q, k, v, tile=HEADLINE_TILE, online=False)

    def metrics(out: torch.Tensor) -> dict[str, float]:
        diff = out - ref_out
        return {
            "max_abs_err": float(diff.abs().max().item()),
            "cosine": _cosine(ref_out, out),
            "mean_abs_err": float(diff.abs().mean().item()),
            "relative_l2_err": float(diff.norm().item() / ref_out.norm().clamp_min(1e-12).item()),
            "finite": bool(torch.isfinite(out).all()),
            "shape": list(out.shape),
        }

    scan: list[dict[str, Any]] = []
    for tile in TILE_SIZES:
        n_tiles = math.ceil(T / tile)
        out_online = tiled_attention(q, k, v, tile=tile, online=True)
        out_two_pass = tiled_attention(q, k, v, tile=tile, online=False)
        io = count_io(
            tile, n_tiles, seq_len=T, n_heads=B * H, d_head=D_HEAD, dtype_bytes=DTYPE_BYTES,
        )
        scan.append({
            "tile": tile,
            "n_tiles": n_tiles,
            "online": metrics(out_online),
            "two_pass": metrics(out_two_pass),
            "online_vs_two_pass_max_abs_diff": float((out_online - out_two_pass).abs().max().item()),
            "io_bytes_naive": io["io_bytes_naive"],
            "io_bytes_tiled": io["io_bytes_tiled"],
            "io_reduction_ratio": io["io_reduction_ratio"],
            "naive_score_traffic_bytes": io["naive_score_traffic_bytes"],
            "tiled_kv_read_bytes": io["tiled_kv_read_bytes"],
            "bytes_breakdown": {
                "q": io["q_bytes"], "k": io["k_bytes"], "v": io["v_bytes"], "out": io["out_bytes"],
            },
        })
    headline = next(r for r in scan if r["tile"] == HEADLINE_TILE)
    full_tile = scan[-1]
    tile_error_raised = False
    try:
        tiled_attention(q, k, v, tile=0)
    except ValueError:
        tile_error_raised = True

    assertions = [
        {
            "name": "tiled_matches_global_softmax",
            "expected": "headline online max_abs_err < 1e-5 and cosine > 0.999999",
            "actual": {"max_abs_err": headline["online"]["max_abs_err"], "cosine": headline["online"]["cosine"]},
            "passed": headline["online"]["max_abs_err"] < 1e-5 and headline["online"]["cosine"] > 0.999999,
        },
        {
            "name": "online_and_two_pass_equivalent",
            "expected": "max_abs_diff < 1e-6 for every tile",
            "actual": {str(r["tile"]): r["online_vs_two_pass_max_abs_diff"] for r in scan},
            "passed": all(r["online_vs_two_pass_max_abs_diff"] < 1e-6 for r in scan),
        },
        {
            "name": "tiled_io_below_naive_for_tile_ge_16",
            "expected": "io_bytes_tiled < io_bytes_naive for every tile >= 16; tiny tiles may pay K/V re-read",
            "actual": {str(r["tile"]): r["io_reduction_ratio"] for r in scan},
            "passed": all(r["io_bytes_tiled"] < r["io_bytes_naive"] for r in scan if r["tile"] >= 16)
            and any(r["io_bytes_tiled"] > r["io_bytes_naive"] for r in scan),
        },
        {
            "name": "tiled_io_decreases_with_tile",
            "expected": "io_bytes_tiled strictly decreasing from tile=4 to tile=64",
            "actual": [r["io_bytes_tiled"] for r in scan],
            "passed": all(scan[i]["io_bytes_tiled"] > scan[i + 1]["io_bytes_tiled"] for i in range(len(scan) - 1)),
        },
        {
            "name": "full_tile_minimum_io_matches_formula",
            "expected": "tile=64 tiled_bytes == Q+K+V+O = 4*B*H*T*d_h*4",
            "actual": full_tile["io_bytes_tiled"],
            "passed": full_tile["io_bytes_tiled"] == 4 * B * H * T * D_HEAD * DTYPE_BYTES,
        },
        {
            "name": "all_outputs_finite_and_invalid_tile_rejected",
            "expected": "every output finite; tile=0 raises ValueError",
            "actual": {"finite": all(r["online"]["finite"] and r["two_pass"]["finite"] for r in scan),
                       "invalid_tile_raised": tile_error_raised},
            "passed": all(r["online"]["finite"] and r["two_pass"]["finite"] for r in scan) and tile_error_raised,
        },
    ]

    plot_rel = "plots/v03_ch03_flash_attention.svg"
    _draw(ROOT / plot_rel, scan)
    runtime = time.perf_counter() - t0
    data = {
        "chapter": "3.3",
        "lab": "flash_attention",
        "seed": SEED,
        "config": {
            "batch": B, "n_heads": H, "seq_len": T, "d_head": D_HEAD,
            "dtype": "float32", "dtype_bytes": DTYPE_BYTES, "causal": True,
            "tile_sizes": TILE_SIZES, "headline_tile": HEADLINE_TILE,
            "io_scope": "B*H heads, one layer; HBM virtual bytes",
            "module": "llmbook.nn.attention.tiled_attention; llmbook.perf.memory.count_io",
        },
        "metrics": {
            "max_abs_err": headline["online"]["max_abs_err"],
            "cosine": headline["online"]["cosine"],
            "io_bytes_naive": headline["io_bytes_naive"],
            "io_bytes_tiled": headline["io_bytes_tiled"],
            "io_reduction_ratio": headline["io_reduction_ratio"],
            "tile_sizes": TILE_SIZES,
            "headline_tile": HEADLINE_TILE,
            "online_vs_two_pass_max_abs_diff": headline["online_vs_two_pass_max_abs_diff"],
            "global_reference": {
                "shape": list(ref_out.shape),
                "finite": bool(torch.isfinite(ref_out).all()),
                "attn_row_sum_max_abs_dev": float((ref_attn.sum(dim=-1) - 1.0).abs().max().item()),
            },
            "tile_scan": scan,
            "boundary_note": (
                "本 Lab 只验证数值等价与虚拟 HBM 字节模型，不运行 CUDA/Triton kernel，"
                "不测 GPU 时延；`count_io` 不折半因果三角、不计 SRAM 内读写与框架开销，"
                "tile 越大 K/V 重读次数越少但片上 score 块越大；本配置下 tile=4/8 的 K/V 重读已超过朴素实现的 score 往返，说明分块不是无条件省 IO，真实硬件需要按 SRAM 容量权衡。"
            ),
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [plot_rel],
    }
    write_json(ROOT / "outputs" / "v03" / "ch03.json", data)
    print(f"3.3 Lab done: tile={HEADLINE_TILE} max_abs_err={headline['online']['max_abs_err']:.3e} "
          f"cosine={headline['online']['cosine']:.9f} io_naive={headline['io_bytes_naive']} "
          f"io_tiled={headline['io_bytes_tiled']} runtime={runtime:.3f}s")
    for r in scan:
        print(f"  tile={r['tile']:2d} n_tiles={r['n_tiles']} err={r['online']['max_abs_err']:.3e} "
              f"cos={r['online']['cosine']:.9f} io_naive={r['io_bytes_naive']} io_tiled={r['io_bytes_tiled']}")
    print("assertions", sum(a["passed"] for a in assertions), "/", len(assertions))
    return data


if __name__ == "__main__":
    main()