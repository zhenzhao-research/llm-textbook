# 完整报告 — 大模型教科书 GitHub 发布版（v2.3-B72-E1）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_19 ｜ 版本：2.3-B72-E1 ｜ 范围：GitHub 发布版（原 commit ed072aa；README、许可、第三方数据、CI、Release 资产与发布声明）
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
| TB-9-001 | major | verified | T9 | requirements-lock.txt、pyproject.toml | 按 README 新建干净环境只装 requirements-lock 后，pytest 收集失败（缺 peft/transformers/scikit-learn/pandas 等；pandas 的 parquet 读取还缺 pyarrow）；与 README“415 项通过”承诺不一致。 | EV-9-001 | 把测试/前沿 Lab 所需依赖锁进 requirements-lock.txt 与 pyproject.toml，README 依赖说明同步；复验依赖屏蔽模拟收集通过。 |
| TB-9-002 | major | verified | T13 | dist/大模型教科书_v2.3-B72-E1_电子教学版_20261227.zip | E1 Release zip 内 README_构建说明.md 写旧 book_e1.tex 哈希 cc5bb221...（实际 5daedffd...），内附 build_publication.py 也是旧快照 7d642328...（仓库版 025e222d...）；发布前需重打包并更新所有 zip/SHA 引用。 | EV-9-002 | 更新 staging 内 README_构建说明.md 哈希与构建脚本；重打 zip；更新 SHA256SUMS.txt、顶层 SHA 文件、release notes、README 与清单。 |
| TB-9-003 | major | verified | T15 | LICENSE、NOTICE | LICENSE 适用路径仍写 B*_REPORT.md，漏 book/、reports/、publication/、outputs/、legal/；NOTICE 版本仍 v2.3-B58；public 发布前必须把许可范围与版本号改准确。 | EV-9-003 | 更新 LICENSE 适用目录（含 book/、reports/、publication/、outputs/、legal/ 与 publication/*.py MIT）与 NOTICE 版本为 v2.3-B72-E1；同步 E1 zip 内许可文件。 |
| TB-9-004 | minor | verified | T1/T7 | README.md:46；book/README.md:8 | README 只写 GitHub 版全本 SHA bdeb，未解释与交付包/审稿记录的规范版 063adc 的差异；读者可能以为两个版本内容不同。 | EV-9-004 | 在 README 阅读入口加一句：仅 2 行合并说明与 76 张图相对路径不同，章节正文一致。 |
| TB-9-005 | minor | verified | T15 | CONTRIBUTING.md | 未写贡献者入站许可（PR 提交按 MIT/CC BY-NC-SA 4.0 进入仓库）。 | EV-9-005 | 在 CONTRIBUTING 增加“贡献许可”段：代码 MIT、文档 CC BY-NC-SA 4.0；第三方内容不得提交。 |
| TB-9-006 | minor | verified | T3/T6 | requirements-lock.txt:1；README.md:26-32 | requirements-lock 头部仍写 v2.3-B58；README 依赖说明不全。 | EV-9-006 | 更新 requirements-lock 头部为 v2.3-B72-E1；README 依赖句补齐 pandas/scikit-learn/transformers/peft/huggingface_hub（并注明 pyarrow 用于 parquet）。 |
| TB-9-007 | minor | verified | T11 | data/open/prompt_injections/DATA_CARD.md | 上游许可 metadata 冲突（Apache-2.0 vs CC-BY-4.0），数据卡说再分发前应确认，但仓库直接分发 parquet；缺明确保守分发与移除通道。 | EV-9-007 | 在 DATA_CARD 与 data/open/README 增加：本仓库按更严格的 CC BY 4.0 署名要求分发（保留 SOURCE_CARD），权利人异议时经 Issue/私密渠道联系后移除；不改数据内容。 |
| TB-9-008 | minor | verified | T13 | publication/README.md、publication/convert_svgs.py | convert_svgs.py 依赖 playwright 与 /usr/local/bin/chromium，publication README 未说明这是可选依赖。 | EV-9-008 | 在 publication/README 的 convert_svgs 行与“编译 PDF”前加可选依赖说明；不纳入基础 requirements-lock。 |
| TB-9-009 | minor | verified | T7/T16 | review/README.md、docs/PACKAGE_MAP.md | round_19 未加入 review 索引与 package map（当前仍写 round_18）。 | EV-9-009 | 更新 review/README 与 PACKAGE_MAP 生成器为 round_01–round_19；说明 round_19 审 GitHub 发布版。 |
| TB-9-010 | minor | verified | T6 | docs/README_DETAILED.md、CHANGELOG.md | 详细记录仍只写规范版 063adc；建议顶部注明 GitHub book/ 为 bdeb 且仅路径/仓库名差异。 | EV-9-010 | 在 docs/README_DETAILED 顶部说明加 bdeb/063adc 关系；CHANGELOG 顶部加一句 GitHub 版说明。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-9-001 | TB-9-001 | command_output | requirements-lock.txt:3-10; pyproject.toml:9-16; tests/test_b49_compression_pilot.py:13 | 用 meta_path 屏蔽 peft/transformers/sklearn/pandas 模拟只装 requirements-lock 的干净环境：pytest --collect-only 报 ERROR tests/test_b48_leaderboards_pilot.py、tests/test_b49_compression_pilot.py；ModuleNotFoundError: peft；405 tests collected, 2 errors。 | T16（模拟） |
| EV-9-002 | TB-9-002 | command_output | dist/大模型教科书_v2.3-B72-E1_电子教学版_20261227.zip :: 04_构建脚本与源/work_publish/README_构建说明.md | zip 内 README_构建说明.md 写 book_e1.tex SHA-256 cc5bb221...，包内实际 book_e1.tex SHA-256 5daedffd...；zip 内 build_publication.py SHA-256 7d642328...，仓库 publication/build_publication.py 为 025e222d...。 | T16（模拟） |
| EV-9-003 | TB-9-003 | text_quote | LICENSE:7,16,22-24; NOTICE:1 | LICENSE 第 7 行适用文件仍写 B*_REPORT.md，未列 book/、reports/、publication/、outputs/、legal/；NOTICE 第 1 行版本仍为“大模型教科书（v2.3-B58）”。 | T16（模拟） |
| EV-9-004 | TB-9-004 | text_quote | README.md:46; book/README.md:8; review/round_18/review_manifest.json | README 写 GitHub 版全本 SHA-256 bdeb1641...；round_18 manifest 与交付包写规范版 063adc7b...；book/README 已解释仅 2 行说明与 76 张图路径差异，README 首页未解释。 | T16（模拟） |
| EV-9-005 | TB-9-005 | text_quote | CONTRIBUTING.md:1-40 | CONTRIBUTING 只写“引用他人材料请注明来源与许可”，未声明 PR/贡献按何许可进入仓库（代码 MIT / 文档 CC BY-NC-SA 4.0）。 | T16（模拟） |
| EV-9-006 | TB-9-006 | text_quote | requirements-lock.txt:1; README.md:26-32 | requirements-lock.txt 头部仍写“大模型教科书 v2.3-B58 冻结环境”；README 依赖句只列 numpy/scipy/sympy/matplotlib/torch，未提 pandas/scikit-learn/transformers/peft 等。 | T16（模拟） |
| EV-9-007 | TB-9-007 | text_quote | data/open/prompt_injections/DATA_CARD.md:4; data/open/prompt_injections/SOURCE_CARD.md:20-21 | 上游数据卡 YAML 顶层 license: apache-2.0，dataset_info.license: cc-by-4.0；DATA_CARD 写“若需再分发或商用，应先向上游确认许可”，但仓库当前包含 train/test parquet。 | T16（模拟） |
| EV-9-008 | TB-9-008 | text_quote | publication/README.md:14; publication/convert_svgs.py:5,18 | convert_svgs.py 使用 playwright.sync_api 且硬编码 /usr/local/bin/chromium；publication/README 只写“辅助脚本”，未列 playwright/Chromium 可选依赖。 | T16（模拟） |
| EV-9-009 | TB-9-009 | text_quote | review/README.md; docs/PACKAGE_MAP.md:19; tools/build_package_map.py:67 | review/README 仍写“当前版本：round_18”；PACKAGE_MAP 写“round_01–round_18”；新增 round_19 后未索引。 | T16（模拟） |
| EV-9-010 | TB-9-010 | text_quote | docs/README_DETAILED.md:1-3; CHANGELOG.md:12 | docs/README_DETAILED 与 CHANGELOG 仍以规范版全本 SHA 063adc7b... 为口径；未说明 GitHub book/ 版为 bdeb1641...（仅 2 行说明与图路径差异）。 | T16（模拟） |
| EV-9-011 | TB-9-001 | command_output | 全仓测试与 lint | 2026-12-27 复验：pytest 415 passed in 121.82s；lint_chapters 6/6；lint_frontier 1550/1550；lint_specs 13/13；pytest --collect-only（屏蔽可选 llama_cpp/playwright）415 tests collected。 | T16（模拟） |
| EV-9-012 | TB-9-001 | text_quote | requirements-lock.txt、pyproject.toml | 冻结依赖新增 pandas==2.2.3、scikit-learn==1.10.0、transformers==4.57.6、peft==0.22.0、huggingface_hub==0.36.0、safetensors==0.8.0、tokenizers==0.22.2、pyarrow==27.0.0；静态扫描 tests/llmbook/labs 的第三方导入，除可选 llama_cpp 外无缺项。 | T16（模拟） |
| EV-9-013 | TB-9-002 | command_output | E1 Release zip 与 staging | 最终 E1 zip 重打：39,183,230 字节，SHA-256 727143f7788be0820e7d12dfe94e79fcec498bffebb25b5f2d26b0d9e8745491；包内 96 个文件 SHA256SUMS 校验全 OK；README_构建说明.md 写 book_e1.tex SHA 5daedffd...；build_publication.py SHA d6de5ad190be...。 | T16（模拟） |
| EV-9-014 | TB-9-003 | text_quote | LICENSE、NOTICE | LICENSE SHA 3c378598...，已列 book/、reports/、publication/、outputs/、legal/、AI_GENERATION_DISCLOSURE.md 与 publication/*.py MIT；NOTICE SHA 2084565c...，版本 v2.3-B72-E1，含非隶属/第三方数据声明。 | T16（模拟） |
| EV-9-015 | TB-9-007 | text_quote | data/open/prompt_injections/DATA_CARD.md、data/open/README.md | 已写：上游 Apache-2.0/CC-BY-4.0 冲突照录不改判，本仓库按更严格 CC BY 4.0 署名口径分发、保留原卡、不商用、权利人异议即移除；DATA_CARD 与 README 均更新。 | T16（模拟） |
| EV-9-016 | TB-9-004..010 | text_quote | README.md、CONTRIBUTING.md、publication/README.md、review/README.md、docs/PACKAGE_MAP.md、docs/README_DETAILED.md、CHANGELOG.md、legal/round_01/ | README 说明 bdeb/063adc 差异与依赖；CONTRIBUTING 含贡献许可；publication/README 含可选依赖；review/README 19 轮并索引 round_19；PACKAGE_MAP 列 round_01–round_19 与 legal/；README_DETAILED 顶部说明；CHANGELOG 增 GitHub 发布结构记录；legal/round_01 32 席报告与 legal_decision 已生成。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-9-001 [major] 按 README 新建干净环境只装 requirements-lock 后，pytest 收集失败（缺 peft/transformers/scikit-learn/pandas 等；pandas 的 parquet 读取还缺 pyarrow）；与 README“415 项通过”承诺不一致。（分歧：no）
- TB-9-002 [major] E1 Release zip 内 README_构建说明.md 写旧 book_e1.tex 哈希 cc5bb221...（实际 5daedffd...），内附 build_publication.py 也是旧快照 7d642328...（仓库版 025e222d...）；发布前需重打包并更新所有 zip/SHA 引用。（分歧：no）
- TB-9-003 [major] LICENSE 适用路径仍写 B*_REPORT.md，漏 book/、reports/、publication/、outputs/、legal/；NOTICE 版本仍 v2.3-B58；public 发布前必须把许可范围与版本号改准确。（分歧：no）
- TB-9-004 [minor] README 只写 GitHub 版全本 SHA bdeb，未解释与交付包/审稿记录的规范版 063adc 的差异；读者可能以为两个版本内容不同。（分歧：no）
- TB-9-005 [minor] 未写贡献者入站许可（PR 提交按 MIT/CC BY-NC-SA 4.0 进入仓库）。（分歧：no）
- TB-9-006 [minor] requirements-lock 头部仍写 v2.3-B58；README 依赖说明不全。（分歧：no）
- TB-9-007 [minor] 上游许可 metadata 冲突（Apache-2.0 vs CC-BY-4.0），数据卡说再分发前应确认，但仓库直接分发 parquet；缺明确保守分发与移除通道。（分歧：no）
- TB-9-008 [minor] convert_svgs.py 依赖 playwright 与 /usr/local/bin/chromium，publication README 未说明这是可选依赖。（分歧：no）
- TB-9-009 [minor] round_19 未加入 review 索引与 package map（当前仍写 round_18）。（分歧：no）
- TB-9-010 [minor] 详细记录仍只写规范版 063adc；建议顶部注明 GitHub book/ 为 bdeb 且仅路径/仓库名差异。（分歧：no）

## 6. 指标

- 目标覆盖率：N/A（0/0）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
