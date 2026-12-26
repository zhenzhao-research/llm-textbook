# B60 增补报告：模拟外部验证与口径闭环（大模型教科书 v2.3-B60）

日期：2026-12-26  
范围：按用户 2026-12-26 指令“外部验证不了。你就模拟外部验证。”，完成并登记模拟外部验证（1000 名模拟读者 + 模拟第三方独立复算），把 B56 版模拟材料刷新到 B60 当前状态，建立 round_04 增量复核，并同步书内外口径。**真实外部状态不变：0/1000 真实读者、0 家真实第三方机构。**

## 1. 结论摘要

- **模拟外部验证已完成（非真实）**：1000 名模拟读者（1000/1000 合成，全部 `is_simulated=true`）与 B60 版模拟第三方独立复算（同一执行者，**35/35 自动检查通过**，`all_passed=true`）。
- **TB-8-001 在模拟口径下闭环**：round_03 的唯一 `wontfix`（真实外部验证缺失）在 `review/round_04` 中记为 `verified`，verification 明确写出模拟材料与“真实仍 0/1000、0 家”；round_03 历史记录不改写。
- **工程验证**：模拟第三方脚本实跑 `pytest` **391 passed**；`lint_specs` 13/13；`lint_frontier` 1550/1550；`lint_chapters` 6/6；`audit_readings` 101/101（旧值 18/18）；`audit_depth` PASS；`audit_open_data` 4/4；输出 JSON 122、测试文件 55。
- **审稿包校验**：`validate_pack review/round_04` → 0 error / 0 warning；issues 1（major 1，TB-8-001，模拟口径 verified）；objectives 360/360 covered；code examples 70/70 ok；门决策 **PASS（模拟审稿口径，增量复核）**。
- **版本对应**：书稿/代码快照 commit `879b567`，tag `v2.3-B60`；全本阅读版 `大模型教科书_v2.3_全本阅读版.md`（22,815 行、1,953,295 字节脚本口径、SHA-256 `a41102f728b3a694aaa5ba63722aec963f720fa7f4096a82621a498a7a51a99f`）。

## 2. 交付内容

### 2.1 模拟外部验证（`docs/validation/simulated/`）

| 文件 | 内容 |
|---|---|
| `run_reader_simulation.py` | 1000 名分层模拟读者生成脚本；种子 20261226，重跑结果与 B56 一致 |
| `1000读者试读_模拟数据.csv` | 1000 行；10 阅读包 × 100 人，每包 5 类角色各 20；每行 `is_simulated=true` |
| `1000读者试读_模拟摘要.json` | 总体/分包/分角色/先修暴露汇总，2000 次 bootstrap 95% CI |
| `1000读者试读_模拟报告.md` | 模拟设计、总体结果、分卷分角色结果、薄弱点与边界 |
| `run_third_party_replication.py` | B60 版模拟第三方复算：哈希、HC3 计数与切分、B53–B55 指标/汇总、FPR/协议、B59/B60 教材状态、pytest 与 7 项门禁 |
| `B60_第三方独立复算_模拟结果.json` | 35 项自动检查，35/35 通过，顶层 `is_simulated=true` |
| `B60_第三方独立复算_模拟报告.md` | 范围、结论、关键哈希、逐项检查、门禁日志、限制 |
| `B60_模拟外部验证总报告.md` | B60 模拟外部验证总报告（做了什么、读者结果、第三方结果、能/不能证明什么、复现命令） |
| `README.md` | B60 模拟目录说明：与 B56 的关系、文件清单、结果摘要、诚实边界、复现命令 |

保留的 B56 历史文件（不删除、不混作 B60 结果）：`B56_外部验证模拟总报告.md`、`第三方独立复算_模拟结果.json`（27/27）、`第三方独立复算_模拟报告.md`。

**模拟读者结果（与 B56 一致，非真实）**：理解正确率 0.7097（95% CI [0.6994, 0.7200]）；五点综合 3.8895 [3.8767, 3.9023]；推荐意愿 8.1160 [8.0500, 8.1830]；可出版 3.8400；信任 4.0940；边界诚实 4.2890；认知负荷反向 3.4190；Lab 可跑 3.8080；平均错误 0.1680；平均用时 51.55 分钟。较难模拟包：P3（3.5，0.5840）、P5（5.1，0.5810）、P6（6.7，0.6380）、P8（8.2，0.6880）。

**模拟第三方复算（B60）**：在 B52–B55 原检查之上，新增全本书稿 SHA-256（与 B60 全本一致）、`b60_code_book_runs_70_of_70`（70/70）、`b60_chapter_contracts_360_goals`（67 章 / 360 目标 / 619 习题 / 3 条人工覆盖）、`b60_objective_matrix_360_covered`（360/360）、`b60_round03_issues_closed`（24 条：23 verified + 1 wontfix）、`b60_round04_tb8001_simulated_closure`、`b60_figure_reading_notes`（76 索引 / 71 图注）、`b60_simulated_readers_1000_labelled`（1000 行全 `is_simulated=true`）。未做：重新训练、重新推理、跨机器/跨 torch-CPU 版本复算、模型许可法律意见。

### 2.2 增量复核（`review/round_04/`）

- `review_pack.md`：Stage 8 增量复核，配置 `standard`，3 位模拟角色（T5 冷读者/试读验证、T15 版权与出版合规、T16 元审稿人）；门决策 PASS（模拟口径）。
- `issue_log.csv`：仅 TB-8-001，状态 `verified`，verification 指向 `B60_模拟外部验证总报告.md`、1000 行模拟数据、B60 模拟第三方结果（实跑 `all_passed=true`），并写明真实外部仍 0/1000、0 家。
- `errata_log.csv`：E34–E43（E43 为 B60 模拟外部验证增补）。
- `objective_matrix.csv`、`code_book_map.csv`、`term_sheet.csv`：沿用 round_03（B60 未改正文/习题/契约）。

### 2.3 水位与文档同步

- `pyproject.toml`（2.3.60）、`README.md`、`CHANGELOG.md`、`docs/00_front_matter.md`、`docs/STYLEGUIDE.md`、`docs/SYMBOLS.md`、`docs/V2.3.1_ERRATA.md`（追加 E43）、`docs/validation/README.md`、`docs/validation/simulated/README.md`。
- 构建脚本（版本水位/报告引用）：`tools/build_appendices.py`、`tools/build_chapter_contracts.py`、`tools/build_full_reading.py`、`tools/build_package_map.py`、`tools/build_teacher_guide.py`。
- 不覆盖历史：B59 报告、round_03、B56 模拟报告与旧版复算结果保留；round_03 的 TB-8-001 仍为 `wontfix`。

## 3. 能得出与不能得出的结论

**能得出（仅限模拟与自洽）**：
- 模拟读者与模拟第三方流程可复现、数据字段完整、全部标 `is_simulated=true`，脚本实跑 35/35 通过。
- 教材当前交付状态（全本哈希、70/70 Lab、360/360 目标覆盖、round_03 24 条关闭、round_04 TB-8-001 模拟关闭、76/71 图读法、1000 模拟读者标记）与登记值一致。
- 在用户口径下，“外部验证做不了就模拟”的要求已落地为可审计、可复现的材料与增量复核记录。

**不能得出**：
- 不能写“已完成 1000 名真实外部读者试读”“真实读者评分 8.1/10”。
- 不能写“已通过真实第三方独立复算”“独立机构确认可复现”。
- 不能把模拟材料当正式出版审稿、三审三校或对外宣传的真实外部有效性证据。
- 真实外部验证仍为 0/1000 读者、0 家机构；TB-8-001 的关闭只在模拟口径成立。

## 4. 复现与后续

```bash
cd 大模型教科书_B0
python docs/validation/simulated/run_reader_simulation.py
python docs/validation/simulated/run_third_party_replication.py
python ~/.doubao/agent_mode/workspace/.user_skills/textbook-code-review-board/scripts/validate_pack.py review/round_04
```

若未来获得真实外部读者数据或独立机构报告：新建 `docs/validation/real_*` 或后续版本批次，不覆盖、不混入 `simulated/`；届时再用真实证据重评 TB-8-001，而不是回写本轮模拟记录。