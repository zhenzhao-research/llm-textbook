# 数据卡：CODS 2025 AssetOpsBench 公开榜单切片（B48）

## 1. 一句话

本目录是从 **CODS 2025 AssetOpsBench Challenge 回顾论文**（arXiv:2605.08518，CC BY 4.0）公开表格与 **IBM/AssetOpsBench** 比赛分支（`neurips_2026_codabench`，commit `2d66c7537feccae5a4f6b05ee7112336cde1a196`，Apache-2.0）图示脚本中手工摘录的**极小排行榜切片**，用于 CPU 上验证“公开榜→隐藏榜”的排序效度、并列与权重敏感性；**不是比赛全量原始结果**，也不包含每队完整的公开/隐藏原始分数对。

## 2. 来源与许可

| 来源 | 标识 | 许可 | 本目录用到的内容 |
|---|---|---|---|
| CODS 2025 回顾论文 | Dhaval Patel 等，*Results and Retrospective Analysis of the CODS 2025 AssetOpsBench Challenge*，arXiv:2605.08518（2026-05-08） | CC BY 4.0（arXiv 页面标注） | Table 13（11 支 fully ranked 队伍的 `C_plan` / `C_exec` / `F`）；Table 3（两轨公开-隐藏汇总）；Table 4（评分口径敏感性）；Appendix F.4（公开-隐藏 Spearman 与最大排名位移） |
| IBM/AssetOpsBench 仓库 | https://github.com/IBM/AssetOpsBench/tree/neurips_2026_codabench，commit `2d66c7537feccae5a4f6b05ee7112336cde1a196` | Apache-2.0（仓库 `LICENSE`，SHA-256 `c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4`） | `benchmark/experiments/generate_leaderboard.py`（SHA-256 `c185ec107dfbab1b5cd6debd296bd08be8a49eb1e997c874c54c5bd8dfae5ec5`）中的 top-8 匿名公开/隐藏分数数组；`benchmark/experiments/submissions_with_team_final_with_track.csv`（SHA-256 `51510c324971c367e0f7086e4196ee73d3e72b5002c4aad585b8ad2e3ed4d518`）只用于生成不含用户名的汇总统计 |
| 概念锚点论文 | Dhaval C. Patel 等，*Beyond Static Leaderboards: Predictive Validity for the Evaluation of LLM Agents*，arXiv:2606.19704（2026-06-18） | CC BY 4.0（arXiv 页面标注） | 只作为 `patel2026leaderboards` 的问题框架；本目录不摘录其表格，也不把其观点当作数据 |

**署名与改动说明**：本目录只摘录数值表格并转成 CSV；没有改动分数。论文表格中的队伍名保留；Table 13 的 `Planning owner` / `Execution owner` 两列（比赛账号名）**未复制**，以避免二次扩散账号标识。仓库 top-8 数组在源脚本中本来就是匿名 `Team A–H`，本目录照录为 `slot A–H`；两个 track 的 A–H 是各自脚本里的匿名槽位，**不能按 slot 跨 track 拼成同一支队伍**。

## 3. 文件清单

| 文件 | 行数 | 内容 | 生成方式 |
|---|---:|---|---|
| `final_teams.csv` | 11 | `rank, team, c_plan, c_exec, final_f`；来自论文 Table 13 | 手工摘录，保留 3 位小数 |
| `top8_public_hidden.csv` | 16 | `track, slot, public_score, hidden_score`；两轨各 8 行，来自仓库 `generate_leaderboard.py` | 手工摘录，保留 2 位小数 |
| `reported_aggregates.csv` | 2 | 两轨 `n`、唯一公开分数数、公开/隐藏均值、均值差、Table 3 的 Spearman/并列/最大位移、Appendix F.4 的 Spearman/p 值/最大位移 | 同时保留论文内部冲突口径，不做取舍 |
| `scoring_variants.csv` | 4 | 论文 Table 4 的 4 种评分口径（官方、去掉 t-match、两轨等权、t-match×100）的 top-1/top-2/差值 | 手工摘录 |
| `submission_log_summary.csv` | 19 | 300 行提交日志的无用户名汇总（阶段/状态/赛道/唯一账号数/已完成提交分数数） | 由仓库 `submissions_with_team_final_with_track.csv` 统计，原始逐行日志与 `Owner` 不入库 |

本目录 CSV 的 SHA-256（生成后核对）：

| 文件 | SHA-256 |
|---|---|
| `final_teams.csv` | `f3227cd205cfd888ef5f58a181adfb28e2b65bc571d3ce2ea522b8b3843e9985` |
| `top8_public_hidden.csv` | `9f2be60f1ce4a9af1f8914bfcc84c414f0097c488ce3109a2210604a82ac5359` |
| `reported_aggregates.csv` | `e1779d0dfb22c4abb85e47371e17075989fcdacee4c826beb8cb7cf8e991918e` |
| `scoring_variants.csv` | `a4714c01a4e40f917e941aec651adde029476f5a6e01264818c7552e4786e574` |
| `submission_log_summary.csv` | `55e1f915982ebce77b201b9e836c8ca51a7588bcf663201cc6378d8142393292` |

## 4. 规模与字段口径

- **终榜切片（`final_teams.csv`）**：11 行，是论文所说的 149 支注册队伍 → 24 支公开非零 → 11 支完全排名队伍中的最终 11 支。`C_plan`、`C_exec` 是两轨组件分（已含 `t-match` 语义项），`F` 是官方按 `0.4*C_plan + 0.6*C_exec` 合成的最终分（论文 Table 13 说明）。
- **top-8 公开/隐藏切片（`top8_public_hidden.csv`）**：两轨各 8 支匿名队伍，是仓库绘图脚本里硬编码的图示数据，位于原图最上方 8 个槽位；它不是论文 Table 3 的 20 支 Planning / 13 支 Execution 全样本。每轨公开分只有 4 个不同取值，最高公开分在 Planning 有 2 支并列。
- **汇总切片（`reported_aggregates.csv`）**：Paper Table 3 给 Planning `n=20, ρ=0.69`、Execution `n=13, ρ=-0.13, p=0.71`；Appendix F.4 给 Planning `ρ=0.62, p=0.04`、Execution `ρ=-0.13, p=0.71`。两处 Planning 数值不一致；Table 3 的 Planning 最大排名位移为 8，F.4 写 6；Execution 分别为 9 与 8。本表**并列照录**，不擅自选定“正确值”。
- **评分口径切片（`scoring_variants.csv`）**：Table 4 用匿名 Team C/Team A 表示前二；按官方 release 的 top-1/top-2 与 Table 13 的名称顺序可对应 `Team C=Smart Maint. Crew`、`Team A=WaterLevel`（这是由官方顺序推断的映射，论文没有单独给出映射表）。Table 4 的 “No t-match term” 仍是 Team C 第一（差值 0.230），不是翻转；等权与 `t-match×100` 才把 top-1 换成 Team A。
- **提交日志汇总（`submission_log_summary.csv`）**：源 CSV 300 行、11 列，全部为 `Agent_Development` 阶段；`Finished 234 / Failed 53 / Cancelled 9 / Submitting 4`；`Task Planning 140 / Task Execution 85 / 缺失 75`；41 个 `Owner`、27 个 `TeamName`（26 个具名队 + 4 行 Anonymous）；已完赛记录中 Planning 120 行/11 个不同公开分，Execution 62 行/7 个不同公开分。由于含账号名，源 CSV 不复制进仓库，只保留汇总。

## 5. 预处理与质量核查

1. 从 arXiv HTML/PDF 抽取 Table 3、Table 4、Table 13、Appendix F.4，人工核对行名与数值；`final_teams.csv` 的 11 行 `F` 与 `0.4*C_plan+0.6*C_exec` 逐一核对（最大绝对误差 0.0004，来自论文三位小数四舍五入）。
2. `top8_public_hidden.csv` 从 pinned commit 的 `generate_leaderboard.py` 数组直接转录；源脚本 SHA-256 已记录；数组顺序未改。
3. `submission_log_summary.csv` 由源 CSV 用 pandas 聚合，未写回任何用户名/队伍名；聚合口径见 `labs/frontier/b48_leaderboards_pilot.py` 的 `audit_submission_log`（仅对本目录汇总表复算，不联网、不读取源 CSV）。
4. 许可核验：论文 arXiv 页面标注 CC BY 4.0；仓库顶层 `LICENSE` 为 Apache-2.0；两者都允许再分发与改编，需保留署名与许可说明。本目录没有从 Codabench 平台抓取任何登录后才能访问的内容。

## 6. 已知限制与不能声称

- **不是全量原始数据**：没有每队完整公开/隐藏分数对，不能独立重算 Table 3 的 `ρ=0.69`（Planning）或 `ρ=-0.13`（Execution），也不能解决 Table 3 与 F.4 的口径冲突；只能做汇总统计审计（Fisher-z 置信区间、按 n 的置换 p 值）与 top-8 图示切片复算。
- **top-8 切片有选择性**：是按图示/排名截取的顶部 8 个匿名槽位，不是随机抽样；其公开分存在大量并列（8 个槽位只有 4 个不同分值），Spearman 对并列打破方式敏感。top-8 的 `ρ` 与论文全样本 `ρ` 方向/大小不同，只能说明“样本名单、截断与并列处理会改变效度读数”，不能据此断言论文全样本算错。
- **不能外推到 LLM Agent 能力**：变量只是比赛分数，没有模型、任务轨迹或执行环境；这是“排行榜效度统计机制”试点，不是 Agent 能力评测，不是 LLM-as-judge，也不是论文全量复现。
- **小样本**：top-8 每轨 n=8，终榜 n=11；置信区间很宽，任何相关系数都只能作为机制演示，不能当成稳定业务结论。
- **提交日志去标识化**：只发布聚合计数；源日志含公开账号名，未复制入仓库。聚合数可能与平台当前页面不同原因在于快照时间（pinned commit）。