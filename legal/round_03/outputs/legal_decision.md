# 模拟法务团队发布结论（legal/round_03）

**性质**：模拟外部顶级法务团队（8 角色 32 席，round_03 独立复核），**不是真实律师、不构成法律意见**。  
**对象**：大模型教科书 v2.3-B72-E1 GitHub 发布版（基线 commit `d45915e`，含 round_21 修复后的 `data/README.md`、LICENSE/NOTICE、CI、索引同步与 E1 zip `d898f5d3...`）。  
**日期**：2026-12-27

## 决策

**CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）** — 在保留“模拟审稿、非正式审稿结论”“模拟法务、不构成法律意见”“AI 辅助生成”等披露、并完成发布前检查的前提下，可按 CC BY-NC-SA 4.0（正文/文档与项目整理数据）+ MIT（代码）公开 GitHub 开源；不构成对正式出版或商业用途的法律放行。

## 统计

- issue 总数：11（0 blocking；high 2、medium 3、low 6）
- 状态：`mitigated` 4（LGL3-01、07、08、11）；`mitigated_residual_risk` 3（LGL3-02、03、04）；`accepted_residual` 4（LGL3-05、06、09、10）
- 发布前已关闭/缓解：7 项（含 3 项带残余风险）；残余风险接受并披露：7 项（LGL3-02、03、04、05、06、09、10）
- 正式出版/商用前需真实律师复核：LGL3-02（scaling 上游条款）、LGL3-03（prompt_injections 上游确认）、LGL3-04（公开数据 PII/takedown）、LGL3-05（正文查重）、LGL3-09（跨境/出口管制）；LGL3-06（字体许可）由出版/排版方复核

## 本轮相对 round_02 的新发现

- LGL3-01（high）：`data/scaling_points_chinchilla.csv` 与 `data/scaling_published_coefficients.csv` 落在 LICENSE 的许可空白区；已在 round_21 新增 `data/README.md`、更新 LICENSE 第 1/3 节、NOTICE、LICENSES/README.md 与 CITATION，并同步 E1 zip。
- LGL3-02（medium）：上述 scaling 数据的上游（Hoffmann 2022 / Epoch AI replication）条款未独立核实；已披露为残余中风险。
- LGL3-10（low）：CI 使用可变 Actions 标签；round_21 已补 `lint_specs.py` 门禁，但仍建议后续 pin SHA。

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