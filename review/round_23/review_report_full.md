# 完整报告 — 大模型教科书 v2.3-E1 电子教学版（v2.3.2 新评审轮）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_23 ｜ 版本：2.3-E1 ｜ 范围：全文
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16, T17（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。
- 生成日期：2026-12-28

## 2. 门决策

**BLOCK**（模拟） — 未关 blocking 1，未关 major 3

| 关口条件 | 结果 | 说明 |
|---|---|---|
| manifest_complete | PASS | OK |
| scout_card_valid | PASS | OK |
| evidence_complete | PASS | OK |
| code_runnable | PASS | ok 68 \| failed 0 \| missing 0 \| stale 0 |
| simulation_boundary_declared | PASS | declared real external count: readers=0, institutions=0 (declared only; not proof of real trial) |
| release_rehearsal_complete | FAIL | rehearsal feedback rows missing/invalid required fields: row 2: role_id=P01, row 2: severity=polish, row 3: role_id=P02, row 3: severity=polish, row 4: role_id=P03, row 4: severity=polish, row 5: role_id=P04, row 5: severity=polish; rehearsal feedback missing round coverage: 2; rehearsal feedback missing required roles: T14, T16, T5 |
| release_evidence_present | PASS | release manifest and 4 stage-9 evidence kinds present: release_manifest.json |
| release_prerequisites_complete | PASS | stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 18 (need >=8)) |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-9-001 | blocking | open | T13 | dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip; review/round_23/outputs/verify_release_round23.json | E1 发布 zip 内 3 个不同目录下存在内容不同的同名 README.md（03_说明与许可/LICENSES/README.md、03_说明与许可/data/README.md、03_说明与许可/data/open/README.md）；在 textbook-review-release v2.3.2 的 verify_release.py 全量 basename 冲突检查下 archive_members FAIL，exit=1。旧版 round_22 verify_release_report 记为 PASS，属于新版规则下新发现的发布技术阻断。 | EV-9-001 | 按包内目录语义给三份 README 改为唯一 basename（如 LICENSES_README.md、data_README.md、data_open_README.md），同步更新 SHA256SUMS.txt、release_manifest.members/member_sources、交付清单与构建源；重建 zip 后重跑 verify_release.py 与发布前模拟彩排。 |
| TB-9-002 | major | open | T16 | review/round_23/rehearsal_feedback_log.csv; review/round_23/release_rehearsal_report.md | release_manifest.rehearsal 声明 rounds=2 且 target=code+book、rehearsal.code_roles_required=true，但反馈日志只覆盖 round 1，role_id 使用 50 席视角代码 P01–P10/R01–R10/U01–U10/S01–S10/I01–I10，severity 使用旧值 polish（47 行），且按 v2.3.2 schema 缺少必需角色 T5、T14、T16 与 T13/T15 之一的有效行；gate_runner.py 的 release_rehearsal_complete FAIL。 | EV-9-002 | 按 v2.3.2 release_manifest_spec §4.5 重排彩排反馈日志：保留 50 席五视角明细的同时，为每轮补 T5/T14/T16/T13 或 T15 以及 T9/T10 的有效行（severity 仅用 blocking/major/minor 等合法值），覆盖 round 1..2；或在 release_policy/manifest 中如实调整 rounds=1 并补齐必需角色；重建报告后重跑 gate_runner 与 verify_release。 |
| TB-9-003 | major | open | T16 | review/round_22/objective_matrix.csv; review/round_22/assessment_blueprint.csv; review/round_23/outputs/gate_runner_round22_baseline.json | round_22 的 objective_matrix.csv 与 assessment_blueprint.csv 只有表头（0 条数据行），新 Skill v2.3.2 对 round_22 运行 gate_runner.py 时 release_prerequisites_complete FAIL（stage4.coverage FAIL 无目标行 / stage4.blueprint_coverage FAIL 无 objective_id），直接判 BLOCK。本轮 round_23 已按累计证据规则导入 round_18 的历史 360 条矩阵并通过 coverage/blueprint，但发布 manifest/policy 仍指向 round_22，证据链尚未闭环。 | EV-9-003 | 确认 cumulative 证据归属：将 round_18 的 360 条 objective_matrix/assessment_blueprint 作为正式历史阶段 4 证据写入 round_23/或补齐 round_22 并在发布 manifest/policy 中更新 review.round 指向；重新跑 gate_runner 确认 release_prerequisites_complete PASS。 |
| TB-9-004 | major | open | T16 | review/round_23/release_manifest.json review/source; review/round_23/release_policy.json source/worktree/review | 发布 manifest/policy 的版本对应仍停留在旧轮：review.round=round_22、decision=PASS、report=review/round_22/review_report_full.md；source.target_commit=fa3392e 且 policy worktree=dirty。当前仓库 HEAD=825e7ea 已提交彩排修复，包内 EDITION/README 与 825e7ea 工作树逐字节一致，说明发布 manifest 的 commit 与旧 PASS 结论不能代表 v2.3.2 新评审结论。 | EV-9-004 | 修复 TB-9-001/TB-9-002 后重建发布包，将 release_manifest/policy 的 source.target_commit 更新为洁净的新 commit，review.round/decision/report 与 rehearsal 路径切换到新轮（或更新后的 round_22）；重新运行 verify_release.py 与 gate_runner.py，并同步 Release 文档中的轮次/哈希。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-001 | TB-9-001 | release_consistency | review/round_23/outputs/verify_release_round23.json | verify_release.py exit=1; errors: archive[...zip]: same basename 'README.md' has conflicting contents across members; 3 README hashes daaa361d.../57ddd47a.../8f8e01cd...; checks: archive_members FAIL, rehearsal FAIL, other 8 checks PASS. | T16（模拟） |
| EV-9-002 | TB-9-002 | release_rehearsal | review/round_23/rehearsal_feedback_log.csv; review/round_23/outputs/verify_release_round23.json | 53 行反馈；rounds={1}，声明 rounds=2；role_id 为 P01..I10 + T13/T15/T16；severity=polish 47 行；缺 T5/T14/T16 有效行与 T13/T15 有效行；verify_release 报 row 2 role_id=P01, severity=polish 等字段不合法。 | T13（模拟） |
| EV-9-003 | TB-9-003 | release_rehearsal | review/round_22/objective_matrix.csv; review/round_22/assessment_blueprint.csv; review/round_23/outputs/gate_runner_round22_baseline.json | round_22 两份 CSV 仅表头 0 行；gate_runner round_22 decision=BLOCK, failed=[release_rehearsal_complete, release_prerequisites_complete]；round_23 导入 round_18 360 条矩阵后 coverage=100%、blueprint=360/360。 | T8（模拟） |
| EV-9-004 | TB-9-004 | release_consistency | review/round_23/release_manifest.json; review/round_23/release_policy.json; review/round_23/outputs/cold_read_commands.txt | manifest.review.round=round_22 decision=PASS report=round_22; source.target_commit=fa3392e; policy worktree=dirty; package docs cmp=SAME with current HEAD 825e7ea docs/EDITION and README. | T16（模拟） |
| EV-9-005 |  | reader_layer_cleanup | review/round_23/reader_scan_report.md | scan_reader_leaks.py: 7 targets scanned, 0 skipped, 0 errors, 0 warnings; CLEAN; PDF target included. | T16（模拟） |
| EV-9-006 |  | simulation_boundary | review/round_23/review_manifest.json real_external_count; docs/RELEASE_v2.3-E1.md | review_manifest: simulated=true, real_external_count={readers:0, institutions:0}; release docs retain 非正式出版/模拟审稿/模拟法务/真实外部验证 0 declarations. | T15（模拟） |
| EV-9-007 | TB-9-002 | release_rehearsal | review/round_23/release_rehearsal_report.md | report says rounds=2, 50席五视角+3技术签核=53条，candidate_sha256=a8a4ebff...；但报告只记录 R1/R2 候选修复，反馈日志仅 round=1，与报告 rounds=2 不一致。 | T13（模拟） |
| EV-9-008 |  | release_consistency | review/round_23/outputs/cold_read_commands.txt | cold read checks: lab01 exit 0 all_passed=True; zip 175 files; sha256sum -c 173/173 OK; 147 svg refs / 76 unique / 0 missing; pdf 1505 pages 20320395 bytes hash 65d45a9b...; zip hash a8a4ebff... | T16（模拟） |

## 5. 未决问题与分歧

- TB-9-001 [blocking] E1 发布 zip 内 3 个不同目录下存在内容不同的同名 README.md（03_说明与许可/LICENSES/README.md、03_说明与许可/data/README.md、03_说明与许可/data/open/README.md）；在 textbook-review-release v2.3.2 的 verify_release.py 全量 basename 冲突检查下 archive_members FAIL，exit=1。旧版 round_22 verify_release_report 记为 PASS，属于新版规则下新发现的发布技术阻断。（分歧：no）
- TB-9-002 [major] release_manifest.rehearsal 声明 rounds=2 且 target=code+book、rehearsal.code_roles_required=true，但反馈日志只覆盖 round 1，role_id 使用 50 席视角代码 P01–P10/R01–R10/U01–U10/S01–S10/I01–I10，severity 使用旧值 polish（47 行），且按 v2.3.2 schema 缺少必需角色 T5、T14、T16 与 T13/T15 之一的有效行；gate_runner.py 的 release_rehearsal_complete FAIL。（分歧：no）
- TB-9-003 [major] round_22 的 objective_matrix.csv 与 assessment_blueprint.csv 只有表头（0 条数据行），新 Skill v2.3.2 对 round_22 运行 gate_runner.py 时 release_prerequisites_complete FAIL（stage4.coverage FAIL 无目标行 / stage4.blueprint_coverage FAIL 无 objective_id），直接判 BLOCK。本轮 round_23 已按累计证据规则导入 round_18 的历史 360 条矩阵并通过 coverage/blueprint，但发布 manifest/policy 仍指向 round_22，证据链尚未闭环。（分歧：no）
- TB-9-004 [major] 发布 manifest/policy 的版本对应仍停留在旧轮：review.round=round_22、decision=PASS、report=review/round_22/review_report_full.md；source.target_commit=fa3392e 且 policy worktree=dirty。当前仓库 HEAD=825e7ea 已提交彩排修复，包内 EDITION/README 与 825e7ea 工作树逐字节一致，说明发布 manifest 的 commit 与旧 PASS 结论不能代表 v2.3.2 新评审结论。（分歧：no）

## 6. 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 模拟/真实边界

模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）

## 8. 发布一致性

公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据

## 9. 下一步

- 不得进入下一阶段：先处理未关 blocking、补齐 blocking/major 的 evidence_id，再重跑 `gate_runner.py`。
