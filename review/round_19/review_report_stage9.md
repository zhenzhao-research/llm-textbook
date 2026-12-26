# 一页摘要 — 大模型教科书 GitHub 发布版（v2.3-B72-E1）（Stage 9 门）

> **模拟审稿 · 非正式审稿结论** — 本页由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

- 轮次：round_19 ｜ 配置：full ｜ 教材类型：self-study
- 学科包：cs_code.md
- 生成日期：2026-12-27
- **门决策（模拟）：PASS**

## 问题计数

- 问题总数：10（blocking 0 / major 3 / minor 7 / polish 0 / question 0）
- 未关闭：blocking 0 / major 0 / minor 0 / polish 0 / question 0
- 证据条数：16

## Top 5 阻断 / 重点问题

| ID | 严重度 | 状态 | 位置 | 问题 | 证据 |
|---|---|---|---|---|---|
| TB-9-001 | major | verified | requirements-lock.txt、pyproject.toml | 按 README 新建干净环境只装 requirements-lock 后，pytest 收集失败（缺 peft/transformers/scikit-learn/pandas 等；pandas 的 parquet 读取还缺 pyarrow）；与 README“415 项通过”承诺不一致。 | EV-9-001 |
| TB-9-002 | major | verified | dist/大模型教科书_v2.3-B72-E1_电子教学版_20261227.zip | E1 Release zip 内 README_构建说明.md 写旧 book_e1.tex 哈希 cc5bb221...（实际 5daedffd...），内附 build_publication.py 也是旧快照 7d642328...（仓库版 025e222d...）；发布前需重打包并更新所有 zip/SHA 引用。 | EV-9-002 |
| TB-9-003 | major | verified | LICENSE、NOTICE | LICENSE 适用路径仍写 B*_REPORT.md，漏 book/、reports/、publication/、outputs/、legal/；NOTICE 版本仍 v2.3-B58；public 发布前必须把许可范围与版本号改准确。 | EV-9-003 |

## 关口条件（gate_runner.py）

- PASS — `manifest_complete`: OK
- PASS — `evidence_complete`: OK
- PASS — `code_runnable`: ok 68 | failed 0 | missing 0 | stale 0

## 指标

- 目标覆盖率：N/A（0/0）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。