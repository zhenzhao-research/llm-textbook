"""0.1 Lab：SVD 低秩压缩与 LoRA 误差（CPU，seed=42）。

运行：python -m labs.v00.ch01_lowrank
输出：outputs/v00/ch01.json
图：plots/v00_ch01_singular_spectrum.svg、plots/v00_ch01_lowrank_error.svg
CPU 预算：≤ 2 分钟。

数据构造：128×128 合成矩阵，前 16 个奇异方向强（线性谱 1.5..12），
其余维度叠加 sigma=0.02 的高斯噪声；不下载数据。
LoRA 口径：lora_error_by_rank 对每个 rank 取 alpha=rank（缩放 alpha/rank=1），
因此 BA 与秩 r 截断重构在浮点误差内一致；另做 rank=4、alpha=4 与 alpha=8
的线性缩放对照，并记录 lora_alpha=16.0（对应真实秩 16）。
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.foundations.linalg import lora_decompose, reconstruction_error, svd_low_rank
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
SHAPE = (128, 128)
TRUE_RANK = 16
NOISE_STD = 0.02
RANKS = [1, 4, 16, 32]
CURVE_RANKS = list(range(1, 65))
LORA_ALPHA = 16.0


def make_synthetic_weight(seed: int = SEED, shape: tuple[int, int] = SHAPE,
                          true_rank: int = TRUE_RANK, noise_std: float = NOISE_STD) -> np.ndarray:
    """生成低秩信号 + 小高斯噪声的合成权重矩阵。"""
    rng = np.random.default_rng(seed)
    m, n = shape
    q_left, _ = np.linalg.qr(rng.normal(size=(m, m)))
    q_right, _ = np.linalg.qr(rng.normal(size=(n, n)))
    signal_s = np.linspace(1.5, 12.0, true_rank)
    signal = (q_left[:, :true_rank] * signal_s[None, :]) @ q_right[:, :true_rank].T
    return signal + noise_std * rng.normal(size=shape)


def lowrank_audit(X: np.ndarray, ranks: list[int], lora_alpha: float = 16.0) -> dict:
    """对给定矩阵计算截断 SVD、LoRA 同秩误差与线性缩放对照。"""
    s_full = np.linalg.svd(X, compute_uv=False)
    svd_errors: list[float] = []
    explained: list[float] = []
    lora_errors: list[float] = []
    for r in ranks:
        U, s, Vt = svd_low_rank(X, r)
        Xhat = (U * s[None, :]) @ Vt
        err = reconstruction_error(X, Xhat)["relative_fro"]
        svd_errors.append(float(err))
        explained.append(float(max(0.0, 1.0 - err * err)))
        B, A = lora_decompose(X, rank=r, alpha=float(r))
        lora_errors.append(float(reconstruction_error(X, B @ A)["relative_fro"]))

    # rank=4：alpha=rank 与 alpha=8 的缩放关系（B8A8 应为 2×B4A4）
    B4, A4 = lora_decompose(X, rank=4, alpha=4.0)
    B8, A8 = lora_decompose(X, rank=4, alpha=8.0)
    scale_max_abs = float(np.max(np.abs(B8 @ A8 - 2.0 * (B4 @ A4))))

    # 固定 alpha=16 在真实秩 16 上的 LoRA 重构（alpha=rank，与 SVD 同尺度）
    B16, A16 = lora_decompose(X, rank=16, alpha=lora_alpha)
    lora_fixed_err = float(reconstruction_error(X, B16 @ A16)["relative_fro"])

    return {
        "singular_values": s_full,
        "relative_errors": svd_errors,
        "explained_variance": explained,
        "lora_error_by_rank": lora_errors,
        "lora_fixed_error": lora_fixed_err,
        "lora_scale_max_abs": scale_max_abs,
    }


def main() -> dict:
    t0 = time.perf_counter()
    X = make_synthetic_weight()
    audit = lowrank_audit(X, RANKS, lora_alpha=LORA_ALPHA)

    # 平滑误差-秩曲线
    curve_err = []
    for r in CURVE_RANKS:
        U, s, Vt = svd_low_rank(X, r)
        Xhat = (U * s[None, :]) @ Vt
        curve_err.append(float(reconstruction_error(X, Xhat)["relative_fro"]))

    s_full = audit["singular_values"]
    noise_floor_est = float(np.median(s_full[-32:]))

    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)

    # 图 1：奇异值谱（对数纵轴）
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    idx = np.arange(1, 65)
    ax.semilogy(idx, s_full[:64], marker="o", markersize=2.5, linewidth=1.4, label="singular value")
    ax.axvline(TRUE_RANK, color="tab:red", linestyle="--", linewidth=1.2, label=f"true rank = {TRUE_RANK}")
    ax.axhline(noise_floor_est, color="gray", linestyle=":", linewidth=1.0,
               label=f"noise floor median = {noise_floor_est:.3f}")
    ax.set_xlabel("Singular value index")
    ax.set_ylabel("Singular value (log scale)")
    ax.set_title("Synthetic 128x128 matrix: singular spectrum")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    spectrum_path = plots_dir / "v00_ch01_singular_spectrum.svg"
    fig.savefig(spectrum_path)
    plt.close(fig)

    # 图 2：相对重构误差-秩曲线（SVD + 同秩 LoRA 标记）
    fig, ax = plt.subplots(figsize=(6.4, 3.8))
    ax.plot(CURVE_RANKS, curve_err, linewidth=1.6, label="truncated SVD")
    ax.scatter(RANKS, audit["lora_error_by_rank"], color="tab:red", zorder=3,
               label="LoRA (alpha=rank)")
    ax.axvline(TRUE_RANK, color="tab:green", linestyle="--", linewidth=1.1, label=f"true rank = {TRUE_RANK}")
    ax.set_xlabel("Rank r")
    ax.set_ylabel("Relative Frobenius reconstruction error")
    ax.set_title("Low-rank reconstruction error vs rank")
    ax.set_yscale("log")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3, which="both")
    fig.tight_layout()
    error_path = plots_dir / "v00_ch01_lowrank_error.svg"
    fig.savefig(error_path)
    plt.close(fig)

    errs = audit["relative_errors"]
    ev = audit["explained_variance"]
    lora_errs = audit["lora_error_by_rank"]
    scale_diff = abs(ev[-1] - ev[-2])
    assertions = [
        {
            "name": "relative_errors_monotone_decrease",
            "expected": "strictly decreasing across [1,4,16,32]",
            "actual": errs,
            "passed": all(errs[i] > errs[i + 1] for i in range(len(errs) - 1)),
        },
        {
            "name": "rank16_reaches_noise_floor",
            "expected": "err(16) < 0.20 and |err(32)-err(16)| < 0.02",
            "actual": [errs[2], abs(errs[3] - errs[2])],
            "passed": errs[2] < 0.20 and abs(errs[3] - errs[2]) < 0.02,
        },
        {
            "name": "lora_alpha_eq_rank_matches_svd",
            "expected": "max |lora_error - svd_error| < 1e-10",
            "actual": float(np.max(np.abs(np.asarray(lora_errs) - np.asarray(errs)))),
            "passed": bool(np.max(np.abs(np.asarray(lora_errs) - np.asarray(errs))) < 1e-10),
        },
        {
            "name": "lora_alpha_scaling_linear",
            "expected": "max |B8A8 - 2*B4A4| < 1e-10",
            "actual": audit["lora_scale_max_abs"],
            "passed": audit["lora_scale_max_abs"] < 1e-10,
        },
        {
            "name": "explained_variance_increases_and_high",
            "expected": "nondecreasing; ev(32) > 0.99",
            "actual": [ev, scale_diff],
            "passed": all(ev[i] <= ev[i + 1] for i in range(len(ev) - 1)) and ev[-1] > 0.99,
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "0.1",
        "lab": "lowrank",
        "seed": SEED,
        "config": {
            "shape": list(SHAPE),
            "true_rank": TRUE_RANK,
            "signal_singular_values": "linspace(1.5, 12.0, 16)",
            "noise_std": NOISE_STD,
            "ranks": RANKS,
            "curve_ranks": "1..64",
            "lora_alpha": LORA_ALPHA,
            "lora_error_mode": "alpha=rank (alpha/rank=1) per rank; fixed alpha=16 at rank=16",
        },
        "metrics": {
            "shape": list(SHAPE),
            "ranks": RANKS,
            "relative_errors": errs,
            "explained_variance": ev,
            "lora_alpha": LORA_ALPHA,
            "lora_error_by_rank": lora_errs,
            "lora_fixed_error": audit["lora_fixed_error"],
            "lora_scale_max_abs": audit["lora_scale_max_abs"],
            "noise_floor_median": noise_floor_est,
            "singular_values_top16": [float(v) for v in s_full[:16]],
            "curve": {"ranks": CURVE_RANKS, "relative_errors": curve_err},
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [
            str(spectrum_path.relative_to(ROOT)),
            str(error_path.relative_to(ROOT)),
        ],
    }
    write_json(ROOT / "outputs/v00/ch01.json", result)
    print(
        f"[0.1] wrote outputs/v00/ch01.json in {runtime:.3f}s; "
        f"all_passed={all(a['passed'] for a in assertions)}; "
        f"errors={[round(x, 4) for x in errs]}"
    )
    return result


if __name__ == "__main__":
    main()