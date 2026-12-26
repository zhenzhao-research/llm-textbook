# 模拟审稿记录（review/）

> **这是模拟审稿，不是真人审稿。**  
> 18 轮 `review/round_01`–`review/round_18` 均由同一模型按角色分工生成（`simulated: true`），不冒充 100 位独立真人专家，不构成出版社三审三校或正式审稿结论。真实外部审稿/认证仍为 **0 家机构、0 位真人**。

## 当前版本：round_18（v2.3-B72 复核版）

- 100 个模拟专家席位：T1–T16 每角色 6 席（96 席）+ 4 个切面复核席；`panel_roster.csv` 100 行，`is_simulated=true`。
- 覆盖：67 章 + 10 附录 + 10 项目 + 8 练习册 + 9 跨切面 = 104 个审读单元。
- 门判定：**PASS（模拟）**；未关 blocking 0、未关 major 0。
- 仍有 3 条 minor open：`TB-3-004`（长句）、`TB-6-003`（overfull）、`TB-8-001`（测评蓝图）；1 条 minor verified：`TB-9-004`。
- 入口：
  - `round_18/outputs/gate_decision_stage9.md` — 门决策
  - `round_18/panel_summary.md` — 100 席位说明
  - `round_18/review_report_full.md` — 合并报告
  - `round_18/issue_log.csv` — 问题清单
  - `round_18/review_manifest.json` — 清单（含 `simulated: true`）
  - `round_18/frontier_arxiv_check.json` — 134 条前沿锚点事实核验（132/132 arXiv 题名重合且年月一致；2 条非 arXiv HTTP 200）

## 历史轮次

`round_01`–`round_17` 为历史模拟复审包，保留用于追溯 B0–B72 的修订链；**不要把它们当作当前版本结论**。最新结论看 `round_18`。

## 与真实外部验证的区别

| 证据类型 | 当前状态 |
|---|---|
| 模拟审稿（本目录） | 18 轮已完成；round_18 PASS（模拟） |
| 模拟读者（`docs/validation/simulated/`） | 1000 名合成读者；`is_simulated=true` |
| 真实外部读者 | 0/1000 |
| 真实第三方机构复算 | 0 家 |

任何对外材料引用这些结果时，必须保留“模拟”“非正式审稿结论”“非实测”字样。