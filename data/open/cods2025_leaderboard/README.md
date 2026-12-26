# `data/open/cods2025_leaderboard`（B48）

CODS 2025 AssetOpsBench Challenge 公开榜单切片，供 `6.6 patel2026leaderboards` 的 CPU 机制试点使用：

- `final_teams.csv`：论文 Table 13 的 11 支完全排名队伍（`C_plan` / `C_exec` / `F`）。
- `top8_public_hidden.csv`：IBM/AssetOpsBench 仓库 `generate_leaderboard.py` 的 top-8 匿名公开/隐藏分数（两轨各 8 槽位）。
- `reported_aggregates.csv`：论文 Table 3 与 Appendix F.4 的两轨汇总，含论文内部冲突口径（照录）。
- `scoring_variants.csv`：论文 Table 4 的 4 种评分口径 top-1/top-2/差值。
- `submission_log_summary.csv`：300 行提交日志的无用户名汇总，源 CSV 不入库。

来源、许可、字段口径、SHA-256 与不能声称的边界见 `DATA_CARD.md`。**本目录不是比赛全量原始数据，也没有每队公开/隐藏分数对。**

快速复算：`python -m labs.frontier.b48_leaderboards_pilot` → `outputs/vApp/b48_leaderboards_pilot.json`。