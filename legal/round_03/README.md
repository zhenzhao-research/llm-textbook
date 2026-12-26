# legal/round_03 — 模拟法务复核（round_03）

> **模拟外部顶级法务团队（非真实律师、非法律意见）**  
> 本目录由同一模型按 8 个法务角色、32 个模拟席位生成（`is_simulated=true`），是 round_03 独立复核，不沿用 round_02 结论作为依据；不是真实律师事务所/律师意见，不产生律师—客户关系；正式出版、商用或维权前必须由具备资质的真实律师复核。

- **对象**：`v2.3-B72-E1` GitHub 发布版（基线 commit `d45915e`，含 round_21 修复后的 `data/README.md`、LICENSE/NOTICE、CI、索引同步与 E1 zip `d898f5d3...`）。
- **日期**：2026-12-27
- **结论**：`CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）`；0 blocking；11 项问题（4 mitigated、3 mitigated_residual_risk、4 accepted_residual）。
- **本轮新发现**：LGL3-01（high，两份 `data/scaling_*.csv` 许可归属与上游署名空白；round_21 新增 `data/README.md`、更新 LICENSE/NOTICE/LICENSES/CITATION 并同步 E1 zip）；LGL3-02（medium，上游 Epoch AI replication/Hoffmann 条款未核实）；LGL3-10（low，CI Actions 可变标签建议）。
- **入口**：
  - `legal_review_report.md` — 主报告（范围、结论、11 项问题、发布前 checklist、真实律师 10 问）
  - `outputs/legal_decision.md` — 发布结论
  - `issue_log.csv` / `evidence_log.csv` — 问题与证据（11 项）
  - `panel_roster.csv` — 32 个模拟席位
  - `roles/L1.md`–`L8.md` — 8 个角色意见
  - `sources.md` — 依据与检索入口
  - `legal_manifest.json` — 清单

## 角色（每角色 4 席，共 32 席）

| 角色 | 领域 |
|---|---|
| L1 版权与出版合同 | 版权归属、出版社独家/首发、授权链 |
| L2 开源许可 | MIT / CC BY-NC-SA 4.0 / 第三方数据兼容、NOTICE |
| L3 数据与隐私 | PII、公开数据、合成数据、takedown |
| L4 平台治理与内容合规 | GitHub/平台规则、AI 标识、提示注入双用途、CI 供应链 |
| L5 AI 治理与监管 | 生成式 AI、深度合成、AI 披露、教育场景 |
| L6 商标、人格权与广告 | 名称/商标、非隶属声明、第三方名称使用 |
| L7 侵权责任与争议解决 | 免责、责任限制、takedown、E&O |
| L8 跨境、出口管制与社区 | 跨境分发、出口管制、贡献许可、社区治理 |

## 主要残余风险（已披露，不藏着）

1. `prompt_injections` 上游 Apache-2.0 / CC-BY-4.0 冲突未获书面确认：继续按更严格 CC BY 4.0 署名口径分发并保留移除通道（LGL3-03，中高）。
2. 两份 `data/scaling_*.csv` 依据 Hoffmann 2022 / Epoch AI replication 整理，上游再分发条款未独立确认：已声明不重新许可上游、上游优先（LGL3-02，中）。
3. 公开数据未逐条 PII 审核：已写移除流程，不作“无 PII/可商用”保证（LGL3-04，中）。
4. 67 章正文未做全量查重：正式出版/商用前必须做逐章查重与真实律师复核（LGL3-05，中）。
5. 字体/第三方图表与跨境分发的正式出版前复核（LGL3-06、LGL3-09）；CI Actions 标签加固（LGL3-10）。

> 上一轮 `legal/round_02/` 与 `legal/round_01/` 保留为历史模拟审阅，不替代本轮独立复核。