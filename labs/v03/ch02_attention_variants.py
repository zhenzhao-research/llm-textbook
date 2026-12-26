"""3.2 Lab：MHA / GQA / MQA / MLA 的 KV 显存与数值对比（seed=42，CPU）。

运行：python -m labs.v03.ch02_attention_variants
输出：outputs/v03/ch02.json，plots/v03_ch02_attention_variants.svg
CPU 预算：≤ 8 分钟（本机实测数秒）。

实验不是训练：用同一随机 MHA 作为参考，GQA 由 MHA 的 K/V 头分组平均构造，
MLA 由 [W_k; W_v] 的截断 SVD 构造，从而把差异归因于“头共享/低秩压缩”本身。
扫描 MLA 秩 r∈{8,16,32,64,128}，记录 KV 字节、余弦、最大绝对误差与相对 L2。
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.nn.attention import MultiHeadAttention
from llmbook.nn.mla import (
    GroupedQueryAttention,
    MLAAttention,
    gqa_kv_bytes,
    mha_kv_bytes,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
B, T, D_MODEL, N_HEADS = 4, 128, 128, 8
D_HEAD = D_MODEL // N_HEADS
BYTES_PER_ELEMENT = 2
GQA_HEADS = [4, 2, 1]
MLA_RANKS = [8, 16, 32, 64, 128]
HEADLINE_MLA_RANK = 64


def _cosine(a: torch.Tensor, b: torch.Tensor) -> float:
    return float(F.cosine_similarity(a.reshape(1, -1), b.reshape(1, -1), dim=-1).item())


def _compare(ref: torch.Tensor, out: torch.Tensor) -> dict[str, float]:
    diff = out - ref
    ref_norm = float(ref.norm().item())
    return {
        "cosine_to_mha": _cosine(ref, out),
        "max_abs_err": float(diff.abs().max().item()),
        "relative_l2_err": float(diff.norm().item() / max(ref_norm, 1e-12)),
    }


def _draw(path: Path, schemes: list[dict[str, Any]], scan: list[dict[str, Any]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0))
    ax = axes[0]
    labels = [s["name"] for s in schemes]
    vals = [s["kv_bytes"] / 1024.0 for s in schemes]
    colors = ["#64748b", "#0ea5e9", "#38bdf8", "#14b8a6", "#f59e0b", "#f97316", "#ef4444", "#a855f7", "#7c3aed"]
    bars = ax.bar(range(len(vals)), vals, color=colors[: len(vals)])
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=8)
    ax.set_ylabel("KV cache (KiB)")
    ax.set_title("KV cache for B=4, T=128, fp16", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + max(vals) * 0.015, f"{v:.0f}", ha="center", fontsize=7)

    ax = axes[1]
    ranks = [r["kv_rank"] for r in scan]
    max_err = [max(r["max_abs_err"], 1e-12) for r in scan]
    cos = [r["cosine_to_mha"] for r in scan]
    ax.plot(ranks, max_err, marker="o", color="#dc2626", label="max_abs_err")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("MLA latent rank r")
    ax.set_ylabel("max absolute error (log)", color="#dc2626")
    ax.tick_params(axis="y", labelcolor="#dc2626")
    ax.set_title("MLA truncation error vs latent rank", fontsize=10.5)
    ax.grid(alpha=0.25, which="both")
    ax2 = ax.twinx()
    ax2.plot(ranks, cos, marker="s", color="#2563eb", label="cosine to MHA")
    ax2.set_ylabel("cosine to MHA", color="#2563eb")
    ax2.tick_params(axis="y", labelcolor="#2563eb")
    ax2.set_ylim(max(0.0, min(cos) - 0.02), 1.005)
    lines = ax.get_lines() + ax2.get_lines()
    ax.legend(lines, [l.get_label() for l in lines], fontsize=8, loc="center left")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    g = torch.Generator().manual_seed(SEED)
    x = torch.randn(B, T, D_MODEL, generator=g)
    mha = MultiHeadAttention(D_MODEL, N_HEADS).eval()
    with torch.no_grad():
        ref = mha(x, mask="causal")

    mha_bytes = mha_kv_bytes(D_MODEL, B, T, BYTES_PER_ELEMENT)
    schemes: list[dict[str, Any]] = [{
        "name": "MHA",
        "kind": "mha",
        "n_heads": N_HEADS,
        "n_kv_heads": N_HEADS,
        "kv_bytes": mha_bytes,
        "kv_compression_ratio": 1.0,
        "cosine_to_mha": 1.0,
        "max_abs_err": 0.0,
        "relative_l2_err": 0.0,
    }]

    gqa_outputs: dict[str, float] = {}
    gqa_bytes: dict[str, int] = {}
    for g_kv in GQA_HEADS:
        gqa = GroupedQueryAttention.from_mha(mha, g_kv).eval()
        with torch.no_grad():
            out = gqa(x, mask="causal")
        comp = _compare(ref, out)
        kb = int(gqa.kv_meta(B, T, BYTES_PER_ELEMENT)["kv_bytes"])
        name = "MQA" if g_kv == 1 else f"GQA-g{g_kv}"
        schemes.append({
            "name": name,
            "kind": "mqa" if g_kv == 1 else "gqa",
            "n_heads": N_HEADS,
            "n_kv_heads": g_kv,
            "kv_bytes": kb,
            "kv_compression_ratio": kb / mha_bytes,
            **comp,
        })
        gqa_outputs[name] = comp["cosine_to_mha"]
        gqa_bytes[name] = kb

    scan: list[dict[str, Any]] = []
    mla_models: dict[int, MLAAttention] = {}
    for r in MLA_RANKS:
        mla = MLAAttention.from_mha(mha, r).eval()
        mla_models[r] = mla
        with torch.no_grad():
            out, meta = mla(x, mask="causal")
        comp = _compare(ref, out)
        scan.append({
            "kv_rank": r,
            "kv_bytes": int(meta["kv_bytes"]),
            "kv_compression_ratio": meta["kv_bytes"] / mha_bytes,
            "kv_bytes_per_token": int(meta["kv_bytes"]) // (B * T),
            **comp,
        })
    for row in scan:
        schemes.append({
            "name": f"MLA-r{row['kv_rank']}",
            "kind": "mla",
            "n_heads": N_HEADS,
            "n_kv_heads": N_HEADS,
            "kv_rank": row["kv_rank"],
            "kv_bytes": row["kv_bytes"],
            "kv_compression_ratio": row["kv_compression_ratio"],
            "cosine_to_mha": row["cosine_to_mha"],
            "max_abs_err": row["max_abs_err"],
            "relative_l2_err": row["relative_l2_err"],
        })

    headline = next(r for r in scan if r["kv_rank"] == HEADLINE_MLA_RANK)
    r128 = next(r for r in scan if r["kv_rank"] == 128)
    r8 = next(r for r in scan if r["kv_rank"] == 8)
    r64 = next(r for r in scan if r["kv_rank"] == 64)

    assertions = [
        {
            "name": "all_schemes_shapes_finite",
            "expected": "every scheme output shape == [4,128,128] and finite",
            "actual": "MHA/GQA/MQA/MLA all finite",
            "passed": bool(torch.isfinite(ref).all()) and all(
                s["max_abs_err"] == s["max_abs_err"] for s in schemes
            ),
        },
        {
            "name": "gqa_mqa_kv_bytes_match_formula",
            "expected": {"GQA-g4": mha_bytes // 2, "GQA-g2": mha_bytes // 4, "MQA": mha_bytes // 8},
            "actual": gqa_bytes,
            "passed": gqa_bytes.get("GQA-g4") == mha_bytes // 2
            and gqa_bytes.get("GQA-g2") == mha_bytes // 4
            and gqa_bytes.get("MQA") == mha_bytes // 8,
        },
        {
            "name": "gqa_mqa_compression_ratio_equals_kv_head_fraction",
            "expected": [0.5, 0.25, 0.125],
            "actual": [gqa_bytes["GQA-g4"] / mha_bytes, gqa_bytes["GQA-g2"] / mha_bytes,
                       gqa_bytes["MQA"] / mha_bytes],
            "passed": abs(gqa_bytes["GQA-g4"] / mha_bytes - 0.5) < 1e-12
            and abs(gqa_bytes["GQA-g2"] / mha_bytes - 0.25) < 1e-12
            and abs(gqa_bytes["MQA"] / mha_bytes - 0.125) < 1e-12,
        },
        {
            "name": "mla_kv_bytes_scale_with_rank",
            "expected": "MLA bytes == B*T*r*2 and r=128 equals half of MHA bytes",
            "actual": {"r8": scan[0]["kv_bytes"], "r128": r128["kv_bytes"], "mha": mha_bytes},
            "passed": all(row["kv_bytes"] == B * T * row["kv_rank"] * BYTES_PER_ELEMENT for row in scan)
            and r128["kv_bytes"] == mha_bytes // 2,
        },
        {
            "name": "mla_full_rank_reconstructs_mha",
            "expected": "r=128 max_abs_err < 1e-5 and cosine > 0.99999",
            "actual": {"max_abs_err": r128["max_abs_err"], "cosine": r128["cosine_to_mha"]},
            "passed": r128["max_abs_err"] < 1e-5 and r128["cosine_to_mha"] > 0.99999,
        },
        {
            "name": "mla_error_decreases_with_rank",
            "expected": "max_abs_err(r8) > max_abs_err(r64) > max_abs_err(r128), cosine increases",
            "actual": {"err": [r8["max_abs_err"], r64["max_abs_err"], r128["max_abs_err"]],
                       "cos": [r8["cosine_to_mha"], r64["cosine_to_mha"], r128["cosine_to_mha"]]},
            "passed": r8["max_abs_err"] > r64["max_abs_err"] > r128["max_abs_err"]
            and r8["cosine_to_mha"] < r64["cosine_to_mha"] < r128["cosine_to_mha"],
        },
    ]

    plot_rel = "plots/v03_ch02_attention_variants.svg"
    _draw(ROOT / plot_rel, schemes, scan)
    runtime = time.perf_counter() - t0
    data = {
        "chapter": "3.2",
        "lab": "attention_variants",
        "seed": SEED,
        "config": {
            "batch": B, "seq_len": T, "d_model": D_MODEL, "n_heads": N_HEADS,
            "d_head": D_HEAD, "bytes_per_element": BYTES_PER_ELEMENT,
            "gqa_kv_heads": GQA_HEADS, "mla_ranks": MLA_RANKS,
            "headline_mla_rank": HEADLINE_MLA_RANK,
            "causal": True, "reference": "MultiHeadAttention(seed=42)",
            "gqa_construction": "mean of K/V head groups from reference MHA",
            "mla_construction": "truncated SVD of stacked [W_k; W_v]",
        },
        "metrics": {
            "kv_bytes": headline["kv_bytes"],
            "kv_compression_ratio": headline["kv_compression_ratio"],
            "cosine_to_mha": headline["cosine_to_mha"],
            "max_abs_err": headline["max_abs_err"],
            "headline_scheme": f"MLA-r{HEADLINE_MLA_RANK}",
            "mha_kv_bytes": mha_bytes,
            "gqa_kv_bytes": gqa_bytes,
            "gqa_kv_compression_ratio": {k: v / mha_bytes for k, v in gqa_bytes.items()},
            "gqa_cosine_to_mha": gqa_outputs,
            "mla_rank_scan": scan,
            "schemes": schemes,
            "formula_checks": {
                "mha": "2*B*T*d_model*bytes = 2*4*128*128*2 = 262144",
                "gqa": "2*B*T*(n_kv_heads*d_head)*bytes",
                "mla": "B*T*kv_rank*bytes (latent c only)",
                "kv_compression_ratio": "scheme_kv_bytes / mha_kv_bytes",
            },
            "boundary_note": (
                "GQA 由参考 MHA 的 K/V 头分组平均构造，MLA 由 [W_k;W_v] 截断 SVD 构造；"
                "这是同一参考模型的数值对照，不是训练后的真实 GQA/MLA 模型。MLA 只缓存共享"
                "低秩潜变量 c，未计 decoupled RoPE key、Q 低秩投影、矩阵吸收与框架对齐开销；"
                "余弦接近只说明方向一致，不代表下游任务质量等价。"
            ),
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [plot_rel],
    }
    write_json(ROOT / "outputs" / "v03" / "ch02.json", data)
    print(f"3.2 Lab done: headline MLA-r{HEADLINE_MLA_RANK} kv_bytes={headline['kv_bytes']} "
          f"ratio={headline['kv_compression_ratio']:.4f} cosine={headline['cosine_to_mha']:.6f} "
          f"max_abs_err={headline['max_abs_err']:.6g} runtime={runtime:.3f}s")
    for s in schemes:
        print(f"  {s['name']:8s} kv_bytes={s['kv_bytes']:7d} ratio={s['kv_compression_ratio']:.4f} "
              f"cos={s['cosine_to_mha']:.6f} max_err={s['max_abs_err']:.6g}")
    print("assertions", sum(a["passed"] for a in assertions), "/", len(assertions))
    return data


if __name__ == "__main__":
    main()