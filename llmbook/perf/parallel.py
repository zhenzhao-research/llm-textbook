"""2.6 分布式训练：显存与通信量教学计算器（CPU-only 公式推算）。

约定（教材统一口径，非特定框架的精确 profiler）：
- 参数量取 1.5 的精确式 `param_count(cfg) + 2*d_model*n_layer`（含每层 block norm gain）。
- AdamW 优化器状态按 2 个 fp32 moment（8 B/参数）；混合精度时另存 fp32 主权重 4 B/参数，
  权重/梯度各 2 B/参数；非混合精度权重/梯度各 4 B/参数。
- 显存分项：权重、梯度、优化器状态（含主权重）、激活、ZeRO-3/FSDP all-gather 临时峰值。
- 通信分项：DDP ring all-reduce 单卡 `2*S*(N-1)/N`；ZeRO-1/2 用 reduce-scatter +
  all-gather 两项合计同量；ZeRO-3/FSDP 前向/反向各一次参数 all-gather 再加梯度
  reduce-scatter，合计 `3*S*(N-1)/N`；TP 每层 4 次 all-reduce（前向 2 + 反向 2）；
  PP 按 stage 边界激活/梯度传递；EP 按 MoE 层 all-to-all 粗估。
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any

from llmbook.config import cfg_get, param_count


def _cfg_dict(config: Any) -> dict[str, Any]:
    if isinstance(config, Mapping):
        d = dict(config)
    else:
        keys = ("n_layer", "d_model", "n_head", "d_ff", "vocab_size", "max_seq_len", "tie_embeddings")
        d = {k: getattr(config, k) for k in keys if hasattr(config, k)}
    if "d_model" not in d or "n_layer" not in d:
        raise ValueError("config 需要包含 GPT 配置字段（n_layer/d_model/...）或为 GPTConfig")
    return d


def exact_param_count(config: Any) -> int:
    """1.5 口径的精确参数量（`param_count` 主项 + 每层 2*d 的 block norm gain）。"""
    cfg = _cfg_dict(config)
    return int(param_count(cfg) + 2 * int(cfg["d_model"]) * int(cfg["n_layer"]))


def _positive_int(value: Any, name: str, *, minimum: int = 1) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{name} 必须是整数 >= {minimum}")
    try:
        iv = int(value)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"{name} 必须是整数 >= {minimum}") from exc
    if iv != value or iv < minimum:
        raise ValueError(f"{name} 必须是整数 >= {minimum}")
    return iv


def _parse_parallel(parallel: Mapping[str, Any] | None) -> dict[str, Any]:
    if parallel is None:
        return {}
    if not isinstance(parallel, Mapping):
        raise TypeError("parallel 必须是 mapping")
    return dict(parallel)


def _parse_strategy(strategy: Mapping[str, Any] | str) -> dict[str, Any]:
    if isinstance(strategy, Mapping):
        return dict(strategy)
    if isinstance(strategy, str):
        out: dict[str, Any] = {}
        for part in strategy.split(","):
            part = part.strip()
            if not part:
                continue
            if "=" not in part:
                raise ValueError("字符串 strategy 需写成 'dp=8,zero_stage=3' 形式")
            k, v = part.split("=", 1)
            out[k.strip()] = int(v.strip()) if re.fullmatch(r"[+-]?\d+", v.strip()) else v.strip()
        return out
    raise TypeError("strategy 必须是 mapping 或 'k=v,k=v' 字符串")


def _run_fields(config: Any, parallel: Mapping[str, Any]) -> dict[str, Any]:
    cfg = _cfg_dict(config)
    p = _parse_parallel(parallel)
    dp = _positive_int(p.get("dp", 1), "dp")
    tp = _positive_int(p.get("tp", 1), "tp")
    pp = _positive_int(p.get("pp", 1), "pp")
    sp = _positive_int(p.get("sp", 1), "sp")
    ep = _positive_int(p.get("ep", 1), "ep")
    raw_zero = p.get("zero_stage", 3 if p.get("fsdp", False) else 0)
    if isinstance(raw_zero, bool):
        raise ValueError("zero_stage 必须为 0/1/2/3")
    try:
        zero_stage = int(raw_zero)
    except Exception as exc:  # noqa: BLE001
        raise ValueError("zero_stage 必须为 0/1/2/3") from exc
    if zero_stage != raw_zero or zero_stage not in {0, 1, 2, 3}:
        raise ValueError("zero_stage 必须为 0/1/2/3")
    micro_batch_size = _positive_int(p.get("micro_batch_size", p.get("batch_size", 1)), "micro_batch_size")
    grad_accum = _positive_int(p.get("grad_accum", 1), "grad_accum")
    seq_len = _positive_int(p.get("seq_len", cfg.get("max_seq_len", 128)), "seq_len")
    mp = bool(p.get("mp", False))
    recompute = bool(p.get("recompute", False))
    moe_frac = float(p.get("moe_frac", 0.0))
    if not (0.0 <= moe_frac < 1.0):
        raise ValueError("moe_frac 必须在 [0,1) 内")
    if ep > 1 and moe_frac <= 0.0:
        raise ValueError("ep>1 需要提供 moe_frac>0（稠密模型不支持专家并行）")
    weight_bytes = int(p.get("weight_bytes", 2 if mp else 4))
    grad_bytes = int(p.get("grad_bytes", weight_bytes))
    master_bytes = int(p.get("master_bytes", 4 if mp else 0))
    act_bytes = int(p.get("activation_bytes", 2 if mp else 4))
    for name, val in (("weight_bytes", weight_bytes), ("grad_bytes", grad_bytes),
                      ("master_bytes", master_bytes), ("activation_bytes", act_bytes)):
        if val < 0:
            raise ValueError(f"{name} 不能为负")
    return {
        "cfg": cfg,
        "dp": dp, "tp": tp, "pp": pp, "sp": sp, "ep": ep,
        "zero_stage": zero_stage, "micro_batch_size": micro_batch_size,
        "grad_accum": grad_accum, "seq_len": seq_len, "mp": mp,
        "recompute": recompute, "moe_frac": moe_frac,
        "weight_bytes": weight_bytes, "grad_bytes": grad_bytes,
        "master_bytes": master_bytes, "activation_bytes": act_bytes,
    }


def _effective_params(P: int, tp: int, pp: int, ep: int, moe_frac: float) -> float:
    if moe_frac > 0.0 and ep > 1:
        p = P * (1.0 - moe_frac) + P * moe_frac / ep
    else:
        p = float(P)
    return p / (tp * pp)


def _activation_elements(cfg: Mapping[str, Any], run: Mapping[str, Any]) -> float:
    """1.5 的 saved-for-backward 激活估算，按 TP/SP/PP/重计算做缩放。"""
    L = int(cfg["n_layer"])
    d = int(cfg["d_model"])
    dff = int(cfg["d_ff"])
    h = int(cfg["n_head"])
    B = run["micro_batch_size"]
    T = run["seq_len"]
    pp = run["pp"]
    per_layer = B * T * (8 * d + 4 * dff) + B * h * T * T
    stage_layers = L / pp
    elems = stage_layers * per_layer + 2 * B * T * d
    elems /= (run["tp"] * run["sp"])
    if pp > 1:
        elems *= pp  # 流水线在途 microbatch：PP 省参数但激活不按 pp 线性省
    if run["recompute"]:
        elems *= 0.25
    return float(elems)


def estimate_memory(config: Any, parallel: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """估算单 rank 显存分项（字节）与总峰值。

    `parallel` 支持：dp/tp/pp/sp/ep、zero_stage(0..3，或 fsdp=True)、mp、micro_batch_size、
    batch_size、grad_accum、seq_len、recompute、moe_frac 以及字节口径覆盖项。
    ZeRO 分片只沿 `dp`；TP/PP 也按参数/激活切分对象建模。
    """
    p = _parse_parallel(parallel)
    run = _run_fields(config, p)
    cfg = run["cfg"]
    L, d = int(cfg["n_layer"]), int(cfg["d_model"])
    P = exact_param_count(cfg)
    P_eff = _effective_params(P, run["tp"], run["pp"], run["ep"], run["moe_frac"])

    dp = run["dp"]
    stage = run["zero_stage"]
    if stage == 0:
        weight_shard = grad_shard = opt_shard = 1
    elif stage == 1:
        weight_shard = grad_shard = 1
        opt_shard = dp
    elif stage == 2:
        weight_shard = 1
        grad_shard = opt_shard = dp
    else:
        weight_shard = grad_shard = opt_shard = dp

    weight_bytes = P_eff * run["weight_bytes"] / weight_shard
    grad_bytes = P_eff * run["grad_bytes"] / grad_shard
    optimizer_bytes = P_eff * 8.0 / opt_shard  # AdamW: 2 个 fp32 moment
    master_weight_bytes = P_eff * run["master_bytes"] / opt_shard if run["mp"] else 0.0
    max_layer_params = max(1.0, P_eff / max(1.0, L / run["pp"]))
    all_gather_peak_bytes = (
        max_layer_params * run["weight_bytes"] if stage == 3 and dp > 1 else 0.0
    )
    activation_bytes = _activation_elements(cfg, run) * run["activation_bytes"]
    static_bytes = weight_bytes + grad_bytes + optimizer_bytes + master_weight_bytes
    total_bytes = static_bytes + activation_bytes + all_gather_peak_bytes

    def gb(x: float) -> float:
        return float(x) / 1e9

    def mb(x: float) -> float:
        return float(x) / 1e6

    breakdown = {
        "weight_bytes": weight_bytes,
        "gradient_bytes": grad_bytes,
        "optimizer_state_bytes": optimizer_bytes,
        "master_weight_bytes": master_weight_bytes,
        "activation_bytes": activation_bytes,
        "zero3_all_gather_peak_bytes": all_gather_peak_bytes,
    }
    return {
        "param_count_formula": int(param_count(cfg)),
        "block_norm_gains": int(2 * d * L),
        "total_params": int(P),
        "effective_params_before_dp": float(P_eff),
        "parallel": {
            "dp": dp, "tp": run["tp"], "pp": run["pp"], "sp": run["sp"], "ep": run["ep"],
            "zero_stage": stage, "mp": run["mp"], "recompute": run["recompute"],
            "micro_batch_size": run["micro_batch_size"], "grad_accum": run["grad_accum"],
            "seq_len": run["seq_len"], "moe_frac": run["moe_frac"],
        },
        "bytes_per_param": {
            "weight": run["weight_bytes"], "grad": run["grad_bytes"],
            "optimizer_moments": 8, "master": run["master_bytes"], "activation": run["activation_bytes"],
        },
        "breakdown_bytes": breakdown,
        "breakdown_mb": {k: mb(v) for k, v in breakdown.items()},
        "static_bytes": static_bytes,
        "total_bytes": total_bytes,
        "static_mb": mb(static_bytes),
        "total_mb": mb(total_bytes),
        "total_gb": gb(total_bytes),
        "formulas": [
            "P = param_count(cfg) + 2*d_model*n_layer",
            "AdamW optimizer states = 2*P*4 bytes（fp32 moments）",
            "activation = 1.5 saved-for-backward formula / (tp*sp) * (pp if pp>1) * (0.25 if recompute)",
            "ZeRO-0/1/2/3 shard weights&grads&optimizer along dp as stage dictates; stage-3 adds largest-layer all-gather peak",
        ],
        "assumptions": "教学估算：忽略 allocator 碎片、CUDA context、通信 buffer 与框架实现差异；FSDP all-gather 峰值按平均单层参数（P_eff/(L/pp)，含 embedding 摊薄）保守近似。",
    }


def estimate_traffic(config: Any, strategy: Mapping[str, Any] | str) -> dict[str, Any]:
    """估算单 rank 每优化器步的通信量分项。

    `strategy` 为 mapping 或 `'k=v,k=v'` 字符串；键与 `estimate_memory` 的 parallel 相同。
    返回 `components_bytes`、`per_rank_total_bytes`、`cluster_total_bytes` 与公式说明。
    """
    st = _parse_strategy(strategy)
    run = _run_fields(config, st)
    cfg = run["cfg"]
    L, d, h = int(cfg["n_layer"]), int(cfg["d_model"]), int(cfg["n_head"])
    P = exact_param_count(cfg)
    P_local = _effective_params(P, run["tp"], run["pp"], run["ep"], run["moe_frac"])
    dp = run["dp"]
    S_local = P_local * run["grad_bytes"]
    f = (dp - 1) / dp if dp > 0 else 0.0
    stage = run["zero_stage"]

    components = {
        "gradient_allreduce_bytes": 0.0,
        "gradient_reduce_scatter_bytes": 0.0,
        "param_all_gather_bytes": 0.0,
        "param_all_gather_forward_bytes": 0.0,
        "param_all_gather_backward_bytes": 0.0,
        "tp_allreduce_bytes": 0.0,
        "pp_boundary_bytes": 0.0,
        "ep_all_to_all_bytes": 0.0,
    }
    if stage == 0:
        components["gradient_allreduce_bytes"] = 2.0 * S_local * f
    elif stage in (1, 2):
        components["gradient_reduce_scatter_bytes"] = S_local * f
        components["param_all_gather_bytes"] = S_local * f
    else:
        components["param_all_gather_forward_bytes"] = S_local * f
        components["param_all_gather_backward_bytes"] = S_local * f
        components["gradient_reduce_scatter_bytes"] = S_local * f

    B = run["micro_batch_size"]
    T = run["seq_len"]
    acts = run["activation_bytes"]
    ga = run["grad_accum"]
    tp = run["tp"]
    if tp > 1:
        components["tp_allreduce_bytes"] = 8.0 * L * B * T * d * acts * ((tp - 1) / tp) * ga
    pp = run["pp"]
    if pp > 1:
        components["pp_boundary_bytes"] = 2.0 * B * T * d * acts * ((pp - 1) / pp) * ga
    ep = run["ep"]
    if ep > 1 and run["moe_frac"] > 0.0:
        n_moe_layers = int(st.get("n_moe_layers", L)) if isinstance(st, Mapping) else L
        n_moe_layers = max(1, min(L, n_moe_layers))
        components["ep_all_to_all_bytes"] = 2.0 * B * T * d * acts * ((ep - 1) / ep) * n_moe_layers * ga

    per_rank = float(sum(components.values()))
    world_size = dp * tp * pp * run["ep"]
    return {
        "parallel": {
            "dp": dp, "tp": tp, "pp": pp, "sp": run["sp"], "ep": ep,
            "zero_stage": stage, "mp": run["mp"], "micro_batch_size": B,
            "grad_accum": ga, "seq_len": T, "moe_frac": run["moe_frac"],
        },
        "gradient_tensor_bytes_per_rank": S_local,
        "ring_factor": f,
        "world_size": world_size,
        "components_bytes": components,
        "components_gb": {k: v / 1e9 for k, v in components.items()},
        "per_rank_total_bytes": per_rank,
        "per_rank_total_gb": per_rank / 1e9,
        "cluster_total_bytes": per_rank * world_size,
        "cluster_total_gb": per_rank * world_size / 1e9,
        "formulas": [
            "DDP: allreduce_rank = 2*S*(N-1)/N; S = local gradient bytes",
            "ZeRO-1/2: reduce_scatter + all_gather = S*(N-1)/N + S*(N-1)/N (same total as DDP)",
            "ZeRO-3/FSDP: all_gather_forward + all_gather_backward + reduce_scatter = 3*S*(N-1)/N",
            "TP: 4 allreduce/layer/microbatch (2 fwd + 2 bwd), each ring allreduce = 2*X*(tp-1)/tp",
            "PP: 2 boundary transfers/microbatch * (pp-1)/pp * grad_accum",
            "EP: dispatch+combine all-to-all on MoE layers (teaching approximation)",
        ],
        "assumptions": "通信量按每优化器步、单 rank、环形集合通信粗估；未计 overlap、拓扑、协议头与重计算额外前向。",
    }



# ---------------- 5.4 推理并行估算（CPU-only） ----------------
def estimate_comm_tp(
    tp: int,
    d_model: int,
    n_layers: int,
    dtype_bytes: int = 2,
    batch: int = 1,
    seq_len: int = 1,
) -> dict[str, float]:
    """每 decode/prefill 步的 TP all-reduce 通信量粗估。

    假设每层前向有 2 次 all-reduce（attention 输出与 MLP 输出），环形 all-reduce
    的每卡发送量为 2*X*(tp-1)/tp，其中 X = batch*seq*d_model*dtype_bytes。
    """
    if tp < 1 or d_model < 1 or n_layers < 1 or dtype_bytes < 1:
        raise ValueError("TP 与维度参数必须为正")
    x = float(batch * seq_len * d_model * dtype_bytes)
    per_ar = 2.0 * x * (tp - 1) / tp
    total = 2.0 * n_layers * per_ar
    return {"activation_bytes": x, "allreduce_per_layer": per_ar,
            "comm_bytes_per_step": total, "comm_gb_per_step": total / 1e9}


def estimate_kv_transfer(replicas: int, kv_bytes: float) -> dict[str, float]:
    """多副本无共享前缀时，额外副本需承担的 KV 传输/复制量（粗估）。"""
    if replicas < 1 or kv_bytes < 0:
        raise ValueError("replicas 需 >=1，kv_bytes 需非负")
    copied = (replicas - 1) * kv_bytes
    return {"replicas": float(replicas), "kv_bytes": float(kv_bytes),
            "kv_bytes_transferred": float(copied),
            "transfer_ratio_to_one_replica": float(copied / max(1e-9, kv_bytes))}


def compare_strategies(cfg: Mapping[str, Any], world_size: int) -> dict[str, Any]:
    """比较 TP、PP、多副本 DP 三种推理并行策略的显存与通信估算。"""
    if world_size < 1:
        raise ValueError("world_size 必须 >=1")
    L = int(cfg.get("n_layers", 12))
    d = int(cfg.get("d_model", 768))
    params = int(cfg.get("params", 6 * L * d * d))
    dtype_bytes = int(cfg.get("dtype_bytes", 2))
    batch = int(cfg.get("batch", 1))
    seq_len = int(cfg.get("seq_len", 1))
    kv_bytes = float(cfg.get("kv_bytes", 2 * batch * seq_len * L * d * dtype_bytes))
    weight_bytes = params * dtype_bytes
    strategies: dict[str, Any] = {}
    for name, ws in (("tp", world_size), ("pp", world_size), ("replica", world_size)):
        if name == "tp":
            mem = weight_bytes / ws + kv_bytes / ws + 0.02 * weight_bytes
            comm = estimate_comm_tp(ws, d, L, dtype_bytes, batch, seq_len)["comm_bytes_per_step"]
            efficiency = 1.0 / (1.0 + comm / max(1.0, weight_bytes / ws))
        elif name == "pp":
            mem = weight_bytes / ws + kv_bytes / ws + 0.01 * weight_bytes
            comm = 2.0 * batch * seq_len * d * dtype_bytes * (ws - 1)
            bubble = (ws - 1) / (ws + 1) if ws > 1 else 0.0
            efficiency = 1.0 / (1.0 + bubble + comm / max(1.0, weight_bytes / ws))
        else:
            mem = weight_bytes + kv_bytes + 0.02 * weight_bytes
            comm = 0.0
            efficiency = 1.0 / max(1.0, 1.0 + 0.0)  # 每副本独立有效
        strategies[name] = {
            "parallel_degree": ws, "mem_per_replica": mem, "mem_per_replica_gb": mem / 1e9,
            "comm_bytes_per_step": comm, "efficiency_proxy": efficiency,
        }
    return {
        "config": {"n_layers": L, "d_model": d, "params": params, "dtype_bytes": dtype_bytes,
                   "batch": batch, "seq_len": seq_len, "kv_bytes": kv_bytes, "world_size": world_size},
        "strategies": strategies,
        "kv_transfer_all_replicas": estimate_kv_transfer(world_size, kv_bytes),
    }
__all__ = ["exact_param_count", "estimate_memory", "estimate_traffic", "estimate_comm_tp", "estimate_kv_transfer", "compare_strategies"]
