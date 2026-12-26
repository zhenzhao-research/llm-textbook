"""5.3 推理服务调度：静态批处理 vs continuous batching 的离散事件模拟。"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Any, Iterable


@dataclass
class Request:
    id: int
    n_in: int
    n_out: int
    arrive_at: float


class EventQueue:
    """最小事件堆：put(event_time, payload) / pop()。"""

    def __init__(self):
        self._heap: list[tuple[float, int, Any]] = []
        self._seq = 0

    def put(self, time: float, payload: Any) -> None:
        heapq.heappush(self._heap, (float(time), self._seq, payload))
        self._seq += 1

    def pop(self) -> tuple[float, Any] | None:
        if not self._heap:
            return None
        t, _, payload = heapq.heappop(self._heap)
        return t, payload

    def __len__(self) -> int:
        return len(self._heap)


def _percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    xs = sorted(values)
    idx = min(len(xs) - 1, max(0, math.ceil(q * len(xs)) - 1))
    return float(xs[idx])


def schedule_static(requests: Iterable[Request], batch_size: int,
                    prefill_rate: float = 128.0) -> dict[str, Any]:
    """整批凑齐后执行；批内 prefill 并行，decode 按最长输出拖到整批结束。"""
    reqs = sorted(requests, key=lambda r: (r.arrive_at, r.id))
    ttfts, latencies, tputs = [], [], []
    finish_all = 0.0
    token_total = 0
    busy_slot_time = sum(r.n_in / prefill_rate + r.n_out for r in reqs)
    server_free = 0.0
    for start in range(0, len(reqs), batch_size):
        batch = reqs[start:start + batch_size]
        t0 = max(server_free, max(r.arrive_at for r in batch))
        prefill = max(r.n_in for r in batch) / prefill_rate
        decode = max(r.n_out for r in batch)
        finish = t0 + prefill + decode
        server_free = finish
        for r in batch:
            ttfts.append(t0 + prefill - r.arrive_at)
            latencies.append(finish - r.arrive_at)
            tputs.append((finish - (t0 + prefill)) / max(1, r.n_out))
            token_total += r.n_out
        finish_all = max(finish_all, finish)
    return {
        "ttft": ttfts, "tpot": tputs, "latency": latencies,
        "ttft_mean": sum(ttfts) / max(1, len(ttfts)),
        "ttft_p99": _percentile(ttfts, 0.99),
        "tpot_mean": sum(tputs) / max(1, len(tputs)),
        "tokens_per_s": token_total / max(finish_all, 1e-9),
        "utilization": busy_slot_time / max(batch_size * finish_all, 1e-9),
        "preemptions": 0,
    }


def schedule_continuous(requests: Iterable[Request], batch_size: int,
                        chunk: int = 128, prefill_rate: float = 128.0) -> dict[str, Any]:
    """时间步进模拟：每个时刻填满空闲槽，新请求先 prefill 再逐步 decode。"""
    reqs = sorted(requests, key=lambda r: (r.arrive_at, r.id))
    waiting = list(reqs)
    active: list[dict[str, Any]] = []
    ttfts, tputs, latencies, finish_times = [], [], [], []
    token_total = 0
    busy_slot_time = sum(r.n_in / prefill_rate + r.n_out for r in reqs)
    t = 0.0
    max_t = 100000.0
    while (waiting or active) and t < max_t:
        # 每步开始时，槽位为空就按到达顺序填入
        active = [a for a in active if not a["done"]]
        free = batch_size - len(active)
        while free > 0 and waiting and waiting[0].arrive_at <= t:
            r = waiting.pop(0)
            steps = max(1, math.ceil(r.n_in / max(1, chunk)))
            active.append({"r": r, "prefill_left": steps, "out_left": r.n_out,
                           "first_t": None, "done": False, "decoded": 0})
            free -= 1
        for a in active:
            r = a["r"]
            if a["prefill_left"] > 0:
                a["prefill_left"] -= 1
                if a["prefill_left"] == 0:
                    a["first_t"] = t + 1.0  # prefill 完成后的下一时刻产出首 token
            elif a["out_left"] > 0:
                a["out_left"] -= 1
                a["decoded"] += 1
                token_total += 1
                if a["out_left"] == 0:
                    a["done"] = True
                    finish = t + 1.0
                    first = a["first_t"] if a["first_t"] is not None else finish
                    ttfts.append(first - r.arrive_at)
                    latencies.append(finish - r.arrive_at)
                    tputs.append((finish - first) / max(1, r.n_out))
                    finish_times.append(finish)
        t += 1.0
    makespan = max(finish_times) if finish_times else 1.0
    return {
        "ttft": ttfts, "tpot": tputs, "latency": latencies,
        "ttft_mean": sum(ttfts) / max(1, len(ttfts)),
        "ttft_p99": _percentile(ttfts, 0.99),
        "tpot_mean": sum(tputs) / max(1, len(tputs)),
        "tokens_per_s": token_total / max(makespan, 1e-9),
        "utilization": busy_slot_time / max(batch_size * makespan, 1e-9),
        "preemptions": 0,
    }


def simulate(requests: Iterable[Request], policy: str = "continuous",
             batch_size: int = 8, chunk: int = 128) -> dict[str, Any]:
    """统一入口：policy ∈ {static, continuous}。"""
    reqs = list(requests)
    if policy == "static":
        return schedule_static(reqs, batch_size)
    if policy == "continuous":
        return schedule_continuous(reqs, batch_size, chunk=chunk)
    raise ValueError("policy 必须是 static 或 continuous")