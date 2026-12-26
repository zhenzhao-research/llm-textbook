"""0.4 数值稳定性与资源核算器（供 1.5、2.6、3.6、5.1 复用）。"""

from __future__ import annotations

__all__ = ["flops_mlp", "memory_bytes", "transformer_block_flops", "arithmetic_intensity", "bottleneck_type"]


def flops_mlp(d_in: int, d_hidden: list[int], d_out: int, tokens: int) -> dict:
    dims = [d_in] + list(d_hidden) + [d_out]
    params = 0
    flops = 0
    per_layer = []
    for a, b in zip(dims[:-1], dims[1:]):
        w = a * b
        params += w + b
        layer_flops = 2 * tokens * w
        flops += layer_flops
        per_layer.append({"in": a, "out": b, "params": w + b, "flops": layer_flops})
    return {"params": float(params), "flops": float(flops), "tokens": float(tokens), "per_layer": per_layer}


def memory_bytes(params: int, bytes_per_param: float, activations: int, bytes_per_act: float) -> dict:
    p = params * bytes_per_param
    a = activations * bytes_per_act
    return {"param_bytes": float(p), "grad_bytes": float(p), "optimizer_state_bytes": float(2 * p),
            "activation_bytes": float(a), "total_inference_bytes": float(p + a),
            "total_training_bytes": float(4 * p + a)}


def arithmetic_intensity(flops: float, bytes_moved: float) -> float:
    if bytes_moved <= 0:
        raise ValueError("bytes_moved 需 > 0")
    return float(flops / bytes_moved)


def bottleneck_type(intensity: float, ridge: float = 200.0) -> str:
    return "compute-bound" if intensity >= ridge else "memory-bound"