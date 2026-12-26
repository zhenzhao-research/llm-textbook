"""3.3/3.6 内存与 IO 估算：分块注意力虚拟访存、权重/激活/KV 字节。

单位：所有返回值均为十进制字节（1 GB = 1e9 B，与 2.6/5.1 一致）。
这些是教学闭式，不是硬件计数器；`count_io` 只统计 HBM 级虚拟搬运，
不把 SRAM 内的 score 暂存算作 HBM 流量。
"""

from __future__ import annotations

import math

from llmbook.inference.kvcache import kv_cache_bytes


def _pos_int(value: int, name: str) -> int:
    if isinstance(value, bool) or int(value) != value or int(value) <= 0:
        raise ValueError(f"{name} 必须为正整数")
    return int(value)


def weight_bytes(param_count: int, bytes_per_param: int = 2) -> int:
    """权重字节数 = 参数量 × 每参数字节数。"""
    p = _pos_int(param_count, "param_count")
    b = _pos_int(bytes_per_param, "bytes_per_param")
    return int(p * b)


def activation_bytes(
    n_layer: int,
    batch: int,
    seq_len: int,
    d_model: int,
    d_ff: int,
    n_head: int,
    *,
    bytes_per_element: int = 2,
    recompute: bool = False,
) -> dict:
    """saved-for-backward 激活估算（与 2.6 的 `_activation_elements` 同口径）。

    每层约 `B*T*(8d + 4d_ff) + B*h*T*T` 个元素，另加最终 norm 的 `2*B*T*d`；
    重计算把激活存量乘以 0.25（教学近似，不建模具体 checkpoint 边界）。
    """
    L = _pos_int(n_layer, "n_layer")
    B = _pos_int(batch, "batch")
    T = _pos_int(seq_len, "seq_len")
    d = _pos_int(d_model, "d_model")
    dff = _pos_int(d_ff, "d_ff")
    h = _pos_int(n_head, "n_head")
    b = _pos_int(bytes_per_element, "bytes_per_element")
    per_layer = B * T * (8 * d + 4 * dff) + B * h * T * T
    elements = float(L * per_layer + 2 * B * T * d)
    if recompute:
        elements *= 0.25
    return {
        "n_layer": L,
        "batch": B,
        "seq_len": T,
        "d_model": d,
        "d_ff": dff,
        "n_head": h,
        "bytes_per_element": b,
        "recompute": bool(recompute),
        "elements": elements,
        "bytes": int(round(elements * b)),
        "formula": "L*(B*T*(8*d+4*d_ff)+B*h*T^2)+2*B*T*d; recompute -> *0.25",
    }


def kv_bytes(
    n_layer: int,
    n_head: int,
    d_head: int,
    seq_len: int,
    batch: int = 1,
    dtype_bytes: int = 2,
) -> dict:
    """KV cache 字节 = 2·B·L·T·h·d_h·b_w（2 表示 K 与 V 两份）。"""
    raw = kv_cache_bytes(n_layer, n_head, d_head, seq_len, batch, dtype_bytes)
    return {
        "n_layer": int(n_layer),
        "n_head": int(n_head),
        "d_head": int(d_head),
        "seq_len": int(seq_len),
        "batch": int(batch),
        "dtype_bytes": int(dtype_bytes),
        "bytes": int(raw),
        "formula": "2*B*L*T*h*d_head*dtype_bytes",
    }


def count_io(
    tile: int,
    n_tiles: int,
    *,
    seq_len: int | None = None,
    n_heads: int = 1,
    d_head: int = 1,
    dtype_bytes: int = 2,
) -> dict:
    """分块注意力与朴素注意力的虚拟 HBM 流量（单层）。

    朴素实现：Q/K/V/O 各读/写一次，另把 `T×T` score 与概率矩阵在 HBM 往返
    （写 S、读 S、写 P、读 P，共 4 个 `n_heads*T*T` 元素）。
    分块实现：Q/O 各一次；每个 query block 重新流式读 K/V 块，共 `n_tiles` 次；
    score/probability 留在片上，不计 HBM 往返。`seq_len` 缺省为 `tile*n_tiles`，
    给定时必须满足 `ceil(seq_len/tile) == n_tiles`。
    """
    q = _pos_int(tile, "tile")
    nt = _pos_int(n_tiles, "n_tiles")
    T = q * nt if seq_len is None else _pos_int(seq_len, "seq_len")
    h = _pos_int(n_heads, "n_heads")
    dh = _pos_int(d_head, "d_head")
    b = _pos_int(dtype_bytes, "dtype_bytes")
    expected_tiles = math.ceil(T / q)
    if nt != expected_tiles:
        raise ValueError(f"n_tiles={nt} 与 ceil(seq_len/tile)={expected_tiles} 不一致")
    q_bytes = T * h * dh * b
    k_bytes = q_bytes
    v_bytes = q_bytes
    out_bytes = q_bytes
    score_traffic_bytes = 4 * h * T * T * b
    naive_bytes = q_bytes + k_bytes + v_bytes + out_bytes + score_traffic_bytes
    tiled_kv_read_bytes = nt * (k_bytes + v_bytes)
    tiled_bytes = q_bytes + tiled_kv_read_bytes + out_bytes
    return {
        "tile": q,
        "n_tiles": nt,
        "seq_len": T,
        "n_heads": h,
        "d_head": dh,
        "dtype_bytes": b,
        "q_bytes": q_bytes,
        "k_bytes": k_bytes,
        "v_bytes": v_bytes,
        "out_bytes": out_bytes,
        "naive_score_traffic_bytes": score_traffic_bytes,
        "io_bytes_naive": int(naive_bytes),
        "tiled_kv_read_bytes": int(tiled_kv_read_bytes),
        "io_bytes_tiled": int(tiled_bytes),
        "io_reduction_ratio": float(naive_bytes / tiled_bytes) if tiled_bytes else float("inf"),
        "formula": (
            "naive = 4*Q + 4*h*T^2*b; "
            "tiled = Q + O + n_tiles*(K+V); Q=K=V=O=T*h*d_head*b"
        ),
        "assumptions": "单层、HBM 虚拟流量、完整平方 score 矩阵（不折半因果三角）、忽略 SRAM 内读写",
    }


__all__ = ["weight_bytes", "activation_bytes", "kv_bytes", "count_io"]