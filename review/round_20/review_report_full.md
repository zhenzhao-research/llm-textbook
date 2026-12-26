# 完整报告 — 大模型教科书 GitHub 发布版（v2.3-B72-E1）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_20 ｜ 版本：2.3-B72-E1 ｜ 范围：GitHub 发布版（commit 703fe7b；全仓发布文档、许可适用范围、贡献指南、模拟口径与资产一致性）
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。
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
| TB-9-001 | major | verified | T15 | LICENSE:7、16；frontier/、papers/、publication/plots_png/、.github/、pyproject.toml、requirements-lock.txt | LICENSE 第 7 行列举的 CC BY-NC-SA 适用文件未覆盖 frontier/（32 个 tracked）、papers/（bibliography.bib）、publication/plots_png/（76 张 PNG）、.github/（2 个文件）及 pyproject.toml/requirements-lock.txt 等配置元数据；公开开源发布前许可适用范围不完整。 | EV-9-001 | 在 LICENSE 第 1 节补全 frontier/、papers/、publication/plots_png/、.github/ 及配置/元数据文件，或增加“其余未列非代码文件同 CC BY-NC-SA 4.0”的兜底；同步 NOTICE 与 E1 zip。 |
| TB-9-002 | minor | verified | T6/T13 | CONTRIBUTING.md:52 | CONTRIBUTING 末行仍写“PDF/EPUB 排版、书签/分页与资源打包在正式出版阶段执行，不作为本版交付承诺”，与已交付的 v2.3-B72-E1 A4 PDF（1,518 页、20,364,632 字节）矛盾；贡献者会误以为本版没有 PDF。 | EV-9-002 | 改为“当前提供 v2.3-B72-E1 电子教学版 A4 PDF；EPUB 与正式出版级书签/分页/资源打包在正式出版阶段执行”，并保持“非正式出版”限定。 |
| TB-9-003 | minor | verified | T7/T16 | README.md:12、14、22、61、89；CITATION.cff:15-16 | 模拟口径与轮次口径需统一：README 写“round_18/round_19 各 100 个模拟专家席位 + 1000 名模拟读者”，容易被读成每轮各含 1000 名读者，未说明 1000 名读者来自 B71 独立模拟；新增 round_20 后 19 轮/round_01–round_19 的索引也需同步。 | EV-9-003 | README/CITATION 改为“round_18–round_20 各 100 个模拟专家席位（每轮），另 B71 1000 名模拟读者（is_simulated=true）”；同步 review/README、docs/PACKAGE_MAP、release 说明与 generator 到 round_20。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-001 | TB-9-001 | command_output | LICENSE:7; frontier/; papers/; publication/plots_png/; .github/; pyproject.toml; requirements-lock.txt | git ls-files 统计：frontier tracked=32（11 json、16 md、5 yaml）、papers=1（bib）、publication/plots_png=76（png）、.github=2（1 md、1 yml）；LICENSE 第7行适用目录未列这些路径。 | T16（模拟） |
| EV-9-002 | TB-9-002 | text_quote | CONTRIBUTING.md:51-52 | CONTRIBUTING.md:52 “当前版本提供 Markdown 阅读版；HTML 抽章烟测见 docs/format_smoke.md。PDF/EPUB 排版、书签/分页与资源打包在正式出版阶段执行，不作为本版交付承诺。” | T13（模拟） |
| EV-9-003 | TB-9-003 | text_quote | README.md:12,22; CITATION.cff:15-16; docs/validation/simulated/B71_1000读者试读_模拟数据.csv | README 写“round_18/round_19 各 100 个模拟专家席位 + 1000 名模拟读者”；CITATION 写“100 个模拟专家席位、1000 名模拟读者”；B71 模拟读者 CSV 为 1000 条数据行（另 1 行表头）。 | T16（模拟） |
| EV-9-004 | TB-9-001 | command_output | LICENSE:7; git status | LICENSE 第 7 行现含 publication/（文档、模板、*.tex、*.latex、plots_png/）、frontier/、papers/、.github/、pyproject.toml、requirements-lock.txt；LICENSE SHA-256 84b31ebec9e2afdb…；E1 staging 与 zip 同步，包内 SHA256SUMS 95 行校验通过。 | T16（模拟） |
| EV-9-005 | TB-9-002 | text_quote | CONTRIBUTING.md:52 | CONTRIBUTING.md:52 改为“当前提供 Markdown 阅读版与 v2.3-B72-E1 电子教学版 A4 PDF（1,518 页）；EPUB 与正式出版级书签/分页/资源打包在正式出版阶段执行，不作为本版交付承诺。” | T16（模拟） |
| EV-9-006 | TB-9-003 | text_quote | README.md:12; CITATION.cff; review/README.md; docs/PACKAGE_MAP.md | README/CITATION 写明“round_18–round_20 各 100 个模拟专家席位 + 另有 B71 1000 名模拟读者”；review/README、docs/PACKAGE_MAP 与 build_package_map.py 已到 round_20；CHANGELOG/RELEASE 已记 round_20 与 legal/round_02。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-9-001 [major] LICENSE 第 7 行列举的 CC BY-NC-SA 适用文件未覆盖 frontier/（32 个 tracked）、papers/（bibliography.bib）、publication/plots_png/（76 张 PNG）、.github/（2 个文件）及 pyproject.toml/requirements-lock.txt 等配置元数据；公开开源发布前许可适用范围不完整。（分歧：no）
- TB-9-002 [minor] CONTRIBUTING 末行仍写“PDF/EPUB 排版、书签/分页与资源打包在正式出版阶段执行，不作为本版交付承诺”，与已交付的 v2.3-B72-E1 A4 PDF（1,518 页、20,364,632 字节）矛盾；贡献者会误以为本版没有 PDF。（分歧：no）
- TB-9-003 [minor] 模拟口径与轮次口径需统一：README 写“round_18/round_19 各 100 个模拟专家席位 + 1000 名模拟读者”，容易被读成每轮各含 1000 名读者，未说明 1000 名读者来自 B71 独立模拟；新增 round_20 后 19 轮/round_01–round_19 的索引也需同步。（分歧：no）

## 6. 指标

- 目标覆盖率：N/A（0/0）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
