# 模拟审稿记录（review/）

> **这是模拟审稿，不是真人审稿。**  
> 19 轮 `review/round_01`–`review/round_19` 均由同一模型按角色分工生成（`simulated: true`），不冒充 100 位独立真人专家，不构成出版社三审三校或正式审稿结论。真实外部审稿/认证仍为 **0 家机构、0 位真人**。

## 当前版本：round_19（GitHub 发布版 v2.3-B72-E1，发布结构审阅）

- 100 个模拟专家席位：T1–T16 每角色 6 席（96 席）+ 4 个复核席；`panel_roster.csv` 100 行，`is_simulated=true`。
- 范围：GitHub 发布结构（README、许可、第三方数据、CI、Release 资产与发布声明）32 个审读单元；**未重审 67 章正文**（round_18 已审，正文未变）。
- 首轮门判定：**CONDITIONAL（模拟）**（3 条 major open）；修复并复核后：**PASS（模拟）**（见 `round_19/outputs/gate_decision_stage9.md`）。
- 法务部分另见 `legal/round_01/`（**模拟外部顶级法务团队，非真实律师、非法律意见**）。
- 入口：
  - `round_19/outputs/gate_decision_stage9.md` — 门决策（首轮/复核）
  - `round_19/panel_summary.md` — 100 席位说明
  - `round_19/review_report_full.md` — 合并报告
  - `round_19/issue_log.csv` — 问题清单（TB-9-001…TB-9-010）
  - `round_19/review_manifest.json` — 清单（含 `simulated: true`）
  - `round_19/cold_read_report.md` — 冷读记录（模拟）
  - `round_19/outputs/` — validate/gate 输出

## 历史轮次

`round_01`–`round_18` 为历史模拟复审包，保留用于追溯 B0–B72 的修订链；**不要把它们当作当前版本结论**。其中 `round_18` 是 B72 全书复核（PASS 模拟，3 条 minor open：长句、overfull、测评蓝图），最新发布结构结论看 `round_19`。

## 与真实外部验证的区别

| 证据类型 | 当前状态 |
|---|---|
| 模拟审稿（本目录） | 19 轮已完成；round_19 PASS（模拟） |
| 模拟法务（`legal/round_01/`） | 8 角色 32 席；模拟，不构成法律意见 |
| 模拟读者（`docs/validation/simulated/`） | 1000 名合成读者；`is_simulated=true` |
| 真实外部读者 | 0/1000 |
| 真实第三方机构复算 | 0 家 |

任何对外材料引用这些结果时，必须保留“模拟”“非正式审稿结论”“非实测”字样。
