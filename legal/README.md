# legal/ — 模拟法务审阅记录

> **这是模拟法务审阅，不是真实律师意见。** 本目录记录由同一模型按 8 个法务角色、32 个模拟席位生成的审阅（`is_simulated=true`），不构成法律意见，不产生律师—客户关系；正式出版、商用或维权前必须由具备资质的真实律师复核。

## 当前：round_01（v2.3-B72-E1 GitHub 发布版）

- 对象：`v2.3-B72-E1` GitHub 发布版（基线 commit `ed072aa`，含 round_19 修复后的许可/披露/数据卡与 E1 资产）。
- 结论：`CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`；0 blocking；12 项问题（7 mitigated、2 mitigated_residual_risk、3 accepted_residual）。
- 入口：
  - `round_01/legal_review_report.md` — 主报告
  - `round_01/outputs/legal_decision.md` — 发布结论
  - `round_01/issue_log.csv` / `evidence_log.csv` — 问题与证据
  - `round_01/panel_roster.csv` — 32 个模拟席位
  - `round_01/roles/L1.md`–`L8.md` — 角色意见
  - `round_01/legal_manifest.json` — 清单

## 提醒

本目录不替代出版社三审三校、真实律师意见或真实尽调；对外引用时必须保留“模拟法务、不构成法律意见”限定语。
