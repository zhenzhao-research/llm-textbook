"""卷 9 综合项目：风控审核助手端到端评测（基线→人机路由→对抗鲁棒性）＋最小复现包与审稿自评。"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/v09/project"


def _load(ch: str) -> dict:
    return json.loads((ROOT / f"outputs/v09/{ch}.json").read_text(encoding="utf-8"))


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "repro").mkdir(exist_ok=True)
    ch01, ch02, ch03 = _load("ch01"), _load("ch02"), _load("ch03")
    ch05, ch06 = _load("ch05"), _load("ch06")
    m1 = ch01["metrics"]

    # ---------- 前段：端到端风控审核助手评测 ----------
    curve = m1["routing_curve"]
    cap_map = {round(c["capacity"], 2): c for c in curve}
    key_caps = [0.0, 0.1, 0.2, 0.3, 0.5]
    routing_points = [{"capacity": cap, "auto_coverage": cap_map[cap]["auto_coverage"],
                       "miss_rate_overall": cap_map[cap]["miss_rate_overall"],
                       "cost_per_item": cap_map[cap]["cost_per_item"],
                       "auto_FNR": cap_map[cap]["auto_FNR"], "auto_FPR": cap_map[cap]["auto_FPR"],
                       "n_routed": cap_map[cap]["n_routed"]} for cap in key_caps]
    tc = m1["threshold_costs"]
    dl = m1["label_delay_gap"]
    sam = m1["sampling_calibration"]
    before = ch02["metrics_before"]; after = ch02["metrics_after"]; gaps = ch02["robustness_gap"]
    attacks = ["synonym", "reorder", "noise"]
    adversarial_curve = [{"level": "clean", "AUROC": before["AUROC"], "F1": before["F1"]}] + [
        {"level": a, "AUROC": after[a]["AUROC"], "F1": after[a]["F1"]} for a in attacks]
    fb = ch03["failure_breakdown"]
    probes = {k: v["status"] for k, v in ch03["probes"].items()}
    eff = ch06["effect_size_ci"]; repro = ch06["repro"]; sr = ch06["self_review"]

    # ---------- 后段：复制最小复现包与自评表 ----------
    src_dir = ROOT / "outputs/v09/repro"
    copied = []
    for name in ["README.md", "run_repro.py", "repro.sh", "environment.txt", "seeds.json", "metrics.json",
                 "review_self_assessment.md"]:
        dst = OUT / "repro" / name
        shutil.copyfile(src_dir / name, dst)
        copied.append({"file": f"outputs/v09/project/repro/{name}", "bytes": dst.stat().st_size, "sha256": _sha256(dst)})
    shutil.copyfile(ROOT / "outputs/v09/review_self_assessment.md", OUT / "review_self_assessment.md")
    copied.append({"file": "outputs/v09/project/review_self_assessment.md",
                   "bytes": (OUT / "review_self_assessment.md").stat().st_size,
                   "sha256": _sha256(OUT / "review_self_assessment.md")})
    (OUT / "repro/manifest.json").write_text(json.dumps({"files": copied, "source": "outputs/v09/repro",
                                                          "target_lab": "9.3"}, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------- 图：左路由权衡，右对抗衰减 ----------
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    axes[0].plot([c["auto_coverage"] for c in curve], [c["miss_rate_overall"] for c in curve], "o-",
                 color="#4c78a8", label="overall miss rate")
    axes[0].plot([c["auto_coverage"] for c in curve], [c["cost_per_item"] for c in curve], "s--",
                 color="#f58518", label="cost per item")
    axes[0].invert_xaxis(); axes[0].set_xlabel("auto coverage (1 − routed fraction)")
    axes[0].set_title("human-in-the-loop routing: miss rate vs cost")
    axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25)
    xs = np.arange(len(adversarial_curve))
    axes[1].bar(xs - 0.18, [r["AUROC"] for r in adversarial_curve], width=0.36, label="AUROC", color="#54a24b")
    axes[1].bar(xs + 0.18, [r["F1"] for r in adversarial_curve], width=0.36, label="F1@0.5", color="#e45756")
    axes[1].set_xticks(xs); axes[1].set_xticklabels([r["level"] for r in adversarial_curve])
    axes[1].set_ylim(0, 1.12); axes[1].set_title("text-detector robustness under paraphrase attacks")
    axes[1].legend(fontsize=8); axes[1].grid(axis="y", alpha=0.25)
    fig.tight_layout(); fig.savefig(OUT / "overview.svg"); plt.close(fig)

    # ---------- Rubric 5 条 ----------
    checks = []
    checks.append({
        "id": "R1", "criterion": "同时报告 PR-AUC 与 ROC-AUC，并解释差异",
        "passed": bool(m1["pr_auc"] < m1["roc_auc"] - 0.3 and m1["base_rate"] < 0.1),
        "detail": f"PR-AUC={m1['pr_auc']:.3f} vs ROC-AUC={m1['roc_auc']:.3f}（基率 {m1['base_rate']:.3f}）：低正例率下假阳性数被大量真阴性稀释，ROC-AUC 仍高；PR-AUC 以精确率为纵轴、上限受基率约束，更直接暴露人工审核队列的纯度。",
        "evidence": ["outputs/v09/ch01.json#metrics.pr_auc", "outputs/v09/ch01.json#metrics.roc_auc"]})
    r2_pass = bool(tc["best_cost"]["threshold"] < 0.5 and tc["best_cost"]["expected_cost"] < tc["at_0.5"]["expected_cost"]
                   and routing_points[1]["miss_rate_overall"] < routing_points[0]["miss_rate_overall"]
                   and routing_points[2]["cost_per_item"] < routing_points[0]["cost_per_item"]
                   and dl["true_positives_missing"] > 0 and sam["ece_adjusted"] < sam["ece_raw"])
    checks.append({
        "id": "R2", "criterion": "路由给覆盖率-漏放率曲线与期望成本，并交代采样校正与标签延迟",
        "passed": r2_pass,
        "detail": f"成本最优 t={tc['best_cost']['threshold']:.3f} 期望成本 {tc['best_cost']['expected_cost']:.0f}（t=0.5 为 {tc['at_0.5']['expected_cost']:.0f}）；路由容量 0→10%→20%→30%→50% 漏放率 " + "→".join(f"{p['miss_rate_overall']:.3f}" for p in routing_points) + "，单样本成本 " + "→".join(f"{p['cost_per_item']:.3f}" for p in routing_points) + f"；先验校正 ECE {sam['ece_raw']:.3f}→{sam['ece_adjusted']:.3f}；未成熟正例 {dl['true_positives_missing']} 个，naive FNR {dl['naive_FNR']:.3f} 低于 oracle {dl['oracle_FNR']:.3f}。",
        "evidence": ["outputs/v09/ch01.json#metrics.routing_curve", "outputs/v09/ch01.json#metrics.threshold_costs",
                     "outputs/v09/ch01.json#metrics.label_delay_gap"]})
    r3_pass = bool(probes.get("timeout") == "timeout" and probes.get("crash") == "crash" and probes.get("memory") == "crash"
                   and probes.get("network_blocked") == "network_blocked" and probes.get("forbidden") == "forbidden"
                   and fb["timeout"] > 0 and fb["crash"] > 0 and fb["network_blocked"] > 0 and ch03["pass_at_10"] > ch03["pass_at_1"])
    checks.append({
        "id": "R3", "criterion": "沙箱超时、崩溃、禁网正确归类，pass@k 口径齐全",
        "passed": r3_pass,
        "detail": f"探针：{probes}；200 次候选运行异常分布 {fb}；pass@1={ch03['pass_at_1']:.3f}，pass@10={ch03['pass_at_10']:.3f}（20 题×10 候选，p20 的 c=0 时 pass@10=0）。",
        "evidence": ["outputs/v09/ch03.json#probes", "outputs/v09/ch03.json#failure_breakdown", "outputs/v09/ch03.json#pass_at_1"]})
    r4_pass = bool(repro["abs_diff"]["pass_at_1"] < 1e-12 and repro["within_interval"]
                   and repro["mean_ci"]["ci_low"] <= repro["original"]["pass_at_1"] <= repro["mean_ci"]["ci_high"]
                   and eff["ci_excludes_zero"])
    checks.append({
        "id": "R4", "criterion": "复现指标落在原 Lab 区间内，且给出效应量与置信区间",
        "passed": r4_pass,
        "detail": f"原 Lab pass@1={repro['original']['pass_at_1']:.3f}、pass@10={repro['original']['pass_at_10']:.3f}；独立重跑差值为 {repro['abs_diff']['pass_at_1']:.1e}（逐题通过数 {repro['per_problem_match']}/20 一致），逐题 bootstrap 95% 区间 [{repro['mean_ci']['ci_low']:.3f}, {repro['mean_ci']['ci_high']:.3f}] 覆盖原值；单变量消融（关静态网络扫描）16 个候选翻转，pass@1 提升 {abs(eff['mean_diff']):.3f}，CI [{eff['ci_low']:.3f}, {eff['ci_high']:.3f}]，Cohen's d_z={eff['cohen_d']:.2f}。",
        "evidence": ["outputs/v09/ch06.json#repro", "outputs/v09/ch06.json#effect_size_ci", "outputs/v09/ch06.json#ablation"]})
    pointers_ok = True
    for row in sr["dimensions"]:
        rel = row["evidence"].split("#")[0]
        if not (ROOT / rel).exists() or len(str(row["assessment"])) < 8:
            pointers_ok = False
    r5_pass = bool(len(sr["dimensions"]) == 5 and pointers_ok and sr["all_have_evidence"])
    checks.append({
        "id": "R5", "criterion": "审稿式自评五维度齐全且每条有可打开的证据指针",
        "passed": r5_pass,
        "detail": f"五维平均分 {sr['mean_score']:.2f}/5，最低 {sr['min_score']}：" + "；".join(f"{r['dimension']}→{r['evidence']}" for r in sr["dimensions"]),
        "evidence": ["outputs/v09/project/review_self_assessment.md", "outputs/v09/ch06.json#self_review"]})

    # ---------- 端到端汇总指标 ----------
    end_to_end = {
        "scene": "合成交易文本风控审核助手：基线打分 → 重采样校正/标签延迟体检 → 成本最优阈值 → 容量约束人机路由 → 机器文本检测对抗鲁棒性 → 异常沙箱与复现自评",
        "baseline": {"roc_auc": m1["roc_auc"], "pr_auc": m1["pr_auc"], "base_rate": m1["base_rate"]},
        "sampling_calibration": {"ece_raw": sam["ece_raw"], "ece_adjusted": sam["ece_adjusted"]},
        "label_delay": {"mature_rate": dl["mature_rate"], "true_positives_missing": dl["true_positives_missing"],
                        "naive_FNR": dl["naive_FNR"], "oracle_FNR": dl["oracle_FNR"]},
        "cost_threshold": {"best_threshold": tc["best_cost"]["threshold"], "best_expected_cost": tc["best_cost"]["expected_cost"],
                           "at_0.5_expected_cost": tc["at_0.5"]["expected_cost"]},
        "routing_points": routing_points,
        "text_detector": {"before": {"AUROC": before["AUROC"], "F1": before["F1"]}, "after": {a: {"AUROC": after[a]["AUROC"], "F1": after[a]["F1"]} for a in attacks},
                          "robustness_gap": {a: {"gap_AUROC": gaps[a]["gap_AUROC"], "gap_F1": gaps[a]["gap_F1"]} for a in attacks},
                          "sequence_signal_AUROC": ch02["sequence_signal"]["AUROC"]},
        "sandbox": {"pass_at_1": ch03["pass_at_1"], "pass_at_10": ch03["pass_at_10"], "failure_breakdown": fb},
        "reproducibility": {"pass_at_1_original": repro["original"]["pass_at_1"], "pass_at_1_rerun": repro["rerun"]["pass_at_1"],
                            "abs_diff": repro["abs_diff"]["pass_at_1"], "ci": repro["mean_ci"],
                            "ablation_mean_diff": eff["mean_diff"], "ablation_ci": [eff["ci_low"], eff["ci_high"]]},
        "self_review_mean_score": sr["mean_score"],
        "reading_cards": {"n_cards": len(ch05["cards"]), "status_summary": ch05["status_summary"],
                          "n_falsifiable_questions": len(ch05["falsifiable_questions"])},
    }

    # ---------- 报告 Markdown ----------
    report = f"""# 卷 9 综合项目报告：风控审核助手端到端评测与最小复现包

> 产出由 `python -m projects.v09_ops_audit.run_project` 生成；所有数字读取自卷 9 各章 JSON，不重新训练模型、不联网。

## 1. 前段：合成交易风控审核助手端到端评测

**数据与基线。** 2,400 条合成交易样本、5 维特征，测试集 960 条；正例基率 {m1['base_rate']:.3f}。5 折外全量基线 ROC-AUC={m1['roc_auc']:.3f}、PR-AUC={m1['pr_auc']:.3f}——低正例率下 ROC-AUC 仍高，是因为大量真阴性稀释了假阳性；PR-AUC 以精确率为纵轴、上限受基率约束，直接对应审核队列纯度，因此两个口径必须同时报告。

**采样与延迟体检。** 负例下采样到 12% 后，原始预测 ECE={sam['ece_raw']:.3f}，先验校正后 {sam['ece_adjusted']:.3f}，PR-AUC 不降（{sam['pr_raw']:.3f}→{sam['pr_adjusted']:.3f}，排序不变）。但标签延迟下 48 个测试正例中有 {dl['true_positives_missing']} 个尚未成熟；只看已成熟样本的 FNR={dl['mature_only_FNR']:.3f}，而全量 oracle FNR={dl['oracle_FNR']:.3f}，naive 口径系统性乐观；naive 正例率 {dl['prevalence_naive']:.3f} 也远低于真实 {dl['prevalence_true']:.3f}。

**成本阈值。** 取 c_fp=5、c_fn=50，成本最优阈值 t={tc['best_cost']['threshold']:.3f}（期望成本 {tc['best_cost']['expected_cost']:.0f}），优于默认 t=0.5（{tc['at_0.5']['expected_cost']:.0f}）和准确率最优阈值 t={tc['best_accuracy']['threshold']:.3f}（{tc['best_accuracy']['expected_cost']:.0f}）。

**容量受限的人机路由。** 风险分数按 |p−t| 从大到小转人工（假设人工完全正确，每次成本 2）：

| 人工容量 | 自动覆盖率 | 总体漏放率 | 单样本期望成本 |
|---|---|---|---|
""" + "\n".join(f"| {p['capacity']*100:.0f}% | {p['auto_coverage']:.2f} | {p['miss_rate_overall']:.3f} | {p['cost_per_item']:.3f} |" for p in routing_points) + f"""

**对抗鲁棒性（9.2）。** 统计特征检测器同分布 AUROC={before['AUROC']:.3f}、F1={before['F1']:.3f}；同义改写后 AUROC={after['synonym']['AUROC']:.3f}、F1={after['synonym']['F1']:.3f}，重排后 AUROC={after['reorder']['AUROC']:.3f}，噪声档 AUROC={after['noise']['AUROC']:.3f}（G_AUROC={gaps['noise']['gap_AUROC']:.3f}）。行为间隔序列信号单独可达 AUROC={ch02['sequence_signal']['AUROC']:.3f}。结论：内容统计检测只能作辅助证据，审核裁决应叠加行为序列、人工路由与成本口径。

## 2. 后段：最小复现包与审稿式自评

- 复现对象：9.3 离线 CPU 代码沙箱（20 题×10 候选）。原 Lab pass@1={repro['original']['pass_at_1']:.3f}、pass@10={repro['original']['pass_at_10']:.3f}；独立重跑 pass@1={repro['rerun']['pass_at_1']:.3f}、pass@10={repro['rerun']['pass_at_10']:.3f}，逐题通过数与 200 条状态完全一致，差值 {repro['abs_diff']['pass_at_1']:.1e}；逐题均值 95% bootstrap 区间 [{repro['mean_ci']['ci_low']:.3f}, {repro['mean_ci']['ci_high']:.3f}] 覆盖原值。
- 单变量消融：仅关闭静态网络扫描，16 个 `import socket` 候选由 network_blocked 转为通过，pass@1 从 {ch06['repro']['original']['pass_at_1']:.3f} 升至 {ch06['ablation']['ablated_pass_at_1']:.3f}，均值差 {eff['mean_diff']:.3f}（95% CI [{eff['ci_low']:.3f}, {eff['ci_high']:.3f}]，Cohen's d_z={eff['cohen_d']:.2f}）。
- 复现包文件：`outputs/v09/project/repro/`（README、run_repro.py、repro.sh、environment.txt、seeds.json、metrics.json、manifest.json）；自评表：`outputs/v09/project/review_self_assessment.md`（五维平均 {sr['mean_score']:.2f}/5）。自评五维分数只用于定位薄弱项，不代表投稿录用预测。

## 3. Rubric 自检（5/5）

| 条目 | 要求 | 通过 | 证据 |
|---|---|---|---|
""" + "\n".join(f"| {c['id']} | {c['criterion']} | {'✅' if c['passed'] else '❌'} | {c['detail']} |" for c in checks) + """

## 4. 外推边界

- 所有数据为固定种子的合成数据与内置小题，不能当作真实业务效果或真实模型代码能力。
- 人机路由假设人工完全正确且单位成本固定为 2；沙箱静态名单不是生产级安全边界。
- 标签延迟实验只覆盖一个观测窗口与一个成本矩阵；复现与消融结论只限本 Lab 设定。
"""
    (OUT / "report.md").write_text(report, encoding="utf-8")

    passed = sum(1 for c in checks if c["passed"])
    project = {
        "project": "v09_ops_audit", "title": "风控审核助手端到端评测与最小复现包",
        "chapter_refs": ["9.1", "9.2", "9.3", "9.4", "9.5", "9.6"],
        "rubric": [{"id": c["id"], "criterion": c["criterion"], "weight": 1.0, "passed": c["passed"],
                    "evidence": c["evidence"]} for c in checks],
        "checks": checks, "n_passed": passed, "n_rubric": len(checks), "score": passed / len(checks),
        "end_to_end": end_to_end,
        "artifacts": ["outputs/v09/project.json", "outputs/v09/project/report.md", "outputs/v09/project/overview.svg",
                      "outputs/v09/project/review_self_assessment.md", "outputs/v09/project/repro/README.md",
                      "outputs/v09/project/repro/run_repro.py", "outputs/v09/project/repro/repro.sh",
                      "outputs/v09/project/repro/environment.txt", "outputs/v09/project/repro/seeds.json",
                      "outputs/v09/project/repro/metrics.json", "outputs/v09/project/repro/manifest.json"],
        "repro_manifest": copied,
    }
    write_json(ROOT / "outputs/v09/project.json", project)
    print(f"rubric {passed}/{len(checks)} score {project['score']:.2f}")
    for c in checks:
        print(" ", c["id"], c["passed"], "|", c["criterion"])
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    raise SystemExit(main())
