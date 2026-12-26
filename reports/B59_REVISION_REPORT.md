# B59 修订与复审报告（大模型教科书 v2.3-B59）

日期：2026-12-26  
范围：针对教材审稿团 `review/round_02` 留下的 4 条 open minor 做修订，并按用户要求用 `textbook-code-review-board` full 档重新完整审一轮（T1–T16 共 16 位模拟角色，不计费用）。

## 1. 结论摘要

- **round_02 的 4 条 open minor 全部关闭**：TB-4-004（目标—习题自动映射偏松）、TB-5-003（70 个 Lab 未逐条重跑）、TB-6-003（图注未逐图给读法）、TB-9-004（无联系渠道/未做格式检查）均为 `verified`。
- **round_03 模拟复审**：门决策 **PASS（模拟审稿口径）**；无未关闭 blocking/major（1 条 wontfix：TB-8-001 真实外部验证缺失，按用户 2026-12-26 口径）；无新 open issue。不是正式出版审稿结论；正式出版仍需真人三审三校。
- **工程验证**：`pytest` **391 passed**；`lint_chapters` 6/6；`lint_specs` 13/13；`lint_frontier` 122/122；`audit_readings` 101/101；`audit_depth` PASS（67/67 章达 8000 字；3.5=8993，4.7=8101）；`validate_pack review/round_03` 0 error / 0 warning。
- **逐 Lab 重跑**：`outputs/vApp/code_book_runs.json` 记录 70/70 rc=0、failed=0（Python 3.12.11，2026-12-26）。
- **目标与代码映射**：`objective_matrix.csv` 360/360 covered（其中 3 条人工覆盖）；`code_book_map.csv` 70/70 ok。
- **版本对应**：书稿/代码快照 commit `4a7179a`，tag `v2.3-B59`；全本阅读版 `大模型教科书_v2.3_全本阅读版.md`（22,815 行，3,691,241 字节，sha256 `fdff76c3725154f877a1b2c5451826764b0656090b6933e480bffc82feec9f7d`）。

## 2. round_02 四条 minor 的关闭证据

| ID | 严重度 | 处理结果 | 主要证据 |
|---|---|---|---|
| TB-4-004 | minor | verified | `tools/build_chapter_contracts.py` 增加 3 条人工覆盖（4.1-5→第 3 题、4.2-5→第 3 题、4.5-1→第 5 题）；JSON 写 `mapping_source=manual_override`；`docs/chapter_contracts.md` 新增“映射方式”列；`objective_matrix.csv` 重建后 360/360 covered，3 条覆盖行 notes 标注人工覆盖 |
| TB-5-003 | minor | verified | 新增 `tools/verify_code_book.py`；在临时副本 `/tmp/llmbook_b59_verify` 逐条重跑 70 个入口，结果写入 `outputs/vApp/code_book_runs.json`：total=70、passed=70、failed=0、verified_at=2026-12-26、Python 3.12.11；真实仓 70/70 期望输出存在 |
| TB-6-003 | minor | verified | `tools/embed_figures.py` 的 `READING_NOTES` 覆盖 76/76 SVG；章内图注格式改为“数据来源…。读法：…”，71/71 章内图注含“读法：”；`tools/build_figure_index.py` 改为调用 `reading_for()`，`docs/figures_index.md` 76/76 条含读法；SVG `<desc>` 同步 |
| TB-9-004 | minor | verified | `CONTRIBUTING.md` 新增“联系作者”（不公开个人邮箱，统一走 `.github/ISSUE_TEMPLATE/errata.md` 与 PR）与“格式范围”；`README.md` 同步；`docs/format_smoke.md` 记录 1.4/2.5/3.5 三章 Pandoc HTML 烟测 3/3 rc=0、stderr 0 字节；PDF/EPUB 明确留正式出版阶段 |

## 3. round_03 复审结果

审稿包：`review/round_03/`（`review_pack.md`、`issue_log.csv`、`objective_matrix.csv`、`code_book_map.csv`、`term_sheet.csv`、`errata_log.csv`、`cold_read_checklist.md` 等）。

- 配置：`full`，T1–T16 全 16 位模拟角色；Stage 9（覆盖 0–9 追溯）。
- 问题统计：24 行（20 条 round_01 复核 + 4 条 round_02 新 minor）；severities：blocking 2（均已 verified）、major 13（12 verified + 1 wontfix）、minor 9（全部 verified）；无 open issue。门决策 **PASS（模拟口径）**。
- 目标矩阵：`objective_matrix.csv` 360 条全部 `covered`，gap/partial 0；3 条人工覆盖标注 `mapping_source=manual_override`。
- 代码—书映射：`code_book_map.csv` 70/70 `ok`；每条 `verified_at` 记录 B59 逐条重跑 rc=0 与耗时；`code_book_runs.json` 留档。
- 图注与无障碍：76/76 SVG 有 `READING_NOTES`；71/71 章内图注含读法；76/76 图索引含读法。
- 分歧：T5 因无真人冷读给 CONDITIONAL；T16 按用户口径将 TB-8-001 记 wontfix，门决策 PASS（模拟），保留“正式出版前需真人三审三校/真实试读/第三方复算”的未决项。
- 字数红线与压缩：为容纳图注读法，2.5 压到 8797/8800、3.5 保持 8993/9000、3.6 压到 8800/8800、4.7 保持 8101（>=8000）；`test_b40`、`test_b47` 通过。

## 4. 本轮新增/重建产物

- 工具：`tools/verify_code_book.py`（新增）、`tools/build_chapter_contracts.py`（人工覆盖 + `mapping_source`）、`tools/embed_figures.py`（76 条 `READING_NOTES`）、`tools/build_figure_index.py`（读法入索引）
- 数据/记录：`outputs/vApp/code_book_runs.json`（70/70 重跑留档）、`docs/format_smoke.md`（HTML 烟测）、`docs/V2.3.1_ERRATA.md`（E39–E42）
- 章节契约与图注：`docs/chapter_contracts.md`、`outputs/vApp/chapter_contracts.json`、`docs/figures_index.md`、`plots/*.svg`（76 个 `<desc>` 更新）、各章嵌入图注（71 条）
- 发布维护：`README.md`、`CONTRIBUTING.md`、`CHANGELOG.md`、`pyproject.toml`（2.3.59）、`docs/00_front_matter.md`、`docs/STYLEGUIDE.md`、`docs/SYMBOLS.md`、`docs/PACKAGE_MAP.md`（122 JSON）、`docs/teacher_guide.md`、`docs/appendices/D_exercise_answers.md`
- 全本阅读版：`../大模型教科书_v2.3_全本阅读版.md`（含前言、67 章、附录 A–J、教师用书、章节契约、图表索引）
- 审稿包：`review/round_03/`（不覆盖 `review/round_02/`）

## 5. 未决与诚实边界

- **不是真实外部验证**：真实读者 0/1000、第三方 0 家；1000 名合成读者、27/27 模拟第三方、2 位模拟冷读者均为模拟，`is_simulated=true`，不构成真人试读或独立复算证据。
- **不是正式出版审稿**：round_03 全部为同一模型模拟角色，非独立真人审稿，也不是三审三校结论。
- **范围口径**：只有 CPU；无 GPU/集群/通信实测项按用户口径忽略，不计入指标；同机稳定复现即可，跨机器/跨 torch/CPU 版本不计入。
- **锚点**：CPU 可做锚点全部进 Lab；领域数据/硬件/集群/综述观察项不计入。
- **审稿深度**：未逐句通读 67 章；round_03 为自动扫描 + 重点章抽读 + 工程门禁 + 模拟冷读，不等于领域专家全稿精读。
- **待后续**：正式出版前真人三审三校、真人试读、第三方复算与 PDF/EPUB 版式检查；图索引当前以文件 stem 为主、未统一列章内图号（观察项，不 blocking）。