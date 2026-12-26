"""卷 2 综合项目：预训练预算与 Scaling 报告（数据→稳定性→并行显存→Chinchilla→长上下文）。"""
from __future__ import annotations

import json
import time

from projects.common import ROOT, load_metrics, rubric, save_bar_svg, write_report

OUT = ROOT / "outputs/v02/project"


def main() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    m2, m5, m6 = load_metrics("v02", "02"), load_metrics("v02", "05"), load_metrics("v02", "06")
    m7, m8 = load_metrics("v02", "07"), load_metrics("v02", "08")
    a21 = min(m7["allocation"], key=lambda a: abs(a["budget_flops"] - 1e21))
    a23 = min(m7["allocation"], key=lambda a: abs(a["budget_flops"] - 1e23))
    exps = m7["fit_exponents"]
    strat = {x["name"]: x["memory_gb"] for x in m6["strategy_table"]}
    best_strat = min(strat, key=strat.get)
    orig = m8["needle_by_position"]["mean_by_length"]["original"]
    pi = m8["needle_by_position"]["mean_by_length"]["interpolated"]
    spike = m5["spike_experiment"]

    save_bar_svg(
        OUT / "overview.svg",
        ["ddp_dp8", "zero3_dp8", "tp4_pp2_dp2", "tp4_zero3_pp2"],
        [("memory GB", [strat[k] for k in ["ddp_dp8", "zero3_dp8", "tp4_pp2_dp2", "tp4_zero3_pp2"]])],
        "Vol.2 budget: training memory per rank by parallel strategy", "GB",
    )

    checks = [
        {"id": "R1", "criterion": "数据去重、PII 清理与污染标记有量化结果和边界",
         "passed": bool(m2["pii_remaining_after_mask"] == 0 and m2["token_after_dedup"] < m2["token_before"]
                        and m2["contam_flags"]["injected_flagged"] == m2["contam_flags"]["injected_total"]
                        and m2["contam_flags"]["false_positive_vs_bench"] == 0),
         "detail": f"token {m2['token_before']:,}→去重后 {m2['token_after_dedup']:,}；PII 残留 {m2['pii_remaining_after_mask']}；注入污染 {m2['contam_flags']['injected_flagged']}/{m2['contam_flags']['injected_total']} 被标记，误伤 {m2['contam_flags']['false_positive_vs_bench']}；注意小数据上的规则不能替代全量审计。",
         "evidence": ["outputs/v02/ch02.json#metrics.token_after_dedup", "outputs/v02/ch02.json#metrics.contam_flags"]},
        {"id": "R2", "criterion": "稳定性实验给出 lr×accum 扫描、梯度裁剪与 spike 注入对照",
         "passed": bool(len(m5["scan"]) >= 4 and spike["clip"]["val_after_bad"] < spike["clip"]["val_before_bad"]
                        and spike["clip"]["val_end"] < spike["no_clip"]["val_end"]),
         "detail": f"扫描 {len(m5['scan'])} 组 lr×accum；spike 注入后 clip 的 val {spike['clip']['val_before_bad']:.3f}→{spike['clip']['val_after_bad']:.3f}→终值 {spike['clip']['val_end']:.3f}，不裁剪终值 {spike['no_clip']['val_end']:.3f}；clip 记录 {spike['clip']['clipped_count']} 次裁剪。",
         "evidence": ["outputs/v02/ch05.json#metrics.scan", "outputs/v02/ch05.json#metrics.spike_experiment"]},
        {"id": "R3", "criterion": "并行策略显存账与 CPU DDP 数值对齐均有实测",
         "passed": bool(strat["zero3_dp8"] < strat["ddp_dp8"] and strat[best_strat] < 1.0
                        and m6["ddp_grad_max_diff"] < 1e-6 and m6["ddp_demo"]["passed"]),
         "detail": f"ddp_dp8 {strat['ddp_dp8']:.3f} GB→zero3_dp8 {strat['zero3_dp8']:.3f} GB→{best_strat} {strat[best_strat]:.3f} GB（单卡）；CPU Gloo DDP grad max diff {m6['ddp_grad_max_diff']:.2e}，update max diff {m6['ddp_demo']['ddp_update_max_diff']:.2e}。",
         "evidence": ["outputs/v02/ch06.json#metrics.strategy_table", "outputs/v02/ch06.json#metrics.ddp_demo"]},
        {"id": "R4", "criterion": "Scaling 拟合报告指数、区间、预算最优点与外推标记",
         "passed": bool(exps["converged"] and exps["mape"] < 0.02
                        and m7["bootstrap"]["ci"]["alpha"]["p05"] < exps["alpha"] < m7["bootstrap"]["ci"]["alpha"]["p95"]
                        and not a21["extrapolated"] and a23["extrapolated"]
                        and a21["neighbor_check"]["is_local_minimum"]),
         "detail": f"alpha={exps['alpha']:.3f}（bootstrap 5–95% [{m7['bootstrap']['ci']['alpha']['p05']:.3f}, {m7['bootstrap']['ci']['alpha']['p95']:.3f}]）、beta={exps['beta']:.3f}，MAPE {exps['mape']*100:.2f}%；C=1e21 最优 N={a21['params']/1e9:.2f}B、D={a21['tokens']/1e9:.1f}B、L={a21['predicted_loss']:.3f}（局部最小={a21['neighbor_check']['is_local_minimum']}）；C=1e23 标为外推。",
         "evidence": ["outputs/v02/ch07.json#metrics.fit_exponents", "outputs/v02/ch07.json#metrics.allocation"]},
        {"id": "R5", "criterion": "长上下文评测显示退化与位置插值修复，且方法边界清楚",
         "passed": bool(orig["512"] < 0.6 and pi["512"] > 0.95 and m8["rope_check"]["pi_changes_relative_angle"]),
         "detail": f"训练长 64 的 MiniGPT 在 512 长度 passkey 准确率原模型 {orig['512']:.2f}，位置插值后 {pi['512']:.2f}；384 长度 {orig['384']:.2f}→{pi['384']:.2f}。PI 改动相对角度，非免费午餐。",
         "evidence": ["outputs/v02/ch08.json#metrics.needle_by_position"]},
    ]
    rub = rubric(checks)
    payload = {
        "volume": 2, "name": "预训练预算与 Scaling 报告", "seed": 42,
        "budget_plan": {
            "compute_flops": 1e21, "optimal_params": a21["params"], "optimal_tokens": a21["tokens"],
            "tokens_per_param": a21["tokens_per_param"], "predicted_loss": a21["predicted_loss"],
            "bootstrap_band": a21.get("bootstrap_band"), "strategy_memory_gb": strat,
            "best_strategy": best_strat, "external_range_note": "1e23/1e25 为外推，不作为承诺",
        },
        "rubric": rub,
        "artifacts": ["outputs/v02/project/report.md", "outputs/v02/project/overview.svg"],
        "runtime_sec": round(time.time() - t0, 3),
    }
    (ROOT / "outputs/v02/project.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_report(
        OUT / "report.md", "卷 2 综合项目：预训练预算与 Scaling 报告",
        f"给定 1e21 FLOPs 预算，整合数据清洗、稳定性、并行显存、Chinchilla 拟合与长上下文评测；rubric {rub['n_passed']}/{rub['n_checks']}（score {rub['score']}）。",
        [("1. 预算结论", f"按本仓库在数字化 Hoffmann 曲线上拟合的 L(N,D) 指数（alpha={exps['alpha']:.3f}, beta={exps['beta']:.3f}，MAPE {exps['mape']*100:.2f}%），C=1e21 最优约 N={a21['params']/1e9:.2f}B、D={a21['tokens']/1e9:.1f}B token，tokens/param={a21['tokens_per_param']:.1f}，预测损失 {a21['predicted_loss']:.3f}；1e23 以上为外推。"),
         ("2. 数据与稳定性", f"清洗后 token {m2['token_after_dedup']:,}，PII 残留 0；lr×accum 扫描覆盖 {len(m5['scan'])} 组配置；梯度裁剪在注入 spike 后终值 {spike['clip']['val_end']:.3f} 优于不裁剪 {spike['no_clip']['val_end']:.3f}。"),
         ("3. 显存与并行", f"同一 137.8M 参数模型单 rank 显存从 ddp_dp8 {strat['ddp_dp8']:.3f} GB 压到 {best_strat} {strat[best_strat]:.3f} GB；CPU Gloo 2 进程 DDP 梯度一致误差 {m6['ddp_grad_max_diff']:.2e}，只证明数值正确性，不代表多机吞吐。"),
         ("4. 长上下文", f"原模型长度 512 passkey {orig['512']:.2f}→PI {pi['512']:.2f}；384 {orig['384']:.2f}→{pi['384']:.2f}；PI 通过缩小位置索引扩张训练范围，未增加训练算力，但改动相对角度，需与任务联合评测。")],
        checks,
    )
    print(json.dumps({"rubric": f"{rub['n_passed']}/{rub['n_checks']}", "score": rub["score"]}, ensure_ascii=False))
    return 0 if rub["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())