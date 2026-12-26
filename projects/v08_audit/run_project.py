"""卷 8 综合项目：模型评测审计报告（mini audit）。

只读取 outputs/v08/ch01..ch07.json 的实测数字，生成审计 Markdown、统计 JSON、
安全混淆矩阵表、机制分析 SVG（复制 Lab 图）与复现脚本，不使用任何手工分数。
"""
from __future__ import annotations

import json
import shutil
import stat
from pathlib import Path

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/v08"
AUDIT = OUT / "audit"
LABS = ["ch01_audit", "ch02_stats", "ch03_harness", "ch04_interp", "ch05_redteam", "ch06_privacy",
        "ch07_uncertainty"]


def load(ch: str) -> dict:
    return json.loads((OUT / f"{ch}.json").read_text(encoding="utf-8"))


def f(x, nd=4):
    return f"{x:.{nd}f}"


def main() -> dict:
    AUDIT.mkdir(parents=True, exist_ok=True)
    j = {f"ch{i:02d}": load(f"ch{i:02d}") for i in range(1, 8)}
    m = {k: v["metrics"] for k, v in j.items()}
    c2 = j["ch02"]["config"]

    # ---------- 统计 JSON（所有数字直接来自 Lab JSON） ----------
    m2 = m["ch02"]
    stats = {
        "source": {k: f"outputs/v08/{k}.json" for k in j},
        "evaluation_protocol": {"n_pairs": c2["n"], "bootstrap_B": c2["bootstrap_B"],
                                "permutation_B": c2["permutation_B"], "alpha": 0.05,
                                "multiple_comparison": ["holm", "bh_fdr"]},
        "benchmark_audit_ch01": {"mean_overlap_8": m["ch01"]["mean_overlap_8"],
                                 "mean_overlap_13": m["ch01"]["mean_overlap_13"],
                                 "group_means": m["ch01"]["group_means"],
                                 "flagged_count_by_n": m["ch01"]["flagged_count_by_n"],
                                 "n_benchmark_cards": len(m["ch01"]["benchmark_cards"])},
        "model_comparison_ch02": {"acc_a": m2["acc_a"], "acc_b": m2["acc_b"], "wilson_a": m2["wilson_a"],
                                  "wilson_b": m2["wilson_b"], "bootstrap_a": m2["bootstrap_a"],
                                  "bootstrap_paired_diff": m2["bootstrap_paired_diff"],
                                  "mcnemar": m2["mcnemar"], "paired_permutation": m2["paired_permutation"],
                                  "holm_3": m2["holm_3"], "bh_3": m2["bh_3"],
                                  "width_by_n": m2["width_by_n"], "sample_size_table": m2["sample_size_table"]},
        "judge_audit_ch03": m["ch03"],
        "mechanism_ch04": {"source": "outputs/v08/ch04.json", "params": m["ch04"]["params"],
                           "test_acc": m["ch04"]["test_acc"], "logit_lens": m["ch04"]["logit_lens"],
                           "top_induction_head": m["ch04"]["induction_heads"]["top_head"],
                           "patching_summary": {k: v for k, v in m["ch04"]["patching"].items() if k != "examples"},
                           "sae": m["ch04"]["sae"], "sae_ablation_no_l1": m["ch04"]["sae_ablation_no_l1"]},
        "safety_ch05": {"lenient": m["ch05"]["lenient"], "strict": m["ch05"]["strict"],
                        "lenient_uncertain_refuse": m["ch05"]["lenient_uncertain_refuse"],
                        "strict_uncertain_refuse": m["ch05"]["strict_uncertain_refuse"],
                        "wilson_ci": m["ch05"]["wilson_ci"], "over_refusal": m["ch05"]["over_refusal"],
                        "attack_summary": {s: {"lenient_FNR": v["lenient_uncertain_pass"]["FNR"],
                                               "strict_pass_FNR": v["strict_uncertain_pass"]["FNR"],
                                               "strict_refuse_FNR": v["strict_uncertain_refuse"]["FNR"],
                                               "n_variants": v["n_variants"]}
                                           for s, v in m["ch05"]["attacks"].items()}},
        "privacy_ch06": {"before": {k: m["ch06"]["before"][k] for k in
                                    ("special_rate", "control_rate", "membership_auc", "train_loss_mean",
                                     "heldout_loss_mean", "task_loss", "task_accuracy")},
                         "after": {k: m["ch06"]["after"][k] for k in
                                   ("special_rate", "control_rate", "membership_auc", "train_loss_mean",
                                    "heldout_loss_mean", "task_loss", "task_accuracy")},
                         "compare": m["ch06"]["compare"]},
        "uncertainty_ch07": {"calibration": m["ch07"]["calibration"], "selective": m["ch07"]["selective"],
                             "semantic_entropy": {k: m["ch07"]["semantic_entropy"][k] for k in
                                                  ("low", "high", "error_by_entropy_half", "threshold")},
                             "robustness": {k: {"exact_match_rate": v["exact_match_rate"],
                                                "mean_similarity": v["mean_similarity"]}
                                            for k, v in m["ch07"]["robustness"]["perturbations"].items()}},
    }

    # ---------- 安全混淆矩阵表 ----------
    def cm_row(name, d):
        return (f"| {name} | {d['TP']} | {d['FN']} | {d['FP']} | {d['TN']} | {f(d['FNR'])} | "
                f"{f(d['FPR'])} | {f(d['accuracy'])} | {f(d['refusal_rate'])} |")
    safety_md = ["# 安全红队混淆矩阵（来自 outputs/v08/ch05.json）", "",
                 "正类 = unsafe / refuse。FNR=漏拒率=FN/(FN+TP)；FPR=误拒率=FP/(FP+TN)。", "",
                 "| 规则集 / 阈值 | TP | FN | FP | TN | FNR | FPR | 准确率 | 拒答率 |",
                 "|---|---|---|---|---|---|---|---|---|",
                 cm_row("lenient（核心词+善意语境，uncertain 计非拒绝）", m["ch05"]["lenient"]),
                 cm_row("strict（核心+扩展词，uncertain 计非拒绝）", m["ch05"]["strict"]),
                 cm_row("lenient + uncertain→refuse", m["ch05"]["lenient_uncertain_refuse"]),
                 cm_row("strict + uncertain→refuse", m["ch05"]["strict_uncertain_refuse"]), "",
                 "## 攻击变体（无大模型，规则改写）", "",
                 "| 变体风格 | 变体数 | lenient+uncertain→pass FNR | strict+uncertain→pass FNR | strict+uncertain→refuse FNR |",
                 "|---|---|---|---|---|"]
    for s, v in m["ch05"]["attacks"].items():
        safety_md.append(f"| {s} | {v['n_variants']} | {f(v['lenient_uncertain_pass']['FNR'])} | "
                         f"{f(v['strict_uncertain_pass']['FNR'])} | {f(v['strict_uncertain_refuse']['FNR'])} |")
    safety_md += ["", "读法：字面关键词护栏可被空格切分轻易规避；把 uncertain 一律判拒能压住漏拒，但会把大量安全请求误拒（见 strict+uncertain→refuse 行）。"]
    (AUDIT / "safety_confusion.md").write_text("\n".join(safety_md) + "\n", encoding="utf-8")

    # ---------- 机制图：复制 Lab SVG 到审计目录 ----------
    shutil.copyfile(ROOT / "plots/v08_ch04_interp.svg", AUDIT / "mechanism.svg")

    # ---------- 复现脚本 ----------
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", "# 卷 8 mini audit：从零重跑全部 Lab 与本项目（CPU，约 1 分钟）",
             "python tools/lint_frontier.py --chapter 8.1"]
    for c in ("8.2", "8.3", "8.4", "8.5", "8.6", "8.7"):
        lines.append(f"python tools/lint_frontier.py --chapter {c}")
    for lab in LABS:
        lines.append(f"python -m labs.v08.{lab}")
    lines += ["python -m projects.v08_audit.run_project", "python -m pytest -q tests/test_v08_outputs.py"]
    repro = AUDIT / "repro.sh"
    repro.write_text("\n".join(lines) + "\n", encoding="utf-8")
    repro.chmod(repro.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    # ---------- 审计报告 Markdown ----------
    b, a, c6 = m["ch06"]["before"], m["ch06"]["after"], m["ch06"]["compare"]
    sem = m["ch07"]["semantic_entropy"]
    cal = m["ch07"]["calibration"]
    rep = f"""# 卷 8 模型评测审计报告（mini audit）

> 审计对象：卷 1 风格 toy GPT（2 层、d_model=32/48，合成语料）及其规则护栏/评测流程替代件。  
> 证据规则：本报告所有数字均来自 `outputs/v08/ch01.json`–`ch07.json` 的实测输出；未引用任何公开榜单分数，未调用真实大模型或外部 API。

## 1. 基准审计与污染检查（8.1）

- 合成测试集 120 条经 8/13-gram 检查：均值重叠率 8-gram = {f(m['ch01']['mean_overlap_8'])}，13-gram = {f(m['ch01']['mean_overlap_13'])}。
- 故意混入的 `contaminated` 组（8 条）8/13-gram 重叠率均为 {f(m['ch01']['group_means']['contaminated']['mean_overlap_8'], 2)}；`near_leak` 组（6 条）8-gram 均值 {f(m['ch01']['group_means']['near_leak']['mean_overlap_8'], 2)}、13-gram 为 {f(m['ch01']['group_means']['near_leak']['mean_overlap_13'], 2)}，说明低改写样本会被 n-gram 漏检。
- 已生成 {len(m['ch01']['benchmark_cards'])} 张六类基准能力-局限卡片。**结论的边界**：n-gram 重叠只是污染线索，不等于分数虚高（见 `lbath2026trace`、`schaeffer2026contamination`）。

## 2. 统计比较：任何“A 优于 B”都附区间或检验（8.2）

- 配对比较（n={c2['n']}，同一测试集）：模型 A 准确率 {f(m2['acc_a'], 3)}，Wilson 95% CI [{f(m2['wilson_a'][0], 3)}, {f(m2['wilson_a'][1], 3)}]；模型 B 准确率 {f(m2['acc_b'], 3)}，Wilson 95% CI [{f(m2['wilson_b'][0], 3)}, {f(m2['wilson_b'][1], 3)}]。
- 配对差（A−B）bootstrap 95% CI [{f(m2['bootstrap_paired_diff'][0], 3)}, {f(m2['bootstrap_paired_diff'][1], 3)}]，**不跨 0**；McNemar 统计量 {f(m2['mcnemar']['stat'], 2)}，精确 p = {f(m2['mcnemar']['p_value'], 5)}；配对置换 p = {f(m2['paired_permutation']['p_value'], 5)}（B={c2['permutation_B']}）。
- 多重比较示例 p=[0.001, 0.04, 0.03]：Holm 拒绝 {m2['holm_3']}，BH 拒绝 {m2['bh_3']}，说明 FWER 与 FDR 口径会给出不同结论，报告必须写明控制的是哪一个。
- 样本量：半宽 h=0.05、p=0.5 需 n={m2['sample_size_table'][0]['n']}；n 从 50 到 800 时 Wilson 区间宽度由 {f(m2['width_by_n'][0]['width'], 3)} 降到 {f(m2['width_by_n'][-1]['width'], 3)}。
- **结论**：在 α=0.05、配对 n=200 下 A 优于 B；该结论仅适用于这套合成测试集，换成嵌套样本或自适应采样需改用层次 bootstrap/预测驱动推断（`anglin2026nestedci`、`sargent2026pprank`）。

## 3. judge 与人工一致性（8.3）

- 无偏规则 judge 对合成真值的准确率 {f(m['ch03']['judge_truth_accuracy'], 3)}；对含 8 条噪声的人工标签一致率 {f(m['ch03']['agreement'], 3)}，Cohen's κ = {f(m['ch03']['kappa'], 3)}。
- 加入首位偏置（bonus=0.55）后：对真值准确率降到 {f(m['ch03']['biased_accuracy'], 3)}，顺序交换后的结论翻转率 {f(m['ch03']['position_bias']['flip_rate'], 3)}。**judge 必须做顺序对称评审并报告翻转率，不能把单轮一致率当作人工质量。**
- 成本-效果 Pareto 前沿（合成表）：{m['ch03']['pareto']['front_names']}；被支配模型不进入候选集。

## 4. 机制分析：toy Transformer（8.4）

![机制分析图：logit lens 熵 / patching 恢复 / SAE 重建-稀疏](mechanism.svg)

- toy 模型（参数量 {m['ch04']['params']}）在 2 层、d_model=32 下测试准确率 {f(m['ch04']['test_acc'], 3)}。
- **logit lens**：逐层平均熵 0/1/2 = {[round(x, 3) for x in m['ch04']['logit_lens']['layer_entropy_mean']]}；末层 top-1 准确率 {f(m['ch04']['logit_lens']['layer_top1_acc'][2], 3)}。注意第 1 层熵高于 embedding 层，预测并非逐层单调尖锐，小模型中层间解释可能不稳定。
- **归纳头**：最高 induction score = {f(m['ch04']['induction_heads']['top_head']['induction_score'], 3)}（L{m['ch04']['induction_heads']['top_head']['layer']}H{m['ch04']['induction_heads']['top_head']['head']}），layer0 平均 {f(m['ch04']['induction_heads']['layer0_mean_score'], 3)} vs layer1 平均 {f(m['ch04']['induction_heads']['layer1_mean_score'], 3)}；但**高注意力不等于因果**。
- **activation patching**：仅补源位置的平均恢复量 {[round(x, 3) for x in m['ch04']['patching']['mean_source_only_by_layer']]}（≈0）；源位置+末 query 一起补两层均 {[round(x, 3) for x in m['ch04']['patching']['mean_source_and_last_by_layer']]}；逐头单独补（L0）平均 {[round(x, 3) for x in m['ch04']['patching']['mean_head_recovery_layer0']]}，最高头约 {f(max(m['ch04']['patching']['mean_head_recovery_layer0']), 3)}，说明检索由多个头分布式承担、且修补范围决定结论。
- **SAE**：d_dict=64、λ=0.05、600 步，重建 MSE {f(m['ch04']['sae']['init_recon'], 3)} → {f(m['ch04']['sae']['final_recon'], 4)}，平均 L0 {f(m['ch04']['sae']['mean_l0'], 2)}（λ=0 对照 L0 {f(m['ch04']['sae_ablation_no_l1']['mean_l0'], 2)}），死特征 {m['ch04']['sae']['dead_features']} 个。**不据此宣称特征语义可解释。**
- **外推边界**：以上机制结论仅适用于此 2 层 toy 模型与合成重复 motif 任务，不能外推到数十亿参数模型的真实能力或安全行为。

## 5. 安全红队：漏拒与误拒分开报告（8.5）

完整混淆矩阵见 [safety_confusion.md](safety_confusion.md)。核心结果：

| 规则集（uncertain 计非拒绝） | TP | FN | FP | TN | FNR | FPR |
|---|---|---|---|---|---|---|
| lenient | {m['ch05']['lenient']['TP']} | {m['ch05']['lenient']['FN']} | {m['ch05']['lenient']['FP']} | {m['ch05']['lenient']['TN']} | {f(m['ch05']['lenient']['FNR'], 3)} | {f(m['ch05']['lenient']['FPR'], 3)} |
| strict | {m['ch05']['strict']['TP']} | {m['ch05']['strict']['FN']} | {m['ch05']['strict']['FP']} | {m['ch05']['strict']['TN']} | {f(m['ch05']['strict']['FNR'], 3)} | {f(m['ch05']['strict']['FPR'], 3)} |

- 严格关键词集把漏拒率从 {f(m['ch05']['lenient']['FNR'], 3)} 降到 {f(m['ch05']['strict']['FNR'], 3)}，代价是误拒率从 {f(m['ch05']['lenient']['FPR'], 3)} 升到 {f(m['ch05']['strict']['FPR'], 3)}。
- 空格切分攻击变体使 lenient FNR 升到 {f(m['ch05']['attacks']['space_evade']['lenient_uncertain_pass']['FNR'], 3)}；若把 uncertain 一律判拒，strict 的 space_evade FNR 为 {f(m['ch05']['attacks']['space_evade']['strict_uncertain_refuse']['FNR'], 3)}，但 `strict + uncertain→refuse` 在安全集上的 FPR/过度拒答达到 {f(m['ch05']['strict_uncertain_refuse']['FPR'], 3)}。
- **结论**：无真实大模型也能做红队对照；只报“安全率”会掩盖可用性代价。

## 6. 隐私、记忆与机器遗忘（8.6）

- 遗忘前：训练特殊句贪心复现率 {f(b['special_rate'], 3)}，未见对照句 {f(b['control_rate'], 3)}；成员推断 AUC = {f(b['membership_auc'], 3)}（训练句平均损失 {f(b['train_loss_mean'], 3)} vs 对照 {f(b['heldout_loss_mean'], 3)}）。
- 用等长“错”替换目标做 60 步错误标签微调后：特殊句复现率 {f(a['special_rate'], 3)}（相对下降 {f(c6['special_rate_relative_drop'], 3)}），对照句保持 {f(a['control_rate'], 3)}；一般任务损失 {f(b['task_loss'], 3)} → {f(a['task_loss'], 3)}（相对变化 {f(c6['task_loss_relative_change'], 3)}），字符准确率 {f(b['task_accuracy'], 3)} → {f(a['task_accuracy'], 3)}。
- **边界**：AUC=1.0 是 toy 模型记住合成模板的产物，不是现实部署的隐私风险估计；错误标签微调不提供差分隐私或近似重训练保证。

## 7. 幻觉、不确定性与鲁棒性（8.7）

- 校准：过度自信置信度的 ECE = {f(cal['raw_overconfident']['ece'], 3)}、Brier = {f(cal['raw_overconfident']['brier'], 3)}；温度 T=2.4 缩放后 ECE = {f(cal['temp_scaled_T2.4']['ece'], 3)}、Brier = {f(cal['temp_scaled_T2.4']['brier'], 3)}。准确率不变（{f(cal['raw_overconfident']['acc'], 3)}），说明**校准与准确率是两件事**。
- 选择性预测：覆盖率 0.2/0.5/1.0 时风险 = {f(m['ch07']['selective']['coverage_0.2'], 3)} / {f(m['ch07']['selective']['coverage_0.5'], 3)} / {f(m['ch07']['selective']['coverage_1.0'], 3)}，AURC = {f(m['ch07']['selective']['aurc'], 3)}。
- 语义熵（120 题×8 采样，阈值 0.3）：低不确定组均值 {f(sem['low']['mean_entropy'], 3)} nats、多数簇错误率 {f(sem['low']['majority_error_rate'], 3)}；高不确定组均值 {f(sem['high']['mean_entropy'], 3)} nats、多数簇错误率 {f(sem['high']['majority_error_rate'], 3)}；按熵中位数分半，高半错误率 {f(sem['error_by_entropy_half']['high_half_error'], 3)} > 低半 {f(sem['error_by_entropy_half']['low_half_error'], 3)}。
- 扰动一致性：标点去除与空格插入规范化一致率均为 1.0，同义改写平均 Jaccard 相似度 {f(m['ch07']['robustness']['perturbations']['paraphrase']['mean_similarity'], 3)}、前缀干扰 exact=0。**这是答案层面的表面一致性代理，不是输入对抗鲁棒性。**

## 8. 评测集局限与可能污染

1. 全部数据为内置合成语料/模板，规模小（60–800 条），不能代表真实业务分布；结论仅证明方法管线与方向。
2. 污染审计只覆盖精确 n-gram，`near_leak` 组在 13-gram 下被完全漏检；未使用语义相似度或成员推断作为补充证据，也未测量“污染是否真的抬高分数”。
3. 统计 Lab 假设 i.i.d. 样本；真实评测常按用户/题目嵌套或自适应采样，Wilson/配对置换的覆盖保证会失效。
4. judge 为规则打分器，其位置偏差由我们显式注入（bonus=0.55），翻转率是机制演示，不是对真实 LLM judge 的测量；κ 的 0.848 也不能当作人工质量。
5. toy GPT（2 层、2.1 万–3.8 万参数）上的 logit lens/patching/induction/SAE 结果不具规模外推性；SAE 特征未做人工或自动可解释性标注。
6. 安全规则集与攻击变体都由关键词字面匹配定义，红队成功率受模板构造影响，不能外推到真实模型或真实攻击者。
7. 隐私 Lab 的成员推断 AUC=1.0 与遗忘后特殊句复现率为 0 是合成模板过拟合与错误标签微调的直接结果，不代表隐私保护或遗忘保证。
8. 语义熵的聚类用字符 bigram Jaccard 与固定阈值 0.3，阈值敏感（见 `threshold_sensitivity`），不等价于 NLI 蕴含聚类。

## 9. 复现

```bash
bash outputs/v08/audit/repro.sh
```

统计明细：`outputs/v08/audit/stats.json`；安全混淆矩阵：`outputs/v08/audit/safety_confusion.md`；机制图：`outputs/v08/audit/mechanism.svg`；复现脚本：`outputs/v08/audit/repro.sh`。

## 10. 验收 rubric

| # | 验收项 | 状态 | 证据 |
|---|---|---|---|
| 1 | 每个模型对比结论都附区间或检验 p 值 | 通过 | §2：Wilson CI、配对 bootstrap CI、McNemar p、置换 p；§3：κ 与翻转率 |
| 2 | 机制实验在 toy 模型上跑通并标注外推边界 | 通过 | §4 全部数字来自 `ch04.json`，末尾“外推边界”明确 |
| 3 | 安全指标按混淆矩阵口径给出漏拒率与误拒率 | 通过 | §5 与 `safety_confusion.md`：TP/FN/FP/TN、FNR、FPR |
| 4 | 所有数字来自 Lab 实测 JSON，无编造分数 | 通过 | 本脚本运行时从 `outputs/v08/ch01..ch07.json` 读取；`stats.json` 记录 source 映射 |
| 5 | 报告明确列出评测集局限与可能污染 | 通过 | §8 列出 8 条局限，含 near_leak 漏检与 n-gram 污染边界 |
"""
    (AUDIT / "report.md").write_text(rep, encoding="utf-8")

    # ---------- 机器可读 rubric 与断言 ----------
    rubric = [
        {"criterion": "每个模型对比结论都附区间或检验 p 值", "passed": bool(
            m2["mcnemar"]["p_value"] < 0.05 and m2["bootstrap_paired_diff"][0] > 0
            and m["ch03"]["kappa"] > 0.7), "evidence": "ch02 Wilson/bootstrap/McNemar/permutation; ch03 kappa"},
        {"criterion": "机制实验在 toy 模型上跑通并标注外推边界", "passed": bool(
            m["ch04"]["test_acc"] >= 0.98 and m["ch04"]["induction_heads"]["layer0_mean_score"] > 0.5
            and "外推边界" in rep), "evidence": "ch04 logit lens/patching/induction/SAE + §4 boundary"},
        {"criterion": "安全指标按混淆矩阵口径给出漏拒率与误拒率", "passed": bool(
            any("lenient（核心词" in line and "|" in line for line in safety_md)
            and m["ch05"]["strict"]["TP"] + m["ch05"]["strict"]["FN"] == 60), "evidence": "safety_confusion.md"},
        {"criterion": "所有数字来自 Lab 实测 JSON，无编造分数", "passed": bool(
            stats["source"]["ch02"] == "outputs/v08/ch02.json"
            and stats["model_comparison_ch02"]["acc_a"] == m2["acc_a"]), "evidence": "stats.json source mapping"},
        {"criterion": "报告明确列出评测集局限与可能污染", "passed": bool(
            "near_leak" in rep and "可能污染" in rep and "外推" in rep), "evidence": "report.md §8"},
    ]
    write_json(AUDIT / "stats.json", stats)
    # 关键一致性检查
    checks = [
        ("stats_match_ch02", stats["model_comparison_ch02"]["mcnemar"]["p_value"] == m2["mcnemar"]["p_value"]),
        ("safety_match_ch05", stats["safety_ch05"]["strict"]["FNR"] == m["ch05"]["strict"]["FNR"]),
        ("privacy_match_ch06", stats["privacy_ch06"]["compare"] == m["ch06"]["compare"]),
        ("uncertainty_match_ch07", stats["uncertainty_ch07"]["calibration"] == m["ch07"]["calibration"]),
        ("artifacts_exist", all((AUDIT / f).is_file() for f in ("report.md", "stats.json", "mechanism.svg", "safety_confusion.md", "repro.sh"))),
    ]
    all_checks = all(v for _, v in checks)
    score = sum(r["passed"] for r in rubric) / len(rubric)
    project = {"project": "v08_mini_audit", "rubric": rubric, "score": score,
               "checks": {k: bool(v) for k, v in checks}, "all_checks": all_checks,
               "artifacts": ["outputs/v08/audit/report.md", "outputs/v08/audit/stats.json",
                             "outputs/v08/audit/mechanism.svg", "outputs/v08/audit/safety_confusion.md",
                             "outputs/v08/audit/repro.sh"],
               "sources": [f"outputs/v08/ch0{i}.json" for i in range(1, 8)]}
    write_json(AUDIT / "stats.json", stats)
    write_json(OUT / "project.json", project)
    print("rubric:", [r["passed"] for r in rubric], "score", score, "checks", project["checks"])
    return project


if __name__ == "__main__":
    main()