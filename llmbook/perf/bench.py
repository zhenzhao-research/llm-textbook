"""CPU 带宽与矩阵乘峰值标定（5.1）。"""

from __future__ import annotations

import statistics
import time

import numpy as np
import torch


def bench_cpu_bandwidth(gb: float = 0.1, repeat: int = 5) -> dict:
    """用单线程 numpy 求和测内存读带宽（GB/s）。

    返回 samples_gbps、median_gbps、peak_gbps 与原始参数。
    """
    if gb <= 0 or repeat <= 0:
        raise ValueError("gb 与 repeat 必须为正")
    n = max(1, int(float(gb) * 1e9 / 4))
    arr = np.ones(n, dtype=np.float32)
    # 预热，避免首次缺页计入
    _ = float(arr.sum())
    samples = []
    for _ in range(int(repeat)):
        t0 = time.perf_counter()
        _ = float(arr.sum())
        dt = time.perf_counter() - t0
        samples.append((n * 4 / 1e9) / max(dt, 1e-12))
    return {
        "gb": float(gb),
        "bytes": int(n * 4),
        "repeat": int(repeat),
        "samples_gbps": [float(x) for x in samples],
        "median_gbps": float(statistics.median(samples)),
        "peak_gbps": float(max(samples)),
    }


def bench_cpu_matmul(shape: int = 256, repeat: int = 5) -> dict:
    """用 torch CPU float32 方阵乘测峰值算力（TFLOP/s）。"""
    if shape <= 0 or repeat <= 0:
        raise ValueError("shape 与 repeat 必须为正")
    torch.manual_seed(0)
    a = torch.randn(shape, shape, dtype=torch.float32)
    b = torch.randn(shape, shape, dtype=torch.float32)
    _ = a @ b  # 预热
    samples = []
    flops = 2.0 * shape * shape * shape
    for _ in range(int(repeat)):
        t0 = time.perf_counter()
        _ = a @ b
        dt = time.perf_counter() - t0
        samples.append(flops / max(dt, 1e-12) / 1e12)
    return {
        "shape": int(shape),
        "repeat": int(repeat),
        "flops_per_matmul": float(flops),
        "samples_tflops": [float(x) for x in samples],
        "median_tflops": float(statistics.median(samples)),
        "peak_tflops": float(max(samples)),
    }