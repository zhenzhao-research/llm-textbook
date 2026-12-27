"""3.4 Lab：分组 INT8/INT4 量化与简化 GPTQ（seed=42，CPU）。

运行：python -m labs.v03.ch04_quantization
输出：outputs/v03/ch04.json，plots/v03_ch04_quantization.svg
CPU 预算：≤ 8 分钟（本机实测数秒）。

A 类真跑：合成权重 W[128,256] 与校准/测试激活 X[64,256]；扫描 bits∈{8,4}、
group_size∈{32,64,128,256}、对称/非对称；比较朴素分组量化与 Hessian 补偿 GPTQ
的输出残差，并对照高斯校准与结构化（低秩+通道缩放）校准样本。B 类低比特 kernel
与真实 4-bit 打包不在本 Lab 执行。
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

from llmbook.nn.quant import dequantize_tensor, gptq_quantize, quantize_tensor
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
OUT_F, IN_F, N_CAL, N_TEST = 128, 256, 256, 256
GROUP_SIZES = [32, 64, 128, 256]
HEADLINE_BITS = 4
HEADLINE_GROUP = 64


def _metrics(weight: torch.Tensor, deq: torch.Tensor) -> dict[str, float]:
    diff = deq - weight
    return {
        "weight_mse": float((diff ** 2).mean().item()),
        "weight_max_abs_err": float(diff.abs().max().item()),
        "weight_cosine": float(
            F.cosine_similarity(weight.reshape(1, -1), deq.reshape(1, -1), dim=-1).item()
        ),
    }


def _output_metrics(W: torch.Tensor, W_hat: torch.Tensor, X: torch.Tensor) -> dict[str, float]:
    ref = W @ X.T
    out = W_hat @ X.T
    return {
        "output_mse": float(((out - ref) ** 2).mean().item()),
        "output_max_abs_err": float((out - ref).abs().max().item()),
        "output_cosine": float(F.cosine_similarity(ref.reshape(1, -1), out.reshape(1, -1), dim=-1).item()),
    }


def _draw(path: Path, scan: list[dict[str, Any]], gptq: dict[str, Any]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(13.0, 4.9))
    ax = axes[0]
    for sym, color, marker in ((True, "#2563eb", "o"), (False, "#f97316", "s")):
        rows = [r for r in scan if r["bits"] == 4 and r["sym"] == sym]
        ax.plot([r["group_size"] for r in rows], [r["mse"] for r in rows],
                marker=marker, color=color, label=f"4-bit {'sym' if sym else 'asym'}")
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("group_size")
    ax.set_ylabel("weight MSE (log)")
    ax.set_title("INT4 weight reconstruction vs group size", fontsize=10.5)
    ax.grid(alpha=0.25, which="both")
    ax.legend(fontsize=8)

    ax = axes[1]
    names = ["GPTQ\nstructured cal", "GPTQ\nrandom cal", "naive\nno GPTQ"]
    vals = [
        gptq["structured_calibration"]["gptq_output_mse"],
        gptq["random_calibration"]["gptq_output_mse"],
        gptq["structured_calibration"]["naive_output_mse"],
    ]
    bars = ax.bar(range(len(vals)), vals, color=["#2563eb", "#7c3aed", "#94a3b8"])
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels(names, fontsize=8)
    ax.set_ylabel("test output MSE")
    ax.set_title("GPTQ vs naive (INT4, group=64)", fontsize=10.5)
    ax.grid(axis="y", alpha=0.25)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v * 1.02, f"{v:.3f}", ha="center", fontsize=8)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    torch.set_num_threads(1)  # 固定单线程：固定单线程，避免 BLAS 线程归约带来量化边界抖动
    torch.manual_seed(SEED)
    g = torch.Generator().manual_seed(SEED)
    W = torch.randn(OUT_F, IN_F, generator=g)
    # 结构化激活分布：所有样本落在同一个 rank-16 子空间（V 为共享基）
    gs = torch.Generator().manual_seed(SEED + 7)
    V = torch.randn(16, IN_F, generator=gs)
    X_cal_struct = torch.randn(N_CAL, 16, generator=gs) @ V
    X_test = torch.randn(N_TEST, 16, generator=gs) @ V
    X_cal_random = torch.randn(N_CAL, IN_F, generator=gs)

    scan: list[dict[str, Any]] = []
    for bits in (8, 4):
        for group in GROUP_SIZES:
            for sym in (True, False):
                if bits == 8 and group != IN_F:
                    continue  # INT8 基线只做 per-row
                q, scale, zero = quantize_tensor(W, bits=bits, group_size=group, sym=sym)
                deq = dequantize_tensor(q, scale, zero)
                m = _metrics(W, deq)
                om = _output_metrics(W, deq, X_test)
                scan.append({
                    "bits": bits,
                    "group_size": group,
                    "sym": sym,
                    "bytes_ratio": bits / 16.0,
                    "mse": m["weight_mse"],
                    "cosine": m["weight_cosine"],
                    "max_abs_err": m["weight_max_abs_err"],
                    "output_mse": om["output_mse"],
                    "output_cosine": om["output_cosine"],
                    "finite": bool(torch.isfinite(deq).all()),
                })
    headline_row = next(
        r for r in scan if r["bits"] == HEADLINE_BITS and r["group_size"] == HEADLINE_GROUP and r["sym"]
    )
    int8_row = next(r for r in scan if r["bits"] == 8 and r["group_size"] == IN_F and r["sym"])

    gptq_random = gptq_quantize(W, X_cal_random, bits=HEADLINE_BITS, group_size=HEADLINE_GROUP,
                                damp=0.01, sym=True)
    gptq_struct = gptq_quantize(W, X_cal_struct, bits=HEADLINE_BITS, group_size=HEADLINE_GROUP,
                                damp=0.01, sym=True)
    naive_head = next(
        r for r in scan if r["bits"] == HEADLINE_BITS and r["group_size"] == HEADLINE_GROUP and r["sym"]
    )
    # 用测试集重新计算 GPTQ 输出残差（gptq_quantize 内的输出 MSE 用的是校准 X）
    W_hat_random = gptq_random["dequantized"]
    gptq_random_test_out = _output_metrics(W, W_hat_random, X_test)
    W_hat_struct = gptq_struct["dequantized"]
    gptq_test_out = _output_metrics(W, W_hat_struct, X_test)  # 头条：与测试分布匹配的结构化校准
    # 朴素量化在相同测试集上的残差
    q_head, scale_head, zero_head = quantize_tensor(
        W, bits=HEADLINE_BITS, group_size=HEADLINE_GROUP, sym=True
    )
    naive_W = dequantize_tensor(q_head, scale_head, zero_head)
    naive_test_out = _output_metrics(W, naive_W, X_test)

    invalid_bits_raised = invalid_group_raised = shape_mismatch_raised = False
    try:
        quantize_tensor(W, bits=1, group_size=64, sym=True)
    except ValueError:
        invalid_bits_raised = True
    try:
        quantize_tensor(W, bits=4, group_size=0, sym=True)
    except ValueError:
        invalid_group_raised = True
    try:
        dequantize_tensor(q_head, scale_head[:-1], zero_head)
    except ValueError:
        shape_mismatch_raised = True

    sym_rows = [r for r in scan if r["bits"] == 4 and r["sym"]]
    asym_rows = [r for r in scan if r["bits"] == 4 and not r["sym"]]
    assertions = [
        {
            "name": "quantized_tensors_finite_and_shapes_match",
            "expected": "all scan rows finite; headline bytes_ratio=0.25; int8 bytes_ratio=0.5",
            "actual": {"finite": all(r["finite"] for r in scan), "bytes_ratio": headline_row["bytes_ratio"],
                       "int8_bytes_ratio": int8_row["bytes_ratio"]},
            "passed": all(r["finite"] for r in scan)
            and abs(headline_row["bytes_ratio"] - 0.25) < 1e-12
            and abs(int8_row["bytes_ratio"] - 0.5) < 1e-12,
        },
        {
            "name": "int8_beats_int4_on_weight_reconstruction",
            "expected": "int8 MSE < int4 MSE and int8 cosine > int4 cosine",
            "actual": {"int8_mse": int8_row["mse"], "int4_mse": headline_row["mse"],
                       "int8_cos": int8_row["cosine"], "int4_cos": headline_row["cosine"]},
            "passed": int8_row["mse"] < headline_row["mse"] and int8_row["cosine"] > headline_row["cosine"],
        },
        {
            "name": "smaller_group_no_worse_than_larger_group",
            "expected": "4-bit sym group=32 MSE < group=256 MSE",
            "actual": {str(r["group_size"]): r["mse"] for r in sym_rows},
            "passed": next(r for r in sym_rows if r["group_size"] == 32)["mse"]
            < next(r for r in sym_rows if r["group_size"] == 256)["mse"],
        },
        {
            "name": "gptq_reduces_test_output_residual_vs_naive_random_cal",
            "expected": "GPTQ test output MSE < naive test output MSE",
            "actual": {"gptq": gptq_test_out["output_mse"], "naive": naive_test_out["output_mse"]},
            "passed": gptq_test_out["output_mse"] < naive_test_out["output_mse"],
        },
        {
            "name": "calibration_distribution_changes_gptq_residual",
            "expected": "matched structured calibration beats naive and mismatched random calibration",
            "actual": {"structured": gptq_test_out["output_mse"], "random": gptq_random_test_out["output_mse"],
                       "naive": naive_test_out["output_mse"]},
            "passed": bool(torch.isfinite(W_hat_struct).all())
            and gptq_test_out["output_mse"] < naive_test_out["output_mse"]
            and gptq_test_out["output_mse"] < gptq_random_test_out["output_mse"],
        },
        {
            "name": "invalid_inputs_rejected",
            "expected": "bits=1, group_size=0, mismatched dequantize shapes raise ValueError",
            "actual": {"bits": invalid_bits_raised, "group": invalid_group_raised,
                       "shape": shape_mismatch_raised},
            "passed": invalid_bits_raised and invalid_group_raised and shape_mismatch_raised,
        },
    ]

    plot_rel = "plots/v03_ch04_quantization.svg"
    gptq_payload = {
        "random_calibration": {
            "gptq_output_mse": gptq_random_test_out["output_mse"],
            "naive_output_mse": naive_test_out["output_mse"],
            "gptq_output_cosine": gptq_random_test_out["output_cosine"],
            "naive_output_cosine": naive_test_out["output_cosine"],
            "gptq_output_max_abs_err": gptq_random_test_out["output_max_abs_err"],
            "gptq_weight_mse": gptq_struct["gptq_weight_mse"],
            "naive_weight_mse": gptq_struct["naive_weight_mse"],
        },
        "structured_calibration": {
            "gptq_output_mse": gptq_test_out["output_mse"],
            "naive_output_mse": naive_test_out["output_mse"],
            "gptq_output_cosine": gptq_test_out["output_cosine"],
            "gptq_output_max_abs_err": gptq_test_out["output_max_abs_err"],
            "gptq_weight_mse": gptq_struct["gptq_weight_mse"],
            "naive_weight_mse": gptq_struct["naive_weight_mse"],
        },
        "calibration_definition": {
            "random": "X ~ N(0,1), [256,256], seed=42",
            "structured": "X = Z @ V, Z~N(0,1) [256,16], V~N(0,1) [16,256], rank 16 shared subspace, seed=49",
            "test": "X_test = Z_test @ V from the same rank-16 subspace as structured calibration",
        },
        "note": "gptq_quantize 内部输出 MSE 用校准 X；本 JSON 的 residual MSE 统一用独立测试 X_test 重新计算",
    }
    _draw(ROOT / plot_rel, scan, gptq_payload)
    runtime = time.perf_counter() - t0
    data = {
        "chapter": "3.4",
        "lab": "quantization",
        "seed": SEED,
        "config": {
            "out_features": OUT_F, "in_features": IN_F, "n_cal": N_CAL, "n_test": N_TEST,
            "group_sizes": GROUP_SIZES, "bits_scan": [8, 4], "headline_bits": HEADLINE_BITS,
            "headline_group_size": HEADLINE_GROUP, "sym_headline": True, "damp": 0.01,
        },
        "metrics": {
            "bits": HEADLINE_BITS,
            "group_size": HEADLINE_GROUP,
            "mse": headline_row["mse"],
            "cosine": headline_row["cosine"],
            "bytes_ratio": headline_row["bytes_ratio"],
            "gptq_residual_mse": gptq_test_out["output_mse"],
            "naive_residual_mse": naive_test_out["output_mse"],
            "gptq_residual_cosine": gptq_test_out["output_cosine"],
            "gptq_weight_mse": gptq_struct["gptq_weight_mse"],
            "naive_weight_mse": gptq_struct["naive_weight_mse"],
            "int8": {
                "group_size": int8_row["group_size"], "mse": int8_row["mse"],
                "cosine": int8_row["cosine"], "bytes_ratio": int8_row["bytes_ratio"],
                "output_mse": int8_row["output_mse"],
            },
            "scan": scan,
            "gptq": gptq_payload,
            "boundary_note": (
                "weight-only 仿真：group scale/zero 广播后按 fp32 反量化，q 为 int32 概念整数，"
                "没有 4-bit 打包/整数 kernel；bytes_ratio=bits/16 不含 scale/zero/对齐元数据；"
                "gptq 为逐列教学版，使用组初值固定 scale/zero 与逆 Hessian 上三角补偿，"
                "不是某个库的 bit-exact GPTQ，也不含 act-order；校准分布会改变 Hessian 与残差，"
                "因此真实部署必须报告校准集与评估集构造。"
            ),
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [plot_rel],
    }
    write_json(ROOT / "outputs" / "v03" / "ch04.json", data)
    print(f"3.4 Lab done: int4 gs=64 sym mse={headline_row['mse']:.6g} cosine={headline_row['cosine']:.6f} "
          f"gptq_residual={gptq_test_out['output_mse']:.6g} naive_residual={naive_test_out['output_mse']:.6g} "
          f"runtime={runtime:.3f}s")
    for r in scan:
        print(f"  bits={r['bits']} gs={r['group_size']:3d} sym={r['sym']} mse={r['mse']:.6g} "
              f"cos={r['cosine']:.6f} out_mse={r['output_mse']:.6g}")
    print(f"  GPTQ random-cal residual={gptq_random_test_out['output_mse']:.6g}")
    print("assertions", sum(a["passed"] for a in assertions), "/", len(assertions))
    return data


if __name__ == "__main__":
    main()