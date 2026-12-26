# 附录 G 分卷工程排期、覆盖清单与交付状态

> v2.3 附录｜记录全书 67 章的分卷构建顺序、验收门槛与最终状态；日期 2026-12-27。

## G.1 分卷构建顺序与依赖（实际执行表）

| 卷 | 范围 | 主要产物 | 状态 |
|---|---|---|---|
| 卷 0 | 0.1–0.6 + 5 份样章 | 数学与工程基础、规范、5 份样章、台账与 lint | 已完成 |
| 卷 1 | 1.1–1.7 | 语言模型、分词与训练；模块与 Lab | 已完成 |
| 卷 2 | 2.1–2.8 与 3.1 | 数据、优化与缩放；架构入门 | 已完成 |
| 卷 3 | 3.2–3.6 | 注意力变体、量化、蒸馏、Roofline 与卷项目 | 已完成 |
| 卷 4 | 4.1–4.8 | 后训练、偏好优化、RLVR 模块与 Lab | 已完成 |
| 卷 5 | 5.1–5.6 | 推理系统、量化与部署、卷项目 | 已完成 |
| 卷 6 | 6.1–6.7 | RAG 与 Agent、卷项目 | 已完成 |
| 卷 7 | 7.1–7.6 | 多模态模型、训练、评测与卷项目 | 已完成 |
| 卷 8 | 8.1–8.7 | 评测科学、可解释与安全、卷项目 | 已完成 |
| 卷 9 | 9.1–9.6 | 风控、对抗、代码智能、科学、开放问题与复现 | 已完成 |

依赖顺序：卷 0 基础 → 卷 1（语言模型）→ 卷 2（数据与 Scaling）→ 卷 3（架构效率）→ 卷 4（后训练）→ 卷 5（推理系统）→ 卷 6（RAG/Agent）→ 卷 7（多模态）→ 卷 8（评测/可解释/安全）→ 卷 9（领域与研究方法）。每一卷均要求“正文 + 模块 + Lab + JSON/SVG + 测试 + 前沿锚点 + 快照”同时具备，不能只交正文或只交代码。

## G.2 全库覆盖与验收读数

- 章覆盖：`docs/volumes/` 与 `docs/samples/` 共 67 / 67 章（0.1/1.3/4.4/5.1/8.1 为样章规范路径，其余 62 章在 `docs/volumes/`）。
- 前沿锚点：134 条（67 章中 61 章 required B 类覆盖；4 章 A 类/2 章 C 类按规则豁免或 FAST/C 规则记档），文献库 133 条。
- 代码与测试：`llmbook/` 17 个子包（含 `domain`）、`labs/v00–v09` 与 `labs/vH`、`projects/` 10 个卷项目（含 `v09_ops_audit`）；全库 pytest 与 lint 验收命令见下。
- 附录：A 符号/术语/指标/轨迹 schema；B 论文去重索引；C 先修自测；D 分级习题答案索引；E 排错清单；F 模板；G 本排期；H.1 RL 前置、H.2 概率统计补充；I 跨章综合题（静态文件，不由本脚本重写，只在元数据中登记）。
- 文档：`README.md`、`docs/{API_CONTRACT,OUTPUT_SCHEMA,PACKAGE_MAP,SYMBOLS,STYLEGUIDE,V2.3.1_ERRATA}.md`、`frontier/{anchors.yaml,coverage.yaml,OWNERS.md,search_log.md,v00–v09_FRONTIER.md}` 均为当前公开版 `v2.3-E1` 对应版本。

## G.3 验收命令（从仓库根执行）

```bash
python -m pytest -q
python tools/lint_specs.py
python tools/lint_frontier.py --scope all
python tools/build_appendices.py
```

通过标准：pytest 全绿；`lint_specs.py` 全部通过；`lint_frontier.py --scope all` 67/67 章覆盖且每章 30+ 项全过；附录 A–G 与 `outputs/vApp/appendices.json` 存在且计数与实际文件一致；10 个卷项目均可独立运行并产出 JSON/SVG/报告。

## G.4 交付包范围

- 源代码与脚本：`llmbook/`、`labs/`、`projects/`、`tools/`、`tests/`、`data/`。
- 正式文档：`docs/volumes/`、`docs/samples/`、`docs/appendices/`、`docs/*.md`、`README.md`。
- 实验产物：`outputs/`（各章 JSON、汇总 md、项目输出与复现包）、`plots/`（SVG）。
- 前沿台账：`frontier/`、`papers/bibliography.bib`、`logs/`。
- 成品交付：电子教学版 PDF、全本 Markdown 与代码/数据压缩包；校验值见发布页 `SHA256SUMS.txt`。

## G.5 维护与冻结

- 标定日为 2026-12-25；前沿窗口为最近 18 个月，并至少 1 条最近 12 个月。复核窗口时刷新所有 `vNN_FRONTIER.md` 的“版次冻结日”。
- 复核节奏：每卷快照 3 个月复核一次；阅读卡片到期 `review_due` 未复核应降级为观察项，不再作为正文证据。
- 任何契约变更先写 `docs/V2.3.1_ERRATA.md`，再同步 `docs/{API_CONTRACT,OUTPUT_SCHEMA,SYMBOLS}.md` 与受影响章正文/测试，禁止只改实现不改文档。
