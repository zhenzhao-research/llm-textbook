"""0.4 数值稳定：稳定 softmax 与 log-softmax 交叉熵（numpy）。"""

from __future__ import annotations

import numpy as np


def stable_softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """减最大值再指数归一：max-subtraction 不改变比值，上界为 exp(0)=1。"""
    x = np.asarray(x, dtype=np.float64)
    m = np.max(x, axis=axis, keepdims=True)
    e = np.exp(x - m)
    return e / np.sum(e, axis=axis, keepdims=True)


def stable_cross_entropy(logits: np.ndarray, targets: np.ndarray) -> tuple[float, np.ndarray]:
    """稳定 log-softmax 交叉熵。返回 (平均损失, 对 logits 的梯度=(softmax - onehot)/N)。"""
    z = np.asarray(logits, dtype=np.float64)
    y = np.asarray(targets, dtype=np.int64).reshape(-1)
    if z.ndim != 2 or z.shape[0] != len(y):
        raise ValueError("logits 形状需为 (N,V)，targets 长度 N")
    m = z.max(axis=1, keepdims=True)
    shifted = z - m
    log_sum_exp = np.log(np.sum(np.exp(shifted), axis=1, keepdims=True))
    log_probs = shifted - log_sum_exp
    n = len(y)
    loss = float(-np.mean(log_probs[np.arange(n), y]))
    probs = np.exp(log_probs)
    grad = probs.copy()
    grad[np.arange(n), y] -= 1.0
    grad /= n
    return loss, grad


def flops_mlp(d_in: int, d_hidden: list[int], d_out: int, tokens: int) -> dict[str, float]:
    """两层/多层 MLP 参数量与乘加 FLOPs（每个 MAC 计 2 FLOPs）。"""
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


def transformer_block_flops(d: int, n_layers: int, seq: int, ffn_mult: int = 4, batch: int = 1) -> dict[str, float]:
    """Decoder-only 每层近似：QKV+O 投影 8·T·d²，注意力分数 4·T²·d，FFN 2·T·d·(ffn_mult·d)；不含 LM head。"""
    t = seq * batch
    proj = 8 * t * d * d
    attn = 4 * t * seq * d
    ffn = 2 * t * d * (ffn_mult * d)
    per_layer = proj + attn + ffn
    return {"per_layer_flops": float(per_layer), "total_flops": float(n_layers * per_layer),
            "attention_flops": float(n_layers * attn), "ffn_flops": float(n_layers * ffn)}


def memory_bytes(params: int, bytes_per_param: float, activations: int, bytes_per_act: float) -> dict[str, float]:
    """训练显存四类：参数 + 梯度 + Adam 一/二阶矩（各一份）+ 激活。"""
    p = params * bytes_per_param
    a = activations * bytes_per_act
    return {"param_bytes": float(p), "grad_bytes": float(p), "optimizer_state_bytes": float(2 * p),
            "activation_bytes": float(a), "total_inference_bytes": float(p + a),
            "total_training_bytes": float(4 * p + a)}