"""5.6 端侧与私有化：内存预算、KV 账与端侧延迟探针。"""

from __future__ import annotations

from typing import Any


def memory_budget(
    n_params: int,
    weight_bits: float = 4.0,
    kv_bytes: float = 0.0,
    activation_bytes: float = 0.0,
    runtime_bytes: float = 0.0,
    device_memory_bytes: float | None = None,
) -> dict[str, Any]:
    """端侧内存预算：权重 + KV + 激活 + 运行时 <= 设备可用内存。"""
    if n_params < 0 or weight_bits <= 0 or min(kv_bytes, activation_bytes, runtime_bytes) < 0:
        raise ValueError("内存参数非法")
    weight_bytes = n_params * weight_bits / 8.0
    total = weight_bytes + kv_bytes + activation_bytes + runtime_bytes
    fits = None if device_memory_bytes is None else bool(total <= device_memory_bytes)
    return {
        "weight_bytes": weight_bytes, "kv_bytes": float(kv_bytes),
        "activation_bytes": float(activation_bytes), "runtime_bytes": float(runtime_bytes),
        "total_bytes": float(total), "total_gb": float(total / 1e9),
        "fits": fits,
        "headroom_bytes": None if device_memory_bytes is None else float(device_memory_bytes - total),
    }


def kv_cache_bytes(
    n_layers: int,
    d_model: int,
    seq_len: int,
    batch: int = 1,
    dtype_bytes: int = 2,
    n_kv_heads: int | None = None,
    n_heads: int = 1,
) -> float:
    """MHA/GQA KV cache 字节：2 * B * T * L * kv_heads * d_head * dtype。"""
    if min(n_layers, d_model, seq_len, batch, dtype_bytes, n_heads) <= 0:
        raise ValueError("KV 参数必须为正")
    kv_heads = n_heads if n_kv_heads is None else n_kv_heads
    d_head = d_model / n_heads
    return 2.0 * batch * seq_len * n_layers * kv_heads * d_head * dtype_bytes