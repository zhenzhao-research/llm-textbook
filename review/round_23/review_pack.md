# Textbook Review Round — 大模型教科书 v2.3-E1 电子教学版（v2.3.2 新评审轮） v2.3-E1

- 日期：2026-12-28
- 教材类型：self-study（自学指南）
- 类型专属必查项：前置诊断 3–5 题、首个成功承诺 ≤10 分钟、排错指南、学完自查清单
- 阶段门：Stage 9 — 发布与维护（public_release）
- 配置：full（T1–T17，全部为模拟审稿；非独立证据，非真人审稿）
- 审稿范围：全文（67 章正文、68 个 CPU Lab、10 个卷末项目、附录 A–J、教师用书、8 册补充练习册）＋公开电子教学版发布包
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `d2dc80e654df225e7ede57c176b883acd0f699df568140e5eff24bb94a00901c`
  - 代码仓：`.` @ `825e7ea`（本轮工作区基线干净，仅新增 `review/round_23/`）
- 外部实践卡：已启用 T17，见 `scout_card.md`（7 条来源来自 2026-12-28 公开检索；外部实践侦察为模拟，不等同真实外部验证）
- 利益冲突声明：无

## 一、独立审稿意见（17 个模拟角色）

各角色完整意见见 `roles/T1.md`–`roles/T17.md`；以下为整合摘要。

| 角色 | 角色名（模拟） | 总体判断 | 本轮关键点 |
|---|---|---|---|
| T1 | 学科资深作者 | PASS（学科内容） | 67 章与附录完整，从零实现主线与外部课程对照一致 |
| T2 | 学科反方 / 纠错人 | PASS（学科内容） | 未发现新的 blocking 概念错误；样章标识需保持 |
| T3 | 教学设计师 | PASS（教学设计） | 360 目标 + 619 原习题 + 256 补充题 + 68 Lab 闭环 |
| T4 | 学习科学专家 | CONDITIONAL | 真实外部阅读验证为 0，合成读者不能当学习效果 |
| T5 | 冷读者（目标读者） | PASS（冷读） | 首通 Lab 退出码 0；包内 173/173 校验 OK、147 链接无缺失 |
| T6 | 中文技术编辑 | PASS | 读者层扫描 7 目标、0 error、0 warning |
| T7 | 术语与一致性编辑 | PASS（抽查） | 未发现新术语阻断；发布轮次引用需同步 |
| T8 | 习题与测评专家 | CONDITIONAL | 360 条目标/蓝图覆盖完整；round_22 两份矩阵空表（TB-9-003） |
| T9 | 配套代码工程审稿人 | PASS | code_book_map 68/68 ok，首通 Lab 可运行 |
| T10 | 教学代码审稿人 | PASS | 章节—Lab 映射完整，CPU-only 可运行 |
| T11 | 数据 / 安全 / 合规审稿人 | PASS | 许可、数据卡与 AI 披露边界清楚 |
| T12 | 图表与无障碍审稿人 | CONDITIONAL | 76 SVG/147 链接正常；PDF Tagged: no 与 73 overfull 为已知限制 |
| T13 | 排版与出版技术专家 | BLOCK | 同名 README 冲突（TB-9-001）；manifest 版本映射陈旧（TB-9-004） |
| T14 | 教师 / 授课者视角 | CONDITIONAL | 教学材料完整；缺少真实课堂数据，彩排缺 T14 有效行 |
| T15 | 版权与出版合规专家 | PASS | 三套许可/披露齐全；外部来源只作结构参照 |
| T16 | 元审稿人（教材主编） | BLOCK | 1 blocking + 3 major，gate_runner 判 BLOCK |
| T17 | 外部实践侦察官 | PASS（外部实践卡） | 4 类检索已完成；行业统一课程标准未查到，已披露 |

## 二、元审稿整合

- 去重后问题数：blocking 1 / major 3 / minor 0 / polish 0
- 主要分歧：T13/T16 认为新版全量同名冲突与版本映射必须阻断发布；T1–T12 多数认为正文与代码本体可读可运行。两者不冲突：**内容审读可读，但发布证据与发布技术门不能通过。**
- 门决策：**BLOCK**（由 `gate_runner.py` 计算，详见 `outputs/gate_decision_stage9.md`）
- 决策理由：`release_rehearsal_complete` FAIL、`release_evidence_present` FAIL、`release_prerequisites_complete` FAIL 与 `verify_release.py` exit=1；且 TB-9-001 为未关 blocking。gate_runner 判定规则：有未关 blocking 或 `release_prerequisites_complete`/`evidence_complete` 失败即 BLOCK。

| ID | 阶段 | 角色 | 严重度 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|
| TB-9-001 | 9 | T13 | blocking | `dist/...zip`；`outputs/verify_release_round23.json` | 发布 zip 内 3 个不同目录存在内容不同的同名 `README.md`；v2.3.2 `verify_release.py` 全量 basename 冲突检查 `archive_members` FAIL。 | 三份 README 改为唯一 basename；同步包内 SHA256SUMS、release_manifest.members/member_sources、交付清单与构建源；重建 zip。 | 重跑 `verify_release.py` 必须 exit 0；重跑发布前模拟彩排。 |
| TB-9-002 | 9 | T16 | major | `rehearsal_feedback_log.csv`；`release_rehearsal_report.md` | 声明 rounds=2，但日志仅 round 1；role_id 为 P01–I10，severity 含 47 行 `polish`；缺 T5/T14/T16 与 T13/T15 的有效行；`release_rehearsal_complete` FAIL。 | 按 v2.3.2 §4.5 补合法角色行/轮次与 severity（含 T5/T14/T16、T13 或 T15、T9/T10）；或如实调整 rounds/报告；重建后重跑门禁。 | 重跑 `gate_runner.py` 检查 `release_rehearsal_complete` PASS。 |
| TB-9-003 | 9 | T16 | major | `review/round_22/objective_matrix.csv`；`assessment_blueprint.csv`；`outputs/gate_runner_round22_baseline.json` | round_22 阶段 4 两份矩阵只有表头；新 Skill 对 round_22 跑 `gate_runner.py` 直接 BLOCK（`release_prerequisites_complete` FAIL）；round_23 已导入 round_18 的 360 条历史矩阵并通过覆盖率检查，但发布 manifest 仍指向 round_22。 | 确认累计证据归属：将 360 条历史矩阵作为正式阶段 4 累计证据写入发布证据链（或补齐 round_22），并把 release_manifest/policy 的 review 指向同步到新轮。 | `gate_runner.py` 的 `release_prerequisites_complete` PASS；coverage ≥95%、blueprint 100%。 |
| TB-9-004 | 9 | T16 | major | `release_manifest.json` review/source；`release_policy.json` | manifest 仍写 `review.round=round_22/decision=PASS` 与 `source.target_commit=fa3392e`；policy 写 `worktree=dirty`；包内 `电子教学版说明`/`README_仓库首页` 与当前 `825e7ea` 工作树逐字节一致。 | 修复其他问题后重建包，将 manifest/policy 的 target_commit 更新到洁净新 commit，review.round/decision/report 与 rehearsal 路径切到新轮；同步 Release 文档。 | 重跑 `verify_release.py` 与 `gate_runner.py`；核对 manifest、README、版本说明、SHA256SUMS 与 zip 一一对应。 |

### 阶段 9 人工核验项

| 检查项 | 结论 | 依据 |
|---|---|---|
| 版本对应（书/仓库/版本说明/release_manifest） | FAIL（TB-9-004） | manifest 仍指 round_22 与 fa3392e+dirty；包内文档与 825e7ea 一致 |
| 勘误表与反馈通道 | PASS | `docs/V2.3.1_ERRATA.md`、`CONTRIBUTING.md` 存在；发布文档保留反馈通道 |
| 许可与引用 | PASS | `LICENSE`、`NOTICE`、`LICENSES/README.md`、包内两份数据 CSV 均在包内；reader scan CLEAN |
| AI 生成内容披露 | PASS | `AI_GENERATION_DISCLOSURE.md` 与公开文档声明一致 |
| 发布包（PDF/zip/校验） | FAIL（TB-9-001） | 外层哈希/页数/包内 173 条校验 OK；但同名 README 冲突使 `archive_members` FAIL |
| 公开电子教学版四类 stage-9 证据 | 本轮补建后 PASS（证据行齐全） | `evidence_log.csv`: `release_consistency`/`reader_layer_cleanup`/`simulation_boundary`/`release_rehearsal` 均存在；但彩排内容仍不满足 TB-9-002 |
| 模拟/真实边界 | PASS | `real_external_count={readers:0, institutions:0}`，所有角色与彩排席位均为模拟 |
| T17 外部实践卡 | PASS | `scout_card.md` 校验 0 错误；7 条真实来源，含未查到项 |

## 三、分歧与未决问题

- 争点：新版 v2.3.2 的“全量同名冲突”与“彩排 schema”是否应阻断本已按旧版 PASS 的 v2.3-E1 发布包？
- 双方意见：T13/T16 认为必须阻断，因为新 Skill 规则 24 明确要求检查同名文件冲突，且 `verify_release.py`/`gate_runner.py` 是发布门唯一机检；T1/T9/T15 认为正文与代码本身未发现阻断，可先记录为发布工程问题。
- 需要的证据：作者按 TB-9-001–TB-9-004 修复后重建的 zip、更新后的 `release_manifest.json`/`release_policy.json` 与新的 `verify_release.py`/`gate_runner.py` 输出。
- 未决：历史 round_18 的 360 条矩阵能否直接作为 v2.3-E1 的累计阶段 4 证据，需作者确认版本血缘；本轮先按累计证据规则导入并在本日志披露来源，未改写历史 round_18/22 文件。

## 四、对齐矩阵更新

见 `objective_matrix.csv`（从 `review/round_18/objective_matrix.csv` 导入的 360 条历史累计证据；本轮只读复核）。gap 数量：0；测验蓝图见 `assessment_blueprint.csv`（360 条，覆盖目标 360 / 360）。**说明**：`review/round_22` 自身两份文件为空表头，已登记 TB-9-003；本轮不改写 round_22。

## 五、代码—书映射核验

见 `code_book_map.csv`。ok 68 / stale 0 / failed 0 / missing 0；首通 `python3 -m labs.v00.ch01_lowrank` 退出码 0、`all_passed=True`（模拟冷读执行后已恢复 3 个被改写的生成文件）。

## 六、下一门

- 允许进入：**不允许进入发布确认（9B-2）**；当前为 `BLOCK`。仅允许在修复 TB-9-001–TB-9-004 后重跑 Stage 9 / 新评审轮。
- 未关闭项：TB-9-001（blocking）、TB-9-002/003/004（major）。
- 下一轮需要的角色：T13、T15、T16、T17 必开；补 T5、T14 与 T9/T10 的合法彩排角色行；若正式出版另需真实法务与国内出版流程 checkpoint。

## 附：本轮指标（由 validate_pack.py 输出，口径见 SKILL.md「指标定义」）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360） |
| 示例可运行率（ok / 全部示例） | 100%（68/68） |
| 冷读通过率 | 模拟冷读首通可读可运行（非真实读者统计） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮新增开放 issue 数 | 4（1 blocking + 3 major） |

## 七、外部实践侦察摘要（T17）

- 官方课程：Stanford CS336 Spring 2025（`http://cs336.stanford.edu/spring2025/index.html`）与 Stanford Online 课程页，支持“从零实现、全流程数据/训练/评测”定位对照。
- 开放课程：Hugging Face LLM Course（库使用型），与本教材“从零 CPU 实现”形成定位差异。
- 学术课程报告：arXiv:2407.19798（Charles University）、arXiv:2512.05167（两段式 ML→LLM），用于作业/活动与课程衔接对照；证据等级 B/C。
- 课程大纲：南京工程学院《大语言模型通识》与 MIT Professional Education 课程表，用于主题覆盖对照。
- 未查到：公开可验证的行业统一课程标准、针对同类开源教材的真实外部学习效果对照研究；详见 `scout_card.md` 第 3 节。外部来源不改变“模拟审稿/真实外部验证为 0”的边界。
