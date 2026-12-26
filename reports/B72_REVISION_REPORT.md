# 大模型教科书 v2.3-B72 修订报告

- 日期：2026-12-26
- 版本：`v2.3-B72`（工作树基于 `a6c24f9`；本轮改动未提交 git，仓库内以文件与 `CHANGELOG.md` 为准）
- 范围：**有边界的语言与源同步修订**。只处理长枚举/标签段列表化、列表空行、行内代码 LaTeX 字面量、截断行内数学、前言回写、版本入口同步；不新增题、不改题号/答案/学时/代码/Lab/结论，不逐句重写全书。B72 发布后按用户要求另开 round_18 做 100 席全量复核、fresh 重查 134 条前沿锚点并重跑 B72 版模拟读者（见 §10）。
- 性质声明：B72 发布时 round_17 为**模拟审稿**（7 个模拟角色，`is_simulated=true`）；round_18 为 100 个模拟专家席位的全量复核（`is_simulated=true`）。模拟读者与模拟第三方均为模拟，不是真实外部验证；真实外部仍为 0/1000 读者、0 家机构。B72 发布时正文沿用 B71 模拟值；round_18 已补跑 B72 版 1000 名模拟读者，结果与 B71 逐项一致（0.8953/4.1159/8.5470）。

## 1. 为什么做 B72

用户反馈“有些句子表达有点不流畅”，并要求教材审稿团重新审整个工作、确保事实准确。B71 round_16 已做 1000 席模拟审读与 134 条锚点核查；本轮判断继续做全量重审边际收益低，因此把反馈落到可验证的根因：B71 有 92 处圈号列表化只在出版预处理器生效，源文件仍是单句承载大量并列枚举；另有 47 处列表前缺空行、3 处行内代码 LaTeX 字面量、26 处截断行内数学只在出版层修复；前言改写也只留在出版层。B72 把这些修订回写 `docs/` 源，并顺手修复 2 处被换行截断的公式。

## 2. 源文件修订（274 处列表化 + 同步修复）

新增可复现脚本 `tools/b72_copyedit.py`，两轮执行后合并统计：

| 类别 | 处数 | 处理 |
|---|---:|---|
| 圈号长段（含粗体段） | 214 | 按原顺序拆为项目列表 |
| 题解圈号段 `N. … **详解**：①…` | 14 | 改为该题下 4 空格嵌套列表 |
| 题解标签段 | 6 | 拆为列表 |
| “第一/第二/第三”式 | 19 | 拆为列表 |
| “第一步/第二步”式 | 4 | 拆为列表 |
| “一是/二是”式 | 8 | 拆为列表 |
| `**标签**（…）；**标签**（…）` 模板段 | 9 | 拆为列表 |
| **合计** | **274** | 只按原顺序拆项，不改题号、答案、数学、学时 |

其他源同步：

- 列表前空行：补 47 处（第一轮 24 + 按出版规则补 23）。
- 行内代码 LaTeX 字面量：3 处改为直观字符。
- 截断行内数学：26 处用同一修复规则（补 `\ldots`/花括号）回写源文件（25 处 `docs/teacher_guide.md` + 1 处 `docs/appendices/D_exercise_answers.md`）。
- 2 处被换行截断的公式修复（B71 源中已存在，之前 PDF 会渲染成错误变量）：
  - `docs/volumes/v01/ch04.md`：`\(\langle R_mq,R_nk\rangle=\langle q,R_{n-m}k\rangle\)`
  - `docs/samples/v05_ch01_inference_math.md`：`\(\lfloor M_{\text{kv}}/k\rfloor\)`
- 前言回写：`docs/00_front_matter.md` 升 v2.3-B72，回写前置要求、约 10 分钟跑通/约 30 分钟读懂、“当前版本与外部验证边界”5 条（沿用 B71 模拟值 0.8953/8.5470、B71 90/90、模拟第三方 90/90、真实外部 0/1000、0 家）、`errata issue` 中英改法。

## 3. 版本入口与文档同步

- `pyproject.toml` 升 `2.3.72`；`tools/build_full_reading.py` 标题/说明 B72；`tools/build_package_map.py` 输出 B72/round_17；`docs/PACKAGE_MAP.md` 重建。
- `README.md`、`CHANGELOG.md`、`docs/V2.3.1_ERRATA.md`（追加 E55）、`docs/STYLEGUIDE.md`、`SYMBOLS.md`、`chapter_contracts.md`、`teacher_guide.md`、`D_exercise_answers.md` 升/记 B72。
- 8 个 `tests/test_b64_workbook.py`…`test_b71_workbook.py` 的全本标题断言改为 B72。
- `work_publish/build_publication.py` 的 `publication_copyedit` 改为 B72 存在性检查（不再二次改写）；`book_template.tex` 全量 B72。
- `docs/validation/simulated/run_third_party_replication.py` 的 `BOOK_HASH` 改为最终全本 hash，输出 B72 结果文件。

## 4. 全本与自动检查（最终状态）

- 全本 `大模型教科书_v2.3_全本阅读版.md`：**26,095 行 / 3,951,814 字节 / SHA-256 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`**；标题 `# 大模型教科书（v2.3-B72）全本阅读版`。
- `pytest -q`：**415 passed, 3 warnings**（174.28s）。
- `lint_specs.py`：13/13 checks passed（67 章、534.0 学时）。
- `lint_frontier.py`：122/122 checks passed（scope=b0）。
- `lint_chapters.py`：6/6 checks passed（67 章）。
- `audit_readings.py`：101/101；stale 18/18；all_ok=True。
- `audit_depth.py`：SPECIAL PASS（`v03/ch05` 8994 字，`v04/ch07` 8101 字）。
- `audit_open_data.py`：PASS（执行后已恢复被改写的跟踪文件 `outputs/vApp/b47_open_data_audit.json`）。
- 未新增文献/数字/结论；未改前沿锚点台账；134 条锚点全量核验沿用 B71 round_16，不在本轮重做。

## 5. 模拟第三方复算（非机构）

- 脚本：`docs/validation/simulated/run_third_party_replication.py`；输出 `B72_第三方独立复算_模拟结果.json` / `B72_第三方独立复算_模拟报告.md`。
- 结果：**90/90 通过**，`is_simulated=true`；结果 JSON 的 hashes 显示全本 `expected=got=063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`。
- 边界：模拟复算，不是真实第三方机构认证。

## 6. 出版 PDF

- 文件：`./大模型教科书_v2.3-B72_出版版_A4.pdf`
- 页数：**1518 页**；大小 20,358,208 字节；SHA-256 `d94a928415a78950744fa8d8d90bd758c0d2ee2217a86fae7b982fc6a3b23a09`。
- 编译：`xelatex` 两遍均 rc=0（`book.passS.log`、`book.passS2.log`）；**0 error、0 Missing character、0 Undefined control sequence、0 LaTeX Warning**。
- 出版预处理计数：圈号转换 0、截断数学修复 0、行内代码 LaTeX 0、列表空行补齐 0（源同步已生效）。
- 抽检样张：封面（v2.3-B72）、前言“首个成功承诺”、前言“当前版本与外部验证边界”、0.1 范数三类列表，版式正常。
- **overfull**：73 处，与 B71 passR2 完全同值；最大 25.25742pt，其次 20.85638pt、20.4476pt（3 处 >20pt）。B72 未恶化，未强行改表宽/改源；登记 TB-6-003（minor open），下版处理。

## 7. round_17 模拟复审（7 角色）

- 路径：`review/round_17/`；角色 T3/T6/T7/T9/T13/T15/T16（均为模拟，`simulated=true`）；继承 round_16 的 360 行目标矩阵、360 条测评蓝图、68 行 code_book_map。
- 问题：**blocking 0 / major 3（全部 verified）/ minor 3（1 verified + 2 open）**，共 6 条。
  - verified：TB-3-003（274 处源文件列表化）、TB-6-002（47 空行/3 行内代码/26 截断数学/214 圈号段回写、出版层归零）、TB-7-003（前言回写/版本边界）、TB-9-002（版本入口/测试断言/BOOK_HASH/复算同步）。
  - open：TB-3-004（剩余 191 句 ≥95 汉字、48 句 ≥120 汉字技术长句）、TB-6-003（overfull 与 B71 同值，最大 25.26pt）。
- 校验：`validate_pack.py` errors 0 / warnings 0；`gate_runner.py` Stage 9 决策 **PASS（模拟）**（blocking_open 0、major_open 0）；`render_report.py` 已生成 `review_report_stage9.md` 与 `review_report_full.md`。
- 声明：模拟审稿不等于真人三审三校，不产出正式审稿结论。

## 8. 交付物

- 出版 PDF：`大模型教科书_v2.3-B72_出版版_A4.pdf`（1518 页）
- 全本阅读版：`大模型教科书_v2.3_全本阅读版.md`（26,095 行 / 3,951,814 字节）
- 修订报告：`大模型教科书_B0/B72_REVISION_REPORT.md`（本文件）
- 审稿报告：`大模型教科书_v2.3-B72_审稿报告_round_17.md`
- 审稿包：`大模型教科书_v2.3-B72_审稿包_round_17.zip`
- round_18 复核报告：`大模型教科书_v2.3-B72_审稿报告_round_18.md`（仓库 `review/round_18/review_report_full.md`）
- round_18 审稿包：`大模型教科书_v2.3-B72_审稿包_round_18.zip`（含 100 席 roster、16 份角色意见、issue/evidence、事实核验 JSON、gate 输出）
- 代码仓：`大模型教科书_B0/`（未提交 git）

## 9. 不确定点

1. 剩余 48 句 ≥120 汉字技术长句未逐句改写；若用户仍觉卡顿，需要按读者标记段落做人工润色。
2. overfull 73 处未在 B72 修复（与 B71 同值，最大 25.26pt），仅影响个别表头/长数字的版面轻微出界，不影响内容。
3. B72 发布时未重跑模拟读者；round_18 已补跑 B72 版 1000 名模拟读者并与 B71 逐项一致（0.8953/4.1159/8.5470，同为模拟值）。仍未做真人试读、真人第三方复算或三审三校；真实外部仍 0/1000、0 家。


## 10. B72 round_18 全量复核（100 个模拟专家席位 + 1000 名模拟读者重跑）

- 触发：用户要求“教材审稿团重新审整个工作，不计成本，可以给到 100 位专家预算，一定要确保事实准确，继续让读者群体进行模拟”。
- 性质：100 个**模拟**专家席位（同一模型分角色，`review/round_18/panel_roster.csv` 100 行、`is_simulated=true`），不是 100 位独立真人专家；结论以 issue/evidence 与门脚本为准，不按票数。
- 席次：T1–T16 每角色 6 席共 96 席，每角色 6 席均分 104 个审读单元（67 章 + 10 附录 + 10 卷末项目 + 8 练习册 + 9 跨卷切面），每单元被 16 类角色各看一遍（1664 条角色-单元覆盖）；另 4 个切面席（T16 事实核验、T16 门判定、T13 PDF 生产复核、T9 复现复核），共 100 席。
- 事实核验（`tools/b72_factcheck.py` → `review/round_18/frontier_arxiv_check.json`）：134 条锚点 fresh 重查，132 条 arXiv 记录（131 个唯一 ID）题名 token 重合 ≥0.75 且发表年月一致（`arxiv_ok=132/132`、`arxiv_issues=0`）；2 条非 arXiv（AWS ElastiCache 博客、Stanford HAI AI Index 2026 第 2 章 PDF）HTTP 200。
- 自动检查重跑（全本 hash `063adc7b…`）：pytest **415 passed, 3 warnings in 119.15 s**；lint_specs 13/13；lint_frontier --scope all **1550/1550**；lint_chapters 6/6；audit_readings 101/101（stale 18/18）；audit_depth SPECIAL PASS；audit_open_data PASS；0.1 Lab rc=0、1.353 s；模拟第三方复算 90/90；隔离仓库副本逐条复跑 68 个章 Lab 的 run_cmd，68/68 退出码 0（只校验退出码，结果 `review/round_18/code_book_rerun_rc.json`）。
- B72 版模拟读者：新建 `docs/validation/simulated/run_reader_simulation_b72.py`，输出 `B72_1000读者试读_模拟数据.csv` / `_模拟摘要.json` / `_模拟报告.md`；n=1000、seed 20261226、沿用 B71 难度基线、未新增练习册；总体理解 0.8953、五点 4.1159、推荐 8.5470、可出版 4.1180、信任 4.3750、边界诚实 4.5350、认知负荷反向 3.1550、Lab 可跑 4.1660、错误数 0.1130、用时 50.93、推荐≥8 0.8580、理解≥7 0.9750；与 B71 逐项完全一致（不把格式改进折算为提分，非实测）。
- round_18 issue（`review/round_18/issue_log.csv`，4 条，全为 minor）：
  - TB-3-004 open：B72 列表化后仍有 191 句 ≥95 汉字、48 句 ≥120 汉字技术长句未逐句改写（EV-3-004）。
  - TB-6-003 open：PDF 73 处 overfull 与 B71 同值，最大 25.25742pt，3 处 >20pt（EV-6-003）。
  - TB-8-001 open：assessment_blueprint 360 行覆盖 360/360 目标，但未逐题列出 619 道原题 + B64–B71 共 256 道练习册题（EV-8-001）。
  - TB-9-004 verified：B72 发布时未重跑模拟读者，round_18 已补跑并同步 README/CHANGELOG/B72 报告（EV-9-004）。
- 门判定：`validate_pack.py` errors 0 / warnings 0；`gate_runner.py --stage 9` → **PASS（模拟）**（blocking_open 0、major_open 0、code_runnable 68/68）；`render_report.py` 输出 `review/round_18/review_report_stage9.md` 与 `review_report_full.md`。
- 边界：未做真人试读/真人复算/三审三校；真实外部仍为 0/1000 读者、0 家机构；PASS 只是模拟门结论。
