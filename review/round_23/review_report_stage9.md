# 一页摘要 — 大模型教科书 v2.3-E1 电子教学版（v2.3.2 新评审轮）（Stage 9 门）

> **模拟审稿 · 非正式审稿结论** — 本页由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

- 轮次：round_23 ｜ 配置：full ｜ 教材类型：self-study
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据
- 生成日期：2026-12-28
- **门决策（模拟）：BLOCK**

## 问题计数

- 问题总数：4（blocking 1 / major 3 / minor 0 / polish 0 / question 0）
- 未关闭：blocking 1 / major 3 / minor 0 / polish 0 / question 0
- 证据条数：8

## Top 5 阻断 / 重点问题

| ID | 严重度 | 状态 | 位置 | 问题 | 证据 |
|---|---|---|---|---|---|
| TB-9-001 | blocking | open | dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip; review/round_23/outputs/verify_release_round23.json | E1 发布 zip 内 3 个不同目录下存在内容不同的同名 README.md（03_说明与许可/LICENSES/README.md、03_说明与许可/data/README.md、03_说明与许可/data/open/README.md）；在 textbook-review-release v2.3.2 的 verify_release.py 全量 basename 冲突检查下 archive_members FAIL，exit=1。旧版 round_22 verify_release_report 记为 PASS，属于新版规则下新发现的发布技术阻断。 | EV-9-001 |
| TB-9-002 | major | open | review/round_23/rehearsal_feedback_log.csv; review/round_23/release_rehearsal_report.md | release_manifest.rehearsal 声明 rounds=2 且 target=code+book、rehearsal.code_roles_required=true，但反馈日志只覆盖 round 1，role_id 使用 50 席视角代码 P01–P10/R01–R10/U01–U10/S01–S10/I01–I10，severity 使用旧值 polish（47 行），且按 v2.3.2 schema 缺少必需角色 T5、T14、T16 与 T13/T15 之一的有效行；gate_runner.py 的 release_rehearsal_complete FAIL。 | EV-9-002 |
| TB-9-003 | major | open | review/round_22/objective_matrix.csv; review/round_22/assessment_blueprint.csv; review/round_23/outputs/gate_runner_round22_baseline.json | round_22 的 objective_matrix.csv 与 assessment_blueprint.csv 只有表头（0 条数据行），新 Skill v2.3.2 对 round_22 运行 gate_runner.py 时 release_prerequisites_complete FAIL（stage4.coverage FAIL 无目标行 / stage4.blueprint_coverage FAIL 无 objective_id），直接判 BLOCK。本轮 round_23 已按累计证据规则导入 round_18 的历史 360 条矩阵并通过 coverage/blueprint，但发布 manifest/policy 仍指向 round_22，证据链尚未闭环。 | EV-9-003 |
| TB-9-004 | major | open | review/round_23/release_manifest.json review/source; review/round_23/release_policy.json source/worktree/review | 发布 manifest/policy 的版本对应仍停留在旧轮：review.round=round_22、decision=PASS、report=review/round_22/review_report_full.md；source.target_commit=fa3392e 且 policy worktree=dirty。当前仓库 HEAD=825e7ea 已提交彩排修复，包内 EDITION/README 与 825e7ea 工作树逐字节一致，说明发布 manifest 的 commit 与旧 PASS 结论不能代表 v2.3.2 新评审结论。 | EV-9-004 |

## 关口条件（gate_runner.py）

- PASS — `manifest_complete`: OK
- PASS — `scout_card_valid`: OK
- PASS — `evidence_complete`: OK
- PASS — `code_runnable`: ok 68 | failed 0 | missing 0 | stale 0
- PASS — `simulation_boundary_declared`: declared real external count: readers=0, institutions=0 (declared only; not proof of real trial)
- FAIL — `release_rehearsal_complete`: rehearsal feedback rows missing/invalid required fields: row 2: role_id=P01, row 2: severity=polish, row 3: role_id=P02, row 3: severity=polish, row 4: role_id=P03, row 4: severity=polish, row 5: role_id=P04, row 5: severity=polish; rehearsal feedback missing round coverage: 2; rehearsal feedback missing required roles: T14, T16, T5
- PASS — `release_evidence_present`: release manifest and 4 stage-9 evidence kinds present: release_manifest.json
- PASS — `release_prerequisites_complete`: stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 18 (need >=8))

## 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 下一步

- 不得进入下一阶段：先处理未关 blocking、补齐 blocking/major 的 evidence_id，再重跑 `gate_runner.py`。