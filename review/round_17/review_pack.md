# Textbook Review Round — 大模型教科书（v2.3-B72 语言与源同步修订版）

- 日期：2026-12-26
- 教材类型：self-study（自学指南）
- 类型专属必查项：前置诊断、首个成功承诺 ≤10 分钟、排错指南、学完自查清单（B71 已核，本轮只核前言未回退）
- 阶段门：Stage 9 — 发布与维护（按 hard rule 12 回看变更 + 一致性）
- 配置：standard（7 个模拟角色：T3/T6/T7/T9/T13/T15/T16；本轮为 B72 有边界修订，不再开 1000 席全量重审）
- 模式声明：**模拟审稿**（同一模型角色扮演，非真人独立审稿，不产出正式审稿结论）。
- 审稿范围：B72 语言与排版修订：`docs/` 源文件 54 个文件、前言、版本入口、全本阅读版、出版 PDF；不重审未变更的 619 题与 68 个 Lab。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`（26,095 行 / 3,951,814 字节）
  - 代码仓：`.` @ `a6c24f9` + B72 未提交工作树
  - 出版 PDF：`./大模型教科书_v2.3-B72_出版版_A4.pdf`（1518 页 / 20,358,208 字节 / SHA-256 `d94a928415a78950744fa8d8d90bd758c0d2ee2217a86fae7b982fc6a3b23a09`）
- 利益冲突声明：无（模拟审稿）。

## 一、独立审稿意见（7 个角色聚合视图）

7 份角色文件见 `roles/T3.md`、`T6.md`、`T7.md`、`T9.md`、`T13.md`、`T15.md`、`T16.md`，均标（模拟）。

- **T3 教学设计师（模拟）**：360/360 目标、360 条测评蓝图、619 题编号与 534 学时未变；274 处列表化降低单段负荷；首个成功承诺 10+30 分钟已回写源文件。
- **T6 中文技术编辑（模拟）**：214 处圈号段、14 处题解圈号段、6 处题解标签段、19 处第一/第二式、8 处一是/二是式、4 处第一步/第二步式、9 处标签模板段共 274 处改列表；前言与 `errata issue` 已改；余 48 句 ≥120 汉字技术长句。
- **T7 术语一致性（模拟）**：当前入口统一 B72（README、pyproject 2.3.72、front matter、STYLEGUIDE、SYMBOLS、teacher_guide、chapter_contracts）；历史 B71 报告与 B71 练习册保留原版本号。
- **T9 代码工程（模拟）**：未改代码与 Lab；68 个 code_book_map 全 ok；pytest 415 passed；8 个 workbook 测试标题断言同步 B72；BOOK_HASH 同步。
- **T13 排版出版（模拟）**：出版预处理四项差异清零（圈号转换 0、截断数学 0、行内代码 0、列表空行 0）；PDF 两遍 rc=0、1518 页、0 error/0 Missing character/0 Undefined/0 LaTeX Warning；overfull 73 处与 B71 passR2 完全同值（最大 25.26pt，3 处 >20pt，登记 TB-6-003 minor open）。
- **T15 版权合规（模拟）**：许可未变；AI 生成披露、模拟口径与真实外部 0/1000、0 家边界保留；B72 不新增题、不重跑模拟读者，沿用 B71 模拟值。
- **T16 元审稿（模拟）**：0 blocking；3 major 全部 verified；1 minor verified；2 minor open（剩余 48 句 ≥120 汉字；73 处 overfull 与 B71 同值），均已披露；Stage 0–9 模拟门 PASS。

## 二、元审稿整合

- 去重后问题数：blocking 0 / major 3 / minor 3；合计 6 条（含 TB-6-003 overfull）。
- 主要分歧：无 blocking 级分歧。T3/T6 对剩余长句是否继续全改，按“B72 有边界，不做无限打磨”保留 1 条 open minor（TB-3-004）。
- **门决策：PASS（模拟）**。0 open blocking、0 open major；Stage 0–9 自动关口以 `outputs/gate_decision_stage*.md` 与 `decision_log.csv` 为准。
- 决策理由：用户上一轮反馈的“句不流畅”在本轮进一步落到源文件级 274 处列表化、47 处列表空行、3 处行内代码字面量、26 处截断行内数学和 2 处被换行截断的公式修复；全本 hash、BOOK_HASH、测试断言同步；自动检查全过。PASS 仅为模拟门结论，不等于正式出版通过。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题 | 验证 |
|---|---|---|---|---|---|---|---|
| TB-3-003 | 3 | T3/T6 | major | verified | docs 源 54 个文件 | 274 处枚举/标签长段未在源文件列表化；B71 仅在出版预处理转 92 处 | 出版层 conversion=0；pytest 415 passed；PDF 抽检 |
| TB-6-002 | 6 | T13/T6 | major | verified | docs 源 vs 出版预处理 | 47 列表空行、3 行内代码 LaTeX、26 截断行内数学只在出版层修复 | 出版日志四项计数为 0 |
| TB-7-003 | 7 | T7/T15 | major | verified | 前言 / 版本边界 | 前言改写只在出版层生效，docs 源仍为 B71 旧段 | 源文件回写并核对数字；PDF 抽检 |
| TB-9-002 | 9 | T9/T13 | minor | verified | 版本入口/tests/BOOK_HASH | 全本 hash 与测试断言未随 B72 同步 | 415 passed；模拟第三方复算 90/90 |
| TB-3-004 | 3 | T3/T6 | minor | open | 章节正文剩余长句 | 仍有 48 句 ≥120 汉字（191 句 ≥95）技术长句 | 已披露；下版只挑读者标记段落 |
| TB-6-003 | 6 | T13 | minor | open | 书稿 5255–5260、38974、78557–78559 | 73 处 overfull 与 B71 passR2 同值；最大 25.25742 / 20.85638 / 20.4476pt（3 处 >20pt） | 0 error/missing/undefined/warning；1518 页；不强行改表宽，下版处理 |

## 三、事实准确性与自动检查

- 本轮未新增文献/数字/结论；不重做 134 条前沿锚点全量核验（B71 round_16 已核，本轮未改 `frontier/anchors.yaml` 与相关引文）。
- 修复 2 处被换行截断的公式：1.4 `\langle R_mq,R_nk\rangle=\langle q,R_{n-m}k\rangle`；样章 5.1 `\lfloor M_{\text{kv}}/k\rfloor`。源文件 inline math 配对扫描 0 处不平衡。
- 自动检查（最终状态）：pytest 415 passed（3 warnings）；lint_specs 13/13（67 章、534 学时）；lint_frontier 122/122；lint_chapters 6/6；audit_readings 101/101（stale 18/18）；audit_depth SPECIAL PASS；audit_open_data PASS。
- 出版 PDF：1518 页 / 20,358,208 字节 / SHA-256 `d94a928415a78950744fa8d8d90bd758c0d2ee2217a86fae7b982fc6a3b23a09`；两遍 xelatex rc=0；日志 0 error、0 Missing character、0 Undefined control sequence、0 LaTeX Warning、73 处 Overfull（与 B71 passR2 同值）。
- 全本 SHA-256 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`；pytest 415 passed；B72 模拟第三方复算 90/90（结果 JSON 的 hashes 显示全本 expected=got=063adc7b...）。
- 限制：未做真人试读/真人第三方复算；真实外部仍 0/1000 读者、0 家机构。

## 四、对齐矩阵与代码映射

- `objective_matrix.csv`：360 行，covered 360/partial 0/gap 0。
- `assessment_blueprint.csv`：360 条目标-习题映射，覆盖 360/360。
- `code_book_map.csv`：68 个章 Lab，ok 68/stale 0/failed 0/missing 0。
- 本轮未改目标/题号/代码，故继承 round_16 矩阵并在本轮抽检编号与学时。

## 五、下一门与未决

- 允许进入：B72 交付与后续编辑；Stage 9 模拟门 PASS。
- 未关闭项：TB-3-004（minor open，48 句 ≥120 汉字技术长句）；TB-6-003（minor open，overfull 与 B71 同值，最大 25.26pt）。
- 下一轮建议：若用户仍觉得个别段落拗口，只按读者标记段落做人工润色；不再全量转换。
- 待用户决策：无阻断性决策。

## 附：本轮指标

| 指标 | 数值 |
|---|---|
| 目标覆盖率 | 100%（360/360，继承 B71） |
| 示例可运行率 | 100%（68/68，继承 B71） |
| 本轮新增开放 issue 数 | 1 minor open（TB-3-004） |
| 模拟角色 | 7 个（T3/T6/T7/T9/T13/T15/T16，`is_simulated=true`） |
| 全本 | 26,095 行 / 3,951,814 字节 / SHA-256 `063adc7b...` |
| 出版 PDF | 1518 页 / 20.4 MB / SHA-256 `d94a9284...` |
