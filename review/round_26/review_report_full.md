# 完整报告 — 大模型教科书 v2.3-E1 电子教学版（round_26 大修后全书复审）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_26 ｜ 版本：2.3-E1 ｜ 范围：全文：67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产（大修后独立全书复审）
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟，继承自 round_25，非 round_26 新彩排）；需 stage-9 四类证据
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16, T17（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。
- 生成日期：2026-12-28

## 2. 门决策

**BLOCK**（模拟） — 未关 blocking 2，未关 major 2

| 关口条件 | 结果 | 说明 |
|---|---|---|
| manifest_complete | PASS | OK |
| scout_card_valid | PASS | OK |
| evidence_complete | PASS | OK |
| code_runnable | PASS | ok 68 \| failed 0 \| missing 0 \| stale 0 |
| simulation_boundary_declared | PASS | declared real external count: readers=0, institutions=0 (declared only; not proof of real trial) |
| release_rehearsal_complete | PASS | rehearsal complete: rounds=2, candidate=a53dced33a96…, simulated rows=32, roles=T1,T10,T11,T12,T13,T14,T15,T16,T2,T3,T4,T5,T6,T7,T8,T9, code_roles_required=True, open blocking=0, major=0 |
| release_evidence_present | PASS | release manifest and 4 stage-9 evidence kinds present: release_manifest.json (reader scan + disclosure report recorded) |
| release_prerequisites_complete | PASS | stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 37 (need >=8)) |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-9-009 | blocking | open | T15/T13 | CITATION.cff:14-15；disclosure_check.json；reader_leak_rules.json | 公开引用文件 CITATION.cff 仍含旧模拟过程数据（100 个模拟专家席位、累计 22 轮、is_simulated=true、1000 名模拟读者），且不在 7 载体/9 文件扫描内，CLEAN 为假阴性。 | EV-9-026 | 将 CITATION.cff 纳入公开读者层扫描，清除旧过程数据，只保留版本/许可/作者/权威声明指针；重跑检查。 |
| TB-9-010 | blocking | open | T13/T15 | GitHub Release v2.3-E1；README.md:51；EDITION:27；RELEASE:11-12 | 公开 Release v2.3-E1 的 PDF/zip 大小与 SHA-256（65d45a9b…/a8a4ebff…）与本地文档/manifest 声明（4b5aff35…/a53dced3…）不一致；Release 正文仍为旧模拟审稿口径；本地 main 领先 origin/main 2 提交。 | EV-9-027 | 获用户明确授权后 push 并更新 Release 资产与正文，使下载副本与 manifest/文档一致；未授权前不得宣称新哈希已发布。 |
| TB-9-011 | major | open | T3/T4 | docs/00_front_matter.md:21-25；全本 180-184 行 | 前言路径 A/B/C/D 标称约 70/180/120/120h，但所含章节章首建议学时求和为 153/322/222.5/269.5h；全书 534h 与前言一致，冲突集中在路径行口径。 | EV-9-028 | 统一“按章首建议学时相加”口径并重算四条路径；若为讲授折算须给公式与排除项。 |
| TB-9-012 | major | open | T9/T10 | 2.7/2.8/3.2/3.3/3.4 ## Lab 规格；PACKAGE_MAP:73,74,76,77,78 | 5 章 Lab 规格段无 python -m 入口，PACKAGE_MAP 对应 Lab 入口列为“—”；对应 labs 脚本存在且手跑 exit 0。 | EV-9-029 | 在每章 Lab 规格首行补固定入口代码块，重建 PACKAGE_MAP 使入口列非空。 |
| TB-9-013 | minor | open | T13/T7 | docs/PACKAGE_MAP.md:54,84,89 | 0.1/4.4/5.1 三篇样章核心模块列为“—”，但章首引用 llmbook/foundations/linalg.py、llmbook/posttrain/grpo.py、llmbook/inference/kvcache.py；生成器未匹配“对应 llmbook/…”。 | EV-9-030 | 修 build_package_map.py 回退规则并重建表，使 3 行显示真实模块。 |
| TB-9-014 | minor | open | T15/T7 | docs/README_DETAILED.md:63-65；docs/STYLEGUIDE.md:59；SECURITY.md:7 | 公开维护文档仍出现 B0–B25 批次、is_simulated=true、旧“1000 名读者”表述，且不在 9 文件 reader scan targets。 | EV-9-031 | 按读者/贡献者边界改写为中性归档说明，清理旧计数并纳入公开文档扫描范围。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-026 | TB-9-009 | reader_layer_cleanup | CITATION.cff:14-15 | 审稿与读者数据均为模拟：模拟审稿每轮 100 个模拟专家席位（累计 22 轮，is_simulated=true），另有 1000 名模拟读者（is_simulated=true）；真实外部验证为 0/1000 读者、0 家第三方机构； | T13 |
| EV-9-027 | TB-9-010 | release_consistency | GitHub Release v2.3-E1 assets (2026-12-28) | Release v2.3-E1 实测 PDF 20320395 字节 SHA-256 65d45a9b…、zip 36928500 字节 SHA-256 a8a4ebff…；文档/manifest 声明 4b5aff35…/a53dced3…；main=f9c3945 领先 origin/main=825e7ea 2 提交。 | T15 |
| EV-9-028 | TB-9-011 | command_output | independent_checks.txt:3-7 | 67 章合计 534.0h；路径 A 19 章求和 153.0h 写约 70h；B 41 章 322.0h 写约 180h；C 28 章 222.5h 写约 120h；D 34 章 269.5h 写约 120h。 | T4 |
| EV-9-029 | TB-9-012 | command_output | independent_checks.txt:10-15 | 2.7/2.8/3.2/3.3/3.4 的 ## Lab 规格 python -m 均为 False；PACKAGE_MAP Lab 入口均为 —；对应 labs 脚本存在且手跑 exit 0。 | T10 |
| EV-9-030 | TB-9-013 | text_quote | docs/PACKAGE_MAP.md:54,84,89 | 0.1/4.4/5.1 三篇样章的“核心模块”列均为 —；章首分别引用 llmbook/foundations/linalg.py、llmbook/posttrain/grpo.py、llmbook/inference/kvcache.py；生成器未匹配“对应 llmbook/…”。 | T7 |
| EV-9-031 | TB-9-014 | text_quote | docs/README_DETAILED.md:63-65; docs/STYLEGUIDE.md:59; SECURITY.md:7 | README_DETAILED:64 保留 v2.3 编写阶段 B0–B25 批次与旧书名说明；STYLEGUIDE:59 模拟角色必须标 is_simulated=true；SECURITY.md:7 本书的“1000 名读者”为模拟数据。 | T7 |
| EV-9-032 | TB-9-010 | release_rehearsal | release_rehearsal_report.md §3（继承自 round_25） | 继承自 round_25 发布前模拟彩排（非 round_26 新彩排）：最终 zip a53dced3…（36,887,909 字节，178 成员）；PDF 4b5aff35…（1,505 页，20,318,280 字节）；round_26 抽检当前资产哈希一致。 | T16 |
| EV-9-033 | - | simulation_boundary | review_manifest.json:17-24 | real_external_count={"readers":0,"institutions":0}；17 个角色文件均标（模拟）；本轮为模拟审稿，非正式审稿结论，真实外部读者与机构验证为 0，不把模拟审稿写成正式出版审稿。 | T16 |
| EV-9-034 | TB-9-009 | command_output | independent_checks.txt:17-27 | CITATION.cff 的 simulated_process_claims 命中 3 次（100 个模拟专家席位/is_simulated=true×2）；CITATION.cff 不在 disclosure/reader scan targets；维护文档残留见 README_DETAILED:64、STYLEGUIDE:59、SECURITY.md:7。 | T16 |
| EV-9-035 | - | command_output | pytest/lint/audit 输出汇总 | pytest 417 passed；lint_chapters 6/6；lint_frontier 122/122；lint_specs 13/13；audit_readings 101/101；audit_depth PASS；audit_open_data 4/4 PASS；check_repo_consistency 6 generators drift=0。 | T10 |
| EV-9-036 | - | url | scout_card.md §§1-5 | 四类检索式均覆盖：UNESCO OER、GitHub Docs managing releases、Univ Regina/BCcampus OER rubric、Rebus Review Guide Template、UW–Madison Credit Hour；访问日期 2026-12-28；未查到中文大模型教材公开同行评审基准与真实外部读者数据。 | T16 |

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

- 不得进入下一阶段：先处理未关 blocking、补齐 blocking/major 的 evidence_id，再重跑 `gate_runner.py`。
