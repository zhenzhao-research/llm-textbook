"""0.1 线性代数与低秩结构：SVD 截断与 LoRA 分解。"""

from __future__ import annotations

import numpy as np


def svd_low_rank(X: np.ndarray, rank: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """返回截断 SVD 三因子 (U_r, s_r, Vt_r)，X≈U_r diag(s_r) Vt_r。"""
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2:
        raise ValueError("X 必须为二维矩阵")
    if not (1 <= rank <= min(X.shape)):
        raise ValueError(f"rank 必须在 [1, {min(X.shape)}] 内")
    U, s, Vt = np.linalg.svd(X, full_matrices=False)
    return U[:, :rank], s[:rank], Vt[:rank, :]


def lora_decompose(W: np.ndarray, rank: int, alpha: float) -> tuple[np.ndarray, np.ndarray]:
    """把 W 近似为 (alpha/rank)·B@A，返回 (B, A)。

    B: [d_out, rank]，A: [rank, d_in]；使用 SVD 最优秩 r 近似构造，
    使 B@A 的缩放前部分等于 U_r diag(s_r) Vt_r。
    """
    W = np.asarray(W, dtype=np.float64)
    if W.ndim != 2:
        raise ValueError("W 必须为二维矩阵")
    U, s, Vt = svd_low_rank(W, rank)
    scale = np.sqrt(np.maximum(s, 0.0))
    B = U * scale[None, :] * np.sqrt(alpha / rank)
    A = scale[:, None] * Vt * np.sqrt(alpha / rank)
    return B, A


def reconstruction_error(X: np.ndarray, Xhat: np.ndarray) -> dict[str, float]:
    """返回 Frobenius 绝对/相对误差与最大绝对误差。"""
    X = np.asarray(X, dtype=np.float64)
    Xhat = np.asarray(Xhat, dtype=np.float64)
    if X.shape != Xhat.shape:
        raise ValueError("X 与 Xhat 形状必须一致")
    diff = X - Xhat
    denom = np.linalg.norm(X, ord="fro")
    return {
        "frobenius": float(np.linalg.norm(diff, ord="fro")),
        "relative_fro": float(np.linalg.norm(diff, ord="fro") / denom) if denom > 0 else 0.0,
        "max_abs": float(np.max(np.abs(diff))) if diff.size else 0.0,
    }