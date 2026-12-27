# 一页摘要 — 大模型教科书 v2.3-E1 电子教学版（round_24 大修复核）（Stage 9 门）

> **模拟审稿 · 非正式审稿结论** — 本页由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

- 轮次：round_25 ｜ 配置：full ｜ 教材类型：self-study
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据
- 生成日期：2026-12-28
- **门决策（模拟）：PASS**

## 问题计数

- 问题总数：8（blocking 3 / major 3 / minor 2 / polish 0 / question 0）
- 未关闭：blocking 0 / major 0 / minor 0 / polish 0 / question 0
- 证据条数：25

## Top 5 阻断 / 重点问题

| ID | 严重度 | 状态 | 位置 | 问题 | 证据 |
|---|---|---|---|---|---|
| TB-9-001 | blocking | verified | dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip；review/round_24/outputs/verify_release_baseline.json | E1 发布 zip 内 3 个不同目录存在 3 份内容不同的同名 README.md（03_说明与许可/LICENSES/README.md、03_说明与许可/data/README.md、03_说明与许可/data/open/README.md）；v2.5.2 verify_release.py 全量 basename 冲突检查 archive_members FAIL，exit=1。 | EV-9-001 |
| TB-9-005 | blocking | verified | README.md:13,23,92-97,110；docs/EDITION_E1_20261227.md:6,31-34,48；book/大模型教科书_v2.3_全本阅读版.md:194,223,234；dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf；docs/RELEASE_v2.3-E1.md:4,16,27-39 | 公开读者层未按 v2.5.2 单一声明制度落地：仓库无 publication/disclosure_block.md，README/EDITION/主书稿/PDF 无权威「生成与审阅说明」全文（各载体完整声明 0 次），RELEASE 也无可核验指针链接；旧过程数据与口号仍在（22 轮模拟审稿、4 轮模拟法务、1000 名合成读者、50 席五视角、is_simulated=true、8 角色 32 席等），check_disclosure_once.py 5 载体 40 error。 | EV-9-005 |
| TB-9-006 | blocking | verified | review/round_24/release_manifest.json reader_layer/disclosures；review/round_24/release_policy.json reader_layer/disclosures；review/round_24/outputs/verify_release_baseline.json | release_manifest/policy 缺少 v2.5.2 必填的 reader_layer.disclosure_report，disclosures.ai_assistance 仍为旧版短句（与权威「生成与审阅说明」的归一化摘要不一致）；verify_release.py 报 reader_layer.disclosure_report must be set、disclosure_check missing field。 | EV-9-006 |
| TB-9-002 | major | verified | review/round_24/rehearsal_feedback_log.csv；review/round_24/release_rehearsal_report.md；review/round_24/outputs/verify_release_baseline.json | release_manifest 声明 rehearsal rounds=2、status=complete；本轮 review_manifest 的 target=code+book 且 rehearsal.code_roles_required=true。但 feedback log 只覆盖 round 1，role_id 为旧 50 席代码 P01–P10/R01–R10/U01–U10/S01–S10/I01–I10，severity 含 47 行 polish；按 v2.5.2 schema 缺 T5/T14/T16 与 T13/T15 有效行，release_rehearsal_complete FAIL。 | EV-9-002 |
| TB-9-003 | major | verified | review/round_22/objective_matrix.csv；review/round_22/assessment_blueprint.csv；review/round_24/release_manifest.json review.round | release_manifest.review.round 仍指向 round_22，但 round_22 的 objective_matrix.csv 与 assessment_blueprint.csv 只有表头（0 条数据行）；若以 round_22 为证据链，v2.5.2 release_prerequisites_complete 将因 coverage/blueprint 为空 FAIL。round_24 已导入 round_18 的 360 条矩阵并通过覆盖，但累计证据归属尚未写入发布证据链。 | EV-9-003 |

## 关口条件（gate_runner.py）

- PASS — `manifest_complete`: OK
- PASS — `scout_card_valid`: OK
- PASS — `evidence_complete`: OK
- PASS — `code_runnable`: ok 68 | failed 0 | missing 0 | stale 0
- PASS — `simulation_boundary_declared`: declared real external count: readers=0, institutions=0 (declared only; not proof of real trial)
- PASS — `release_rehearsal_complete`: rehearsal complete: rounds=2, candidate=a53dced33a96…, simulated rows=32, roles=T1,T10,T11,T12,T13,T14,T15,T16,T2,T3,T4,T5,T6,T7,T8,T9, code_roles_required=True, open blocking=0, major=0
- PASS — `release_evidence_present`: release manifest and 4 stage-9 evidence kinds present: release_manifest.json (reader scan + disclosure report recorded)
- PASS — `release_prerequisites_complete`: stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 36 (need >=8))

## 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。