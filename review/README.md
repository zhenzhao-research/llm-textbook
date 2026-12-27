# 模拟审稿记录（review/）

> **这是模拟审稿，不是真人审稿。** 本目录的 22 轮记录（`round_01`–`round_22`）均由同一模型按角色分工生成（`simulated: true`），不冒充 100 位独立真人专家，不构成出版社三审三校或正式审稿结论。真实外部审稿 / 认证仍为 **0 家机构、0 位真人**。

本目录是过程审计材料，保留历史轮次编号；不是教材正文。公开阅读请以 `book/`、`docs/volumes/`、`docs/appendices/` 与 `docs/EDITION_E1_20261227.md` 为准。

## 当前版本：round_22（对应公开版本 v2.3-E1）

- 100 个模拟专家席位：T1–T16 每角色 6 席（96 席）+ 4 个复核席；`round_22/panel_roster.csv` 100 行，`is_simulated=true`。
- 范围：公开版发布文档、许可 / 数据说明、交付包内许可引用、数据来源题录、模拟口径与 Release 资产一致性。
- 结论：修复后 **PASS（模拟）**；首轮为 **CONDITIONAL（模拟）** 留档。
- 入口：
  - `round_22/outputs/gate_decision_stage9.md` — 门决策（修复后 PASS）
  - `round_22/outputs/gate_decision_stage9_initial.md` — 首轮 CONDITIONAL 留档
  - `round_22/panel_summary.md` — 100 席位说明
  - `round_22/review_report_full.md` — 合并报告
  - `round_22/issue_log.csv` — 问题清单
  - `round_22/review_manifest.json` — 清单（含 `simulated: true`）
  - `round_22/cold_read_report.md` — 冷读记录（模拟）
  - `round_22/release_rehearsal_report.md` — 发布前模拟彩排报告（9B-1：R1→R2；50 席五视角 + 3 技术签核）
  - `round_22/rehearsal_feedback_log.csv` — 53 条模拟反馈记录（`simulated=true`，标签含“（模拟）”）
- 法务部分另见 `legal/round_04/`（模拟外部法务复核，非真实律师、非法律意见）。

## 发布前模拟彩排（v1.2 9B-1，2026-12-27）

- 不是新增内容审稿轮次，不改变“22 轮模拟审稿”的计数；本轮把“发布后试读 → 反馈分诊 → 修源重建 → 再发布”前置为发布前模拟彩排。
- 结果：R1 找到 2 个 major（全本 Markdown 147 处 SVG 断链；许可引用两份 CSV 缺失）与 4 个 minor（其中 2 个已修、2 个为已知限制），R2 修源重打包后复验 PASS（模拟），未关 blocking/major=0。
- 约束：50 席五视角 + 3 技术签核均为模拟，真实外部读者 0、真实外部机构 0；文件位于 `round_22/release_rehearsal_report.md`、`round_22/rehearsal_feedback_log.csv`、`round_22/release_policy.json`、`round_22/release_manifest.json`。

## 历史轮次

`round_01`–`round_21` 为历史模拟复审包，保留用于追溯修订链；**不要把它们当作当前版本结论**。其中 `round_18` 为全书复核（PASS 模拟，3 条 minor open）。

## 与真实外部验证的区别

| 证据类型 | 当前状态 |
|---|---|
| 模拟审稿（本目录） | 22 轮已完成；当前版本结论见 `round_22`（PASS，模拟） |
| 模拟法务（`legal/round_01/`–`legal/round_04/`） | 各 8 角色 32 席；模拟，不构成法律意见 |
| 模拟读者（`docs/validation/simulated/`） | 1000 名合成读者；`is_simulated=true` |
| 真实外部读者 | 0/1000 |
| 真实第三方机构复算 | 0 家 |

任何对外材料引用这些结果时，必须保留“模拟”“非正式审稿结论”“非实测”字样。