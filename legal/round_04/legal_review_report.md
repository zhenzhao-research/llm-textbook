# 《大模型教科书》v2.3-B72-E1 GitHub 发布版 · 模拟外部法务复核报告（round_04）

> **这是模拟法务审阅，不是真实律师意见，不构成法律意见，不产生律师—客户关系。** 本报告由同一模型按 8 个法务角色、32 个模拟席位生成（`is_simulated=true`）；正式出版、商用、机构部署或维权前，必须由具备资质的真实律师复核现行法律与合同。

- 日期：2026-12-27
- 对象：v2.3-B72-E1 GitHub 发布版（基线 commit `eb9191d`）与 E1 电子教学版 zip（39,216,963 字节，SHA-256 `a6f9d974…`）
- 团队：8 个角色 × 4 席 = 32 个模拟席位（`panel_roster.csv`）

## 一、审阅范围

- 仓库：`LICENSE`、`NOTICE`、`LICENSES/`、`README.md`、`CONTRIBUTING.md`、`SECURITY.md`、`AI_GENERATION_DISCLOSURE.md`、`CITATION.cff`、`data/README.md`、`data/open/`、`data/scaling_*.csv`、`papers/bibliography.bib`、`publication/`、`review/`、`legal/`。
- E1 包：`03_说明与许可/` 全部文件、`README_交付清单.md`、`SHA256SUMS.txt`（99 行）与 E1 zip。
- 审阅类型：round_04 独立复核；不直接引用 round_03 结论作为本轮证据，复用的事实均在基线重新核对。

## 二、总体结论

**CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）**：在保留“模拟审稿、非正式审稿结论”“模拟法务、不构成法律意见”“AI 辅助生成”等披露，并完成发布前 checklist 的前提下，可按 CC BY-NC-SA 4.0（正文/文档与项目整理数据）+ MIT（代码）公开 GitHub 开源；不构成对正式出版或商业用途的法律放行。

- 11 项问题：0 blocking、high 2、medium 4、low 5。
- 状态：`mitigated` 4（LGL4-01、02、08、09）；`mitigated_residual_risk` 3（LGL4-03、04、05）；`accepted_residual` 4（LGL4-06、07、10、11）。
- 本轮新增问题：**LGL4-01（high）E1 zip 的许可文本引用 4 个仓库文档（data/README.md、data/open/README.md、data/open/prompt_injections/DATA_CARD.md、papers/bibliography.bib）但包内缺失**；**LGL4-02（medium）scaling 来源题录不完整**。两项均已随 round_22 修复。

## 三、关键问题清单

| ID | 严重度 | 状态 | 摘要 | 证据 |
|---|---|---|---|---|
| LGL4-01 | high | mitigated | E1 包内 LICENSE/NOTICE/LICENSES/README 引用 data/README.md 等 4 个文件但包内缺失；已按相对路径纳入 03_说明与许可/ 并重打 zip（99 行 SHA） | EV-L4-001 |
| LGL4-02 | medium | mitigated | data/README、LICENSE、NOTICE 对 Hoffmann/Epoch replication/Kaplan 引用不完整；已补 3 条完整题录 | EV-L4-002 |
| LGL4-03 | high | mitigated_residual_risk | prompt_injections 上游 Apache-2.0 / CC-BY-4.0 冲突未获书面确认；保留更严格署名与移除通道 | EV-L4-003 |
| LGL4-04 | medium | mitigated_residual_risk | scaling CSV 上游 Hoffmann 2022 / Besiroglu 等 2024 条款未独立核实；已声明不重新许可上游 | EV-L4-004 |
| LGL4-05 | medium | mitigated_residual_risk | 公开数据未逐条 PII 审核；保留移除通道 | EV-L4-005 |
| LGL4-06 | medium | accepted_residual | 67 章正文未逐章查重；正式出版/商用前处理 | EV-L4-006 |
| LGL4-07 | low | accepted_residual | 嵌入字体印刷许可待核 | EV-L4-007 |
| LGL4-08 | low | mitigated | AI 辅助披露与平台 AI 标识 | EV-L4-008 |
| LGL4-09 | low | mitigated | 非隶属/无赞助/无背书声明 | EV-L4-009 |
| LGL4-10 | low | accepted_residual | GitHub 跨境托管/出口管制未做专项 | EV-L4-010 |
| LGL4-11 | low | accepted_residual | Actions 使用可变标签 @v4/@v5，未显式最小 permissions | EV-L4-011 |

## 四、分工作流结论（摘要）

- **L1 版权与出版合同**：新增 LGL4-01/02 修复后许可与题录可核；67 章查重、字体许可仍为残余风险。
- **L2 开源许可**：LICENSE/NOTICE/LICENSES 与 data/README、E1 包内随附文档口径一致；prompt_injections 冲突仍是最高残余。
- **L3 数据与隐私**：scaling 数据边界与题录补齐；公开数据 PII 未逐条审核，保留移除通道。
- **L4 平台治理与内容合规**：AI 披露保留；Actions 标签建议后续 pin SHA。
- **L5 AI 治理与监管**：AI 辅助披露与教育非正式出版声明保留。
- **L6 商标、人格权与广告**：非隶属/无赞助/无背书声明保留。
- **L7 侵权责任与争议解决**：无担保、责任限制与 SECURITY 移除通道保留。
- **L8 跨境、出口管制与社区治理**：跨境/出口管制未做专项，保留披露。

## 五、发布前 checklist

- [x] LICENSE/NOTICE/LICENSES/README 与 E1 包内 `03_说明与许可/` 引用文件自包含（4 个参考文档已随包）
- [x] E1 包内 `SHA256SUMS.txt` 99 行全 OK；顶层/`dist/` SHA 校验通过
- [x] README/CITATION/REVIEW/LEGAL/PACKAGE_MAP/CHANGELOG 同步到 round_22 / legal round_04（22 轮）
- [x] 保留“模拟审稿、非正式审稿结论”“模拟法务、非真实律师、不构成法律意见”“AI 辅助生成”披露
- [x] 数据许可边界：scaling CSV 项目整理部分 CC BY-NC-SA 4.0；不重新许可上游；完整题录
- [ ] 正式出版/商用前：真实律师复核、逐章查重、PII 专项、prompt_injections 与 scaling 上游确认、字体印刷许可、跨境/出口专项

## 六、正式出版/商用前请真实律师回答的问题

1. `prompt_injections` 的 Apache-2.0 / CC-BY-4.0 metadata 冲突如何处置，直接分发 parquet 是否需要书面许可或改下载脚本？
2. `data/scaling_*.csv` 依据 Hoffmann 2022 与 Besiroglu 等 2024 整理的数值表，再分发是否构成改编或数据库权利使用？
3. 公开数据（UCI SMS、LongPIBench、HC3 等）中的邮箱样式文本是否构成个人信息，是否需要事前 PII 清理或单独告知？
4. 67 章正文与 76 张图在正式出版前需进行何种范围的查重与第三方图表清权？
5. E1 PDF 嵌入的 Noto CJK、TeX Gyre、DejaVu、AR PL UKai 等字体子集是否满足印刷发行许可？
6. CC BY-NC-SA 4.0 的“非商业”边界是否覆盖机构内付费培训、企业内训与配套服务？
7. 与出版社签订独家/非独家合同后，已公开 GitHub 的 CC BY-NC-SA 4.0 授权还能否继续有效？是否需要双许可或版本冻结？
8. 国内正式出版/网络出版所需的 ISBN、网络出版服务许可、AI 生成内容标识与平台报备要求？
9. GitHub 跨境托管与境外访问是否涉及数据出境、出口管制或制裁合规专项？
10. 如权利人提出移除请求，现有 SECURITY/Issue 流程与留存证据是否足够？

## 七、附件

- `panel_roster.csv`（32 个模拟席位）
- `issue_log.csv`（11 项）、`evidence_log.csv`（EV-L4-001…EV-L4-011）
- `roles/L1.md`–`L8.md`（8 个角色意见）
- `outputs/legal_decision.md`（模拟发布结论）
- `sources.md`（检索入口）
- `legal_manifest.json`（清单与资产哈希）
