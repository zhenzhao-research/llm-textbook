# Textbook Review Round — 大模型教科书 v2.3-E1 电子教学版（v2.5.2 round_25 大修复核）

- 日期：2026-12-28
- 教材类型：self-study（自学指南）
- 类型专属必查项：首个成功承诺实测约 1 秒、退出码 0（书内首通 Lab；`review/round_25/outputs/lab01.txt`）；前置诊断、排错指南与学完自查清单见各卷导引、章末验收、附录及教师用书；模拟冷读报告见 `cold_read_report.md`。
- 阶段门：Stage 9 — 发布与维护（public_release 公开电子教学版）
- 配置：full（T1–T17，全部为同一模型模拟角色）
- 模式声明：模拟审稿 17 位（非独立证据，非真人审稿）；真实外部读者=0、真实外部机构=0。
- 审稿范围：全文：67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产
- 外部实践卡：`scout_card.md`（8 条公开来源，4 类检索；外部实践侦察为模拟，不等同真实外部验证）
- 书稿路径与版本哈希：
  - `/home/user/Doubao/chats/38461897580526082/llm-textbook/book/大模型教科书_v2.3_全本阅读版.md` — `7581923e23df2bbba3c926edd2867faf1773f2e6575ebf2b2a44d55d0947721d`（26,088 行 / 3,931,204 字节）
  - 代码仓：`/home/user/Doubao/chats/38461897580526082/llm-textbook`；基线 `825e7ea`，内容修复提交见 `release_manifest.source.target_commit`（发布证据随 `round_25` 归档，最终工作树 clean）
- 利益冲突声明：无；17 位角色均为同一模型模拟，不是独立真人审稿；未使用子 agent。

## 一、独立审稿意见（round_25 复核）

17 份完整意见见 `roles/T1.md`–`roles/T17.md`（角色隔离；T5 仅读书稿；T17 先出 `scout_card.md`）。`round_24` 的 3 blocking + 3 major 全部修复关闭，`round_25` 复核新增 2 条 minor 亦已修复关闭。汇总如下：

| 角色 | 判断 | 关注点摘要 | 文件 |
|---|---|---|---|
| T1 学科资深作者 | CONDITIONAL | 概念/公式抽样未见阻断错误；主张明确适用边界与反例，补充再版时效维护 | `roles/T1.md` |
| T2 学科反方 / 纠错人 | CONDITIONAL | 配比、显存账本、评测代理指标需写明失效条件 | `roles/T2.md` |
| T3 教学设计师 | CONDITIONAL | 360/360 目标对齐；534 学时偏长，缺最短路径与项目先修清单 | `roles/T3.md` |
| T4 学习科学专家 | CONDITIONAL | 示例先于抽象；部分理论章概念负荷高，缺间隔复习与错因反馈 | `roles/T4.md` |
| T5 冷读者 | PASS（模拟） | 首通 Lab 可运行；旧 `is_simulated=true`、合成读者分数已移出读者层；单一声明完整 | `roles/T5.md` |
| T6 中文技术编辑 | CONDITIONAL | 长句/被动欧化需继续打磨；读者页已清理旧流程词 | `roles/T6.md` |
| T7 术语与一致性编辑 | PASS | 术语表/符号表抽样一致；少数中英混用 | `roles/T7.md` |
| T8 习题与测评专家 | PASS | 360/360 目标有测评项，难度分层完整；抗 AI 代答判据待补 | `roles/T8.md` |
| T9 配套代码工程审稿人 | PASS | pytest 417 passed；68/68 Lab exit 0；数据审计 4/4；依赖锁仅直接依赖 | `roles/T9.md` |
| T10 教学代码审稿人 | PASS | 最小可运行 + 断言，书↔码一致；少数 Lab 可再精简 | `roles/T10.md` |
| T11 数据 / 安全 / 合规审稿人 | PASS | 公开数据/本地沙盒，未见密钥或真实隐私；安全提示可再显眼 | `roles/T11.md` |
| T12 图表与无障碍审稿人 | CONDITIONAL | SVG 清晰、图注基本自明；部分图依赖颜色，alt text 偏弱（已披露限制） | `roles/T12.md` |
| T13 排版与出版技术专家 | PASS（模拟） | zip 178 成员/包内 176 条校验全 OK/同名冲突 0；verify_release exit 0；PDF 73 overfull 为已知限制 | `roles/T13.md` |
| T14 教师 / 授课者视角 | CONDITIONAL | 教师用书可用；模拟试讲边界已保留，45/90 分钟切分与练习册映射可增强 | `roles/T14.md` |
| T15 版权与出版合规专家 | PASS（模拟） | 7 载体单一声明 CLEAN；reader scan 9 文件 CLEAN；旧过程数据与口号 0 命中；AI 披露边界保留 | `roles/T15.md` |
| T16 元审稿人 | PASS（模拟） | 8 条问题全部关闭（3 blocking / 3 major / 2 minor）；彩排与发布证据链闭环 | `roles/T16.md` |
| T17 外部实践侦察官 | CONDITIONAL | 4 类检索、8 条来源；from-scratch/CPU-only 定位清楚；真实外部验证=0 | `roles/T17.md` |

## 二、元审稿整合

- 去重后问题数：8（blocking 3 / major 3 / minor 2）；全部 `verified` 关闭，无未关闭 blocking/major。
- 主要分歧：无；全部 blocking/major 已由第二角色按锚点复定并一致，`disagreement` 留空。
- 门决策：PASS（模拟）——`gate_runner.py` 阶段 9 全条件通过（以 `outputs/gate_decision_stage9.md` 为准）。
- 决策理由：TB-9-001/005/006 三条 blocking 与 TB-9-002/003/004 三条 major 全部完成整改并 verified；复核新发现的 `PACKAGE_MAP.md` 工具数漂移（TB-9-007）与声明载体覆盖不足（TB-9-008）已修复关闭。
- 彩排状态口径：`review_manifest.json` 与 `release_manifest.json` 均为 `rehearsal.status=complete`、`rounds=2`、`code_roles_required=true`、`candidate_sha256=a53dced3…`；`rehearsal_feedback_log.csv` 32 行覆盖 T1–T16 两轮，全部 `simulated=true` 且角色标签带「（模拟）」。

| ID | 阶段 | 角色 | 严重度 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|
| TB-9-001 | 9 | T13 | blocking | 发布 zip；verify_release | 3 个不同目录存在 3 份内容不同的同名 `README.md` | 改唯一 basename，同步包内 SHA256SUMS、manifest members/member_sources 与构建源；重建 zip | 重跑 `verify_release.py` exit 0；T13/T16 复核关闭 |
| TB-9-005 | 9 | T15 | blocking | README、EDITION、RELEASE、主书稿、PDF | 无权威「生成与审阅说明」源，旧轮次/席位/合成读者数据与重复口号仍在 | 建 `publication/disclosure_block.md` 权威源，注入 7 个载体且每载体恰好 1 次；清读者层 | 重跑 `check_disclosure_once.py` 0 error 与 `scan_reader_leaks.py` CLEAN；T15/T16 复核关闭 |
| TB-9-006 | 9 | T13 | blocking | release_manifest.json；release_policy.json | 缺 `reader_layer.disclosure_report`；`disclosures.ai_assistance` 为旧版短句 | 在 policy 设置 report 路径，按权威声明更新 `ai_assistance`，重建 manifest | 重跑 `verify_release.py` exit 0；T13/T15 复核关闭 |
| TB-9-002 | 9 | T16 | major | rehearsal_feedback_log.csv；release_rehearsal_report.md | 只覆盖 round 1、旧 50 席 role_id、47 行 polish；缺 T5/T14/T16 与 T13/T15 有效行 | 按 v2.5.2 §4.5 重排两轮反馈/角色，合法 severity、`role_label` 带（模拟） | `gate_runner.py` 的 `release_rehearsal_complete` PASS；T16/T13 复核关闭 |
| TB-9-003 | 9 | T16 | major | round_22 objective_matrix.csv；assessment_blueprint.csv | release_manifest 指 round_22，但 round_22 两个矩阵只有表头；累计证据归属未入发布链 | 把 round_18 的 360 条矩阵与冷读证据归属到发布证据链，manifest/policy 指向新轮 | `release_prerequisites_complete` PASS + 证据路径/轮次可核对；T16/T8 复核关闭 |
| TB-9-004 | 9 | T13 | major | release_manifest.json；release_policy.json | review=round_22/PASS、target_commit=fa3392e、worktree=dirty；旧版证据与资产不一致 | 修复阻断后在洁净 commit 重建正式包；manifest/policy 的 commit、worktree、review、rehearsal 路径全部切到新轮 | 重跑 `verify_release.py` 并人工核对 commit/轮次；T13/T16 复核关闭 |
| TB-9-007 | 9 | T16 | minor | docs/PACKAGE_MAP.md | 新增 3 个工具脚本后工具数仍写 26，全量一致性 drift=1 | 运行 `build_package_map.py` 更新为 29 个工具并复跑 | 全量一致性 `6 generators, drift=0`；T16/T13 复核关闭 |
| TB-9-008 | 9 | T15 | minor | review/round_25/checks/disclosure_check.json | R1 配置仅 5 载体，`book/README.md` 与 `publication/delivery_readme.md` 未纳入检查 | 扩展为 7 载体并重跑单一声明与泄漏扫描 | `check_disclosure_once.py` 7 载体 CLEAN、reader scan 9 文件 CLEAN；T15/T16 复核关闭 |

## 三、累计矩阵与证据归属（TB-9-003）

- `objective_matrix.csv`：360 行，全部 `covered`，SHA-256 `be75347b718535f8b23c52acdbb1f2f55b3256bebcb4e9416ffacda73dff1103`，与 `review/round_18/objective_matrix.csv`、`review/round_24/objective_matrix.csv` 完全一致。
- `assessment_blueprint.csv`：360 行，SHA-256 `dc6f13604312cf438c661fd7fbe15762dcaa0a4836c4d60d788c44d98791bb6a`，与 `review/round_18/assessment_blueprint.csv`、`review/round_24/assessment_blueprint.csv` 完全一致。
- `code_book_map.csv`：68 行全部 `ok`，SHA-256 `67206d5486c6941867209392bb4b8d3b4afc25c3587c5defb118fcf267e6a651`，承接 round_24 隔离工作树实测；`cold_read_report.md` 以当前书稿哈希重做读者层复核。
- 归属口径：上述矩阵由 `review/round_18` 首次产出，经 `round_24` 导入并复核，`round_25` 原样承接并登记在 `review/round_25/` 与 `evidence_log.csv`（EV-9-018）；`release_policy.json` 的 `review.round=round_25` 使 `release_prerequisites_complete` 直接以 round_25 矩阵取证。

## 四、对齐矩阵更新

见 `objective_matrix.csv`。gap 数量：0；360/360 目标 `covered`，360 条均有 `exercise_ref`。测验蓝图见 `assessment_blueprint.csv`（题量 360，覆盖目标 360 / 360；difficulty：warm-up 101 / application 169 / challenge 90；`ai_resistant`：partial 199 / yes 161）。覆盖矩阵见 `coverage_matrix.csv`。

## 五、代码—书映射核验

见 `code_book_map.csv`。ok 68 / stale 0 / failed 0 / missing 0。round_25 复跑：`pytest` 417 passed / 3 warnings；`lint_chapters` 6/6、`lint_frontier` 1550/1550、`lint_specs` 13/13、`audit_readings` 101/101、`audit_depth` PASS、`audit_open_data --no-write` 4/4、`check_repo_consistency.py` 全量 `6 generators, drift=0` PASS；首通 Lab `python3 -m labs.v00.ch01_lowrank` exit 0、`all_passed=True`。

## 六、下一门

- 允许进入：Stage 9 PASS（模拟），允许进入发布门与人工确认；不得把模拟审稿表述为真实外部审稿或正式出版审稿。
- 未关闭项：无 blocking/major；2 条已披露 minor 已知限制（PDF 73 处 overfull 且 `Tagged: no`；部分图表颜色/alt text 偏弱）。
- 下一轮需要的角色：正式出版前由 T12/T13 处理无障碍与版式专项，T14 补强教师用书切分与练习册映射；发布上传前由 T16 复核平台 AI 标识与人工确认。

## 附：本轮指标（口径见 SKILL.md「指标定义」）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360） |
| 示例可运行率（ok / 全部示例） | 100%（68/68，映射状态 ok；首通 Lab exit 0） |
| 冷读通过率 | 模拟冷读 1/1 完成（非真人；首通 Lab exit 0，冷读报告 >8 非空行） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮问题关闭数 | 8（blocking 3、major 3、minor 2；全部 verified） |
| 发布前模拟彩排 | rounds=2，32 条反馈，T1–T16 全覆盖，open blocking/major=0 |