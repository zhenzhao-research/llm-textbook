# Textbook Review Round — 大模型教科书 GitHub 发布版（v2.3-B72-E1）round_21

- 日期：2026-12-27
- 教材类型：self-study（自学指南）；学科包：`cs_code.md`（计算机 / 大模型）
- 阶段门：Stage 9 — 发布与维护（GitHub 发布版独立复评）
- 配置：full（T1–T16 全开）
- 模式声明：**模拟审稿**。本轮为 **100 个模拟专家席位**（同一模型分角色；`panel_roster.csv` 100 行、`is_simulated=true`），不是 100 位独立真人专家，不产出正式审稿结论。另设 `legal/round_03/` 模拟外部法务团队（8 个角色 32 席，非真实律师、非法律意见）。
- 审稿范围：GitHub 发布版（基线 commit `d45915e0ec2fc55c907b07b9d24b26888cfd99e3`）：README、LICENSE/NOTICE、CONTRIBUTING、CITATION、`data/README.md` 与 `data/scaling_*.csv`、CI、publication、review 索引、Release 资产（PDF/zip/SHA）与发布声明；共 32 个审读单元。**未重审 67 章正文**（round_18 已审，正文未变）。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `bdeb1641dbe3689b0188e1bc4e8c64ec8e3fe89c4df06306f513cfd093fa97cb`（GitHub 版；规范版 `063adc7b...`，仅差 2 行合并说明与 76 张图相对路径）
  - 代码仓：`.` @ `d45915e0ec2fc55c907b07b9d24b26888cfd99e3`
  - E1 PDF（未改）：1,518 页 / 20,364,632 字节 / SHA-256 `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8`
  - E1 zip（本轮重打）：39,189,203 字节 / SHA-256 `d898f5d34b56f6392bfa2ecfa617bb01a382526c88df8bef255cc9c30be4359f`
  - LICENSE（本轮更新）：SHA-256 `c1d685e7465ba31335fafb95782e131891c541575a8bf52bad9f3bd68df20ccc`
  - NOTICE（本轮更新）：SHA-256 `9d93cb7f4fe070e8651220aa40a034b2fe34d36304a0314dc9186a583bce50aa`
- 利益冲突声明：无（模拟审稿）。

## 一、独立审稿意见（16 个角色聚合视图）

完整意见见 `roles/T1.md`–`roles/T16.md`；每角色 6 席（96 席）+ 4 个复核席（T16 事实核验/门判定主席、T13 Release 资产复核、T9 代码/CI 复现复核、T15 许可/发布合规复核），共 100 席。不把席位票数当证据。

- **T1 学科资深作者（模拟）**：正文未改；67 章/68 Lab/10 项目/619 原习题/256 练习册题/76 图/134 锚点与 PACKAGE_MAP、B72 报告一致。
- **T2 反方 / 纠错人（模拟）**：未发现把模拟写成真实；对“README 许可说明”逐项核对，抓出 `data/scaling_*.csv` 位于 LICENSE 第 1/3 节之间的空白区（TB-9-001）。
- **T3 教学设计师（模拟）**：首通路径与教学入口未改；无新问题。
- **T4 学习科学（模拟）**：模拟/实测边界清楚，无新问题。
- **T5 冷读者（模拟）**：首通 `python -m labs.v00.ch01_lowrank` 正常；README 未包含 round_21 及 data/scaling 许可说明（已分别由 TB-9-003、TB-9-001 覆盖），详见 `cold_read_report.md`。
- **T6 中文技术编辑（模拟）**：轮次索引与发布说明需同步到 round_21/legal round_03（TB-9-003）；其余表述统一。
- **T7 术语一致性（模拟）**：`README`/`CITATION`/`review/README`/`legal/README`/`PACKAGE_MAP` 仍停在 20 轮 / round_20 / legal round_02（TB-9-003）。
- **T8 习题测评（模拟）**：本轮未改题；题目/答案未回退，无新问题。
- **T9 代码工程（模拟）**：68 条 code_book_map 全 ok；发现 CI 未运行 `tools/lint_specs.py`（TB-9-002）。
- **T10 教学代码（模拟）**：首通 Lab 无需 GPU/付费 API；无新问题。
- **T11 数据与合规（模拟）**：无作者邮箱/密钥；发现 `data/scaling_*.csv` 的许可归属未明示（TB-9-001），`data/open/` 第三方数据卡仍各自许可。
- **T12 图表与无障碍（模拟）**：76 张图路径未改；无新增断链。
- **T13 排版出版（模拟）**：E1 PDF 未改；E1 zip 需随 LICENSE/NOTICE/README 同步重打（TB-9-001 的闭环项）。
- **T14 教师视角（模拟）**：教师入口清楚；未发现新问题。
- **T15 版权与出版合规（模拟）**：抓出 `data/scaling_points_chinchilla.csv`（244 数据行）与 `data/scaling_published_coefficients.csv`（15 数据行）的许可/上游署名空白（TB-9-001）。
- **T16 元审稿（模拟）**：首轮 CONDITIONAL（1 major + 2 minor open）；修复并复核后 **PASS（模拟）**；3 项全关闭；0 blocking / 0 open major；round_18 的 3 条 minor 仍 open（正文未改）。

## 二、元审稿整合

- 去重后问题数：**3**（blocking 0 / major 1 / minor 2）；修复后全部 `verified`。详见 `issue_log.csv`、`evidence_log.csv`（6 条证据：首轮 3 条 + 闭环 3 条）。
- 主要分歧：无 blocking 级分歧。T15/T11/T16 认为 scaling CSV 许可空白是 major（公开开源许可范围必须可执行）；T9/T13 认为 CI 漏 `lint_specs` 是 minor（不影响当前构建但削弱自动门禁）；T7/T16 认为轮次索引是 minor（不影响正文但影响发布可追溯）。
- **门决策：PASS（模拟）**（首轮 `CONDITIONAL`；修复后 PASS）。0 open blocking、0 open major；Stage 9 自动关口条件均满足（`outputs/gate_decision_stage9_initial.md`、`outputs/gate_decision_stage9.md`、`decision_log.csv`）。
- 决策理由：用户要求的第三轮 GitHub 发布版审稿与模拟法务复核均已完成；3 个问题均修复并复核；E1 zip 已用新 LICENSE/NOTICE/交付清单重打且包内 SHA 校验通过；正文未改，不重复审 67 章。PASS 仅为模拟门结论，不等于正式出版通过，也不替代真实律师意见。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|---|
| TB-9-001 | 9 | T15 | major | verified | LICENSE:7、22；NOTICE:5；CITATION.cff:22-24；data/scaling_points_chinchilla.csv；data/scaling_published_coefficients.csv | 两份 scaling CSV 未明确适用许可，未落入 LICENSE 第 1 节与第 3 节任何明确类别 | 新增 data/README.md；LICENSE 第 3 节 + NOTICE + LICENSES/README.md + CITATION 同步；同步 E1 zip（EV-9-004） | T16（模拟） |
| TB-9-002 | 9 | T9 | minor | verified | .github/workflows/ci.yml:26-40 | CI 只跑 pytest/lint_chapters/lint_frontier，未跑 lint_specs.py | ci.yml 增加 `python tools/lint_specs.py`（EV-9-005） | T16（模拟） |
| TB-9-003 | 9 | T7/T16 | minor | verified | README.md、CITATION.cff、review/README.md、legal/README.md、docs/PACKAGE_MAP.md、docs/RELEASE、CHANGELOG | 新开 round_21/legal round_03 后轮次索引仍停在 20 轮 / round_20 / legal round_02 | 同步全部索引与发布说明到 round_21/legal round_03，重跑 build_package_map.py（EV-9-006） | T16（模拟） |

## 三、分歧与未决问题

- 无 blocking/major 未决。残余不确定点：① 未做全新 venv 在线 `pip install -r requirements-lock.txt`（大包网络耗时），沿用 round_19/20 的依赖静态闭包 + 可选包屏蔽收集 + 当前环境 415 passed 复验；② `prompt_injections` 未获上游书面确认；③ `data/scaling_*.csv` 来源 Hoffmann 2022 / Epoch AI replication 的上游条款未独立核实（模拟法务 LGL3-02，中风险）；④ 67 章正文未查重（模拟法务 LGL3-05）；⑤ 真实外部审稿/法务/读者仍为 0。
- 本轮不修改 67 章正文；`round_18` 的 3 条 minor（TB-3-004 长句、TB-6-003 overfull、TB-8-001 测评蓝图）保持 open，不影响本轮 Stage 9 发布面门。
- 模拟法务 round_03 共 11 项问题（0 blocking；high 2、medium 3、low 6；4 mitigated、3 mitigated_residual_risk、4 accepted_residual），结论 `CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`，详见 `legal/round_03/legal_review_report.md`。

## 四、对齐矩阵更新

本轮为发布版独立复评，不重审学习目标；`objective_matrix.csv` 与 `assessment_blueprint.csv` 保持空壳（0 行），沿用 `review/round_18/` 的 360/360 目标覆盖记录。

## 五、代码—书映射核验

见 `code_book_map.csv`：68 条（ok 68 / stale 0 / failed 0 / missing 0）；沿用 round_18/19/20 的 68 章 Lab 命令，本轮复核未见代码/路径漂移。

## 六、下一门

- 允许进入：**GitHub 公开开源发布（保留模拟/非正式审稿/非法律意见声明，完成发布前 checklist）**；不授权正式出版或商业发行。
- 未关闭项：round_18 的 3 条 minor open（长句/overfull/测评蓝图）仍在；round_21 无未关闭 blocking/major；模拟法务 round_03 的 7 项残余风险已披露（3 中 4 低）。
- 正式出版/商用前：真实律师审阅（`legal/round_03/legal_review_report.md` 第六节 10 问）、逐章查重、`prompt_injections` 与 `data/scaling_*.csv` 上游书面确认或改下载脚本、公开数据 PII 专项、字体/图表清权、跨境/出口专项评估。

## 附：本轮指标（validate_pack.py / gate_runner.py 输出）

| 指标 | 数值 |
|---|---|
| 目标覆盖率 | 不适用（发布面独立复评；沿用 round_18 的 360/360） |
| 示例可运行率（ok / 全部示例） | 68/68 = 100% |
| 冷读通过率 | 1/1 模拟冷读通过（见 `cold_read_report.md`） |
| 习题覆盖率 | 不适用（正文未改） |
| 本轮新增开放 issue 数 | 0（首轮 1 major + 2 minor，全部 verified） |
| 证据条数 | 6（首轮 3 + 闭环 3） |
| 门决策 | PASS（模拟）；首轮 CONDITIONAL |

> 页眉声明：**模拟审稿 · 非正式审稿结论**。本轮为模拟审稿，不是出版社三审三校；另附 `legal/round_03/` 为模拟法务复核，非真实律师、不构成法律意见。