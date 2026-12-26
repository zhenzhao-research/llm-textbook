# 一页摘要 — 大模型教科书 GitHub 发布版（v2.3-B72-E1）（Stage 9 门）

> **模拟审稿 · 非正式审稿结论** — 本页由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

- 轮次：round_21 ｜ 配置：full ｜ 教材类型：self-study
- 学科包：cs_code.md
- 生成日期：2026-12-27
- **门决策（模拟）：PASS**

## 问题计数

- 问题总数：3（blocking 0 / major 1 / minor 2 / polish 0 / question 0）
- 未关闭：blocking 0 / major 0 / minor 0 / polish 0 / question 0
- 证据条数：6

## Top 5 阻断 / 重点问题

| ID | 严重度 | 状态 | 位置 | 问题 | 证据 |
|---|---|---|---|---|---|
| TB-9-001 | major | verified | LICENSE:7、22；NOTICE:5；CITATION.cff:22-24；data/scaling_points_chinchilla.csv；data/scaling_published_coefficients.csv | LICENSE 第 1 节只列 data/ 下的文档与数据卡，第 3 节只列 data/open/ 第三方数据集；仓库实际跟踪的 data/scaling_points_chinchilla.csv（245 行含表头）与 data/scaling_published_coefficients.csv（16 行）没有明确许可归属，使用者无法判断适用 CC BY-NC-SA 4.0、MIT 还是上游原许可；NOTICE 与 CITATION 也仅指向 data/open/。公开开源前需要补全数据许可与上游署名口径。 | EV-9-001 |

## 关口条件（gate_runner.py）

- PASS — `manifest_complete`: OK
- PASS — `evidence_complete`: OK
- PASS — `code_runnable`: ok 68 | failed 0 | missing 0 | stale 0

## 指标

- 目标覆盖率：N/A（0/0）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。