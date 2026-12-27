# 一页摘要 — 大模型教科书 v2.3-E1 电子教学版（round_26 大修后全书复审）（Stage 9 门）

> **模拟审稿 · 非正式审稿结论** — 本页由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

- 轮次：round_26 ｜ 配置：full ｜ 教材类型：self-study
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟，继承自 round_25，非 round_26 新彩排）；需 stage-9 四类证据
- 生成日期：2026-12-28
- **门决策（模拟）：BLOCK**

## 问题计数

- 问题总数：6（blocking 2 / major 2 / minor 2 / polish 0 / question 0）
- 未关闭：blocking 2 / major 2 / minor 2 / polish 0 / question 0
- 证据条数：11

## Top 5 阻断 / 重点问题

| ID | 严重度 | 状态 | 位置 | 问题 | 证据 |
|---|---|---|---|---|---|
| TB-9-009 | blocking | open | CITATION.cff:14-15；disclosure_check.json；reader_leak_rules.json | 公开引用文件 CITATION.cff 仍含旧模拟过程数据（100 个模拟专家席位、累计 22 轮、is_simulated=true、1000 名模拟读者），且不在 7 载体/9 文件扫描内，CLEAN 为假阴性。 | EV-9-026 |
| TB-9-010 | blocking | open | GitHub Release v2.3-E1；README.md:51；EDITION:27；RELEASE:11-12 | 公开 Release v2.3-E1 的 PDF/zip 大小与 SHA-256（65d45a9b…/a8a4ebff…）与本地文档/manifest 声明（4b5aff35…/a53dced3…）不一致；Release 正文仍为旧模拟审稿口径；本地 main 领先 origin/main 2 提交。 | EV-9-027 |
| TB-9-011 | major | open | docs/00_front_matter.md:21-25；全本 180-184 行 | 前言路径 A/B/C/D 标称约 70/180/120/120h，但所含章节章首建议学时求和为 153/322/222.5/269.5h；全书 534h 与前言一致，冲突集中在路径行口径。 | EV-9-028 |
| TB-9-012 | major | open | 2.7/2.8/3.2/3.3/3.4 ## Lab 规格；PACKAGE_MAP:73,74,76,77,78 | 5 章 Lab 规格段无 python -m 入口，PACKAGE_MAP 对应 Lab 入口列为“—”；对应 labs 脚本存在且手跑 exit 0。 | EV-9-029 |

## 关口条件（gate_runner.py）

- PASS — `manifest_complete`: OK
- PASS — `scout_card_valid`: OK
- PASS — `evidence_complete`: OK
- PASS — `code_runnable`: ok 68 | failed 0 | missing 0 | stale 0
- PASS — `simulation_boundary_declared`: declared real external count: readers=0, institutions=0 (declared only; not proof of real trial)
- PASS — `release_rehearsal_complete`: rehearsal complete: rounds=2, candidate=a53dced33a96…, simulated rows=32, roles=T1,T10,T11,T12,T13,T14,T15,T16,T2,T3,T4,T5,T6,T7,T8,T9, code_roles_required=True, open blocking=0, major=0
- PASS — `release_evidence_present`: release manifest and 4 stage-9 evidence kinds present: release_manifest.json (reader scan + disclosure report recorded)
- PASS — `release_prerequisites_complete`: stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 37 (need >=8))

## 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 下一步

- 不得进入下一阶段：先处理未关 blocking、补齐 blocking/major 的 evidence_id，再重跑 `gate_runner.py`。