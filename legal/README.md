# legal/ — 模拟法务审阅记录

> **审计材料说明**：本目录是模拟法务过程材料，使用内部轮次编号（如 round_xx），不是教材正文。公开阅读请以 `book/`、`docs/volumes/`、`docs/appendices/` 与电子教学版 v2.3-E1 PDF 为准。

> **这是模拟法务审阅，不是真实律师意见。** 本目录记录由同一模型按 8 个法务角色、32 个模拟席位生成的审阅（`is_simulated=true`），不构成法律意见，不产生律师—客户关系；正式出版、商用或维权前必须由具备资质的真实律师复核。

## 当前：round_04（v2.3-B72-E1 GitHub 发布版独立复核）

- 对象：`v2.3-B72-E1` GitHub 发布版（基线 commit `eb9191d`，含 round_22 修复后的 E1 zip `a6f9d974…`、LICENSE `5ae9dc8b…`、NOTICE `76d37364…`、`data/README.md` `daaa361d…`、99 行包内 `SHA256SUMS.txt`）。
- 结论：`CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`；0 blocking；11 项问题（4 mitigated、3 mitigated_residual_risk、4 accepted_residual；high 2、medium 4、low 5）。
- 本轮新发现：LGL4-01（high，E1 zip 的 LICENSE/NOTICE/LICENSES/README 引用的 `data/README.md`、`data/open/README.md`、`data/open/prompt_injections/DATA_CARD.md`、`papers/bibliography.bib` 在包内缺失；round_22 已按 `03_说明与许可/` 下相对路径随包并重打 E1 zip）；LGL4-02（medium，scaling 来源题录不完整；已补 Hoffmann 2022 / Kaplan 2020 / Besiroglu 等 2024 完整题录）。
- 入口：
  - `round_04/legal_review_report.md` — 主报告
  - `round_04/outputs/legal_decision.md` — 发布结论
  - `round_04/issue_log.csv` / `evidence_log.csv` — 问题与证据
  - `round_04/panel_roster.csv` — 32 个模拟席位
  - `round_04/roles/L1.md`–`L8.md` — 角色意见
  - `round_04/legal_manifest.json` — 清单
  - `round_04/README.md` — 本轮索引

## 历史：round_03 / round_02 / round_01（模拟法务审阅）

- `round_03/`（基线 `d45915e`，含 round_21 修复）、`round_02/`（基线 `703fe7b`，含 round_20 修复）与 `round_01/`（基线 `ed072aa`，含 round_19 修复）保留用于追溯；不等于当前发布状态，当前结论看 `round_04/`。

## 提醒

本目录不替代出版社三审三校、真实律师意见或真实尽调；对外引用时必须保留“模拟法务、不构成法律意见”限定语。不得把模拟审阅写成真实外部律所意见或合规证明。
