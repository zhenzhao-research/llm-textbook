"""5.1 KV cache 容量公式（与正文同式）。"""

from __future__ import annotations


def kv_cache_bytes(
    L: int,
    h: int,
    d_h: int,
    n: int,
    B: int = 1,
    dtype_bytes: int = 2,
) -> int:
    """返回 KV cache 字节数 = 2·B·L·n·h·d_h·b_w。

    2 表示 K 与 V 各一份；不包含模型权重与激活。
    """
    vals = {"L": L, "h": h, "d_h": d_h, "n": n, "B": B, "dtype_bytes": dtype_bytes}
    for k, v in vals.items():
        if int(v) != v or v <= 0:
            raise ValueError(f"{k} 必须为正整数，收到 {v!r}")
    return int(2 * int(B) * int(L) * int(n) * int(h) * int(d_h) * int(dtype_bytes))