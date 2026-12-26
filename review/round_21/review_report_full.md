# 完整报告 — 大模型教科书 GitHub 发布版（v2.3-B72-E1）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_21 ｜ 版本：2.3-B72-E1 ｜ 范围：GitHub 发布版（commit d45915e；全仓发布文档、许可适用范围、数据许可标注、CI 门禁、模拟口径、资产一致性与 round_20/legal/round_02 修复复核）
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论；100 席为同一模型分角色模拟，不是 100 位独立真人专家。
- 生成日期：2026-12-27

## 2. 门决策

**PASS**（模拟） — 未关 blocking 0，未关 major 0

| 关口条件 | 结果 | 说明 |
|---|---|---|
| manifest_complete | PASS | OK |
| evidence_complete | PASS | OK |
| code_runnable | PASS | ok 68 \| failed 0 \| missing 0 \| stale 0 |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-9-001 | major | verified | T15 | LICENSE:7、22；NOTICE:5；CITATION.cff:22-24；data/scaling_points_chinchilla.csv；data/scaling_published_coefficients.csv | LICENSE 第 1 节只列 data/ 下的文档与数据卡，第 3 节只列 data/open/ 第三方数据集；仓库实际跟踪的 data/scaling_points_chinchilla.csv（245 行含表头）与 data/scaling_published_coefficients.csv（16 行）没有明确许可归属，使用者无法判断适用 CC BY-NC-SA 4.0、MIT 还是上游原许可；NOTICE 与 CITATION 也仅指向 data/open/。公开开源前需要补全数据许可与上游署名口径。 | EV-9-001 | 新增 data/README.md 说明两份 CSV 的来源、引用与许可边界；在 LICENSE 第 1/3 节、NOTICE、LICENSES/README.md、CITATION notes 中明确项目整理部分与上游权利；同步 E1 staging/zip 并重打发布资产。 |
| TB-9-002 | minor | verified | T9 | .github/workflows/ci.yml:26-40；docs/RELEASE_v2.3-B72-E1.md；docs/README_DETAILED.md | CI 只运行 pytest、lint_chapters、lint_frontier，未运行 tools/lint_specs.py；README/RELEASE 与交付记录声称 lint_specs 13/13，但 CI 不会捕获 spec 回归，发布门禁口径与自动检查不一致。 | EV-9-002 | 在 .github/workflows/ci.yml 增加 python tools/lint_specs.py 步骤，并保持已有测试/lint 步骤。 |
| TB-9-003 | minor | verified | T7/T16 | README.md:12、14、22、61、89；CITATION.cff:14；review/README.md:4-6；legal/README.md:5；docs/PACKAGE_MAP.md:20、45-46、131；tools/build_package_map.py:54、78-79、119 | 新增 round_21 与 legal/round_03 后，全仓轮次索引和发布说明仍停在 20 轮 / round_20 / legal round_02；读者无法从 README、CITATION、review/README、legal/README 与 PACKAGE_MAP 找到本轮记录，E1 交付清单也未同步。 | EV-9-003 | 同步 README、CITATION、review/README、legal/README、docs/PACKAGE_MAP（重跑 generator）、docs/README_DETAILED、docs/RELEASE、CHANGELOG 与 E1 README_交付清单到 round_21/legal/round_03；保留历史轮次记录不删除。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-001 | TB-9-001 | command_output | LICENSE:7,22; data/scaling_points_chinchilla.csv; data/scaling_published_coefficients.csv | git ls-files data（非 data/open）仅两条：data/scaling_points_chinchilla.csv（245 行含表头）与 data/scaling_published_coefficients.csv（16 行）；LICENSE:7 只列 data/ 文档与数据卡，LICENSE:22 只列 data/open/；NOTICE:5 与 CITATION notes 仅指 data/open/；CSV 内注明 Hoffmann2022 / Epoch AI replication，无 data/README.md。 | T11 |
| EV-9-002 | TB-9-002 | text_quote | .github/workflows/ci.yml | ci.yml steps：Run tests（pytest -q）、Lint chapters（python tools/lint_chapters.py）、Lint frontier anchors（python tools/lint_frontier.py --scope all）；无 python tools/lint_specs.py；交付记录写 lint_specs 13/13。 | T13 |
| EV-9-003 | TB-9-003 | text_quote | README.md:22,61; CITATION.cff:14; review/README.md:4-6; legal/README.md:5; docs/PACKAGE_MAP.md:20,45-46,131 | README：“20 轮教材审稿团记录”“review/ 20 轮模拟审稿包（round_01–round_20）”；CITATION：“累计 20 轮”；review/README：“20 轮 review/round_01–review/round_20”“当前 round_20”；legal/README：“当前 round_02”；PACKAGE_MAP 与 tools/build_package_map.py 仍为 round_01–round_20 / legal/round_01–round_02。 | T16 |
| EV-9-004 | TB-9-001 | command_output | LICENSE:7,23; NOTICE:5; LICENSES/README.md:5; data/README.md; E1 zip | data/README.md（SHA 9a76eed0…）列 244/15 数据行、Hoffmann 2022/Epoch AI replication、项目整理部分 CC BY-NC-SA、不重新许可上游；LICENSE 第 3 节同步（新 SHA c1d685e7…）；NOTICE 9d93cb7f…；E1 zip d898f5d3…，包内 95 行 SHA 校验 OK。 | T16（模拟） |
| EV-9-005 | TB-9-002 | text_quote | .github/workflows/ci.yml:34-36 | ci.yml steps 含 Run tests（python -m pytest -q）、Lint chapters、Lint frontier anchors，并新增 Lint specs（python tools/lint_specs.py）。 | T16（模拟） |
| EV-9-006 | TB-9-003 | text_quote | README.md; CITATION.cff; review/README.md; legal/README.md; docs/PACKAGE_MAP.md; docs/RELEASE_v2.3-B72-E1.md; CHANGELOG.md | README：21 轮/round_01–round_21/legal round_01–03/round_21 PASS；CITATION：累计 21 轮；review/README 当前 round_21；legal/README 当前 round_03；PACKAGE_MAP 重跑为 round_21/legal round_03；RELEASE/CHANGELOG 同步 round_21/legal round_03。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-9-001 [major] LICENSE 第 1 节只列 data/ 下的文档与数据卡，第 3 节只列 data/open/ 第三方数据集；仓库实际跟踪的 data/scaling_points_chinchilla.csv（245 行含表头）与 data/scaling_published_coefficients.csv（16 行）没有明确许可归属，使用者无法判断适用 CC BY-NC-SA 4.0、MIT 还是上游原许可；NOTICE 与 CITATION 也仅指向 data/open/。公开开源前需要补全数据许可与上游署名口径。（分歧：no）
- TB-9-002 [minor] CI 只运行 pytest、lint_chapters、lint_frontier，未运行 tools/lint_specs.py；README/RELEASE 与交付记录声称 lint_specs 13/13，但 CI 不会捕获 spec 回归，发布门禁口径与自动检查不一致。（分歧：no）
- TB-9-003 [minor] 新增 round_21 与 legal/round_03 后，全仓轮次索引和发布说明仍停在 20 轮 / round_20 / legal round_02；读者无法从 README、CITATION、review/README、legal/README 与 PACKAGE_MAP 找到本轮记录，E1 交付清单也未同步。（分歧：no）

## 6. 指标

- 目标覆盖率：N/A（0/0）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
