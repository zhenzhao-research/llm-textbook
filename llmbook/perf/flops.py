"""0.4 / 1.5 / 5.1 复用的 FLOPs 与 roofline 估算。"""

from __future__ import annotations

from typing import Any, Iterable

from llmbook.config import cfg_get, param_count


def flops_mlp(d_in: int, d_hidden: Iterable[int], d_out: int, tokens: int) -> dict[str, float | int]:
    """MLP 的线性层 FLOPs（乘加按 2 计数，bias 单独计）。

    返回：params、linear_flops、bias_flops、total_flops、tokens。
    """
    sizes = [int(d_in)] + [int(x) for x in d_hidden] + [int(d_out)]
    if any(x <= 0 for x in sizes) or tokens < 0:
        raise ValueError("维度必须为正，tokens 不能为负")
    params = 0
    linear_macs = 0
    bias = 0
    for a, b in zip(sizes[:-1], sizes[1:]):
        params += a * b + b
        linear_macs += a * b
        bias += b
    linear_flops = 2 * tokens * linear_macs
    bias_flops = tokens * bias
    return {
        "tokens": int(tokens),
        "params": int(params),
        "linear_flops": int(linear_flops),
        "bias_flops": int(bias_flops),
        "total_flops": int(linear_flops + bias_flops),
    }


def count_flops(cfg: Any, n_tokens: int) -> dict[str, float | int]:
    """按 5.1 口径估算处理 n_tokens 个 token 的前向 FLOPs。

    linear_flops = 2·P·n；attention_flops = 4·L·n²·d_model（全部 h 个头合计）。
    这里 n_tokens 作为序列长度 n 使用（prefill 时即提示长度）。
    """
    n = int(n_tokens)
    if n <= 0:
        raise ValueError("n_tokens 必须为正整数")
    P = param_count(cfg)
    L = int(cfg_get(cfg, "n_layer"))
    d = int(cfg_get(cfg, "d_model"))
    linear = 2 * P * n
    attn = 4 * L * n * n * d
    return {
        "tokens": n,
        "params": P,
        "params_M": P / 1e6,
        "linear_flops": int(linear),
        "attention_flops": int(attn),
        "total_flops": int(linear + attn),
        "flops_per_token": float((linear + attn) / n),
    }


def roofline(ai: float, peak_flops: float, bw: float) -> dict[str, float | str]:
    """Roofline 判定：I >= 脊点 => compute-bound，否则 memory-bound。

    peak_flops 单位 FLOP/s；bw 单位 byte/s；ai 单位 FLOP/byte。
    """
    if peak_flops <= 0 or bw <= 0:
        raise ValueError("peak_flops 与 bw 必须为正")
    ridge = float(peak_flops / bw)
    return {
        "ai": float(ai),
        "ridge_point": ridge,
        "bound": "compute" if float(ai) >= ridge else "memory",
        "peak_flops": float(peak_flops),
        "bw": float(bw),
    }