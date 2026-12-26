# Textbook Review Round — 大模型教科书（v2.3-B72 复核版）

- 日期：2026-12-26
- 教材类型：self-study（自学指南）；学科包：cs_code.md（计算机 / 大模型）
- 类型专属必查项：前置诊断 3–5 题、首个成功承诺 ≤10 分钟（不可行写原因）、排错指南、学完自查清单
- 阶段门：Stage 9 — 发布与维护（full 档回看 Stage 0–9）
- 配置：full（T1–T16 全开）
- 模式声明：**模拟审稿**。用户给定 100 位专家预算，本轮落实为 **100 个模拟专家席位**（同一模型分角色，按 16 类角色 × 104 个审读单元分工，见 `panel_roster.csv`、`panel_summary.md`）；不是 100 位独立真人专家，不以席位票数制造共识，不产出正式审稿结论。
- 审稿范围：全书 67 章 + 附录 A–J + 10 个卷末项目 + 68 个章节 Lab + B64–B71 练习册 + 出版 PDF；全量复核事实层，并重跑 B72 版 1000 名模拟读者。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`（26,095 行 / 3,951,814 字节）
  - 代码仓：`.` @ `a6c24f9`
  - 出版 PDF：`./大模型教科书_v2.3-B72_出版版_A4.pdf`（1518 页；SHA-256 `d94a928415a78950744fa8d8d90bd758c0d2ee2217a86fae7b982fc6a3b23a09`）
- 利益冲突声明：无（模拟审稿）。

## 一、独立审稿意见（16 个角色聚合视图）

16 份角色文件见 `roles/T1.md`–`roles/T16.md`，由 T1–T16 聚合各自 6–8 个模拟席位形成（T1–T8、T10–T12、T14–T15 各 6 席，T9/T13 各 7 席，T16 8 席，共 100 席）；不把席位票数当证据。

- **T1 学科资深作者（模拟）**：134 条前沿锚点 fresh 重查 132/132 arXiv 匹配 + 2 条官方链接 200；360/360 目标可追溯；2 处换行截断公式已修复；读数审计 101/101。
- **T2 反方 / 纠错人（模拟）**：未发现把模拟当真实或把预印本当定论；核心数字与 arXiv/JSON 一致；无 blocking。
- **T3 教学设计师（模拟）**：objective_matrix 360 行 covered 360 / gap 0；assessment_blueprint 360 条覆盖 360/360；67 章 10 个固定二级标题；0.1 Lab 约 1.35 秒。
- **T4 学习科学（模拟）**：534 学时需按前言 A–E 路径裁剪（约 70–180 小时）；274 处列表化降低单段并列负荷；模拟读者认知负荷反向分 3.1550（与 B71 同，非实测）。
- **T5 冷读者（模拟）**：0.1/0.2/1.3/2.1–2.3/5.1 可复述，0.1 Lab 可跑；B72 样张（封面、前言、0.1）无乱码错位；卡点剩长句。
- **T6 中文技术编辑（模拟）**：274 处列表化、47 处列表空行、3 处行内代码、26 处截断行内数学、2 处换行截断公式已回写源；PDF 0 Missing character / 0 LaTeX Warning。
- **T7 术语一致性（模拟）**：当前入口统一 v2.3-B72（README、pyproject 2.3.72、front matter、STYLEGUIDE、SYMBOLS、teacher_guide、chapter_contracts、附录 D）；历史 B71 文档保留原版本号。
- **T8 习题测评（模拟）**：619 道原题均有答案要点，B64–B71 共 256 道练习册题带详解；蓝图只到 360 条目标级，未逐题挂 619 题（TB-8-001，minor open）。
- **T9 代码工程（模拟）**：pytest 415 passed（3 warnings，119.15 s）；code_book_map 68/68 ok，且在隔离仓库副本单独复跑 68 个 Lab 命令 **68/68 rc=0**（`code_book_rerun_rc.json`）；模拟第三方复算 90/90（全本 hash 一致）；无密钥/内网/GPU 依赖。
- **T10 教学代码（模拟）**：68 个章 Lab 单一命令、固定 seed、断言可查；研究性脚本标选读，不冒充主线。
- **T11 数据安全合规（模拟）**：audit_open_data PASS（SMS 5,574 行、Adult 48,842 行字段级一致）；公开数据来源/许可/隐私边界清楚；法规结论不作法律意见。
- **T12 图表无障碍（模拟）**：76 张 SVG 有 title/desc；147 处图注并入 caption；73 处 overfull 与 B71 同值（TB-6-003，minor open）。
- **T13 排版出版（模拟）**：1518 页、20,358,208 字节、SHA-256 `d94a9284…23a09`；两遍 xelatex rc=0；0 error / 0 Missing character / 0 Undefined / 0 LaTeX Warning；overfull 73 处同 B71。
- **T14 教师视角（模拟）**：教师用书 45/90 分钟切分、课堂提问、评分标准可用；534 学时需裁剪；练习册可按卷配套。
- **T15 版权合规（模拟）**：CC BY-NC-SA 4.0 / MIT / 数据许可三套齐全；AI 生成披露、模拟审稿声明、真实外部 0/1000 读者与 0 家机构边界完整。
- **T16 元审稿（模拟）**：0 blocking、0 open major；4 条 issue（3 minor open、1 minor verified）；阶段 0–9 自动门满足，可判 **PASS（模拟）**。

## 二、元审稿整合

- 去重后问题数：blocking 0 / major 0 / minor 4（3 open、1 verified）/ polish 0；合计 4 条（见 `issue_log.csv`、`evidence_log.csv`）。
- 主要分歧：无 blocking/major 级分歧。T13/T6 对剩余 48 句 ≥120 汉字长句是否本轮强改的分歧，按“B72 全本 hash 已冻结，本轮只披露、不扩改动面”处理为 minor open（TB-3-004）；T8 认为测评蓝图应扩到 619 题，T16 判定为下版建议（TB-8-001）；T13 对 73 处 overfull 是否调表宽，按“与 B71 同值、不牵动全本 hash”留 minor open（TB-6-003）；B72 发布时未重跑模拟读者，round_18 已补跑并与 B71 逐项一致（TB-9-004，verified）。
- **门决策：PASS（模拟）**。0 open blocking、0 open major；Stage 9 自动关口条件均满足（以 `outputs/gate_decision_stage9.md` 与 `decision_log.csv` 为准）。
- 决策理由：用户“重新审整个工作、确保事实准确、继续模拟读者”的要求已落到 fresh 事实核验（134 条锚点）、自动检查重跑、100 席单元覆盖、B72 版 1000 名模拟读者重跑；无未关 blocking/major。PASS 仅为模拟门结论，不等于正式出版通过。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|---|
| TB-3-004 | 3 | T3/T6 | minor | open | 章节正文剩余长句 | B72 列表化后仍有 191 句 ≥95 汉字、48 句 ≥120 汉字技术长句，未逐句改写 | 若用户仍反馈卡顿，下版只挑读者标记段落人工润色 | 统计口径与 round_17 同：docs 正文非表/列表/标题行按句切分（EV-3-004） |
| TB-6-003 | 6 | T13 | minor | open | `work_publish/book.passS2.log`、`book.tex` | 73 处 overfull（与 B71 passR2 同值），最大 25.25742pt，3 处 >20pt | 不强行改表宽；下版统一处理 | 日志核验：0 error / 0 Missing character / 0 Undefined / 0 LaTeX Warning（EV-6-003） |
| TB-8-001 | 8 | T8 | minor | open | `assessment_blueprint.csv` | 360 条映射覆盖 360/360 目标，但未逐题列出 619 道原题 + 256 道练习册题 | 下版若维护蓝图可逐题挂目标与难度 | validate_pack：blueprint 360 覆盖 360/360（EV-8-001） |
| TB-9-004 | 9 | T9/T13 | minor | verified | README、CHANGELOG、B72 报告、模拟读者脚本 | B72 发布时未重跑模拟读者；round_18 已补跑 B72 版 1000 名模拟读者，与 B71 逐项一致 | 同 seed/同公式重跑并同步文档，不把格式改进折算为提分 | 摘要 JSON n=1000、is_simulated=true、0.8953/4.1159/8.5470（EV-9-004） |

## 三、事实准确性专项核验

- **前沿锚点 134 条全量 fresh 重查**（`tools/b72_factcheck.py` → `frontier_arxiv_check.json`）：
  - 132 条 arXiv 记录（131 个唯一 ID）全部 fetch 成功，题名 token 重合 ≥0.75 且发表年月一致，`arxiv_ok=132/132`、`arxiv_issues=0`。
  - 2 条非 arXiv 来源（AWS ElastiCache 博客、Stanford HAI AI Index 2026 第 2 章 PDF）HTTP 200。
  - 未发现锚点题名/日期/编号与来源不符；未逐条复算经典公式与所有数值实验。
- **自动检查重跑**（B72 全本 hash `063adc7b…`）：
  - `pytest`：**415 passed, 3 warnings in 119.15s**；
  - `lint_specs` 13/13（67 章、534.0 学时）；`lint_frontier --scope all` **1550/1550**；`lint_chapters` 6/6（67 章）；
  - `audit_readings` 101/101、stale 18/18；`audit_depth` SPECIAL PASS（v03/ch05 8994 字、v04/ch07 8101 字）；`audit_open_data` PASS；
  - 0.1 Lab `python3 -m labs.v00.ch01_lowrank` rc=0、耗时 1.353 s；复跑后已恢复 `outputs/v00/ch01.json`，`git status` 无 outputs 漂移；
  - B72 模拟第三方复算 90/90，`is_simulated=true`；
  - 隔离仓库副本（`/tmp/b72_repo_copy`）逐条复跑 68 个章 Lab 的 `run_cmd`：**68/68 退出码 0**（只校验退出码，不比对冻结输出；结果 `code_book_rerun_rc.json`）。
- **B72 版 1000 名模拟读者重跑**（`docs/validation/simulated/run_reader_simulation_b72.py`）：
  - n=1000，`is_simulated=true`，seed 20261226，沿用 B71 难度基线、未新增题；
  - 总体理解 0.8953、五点 4.1159、推荐 8.5470、可出版 4.1180、信任 4.3750、边界诚实 4.5350、认知负荷反向 3.1550、Lab 可跑 4.1660、错误数 0.1130、用时 50.93、推荐≥8 0.8580、理解≥7 0.9750；
  - 与 B71 逐项完全一致（roles/packages 全同），不把格式改进折算为提分。
- **未覆盖/限制**：未做真人读者试读、真人第三方复算或真人三审三校；真实外部仍为 0/1000 读者、0 家机构。不得把本轮模拟核验写成正式出版审读结论。

## 四、对齐矩阵与测评蓝图

- `objective_matrix.csv`：360 行，covered 360 / partial 0 / gap 0（100%）；每行含正文、例题/Lab、习题、代码与章末验收引用。
- `assessment_blueprint.csv`：360 条目标-习题映射，覆盖 360/360 目标；619 道原题 + 256 道练习册题未逐题进 blueprint（TB-8-001，建议级）。
- `code_book_map.csv`：68 个章 Lab，ok 68 / stale 0 / failed 0 / missing 0（100%）；run_cmd、expected_output、verified_at 齐全。

## 五、冷读与教学验证（模拟）

- 见 `cold_read_report.md`：模拟冷读 7 节完成，0.1 Lab 1.353 秒（已就绪环境），10 分钟跑通可达；B72 样张（封面 p1、前言 p8/p10、0.1 p16）可读、无乱码。
- 教师视角：45/90 分钟课时切分与卷末项目可用；534 学时需按 A–E 路径裁剪。
- 性质：模拟冷读 + 1000 名合成读者，非真人试读；真实学习效果仍需真人验证。

## 六、下一门与未决

- 允许进入：B72 发布维护 / 下一版编辑；本轮 Stage 9 模拟门为 PASS。
- 未关闭项：TB-3-004（minor，48 句 ≥120 汉字长句）、TB-6-003（minor，73 处 overfull）、TB-8-001（minor，蓝图未逐题）。
- 下一轮需要的角色：T6（按读者标记逐句润色）、T13（版式收口）、T8（蓝图扩题）、T16（复核）。
- 待用户决策：是否下版把 TB-3-004 标记段落逐句改写并升版；本轮不改 B72 冻结源。

## 附：本轮指标（以 gate_runner 与 validate_pack 输出为准）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360） |
| 示例可运行率（ok / 全部示例） | 100%（68/68） |
| 冷读通过率 | 模拟冷读 7/7 节完成（非真人） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮新增开放 issue 数 | 3 minor open（TB-3-004、TB-6-003、TB-8-001） |
| 模拟席位 | 100 席（16 角色 96 席 + 4 个切面席；`is_simulated=true`） |
| 事实核验 | 134 条锚点（132/132 arXiv 匹配 + 2 URL 200） |
| 出版 PDF | 1518 页；0 error / 0 Missing character / 0 LaTeX Warning；73 overfull（同 B71） |
| B72 模拟读者 | n=1000（合成）；理解 0.8953 / 五点 4.1159 / 推荐 8.5470（与 B71 同） |
