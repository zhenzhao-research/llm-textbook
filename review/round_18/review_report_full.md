# 完整报告 — 大模型教科书（v2.3-B72 复核版）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_18 ｜ 版本：2.3-B72 ｜ 范围：全书 67 章 + 附录 A–J + 10 个卷末项目 + 68 个章节 Lab + B64–B71 练习册 + 出版 PDF；100 个模拟专家席位全量复核；重跑事实核验与 1000 名模拟读者
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。
- 生成日期：2026-12-26

## 2. 门决策

**PASS**（模拟） — 未关 blocking 0，未关 major 0

| 关口条件 | 结果 | 说明 |
|---|---|---|
| manifest_complete | PASS | OK |
| evidence_complete | PASS | OK |
| code_runnable | PASS | ok 68 \| failed 0 \| missing 0 \| stale 0 |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-3-004 | minor | open | T3/T6 | 章节正文剩余长句（非列表/表格/标题） | B72 列表化后正文仍有 191 句 ≥95 汉字、其中 48 句 ≥120 汉字，集中在技术定义、推导与综合判断；本轮未逐句改写，保留必要并行信息。 | EV-3-004 | 若用户仍反馈卡顿，下版只挑读者标记的段落人工润色，不再全量转换。 |
| TB-6-003 | minor | open | T13 | work_publish/book.passS2.log、book.tex | PDF 仍有 73 处 overfull hbox（与 B71 passR2 完全相同），最大 25.25742pt，3 处 >20pt：书稿 5255–5260、38974、78557–78559。 | EV-6-003 | B72 未恶化；不强行改表宽/改源以免牵动全本 hash；下版统一处理。 |
| TB-8-001 | minor | open | T8 | review/round_18/assessment_blueprint.csv、docs 正文与附录 D | 测评蓝图 360 条映射覆盖 360/360 学习目标，但未逐题列出全部 619 道原习题（以及 B64–B71 共 256 道练习册题）；作为后续完善建议，不影响目标覆盖门。 | EV-8-001 | 下版若维护测评蓝图，可把 619 题逐题挂到目标与难度；本轮不改蓝图。 |
| TB-9-004 | minor | verified | T9/T13 | README.md、CHANGELOG.md、B72_REVISION_REPORT.md、docs/validation/simulated/run_reader_simulation_b72.py | B72 发布时未重跑模拟读者、README/CHANGELOG/报告仍写“B72 沿用 B71 值（未重跑）”；round_18 复核已补跑 B72 版 1000 名模拟读者（沿用 B71 难度基线，同 seed/公式），结果与 B71 完全一致（理解 0.8953、五点 4.1159、推荐 8.5470），并同步 README/CHANGELOG/B72 报告说明；正文前言保留 B72 发布时口径，不改全本 hash。 | EV-9-004 | 用同 seed/同公式在 B72 上重跑并记录与 B71 完全一致；更新文档说明，不把格式改进折算为提分。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-3-004 | TB-3-004 | text_quote | docs/volumes、docs/samples 正文 | 列表化后非表/列表/标题行统计：≥95 汉字 191 句，≥120 汉字 48 句。 | T16（模拟） |
| EV-6-003 | TB-6-003 | text_quote | work_publish/book.passS2.log | Overfull 73 处（与 B71 passR2 同 73、同前 3 值：25.25742/20.85638/20.4476pt）；PDF 1518 页；0 error / 0 Missing character / 0 Undefined / 0 LaTeX Warning。 | T16（模拟） |
| EV-8-001 | TB-8-001 | text_quote | review/round_18/assessment_blueprint.csv | assessment_blueprint 360 行覆盖 360/360 目标；619 道原习题 + B64–B71 共 256 道练习册题未逐题进 blueprint。 | T16（模拟） |
| EV-9-004 | TB-9-004 | text_quote | docs/validation/simulated/B72_1000读者试读_模拟摘要.json | B72 1000 名合成读者：理解 0.8953、五点 4.1159、推荐 8.5470、可出版 4.1180、信任 4.3750、边界诚实 4.5350、认知负荷反向 3.1550、Lab 可跑 4.1660、错误数 0.1130、用时 50.93、推荐≥8 0.8580、理解≥7 0.9750；与 B71 逐项一致。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-3-004 [minor] B72 列表化后正文仍有 191 句 ≥95 汉字、其中 48 句 ≥120 汉字，集中在技术定义、推导与综合判断；本轮未逐句改写，保留必要并行信息。（分歧：no）
- TB-6-003 [minor] PDF 仍有 73 处 overfull hbox（与 B71 passR2 完全相同），最大 25.25742pt，3 处 >20pt：书稿 5255–5260、38974、78557–78559。（分歧：no）
- TB-8-001 [minor] 测评蓝图 360 条映射覆盖 360/360 学习目标，但未逐题列出全部 619 道原习题（以及 B64–B71 共 256 道练习册题）；作为后续完善建议，不影响目标覆盖门。（分歧：no）
- TB-9-004 [minor] B72 发布时未重跑模拟读者、README/CHANGELOG/报告仍写“B72 沿用 B71 值（未重跑）”；round_18 复核已补跑 B72 版 1000 名模拟读者（沿用 B71 难度基线，同 seed/公式），结果与 B71 完全一致（理解 0.8953、五点 4.1159、推荐 8.5470），并同步 README/CHANGELOG/B72 报告说明；正文前言保留 B72 发布时口径，不改全本 hash。（分歧：no）

## 6. 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
