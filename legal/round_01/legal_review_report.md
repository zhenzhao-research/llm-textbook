# 《大模型教科书》v2.3-B72-E1 GitHub 发布版 · 模拟外部法务审阅报告

> **重要声明（请先读）**
> - 本报告由 **模拟外部顶级法务团队** 产出：同一模型按 8 个法务角色、32 个席位分工（`panel_roster.csv`，`is_simulated=true`），**不是真实律师事务所、不是真实律师、不构成法律意见，不产生律师—客户关系**。
> - 本报告只做**发布前风险识别与文本/流程审阅**，未做法律尽调、未联系任何第三方、未核验 2026 年最新法规/判例、未做逐章查重。正式出版、商业发行、付费培训、维权或跨境合规前，必须由具备资质的真实律师复核。
> - 本报告不能替代出版社三审三校，也不能把“模拟审稿/模拟法务”写成真实外部认证。

- **版本/对象**：大模型教科书 `v2.3-B72-E1` GitHub 发布版（基线 commit `ed072aa39944d41caf3fd78e36db86e1b33e2cf5`；含 `round_19` 发布结构与法务修复后的工作树）。
- **日期**：2026-12-27
- **团队设置**：8 个角色 × 4 席 = 32 个模拟席位（L1 版权与出版合同、L2 开源许可、L3 数据与隐私、L4 平台治理、L5 AI 治理、L6 商标/人格权、L7 责任与 takedown、L8 跨境/出口管制/社区）。
- **输出**：本报告、`issue_log.csv`（12 项）、`evidence_log.csv`（12 条）、`roles/L1.md`–`L8.md`、`outputs/legal_decision.md`、`sources.md`、`legal_manifest.json`、`panel_roster.csv`。

## 一、审阅范围

1. 许可与归属：`LICENSE`、`NOTICE`、`LICENSES/`、`CITATION.cff`、`CONTRIBUTING.md`。
2. 披露与安全：`README.md`、`SECURITY.md`、`AI_GENERATION_DISCLOSURE.md`、`docs/EDITION_E1_20261227.md`。
3. 第三方数据：`data/open/` 的 README/数据卡/来源卡与随仓文件（重点 `prompt_injections`、`longpibench`、`hc3`、`uci_sms_spam`）。
4. 构建与发布：`publication/`、`dist/`、E1 Release zip、SHA 文件与交付清单。
5. 审稿与声明：`review/round_18/`、`review/round_19/`、`legal/round_01/`（全部为模拟）。

**不在范围**：67 章正文的逐章查重与引文核对（见 LGL-07，正式出版前做）；任何真实合同、出版社要约、商标注册检索、税务/劳动/数据出境专项；对上游数据集的独立联系与确认。

## 二、总体结论

**CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）**：在保留所有“模拟/非正式审稿/非法律意见/AI 辅助”披露并完成发布前 checklist 的前提下，可按现有分层许可（正文/文档 CC BY-NC-SA 4.0，代码 MIT，第三方数据各自许可）公开 GitHub 开源；**不构成对正式出版或商业用途的法律放行**。

| 统计项 | 结果 |
|---|---|
| issue 总数 | 12（0 blocking；high 2、medium 5、low 5） |
| `mitigated` | 7：LGL-01、03、04、05、09、11、12 |
| `mitigated_residual_risk` | 2：LGL-02、06 |
| `accepted_residual` | 3：LGL-07、08、10 |
| 发布前关闭/缓解 | 9 项（含 2 项带残余风险） |
| 残余风险（披露并接受） | 5 项：LGL-02、06、07、08、10 |
| 正式出版/商用前真实律师复核 | LGL-02、06、07、10；LGL-08 由出版/排版方复核 |

## 三、关键问题清单

| ID | 角色 | 风险 | 状态 | 位置 | 问题 | 已做处置 | 残余风险/下一步 |
|---|---|---|---|---|---|---|---|
| LGL-01 | L1/L2 | high | mitigated | LICENSE、NOTICE | 原 LICENSE 漏 `book/`、`reports/`、`publication/`、`outputs/`、`legal/`、`publication/*.py`；NOTICE 仍 v2.3-B58 | 补全适用目录、MIT 覆盖 `publication/*.py`、NOTICE 升 v2.3-B72-E1；同步 E1 包 | 低；正式出版前真实律师复核许可文本 |
| LGL-02 | L2/L3 | high | mitigated_residual_risk | `data/open/prompt_injections/` | 上游顶层 Apache-2.0 与 dataset_info CC-BY-4.0 冲突，原卡提示再分发/商用前确认；仓库直接分发 parquet，未获书面确认 | 按更严格 CC BY 4.0 署名口径分发、保留原卡、加权利人异议即移除通道 | **中**；如追求零风险改下载脚本并改测试；商用前向上游/律师确认 |
| LGL-03 | L2/L8 | medium | mitigated | CONTRIBUTING.md | 原贡献指南未写入站许可 | 新增“贡献许可”段：代码 MIT、文档 CC BY-NC-SA 4.0，确认有权提交 | 低 |
| LGL-04 | L4/L5 | medium | mitigated | README、AI_GENERATION_DISCLOSURE.md | AI 辅助披露分散，缺境内平台标识提醒 | 新增独立披露文件；写明平台 AI 标识与模拟边界 | 低；平台发布时按规则配置标识 |
| LGL-05 | L6 | low | mitigated | NOTICE | 缺与第三方机构/模型无隶属、无背书声明 | 增加非隶属/无赞助/无背书声明；无第三方 logo | 低 |
| LGL-06 | L3/L4/L7 | medium | mitigated_residual_risk | data/open/、SECURITY.md | 公开数据未逐条 PII 审核（UCI SMS/LongPIBench/HC3 含邮箱样式文本）；无正式 takedown 流程 | 写明私密报告/Issue 移除通道；核实后移除/脱敏并更新数据卡与 SHA | **中**；不作“无 PII/可商用”保证；收到请求即处理 |
| LGL-07 | L1 | medium | accepted_residual | docs/ 67 章正文 | AI 辅助正文未做全量查重；第三方引用是否过量无法自动排除 | 保留来源/引用与移除通道；正式出版前查重 | **中**；正式出版/商用前必须做逐章查重与律师复核 |
| LGL-08 | L1/L2 | low | accepted_residual | E1 PDF 字体 | PDF 嵌入 Noto CJK、TeX Gyre、DejaVu、AR PL UKai 子集；正式印刷需核对字体版本/许可 | 仓库不分发字体文件；记录 `pdffonts` 证据 | 低；出版/排版方正式印刷前复核 |
| LGL-09 | L4 | low | mitigated | prompt_injections、longpibench | 含提示注入/越狱文本，存在双用途误用/平台误判 | 数据卡写明仅离线分类、不执行/不转发指令、不连接工具；无凭据/恶意 payload | 低 |
| LGL-10 | L8 | low | accepted_residual | GitHub 公开仓 | 跨境托管受 GitHub 规则/地域/一般出口管制规则影响；未见明显受控技术 | 公开开源许可与声明；不提交机密/受控技术；必要时镜像 | 低；正式跨境商用前真实律师复核 |
| LGL-11 | L6 | low | mitigated | papers/bibliography.bib、NOTICE | 第三方名称/论文引用的商标与版权边界 | 非隶属声明；引用不改变原论文版权；以自绘图表为主 | 低；正式出版前逐图复核第三方图表 |
| LGL-12 | L5/L7 | medium | mitigated | LICENSE 第 4 节、README | 教材错误可能引发依赖/责任争议 | 保留无担保/责任限制/不构成专业意见；提供纠错渠道 | 低；正式出版/付费培训前评估 E&O |

## 四、分工作流结论（摘要）

- **L1 版权与出版合同**：版权链清楚；开源 CC 副本不可撤回，未来出版社若要求独家/首发，应在合同中把纸本/增订版与已发布 CC 版区分；正式出版前逐章查重（LGL-07）。
- **L2 开源许可**：MIT + CC BY-NC-SA 4.0 分层可并行；NOTICE/LICENSE 修复后一致；`prompt_injections` 是唯一未获上游确认的许可冲突项（LGL-02），已按严格口径署名并保留移除通道，但不要声称“已获上游确认”。
- **L3 数据与隐私**：未发现作者个人邮箱或私钥；LongPIBench 数据卡声明合成；公开数据可能含邮箱样式文本且未逐条 PII 审核；已补私密报告/移除通道（LGL-06）。
- **L4 平台治理**：GitHub 仓库规范；提示注入数据为防御性公开研究数据且有边界；境内平台同步时需按平台规则做 AI 标识与内容审核。
- **L5 AI 治理**：本书是开源教材/代码，不是对外提供生成式 AI 服务的产品；集中披露 AI 辅助、模拟审稿/法务、模拟读者；不得写“真实第三方认证”。
- **L6 商标/人格权**：书名描述性使用；第三方名称仅指称/引用；非隶属声明已补；未用第三方 logo；正式出版前核对图片/引文。
- **L7 责任与 takedown**：按现状提供 + 免责/不构成专业意见；有移除通道；跨法域免责条款效力需真实律师判断。
- **L8 跨境/出口管制/社区**：公开开源教材与 CPU 代码，未见明显受控技术；GitHub 托管与跨境访问属一般平台/出口规则议题，正式商用前复核；贡献许可已补。

## 五、发布前 checklist

- [x] `LICENSE` 覆盖 `book/`、`reports/`、`publication/`（含 `*.tex` 与文档）、`outputs/`、`legal/`、`publication/*.py` MIT、`AI_GENERATION_DISCLOSURE.md`。
- [x] `NOTICE` 版本为 `v2.3-B72-E1`，含第三方数据/非隶属声明。
- [x] `CONTRIBUTING.md` 增加贡献入站许可。
- [x] `AI_GENERATION_DISCLOSURE.md` 新增并在 README 链接。
- [x] `prompt_injections` DATA_CARD/README 写保守 CC BY 4.0 口径、保留原卡、移除通道。
- [x] `SECURITY.md` 与 `data/open/README.md` 写数据/版权移除流程。
- [x] E1 zip 重打并同步 LICENSE/NOTICE/构建说明/脚本；顶层与 `dist/` SHA 更新。
- [x] 保留“模拟审稿/模拟法务/模拟读者/非正式出版/AI 辅助”声明。
- [ ] 正式出版/商用前：逐章查重（LGL-07）、上游书面确认或改下载脚本（LGL-02）、公开数据 PII 专项（LGL-06）、跨境/出口专项（LGL-10）、字体印刷许可（LGL-08），以及真实律师意见。

## 六、正式出版/商用前请真实律师回答的问题

1. CC BY-NC-SA 4.0 开源副本与出版社独家/首发条款如何并存？需要何种“增订版/纸本版”边界？
2. 67 章正文 AI 辅助生成部分的版权归属、查重阈值与引用比例是否满足出版方要求？
3. `prompt_injections` 上游许可冲突如何向上游取得书面确认？如不能，改下载脚本/合成样例的替代方案是否可接受？
4. UCI SMS、HC3、LongPIBench 等公开数据的个人信息/敏感信息风险如何做专项评估与跨境传输合规？
5. 在中国境内以教材/课程/付费培训方式提供时，生成式 AI 与深度合成标识义务、平台/网信要求如何落到页面与 PDF？
6. 商业出版、付费培训、企业内训是否需要单独的著作权许可/商标许可/合同？
7. PDF 嵌入字体（Noto CJK、TeX Gyre、DejaVu、AR PL UKai）在正式印刷/商业发行下的许可与署名要求？
8. 教材错误/实验结论导致教学或工程损失的免责条款在目标法域是否有效？是否需要 E&O 保险？
9. 第三方机构/模型名称、论文引用、图表是否存在商标/版权/不正当竞争风险？正式出版前逐图如何清权？
10. 公开 GitHub 仓库的跨境托管/出口管制/制裁合规，以及境内镜像与社区运营的主体与流程？

## 七、附件

- `legal_manifest.json` — 清单（`is_simulated=true`，基线 commit）
- `panel_roster.csv` — 32 个模拟席位（8 角色 × 4 席）
- `roles/L1.md`–`roles/L8.md` — 各角色模拟意见
- `issue_log.csv` / `evidence_log.csv` — 问题与证据
- `sources.md` — 依据与检索入口
- `outputs/legal_decision.md` — 发布结论

> **再次声明**：本报告是模拟法务审阅，不是真实律师意见；不得作为正式出版、商业发行、诉讼或合规申报的唯一依据。
