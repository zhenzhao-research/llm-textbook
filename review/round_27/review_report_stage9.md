# 一页摘要 — 大模型教科书 v2.3-E1 电子教学版（round_27 大修后复审）（Stage 9 门）

> **模拟审稿 · 非正式审稿结论** — 本页由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

- 轮次：round_27 ｜ 配置：full ｜ 教材类型：self-study
- 学科包：cs_code.md
- 模拟/真实边界：模拟审稿=true；真实外部读者=0 人；真实外部机构=0 家（仅声明，不等于真实试读/教学验证）
- 发布一致性：公开电子教学版（public_release）；release_manifest=release_manifest.json；发布前彩排=complete（模拟）；需 stage-9 四类证据
- 生成日期：2026-12-28
- **门决策（模拟）：BLOCK**

## 问题计数

- 问题总数：6（blocking 2 / major 2 / minor 2 / polish 0 / question 0）
- 未关闭：blocking 1 / major 0 / minor 0 / polish 0 / question 0
- 证据条数：11

## Top 5 阻断 / 重点问题

| ID | 严重度 | 状态 | 位置 | 问题 | 证据 |
|---|---|---|---|---|---|
| TB-9-015 | blocking | open | GitHub Release v2.3-E1；dist/ 与 review/round_27/release_manifest.json | 公开 Release 仍为旧资产（PDF 20,320,395 bytes/65d45a9b…、zip 36,928,500 bytes/a8a4ebff…）与旧正文（22 轮、100 个模拟专家席位、1000 名合成读者）；本地候选已改为 PDF 20,319,093 bytes/0d96a609…、zip 36,889,051 bytes/a7eb38e5…，但未获用户上传授权，未 push、未改 Release。 | EV-9-044 |
| TB-9-009 | blocking | verified | CITATION.cff；disclosure_check.json；reader_leak_rules.json | round_26 指出的 CITATION.cff 旧模拟过程数据与扫描漏项：本轮已清除 100 个模拟专家席位、22 轮、is_simulated=true、1000 名模拟读者表述，改为版本/许可/边界摘要与权威声明指针，并纳入扫描。 | EV-9-037 |
| TB-9-011 | major | verified | docs/00_front_matter.md:21-27；全本对应路径表 | round_26 指出的学习路径学时口径冲突：前言自称约 70/180/120/120h，与章首建议学时求和 153/322/222.5/269.5h 不一致。 | EV-9-038 |
| TB-9-012 | major | verified | 2.7/2.8/3.2/3.3/3.4 ## Lab 规格；docs/PACKAGE_MAP.md | round_26 指出的 5 章 Lab 规格缺 python -m 入口、PACKAGE_MAP 对应 Lab 入口为空。 | EV-9-039 |

## 关口条件（gate_runner.py）

- PASS — `manifest_complete`: OK
- PASS — `scout_card_valid`: OK
- PASS — `evidence_complete`: OK
- PASS — `code_runnable`: ok 68 | failed 0 | missing 0 | stale 0
- PASS — `simulation_boundary_declared`: declared real external count: readers=0, institutions=0 (declared only; not proof of real trial)
- PASS — `release_rehearsal_complete`: rehearsal complete: rounds=1, candidate=a7eb38e5fa1f…, simulated rows=7, roles=T10,T13,T14,T15,T16,T5,T9, code_roles_required=True, open blocking=0, major=0
- PASS — `release_evidence_present`: release manifest and 4 stage-9 evidence kinds present: release_manifest.json (reader scan + disclosure report recorded)
- PASS — `release_prerequisites_complete`: stage4.coverage=PASS (coverage 100% (threshold 95%)); stage4.blueprint_coverage=PASS (blueprint covers 360/360 objectives); stage8.cold_read_filled=PASS (non-empty lines: 24 (need >=8))

## 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 下一步

- 不得进入下一阶段：先处理未关 blocking、补齐 blocking/major 的 evidence_id，再重跑 `gate_runner.py`。