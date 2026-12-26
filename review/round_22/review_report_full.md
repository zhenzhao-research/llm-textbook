# 完整报告 — 大模型教科书 GitHub 发布版（v2.3-B72-E1）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_22 ｜ 版本：2.3-B72-E1 ｜ 范围：GitHub 发布版（commit eb9191d；全仓发布文档、许可与 E1 包内许可引用、数据来源标注、CI 门禁、轮次索引与 round_21/legal round_03 修复复核）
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
| TB-9-001 | major | verified | T15 | E1 zip: 03_说明与许可/LICENSE:7,22-23; 03_说明与许可/NOTICE:5; 03_说明与许可/LICENSES/README.md:5; 03_说明与许可/电子教学版说明_20261227.md | E1 电子教学版 zip 的 03_说明与许可/LICENSE、NOTICE、LICENSES/README.md 指向 data/README.md、data/open/README.md、data/open/prompt_injections/DATA_CARD.md、papers/bibliography.bib，但 E1 包内没有 data/ 或 papers/ 目录；独立收件人按许可文本路径查找不到被引用的数据许可边界与第三方署名说明。 | EV-9-001 | 把被许可与 NOTICE 引用的 4 个仓库文档按 03_说明与许可/ 下保留相对路径（03_说明与许可/data/README.md、data/open/README.md、data/open/prompt_injections/DATA_CARD.md、papers/bibliography.bib）纳入 E1 staging；在 README_交付清单 中列明这些参考文件并在电子教学版说明中指向；重算 SHA256SUMS 并重打 E1 zip。 |
| TB-9-002 | minor | verified | T7/T15 | data/README.md:8-10; LICENSE:23; NOTICE:5; data/scaling_points_chinchilla.csv; data/scaling_published_coefficients.csv | data/README.md、LICENSE 与 NOTICE 只用 “Hoffmann 等（2022）”“Epoch AI replication（arXiv:2404.10102）”“Kaplan 等” 指代来源，Epoch AI replication 未给出标题、作者与年份，Kaplan 2020 未给出标题；外部读者无法从本地文本直接核对完整文献信息。 | EV-9-002 | 在 data/README.md 增加“引用与来源”小节，补齐 Hoffmann 等（2022）arXiv:2203.15556、Kaplan 等（2020）Scaling Laws for Neural Language Models（arXiv:2001.08361）、Besiroglu 等（2024）Chinchilla Scaling: A replication attempt（arXiv:2404.10102）的完整引用；并在 E1 包内同步。 |
| TB-9-003 | minor | verified | T7/T16 | README.md:12,14,22,61,89-90; CITATION.cff:14; review/README.md:4-6,12,29-38; legal/README.md:5,7,9,21; docs/PACKAGE_MAP.md:20,45-46,131; docs/README_DETAILED.md; docs/RELEASE_v2.3-B72-E1.md; CHANGELOG.md; tools/build_package_map.py | 新增 round_22 与 legal/round_04 后，全仓轮次索引和发布说明仍停在 21 轮 / round_21 / legal round_03；读者无法从 README、CITATION、review/README、legal/README 与 PACKAGE_MAP 得知本轮独立复评与模拟法务复核的存在。 | EV-9-003 | 同步 README、CITATION、review/README、legal/README、docs/PACKAGE_MAP（重跑 generator）、docs/README_DETAILED、docs/RELEASE、CHANGELOG、tools/build_package_map.py 到 round_22/legal round_04（22 轮），并更新 E1 README_交付清单中的轮次说明。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-001 | TB-9-001 | command_output | E1 zip: 03_说明与许可/LICENSE:7,22-23; NOTICE:5; LICENSES/README.md:5 | unzip -l 大模型教科书_v2.3-B72-E1_电子教学版_20261227.zip \| grep 无 data/README.md、data/open/README.md、data/open/prompt_injections/DATA_CARD.md、papers/bibliography.bib；LICENSE:7/23、NOTICE:5、LICENSES/README.md:5 引用这些路径。 | T16（模拟） |
| EV-9-002 | TB-9-002 | text_quote | data/README.md:8-10; LICENSE:23; NOTICE:5 | data/README 只写 Hoffmann 等（2022）与 Epoch AI replication（arXiv:2404.10102）/Kaplan 等；arXiv 元数据核验：2404.10102 标题 Chinchilla Scaling: A replication attempt，作者 Besiroglu, Erdil, Barnett, You，日期 2024-04-15。 | T16（模拟） |
| EV-9-003 | TB-9-003 | text_quote | README.md:22,61; CITATION.cff:14; review/README.md:4-6; legal/README.md:5; docs/PACKAGE_MAP.md:20,45-46,131 | README：“21 轮教材审稿团记录”“review/ 21 轮模拟审稿包（round_01–round_21）”；CITATION：“累计 21 轮”；review/README：“当前 round_21”；legal/README：“当前 round_03”；PACKAGE_MAP：“round_01–round_21”。 | T16（模拟） |
| EV-9-004 | TB-9-001 | command_output | E1 zip 03_说明与许可/; README_交付清单.md; SHA256SUMS.txt | unzip -l E1 zip 可见 03_说明与许可/data/README.md、data/open/README.md、data/open/prompt_injections/DATA_CARD.md、papers/bibliography.bib；包内 SHA256SUMS 99 行全 OK；E1 zip 39,216,963 字节 SHA a6f9d974…；README_交付清单 与电子教学版说明已指向。 | T16（模拟） |
| EV-9-005 | TB-9-002 | text_quote | data/README.md:27-33; LICENSE:23; NOTICE:5 | data/README.md 第 4 节列 Hoffmann, J. et al. (2022) arXiv:2203.15556；Kaplan, J. et al. (2020) arXiv:2001.08361；Besiroglu, T., Erdil, E., Barnett, M., & You, J. (2024) arXiv:2404.10102；均已按 arXiv 元数据核对（2026-12-27）。 | T16（模拟） |
| EV-9-006 | TB-9-003 | text_quote | README.md; CITATION.cff; review/README.md; legal/README.md; docs/PACKAGE_MAP.md; docs/RELEASE_v2.3-B72-E1.md; CHANGELOG.md | README：22 轮 / round_01–round_22 / legal round_01–04；CITATION：累计 22 轮；review/README 当前 round_22；legal/README 当前 round_04；PACKAGE_MAP 重跑后 round_22/legal round_04；RELEASE/CHANGELOG 同步。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-9-001 [major] E1 电子教学版 zip 的 03_说明与许可/LICENSE、NOTICE、LICENSES/README.md 指向 data/README.md、data/open/README.md、data/open/prompt_injections/DATA_CARD.md、papers/bibliography.bib，但 E1 包内没有 data/ 或 papers/ 目录；独立收件人按许可文本路径查找不到被引用的数据许可边界与第三方署名说明。（分歧：no）
- TB-9-002 [minor] data/README.md、LICENSE 与 NOTICE 只用 “Hoffmann 等（2022）”“Epoch AI replication（arXiv:2404.10102）”“Kaplan 等” 指代来源，Epoch AI replication 未给出标题、作者与年份，Kaplan 2020 未给出标题；外部读者无法从本地文本直接核对完整文献信息。（分歧：no）
- TB-9-003 [minor] 新增 round_22 与 legal/round_04 后，全仓轮次索引和发布说明仍停在 21 轮 / round_21 / legal round_03；读者无法从 README、CITATION、review/README、legal/README 与 PACKAGE_MAP 得知本轮独立复评与模拟法务复核的存在。（分歧：no）

## 6. 指标

- 目标覆盖率：N/A（0/0）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
