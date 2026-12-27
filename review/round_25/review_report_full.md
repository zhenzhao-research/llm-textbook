# 完整报告 — 大模型教科书 v2.3-E1 电子教学版（round_24 大修复核）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_25 ｜ 版本：2.3-E1 ｜ 范围：全文：67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16, T17（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。
- 生成日期：2026-12-28

## 2. 门决策

**PASS**（模拟） — 未关 blocking 0，未关 major 0

| 关口条件 | 结果 | 说明 |
|---|---|---|
| manifest_complete | PASS | OK |
| scout_card_valid | PASS | OK |
| evidence_complete | PASS | OK |
| code_runnable | PASS | ok 68 \| failed 0 \| missing 0 \| stale 0 |
| simulation_boundary_declared | PASS | declared real external count: readers=0, institutions=0 (declared only; not proof of real trial) |
| release_rehearsal_complete | PASS | rehearsal complete: rounds=2, candidate=a53dced33a96…, simulated rows=32, roles=T1,T10,T11,T12,T13,T14,T15,T16,T2,T3,T4,T5,T6,T7,T8,T9, code_roles_required=True, open blocking=0, major=0 |
| release_evidence_present | PASS | release manifest and 4 stage-9 evidence kinds present: release_manifest.json (reader scan + disclosure report recorded) |
| release_prerequisites_complete | PASS | stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 36 (need >=8)) |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-9-001 | blocking | verified | T13 | dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip；review/round_24/outputs/verify_release_baseline.json | E1 发布 zip 内 3 个不同目录存在 3 份内容不同的同名 README.md（03_说明与许可/LICENSES/README.md、03_说明与许可/data/README.md、03_说明与许可/data/open/README.md）；v2.5.2 verify_release.py 全量 basename 冲突检查 archive_members FAIL，exit=1。 | EV-9-001 | 为三份 README 改为唯一 basename（如 LICENSES_README.md、data_README.md、data_open_README.md），同步包内 SHA256SUMS.txt、release_manifest.members/member_sources、交付清单与构建源；重建 zip 后重跑 verify_release.py 与发布前模拟彩排。 |
| TB-9-005 | blocking | verified | T15 | README.md:13,23,92-97,110；docs/EDITION_E1_20261227.md:6,31-34,48；book/大模型教科书_v2.3_全本阅读版.md:194,223,234；dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf；docs/RELEASE_v2.3-E1.md:4,16,27-39 | 公开读者层未按 v2.5.2 单一声明制度落地：仓库无 publication/disclosure_block.md，README/EDITION/主书稿/PDF 无权威「生成与审阅说明」全文（各载体完整声明 0 次），RELEASE 也无可核验指针链接；旧过程数据与口号仍在（22 轮模拟审稿、4 轮模拟法务、1000 名合成读者、50 席五视角、is_simulated=true、8 角色 32 席等），check_disclosure_once.py 5 载体 40 error。 | EV-9-005 | 按 disclosure_and_trace_cleanup.md 建立唯一权威声明源（如 publication/disclosure_block.md，文本用 v2.5.2 权威「生成与审阅说明」），由构建链注入 README、EDITION、主书稿 Markdown 与 PDF 且每载体恰好 1 次；README/EDITION/主书稿/PDF 旧过程数据与重复口号移出读者层归档 review/legal，RELEASE 指向实际可核验声明/披露文档；保留 AI_GENERATION_DISCLOSURE.md 与非正式出版/模拟审稿/真实外部 0 边界；重建 PDF/全本/zip 后重跑 scan_reader_leaks.py、check_disclosure_once.py（0 error）与 verify_release.py。 |
| TB-9-006 | blocking | verified | T13 | review/round_24/release_manifest.json reader_layer/disclosures；review/round_24/release_policy.json reader_layer/disclosures；review/round_24/outputs/verify_release_baseline.json | release_manifest/policy 缺少 v2.5.2 必填的 reader_layer.disclosure_report，disclosures.ai_assistance 仍为旧版短句（与权威「生成与审阅说明」的归一化摘要不一致）；verify_release.py 报 reader_layer.disclosure_report must be set、disclosure_check missing field。 | EV-9-006 | 修复 TB-9-005 并生成 CLEAN 的 disclosure_check 报告后，在 release_policy.json 设置 reader_layer.disclosure_report=outputs/disclosure_check.md（或 round 内可校验路径），把 disclosures.ai_assistance 更新为权威「生成与审阅说明」全文（与报告 notice_sha256/声明摘要一致），用 build_release_manifest.py 重新生成 manifest 并重跑 verify_release.py。 |
| TB-9-002 | major | verified | T16 | review/round_24/rehearsal_feedback_log.csv；review/round_24/release_rehearsal_report.md；review/round_24/outputs/verify_release_baseline.json | release_manifest 声明 rehearsal rounds=2、status=complete；本轮 review_manifest 的 target=code+book 且 rehearsal.code_roles_required=true。但 feedback log 只覆盖 round 1，role_id 为旧 50 席代码 P01–P10/R01–R10/U01–U10/S01–S10/I01–I10，severity 含 47 行 polish；按 v2.5.2 schema 缺 T5/T14/T16 与 T13/T15 有效行，release_rehearsal_complete FAIL。 | EV-9-002 | 按 v2.5.2 release_manifest_spec §4.5 重排彩排反馈日志：保留必要明细并为每轮补 T5/T14/T16、T13 或 T15、T9/T10 的有效行（合法 severity、role_label 带（模拟）），覆盖 round 1..2；重建彩排报告后重跑 gate_runner 与 verify_release。 |
| TB-9-003 | major | verified | T16 | review/round_22/objective_matrix.csv；review/round_22/assessment_blueprint.csv；review/round_24/release_manifest.json review.round | release_manifest.review.round 仍指向 round_22，但 round_22 的 objective_matrix.csv 与 assessment_blueprint.csv 只有表头（0 条数据行）；若以 round_22 为证据链，v2.5.2 release_prerequisites_complete 将因 coverage/blueprint 为空 FAIL。round_24 已导入 round_18 的 360 条矩阵并通过覆盖，但累计证据归属尚未写入发布证据链。 | EV-9-003 | 确认累计证据归属：把 360 条 objective_matrix/assessment_blueprint 与 cold_read 作为正式历史阶段 4/8 证据写入发布证据链（或在 round_22 补齐），并让 release_manifest/policy 的 review 指向该证据；重跑 gate_runner 验证 release_prerequisites_complete PASS。 |
| TB-9-004 | major | verified | T13 | review/round_24/release_manifest.json；review/round_24/release_policy.json；当前 HEAD 825e7ea | release_manifest/policy 的版本对应停留在旧轮：review.round=round_22、decision=PASS、report=review/round_22/review_report_full.md；source.target_commit=fa3392e 且 policy worktree=dirty；当前仓库 HEAD=825e7ea（提交“fix: 修复 E1 发布包图片与许可附件并补充发布前彩排记录”）。 | EV-9-004 | 修复其他阻断后，在洁净新 commit 上重建正式发布包，将 release_manifest/policy 的 source.target_commit、worktree、review.round/decision/report 与 rehearsal 路径切换到新轮/新结论；同步 README/EDITION/RELEASE 的轮次与哈希，重跑 verify_release.py 与 gate_runner.py。 |
| TB-9-007 | minor | verified | T16 | docs/PACKAGE_MAP.md | 新增 3 个工具脚本后 docs/PACKAGE_MAP.md 仍写“工具脚本 26 个”，全量 check_repo_consistency.py 报 drift=1。 | EV-9-020 | 运行 tools/build_package_map.py 更新工具数并复跑全量一致性检查。 |
| TB-9-008 | minor | verified | T15 | review/round_25/checks/disclosure_check.json | R1 单一声明检查配置只列 5 个载体，book/README.md 与 publication/delivery_readme.md 也含完整声明但未纳入检查。 | EV-9-021 | 把两个载体纳入单一声明检查配置并重跑。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-001 | TB-9-001 | release_consistency | dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip；review/round_24/outputs/verify_release_baseline.json | verify_release.py 退出码 1：archive[...zip] 同 basename README.md 内容冲突；zip 175 成员，3 份 README 的 SHA-256 前缀为 8f8e01cd/daaa361d/57ddd47a；包内 SHA256SUMS.txt 173 行。 | T16 |
| EV-9-002 | TB-9-002 | release_rehearsal | review/round_24/rehearsal_feedback_log.csv；review/round_24/outputs/verify_release_baseline.json | 反馈日志 53 行；round 仅覆盖 {1} 而声明 rounds=2；role_id 为 P01–P10/R01–R10/U01–U10/S01–S10/I01–I10+T13/T15/T16；verify_release 报 row 2 role_id=P01、severity=polish 等字段不合法，缺 round 2 与 T5/T14/T16 及 T13/T15 有效行。 | T13 |
| EV-9-003 | TB-9-003 | release_consistency | review/round_22/objective_matrix.csv；review/round_22/assessment_blueprint.csv；review/round_24/outputs/gate_runner_baseline.json | round_22 两份 CSV 仅表头 0 行；round_24 导入 round_18 的 360 条矩阵后 coverage 100%、blueprint 360/360、cold_read_filled PASS；release_manifest.review.round 仍为 round_22，证据链未闭环。 | T8 |
| EV-9-004 | TB-9-004 | release_consistency | review/round_24/release_manifest.json；review/round_24/release_policy.json | manifest review=round_22/PASS/report=round_22；source.target_commit=fa3392e；policy worktree=dirty；当前仓库 HEAD=825e7ea；verify_release 输出 review=round=round_22 decision=PASS。 | T16 |
| EV-9-005 | TB-9-005 | reader_layer_cleanup | review/round_24/outputs/disclosure_check.md；review/round_24/checks/disclosure_check.json | check_disclosure_once.py 退出码 1：5 个载体，完整声明 0 次；error 40（simulated_process_claims 27、repeated_slogan 7）；README/EDITION/主书稿/PDF/RELEASE 全部 FAIL；仓库无 publication/disclosure_block.md。 | T16 |
| EV-9-006 | TB-9-006 | release_consistency | review/round_24/release_manifest.json reader_layer/disclosures；review/round_24/outputs/verify_release_baseline.json | verify_release.py：reader_layer.disclosure_report must be set；checks.disclosure_check ok=false detail=missing field；release_manifest.reader_layer 缺 disclosure_report，disclosures.ai_assistance 为旧版短句。 | T15 |
| EV-9-007 |  | reader_layer_cleanup | review/round_24/outputs/reader_scan.md | scan_reader_leaks.py：7 个载体扫描（含 PDF），跳过 0，error 0，warning 0，结论 CLEAN；该规则集未覆盖 v2.5.2 单一声明/旧过程数据规范（另见 EV-9-005）。 | T16 |
| EV-9-008 |  | simulation_boundary | review/round_24/review_manifest.json real_external_count；README.md:10-15 | review_manifest: simulated=true，real_external_count={readers:0,institutions:0}；README 保留非正式出版/模拟审稿/模拟法务/真实外部 0 声明；所有角色标签带（模拟）。 | T15 |
| EV-9-009 | TB-9-002 | release_rehearsal | review/round_24/release_rehearsal_report.md；review/round_24/rehearsal_feedback_log.csv | 彩排报告声明 rounds=2、50 席五视角+3 技术签核=53 条、candidate_sha256=a8a4ebff…；反馈日志仅出现 round=1，角色与报告口径不一致，且报告未记录包内 README 同名冲突。 | T13 |
| EV-9-010 |  | command_output | review/round_24/outputs/pytest.txt；lint_chapters.txt；lint_frontier.txt；lint_specs.txt；audit_readings.txt；audit_depth.txt；audit_open_data.txt；check_repo_consistency.txt | pytest 417 passed/3 warnings；lint_chapters 6/6；lint_frontier 1550/1550；lint_specs 13/13；audit_readings 101/101；audit_depth PASS；audit_open_data 4/4；check_repo_consistency OK。 | T16 |
| EV-9-011 |  | command_output | review/round_24/outputs/lab_rerun_68.tsv；review/round_24/outputs/pytest.txt | 68 个章节 Lab 在隔离工作树逐条执行 run_cmd：68/68 exit 0，0 失败，累计 456.1 秒，最长 46.7 秒（labs/v02/ch08_longctx.py）；全量 pytest 417 passed/3 warnings。 | T10 |
| EV-9-012 |  | command_output | review/round_24/outputs/lab01.txt；review/round_24/cold_read_report.md | 冷读者在隔离工作树运行 python3 -m labs.v00.ch01_lowrank：exit=0，内部 runtime_sec=0.755，all_passed=True；首通 Lab 可运行；模拟冷读，非真人。 | T16 |
| EV-9-013 |  | url | review/round_24/scout_card.md | T17 外部实践卡含 8 条公开来源（Stanford CS336 官方页/讲义、Hugging Face LLM Course、arXiv:2407.19798、arXiv:2512.05167、NJIT 课程大纲、MIT 课程表）；4 类检索覆盖；已列未查到项。 | T16 |
| EV-9-014 | TB-9-001 | release_consistency | review/round_25/outputs/verify_release.json | verify_release exit=0：archive_members PASS（178 成员、成员集相等、同名 basename 冲突 0、包内 SHA256SUMS 自洽）；rehearsal rounds=2、7 载体 disclosure CLEAN。 | T16 |
| EV-9-015 | TB-9-005 | reader_layer_cleanup | review/round_25/outputs/disclosure_check.md | check_disclosure_once.py exit=0：7 个载体（6 full + 1 pointer），完整声明各 1 次，error 0、warning 0、结论 CLEAN；权威源 publication/disclosure_block.md SHA-256 923080f6…；旧过程口号/内部轮次命中 0。 | T16 |
| EV-9-016 | TB-9-006 | release_consistency | review/round_25/release_manifest.json | release_manifest 记录 reader_layer.disclosure_report=review/round_25/outputs/disclosure_check.md；disclosures.ai_assistance 为权威声明正文（归一化摘要 35a2f2d3…）；verify_release disclosure_check PASS。 | T15 |
| EV-9-017 | TB-9-002 | release_rehearsal | review/round_25/rehearsal_feedback_log.csv | rehearsal_feedback_log.csv 32 行：round 1/2 各 16 行，覆盖 T1–T16；全部 simulated=true 且 role_label 含（模拟）；T9/T10、T13/T15、T5/T14/T16 均存在；severity 仅 blocking/major/minor；无未关闭 blocking/major。 | T13 |
| EV-9-018 | TB-9-003 | release_consistency | review/round_25/objective_matrix.csv；review/round_25/assessment_blueprint.csv | round_25 objective_matrix.csv（360 行，covered 360）SHA-256 be75347b… 与 round_18/round_24 完全一致；assessment_blueprint.csv（360 行）SHA-256 dc6f1360… 与 round_18/round_24 完全一致；cold_read_report.md 36+ 非空行；累计证据归属明确。 | T8 |
| EV-9-020 | TB-9-007 | release_consistency | review/round_25/outputs/check_repo_consistency.txt | check_repo_consistency.py 全量输出：[generated] 6 generators, drift=0；版本/路径 3253 引用 missing=0/哈希/zip members/外层校验全部 OK。 | T13 |
| EV-9-021 | TB-9-008 | reader_layer_cleanup | review/round_25/checks/disclosure_check.json | disclosure_check.json targets 为 7 个载体（README、book/README、EDITION、全本、PDF、delivery_readme、RELEASE pointer）；检查配置摘要写入 CLEAN 报告。 | T16 |
| EV-9-022 |  | command_output | review/round_25/outputs/pytest.txt | pytest -q：417 passed, 3 warnings in 125.87s；exit 0。 | T16 |
| EV-9-023 |  | reader_layer_cleanup | review/round_25/outputs/reader_scan.md | scan_reader_leaks.py：扫描文件 9、跳过 0、error 命中 0、warning 命中 0、结论 CLEAN。 | T16 |
| EV-9-024 |  | release_rehearsal | review/round_25/release_rehearsal_report.md | release_rehearsal_report.md：rounds=2、32 条反馈、最终 zip a53dced3…（178 成员、176 校验行 176/176 OK）、PDF 4b5aff35…（1,505 页）、开放 blocking/major=0。 | T13 |
| EV-9-025 |  | cold_read | review/round_25/cold_read_report.md | 模拟冷读 round_25：当前全本 26,088 行、3,931,204 字节、SHA-256 7581923e…；首通 Lab exit 0、all_passed=True；旧 is_simulated/合成读者分数已移出读者主界面。 | T16 |
| EV-9-019 | TB-9-004 | release_consistency | review/round_25/release_policy.json；review/round_25/release_manifest.json | release_manifest/policy 均指向 round_25/PASS；source.target_commit=96b596d（内容修复提交）；worktree 最终 clean；verify_release exit=0。 | T16 |

## 5. 未决问题与分歧

（无）

## 6. 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 模拟/真实边界

模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）

## 8. 发布一致性

公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据

## 9. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
