"""5.5 部署与运维：单位 token 成本与容量规划。"""

from __future__ import annotations

import math


def unit_cost(
    tokens: int,
    hw_hours: float,
    hourly_cost: float,
    success_rate: float = 1.0,
    retry_rate: float = 0.0,
) -> dict[str, float]:
    """每 1k 成功输出 token 的成本（含重试与失败折算）。"""
    if tokens <= 0 or hw_hours < 0 or hourly_cost < 0:
        raise ValueError("tokens 需为正，成本参数需非负")
    if not (0 < success_rate <= 1):
        raise ValueError("success_rate 需在 (0,1]")
    effective_tokens = tokens * success_rate / (1.0 + retry_rate)
    total_cost = hw_hours * hourly_cost
    return {
        "cost_per_1k_tokens": total_cost / max(1e-9, effective_tokens / 1000.0),
        "effective_tokens": effective_tokens,
        "total_cost": total_cost,
    }


def capacity_plan(
    arrival_rate_peak: float,
    tpot_s: float,
    slo: float,
    replicas: int | None = None,
    avg_output_tokens: int = 1,
) -> dict[str, float | int | bool]:
    """按峰值到达率与单请求服务时长估算副本数。

    tpot_s 为每输出 token 的服务秒数；服务时间 = tpot_s × avg_output_tokens。
    slo 为目标利用率上限（如 0.7 预留波动与故障冗余）。
    """
    if arrival_rate_peak < 0 or tpot_s <= 0 or not (0 < slo <= 1):
        raise ValueError("参数需满足 arrival>=0, tpot>0, 0<slo<=1")
    load = arrival_rate_peak * tpot_s * avg_output_tokens  # 同时服务请求数（Erlang 负载）
    needed = max(1, math.ceil(load / slo))
    chosen = int(replicas) if replicas else needed
    utilization = load / max(1, chosen)
    return {
        "offered_load": load,
        "replicas_required": needed,
        "replicas": chosen,
        "utilization": utilization,
        "idle_ratio": max(0.0, 1.0 - utilization),
        "slo_met": bool(utilization <= slo + 1e-12),
        "slo_target": slo,
    }