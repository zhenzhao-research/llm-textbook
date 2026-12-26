# B48 公开榜单预测效度试点报告（6.6 `patel2026leaderboards` 进 Lab + CODS 2025 榜单切片 + 附录 J.5 + 测试 344 项）

> 日期：2026-12-25｜范围：新增 6.6 `patel2026leaderboards` 的 CODS 2025 AssetOpsBench 公开榜单切片 CPU 统计机制试点；新增 `data/open/cods2025_leaderboard/`（5 个 CSV + `DATA_CARD.md` + `README.md`）；把 `patel2026leaderboards` 从 `domain_data_triage` 移入已进 Lab；新增附录 J.5 与 6.6 论文地图引用句；同步测试、README、`OUTPUT_SCHEMA.md` 第 19 节；完成十专家模拟复评。
> 口径：按用户 B39 锁定口径——**允许开源数据集；只有 CPU，不要求 GPU/集群/通信实测，该项不计入指标；同机稳定复现即可；前沿锚点尽量进 Lab；补足跨章综合题**（B48 新增的是 J.5 边界小题，不替代附录 I 的 20 道跨章综合题）；用户明确不使用多 agent 方案。本轮全部为离线 CPU 执行，**0 积分**。

## 1. B48 口径与改动总览

B48 执行 B47 十专家意见中排在最前的两条：**先核验 `patel2026leaderboards` 的公开数据/许可/体量，再做最多 1 条公开小集试点**；同时保持字数红线、读数门禁与“不虚报 9.9”。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 6.6 公开榜单试点 | 新增 `labs/frontier/b48_leaderboards_pilot.py` → `outputs/vApp/b48_leaderboards_pilot.json` | **1 锚点、7/7 断言、seed=48、约 1.6s**；11 队终榜复算最大误差 0.0004；等权换 top-1；top-8 Planning ρ=-0.1307 / Execution ρ=-0.7518；论文 0.69 vs 0.62 等冲突照录 |
| 数据与数据卡 | 新增 `data/open/cods2025_leaderboard/`：`final_teams.csv`（11 行）、`top8_public_hidden.csv`（16 行）、`reported_aggregates.csv`（2 行）、`scoring_variants.csv`（4 行）、`submission_log_summary.csv`（19 行）、`DATA_CARD.md`、`README.md` | 论文 arXiv:2605.08518 **CC BY 4.0**；IBM/AssetOpsBench commit `2d66c753…` **Apache-2.0**；源脚本 `generate_leaderboard.py` SHA `c185ec10…`；5 个 CSV SHA 全部锁进测试；账号名与 300 行源日志不入库 |
| 台账 | `frontier/anchor_triage.yaml` 给 `patel2026leaderboards` 标 `resolved_in: B48` 与 `pilot_json`；`frontier/domain_data_triage.yaml` 移除该条、`counts_expected` 改 0/21/12；重建 `ANCHOR_LEVELS.md`、`ANCHOR_TRIAGE.md`、`DOMAIN_DATA_TRIAGE.md`、`ANCHOR_PRIORITY.md` | **81 行/80 个唯一锚点已进 Lab（79 行 CPU 机制 + 2 行解析）** + **53 条文献锚点**（0 CPU 候选、33 需领域数据、15 硬件/集群、5 综述/立场）；domain 三档 **0/21/12**；`triage_rows=53`、`triage_unique_anchors=53` |
| 附录与正文引用 | 附录 J 增 J.5（B48 5 分钟边界题）；6.6 论文地图加 1 句试点引用 | J 共 **5 题**（J.1–J.5）；6.6 引用句写清“Patel=框架、CODS=数据”与 0.69/0.62 冲突；作者自评用时，**无外部试做数据** |
| 代码/测试/文档 | 新增 `tests/test_b48_leaderboards_pilot.py` 5 项；同步 B40–B47 计数断言与 `probe_sources`；更新 `README.md`、`docs/OUTPUT_SCHEMA.md`（第 19 节 + 第 12 节总表）、`data/open/README.md` | 全量 `pytest` **344 passed**（89.26s）；JSON **113** 个、SVG 76 个、测试文件 **48** 个；`lint_specs` 13/13、`lint_chapters` 6/6、`lint_frontier` 1550/1550、`audit_readings` 101/101 + 18/18、`audit_depth` `SPECIAL: PASS`、`audit_open_data` 4/4 |

**未改动**：67 章正文的结构与节数（只在 6.6 论文地图加引用句）、68 个章 Lab 的算法代码与冻结读数、`papers/bibliography.bib`、`frontier/anchors.yaml`、`frontier/readings_manifest.yaml`、附录 I 的 20 道跨章综合题、B46/B47 的试点 JSON 与数据。

## 2. 数据核验：`patel2026leaderboards` 到底是什么

**关键事实**：`patel2026leaderboards` 是 position paper（arXiv:2606.19704，2026-06-18，CC BY 4.0），没有自己的受控实验或数据表；它讨论并引用 CODS 2025 AssetOpsBench Challenge 的公开-隐藏排名。B48 的数据来自它引用的 CODS 2025 回顾论文（arXiv:2605.08518，2026-05-08，CC BY 4.0）与 IBM/AssetOpsBench 仓库的 `neurips_2026_codabench` 分支（commit `2d66c7537feccae5a4f6b05ee7112336cde1a196`，顶层 `LICENSE` Apache-2.0）。**不是 `patel2026leaderboards` 原文数据的全量复现**，也不是 CODS 比赛全量原始数据复现。

### 2.1 为什么不能做“全量复算”

- 论文正文/HTML/PDF 里未见独立数据仓库链接；`generate_leaderboard.py` 里只有**每轨 top-8 匿名数组**（署名 Team A–H，硬编码用于画图），不是 Table 3 的 Planning n=20 / Execution n=13 全样本。
- GitHub 分支中没有 `Final CODS Results.xlsx` 或每队公开/隐藏分数对；`submissions_with_team_final_with_track.csv` 只有 300 行公开提交日志，没有隐藏分数。
- 因此 B48 只能做三件事：① 11 队终榜的公式复算与权重敏感性；② top-8 图示切片的相关/并列敏感性；③ 对论文报告的汇总 ρ 与 n 做 Fisher-z 置信区间与置换 p 值审计。**不能**独立重算全样本 ρ，也不能裁决 Table 3（Planning 0.69）与 Appendix F.4（Planning 0.62）的冲突。

### 2.2 数据卡与文件

| 文件 | 行数 | 来源 | 关键哈希（SHA-256） |
|---|---:|---|---|
| `final_teams.csv` | 11 | 论文 Table 13；`rank, team, c_plan, c_exec, final_f`；**未复制** Planning/Execution owner 账号列 | `f3227cd205cfd888ef5f58a181adfb28e2b65bc571d3ce2ea522b8b3843e9985` |
| `top8_public_hidden.csv` | 16 | 仓库 `generate_leaderboard.py` 的 top-8 匿名数组（两轨各 8 槽位） | `9f2be60f1ce4a9af1f8914bfcc84c414f0097c488ce3109a2210604a82ac5359` |
| `reported_aggregates.csv` | 2 | 论文 Table 3 + Appendix F.4；冲突口径并列照录 | `e1779d0dfb22c4abb85e47371e17075989fcdacee4c826beb8cb7cf8e991918e` |
| `scoring_variants.csv` | 4 | 论文 Table 4 的 4 种评分口径 | `a4714c01a4e40f917e941aec651adde029476f5a6e01264818c7552e4786e574` |
| `submission_log_summary.csv` | 19 | 300 行提交日志的无用户名汇总；源日志/`Owner` 不入库 | `55e1f915982ebce77b201b9e836c8ca51a7588bcf663201cc6378d8142393292` |

- 来源脚本 `benchmark/experiments/generate_leaderboard.py` SHA-256：`c185ec107dfbab1b5cd6debd296bd08be8a49eb1e997c874c54c5bd8dfae5ec5`；仓库 `LICENSE` SHA-256：`c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`；300 行源日志 SHA-256：`51510c324971c367e0f7086e4196ee73d3e72b5002c4aad585b8ad2e3ed4d518`。
- `DATA_CARD.md` 明确：top-8 是图示脚本的匿名选择性截断切片，两轨 `slot A–H` 不能按槽位拼成同一队；`reported_aggregates.csv` 照录论文内部冲突（Planning ρ 0.69 vs 0.62、Planning 最大位移 8 vs 6、Execution 9 vs 8）；`submission_log_summary.csv` 是隐私取舍下的二手汇总，不能从本仓库独立复算 300 行原始日志。

## 3. 试点设置与结果

运行：`python -m labs.frontier.b48_leaderboards_pilot`；输出：`outputs/vApp/b48_leaderboards_pilot.json`（`lab=b48_leaderboards_pilot`，`seed=48`，`n_anchors=1`，`chapters=["6.6"]`，`assertions_passed=7/7`，`runtime_sec≈1.63`）。

### 3.1 11 队终榜复算

按论文 Table 13 说明，最终分 `F=0.4*C_plan+0.6*C_exec`。

| 指标 | 结果 |
|---|---|
| 复算最大绝对误差 | **0.0004**（11 队全部在三位小数四舍五入误差内；排序与发布完全一致） |
| top-1 / top-2 | Smart Maint. Crew **57.002** / WaterLevel **56.775**；差值 **0.227**（与 Table 4 官方 margin 0.227 一致） |
| 第 3 / 第 4 | LostSouls **51.864** / BlueCube **51.863**；差值仅 **0.001** |
| 单轨第一 | Planning 单轨最高 60.049（WaterLevel 与 BlueCube **并列**）；Execution 单轨最高 **horizon 57.323**（不是总榜第一 Smart Maint. Crew 57.318） |
| Spearman（单轨 vs 总榜） | Planning 0.8018；Execution 0.6000 |

- **读法**：总榜第一不是任何单轨第一；Execution 单轨第一（horizon）与总榜第一只差 0.005 分（57.323 vs 57.318），但被 40% Planning 权重拉到第 9（47.501）。这说明跨轨加权会把“单轨尖子”压下去，也解释了为什么权重设计本身决定了榜面。

### 3.2 权重敏感性（只扫 Execution 权重 α，未扫 t-match 缩放 s）

定义总分为 `(1-α)*C_plan + α*C_exec`，α∈[0,1] 步长 0.001 共 1,001 格；官方 α=0.6（Execution 权重 0.6）。

| 设置 | top-1 | top-2 | 前二差值 | 与论文 Table 4 |
|---|---|---|---:|---|
| 官方 α=0.6（0.4/0.6） | Smart Maint. Crew | WaterLevel | **0.227** | 一致（官方 margin 0.227） |
| 两轨等权 α=0.5（0.5/0.5） | **WaterLevel** | Smart Maint. Crew | **0.398** | 一致（Table 4 写 Team A 第一、margin 0.398） |
| α 扫描：官方第一唯一第一的区间 | Smart Maint. Crew | — | — | **α∈[0.564, 0.999]，436/1,001 格 = 43.56%** |
| α 扫描：全部网格 | WaterLevel 56.34%、Smart 43.56%、BlueCube 0.10%（α=0 并列）、horizon 0.10%（α=1） | — | — | 全网格平均 Kendall τ=0.7538（SD 0.1157） |

- 论文 Table 4 另给“No t-match term”仍 Team C 第一（margin 0.230，不是翻转）、“rescaled t-match×100”换 Team A 第一（margin 0.126）；B48 **没有每队 t-match 原始值**，不能复算这两行，只把 Table 4 数值照录在 `scoring_variants.csv`，报告中不做无数据推断。
- **读法**：即使只看一个权重 α，官方第一也只在 43.56% 的权重网格上唯一第一；两轨等权就换 top-1。排行榜的“第一名”是**评分函数 + 权重 + 单位**共同产物，不是单一能力的稳定读数。

### 3.3 top-8 公开/隐藏切片

| 指标 | Planning（top-8 切片） | Execution（top-8 切片） |
|---|---:|---:|
| n | 8 | 8 |
| 公开分唯一值 / 顶部并列 | 4 / 2 队并列最高 72.73 | 4 / 1 队最高 72.73 |
| 公开均值 / 隐藏均值 / 差值 | 64.6138 / 52.2750 / **−12.3388** | 55.6825 / 55.6838 / **+0.0012** |
| Spearman ρ（p） | **−0.1307**（p=0.7576） | **−0.7518**（p=0.0315） |
| Kendall τ（p） | −0.1204（p=0.7294） | −0.6825（p=0.0386） |
| 并列随机打破（2,000 次） | 均值 −0.0940；5%–95% 分位 **[−0.5714, 0.3810]**，63.2% ≤0 | 均值 −0.6915；5%–95% 分位 **[−0.8810, −0.4762]**，100% <0 |

- 这是仓库绘图脚本的 **top-8 匿名、选择性截断切片**，不是论文 Table 3 的 20/13 全样本；两轨各只有 4 个不同公开分，并列极多。
- **读法**：在这个切片上，Planning 的公开-隐藏排序接近零且对并列打破极不稳定（90% 区间跨 0）；Execution 的公开-隐藏排序呈负相关（公开分高的队反而隐藏分排序靠后）。它**不能**证明论文全样本算错，只能说明：**样本名单、截断与并列处理会改变“预测效度”的读数**；任何排行榜效度结论都必须报告 n、样本选择与 tie-breaking。

### 3.4 论文汇总值的统计审计（Table 3 vs Appendix F.4）

| 指标 | Planning | Execution |
|---|---:|---:|
| Table 3：n / 唯一公开分 / 顶部并列 | 20 / 8 / 4 | 13 / 5 / 1 |
| Table 3：公开均值 / 隐藏均值 / 差值 | 54.03 / 42.73 / −11.30 | 54.55 / 53.15 / −1.40 |
| Table 3：ρ(pub,priv) | **0.69** | **−0.13** |
| Table 3：ρ(pub,t-match) / 最大位移 | −0.01 / 8 | −0.22 / 9 |
| Appendix F.4：ρ / p / 最大位移 | **0.62 / 0.04 / 6** | −0.13 / 0.71 / **8** |
| Fisher-z 95% CI（Table 3 ρ, n） | **[0.3563, 0.8676]** | **[−0.6355, 0.4535]** |
| Fisher-z 95% CI（F.4 ρ, n） | [0.2446, 0.8338] | [−0.6355, 0.4535] |
| 按 n 的秩置换双侧 p（Table 3 / F.4） | 0.0008 / 0.0046 | 0.6713 / 0.6692 |

- 论文内部冲突：Planning ρ **0.69 vs 0.62**（差 0.07）、Planning 最大位移 **8 vs 6**、Execution 最大位移 **9 vs 8**；三处均照录在 `reported_aggregates.csv` 与 JSON，**不擅自合并**。
- Execution 的 ρ=−0.13，95% CI [−0.6355, 0.4535] 跨 0；Planning 即使按 0.69，CI 上限 0.8676 仍不算“高预测效度”。这些是基于报告值/样本量的统计审计，不是原始配对重算；置换 p 与论文报告 p 的差异来自零分布与并列处理不同（例如 Planning F.4 报告 p=0.04，B48 无并列零分布置换 p=0.0046），两者都只说明“在各自口径下显著/不显著”，不裁决原始口径。

### 3.5 300 行提交日志的无用户名汇总

- 源 CSV：300 行 × 11 列，全部 `Agent_Development`；`Finished 234 / Failed 53 / Cancelled 9 / Submitting 4`（合计 300）；`Task Planning 140 / Task Execution 85 / 缺失 75`（合计 300）。
- 41 个 `Owner`、27 个 `TeamName`（26 个具名队 + 4 行 Anonymous）；已完赛中 33 个非匿名 Owner；已完赛记录里 Planning 120 行/11 个不同公开分，Execution 62 行/7 个不同公开分。
- 与论文“300-row server log、149 registered teams、24 non-zero public、11 fully ranked”宏观口径不冲突（本 CSV 不含注册表，注册数 149 无法从本 CSV 复核）；**原始逐行日志与 `Owner` 不入库**。

## 4. 七条断言（7/7 通过）

1. `final_score_reconstruction_and_margin`：11 队 `F=0.4*C_plan+0.6*C_exec` 复算误差 ≤0.0005，排序一致，top1 Smart Maint. Crew、top2 WaterLevel、margin 0.227、rank3−rank4 0.001。
2. `track_weight_sensitivity_flips_top1`：等权 top1 换 WaterLevel、margin 0.398 且与 Table 4 一致；官方第一只在 α∈[0.564,0.999]（43.56%）唯一第一；全网格平均 Kendall τ=0.7538。
3. `top8_planning_alignment_is_null_and_tie_sensitive`：ρ=−0.130744（p=0.757634），唯一公开分 4，公开-隐藏均值差 −12.3387，并列打破 90% 区间跨 0。
4. `top8_execution_alignment_is_negative_in_this_slice`：ρ=−0.751779（p=0.03147），唯一公开分 4，均值差 +0.0012，并列打破 95% 分位 −0.4762 <0。
5. `reported_full_sample_and_top8_slice_disagree`：论文 Table 3 Planning 0.69、F.4 0.62；top-8 Planning −0.1307、Execution −0.7518；Execution Table 3 CI 跨 0；Planning Table 3 CI 上限 0.8676 <0.90；置换 p Planning <0.01、Execution >0.50。
6. `submission_log_aggregates_reconcile`：300 行，状态合计 300，赛道合计 300；Finished 234、Planning 140、Execution 85、缺失 75、Owner 41、具名队 26、Anonymous 4、已完赛 Planning 唯一分 11、Execution 唯一分 7。
7. `data_provenance_hashes_and_card`：5 个本地 CSV 哈希匹配，数据卡含 arXiv:2605.08518、CC BY 4.0、Apache-2.0、commit、源脚本 SHA、“不是比赛全量原始结果”、0.69、0.62、“不能按 slot 跨 track”。

## 5. 台账、附录 J.5 与章节引用

### 5.1 台账变化

| 等级 | B46 | B47 | B48 | 说明 |
|---|---:|---:|---:|---|
| `cpu_mechanism_probe` | 77 | 78 | **79 行** | B37 14 + B41 8 + B42 12 + B43 12 + B44 14 + B45 15 + B46 3 + B47 1 + B48 1 |
| `analytic_probe_no_hardware` | 2 | 2 | **2 行** | 3.6 解析探针，不计硬件证据 |
| `literature_anchor_not_in_lab` | 55 | 54 | **53 行** | 其中 33 领域数据（0/21/12）、15 硬件/集群、5 综述/立场；CPU 候选 0 |
| 合计 | 134 | 134 | **134 行** | 唯一已进 Lab 锚点：79 → 79 → **80**；行数 81（`velasco2026ttcgame` 跨 4.5/9.5 两行） |

- `frontier/anchor_triage.yaml` 给 `patel2026leaderboards` 加 `resolved_in: B48` 与 `pilot_json: outputs/vApp/b48_leaderboards_pilot.json#probes.patel2026leaderboards`，仍保留 B41 原始 111 个唯一 bibkey；`ANCHOR_TRIAGE.md` 只列剩余 53 行。
- `frontier/domain_data_triage.yaml` 移除 `patel2026leaderboards`，`counts_expected` 改为 `public_small_probe=0`、`needs_open_model=21`、`needs_private_or_large=12`；`build_anchor_levels.py` 强校验 33 条全部有档位且计数一致；`DOMAIN_DATA_TRIAGE.md` 明示“B48 已把 `patel2026leaderboards` 移入 Lab”。
- `ANCHOR_PRIORITY.md` 仍为剩余 0 行/0 章，P0/P1/P2 全 0；表内注明剩余 53 条文献锚点为 33 领域数据 + 15 硬件/集群 + 5 综述/立场。
- **领域数据覆盖**：从 B47 的 4/38 升到 **5/38**（B46 三条 + B47 一条 + B48 一条）；分诊不等于验证，B48 只是公开统计机制切面。

### 5.2 附录 J.5 与 6.6 论文地图

- `docs/appendices/J_lab_boundary_questions.md` 增 J.5（对应 `outputs/vApp/b48_leaderboards_pilot.json`）：题目要求同时看 `final_ranking`、`weight_sensitivity`、`top8_alignment`，回答“能否说公开榜对隐藏榜没有预测力 / 论文算错了”；答案包含 11 队复算误差 0.0004、前二差 0.227、等权换 top-1/0.398、官方第一仅 43.56% 网格、Planning −0.1307（p=0.7576，90% 并列区间 [−0.5714,0.381]）、Execution −0.7518（p=0.0315，95% 分位 −0.4762）、Table 3 0.69 CI [0.3563,0.8676] vs F.4 0.62、Execution CI [−0.6355,0.4535] 跨 0；并写清 3 条不能声称。**作者自评 5–8 分钟，无外部试做数据。**
- 6.6 `docs/volumes/v06/ch06.md` 的 `patel2026leaderboards` 条目加 1 句 B48 试点引用（含“CODS 2025 公开榜单切片”“0.69 与 0.62 并存”“J.5 边界”），不改 67 章结构与节数。6.6 不新增字数红线；3.5/4.7 两条红线仍 PASS（3.5=8,990≤9,000；4.7=8,016≥8,000）。

## 6. 复现、测试与门禁

| 检查 | 命令 | 结果 |
|---|---|---|
| B48 试点 | `python -m labs.frontier.b48_leaderboards_pilot` | 1 锚点、7/7 断言、约 1.63s、seed=48；fresh-vs-fresh 除 `runtime_sec` 外一致（测试内子进程重跑比对） |
| 数据文件 | `tests/test_b48_leaderboards_pilot.py::test_b48_data_hashes_shapes_and_card` | 5 个 CSV 哈希、行数/列名、数据卡关键词、`data/open/README.md` 全部通过 |
| 台账 | `python tools/build_anchor_levels.py` + `python tools/build_anchor_priority.py` | 134 条：81 行/80 唯一已进 Lab（79 CPU 机制 + 2 解析）+ 53 文献锚点；triage 0/33/15/5；domain 0/21/12；`triage_rows=53`；剩余 0 行/0 章 |
| 正文读数门禁 | `python tools/audit_readings.py` | 101/101、旧值 18/18、`all_ok=true`（B48 不改正文读数；仍 `revision: B45`） |
| 字数/结构门禁 | `tools/audit_depth.py`、`lint_chapters.py`、`lint_specs.py`、`lint_frontier.py --scope all` | `SPECIAL: PASS`、`below_target=0`；6/6、13/13、1550/1550 |
| 数据审计（历史） | `python tools/audit_open_data.py` | 4/4；B47 的 Adult/Bank/SMS 审计与官方字段级 diff 不受 B48 影响 |
| 全量测试 | `python -m pytest -q` | **344 passed**（89.26s，2 条 multiprocessing DeprecationWarning）；B48 新增 `tests/test_b48_leaderboards_pilot.py` 5 项；B40–B47 计数断言与 `probe_sources` 列表全部同步 |

- 新增测试 5 项：① B48 pilot 结构/关键指标；② fresh-vs-fresh 除 runtime 外一致；③ 数据哈希、CSV 形状、数据卡与 README；④ 领域分诊 33 条与台账 81/80/80、79/2/53、0/33/15/5、0/21/12、`patel` 行 `probe_json`；⑤ 附录 J.5 数字与 6.6 引用句。
- 复跑只证明**同一云主机、同一执行者、当前工作树、同一 Python 版本**下稳定；不证明跨机器/跨版本绝对一致；不替代独立同行评审；并列随机打破 2,000 次、置换 50,000 次固定 seed=48，换 seed 会有小数级波动。

## 7. 边界与不能声称

1. **不是论文全量复现**：`patel2026leaderboards` 是 position paper，无原始数据；B48 用其引用的 CODS 2025 论文 Table 3/4/13、F.4 与 IBM 仓库 top-8 图示数组，**没有每队完整公开/隐藏分数对**，不能独立重算全样本 ρ，不能裁决 0.69 vs 0.62、最大位移 8 vs 6/9 vs 8 的冲突。
2. **top-8 不是全样本**：两轨各 8 个匿名、选择性截断槽位，公开分各仅 4 个不同值；top-8 的 ρ 与全样本 Table 3 方向/大小不同，只能说明样本名单、截断、并列处理会改变效度读数，不能据此断言论文全样本算错，也不能外推“所有公开榜无效”。
3. **不是 LLM Agent 能力评测**：全部变量是比赛分数与提交汇总，没有模型执行、任务轨迹、工具调用或 LLM-as-judge；不是论文 SOTA 复现，不是生产评测系统。
4. **数据边界**：论文 CC BY 4.0、仓库 Apache-2.0 均允许再分发与改编（已署名、记录 commit/哈希）；Table 13 的 owner 账号列与 300 行原始提交日志（含 `Owner`）不入库，只保留无用户名汇总；`submission_log_summary.csv` 无法从本仓库独立复算原始 300 行；top-8 数组来自绘图脚本而非官方最终排名工作簿；并列打破是随机秩模拟，不是官方 tie-breaking（规则未公开）。
5. **统计边界**：n=8/11/13/20 都很小；Fisher-z CI 基于报告 ρ 与 n 的近似，不是原始配对重算；置换 p 用无并列零分布，与论文报告 p 不同源；B48 单 seed；不声称任何业务有效性。
6. **不声称 9.9**：十专家模拟均分 **9.64/10**（B47 9.61），未达 9.9，也不是独立同行评审；附录 J.5 无外部试做；B48 不把模拟分数写成达标。

## 8. 十专家模拟复评

详见同目录（仓库上级）`大模型教科书_十专家审核意见_B48.md`。

| 专家视角 | B47 | B48 |
|---|---:|---:|
| 课程设计与教材结构 | 9.60 | 9.65 |
| LLM 预训练与优化 | 9.34 | 9.34 |
| 数据工程 | 9.67 | 9.72 |
| 推理与解码 | 9.28 | 9.28 |
| 系统与架构 | 9.55 | 9.58 |
| 评测与可复现 | 9.88 | 9.90 |
| 教材编辑 | 9.74 | 9.76 |
| 学术前沿与证据 | 9.87 | 9.90 |
| 习题与认知负荷 | 9.34 | 9.38 |
| 形式与一致性 | 9.81 | 9.85 |
| **均分** | **9.61** | **9.64** |

**结论：B48 十专家模拟均分 9.64/10（B47 为 9.61，提升约 0.03），未达 9.9。** 本轮最实的进步是把唯一的 `public_small_probe` 核验并移入 Lab、给出权重/并列/子集敏感的负结果、把数据许可与哈希写实；最大差距是 5/38 领域覆盖、无全量分数对无法裁决论文内部冲突、still 无开源权重/论文全量复现、附录 J 无外部试做、模拟评审非独立。

## 9. 下一轮建议（B49 候选，不承诺达到 9.9）

1. **优先核验 21 条 `needs_open_model` 中许可最清楚的小模型锚点**：B48 已清掉唯一 `public_small_probe`，继续在 6.6 加同型小切片收益递减；先核验 1 条小模型锚点的权重许可、CPU 内存/时间与公开评测集，再做明确标注的小规模机制切面。
2. **若拿到 CODS 2025 完整分数对/最终排名工作簿**：再补全样本 ρ 复算、t-match 原始值与 (α,s) 双扫描、0.69 vs 0.62 裁决；拿不到就保持现状，不猜。
3. **保持红线与外部边界**：3.5≤9,000 / 4.7≥8,000 继续作为改动门禁；附录 J 维持“作者自评、无外部试做”；不把任何模拟专家分数写成 9.9 或独立评审。
4. **如实评审**：B49 完成后继续十专家同口径模拟复评；未达 9.9 不宣称达标。

## 10. 交付物清单

- `大模型教科书_B48_公开榜单预测效度交付包.zip`（仓库全部文件、数据与数据卡、B48 报告与专家意见、SHA-256 清单；排除 `__pycache__`/`.pytest_cache`/`.git`/`.pyc`/`.DS_Store`）
- `大模型教科书_B48_公开榜单预测效度报告.md`（本文件；仓库副本 `B48_REVISION_REPORT.md`）
- `大模型教科书_十专家审核意见_B48.md`
- `B48_DELIVERY_SHA256.txt`（zip 与报告/专家意见的 SHA-256）

> 注：交付包生成后再把实际 SHA-256 与 URL 填进 `B48_DELIVERY_SHA256.txt` 与最终回复；本报告正文中的运行时/计数以 2026-12-25 当前工作树为准。