# B58 大修与复审报告（大模型教科书 v2.3-B58）

日期：2026-12-26  
范围：针对教材审稿团 `review/round_01` 的 2 blocking / 13 major / 5 minor 完成大修，并按用户要求用 `textbook-code-review-board` full 档重新审一轮（16 位模拟角色，不计费用）。

## 1. 结论摘要

- **round_01 20 条问题**：19 条 `verified`，1 条 `wontfix`（TB-8-001 真实外部验证缺失，按用户 2026-12-26 明确口径“外部读者和第三方直接模拟”，书内已明确不冒充真实证据）。
- **round_02 模拟复审**：门决策 **PASS（模拟审稿口径）**；无未关闭 blocking/major；新增 4 条 open minor（自动映射偏松、逐 Lab 重跑留档、图注读法、联系邮箱/多格式）。不是正式出版审稿结论；正式出版仍需真人三审三校。
- **工程验证**：`pytest` **391 passed**；`lint_chapters` 6/6；`lint_specs` 13/13；`lint_frontier --scope all` 1550/1550；`audit_readings` 101/101；`audit_depth` PASS（3.5=8993，4.7=8080）；`validate_pack review/round_02` 0 error / 0 warning。
- **版本对应**：书稿/代码快照 commit `97516bf`，tag `v2.3-B58`；全本阅读版 `大模型教科书_v2.3_全本阅读版.md`（1,944,068 字节，22,748 行，sha256 `9c354cab6d1615866d231235539101e0968233635eaabd757293a6d661640dc5`）。

## 2. round_01 问题闭环

| ID | 严重度 | 处理结果 | 主要证据 |
|---|---|---|---|
| TB-5-001 | blocking | verified | 1.4 改用 `llmbook/nn/rope.py` 的 `apply_rope`、`sinusoidal_encoding` 与真实 Lab 函数；旧不存在类/文件清零 |
| TB-9-001 | blocking | verified | 新增 `LICENSE`（正文 CC BY-NC-SA 4.0、代码 MIT、数据各自许可）、`NOTICE`、`LICENSES/` |
| TB-0-001 | major | verified | 新增 `docs/00_front_matter.md`：读者画像、前置、534 学时、5 条路径、首个成功承诺、不教什么、对标、AI 披露 |
| TB-2-001 | major | verified | 生成 `docs/chapter_contracts.md` 与 `outputs/vApp/chapter_contracts.json`；360/360 目标映射（含章末验收 checkbox 解析） |
| TB-4-001 | major | verified | 重写附录 D 解析器：619 题、0 占位、每题 1–2 句自检要点 |
| TB-5-002 | major | verified | `pyproject.toml` + `requirements-lock.txt` 锁定 Python 3.12 与直接依赖版本 |
| TB-6-001 | major | verified | 71 张章内 SVG 嵌入各章 `### 本章图表`；76/76 SVG 有 `<title>/<desc>`；`docs/figures_index.md` 全索引 |
| TB-6-002 | major | verified | 1.4/2.8 两个错误图路径改为存在路径，全仓图片路径扫描 0 缺失 |
| TB-7-001 | major | verified | `tools/build_package_map.py` 重建 `docs/PACKAGE_MAP.md`（67 章、68 章 Lab、55 测试、121 JSON、76 SVG、134 锚点、133 BibTeX） |
| TB-7-002 | major | verified | `docs/STYLEGUIDE.md` 重写为 B58；8 章补必修/选读；lint_chapters 6/6 |
| TB-7-005 | major | verified | README/前言/ANCHOR_TRIAGE 明确“CPU 可做锚点全部进 Lab；30 条领域数据 + 15 条硬件/集群 + 5 条综述为观察项” |
| TB-8-001 | major | **wontfix** | 真实外部验证仍 0/1000 读者、0 家第三方；模拟文件 `is_simulated=true`；书内明确不宣称真实试读；用户明确要求直接模拟 |
| TB-8-002 | major | verified | 新增 `docs/teacher_guide.md`（1718 行，67 章 45/90 分钟、PPT/板书、提问、作业、评分、组卷、模拟试讲） |
| TB-9-002 | major | verified | 新增 `CHANGELOG.md`、`CONTRIBUTING.md`、errata issue 模板；本地 git 提交 + tag `v2.3-B58`；errata E34–E38 |
| TB-9-003 | major | verified | 版权/作者/联系与 AI 披露写入前言、README、LICENSE、NOTICE、CONTRIBUTING |
| TB-4-002 | minor | verified | 附录 D `\/` 范数损坏归零（改 `\Vert`/`\vert`） |
| TB-4-003 | minor | verified | 619 题统一 `N. ★（约 X 分钟）` 编号与用时 |
| TB-7-003 | minor | verified | 版本水位统一 v2.3-B58 |
| TB-7-004 | minor | verified | 统一“投机解码”与 `KV cache`（论文原题保留例外） |
| TB-3-001 | minor | verified | 1.4 改为冻结 `4.532` 秒并注明随负载波动、复现以 JSON `runtime_sec` 为准 |

## 3. round_02 复审结果

审稿包：`review/round_02/`（`review_pack.md`、`issue_log.csv`、`objective_matrix.csv`、`code_book_map.csv`、`term_sheet.csv`、`errata_log.csv`、`cold_read_checklist.md` 等）。

- 配置：`full`，T1–T16 全 16 位模拟角色；Stage 9（覆盖 0–9 追溯）。
- 问题统计：24 行（20 条 round_01 复核 + 4 条新 minor）；severities：blocking 2（均已 verified）、major 13（12 verified + 1 wontfix）、minor 9（5 verified + 4 open）；门决策 **PASS（模拟口径）**。
- 目标矩阵：`objective_matrix.csv` 360 条全部 `covered`，gap/partial 0。
- 代码—书映射：`code_book_map.csv` 70/70 `ok`（入口/输出存在 + 全局 pytest 391 passed；移除旧错误 `llmbook/model/position.py` missing 行）。
- 新 minor：
  - TB-4-004：目标—习题自动 bigram 初配个别偏松（4.1-5、4.5-1），下版人工复核。
  - TB-5-003：70 个入口本轮未逐条重跑（有 B45 68/68×2 历史记录），发版前补批量重跑日志。
  - TB-6-003：图注模板未逐图给单位/读法。
  - TB-9-004：无作者联系邮箱；当前 Markdown 交付未做 PDF/EPUB 版式检查。
- 分歧：T5/T15 因真实外部验证缺失给 CONDITIONAL；T16 按用户口径将 TB-8-001 记 wontfix，门决策 PASS（模拟），并保留“正式出版前需真人三审三校/真实试读”的未决项。

## 4. 本轮新增/重建产物

- 前言与阅读指南：`docs/00_front_matter.md`
- 章节契约：`docs/chapter_contracts.md`、`outputs/vApp/chapter_contracts.json`
- 教师用书：`docs/teacher_guide.md`
- 图表索引：`docs/figures_index.md`
- 包地图：`docs/PACKAGE_MAP.md`
- 附录 D 重建：`docs/appendices/D_exercise_answers.md`（619 题）
- 许可与维护：`LICENSE`、`NOTICE`、`LICENSES/`、`CONTRIBUTING.md`、`.github/ISSUE_TEMPLATE/errata.md`、`CHANGELOG.md`
- 依赖：`pyproject.toml`、`requirements-lock.txt`
- 工具：`tools/build_chapter_contracts.py`、`tools/build_teacher_guide.py`、`tools/embed_figures.py`、`tools/build_package_map.py`、`tools/build_figure_index.py`、`tools/build_full_reading.py`
- 全本阅读版：`../大模型教科书_v2.3_全本阅读版.md`（含前言、67 章、附录 A–J、教师用书、章节契约、图表索引）
- 审稿包：`review/round_02/`（不覆盖 `review/round_01/`）

## 5. 未决与诚实边界

- **不是真实外部验证**：真实读者 0/1000、第三方 0 家；1000 名合成读者、27/27 模拟第三方、2 位模拟冷读者均为模拟，`is_simulated=true`，不构成真人试读或独立复算证据。
- **不是正式出版审稿**：round_02 全部为同一模型模拟角色，非独立真人审稿，也不是三审三校结论。
- **范围口径**：只有 CPU；无 GPU/集群/通信实测项按用户口径忽略，不计入指标；同机稳定复现即可，跨机器/跨 torch/CPU 版本不计入。
- **锚点**：134 条中 30 条领域数据 + 15 条硬件/集群 + 5 条综述为观察项，不宣称全部进 Lab；CPU 可做锚点全部进 Lab。
- **审稿深度**：未逐句通读 67 章；round_02 为自动扫描 + 重点章抽读 + 工程门禁 + 模拟冷读，不等于领域专家全稿精读。
- **待后续**：4 条 open minor；正式出版前真人三审三校、真人试读与第三方复算。
