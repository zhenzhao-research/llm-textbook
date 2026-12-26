# Textbook Review Round — 大模型教科书（v2.3-B71 出版润色版）

- 日期：2026-12-26
- 教材类型：self-study（自学指南）
- 类型专属必查项：前置诊断 3–5 题、首个成功承诺 ≤10 分钟（不可行写原因）、排错指南、学完自查清单
- 阶段门：Stage 9 — 发布与维护（按 full 档回看 Stage 0–9）
- 配置：full（T1–T16 全开）
- 模式声明：**模拟审稿**。用户给定 1000 个“专家”预算，本轮落实为 **1000 个模拟审读席位**（同一模型分角色并行，按 16 类角色 × 104 个审读单元分工，见 `panel_roster.csv`）；不是 1000 位独立真人专家，不以票数制造共识，不产出正式审稿结论。
- 审稿范围：全书 67 章 + 附录 A–J + 10 个卷末项目 + 68 个章节 Lab + B64–B71 练习册 + 出版 PDF。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `944b25ed1bbe23a9519a59044b0529d4e00303fdeeb1cdf8ec4a6c370f7f0513`（B71 冻结源未改；本轮润色只在出版预处理器中生效）
  - 代码仓：`.` @ `a6c24f9`
  - 出版 PDF：`./大模型教科书_v2.3-B71_出版版_A4.pdf`（passR2，1502 页；SHA-256 `2020cef0529883a8e129cee97157ad842dcf73f21ad9b91d198a522cc53fd10d`）
- 利益冲突声明：无（模拟审稿）。

## 一、独立审稿意见（16 个角色聚合视图）

16 份角色文件见 `roles/T1.md`–`roles/T16.md`，均由 T1–T16 聚合各自 62–63 个模拟席位形成；不把席位票数当证据。

- **T1 学科资深作者（模拟）**：134 条前沿锚点已核；核心公式/推导与测试对应；未发现 blocking 概念错误。经典结果未逐条外部复算。
- **T2 反方/纠错人（模拟）**：未发现把模拟结果当真实证据或把预印本当定论；保留真人复核边界。
- **T3 教学设计师（模拟）**：360/360 目标覆盖、360 条测评蓝图；首个成功承诺已修复。
- **T4 学习科学（模拟）**：534 学时需裁剪；92 处密集枚举转列表降低负荷；247 句长句留待 B72。
- **T5 冷读者（模拟）**：0.1/0.2/1.3/2.1–2.3 可复述、Lab 可跑；卡点集中在长句与密集枚举。
- **T6 中文技术编辑（模拟）**：92 处圈号段、前言版本边界、`errata issue` 已改；剩余长句 minor open。
- **T7 术语一致性（模拟）**：术语/符号/编号无冲突；中英混用 1 处已改。
- **T8 习题测评（模拟）**：619 题均有答案要点；360 条目标-题映射完整；建议 B72 把 blueprint 扩到 619 题。
- **T9 代码工程（模拟）**：pytest 415 passed；68 个 Lab 映射完整；无密钥/内网/GPU 依赖。
- **T10 教学代码（模拟）**：单命令、固定 seed、断言与 JSON 可查；部分研究性 frontier 脚本需标“选读”。
- **T11 数据安全合规（模拟）**：数据许可/隐私/沙箱边界清晰；具体法规需真人法务复核。
- **T12 图表无障碍（模拟）**：76 图、147 处图注入 caption、SVG 有 title/desc；73 处 overfull 属已知 minor。
- **T13 排版出版（模拟）**：1502 页、0 error、0 missing character、0 LaTeX warning、无 rerun；两遍编译稳定。
- **T14 教师视角（模拟）**：教师用书可做 45/90 分钟切分；534 学时需裁剪。
- **T15 版权合规（模拟）**：CC BY-NC-SA 4.0 / MIT / 数据许可三套齐全；AI 披露与真实外部 0/1000、0 家边界完整。
- **T16 元审稿（模拟）**：0 blocking；3 major 全部修复复核；1 minor open、2 minor wontfix、1 minor verified；阶段 0–9 模拟门可判 PASS。

## 二、元审稿整合

- 去重后问题数：blocking 0 / major 3 / minor 4 / polish 0；合计 7 条（见 `issue_log.csv`、`evidence_log.csv`）。
- 主要分歧：无 blocking 级分歧。T13/T15 对“是否回写 docs 源”的分歧按“B71 源冻结、出版预处理修复、如需改源升 B72”处理（TB-9-001，wontfix）；T6/T16 对剩余 247 句长句是否本轮强改，按“保 B71 哈希、不扩大改动面”留作 B72 open minor（TB-3-002）。
- **门决策：PASS（模拟）**。0 open blocking、0 open major；stage 0–9 自动关口条件均满足（以 `outputs/gate_decision_stage*.md` 与 `decision_log.csv` 为准）。
- 决策理由：用户最初的“句子不流畅”反馈已落到 3 条可复核 major（首个成功承诺、92 处圈号长段转列表、前言版本边界拆分）并完成 PDF 复核；事实层 134 条锚点元数据全核，自动测试/审计全过；无 blocking 或未关 major。PASS 仅为模拟门结论，不等于正式出版通过。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|---|
| TB-0-001 | 0 | T3/T5 | major | verified | 前言“首个成功承诺” | 30 分钟合并跑通与读懂，超出 self-study ≤10 分钟口径 | 拆成 10 分钟跑通 + 30 分钟读懂；首次装依赖另计 | PDF 第 2 页核对；build log |
| TB-3-001 | 3 | T6/T5 | major | verified | 62 个文档中的 92 处冒号圈号长段 | 超长单句形成密集文字，是“句子不流畅”主因之一 | 出版预处理转项目列表，不改语义/数学/编号 | build log“converted 92”；PDF 第 16/18 页抽检 |
| TB-7-001 | 7 | T6/T15 | major | verified | 前言“当前版本与外部验证边界” | 版本报告与模拟报告各成长串，模拟/真实边界混排 | 拆成 5 条：版本、模拟读者、模拟第三方、真实外部、复现口径 | PDF 第 4 页；数字与 B71 报告核对 |
| TB-7-002 | 7 | T6 | minor | verified | 前言“AI 生成内容披露” | `errata issue` 中英混用 | 改为“勘误条目（errata issue）” | PDF 第 4 页 |
| TB-3-002 | 3 | T5/T6 | minor | open | 全书 Lab 步骤/详解/推导 | 仍有 247 句 ≥95 汉字（最长约 248 字），未逐句改写 | B72 逐句分级：能拆则拆，技术定义保留 | 列入下一版工作 |
| TB-6-001 | 6 | T13 | minor | wontfix | `book.passR2.log` | 73 处 overfull，最大 25.26pt；0 missing char / 0 warning | 接受为已知 minor，B72 再收最大 3 处 | 日志核验 |
| TB-9-001 | 9 | T13/T15 | minor | wontfix | docs 源 vs 出版预处理 | 47 处列表空行、3 处行内代码字面量、92 处列表重排只在出版预处理生效 | B71 源冻结；若改源需升 B72 并重算全库哈希 | hash 核对；差异披露 |

## 三、事实准确性专项核验

- **前沿锚点 134 条全量核验**：对 `frontier/anchors.yaml` 的 134 条记录按 arXiv ID 批量查询 arXiv API，并对 2 条非 arXiv 来源直接访问官方链接：
  - 132 条 arXiv 记录题名 token 重合≥0.75 且发表年月一致；剩余 2 条（AWS ElastiCache 博客、Stanford HAI AI Index 2026 第 2 章 PDF）链接均 HTTP 200（见 `frontier_arxiv_check.json`）。
  - 未发现锚点题名/日期/编号与来源不符。
- **抽样外部核验**：tree-grams（2611.23093）、Benchleaking Is Accelerating（2611.21315）、PP-Rank（2611.13186）题名/摘要与 arXiv 页面一致；The Reliability Gap（2606.03305）注意到 arXiv v1（27 模型/199 正确）与 v2（25 模型/201 正确）数字不同，但书内未引用这些数字，仅作观察候选；后续引用须按 v2。
- **自动检查重跑**：pytest 415 passed（3 warnings）；lint_specs 13/13；lint_frontier 1550/1550；lint_chapters 6/6；audit_readings 101/101、stale 18/18；audit_depth SPECIAL PASS；audit_open_data PASS。
- **未覆盖/限制**：未逐条复算全书经典公式与每一个数值实验；未做真人读者试读与真人第三方复算；真实外部仍为 0/1000 读者、0 家机构。不得把这轮模拟核验写成正式出版审读结论。

## 四、对齐矩阵与测评蓝图

- `objective_matrix.csv`：360 行，covered 360 / partial 0 / gap 0（100%）；每行均含正文、例题/Lab、习题、代码与章末验收引用。
- `assessment_blueprint.csv`：360 条目标-习题映射项，覆盖 360/360 目标；其余 259 道习题仍见正文与附录 D，未逐题进 blueprint（T8 记为后续建议）。
- `code_book_map.csv`：68 个章 Lab，ok 68 / stale 0 / failed 0 / missing 0（100%）；run_cmd、expected_output、verified_at 齐全。

## 五、冷读与教学验证（模拟）

- 见 `cold_read_report.md`：模拟冷读 7 节完成；0.1 Lab 记录 runtime_sec≈0.83 秒，10 分钟跑通可达；可复述核心目标；卡点主要是长句/密集枚举（已改善）。
- 教师视角：教师用书 45/90 分钟切分与卷末项目可用；534 学时需按路径裁剪。
- 性质：模拟冷读，非真人试读；真实学习效果仍需真人验证。

## 六、下一门与未决

- 允许进入：B72 维护/下一版编辑；本轮 Stage 9 模拟门为 PASS。
- 未关闭项：TB-3-002（minor，247 句长句）；TB-6-001、TB-9-001 为 accepted minor（wontfix 有理由）。
- 下一轮需要的角色：T6（逐句润色）、T5（真人或模拟复读对照）、T13（版式收口）、T16（复核）。
- 待用户决策：是否把 TB-3-002 的 247 句逐句改写并升版 B72（会改变全本 hash、测试与审稿证据）；本轮不改 B71 冻结源。

## 附：本轮指标（gate_runner 与 validate_pack 输出为准）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360） |
| 示例可运行率（ok / 全部示例） | 100%（68/68） |
| 冷读通过率 | 模拟冷读 7/7 节完成（非真人） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮新增开放 issue 数 | 1 minor open（TB-3-002） |
| 模拟席位 | 1000 席（16 角色 × 104 单元；`is_simulated=true`） |
| 出版 PDF | 1502 页；0 error / 0 missing char / 0 LaTeX warning；73 overfull |
