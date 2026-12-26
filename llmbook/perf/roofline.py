"""5.1 推理估算器：KV cache、prefill/decode FLOPs、访存、TTFT/TPOT。

单位约定：
- bw_gbps: GB/s（1e9 byte/s）
- flops_peak_tps: TFLOP/s（1e12 FLOP/s）
- dtype_bytes: 每个元素字节数（fp16=2，int8=1）
- 输出时间单位 ms，吞吐单位 tokens/s
"""

from __future__ import annotations

from typing import Any

from llmbook.config import cfg_get, param_count
from llmbook.inference.kvcache import kv_cache_bytes
from llmbook.perf.flops import roofline


def inference_estimate(
    cfg: Any,
    n_in: int,
    n_out: int,
    B: int = 1,
    dtype_bytes: int = 2,
    bw_gbps: float = 1000.0,
    flops_peak_tps: float = 100.0,
    seed: int = 0,
) -> dict[str, Any]:
    """估算单批推理的 roofline 与延迟指标。

    P = param_count(cfg)（按 1.5 口径）。
    prefill_flops = B·(2P·n_in + 4·L·n_in²·d_model)
    decode_flops_per_step = 2P·B
    mem_read_per_step = 权重字节 + 总 KV cache（B·(n_in+n_out)）
    ai_prefill = prefill_flops / (权重字节 + 4·B·n_in·d_model·b_w)
    ai_decode = decode_flops_per_step / mem_read_per_step
    TTFT 只含 prefill 时间（不含排队）；TPOT 为单 decode 步均时间。
    """
    n_in = int(n_in)
    n_out = int(n_out)
    B = int(B)
    dtype_bytes = int(dtype_bytes)
    if n_in <= 0 or n_out < 0 or B <= 0 or dtype_bytes <= 0:
        raise ValueError("要求 n_in>0, n_out>=0, B>0, dtype_bytes>0")
    if bw_gbps <= 0 or flops_peak_tps <= 0:
        raise ValueError("bw_gbps 与 flops_peak_tps 必须为正")

    L = int(cfg_get(cfg, "n_layer"))
    d = int(cfg_get(cfg, "d_model"))
    h = int(cfg_get(cfg, "n_head"))
    if h <= 0 or d % h != 0:
        raise ValueError("d_model 必须能被 n_head 整除")
    d_h = d // h
    P = param_count(cfg)
    n_total = n_in + n_out

    weights_bytes = int(P * dtype_bytes)
    kv_bytes = kv_cache_bytes(L, h, d_h, n_total, B, dtype_bytes)
    prefill_flops = int(B * (2 * P * n_in + 4 * L * n_in * n_in * d))
    decode_flops_step = int(2 * P * B)
    # 四个 [B,n,d] 大小的中间张量作为 prefill 临时激活的粗估
    prefill_act_bytes = int(4 * B * n_in * d * dtype_bytes)
    prefill_bytes = int(weights_bytes + prefill_act_bytes)
    mem_read_per_step = int(weights_bytes + kv_bytes)

    ai_prefill = float(prefill_flops / prefill_bytes)
    ai_decode = float(decode_flops_step / mem_read_per_step)
    peak_flops = float(flops_peak_tps) * 1e12
    bw_bytes = float(bw_gbps) * 1e9
    rf_prefill = roofline(ai_prefill, peak_flops, bw_bytes)
    rf_decode = roofline(ai_decode, peak_flops, bw_bytes)

    prefill_time_s = max(prefill_flops / peak_flops, prefill_bytes / bw_bytes)
    decode_step_time_s = max(decode_flops_step / peak_flops, mem_read_per_step / bw_bytes)
    ttft_ms = prefill_time_s * 1000.0
    tpot_ms = decode_step_time_s * 1000.0
    total_time_s = prefill_time_s + n_out * decode_step_time_s
    tokens_per_s = (B * n_out / total_time_s) if (n_out > 0 and total_time_s > 0) else 0.0

    return {
        # 标识/配置
        "params": P,
        "params_M": P / 1e6,
        "weights_bytes": weights_bytes,
        "kv_cache_bytes": kv_bytes,
        "prefill_flops": prefill_flops,
        "decode_flops_per_step": decode_flops_step,
        "mem_read_per_step": mem_read_per_step,
        "prefill_bytes": prefill_bytes,
        "ai_prefill": ai_prefill,
        "ai_decode": ai_decode,
        "ridge_point": rf_prefill["ridge_point"],
        "bound_prefill": rf_prefill["bound"],
        "bound_decode": rf_decode["bound"],
        "ttft_ms_est": ttft_ms,
        "tpot_ms_est": tpot_ms,
        "tokens_per_s_est": tokens_per_s,
        "batch": B,
        "seq_len_in": n_in,
        "seq_len_out": n_out,
        "dtype_bytes": dtype_bytes,
        "bw_gbps": float(bw_gbps),
        "flops_peak_tps": float(flops_peak_tps),
        "seed": int(seed),
    }


def estimate_intensity(flops: float, bytes_moved: float) -> float:
    """算术强度 = FLOPs / 搬运字节；要求 flops>=0、bytes_moved>0。"""
    if flops < 0 or bytes_moved <= 0:
        raise ValueError("flops 必须 >=0，bytes_moved 必须 >0")
    if not (float(flops) == float(flops) and float(bytes_moved) == float(bytes_moved)):
        raise ValueError("flops/bytes_moved 不能为 NaN")
    if float(flops) == float("inf") or float(bytes_moved) == float("inf"):
        raise ValueError("flops/bytes_moved 必须有限")
    return float(flops) / float(bytes_moved)


def roofline_bound(ai: float, peak_flops: float, bw: float) -> dict[str, float | str]:
    """带可达算力/MFU 的 roofline 判定。

    `attainable_flops = min(peak_flops, bw*ai)`；`attainable_mfu` 是该配置下
    由带宽与峰值共同决定的渐近利用率上界（compute-bound 时为 1）。
    """
    if ai < 0:
        raise ValueError("ai 必须 >=0")
    if peak_flops <= 0 or bw <= 0:
        raise ValueError("peak_flops 与 bw 必须为正")
    base = roofline(float(ai), float(peak_flops), float(bw))
    memory_roof = float(bw) * float(ai)
    attainable = min(float(peak_flops), memory_roof)
    base.update({
        "memory_roof_flops": memory_roof,
        "attainable_flops": attainable,
        "attainable_mfu": attainable / float(peak_flops),
        "ridge_point": float(peak_flops) / float(bw),
        "bound": "compute" if float(ai) >= float(peak_flops) / float(bw) else "memory",
    })
    return base


def training_step_estimate(
    cfg: Any,
    batch_size: int,
    seq_len: int,
    *,
    dtype_bytes: int = 2,
    peak_flops: float,
    bw: float,
) -> dict[str, Any]:
    """单步训练的低精度教学估算（含激活与权重字节）。

    fwd_flops = B*(2*P*T + 4*L*T^2*d)；训练按 fwd 的 3 倍粗估（前向+反向）；
    bytes_moved = 权重字节 + saved-for-backward 激活字节（不另计 KV/优化器状态）。
    `mfu` 为 roofline 可达利用率上界（不是实测 MFU）。
    """
    from llmbook.perf.memory import activation_bytes, weight_bytes

    B, T = int(batch_size), int(seq_len)
    if B <= 0 or T <= 0 or dtype_bytes <= 0:
        raise ValueError("batch_size/seq_len/dtype_bytes 必须为正")
    P = param_count(cfg)
    L = int(cfg_get(cfg, "n_layer"))
    d = int(cfg_get(cfg, "d_model"))
    d_ff = int(cfg_get(cfg, "d_ff"))
    h = int(cfg_get(cfg, "n_head"))
    fwd_flops = float(B * (2 * P * T + 4 * L * T * T * d))
    train_flops = 3.0 * fwd_flops
    w_bytes = weight_bytes(P, dtype_bytes)
    act = activation_bytes(L, B, T, d, d_ff, h, bytes_per_element=dtype_bytes)
    bytes_moved = float(w_bytes + act["bytes"])
    ai = estimate_intensity(train_flops, bytes_moved)
    rf = roofline_bound(ai, peak_flops, bw)
    compute_time = train_flops / float(peak_flops)
    memory_time = bytes_moved / float(bw)
    est_time = max(compute_time, memory_time)
    return {
        "batch": B, "seq_len": T, "params": P, "dtype_bytes": dtype_bytes,
        "fwd_flops": fwd_flops, "train_flops": train_flops,
        "tokens": B * T, "flops_per_token": train_flops / (B * T),
        "mem_weights_bytes": w_bytes, "mem_activations_bytes": act["bytes"],
        "bytes_moved": bytes_moved, "ai": ai,
        "bound": rf["bound"], "ridge_point": rf["ridge_point"],
        "peak_flops": float(peak_flops), "bw": float(bw),
        "compute_time_s": compute_time, "memory_time_s": memory_time,
        "est_time_s": est_time, "mfu": rf["attainable_mfu"],
        "formula": "train_flops=3*B*(2*P*T+4*L*T^2*d); bytes=weights+saved_activations",
    }


def decode_step_estimate(
    cfg: Any,
    batch_size: int,
    context_len: int,
    *,
    dtype_bytes: int = 2,
    peak_flops: float,
    bw: float,
) -> dict[str, Any]:
    """单步 decode 的 roofline 估算：读权重 + 该 batch 的 KV cache。"""
    from llmbook.perf.memory import kv_bytes, weight_bytes

    B, T = int(batch_size), int(context_len)
    if B <= 0 or T <= 0 or dtype_bytes <= 0:
        raise ValueError("batch_size/context_len/dtype_bytes 必须为正")
    P = param_count(cfg)
    L = int(cfg_get(cfg, "n_layer"))
    d = int(cfg_get(cfg, "d_model"))
    h = int(cfg_get(cfg, "n_head"))
    if d % h != 0:
        raise ValueError("d_model 必须能被 n_head 整除")
    w_bytes = weight_bytes(P, dtype_bytes)
    kv = kv_bytes(L, h, d // h, T, B, dtype_bytes)
    mem_bytes = float(w_bytes + kv["bytes"])
    flops = float(2 * P * B)
    ai = estimate_intensity(flops, mem_bytes)
    rf = roofline_bound(ai, peak_flops, bw)
    compute_time = flops / float(peak_flops)
    memory_time = mem_bytes / float(bw)
    est_time = max(compute_time, memory_time)
    return {
        "batch": B, "context_len": T, "params": P, "dtype_bytes": dtype_bytes,
        "decode_flops": flops, "mem_weights_bytes": w_bytes, "mem_kv_bytes": kv["bytes"],
        "bytes_moved": mem_bytes, "ai": ai,
        "bound": rf["bound"], "ridge_point": rf["ridge_point"],
        "peak_flops": float(peak_flops), "bw": float(bw),
        "compute_time_s": compute_time, "memory_time_s": memory_time,
        "est_time_s": est_time, "mfu": rf["attainable_mfu"],
        "formula": "flops=2*P*B; bytes=weights + 2*B*L*T*h*d_head*bytes",
    }