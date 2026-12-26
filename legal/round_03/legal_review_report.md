# 《大模型教科书》v2.3-B72-E1 GitHub 发布版 · 模拟外部法务复核报告（round_03）

> **重要声明（请先读）**
> - 本报告由 **模拟外部顶级法务团队** 产出：同一模型按 8 个法务角色、32 个席位分工（`panel_roster.csv`，`is_simulated=true`），**不是真实律师事务所、不是真实律师、不构成法律意见，不产生律师—客户关系**。
> - 本报告是 round_03 独立复核：重新检查 round_21 基线及修复后的文本，不沿用 round_02 结论作为依据；仍未做法律尽调、未联系任何第三方、未核验 2026 年最新法规/判例、未做逐章查重。正式出版、商业发行、付费培训、维权或跨境合规前，必须由具备资质的真实律师复核。
> - 本报告不能替代出版社三审三校，也不能把“模拟审稿/模拟法务”写成真实外部认证。

- **版本/对象**：大模型教科书 `v2.3-B72-E1` GitHub 发布版（基线 commit `d45915e0ec2fc55c907b07b9d24b26888cfd99e3`；含 round_21 修复：`data/README.md`、LICENSE/NOTICE、CI、发布索引同步与 E1 zip 重打）。
- **日期**：2026-12-27
- **团队设置**：8 个角色 × 4 席 = 32 个模拟席位（L1 版权与出版合同、L2 开源许可、L3 数据与隐私、L4 平台治理、L5 AI 治理、L6 商标/人格权、L7 责任与 takedown、L8 跨境/出口管制/社区）。
- **输出**：本报告、`issue_log.csv`（11 项）、`evidence_log.csv`（11 条）、`roles/L1.md`–`L8.md`、`outputs/legal_decision.md`、`sources.md`、`legal_manifest.json`、`panel_roster.csv`。

## 一、审阅范围

1. 许可与归属：`LICENSE`、`NOTICE`、`LICENSES/`、`CITATION.cff`、`CONTRIBUTING.md`、`data/README.md`、`data/open/README.md`。
2. 披露与安全：`README.md`、`SECURITY.md`、`AI_GENERATION_DISCLOSURE.md`、`docs/RELEASE_v2.3-B72-E1.md`。
3. 第三方数据：`data/open/` 的数据卡/来源卡与随仓文件（重点 `prompt_injections`、`longpibench`、`hc3`、`uci_sms_spam`）；`data/scaling_points_chinchilla.csv`、`data/scaling_published_coefficients.csv`。
4. 构建与发布：`publication/`、`dist/`、E1 Release zip（SHA-256 `d898f5d3...`）、顶层与包内 SHA 文件；CI 配置。
5. 审稿与声明：`review/round_18/`、`review/round_19/`、`review/round_20/`、`review/round_21/`、`legal/round_01/`–`round_03/`（全部为模拟）。

**不在范围**：67 章正文逐章查重与引文核对（LGL3-05，正式出版前做）；任何真实合同、出版社要约、商标注册检索、税务/劳动/数据出境专项；对上游数据集的独立联系与书面确认。

## 二、总体结论

**CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）**：在保留所有“模拟/非正式审稿/非法律意见/AI 辅助”披露并完成发布前 checklist 的前提下，可按现有分层许可（正文/文档 CC BY-NC-SA 4.0，代码 MIT，第三方数据各自许可）公开 GitHub 开源；**不构成对正式出版或商业用途的法律放行**。

| 统计项 | 结果 |
|---|---|
| issue 总数 | 11（0 blocking；high 2、medium 3、low 6） |
| `mitigated` | 4：LGL3-01、07、08、11 |
| `mitigated_residual_risk` | 3：LGL3-02、03、04 |
| `accepted_residual` | 4：LGL3-05、06、09、10 |
| 发布前关闭/缓解 | 7 项（含 3 项带残余风险） |
| 残余风险（披露并接受） | 7 项：LGL3-02、03、04、05、06、09、10 |
| 正式出版/商用前真实律师复核 | LGL3-02、03、04、05、09；LGL3-06 由出版/排版方复核 |

## 三、关键问题清单

| ID | 角色 | 风险 | 状态 | 位置 | 问题 | 已做处置 | 残余风险/下一步 |
|---|---|---|---|---|---|---|---|
| LGL3-01 | L2/L3 | high | mitigated | `LICENSE:7,23`、`NOTICE:5`、`LICENSES/README.md:5`、`CITATION.cff:26`、`data/README.md` | 两份 scaling CSV（244 + 15 数据行）未明确适用许可；原 LICENSE 只写 `data/` 文档/数据卡与 `data/open/` 第三方数据集，存在许可空白 | 新增 `data/README.md`；LICENSE 第 3 节明确项目整理部分 CC BY-NC-SA 4.0、不重新许可上游；NOTICE/LICENSES/CITATION 同步；E1 zip 重打 | 低；上游条款仍见 LGL3-02 |
| LGL3-02 | L2 | medium | mitigated_residual_risk | `data/README.md`、两份 scaling CSV | 依据 Hoffmann 2022 / Epoch AI replication 整理；上游再分发条款未独立核实 | data/README 保留来源、数字化说明与“上游优先、不重新许可”口径；保留移除通道 | **中**；商用/再分发前核对上游条款；必要时取得书面确认或改下载脚本 |
| LGL3-03 | L2/L3 | high | mitigated_residual_risk | `data/open/prompt_injections/DATA_CARD.md`、`NOTICE:6` | 上游 Apache-2.0 / CC-BY-4.0 冲突未获书面确认，仓库直接分发 parquet | 继续按更严格 CC BY 4.0 署名口径分发，保留原卡与移除通道 | **中高**；商用前向上游确认或改下载脚本 |
| LGL3-04 | L3/L7 | medium | mitigated_residual_risk | `data/open/README.md`、`SECURITY.md` | 公开数据未逐条 PII 审核；不作“无 PII/可商用”保证 | 保留私密报告、核实移除/脱敏、更新数据卡与 SHA 的流程 | **中**；商用前 PII 专项 |
| LGL3-05 | L1 | medium | accepted_residual | `docs/` 67 章正文 | 67 章正文未全量逐章查重 | 保留非正式出版与 AI 披露；正式出版前查重 | **中**；正式出版/商用前逐章查重与真实律师复核 |
| LGL3-06 | L1/L2 | low | accepted_residual | E1 PDF 字体 | 嵌入 16 个字体子集（Noto CJK、TeX Gyre、DejaVu、AR PL UKai 等） | 仓库不分发字体文件；保留 `pdffonts` 证据 | 低；出版/排版方正式印刷前复核 |
| LGL3-07 | L4/L5 | low | mitigated | `AI_GENERATION_DISCLOSURE.md`、README/CITATION | AI 辅助披露需独立可检索；境内平台发布需配置平台侧 AI 标识 | 独立披露文件存在并被引用 | 低；平台发布时按规则配置标识 |
| LGL3-08 | L6 | low | mitigated | `NOTICE:5-12` | 需保持与第三方无隶属/赞助/背书声明，且数据说明不暗示背书 | NOTICE 保留非隶属声明；data/README 仅为来源说明 | 低；正式出版前逐图复核第三方图表与引文 |
| LGL3-09 | L8 | low | accepted_residual | GitHub 公开仓 | 跨境托管/出口管制/制裁未做专项分析 | 公开教材与 CPU 代码未见明显受控技术；模型权重不分发 | 低；正式跨境商用前真实律师复核，必要时境内镜像 |
| LGL3-10 | L4 | low | accepted_residual | `.github/workflows/ci.yml` | Actions 用 `@v4`/`@v5` 可变标签非 commit SHA，未显式最小 permissions | CI 本轮已补 `lint_specs.py`；后续 pin SHA 与最小 permissions | 低；不阻断本次开源发布 |
| LGL3-11 | L2/L4 | low | mitigated | `CONTRIBUTING.md:52`、`docs/RELEASE_v2.3-B72-E1.md` | 此前 PDF 口径矛盾已修复，需确认本轮仍一致 | 重读确认区分已交付 E1 A4 PDF 与正式出版 EPUB/书签分页；RELEASE 资产表一致 | 低；后续改版同步更新 |

## 四、分工作流结论（摘要）

- **L1 版权与出版合同**：版权署名与分层许可清楚；已发布 CC 副本不可撤回，出版社若要求独家/首发，需在合同里区分纸本/增订版与既有开源版；正式出版前逐章查重（LGL3-05）。
- **L2 开源许可**：round_21 修复后 scaling CSV 不再落在许可空白区；`LICENSE` 第 3 节、`data/README.md`、`NOTICE`、`LICENSES/README.md` 与 `CITATION.cff` 统一口径；`prompt_injections` 与 scaling 上游条款仍是残余风险（LGL3-02、LGL3-03），不得声称“已获上游确认”。
- **L3 数据与隐私**：未发现作者个人邮箱或密钥；LongPIBench 数据卡声明合成；公开数据未逐条 PII 审核；已保留私密报告/移除通道（LGL3-04）。
- **L4 平台治理**：GitHub 仓库规范；提示注入数据为防御性公开研究数据且有边界；CI 已补 `lint_specs.py` 门禁；境内平台同步时需按平台规则做 AI 标识与内容审核；Actions 标签加固为低风险建议（LGL3-10）。
- **L5 AI 治理**：开源教材/代码不是对外生成式 AI 服务；集中披露 AI 辅助、模拟审稿/法务/读者；不得写“真实第三方认证”。
- **L6 商标/人格权**：书名描述性使用；第三方名称仅指称/引用；非隶属声明持续保留；未用第三方 logo；正式出版前核对图片/引文并做商标检索。
- **L7 责任与 takedown**：按现状提供 + 免责/不构成专业意见；有移除通道；跨法域免责条款效力需真实律师判断。
- **L8 跨境/出口管制/社区**：公开开源教材与 CPU 代码，未见明显受控技术；GitHub 托管与跨境访问属一般平台/出口规则议题，正式商用前复核；贡献许可已存在。

## 五、发布前 checklist

- [x] `LICENSE` 第 1 节覆盖 `book/`、`docs/`、`plots/`、`publication/`（文档/模板/`*.tex`/`*.latex`/`plots_png/`）、`frontier/`、`papers/`、`review/`、`legal/`、`reports/`、`outputs/`、`logs/`、`data/` 文档与数据卡（含 `data/README.md`）、`.github/`、根元数据与 `pyproject.toml`/`requirements-lock.txt`。
- [x] `LICENSE` 第 3 节明确 `data/scaling_*.csv` 项目整理部分 CC BY-NC-SA 4.0、不重新许可上游；`data/README.md` 记录来源、字段、行数与上游指引。
- [x] `NOTICE` 已同步 scaling 数据说明并保留第三方数据/非隶属声明。
- [x] `CONTRIBUTING.md` 有贡献入站许可，且 PDF 口径与 E1 交付一致。
- [x] `AI_GENERATION_DISCLOSURE.md` 存在并被 README/CITATION 引用。
- [x] `prompt_injections` DATA_CARD/README 写保守 CC BY 4.0 口径、保留原卡、移除通道。
- [x] `SECURITY.md` 与 `data/open/README.md`、`data/README.md` 写数据/版权移除流程。
- [x] E1 zip 已用新 LICENSE/NOTICE 重打（`d898f5d3...`，39,189,203 字节）；顶层与 `dist/` SHA 更新；包内 95 行 SHA 校验通过。
- [x] CI 已补 `python tools/lint_specs.py`。
- [x] 保留“模拟审稿/模拟法务/模拟读者/非正式出版/AI 辅助”声明。
- [ ] 正式出版/商用前：逐章查重（LGL3-05）、上游书面确认或改下载脚本（LGL3-02/03）、公开数据 PII 专项（LGL3-04）、跨境/出口专项（LGL3-09）、字体印刷许可（LGL3-06），以及真实律师意见。

## 六、正式出版/商用前请真实律师回答的问题

1. CC BY-NC-SA 4.0 开源副本与出版社独家/首发条款如何并存？需要何种“增订版/纸本版”边界？
2. 67 章正文 AI 辅助生成/整理部分的版权归属、查重阈值与引用比例是否满足出版方要求？
3. `prompt_injections` 与 `data/scaling_*.csv` 的上游条款如何取得书面确认？如不能，改下载脚本/仅合成样例的方案是否可接受？
4. UCI SMS、HC3、LongPIBench 等公开数据的个人信息/敏感信息风险如何做专项评估与跨境传输合规？
5. 在中国境内以教材/课程/付费培训方式提供时，生成式 AI 与深度合成标识义务、平台/网信要求如何落到页面与 PDF？
6. 商业出版、付费培训、企业内训是否需要单独的著作权许可/商标许可/合同？
7. PDF 嵌入字体在正式印刷/商业发行下的许可与署名要求？
8. 教材错误/实验结论导致教学或工程损失的免责条款在目标法域是否有效？是否需要 E&O 保险？
9. 第三方机构/模型名称、论文引用、图表是否存在商标/版权/不正当竞争风险？正式出版前逐图如何清权？
10. 公开 GitHub 仓库的跨境托管/出口管制/制裁合规，以及境内镜像与社区运营的主体与流程？

## 七、附件

- `issue_log.csv`（11 项）、`evidence_log.csv`（11 条）
- `roles/L1.md`–`L8.md`（8 个角色，每角色 4 席，见 `panel_roster.csv`）
- `outputs/legal_decision.md`
- `sources.md`、`legal_manifest.json`、`README.md`

> 再次声明：以上为**模拟法务复核**，不是真实律师意见；未联系任何第三方、未做法律尽调、未核验 2026 年最新法规/判例。正式出版、商业发行或付费培训前，请由具备资质的真实律师复核。