# 附录 F 模板：论文地图、阅读卡片、复现清单与审稿式自评

> v2.3 附录（B25 收口）｜所有模板与 `llmbook/domain/frontier.py`、`llmbook/domain/repro.py` 的字段对齐；复制到章或实验 README 后填空，不保留尖括号占位符。

## F.1 章末“论文地图（v2.3）”模板

```markdown
## 论文地图（v2.3）

- 经典必读（3–5 篇）：
  - 作者（年份）· 标题 · 出处/链接 —— 支撑本章哪条结论（一句话）。
- 前沿锚点（≥2 条，检索日期 YYYY-MM-DD）：
  - `bibkey`：作者（年份）· 标题 · arXiv:xxxx.xxxxx · 发表 YYYY-MM · 状态（共识/争议/可能被推翻）· 证据等级 B · 阅读定位（instructor/extension）—— 对本章结论的影响。
- 状态与争议：本章哪条结论被近期工作挑战？现有证据等级与边界是什么？
- 检索记录：检索日期 · 来源（arXiv API/abs）· 核验人 · BibTeX key 列表。
```

填写规则：只写核验过的编号；不把博客/二手转述写成论文结论；每章 2 条 B 级近作须在 18 个月窗口内且至少 1 条在 12 个月窗口内（标定日 F 终审重算）；extension ≤2、debate ≤1；锚点 bibkey 需带 `frontier` keyword 并出现在正文。

## F.2 阅读卡片模板（9.5 `reading_card`）

| 字段 | 填写要求 |
|---|---|
| title | 论文/报告题名，原文语言 |
| date | `YYYY-MM`；用于计算 3 个月复核期 |
| consensus_state | 只能取 `共识` / `争议` / `可能被推翻` |
| claims | 2–5 条可检验判断，写清“若……则……”，不得写“据说/网传” |
| evidence | 每条含 `source`（arXiv/DOI/官方报告）与一句话证据；`共识` 至少 2 条独立证据 |
| falsifier | 可证伪条件：哪个观测指标、哪个方向、什么预算/条件下会推翻 |
| rationale | 标 `可能被推翻` 时必须说明理由 |
| evidence_tier | `A`（同行评审/正式发表）/ `B`（预印本）/ `C`（仅作线索，不入锚点） |
| verified_at | `截至 YYYY-MM`，复核到期 `review_due = date + 3 个月` |

调用校验：`llmbook.domain.frontier.reading_card(...)` 会拒绝非法状态、单证据的共识、不可证伪 statement 或缺失 rationale 的卡片；输出 Markdown 用 `format_card_markdown`。

## F.3 复现清单模板（9.6 `repro_checklist`，C01–C08）

| 编号 | 项目 | 必须填写 | 证据指针示例 |
|---|---|---|---|
| C01 | environment | Python 版本、关键包版本、硬件 | `outputs/v09/ch06.json#repro.environment` |
| C02 | seeds | 全局种子与各随机源 | `outputs/v09/ch06.json#seed` |
| C03 | data | 数据来源、版本/哈希、切分方式 | `outputs/v09/ch06.json#repro.data` |
| C04 | command | 从仓库根可复制的完整运行命令 | `outputs/v09/repro/repro.sh` |
| C05 | metrics | 指标名、口径、样本数 n | `outputs/v09/ch06.json#rerun` |
| C06 | expected_interval | 期望区间与区间方法（bootstrap/Wilson） | `outputs/v09/ch06.json#bootstrap` |
| C07 | code_version | git commit / 文件哈希 | `outputs/v09/project/repro/manifest.json` |
| C08 | artifacts | 输出 JSON/SVG/报告路径 | `outputs/v09/ch06.json#artifacts` |

最小复现包目录：`README.md`（一条命令+期望输出）、`run_repro.py`、`repro.sh`、`environment.txt`、`seeds.json`、`metrics.json`、`review_self_assessment.md`、`manifest.json`。

## F.4 审稿式自评表模板（9.6 `review_self_assessment`，5 维）

| 维度 | 评估问题 | 分数（1–5） | 证据指针（必须可打开） |
|---|---|---|---|
| novelty | 相对已有工作新增了什么可检验的东西？ | | `outputs/...#字段` |
| reliability | 断言是否有对照、区间与失败边界？ | | `labs/...#函数` |
| clarity | 读者能否按正文复现实验与读懂图表？ | | `docs/...#小节` |
| reproducibility | 换机器按清单能否跑通并得到区间内结果？ | | `outputs/repro/...` |
| limitations | 哪些结论外推不成立、哪些没验证？ | | `outputs/...#字段` |

规则：每维 `assessment` ≥8 字、`score` 为 1–5 整数、`evidence` 通过正则 `^(outputs|labs|llmbook|tests|plots|docs|projects|frontier)/...#字段`；`ready` 只在全部维度填写完整且可核验时为 true。模板生成：`python -m labs.v09.ch06_repro` 的 `review_self_assessment.md`。

## F.5 卷末前沿快照 `vNN_FRONTIER.md` 固定结构

1. 版头：截至日期、上次更新、下次复核、版次冻结日（F 终审填）。
2. 近 18 个月关键进展（逐章锚点，注明状态与证据等级）。
3. 3 个争议（正反证据与对本章结论的影响）。
4. 2 个可能被推翻的判断（写清推翻条件）。
5. 观察项（未核验，明确标出，不作为正文证据）。
6. 豁免说明（哪些章按规则豁免及理由）。
7. 本卷学生延伸阅读 3–5 条（经典教材/综述，附锚点）。
