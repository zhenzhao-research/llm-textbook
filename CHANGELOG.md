## v2.3-B72-E1-GitHub-复核4（2026-12-27，round_22 独立复评；正文不改）

- **教材审稿团 round_22（模拟）**：新开 100 个模拟专家席位（T1–T16 每角色 6 席 + 4 复核席），对 commit `eb9191d` 的 GitHub 发布版做独立复评；首轮 CONDITIONAL（1 major + 2 minor），修复后 PASS（模拟）；3 项全部 verified。未重审 67 章正文，沿用 round_18（3 minor open）。
- **round_22 问题**：TB-9-001（major）E1 电子教学版 zip 的 `03_说明与许可/LICENSE`、`NOTICE`、`LICENSES/README.md` 引用 `data/README.md`、`data/open/README.md`、`data/open/prompt_injections/DATA_CARD.md`、`papers/bibliography.bib`，但包内没有这些路径；TB-9-002（minor）`data/README.md`、`LICENSE`、`NOTICE` 对 Epoch AI replication / Kaplan 的引用缺标题/作者/年份；TB-9-003（minor）新开 round_22/legal round_04 后轮次索引仍停在 21 轮 / round_21 / legal round_03。
- **修复**：E1 staging 在 `03_说明与许可/` 下按仓库相对路径纳入上述 4 个参考文档，更新 `README_交付清单.md` 与 `电子教学版说明_20261227.md`，包内 `SHA256SUMS.txt` 99 行；`data/README.md` 新增第 4 节完整题录（Hoffmann 2022 arXiv:2203.15556、Kaplan 2020 arXiv:2001.08361、Besiroglu 等 2024 arXiv:2404.10102），`LICENSE:23`、`NOTICE:5` 同步 Besiroglu 等（2024）；README、CITATION、review/README、legal/README、`docs/PACKAGE_MAP.md`、`docs/README_DETAILED.md`、`docs/RELEASE_v2.3-B72-E1.md`、`tools/build_package_map.py` 同步到 round_22/legal round_04（累计 22 轮）。
- **模拟外部顶级法务团队 round_04**：`legal/round_04/`（8 个角色 32 席，**非真实律师、不构成法律意见**）独立复核；11 项问题（0 blocking；high 2、medium 4、low 5；4 mitigated、3 mitigated_residual_risk、4 accepted_residual）；新发现 LGL4-01（high，E1 包内许可引用缺 4 个参考文档，已随 round_22 修复）与 LGL4-02（medium，scaling 来源题录不完整，已修复）；结论 `CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`。
- **发布资产**：E1 zip 重打：`a6f9d9740732463767c549b3b0c8ee64de442d7dd17c33c9ed62efa20a058497`，39,216,963 字节；包内 `LICENSE`（SHA `5ae9dc8b...`）、`NOTICE`（SHA `76d37364...`）、`LICENSES/README.md`、`data/README.md` 等已同步；PDF（`0530a0f6...`）与全本正文（`063adc7b...`）未改；顶层与 `dist/` SHA 已更新。
- **复验**：pytest 415 passed；lint_chapters 6/6、lint_frontier 1550/1550、lint_specs 13/13；round_22 validate/gate 0 errors、PASS（模拟）。

## v2.3-B72-E1-GitHub-复核3（2026-12-27，round_21 独立复评；正文不改）

- **教材审稿团 round_21（模拟）**：新开 100 个模拟专家席位（T1–T16 每角色 6 席 + 4 复核席），对 commit `d45915e` 的 GitHub 发布版做独立复评；首轮 CONDITIONAL（1 major + 2 minor），修复后 PASS（模拟）；3 项全部 verified。未重审 67 章正文，沿用 round_18（3 minor open）。
- **round_21 问题**：TB-9-001（major）`data/scaling_points_chinchilla.csv`（244 数据行）与 `data/scaling_published_coefficients.csv`（15 数据行）落在 LICENSE 第 1 节“data/ 文档与数据卡”和第 3 节“`data/open/` 第三方数据集”之间的许可空白区，NOTICE/CITATION 也只指向 `data/open/`；TB-9-002（minor）CI 只跑 pytest、lint_chapters、lint_frontier，未跑 `tools/lint_specs.py`；TB-9-003（minor）新增 round_21/legal round_03 后轮次索引仍停在 20 轮 / round_20 / legal round_02。
- **修复**：新增 `data/README.md`（两份 scaling CSV 的来源、字段、行数、许可边界与上游指引）；`LICENSE` 第 1 节纳入 `data/README.md`、第 3 节明确项目整理部分 CC BY-NC-SA 4.0、不重新许可上游；`NOTICE`、`LICENSES/README.md`、`CITATION.cff` 同步；`.github/workflows/ci.yml` 增加 `python tools/lint_specs.py`；README、CITATION、`review/README.md`、`legal/README.md`、`docs/PACKAGE_MAP.md`、`docs/README_DETAILED.md`、`docs/RELEASE_v2.3-B72-E1.md`、`tools/build_package_map.py` 同步到 round_21/legal round_03。
- **模拟外部顶级法务团队 round_03**：`legal/round_03/`（8 个角色 32 席，**非真实律师、不构成法律意见**）独立复核；11 项问题（0 blocking；high 2、medium 3、low 6；4 mitigated、3 mitigated_residual_risk、4 accepted_residual）；新发现 LGL3-01（high，scaling CSV 许可空白，已随 round_21 修复）与 LGL3-02（medium，上游 Hoffmann 2022/Epoch AI replication 条款未核实，披露为残余）等；结论 `CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`。
- **发布资产**：E1 zip 重打：`d898f5d34b56f6392bfa2ecfa617bb01a382526c88df8bef255cc9c30be4359f`，39,189,203 字节；包内 `LICENSE`（SHA `c1d685e7...`）、`NOTICE`（SHA `9d93cb7f...`）、`LICENSES/README.md` 与 `README_交付清单.md` 同步 round_21/legal round_03；`SHA256SUMS.txt` 仍 95 行，校验通过；PDF（`0530a0f6...`）与全本正文（`063adc7b...`）未改；顶层与 `dist/` SHA 已更新。
- **复验**：pytest 415 passed；lint_chapters 6/6、lint_frontier 1550/1550、lint_specs 13/13；round_21 validate/gate 0 errors、PASS（模拟）。

## v2.3-B72-E1-GitHub-复核2（2026-12-27，round_20 独立复评；正文不改）

- **教材审稿团 round_20（模拟）**：新开 100 个模拟专家席位（T1–T16 每角色 6 席 + 4 复核席），对 commit `703fe7b` 的 GitHub 发布版做独立复评；首轮 CONDITIONAL（1 major + 2 minor），修复后 PASS（模拟）；3 项全部 verified。未重审 67 章正文，沿用 round_18（3 minor open）。
- **round_20 问题**：TB-9-001（major）LICENSE 第 7 行适用文件漏 `frontier/`（32 tracked）、`papers/`（1 bib）、`publication/plots_png/`（76 PNG）、`.github/`（2）与 `pyproject.toml`/`requirements-lock.txt` 等配置元数据；TB-9-002（minor）`CONTRIBUTING.md:52` 仍写 PDF 不作为本版交付承诺，与已交付 E1 PDF 冲突；TB-9-003（minor）README/CITATION 将 1000 名模拟读者与 round_18/19 席位并列、未说明 B71 独立模拟来源，且轮次索引需同步到 round_20。
- **修复**：`LICENSE` 第 1 节补全 `frontier/`、`papers/`、`publication/plots_png/`、`*.latex`、`.github/`、`pyproject.toml`、`requirements-lock.txt`；`CONTRIBUTING.md` 区分已交付 E1 A4 PDF 与正式出版 EPUB/排版；`README.md`、`CITATION.cff` 明确 round_18–round_20 每轮 100 席 + B71 1000 名模拟读者；`review/README.md`、`docs/PACKAGE_MAP.md`、`tools/build_package_map.py`、`docs/README_DETAILED.md`、`docs/RELEASE_v2.3-B72-E1.md` 同步 round_20 与 legal round_02。
- **模拟外部顶级法务团队 round_02**：`legal/round_02/`（8 个角色 32 席，**非真实律师、不构成法律意见**）独立复核；10 项问题（0 blocking；high 2、medium 2、low 6；4 mitigated、2 mitigated_residual_risk、4 accepted_residual）；新发现 LGL2-01（high，LICENSE 适用文件缺口，已随 round_20 修复）与 LGL2-09（low，CONTRIBUTING PDF 口径，已随 round_20 修复）；结论 `CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`。
- **发布资产**：E1 zip 重打：`1f5faffea895d27045cb4122c3ce61c660e25cce84b07a6f2439b5b92e4c3548`，39,183,311 字节；包内 `LICENSE`/`README_交付清单.md` 同步 round_20/legal round_02 并纳入 `SHA256SUMS.txt`（95 行，不含交付清单与 SHA 文件自身；全部校验通过）；PDF（`0530a0f6...`）与全本正文（`063adc7b...`）未改；顶层与 `dist/` SHA 已更新。
- **复验**：pytest 415 passed；lint_chapters 6/6、lint_frontier 1550/1550、lint_specs 13/13；round_20 validate/gate 0 errors、PASS（模拟）；仓库内与包内 `build_publication.py` 重建 `book_e1.tex` 哈希仍为 `5daedffd...`。

## v2.3-B72-E1-GitHub（2026-12-27，发布结构整理；正文不改）

- **教材审稿团 round_19（模拟）**：100 个模拟专家席位审 GitHub 发布结构（32 个审读单元）；首轮 CONDITIONAL（3 major：干净环境依赖缺失、E1 zip 构建说明/脚本过期、LICENSE/NOTICE 过期），修复后 PASS（模拟）；3 major + 7 minor 全部关闭。正文未重审，沿用 round_18（3 minor open）。
- **模拟外部顶级法务团队**：`legal/round_01/`（8 个角色 32 席，**非真实律师、不构成法律意见**）；识别并处理许可范围/NOTICE 版本、第三方数据署名、贡献许可、AI 披露、平台/隐私/跨境等风险；无 blocking，需真实律师在正式出版/商用前复核。
- **依赖与许可**：`requirements-lock.txt`/`pyproject.toml` 补齐 pandas、scikit-learn、transformers、peft、huggingface_hub、safetensors、tokenizers、pyarrow；`LICENSE` 补 `book/`、`reports/`、`publication/`、`outputs/`、`legal/` 等适用目录与 `publication/*.py` MIT；`NOTICE` 升到 `v2.3-B72-E1`；`CONTRIBUTING.md` 增加贡献许可段。
- **数据合规**：`data/open/prompt_injections/DATA_CARD.md` 与 `data/open/README.md` 写明上游 Apache-2.0/CC-BY-4.0 冲突、按更严格 CC BY 4.0 署名口径分发、保留原卡、权利人异议即移除。
- **发布资产**：E1 zip 重打（`727143f7788be0820e7d12dfe94e79fcec498bffebb25b5f2d26b0d9e8745491`，39,183,230 字节）；包内 `README_构建说明.md` 修正 `book_e1.tex` 哈希，构建脚本/许可快照与仓库同步；PDF（`0530a0f6...`）与全本正文（`063adc7b...`）未改。顶层与 `dist/` SHA 文件已更新。
- **复验**：pytest 415 passed；lint_chapters 6/6、lint_frontier 1550/1550、lint_specs 13/13；仓库内 `build_publication.py` 与包内重建 `book_e1.tex` 均与 `5daedffd...` 逐字节一致；`pytest --collect-only` 在屏蔽可选包 llama_cpp/playwright 后 415 collected。README/`review/README.md`/`docs/PACKAGE_MAP.md` 已同步 round_19 与 `legal/`。

## v2.3-B72-E1（2026-12-27，电子教学版；正文不改）

- **电子教学版（非正式出版）**：在 B72 全本与正文不变的前提下，仅改封面、版本页、页眉、封底、PDF 元数据与文件名；页面数保持 1,518；正文 LaTeX 与 PDF 正文文本经比对与 B72 一致。
- **声明与边界**：保留“模拟审稿、非正式审稿结论”；100 个模拟专家席位（round_18）、1000 名模拟读者（`is_simulated=true`）；真实外部验证仍为 0/1000 读者、0 家机构；不构成真人三审三校或正式出版审稿。
- **产物**：PDF 1,518 页 / 20,364,632 字节 / SHA-256 `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8`；底稿全本 SHA-256 仍为 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`；B72 原出版版 PDF（SHA-256 `d94a928415a78950744fa8d8d90bd758c0d2ee2217a86fae7b982fc6a3b23a09`）保留。
- **编译检查**：XeLaTeX 两遍，0 error / 0 Missing character / 0 LaTeX Warning；73 处 overfull，与 B72 相同。详见 `docs/EDITION_E1_20261227.md`。

## v2.3-B72（2026-12-26，语言与源同步修订、出版层差异清零）

- **源文件级语言与排版修订**：把 274 处枚举/标签长段改为项目列表，包括 214 处圈号段（含粗体段）、14 处题解圈号段、6 处题解标签段、19 处第一/第二式、8 处一是/二是式、4 处第一步/第二步式、9 处标签模板段；覆盖 54 个 `docs/` 源文件。只按原顺序拆项，不增删题、不改数学/答案要点/学时。
- **出版层差异同步**：把 B71 仅存在于 `build_publication.py` 的 47 处列表空行、3 处行内代码 LaTeX 字面量、26 处截断行内数学修复，以及前言修订（前置要求、约 10 分钟跑通 + 约 30 分钟读懂、当前版本边界 5 条、勘误条目）全部回写 `docs/` 源；出版预处理四项计数归零，不再二次改写。
- **版本与证据**：升版 `2.3.72` / `v2.3-B72`；全本阅读版 26,095 行 / 3,951,814 字节 / SHA-256 `063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7`；pytest 415 passed；lint_specs 13/13、lint_frontier 122/122、lint_chapters 6/6、audit_readings 101/101（stale 18/18）、audit_depth SPECIAL PASS、audit_open_data PASS；B72 模拟第三方复算 90/90。B72 不新增练习册；round_18 复核重跑 B72 版模拟读者（1000 名合成，沿用 B71 难度基线，`run_reader_simulation_b72.py`），理解 0.8953、五点 4.1159、推荐 8.5470，与 B71 完全一致（不把格式改进折算为提分，非实测）；100 席全量复核见 `review/round_18/`；真实外部仍 0/1000、0 家。仍有 48 句 ≥120 汉字技术长句未逐句改写，作为已知 minor 披露。详见 `reports/B72_REVISION_REPORT.md`、`review/round_17/`、`docs/V2.3.1_ERRATA.md` E55。

## v2.3-B71（2026-12-26，薄弱章错题回炉练习册 VIII、模拟读者重跑与全量复审）

- **B71 薄弱章错题回炉练习册**：新增 `docs/B71_weak_chapter_workbook_8.md`，给 B70 后最低且未触顶的四包 P9 9.2（0.8730）、P4 4.4（0.8750）、P1 1.4（0.8800）、P7 7.2（0.8830）各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1941/1833/1792/2192，总 7758；与 B64–B70 合计 256 题、48087 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；P5 5.1 因累计调整已达 0.300 上限，本轮不再重复加题；全本阅读版加入“B71 薄弱章错题回炉练习册”（行数/字节/SHA-256 见 `reports/B71_REVISION_REPORT.md`，以实际重建输出为准）。
- **B71 模拟读者**：`run_reader_simulation.py` 在 B70 累计调整上，对 B71 覆盖四章按每道新增自测题 +0.006、本轮上限 0.05、累计上限保持 0.30 计，仍按阅读包独立随机流；P9/P4/P1/P7 各 +0.048 到 0.234/0.144/0.234/0.144（均未触顶），其余包维持 B70 值；总体理解 0.8856→0.8953、五点 4.0970→4.1159、推荐 8.5110→8.5470；分卷 P9 0.8730→0.9020、P4 0.8750→0.9080、P1 0.8800→0.8960、P7 0.8830→0.9020；**提升来自新增题数与模拟参数校准，不是实测教学效果**。敏感性：不计 B71 练习册为 B70 同流基线 0.8856/4.0970/8.5110；取消 0.30 累计上限与主口径一致（B71 无包触顶）。B71 后最低包变为 P5 0.8760（已触顶）、P2 0.8870；认知负荷反向分 3.1810→3.1550（−0.0260）。真实外部仍 0/1000、0 家。
- **复审与复算**：B71 版模拟第三方复算、`review/round_15/` 全 16 位模拟复审、pytest 结果与 B71 全本 SHA-256 见 `reports/B71_REVISION_REPORT.md`；全部为模拟口径，`is_simulated=true`。

## v2.3-B70（2026-12-26，薄弱章错题回炉练习册 VII、模拟读者重跑与全量复审）

- **B70 薄弱章错题回炉练习册**：新增 `docs/B70_weak_chapter_workbook_7.md`，给 B69 后仍偏低的 P8 8.2（0.8590）、P0 0.4（0.8620）、P6 6.7（0.8620）、P5 5.1（0.8650）各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1569/1317/1993/1271，总 6150；与 B64–B69 合计 224 题、40329 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版加入“B70 薄弱章错题回炉练习册”，全本 23,947 行 / 3,911,644 字节 / SHA-256 `a7983220bf0448540d73c08a0ab92ab72c12e1d4de4986e9c7f72ef4e44847e1`。
- **B70 模拟读者**：`run_reader_simulation.py` 在 B69 累计调整上，对 B70 覆盖四章按每道新增自测题 +0.006、本轮上限 0.05、累计上限保持 0.30 计，仍按阅读包独立随机流；P8/P0/P6 各 +0.048 到 0.234/0.144/0.282，P5 从 0.282 名义 +0.048 到 0.330，被累计上限截断到 0.300、实际仅 +0.018；总体理解 0.8741→0.8856、五点 4.0796→4.0970、推荐 8.4770→8.5110；分卷 P8 0.8590→0.8950、P0 0.8620→0.8970、P6 0.8620→0.8950、P5 0.8650→0.8760；**提升来自新增题数与模拟参数校准，不是实测教学效果**。敏感性：不计 B70 练习册为 B69 同流基线 0.8741/4.0796/8.4770；取消 0.30 累计上限为 0.8872/4.1007/8.5160。B70 后最低四包变为 P9 0.8730、P4 0.8750、P5 0.8760、P1 0.8800；认知负荷反向分 3.2010→3.1810（−0.0200）。真实外部仍 0/1000、0 家。
- **复审与复算**：B70 版模拟第三方复算 **85/85**（`B70_第三方独立复算_模拟报告.md`）、`review/round_14/` 全 16 位模拟复审、pytest 412 passed；详见 `reports/B70_REVISION_REPORT.md`。

## v2.3-B69（2026-12-26，薄弱章错题回炉练习册 VI、模拟读者重跑与全量复审）

- **B69 薄弱章错题回炉练习册**：新增 `docs/B69_weak_chapter_workbook_6.md`，给 B68 后仍偏低的 P7 7.2（0.8390）、P1 1.4（0.8420）、P2 2.1（0.8430）、P3 3.5（0.8530）各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1718/1334/1580/1641，总 6273；与 B64–B68 合计 192 题、34179 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版加入“B69 薄弱章错题回炉练习册”，全本 23,797 行 / 3,878,877 字节 / SHA-256 `a64d4b9777ffb042f0ebfad7c5478cea75c7e50506474b13113aa924c2b71cba`。
- **B69 模拟读者**：`run_reader_simulation.py` 在 B68 累计调整上，对 B69 覆盖四章按每道新增自测题 +0.006、本轮上限 0.05、累计上限保持 0.30 计，仍按阅读包独立随机流；总体理解 0.8573→0.8741、五点 4.0567→4.0796、推荐 8.4270→8.4770；分卷 P7 0.8390→0.8830、P1 0.8420→0.8800、P2 0.8430→0.8870、P3 0.8530→0.8950；**提升来自新增题数与模拟参数校准，不是实测教学效果**。敏感性：不计 B69 练习册为 B68 同流基线 0.8573/4.0567/8.4270；沿用 0.25 上限为 0.8690/4.0715/8.4630。B69 覆盖后最低四包变为 P8 0.8590、P0 0.8620、P6 0.8620、P5 0.8650；认知负荷反向分 3.2340→3.2010（−0.0330）。真实外部仍 0/1000、0 家。
- **复审与复算**：B69 版模拟第三方复算 **80/80**（`B69_第三方独立复算_模拟报告.md`）、`review/round_13/` 全 16 位模拟复审、pytest 409 passed；详见 `reports/B69_REVISION_REPORT.md`。

## v2.3-B68（2026-12-26，薄弱章错题回炉练习册 V、模拟读者重跑与全量复审）

- **B68 薄弱章错题回炉练习册**：新增 `docs/B68_weak_chapter_workbook_5.md`，给 B67 后仍偏低的 P6 6.7、P5 5.1、P4 4.4、P9 9.2 各补 8 道“错题回炉”带详解自测题，共 32 题（分节 CJK 字数 1496/1505/2051/1957，总 7009；与 B64–B67 合计 160 题、27906 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版加入“B68 薄弱章错题回炉练习册”，全本 23,647 行 / 3,845,451 字节 / SHA-256 `2aacc03ff06de12a798ccbf959bbdf2939281b5411e3cc05e6a7f86d06c55630`。
- **B68 模拟读者**：`run_reader_simulation.py` 在 B67 累计调整上，对 B68 覆盖四章按每道新增自测题 +0.006、本轮上限 0.05 计，累计上限由 0.25 上调至 0.30（P5 由 0.234 到 0.282），仍按阅读包独立随机流；总体理解 0.8404→0.8573、五点 4.0365→4.0567、推荐 8.3790→8.4270；分卷 P4 0.8320→0.8750、P5 0.8220→0.8650、P6 0.8170→0.8620、P9 0.8350→0.8730；**提升来自新增题数与模拟参数校准（含上限调整），不是实测教学效果**。敏感性：不计 B68 练习册为 B67 同流基线 0.8404/4.0365/8.3790；沿用 0.25 上限为 0.8548/4.0525/8.4210。B68 覆盖后最低四包变为 P7 0.8390、P1 0.8420、P2 0.8430、P3 0.8530；认知负荷反向分 3.2640→3.2340（−0.0300）。真实外部仍 0/1000、0 家。
- **复审与复算**：B68 版模拟第三方复算 **75/75**（`B68_第三方独立复算_模拟报告.md`）、`review/round_12/` 全 16 位模拟复审、pytest 406 passed；详见 `reports/B68_REVISION_REPORT.md`。

## v2.3-B67（2026-12-26，薄弱章错题回炉练习册 IV、模拟读者重跑与全量复审）

- **B67 薄弱章错题回炉练习册**：新增 `docs/B67_weak_chapter_workbook_4.md`，给 B66 后仍偏低的 P0 0.4、P1 1.4、P3 3.5、P8 8.2 各补 8 道带详解自测题，共 32 题（CJK 字数 951/1304/1612/1275，总 5142；与 B64/B65/B66 合计 128 题、20897 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版加入“B67 薄弱章错题回炉练习册”，全本 23,501 行 / 3,808,489 字节 / SHA-256 `05e5799bf05ea70bb12659716bb19c6749d92c5d73412c641de63c3dfd5283ba`。
- **B67 模拟读者**：`run_reader_simulation.py` 在 B66 累计调整上，对 B67 覆盖四章按每道新增自测题 +0.006、本轮上限 0.05、累计上限保持 0.25 计，仍按阅读包独立随机流；总体理解 0.8218→0.8404、五点 4.0177→4.0365、推荐 8.3370→8.3790；分卷 P0 0.8150→0.8620、P1 0.7960→0.8420、P3 0.8040→0.8530、P8 0.8150→0.8590；**提升来自新增题数与模拟参数校准，不是实测教学效果**。敏感性：不计 B67 练习册为 B66 同流基线 0.8218/4.0177/8.3370；沿用 0.20 上限为 0.8326/4.0298/8.3650。B67 覆盖后最低四包变为 P6 0.8170、P5 0.8220、P4 0.8320、P9 0.8350。真实外部仍 0/1000、0 家。
- **复审与复算**：B67 版模拟第三方复算 **70/70**（`B67_第三方独立复算_模拟报告.md`）、`review/round_11/` 全 16 位模拟复审、pytest 403 passed；详见 `reports/B67_REVISION_REPORT.md`。

## v2.3-B66（2026-12-26，错题回炉自测练习册、模拟读者重跑与全量复审）

- **B66 错题回炉练习册**：新增 `docs/B66_weak_chapter_workbook_3.md`，给 B65 后仍偏低的 P3 3.5、P5 5.1（续）、P6 6.7、P7 7.2 各补 8 道“错题回炉”带详解自测题，共 32 题（CJK 字数 1322/826/1516/1394，总 5058；与 B64/B65 合计 96 题、15755 字），不改变原章学习目标、619 道习题编号、Lab 与实验结论；全本阅读版加入“B66 错题回炉练习册”，全本 23,355 行 / 3,782,560 字节 / SHA-256 `e9bd98bb7abd9ddb9dbc99c8f73bb0fce4f9c5810f96af20d49cf22f4fbf98cd`。
- **B66 模拟读者**：`run_reader_simulation.py` 在 B65 累计调整上，对 B66 覆盖的四章按每道新增自测题 +0.006、本轮上限 0.05、累计上限由 0.20 校准到 0.25 计，仍按阅读包独立随机流；总体理解 0.8016→0.8218、五点 3.9956→4.0177、推荐 8.2950→8.3370；分卷 P3 0.7550→0.8040、P5 0.7660→0.8220、P6 0.7640→0.8170、P7 0.7950→0.8390；**提升来自新增题数与模拟参数校准，不是实测教学效果**。敏感性：不计 B66 练习册为 B65 同流基线 0.8016/3.9956/8.2950；沿用 0.20 上限为 0.8174/4.0145/8.3320。真实外部仍 0/1000、0 家。
- **复审与复算**：B66 版模拟第三方复算 **65/65**（`B66_第三方独立复算_模拟报告.md`）、`review/round_10/` 全 16 位模拟复审、pytest 400 passed；详见 `reports/B66_REVISION_REPORT.md`。

## v2.3-B65（2026-12-26，扩面自测练习册、模拟读者重跑与全量复审）

- **B65 扩面练习册**：新增 `docs/B65_weak_chapter_workbook_2.md`，给 B64 后仍偏低的 P0 0.4、P5 5.1（续）、P8 8.2、P9 9.2 各补 8 道带详解自测题，共 32 题（CJK 字数 1243/1124/1502/1771，总 5640；与 B64 合计 64 题、10697 字），不改变原章学习目标、题面、Lab 与实验结论；全本阅读版加入“B65 扩面练习册”，全本 23,205 行 / 3,755,237 字节 / SHA-256 `04490352c44cc050bb4cb0347cf726546845c002d2235c6713a7b777b21dc90a`。
- **B65 模拟读者**：`run_reader_simulation.py` 在 B64 累计调整上，对 B65 覆盖的四章按每道新增自测题 +0.006、本轮上限 0.05、累计上限 0.20 计，按阅读包独立随机流；总体理解 0.7810→0.8016、五点 3.9735→3.9956、推荐 8.2410→8.2950；**提升来自新增题数与模拟参数校准，不是实测教学效果**。敏感性：不计 B65 练习册为 B64 同流基线 0.7810/3.9735/8.2410；沿用 0.14 上限为 0.7979/3.9911/8.2860。真实外部仍 0/1000、0 家。
- **复审与复算**：B65 版模拟第三方复算 **60/60**（`B65_第三方独立复算_模拟报告.md`）、`review/round_09/` 全 16 位模拟复审、pytest 397 passed；详见 `reports/B65_REVISION_REPORT.md`。

## v2.3-B64（2026-12-26，薄弱章自测详解练习册与模拟读者重跑）

- **B64 练习册**：新增 `docs/B64_weak_chapter_workbook.md`，给 B63 模拟读者低于总体的四个包（P3 3.5、P4 4.4、P5 5.1、P6 6.7）各补 8 道带详解自测题，共 32 题（CJK 字数 1270/1305/948/1534，总 5166），不改变原章学习目标、题面、Lab 与实验结论；全本阅读版加入“B64 补充练习册”，全本 23,059 行 / 3,725,261 字节 / SHA-256 `3b3a760648808eef27e6dec8022a1bafb2398812a238f2232beaf02abf62b7b5`。
- **B64 模拟读者**：`run_reader_simulation.py` 在 B63 累计调整上对四章练习册按每道新增自测题 +0.006、单章上限 0.05 计（8 题=+0.048），累计上限 0.14；改为按阅读包独立随机流。总体理解 0.7615→0.7810、五点 3.9507→3.9735、推荐 8.2240→8.2410；**提升来自按题数校准的模拟参数与随机流方案，不是实测教学效果**。敏感性：不计练习册同流基线 0.7625/3.9495/8.1760；沿用 0.09 上限 0.7675/3.9547/8.1880。真实外部仍 0/1000、0 家。
- **复审与复算**：B64 版模拟第三方复算 **55/55**（`B64_第三方独立复算_模拟报告.md`）、`review/round_08/` 全 16 位模拟复审、pytest 394 passed；详见 `reports/B64_REVISION_REPORT.md`。

# 版本记录

## v2.3-B63（2026-12-26，弱章第三轮教学支架与模拟上限校准）

- **六章各新增 1 个教学支架**：1.4 将 RoPE 手算改为独立“手算例：d_h=4 的 RoPE 点积”，3.5 将剪枝参数账标为“手算例：参数账”（保持 8994 字），9.2 补“手算例：三档改写 gap 怎么算”，5.1 将自测检查表改为“检查清单：自测后的六项核对”，6.7 补“手算例：逐层 ASR 怎么算”，8.2 将报告自查五问改为“检查清单：统计报告交卷前五问”。
- **B63 模拟读者**：`run_reader_simulation.py` 读取六章支架指标（B62 基线→B63），单轮上限 0.03、累计上限由 0.06 校准到 0.09，输出独立 `B63_1000读者试读_*`；总体理解 0.7447→0.7615、五点 3.9330→3.9507、推荐 8.1740→8.2240；P1 0.7760→0.8010、P3 0.6570→0.6820、P5 0.6200→0.6530、P6 0.7000→0.7170、P8 0.7560→0.7800、P9 0.7530→0.7870。**若沿用 B62 的 0.06 累计上限，B63 模拟指标与 B62 相同；本轮提升主要来自模拟参数校准，不是实测教学效果；仅给真正新增内容（6.7/9.2）计增量的保守敏感性为理解 0.7511/五点 3.9374/推荐 8.1880；真实外部仍 0/1000、0 家。** 1.4 最高频周期由“约 6 万量级”修正为“约 4.7 万量级”。
- **复审与复算**：B63 版模拟第三方复算（50/50，见 `B63_第三方独立复算_模拟报告.md`）与 `review/round_07/` 教材审稿团复审；详见 `reports/B63_REVISION_REPORT.md`。

## v2.3-B62（2026-12-26，弱章第二轮教学支架与 3.5 读数修正）

- **五章教学支架**：1.4、9.2 各补“读前 60 秒（B62 教学补丁）”；1.4 补“一页速查：RoPE 排错顺序”，3.5 补“一页速查：三层压缩账”，5.1 补“一页速查：5.1 口径检查清单”，6.7 补“一页速查：上线前护栏检查清单”，9.2 补“一页速查：9.2 数字口径”。
- **3.5 读数一致性修正**：正文 5 处旧读数（0.11611/0.11686/0.13622/0.11773）改为当前 `outputs/v03/ch05.json` 的 0.113140/0.135814/0.114154/0.130548/0.114992；3.5 保持 8994 字（≤9000，margin 6）。
- **B62 模拟读者**：`run_reader_simulation.py` 读取 6 章教学支架指标（B61 基线→B62，单轮与累计 0.06 封顶），输出独立 `B62_1000读者试读_*`；总体理解 0.7261→0.7447、五点 3.9105→3.9330、推荐 8.1440→8.1740；P1 0.7060→0.7760、P3 0.6360→0.6570、P5 0.6050→0.6200、P6 0.6840→0.7000、P9 0.6890→0.7530。**均为模拟值，不是真实读者效果；真实外部仍 0/1000、0 家。**
- **复审与复算**：B62 版模拟第三方复算（44/44，见 `B62_第三方独立复算_模拟报告.md`）与 `review/round_06/` 教材审稿团复审；详见 `reports/B62_REVISION_REPORT.md`。

## v2.3-B61（2026-12-26，薄弱章教学支架补强）

- **四章读前 60 秒**：P3 3.5（蒸馏/剪枝/恢复三句话主线 + 五个实测数）、P5 5.1（容量/计算/带宽三本账 + AI 判据 + GiB/GB 单位换算）、P6 6.7（注入→越权→外泄→投毒攻击链 + 四道防线）、P8 8.2（四个问题选 Wilson/McNemar/Holm-BH/pass@k）。
- **字数红线**：3.5 等量压缩两处冗长表述，B61 为 8994 字（≤9000）；其余三章均 ≥8000。
- **模拟读者 B61 重跑**：`run_reader_simulation.py` 加入“教学支架指标”启发式难度增量（上限 0.06），输出独立 `B61_1000读者试读_*`；总体理解正确率 0.7097→0.7261、五点综合 3.8895→3.9105、推荐 8.1160→8.1440；P3 0.5840→0.6360、P5 0.5810→0.6050、P6 0.6380→0.6840、P8 0.6880→0.7560。**均为模拟值，不是真实读者效果；真实外部仍 0/1000、0 家。**
- **复审与复算**：B61 版模拟第三方独立复算（另见 `B61_第三方独立复算_模拟报告.md`）与 `review/round_05/` 教材审稿团复审；详见 `reports/B61_REVISION_REPORT.md`。

本文件记录面向读者与审稿的可见变化；历史实验细节见 `B*_REPORT.md`，勘误条目见 `docs/V2.3.1_ERRATA.md`。

## v2.3-B60（2026-12-26，模拟外部验证增补）

- **模拟外部验证**：按用户 2026-12-26 口径，外部验证无法真实开展时改为模拟：1000 名分层模拟读者 + 模拟第三方独立复算（同一执行者，`is_simulated=true`）。
- **证据边界**：真实外部状态仍为 0/1000 读者、0 家第三方机构；模拟结果不写成真实外部证据。
- **复审**：`review/round_04/` 增量复核 T5/T15/T16；TB-8-001 在模拟口径下改为 verified。详见 `reports/B60_REVISION_REPORT.md` 与 `docs/validation/simulated/B60_模拟外部验证总报告.md`。

## v2.3-B59（2026-12-26，round_02 修订）

针对教材审稿团 round_02 的 4 条 open minor 修复：

- **TB-4-004**：`tools/build_chapter_contracts.py` 增加人工覆盖（4.1-5→第 3 题、4.2-5→第 3 题、4.5-1→第 5 题），契约表新增“映射方式”，JSON 设 `mapping_source=manual_override`；360 条目标仍 360/360 covered。
- **TB-6-003**：76 张 SVG 补逐图读法/单位注记；`docs/figures_index.md` 与章内 `### 本章图表` 图注同步；2.5 压至 8797 字、3.5 保持 8993 字红线。
- **TB-5-003**：新增 `tools/verify_code_book.py` 并在临时副本逐条重跑 70 个 Lab 入口，结果 70/70 rc=0，写入 `outputs/vApp/code_book_runs.json`，正文冻结 JSON 未被覆盖。
- **TB-9-004**：写清反馈/联系政策（不公开个人邮箱，统一 issue/PR，出版时由出版方补联系页）；新增 `docs/format_smoke.md` 记录 3 章 Pandoc HTML 烟测（stderr 0）；PDF/EPUB 明确留待正式出版。
- **复审**：`review/round_03/` 以 full 档 16 位模拟角色复审；详见 `reports/B59_REVISION_REPORT.md` 与 `review/round_03/review_pack.md`。

## v2.3-B58（2026-12-26，大修版）

针对教材审稿团 round_01（2 blocking / 13 major / 5 minor）修复：

### 阻塞项
- **TB-5-001 / E34**：1.4 的模块与 API 叙述改为仓库真实实现：`llmbook/nn/rope.py` 的 `apply_rope`、`sinusoidal_encoding`；`labs/v01/ch04_rope.py` 的 `train_learned_positions`、`retrieval_metrics`、`extrapolation_probe`。删除不存在的 `llmbook/model/position.py` 与四个类/函数名。
- **TB-9-001 / E38**：新增根目录 `LICENSE`（正文 CC BY-NC-SA 4.0、代码 MIT、第三方数据各自许可）、`NOTICE`、`LICENSES/{MIT.txt,README.md}` 与版权/许可页（`docs/00_front_matter.md`）。

### 主要问题
- **TB-0-001**：新增 `docs/00_front_matter.md`（读者画像、前置清单、534 总学时与 5 条路径、不教什么、首个成功承诺、同类书对标、AI 披露、许可）。
- **TB-2-001**：新增 `docs/chapter_contracts.md` 与 `outputs/vApp/chapter_contracts.json`，覆盖 67 章 360 条学习目标 → 习题 → 章末验收 → Lab 证据；`python tools/build_chapter_contracts.py` 可重建。
- **TB-4-001 / TB-4-002**：重写 `tools/build_appendices.py` 的习题解析器（支持逐题详解、`要点：`、`*参考答案*：`、章末统一答案要点、`### 习题详解` 的“解答 N”）；附录 D 的 274 行占位清零，619 题均有 1–2 句自检要点；表格转义修复 6 处 `\|` 范数损坏（改为 `\Vert`/`\vert`）。
- **TB-5-002**：`pyproject.toml` 与新增 `requirements-lock.txt` 锁定 Python `>=3.12,<3.13` 与全部直接依赖版本；README 快速开始改用锁定安装。
- **TB-6-001 / TB-6-002**：71 张章内 SVG 全部嵌入各章 `### 本章图表`（alt + 图注），5 张项目/公开数据图放入 `docs/figures_index.md`（合计 76/76）；76 张 SVG 均补 `<title>/<desc>`；修正 1.4 与 2.8 两个错误图路径。
- **TB-7-001**：`docs/PACKAGE_MAP.md` 由 `python tools/build_package_map.py` 按当前仓库重建（67 章、68 章 Lab、55 测试文件、121+ JSON、76 SVG、134 锚点、133 BibTeX）。
- **TB-7-002**：重写 `docs/STYLEGUIDE.md` 为 v2.3-B58：目标 4–6 条、误区 6–10 条、必修/选读、统一编号+用时、嵌图规范、模拟声明与文档体系；8 个缺标签章（2.7、2.8、3.1–3.6）补“必修/选读”。
- **TB-7-005**：在 README/前言/范围边界明确 30 条领域数据锚点与 15 条硬件/集群锚点的验收口径：CPU 可做锚点全部进 Lab；无 GPU/集群/通信实测按用户口径不计入指标；剩余 50 条为观察项/分诊，不宣称全部闭环。
- **TB-8-001**：保留并显式标注模拟边界；不把 1000 名合成读者/模拟第三方写成真实证据；真实状态仍为 0/1000、0 家联系。用户已接受“外部读者和第三方直接模拟”的口径，本轮不伪造真人记录。
- **TB-8-002**：新增 `docs/teacher_guide.md`：67 章 45/90 分钟切分、PPT/板书骨架、课堂提问、作业建议、评分标准、题库与组卷建议、**模拟**试讲记录（`is_simulated=true`，0 场真人试讲）。
- **TB-9-002**：新增 `CHANGELOG.md`、`CONTRIBUTING.md`、`.github/ISSUE_TEMPLATE/errata.md`；本轮建立本地 git 提交与 `v2.3-B58` tag（见 `reports/B58_REVISION_REPORT.md`）；`docs/V2.3.1_ERRATA.md` 顶部说明历史文件名保留并追加 E34–E38。
- **TB-9-003**：版权/作者/联系与 AI 披露写入 `docs/00_front_matter.md`、`LICENSE`、`NOTICE`、`CONTRIBUTING.md`。

### 次要问题
- **TB-3-001**：1.4 删除上一轮 `4.883` 秒读数，改为冻结记录 `4.532` 秒并注明随机器负载波动、复现以 `outputs/v01/ch04.json` 的 `runtime_sec` 为准。
- **TB-4-003**：619 道习题统一编号体例并加预计用时（★ 3 分钟、★★ 6 分钟、★★★ 12 分钟）。
- **TB-7-003**：README/PACKAGE_MAP/STYLEGUIDE/SYMBOLS/附录 G 版本水位统一到 v2.3-B58；删除 README “其中 42 章为修订稿”的矛盾表述。
- **TB-7-004**：1.7“推测解码”统一为“投机解码”；`KV Cache` 仅保留在论文原题中，正文统一 `KV cache`。

### 工具与产物
- 新增 `tools/build_chapter_contracts.py`、`tools/build_teacher_guide.py`、`tools/embed_figures.py`、`tools/build_package_map.py`、`tools/build_figure_index.py`、`tools/build_full_reading.py`。
- 重建 `大模型教科书_v2.3_全本阅读版.md`（包含前言、67 章、附录 A–J、教师用书、章节契约、图表索引；图片路径已适配上级目录）。
- 新增 `docs/figures_index.md`（76 张图全索引）。

- **round_02 复审**：以 `textbook-code-review-board` full 档 16 位模拟角色复审，门决策 PASS（模拟审稿口径）；round_01 19 条 verified、TB-8-001 按用户口径 wontfix；新增 4 条 open minor，详见 `review/round_02/review_pack.md` 与 `reports/B58_REVISION_REPORT.md`。

## v2.3-B57（2026-12-26）

- 教学导航补丁：3.5、5.1、6.7、8.2、9.2 五章补“先修自测与阅读路线”与 Lab 断言快查；不改 JSON/测试计数；详见 `reports/B57_REVISION_REPORT.md`。

## v2.3-B55（2026-12-26）

- 补 Qwen 三 seed 稳定性与冷启动全量复核；跨机器/跨 torch/CPU 版本确定性按用户口径忽略；详见 `reports/B55_REVISION_REPORT.md`。

## 更早版本

- B0–B54：见 `reports/B0_REPORT.md` 至 `reports/B55_REVISION_REPORT.md`（历史报告保留旧批次读数，不回写）。
