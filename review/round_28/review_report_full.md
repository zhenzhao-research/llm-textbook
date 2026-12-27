# 完整报告 — 大模型教科书 v2.3-E1 电子教学版（round_28 发布后一致性复核）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_28 ｜ 版本：2.3-E1 ｜ 范围：全文 67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产；本轮定向复核公开 GitHub Release v2.3-E1 与 tag 一致性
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
| release_rehearsal_complete | PASS | rehearsal complete: rounds=1, candidate=a7eb38e5fa1f…, simulated rows=7, roles=T10,T13,T14,T15,T16,T5,T9, code_roles_required=True, open blocking=0, major=0 |
| release_evidence_present | PASS | release manifest and 4 stage-9 evidence kinds present: release_manifest.json (reader scan + disclosure report recorded) |
| release_prerequisites_complete | PASS | stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 25 (need >=8)) |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-9-009 | blocking | verified | T15/T13 | CITATION.cff；disclosure_check.json；reader_leak_rules.json | round_26 指出的 CITATION.cff 旧模拟过程数据与扫描漏项：本轮已清除 100 个模拟专家席位、22 轮、is_simulated=true、1000 名模拟读者表述，改为版本/许可/边界摘要与权威声明指针，并纳入扫描。 | EV-9-037 | 清除旧过程数据，只保留版本/许可/作者/权威声明指针；重跑检查。 |
| TB-9-015 | blocking | verified | T13/T15 | GitHub Release v2.3-E1；dist/；review/round_28/outputs/release_postcheck.md | round_27 遗留公开 Release 不一致：旧 PDF/zip 与旧正文（22 轮、100 个模拟专家席位、1000 名合成读者）未更新。用户授权后已 push main、更新 GitHub Release v2.3-E1 三个资产与正文、将 tag v2.3-E1 对齐 94f6929；官方下载副本哈希与本地候选 manifest 一致。 | EV-9-048 | 按用户授权完成 push、更新 Release 资产与正文、对齐 tag，并回验公开副本。 |
| TB-9-011 | major | verified | T3/T4 | docs/00_front_matter.md:21-27；全本对应路径表 | round_26 指出的学习路径学时口径冲突：前言自称约 70/180/120/120h，与章首建议学时求和 153/322/222.5/269.5h 不一致。 | EV-9-038 | 统一按章首建议学时相加口径并重算四条路径，补脚注说明项目时间另计。 |
| TB-9-012 | major | verified | T9/T10 | 2.7/2.8/3.2/3.3/3.4 ## Lab 规格；docs/PACKAGE_MAP.md | round_26 指出的 5 章 Lab 规格缺 python -m 入口、PACKAGE_MAP 对应 Lab 入口为空。 | EV-9-039 | 在每章 Lab 规格段首补固定运行入口并重建 PACKAGE_MAP。 |
| TB-9-013 | minor | verified | T13/T7 | docs/PACKAGE_MAP.md 0.1/4.4/5.1 行；tools/build_package_map.py | round_26 指出的 3 篇样章核心模块列为“—”，未匹配章首“对应 llmbook/...”写法。 | EV-9-040 | 修生成器回退规则并重建表，使 3 行显示真实模块。 |
| TB-9-014 | minor | verified | T15/T7 | docs/README_DETAILED.md；docs/STYLEGUIDE.md；SECURITY.md | round_26 指出的公开维护文档仍含 B0–B25 批次、is_simulated=true、旧“1000 名读者”表述。 | EV-9-041 | 按读者/贡献者边界改写并纳入公开文档扫描范围。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-037 | TB-9-009 | reader_layer_cleanup | CITATION.cff；review/round_28/outputs/disclosure_check.md；outputs/reader_scan.md | CITATION.cff 保持权威声明指针；reader scan 13 文件 CLEAN（skip=0、error=0、warning=0）；单一声明 8 载体（6 full + 2 pointer）CLEAN（error=0）。 | T13 |
| EV-9-038 | TB-9-011 | fixed_verification | docs/00_front_matter.md；book/大模型教科书_v2.3_全本阅读版.md | 书稿哈希保持 a9c5d1f8…，未发生源变更；round_27 已复定的学习路径 A 153h、B 322h + 4 项目、C 222.5h、D 269.5h、E 534h + 项目口径在本轮复核中保持。 | T4 |
| EV-9-039 | TB-9-012 | fixed_verification | 2.7/2.8/3.2/3.3/3.4 ## Lab 规格；docs/PACKAGE_MAP.md | 源文件自 94f6929 未改动，5 章 Lab 入口与 PACKAGE_MAP 核心模块保持 round_27 修复结果；本轮 check_repo_consistency 复跑通过（3200 路径引用 missing=0）。 | T10 |
| EV-9-040 | TB-9-013 | fixed_verification | docs/PACKAGE_MAP.md 0.1/4.4/5.1 行；tools/build_package_map.py | PACKAGE_MAP 0.1 linalg.py、4.4 grpo.py、5.1 kvcache.py 行保持修复；check_repo_consistency 与 sync_disclosure 复跑通过。 | T7 |
| EV-9-041 | TB-9-014 | fixed_verification | docs/README_DETAILED.md；docs/STYLEGUIDE.md；SECURITY.md | 三份公开维护文档保持 round_27 清理结果；纳入 13 文件 reader scan 后 error=0。 | T7 |
| EV-9-042 | TB-9-009 | reader_layer_cleanup | review/round_28/outputs/reader_scan.md；outputs/disclosure_check.md | reader scan 13 文件 CLEAN（skip=0、error=0、warning=0）；单一声明检查 8 载体（6 full + 2 pointer）CLEAN（error=0、warning=0）。 | T15 |
| EV-9-043 |  | simulation_boundary | review/round_28/review_manifest.json；review/round_28/release_policy.json | real_external_count readers=0、institutions=0；reviewer_roles T1–T17 全部为模拟；delivery_type=public_release；Release 正文保留模拟审稿/模拟法务/模拟读者与非正式出版边界。 | T15 |
| EV-9-044 | TB-9-015 | release_consistency | GitHub Release v2.3-E1；review/round_28/outputs/release_postcheck.md；outputs/release_api_v2.3-E1.json | Release API 显示三个资产已更新为 PDF 20,319,093/0d96a609…、zip 36,889,051/a7eb38e5…、SHA256SUMS 228/275bbc2c…；正文旧口径（22 轮/100 席位/1000 读者）0 命中，保留非正式出版/0 外部验证/94f6929 指针。 | T15 |
| EV-9-045 |  | release_rehearsal | review/round_28/release_rehearsal_report.md；rehearsal_feedback_log.csv | round_27 发布前模拟彩排记录（round_28 继承）：rounds=1、candidate_sha256=a7eb38e5…、7 条反馈全部（模拟）、open blocking=0、major=0。 | T13 |
| EV-9-046 |  | command_output | review/round_28/outputs/independent_checks.txt；verify_release.json | verify_release.py 12/12 PASS、0 error、0 warning；sync_disclosure --check OK、check_repo_consistency OK（3200 路径 missing=0、zip members checked）；94f6929..032f3e2 排除 review 无源码差异。 | T9 |
| EV-9-047 |  | external_practice | review/round_28/scout_card.md | T17 外部实践卡沿用 round_27 同日来源（UNESCO、GitHub Docs、BCcampus、Rebus、UW–Madison），来源表 5 条有效链接，适用边界与未核实项保留。 | T16 |
| EV-9-048 | TB-9-015 | release_consistency | GitHub 官方 Release 下载 URL；review/round_28/outputs/release_download_sha256.txt；outputs/independent_checks.txt | 从官方 Release 下载 PDF/zip/SHA256SUMS 重算 SHA-256，分别与本地 manifest 的 0d96a609…、a7eb38e5…、275bbc2c… 完全一致；tag v2.3-E1 指向 94f6929；verify_release --downloaded-dir 12/12 PASS。 | T16 |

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
