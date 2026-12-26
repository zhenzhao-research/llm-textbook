"""卷 5 综合项目：mini 推理服务方案（延迟/投机解码/调度/并行通信/成本容量/压测）。"""
from __future__ import annotations

import json
import time

from projects.common import ROOT, load_metrics, rubric, save_bar_svg, write_report

OUT = ROOT / "outputs/v05/project"


def main() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    m1, m2, m3 = load_metrics("v05", "01"), load_metrics("v05", "02"), load_metrics("v05", "03")
    m4, m5, m6 = load_metrics("v05", "04"), load_metrics("v05", "05"), load_metrics("v05", "06")
    hi = m3["high_load"]
    speed_static = hi["continuous"]["tokens_per_s"] / hi["static"]["tokens_per_s"]
    best_cost = min(m5["cost_rows"], key=lambda r: r["cost_per_1k_tokens"])
    worst_cost = max(m5["cost_rows"], key=lambda r: r["cost_per_1k_tokens"])
    prof = m1
    spec = m2["best"]

    save_bar_svg(
        OUT / "overview.svg",
        ["static", "continuous"],
        [("TTFT mean (ms)", [hi["static"]["ttft_mean"], hi["continuous"]["ttft_mean"]]),
         ("TTFT p99 (ms)", [hi["static"]["ttft_p99"], hi["continuous"]["ttft_p99"]]),
         ("tokens/s ×100", [hi["static"]["tokens_per_s"] * 100, hi["continuous"]["tokens_per_s"] * 100])],
        "Vol.5 inference: static vs continuous batching at arrival 3.2", "ms / scaled throughput",
    )

    checks = [
        {"id": "R1", "criterion": "单请求延迟/显存估算区分 prefill 与 decode 的瓶颈",
         "passed": bool(prof["bound_prefill"] in ("compute", "memory") and prof["bound_decode"] == "memory"
                        and prof["weights_bytes"] > prof["kv_cache_bytes"] > 0
                        and prof["tpot_ms_est"] < prof["ttft_ms_est"]),
         "detail": f"参数量 {prof['params']:,}、权重 {prof['weights_bytes']/1e6:.2f} MB、KV cache {prof['kv_cache_bytes']/1024:.0f} KB；prefill 瓶颈={prof['bound_prefill']}、decode 瓶颈={prof['bound_decode']}；ridge={prof['ridge_point']:.2f} FLOP/byte；TTFT≈{prof['ttft_ms_est']:.2f} ms、TPOT≈{prof['tpot_ms_est']:.3f} ms。",
         "evidence": ["outputs/v05/ch01.json#metrics"]},
        {"id": "R2", "criterion": "投机解码给出接受率-加速比曲线，记录理论/模拟/经验三种口径",
         "passed": bool(spec["m"] >= 4 and spec["theoretical_speedup"] > 2.0
                        and abs(spec["theoretical_speedup"] - spec["simulated_speedup"]) < 0.2
                        and 0 < spec["empirical_accept_rate"] < 1),
         "detail": f"最优 m={spec['m']}（gap={spec['gap']}, blend={spec['blend']}）：单 token 接受 {spec['single_token_accept']:.3f}、全链 {spec['full_chain_accept']:.3f}、经验接受率 {spec['empirical_accept_rate']:.3f}；理论加速 {spec['theoretical_speedup']:.2f}×、模拟 {spec['simulated_speedup']:.2f}×；草稿模型成本/分布失配是外推边界。",
         "evidence": ["outputs/v05/ch02.json#metrics.best"]},
        {"id": "R3", "criterion": "高负载下 continuous batching 的 TTFT/吞吐/利用率优于 static，并保留抢占记录",
         "passed": bool(hi["continuous"]["ttft_mean"] < hi["static"]["ttft_mean"]
                        and hi["continuous"]["ttft_p99"] < hi["static"]["ttft_p99"]
                        and speed_static > 1.5 and hi["continuous"]["utilization"] > 0.7),
         "detail": f"到达率 3.2 时 static TTFT mean/p99 {hi['static']['ttft_mean']:.1f}/{hi['static']['ttft_p99']:.1f} ms，continuous {hi['continuous']['ttft_mean']:.1f}/{hi['continuous']['ttft_p99']:.1f} ms；吞吐 {hi['static']['tokens_per_s']:.2f}→{hi['continuous']['tokens_per_s']:.2f} tokens/s（{speed_static:.2f}×），利用率 {hi['static']['utilization']:.2f}→{hi['continuous']['utilization']:.2f}；preemptions static/continuous={hi['static']['preemptions']}/{hi['continuous']['preemptions']}。",
         "evidence": ["outputs/v05/ch03.json#metrics.high_load"]},
        {"id": "R4", "criterion": "并行通信账区分 TP/PP/副本的显存、效率代理与通信量",
         "passed": bool(m4["tp_comm_world8"]["comm_bytes_per_step"] > m4["kv_transfer_world8"]["kv_bytes_transferred"] / 100
                        and m4["kv_transfer_world8"]["transfer_ratio_to_one_replica"] == 7.0
                        and len(m4["runs"]) >= 1),
         "detail": f"48 层 4.83B 模型：TP2/PP2 单副本显存 {m4['runs'][0]['strategies']['tp']['mem_per_replica_gb']:.2f}/{m4['runs'][0]['strategies']['pp']['mem_per_replica_gb']:.2f} GB、效率代理 {m4['runs'][0]['strategies']['tp']['efficiency_proxy']:.3f}/{m4['runs'][0]['strategies']['pp']['efficiency_proxy']:.3f}；world8 TP 每步通信 {m4['tp_comm_world8']['comm_bytes_per_step']/1e6:.2f} MB；KV 迁移携带 {m4['kv_transfer_world8']['kv_bytes_transferred']/1e6:.2f} MB（单副本的 7 倍）。",
         "evidence": ["outputs/v05/ch04.json#metrics"]},
        {"id": "R5", "criterion": "成本/容量把失败重试、有效 token 与 SLO 欠配置纳入，不只看名义吞吐",
         "passed": bool(best_cost["cost_per_1k_tokens"] < worst_cost["cost_per_1k_tokens"] * 0.5
                        and best_cost["success_rate"] > 0.95
                        and not m5["underprovisioned"]["slo_met"]
                        and all(r["slo_met"] for r in m5["capacity_rows"])),
         "detail": f"最低成本配置 {best_cost['name']} ${best_cost['cost_per_1k_tokens']:.5f}/1k tokens（成功率 {best_cost['success_rate']:.2f}），最差 {worst_cost['name']} ${worst_cost['cost_per_1k_tokens']:.5f}；容量表满载利用率 {m5['capacity_rows'][-1]['utilization']:.2f}；欠配置（3 副本 vs 需 {m5['underprovisioned']['replicas_required']}）SLO met={m5['underprovisioned']['slo_met']}；小模型压测峰值内存 {m6['rows'][-1]['peak_mem_mb']:.2f} MB、TPOT 代理 {m6['rows'][-1]['tpot_ms_proxy']:.2f} ms。",
         "evidence": ["outputs/v05/ch05.json#metrics", "outputs/v05/ch06.json#rows"]},
    ]
    rub = rubric(checks)
    payload = {
        "volume": 5, "name": "mini 推理服务方案", "seed": 42,
        "service_plan": {
            "single_request": {"ttft_ms": prof["ttft_ms_est"], "tpot_ms": prof["tpot_ms_est"],
                               "bound_prefill": prof["bound_prefill"], "bound_decode": prof["bound_decode"],
                               "weights_bytes": prof["weights_bytes"], "kv_cache_bytes": prof["kv_cache_bytes"]},
            "speculative_best": {"m": spec["m"], "speedup_theoretical": spec["theoretical_speedup"],
                                 "speedup_simulated": spec["simulated_speedup"]},
            "high_load": {"arrival_rate": hi["static"]["arrival_rate"],
                          "static_ttft_mean": hi["static"]["ttft_mean"],
                          "continuous_ttft_mean": hi["continuous"]["ttft_mean"],
                          "throughput_gain": speed_static},
            "best_cost_config": best_cost["name"],
            "best_cost_per_1k_tokens": best_cost["cost_per_1k_tokens"],
            "capacity_replicas_at_load10": m5["capacity_rows"][-1]["replicas_required"],
        },
        "rubric": rub,
        "artifacts": ["outputs/v05/project/report.md", "outputs/v05/project/overview.svg"],
        "runtime_sec": round(time.time() - t0, 3),
    }
    (ROOT / "outputs/v05/project.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(
        OUT / "report.md", "卷 5 综合项目：mini 推理服务方案",
        f"以 CPU 可验证的模型整合单请求估算、投机解码、调度、并行通信、成本容量与压测；rubric {rub['n_passed']}/{rub['n_checks']}（score {rub['score']}）。",
        [("1. 单请求与瓶颈", f"1.18M 参数模型权重 {prof['weights_bytes']/1e6:.2f} MB、KV {prof['kv_cache_bytes']/1024:.0f} KB（B=1）；prefill={prof['bound_prefill']}、decode={prof['bound_decode']}；估算 TTFT {prof['ttft_ms_est']:.2f} ms、TPOT {prof['tpot_ms_est']:.3f} ms（仅估算，不含排队）。"),
         ("2. 投机解码", f"最优配置 m={spec['m']}、blend={spec['blend']}：单 token 接受率 {spec['single_token_accept']:.3f}，理论/模拟加速 {spec['theoretical_speedup']:.2f}×/{spec['simulated_speedup']:.2f}×。加速取决于接受率、m 与草稿成本，分布失配时可能变慢。"),
         ("3. 调度与并行", f"高负载 3.2 req/s 下 continuous batching 将平均 TTFT {hi['static']['ttft_mean']:.1f}→{hi['continuous']['ttft_mean']:.1f} ms、p99 {hi['static']['ttft_p99']:.1f}→{hi['continuous']['ttft_p99']:.1f} ms，吞吐提升 {speed_static:.2f}×；并行账本区分 TP 通信（每步 {m4['tp_comm_world8']['comm_bytes_per_step']/1e6:.2f} MB）与 KV 迁移（{m4['kv_transfer_world8']['kv_bytes_transferred']/1e6:.2f} MB）。"),
         ("4. 成本与容量", f"同等预算下 {best_cost['name']} 成本 ${best_cost['cost_per_1k_tokens']:.5f}/1k tokens 最低；到达率 4.0 峰值需 {m5['capacity_rows'][-1]['replicas_required']} 副本；3 副本欠配置时 SLO met=False，不能按名义吞吐排班。")],
        checks,
    )
    print(json.dumps({"rubric": f"{rub['n_passed']}/{rub['n_checks']}", "score": rub["score"]}, ensure_ascii=False))
    return 0 if rub["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())