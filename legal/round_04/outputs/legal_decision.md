# 模拟法务团队发布结论（legal/round_04）

**性质**：模拟外部顶级法务团队（8 角色 32 席，round_04 独立复核），**不是真实律师、不构成法律意见**。  
**对象**：大模型教科书 v2.3-B72-E1 GitHub 发布版（基线 commit `eb9191d`，含 round_22 修复后的 E1 zip `a6f9d974…`、LICENSE `5ae9dc8b…`、NOTICE `76d37364…`、data/README `daaa361d…`）。  
**日期**：2026-12-27

## 决策

**CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）** — 在保留“模拟审稿、非正式审稿结论”“模拟法务、不构成法律意见”“AI 辅助生成”等披露，并完成发布前检查的前提下，可按 CC BY-NC-SA 4.0（正文/文档与项目整理数据）+ MIT（代码）公开 GitHub 开源；不构成对正式出版或商业用途的合法放行。

## 统计

- issue 总数：11（0 blocking；high 2、medium 4、low 5）
- 状态：`mitigated` 4（LGL4-01、02、08、09）；`mitigated_residual_risk` 3（LGL4-03、04、05）；`accepted_residual` 4（LGL4-06、07、10、11）
- 发布前已关闭/缓解：7 项（含 3 项带残余风险）；残余风险接受并披露：7 项（LGL4-03、04、05、06、07、10、11）
- 正式出版/商用前需真实律师复核：LGL4-03（prompt_injections 上游确认）、LGL4-04（scaling 上游条款）、LGL4-05（公开数据 PII/移除）、LGL4-06（正文查重）、LGL4-10（跨境/出口管制）；LGL4-07（字体许可）由出版/排版方复核

## 本轮相对 round_03 的新发现

- LGL4-01（high）：E1 电子教学版 zip 的 LICENSE/NOTICE/LICENSES/README.md 引用 `data/README.md`、`data/open/README.md`、`data/open/prompt_injections/DATA_CARD.md`、`papers/bibliography.bib`，但 E1 包内无这些文件；已在 round_22 修复：4 个参考文档按 `03_说明与许可/` 下相对路径随包，`README_交付清单.md` 与电子教学版说明已更新，`SHA256SUMS.txt` 99 行，E1 zip 重打为 39,216,963 字节（SHA `a6f9d974…`）。
- LGL4-02（medium）：`data/README.md`、`LICENSE`、`NOTICE` 对 Epoch AI replication / Kaplan 的引用不完整；已补完整题录（Hoffmann 2022 arXiv:2203.15556、Kaplan 2020 arXiv:2001.08361、Besiroglu et al. 2024 arXiv:2404.10102），并同步 E1 包。

## 必须保留的声明

1. 本仓库是电子教学版（非正式出版），未经出版社三审三校，无 ISBN。
2. 审稿与读者数据均为模拟（is_simulated=true）；真实外部验证为 0/1000 读者、0 家机构。
3. 法务审阅为模拟（同一模型 8 角色 32 席），不是真实律师、不构成法律意见。
4. 正文、代码、图表与文档使用过 AI 辅助生成与修订。
5. 正式出版、商业发行或付费培训前，必须另行取得著作权人许可并咨询具备资质的真实律师。

## 不建议的做法

- 把本报告当作真实律师事务所的法律意见书、尽调报告或合规证明。
- 删除“模拟/非正式审稿/非法律意见/AI 辅助”限定语。
- 在未取得上游书面确认或未改下载脚本前，将 `prompt_injections` 或 `data/scaling_*.csv` 单独打包商用。
- 未做逐章查重与真实律师审阅就签订独家出版合同或开展付费培训。
