# Textbook Review Round — 大模型教科书 v2.3-E1 电子教学版（v2.5.2 全书通审）

- 日期：2026-12-28
- 教材类型：self-study（自学指南）
- 类型专属必查项：首个成功承诺实测 1.42 秒、退出码 0（书内首通 Lab）；前置诊断、排错指南与学完自查清单见各卷导引、章末验收、附录及教师用书；模拟冷读报告见 `cold_read_report.md`。
- 阶段门：Stage 9 — 发布与维护（public_release 公开电子教学版）
- 配置：full（T1–T17，全部为同一模型模拟角色）
- 模式声明：模拟审稿 17 位（非独立证据，非真人审稿）；真实外部读者=0、真实外部机构=0。
- 审稿范围：全文：67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产
- 外部实践卡：已启用并填写 `scout_card.md`（8 条公开来源，4 类检索；外部实践侦察为模拟，不等同真实外部验证）
- 书稿路径与版本哈希：
  - `/home/user/Doubao/chats/38461897580526082/llm-textbook/book/大模型教科书_v2.3_全本阅读版.md` — `d2dc80e654df225e7ede57c176b883acd0f699df568140e5eff24bb94a00901c`
  - 代码仓：`/home/user/Doubao/chats/38461897580526082/llm-textbook` @ `825e7ea`（`review/round_24` 新增；未改教材源文件）
- 利益冲突声明：无；17 位角色均为同一模型模拟，不是独立真人审稿；未使用子 agent。

## 一、独立审稿意见

17 份完整意见见 `roles/T1.md`–`roles/T17.md`（角色隔离；T5 仅读书稿；T17 先出 `scout_card.md`）。汇总如下：

| 角色 | 判断 | 关注点摘要 | 文件 |
|---|---|---|---|
| T1 学科资深作者 | CONDITIONAL | 概念/公式抽样未见阻断错误；主张明确适用边界与反例，补充再版时效维护 | `roles/T1.md` |
| T2 学科反方 / 纠错人 | CONDITIONAL | 配比、显存账本、评测代理指标需写明失效条件 | `roles/T2.md` |
| T3 教学设计师 | CONDITIONAL | 360/360 目标对齐；534 学时偏长，缺最短路径与项目先修清单 | `roles/T3.md` |
| T4 学习科学专家 | CONDITIONAL | 示例先于抽象；部分理论章概念负荷高，缺间隔复习与错因反馈 | `roles/T4.md` |
| T5 冷读者 | CONDITIONAL | 首通 Lab 可运行；书稿内 `is_simulated=true`、合成读者分数干扰阅读 | `roles/T5.md` |
| T6 中文技术编辑 | CONDITIONAL | 长句/被动欧化、读者页内部流程词、缩写首现需统一 | `roles/T6.md` |
| T7 术语与一致性编辑 | PASS | 术语表/符号表抽样一致；已修正 `perplexity` 拼写；少数中英混用 | `roles/T7.md` |
| T8 习题与测评专家 | PASS | 360/360 目标有测评项，难度分层完整；抗 AI 代答判据待补 | `roles/T8.md` |
| T9 配套代码工程审稿人 | PASS | pytest 417 passed；68/68 Lab exit 0；数据审计 4/4；依赖锁仅直接依赖 | `roles/T9.md` |
| T10 教学代码审稿人 | PASS | 最小可运行 + 断言，书↔码一致；少数 Lab 可再精简 | `roles/T10.md` |
| T11 数据 / 安全 / 合规审稿人 | PASS | 公开数据/本地沙盒，未见密钥或真实隐私；安全提示可再显眼 | `roles/T11.md` |
| T12 图表与无障碍审稿人 | CONDITIONAL | SVG 清晰、图注基本自明；部分图依赖颜色，alt text 偏弱 | `roles/T12.md` |
| T13 排版与出版技术专家 | BLOCK | zip 同名 README 冲突；缺 `disclosure_report`；manifest 仍指旧轮 | `roles/T13.md` |
| T14 教师 / 授课者视角 | CONDITIONAL | 教师用书可用；模拟试讲数据混入、45/90 分钟切分与练习册映射不足 | `roles/T14.md` |
| T15 版权与出版合规专家 | BLOCK | 公开读者层未落地 v2.5.2 单一声明；旧过程数据与口号仍在，40 error | `roles/T15.md` |
| T16 元审稿人 | BLOCK | 3 blocking + 3 major；彩排与发布证据链未闭环 | `roles/T16.md` |
| T17 外部实践侦察官 | CONDITIONAL | 4 类检索、8 条来源；from-scratch/CPU-only 定位清楚；真实外部验证=0 | `roles/T17.md` |

## 二、元审稿整合

- 去重后问题数：6（blocking 3 / major 3 / minor 0 / polish 0）
- 主要分歧：无；全部 blocking/major 已由第二角色按锚点复定并一致，`disagreement` 留空。
- 门决策：BLOCK
- 决策理由：3 条 blocking 未关闭（发布 zip 同名 README 冲突；公开读者层单一声明/过程数据未清理；release manifest/policy 缺 `disclosure_report` 且 `ai_assistance` 为旧短句）；另有 3 条 major（彩排 schema 不成立、累计矩阵归属未入发布证据链、发布证据仍指旧轮/旧 commit）。`gate_runner.py` 预检另显示 `release_rehearsal_complete` 与 `release_evidence_present` 两项关口 FAIL；`release_prerequisites_complete` PASS。
- 彩排状态口径：本轮 `review_manifest.json` 将 `rehearsal.status` 标为 `pending`（现有彩排反馈不满足 v2.5.2 schema）；`release_manifest.json` 为发布包原样副本，仍保留其 `status=complete` 声明，用于固定发布证据，二者差异正是 TB-9-002 的审计对象。

| ID | 阶段 | 角色 | 严重度 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|
| TB-9-001 | 9 | T13 | blocking | 发布 zip；verify_release_baseline.json | 3 个不同目录存在 3 份内容不同的同名 `README.md`；`archive_members` FAIL | 改唯一 basename，同步包内 SHA256SUMS、manifest members/member_sources 与构建源；重建 zip | 重跑 `verify_release.py` exit 0；T13/T16 复核关闭 |
| TB-9-005 | 9 | T15 | blocking | README、EDITION、RELEASE、主书稿、PDF | 无权威「生成与审阅说明」源，各载体完整声明 0 次；旧轮次/席位/合成读者数据与重复口号仍在；`check_disclosure_once.py` 40 error | 建 `publication/disclosure_block.md` 权威声明源，构建注入每个读者载体恰好 1 次；旧过程数据移入 `review/legal`；保留非正式出版/模拟/许可边界 | 重跑 `scan_reader_leaks.py` 与 `check_disclosure_once.py` 0 error；T15/T16 复核关闭 |
| TB-9-006 | 9 | T13 | blocking | release_manifest.json；release_policy.json；verify_release_baseline.json | 缺 `reader_layer.disclosure_report`；`disclosures.ai_assistance` 为旧版短句；`disclosure_check missing field` | 在 policy 设置 `reader_layer.disclosure_report`，按权威「生成与审阅说明」更新 `ai_assistance`，重建 manifest | 重跑 `verify_release.py` exit 0；T13/T15 复核关闭 |
| TB-9-002 | 9 | T16 | major | rehearsal_feedback_log.csv；release_rehearsal_report.md | 只覆盖 round 1，旧 50 席 role_id、47 行 polish；缺 T5/T14/T16 与 T13/T15 有效行，彩排报告口径不一致 | 按 v2.5.2 §4.5 重排每轮反馈/角色，合法 severity、`role_label` 带（模拟）；重建彩排报告 | 重跑 `gate_runner.py` 的 `release_rehearsal_complete` PASS；T16/T13 复核关闭 |
| TB-9-003 | 9 | T16 | major | round_22 objective_matrix.csv；assessment_blueprint.csv；release_manifest.json | release_manifest 仍指 round_22，但 round_22 两个矩阵只有表头；round_24 导入 round_18 的 360 条证据通过前置门，累计证据归属未入发布链 | 把 360 条矩阵与冷读证据正式归属到发布证据链（或在 round_22 补齐），让 manifest/policy 的 review 指向该证据 | `release_prerequisites_complete` PASS + 证据路径/轮次可核对；T16/T8 复核关闭 |
| TB-9-004 | 9 | T13 | major | release_manifest.json；release_policy.json | review=round_22/PASS、target_commit=fa3392e、worktree=dirty；当前 HEAD=825e7ea | 修复阻断后在洁净 commit 重建正式包；manifest/policy 的 commit、worktree、review、rehearsal 路径全部切到新轮 | 重跑 `verify_release.py` 并人工核对 commit/轮次；T13/T16 复核关闭 |

## 三、分歧与未决问题

- 争点：无（双人复定一致，无 `disagreement`）。
- 未决问题：真实外部读者/机构仍为 0（仅声明）；v2.5.2 彩排 schema 与单一声明尚未落地；`release_manifest`/`release_policy` 与本轮资产不对应；累计 360 条矩阵归属待写入发布证据链。均在 `issue_log.csv`，未关闭前不得进入发布。
- 证据缺口：真实用户试读、真实课堂试讲、真实机构审读均未执行；外部实践卡只作课程结构参照，不作本教材学习效果证据。

## 四、对齐矩阵更新

见 `objective_matrix.csv`。gap 数量：0；360/360 目标 `covered`，360 条均有 `exercise_ref`。测验蓝图见 `assessment_blueprint.csv`（题量 360，覆盖目标 360 / 360；difficulty：warm-up 101 / application 169 / challenge 90；`ai_resistant`：partial 199 / yes 161）。累计矩阵血缘来自 `review/round_18/` 并已在 round_24 复核。

## 五、代码—书映射核验

见 `code_book_map.csv`。ok 68 / stale 0 / failed 0 / missing 0。隔离工作树 `/tmp/llm-textbook-round24-tests` 实测：`pytest` 417 passed/3 warnings；68 个章节 Lab 逐条复跑 68/68 exit 0，累计 456.1 秒，最长 46.7 秒（`labs/v02/ch08_longctx.py`）；`lint_chapters` 6/6、`lint_frontier` 1550/1550、`lint_specs` 13/13、`audit_readings` 101/101、`audit_depth` PASS、`audit_open_data` 4/4、`check_repo_consistency` OK。

## 六、下一门

- 允许进入：Stage 9 未通过（BLOCK），不允许进入发布；必须修复 3 条 blocking 与全部发布一致性失败后重跑 Stage 9。
- 未关闭项：TB-9-001、TB-9-002、TB-9-003、TB-9-004、TB-9-005、TB-9-006。
- 下一轮需要的角色：T13/T15/T16 主复验，T5/T9/T10/T14 参与发布前彩排复验，T8 复核累计蓝图归属，T17 更新外部实践卡时间戳。

## 附：本轮指标（口径见 SKILL.md「指标定义」）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360） |
| 示例可运行率（ok / 全部示例） | 100%（68/68，逐条 run_cmd exit 0） |
| 冷读通过率 | 模拟冷读 1/1 完成（非真人；首通 Lab exit 0，冷读报告 36 非空行） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮新增开放 issue 数 | 6（blocking 3、major 3） |