# legal/ — 模拟法务审阅记录

> **这是模拟法务审阅，不是真实律师意见。** 本目录记录由同一模型按 8 个法务角色、32 个模拟席位生成的审阅（`is_simulated=true`），不构成法律意见，不产生律师—客户关系；正式出版、商用或维权前必须由具备资质的真实律师复核。

## 当前：round_02（v2.3-B72-E1 GitHub 发布版独立复核）

- 对象：`v2.3-B72-E1` GitHub 发布版（基线 commit `703fe7b`，含 round_20 修复后的 LICENSE、CONTRIBUTING、模拟口径与重打 E1 zip）。
- 结论：`CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`；0 blocking；10 项问题（4 mitigated、2 mitigated_residual_risk、4 accepted_residual）。
- 本轮新发现：LGL2-01（high，LICENSE 适用文件漏 `frontier/`、`papers/`、`publication/plots_png/`、`.github/` 与配置元数据；round_20 已修复并同步 E1 zip）；LGL2-09（low，CONTRIBUTING PDF 口径；已修）。
- 入口：
  - `round_02/legal_review_report.md` — 主报告
  - `round_02/outputs/legal_decision.md` — 发布结论
  - `round_02/issue_log.csv` / `evidence_log.csv` — 问题与证据
  - `round_02/panel_roster.csv` — 32 个模拟席位
  - `round_02/roles/L1.md`–`L8.md` — 角色意见
  - `round_02/legal_manifest.json` — 清单
  - `round_02/README.md` — 本轮索引

## 历史：round_01（上一轮模拟法务审阅）

- `round_01/` 保留用于追溯（基线 `ed072aa`，含 round_19 修复）；不等于当前发布状态，当前结论看 `round_02/`。

## 提醒

本目录不替代出版社三审三校、真实律师意见或真实尽调；对外引用时必须保留“模拟法务、不构成法律意见”限定语。不得把模拟审阅写成真实外部律所意见或合规证明。