# 《大模型教科书》v2.3-B72-E1 GitHub 发布版 · 模拟外部法务复核报告（round_02）

> **重要声明（请先读）**
> - 本报告由 **模拟外部顶级法务团队** 产出：同一模型按 8 个法务角色、32 个席位分工（`panel_roster.csv`，`is_simulated=true`），**不是真实律师事务所、不是真实律师、不构成法律意见，不产生律师—客户关系**。
> - 本报告是 round_02 独立复核：重新检查 round_20 基线与 round_20 修复后的文本，不沿用 round_01 结论作为依据；仍未做法律尽调、未联系任何第三方、未核验 2026 年最新法规/判例、未做逐章查重。正式出版、商业发行、付费培训、维权或跨境合规前，必须由具备资质的真实律师复核。
> - 本报告不能替代出版社三审三校，也不能把“模拟审稿/模拟法务”写成真实外部认证。

- **版本/对象**：大模型教科书 `v2.3-B72-E1` GitHub 发布版（基线 commit `703fe7ba384fc3e12e36fe607057b80eaab0b5c8`；含 round_20 对 LICENSE、CONTRIBUTING、README/CITATION 的修复与 E1 zip 重打）。
- **日期**：2026-12-27
- **团队设置**：8 个角色 × 4 席 = 32 个模拟席位（L1 版权与出版合同、L2 开源许可、L3 数据与隐私、L4 平台治理、L5 AI 治理、L6 商标/人格权、L7 责任与 takedown、L8 跨境/出口管制/社区）。
- **输出**：本报告、`issue_log.csv`（10 项）、`evidence_log.csv`（10 条）、`roles/L1.md`–`L8.md`、`outputs/legal_decision.md`、`sources.md`、`legal_manifest.json`、`panel_roster.csv`。

## 一、审阅范围

1. 许可与归属：`LICENSE`、`NOTICE`、`LICENSES/`、`CITATION.cff`、`CONTRIBUTING.md`。
2. 披露与安全：`README.md`、`SECURITY.md`、`AI_GENERATION_DISCLOSURE.md`、`docs/EDITION_E1_20261227.md`。
3. 第三方数据：`data/open/` 的 README/数据卡/来源卡与随仓文件（重点 `prompt_injections`、`longpibench`、`hc3`、`uci_sms_spam`）。
4. 构建与发布：`publication/`、`dist/`、E1 Release zip（SHA-256 `1f5faff...`）、顶层与包内 SHA 文件。
5. 审稿与声明：`review/round_18/`、`review/round_19/`、`review/round_20/`、`legal/round_01/`（全部为模拟）。

**不在范围**：67 章正文逐章查重与引文核对（LGL2-04，正式出版前做）；任何真实合同、出版社要约、商标注册检索、税务/劳动/数据出境专项；对上游数据集的独立联系与确认。

## 二、总体结论

**CLEARED FOR PUBLIC OPEN-SOURCE RELEASE WITH DISCLOSURES（模拟）**：在保留所有“模拟/非正式审稿/非法律意见/AI 辅助”披露并完成发布前 checklist 的前提下，可按现有分层许可（正文/文档 CC BY-NC-SA 4.0，代码 MIT，第三方数据各自许可）公开 GitHub 开源；**不构成对正式出版或商业用途的法律放行**。

| 统计项 | 结果 |
|---|---|
| issue 总数 | 10（0 blocking；high 2、medium 2、low 6） |
| `mitigated` | 4：LGL2-01、06、07、09 |
| `mitigated_residual_risk` | 2：LGL2-02、03 |
| `accepted_residual` | 4：LGL2-04、05、08、10 |
| 发布前关闭/缓解 | 6 项（含 2 项带残余风险） |
| 残余风险（披露并接受） | 6 项：LGL2-02、03、04、05、08、10 |
| 正式出版/商用前真实律师复核 | LGL2-02、03、04、08；LGL2-05 由出版/排版方复核 |

## 三、关键问题清单

| ID | 角色 | 风险 | 状态 | 位置 | 问题 | 已做处置 | 残余风险/下一步 |
|---|---|---|---|---|---|---|---|
| LGL2-01 | L1/L2 | high | mitigated | `LICENSE:7` | round_20 基线 LICENSE 漏 `frontier/`（32）、`papers/`（1 bib）、`publication/plots_png/`（76 PNG）、`.github/`（2）与 `pyproject.toml`/`requirements-lock.txt` 等配置元数据 | round_20 补全 LICENSE 第 1 节并同步 E1 zip；新 LICENSE SHA `84b31e...`；包内 95 行 SHA 校验全 OK | 低；正式出版前真实律师复核许可文本 |
| LGL2-02 | L2/L3 | high | mitigated_residual_risk | `data/open/prompt_injections/` | 上游顶层 Apache-2.0 与 dataset_info CC-BY-4.0 冲突，原卡提示再分发/商用前确认；仓库直接分发 parquet，未获书面确认 | 按更严格 CC BY 4.0 署名口径分发、保留原卡、加权利人异议即移除通道 | **中**；如追求零风险改下载脚本并改 B47 测试；商用前向上游/律师确认 |
| LGL2-03 | L3/L4/L7 | medium | mitigated_residual_risk | `data/open/`、`SECURITY.md` | 公开数据未逐条 PII 审核（UCI SMS/LongPIBench/HC3 可能含邮箱样式文本）；无“无 PII/可商用”保证 | 写明私密报告/Issue 移除通道；核实后移除/脱敏并更新数据卡与 SHA | **中**；商用前 PII 专项；收到请求即处理 |
| LGL2-04 | L1 | medium | accepted_residual | `docs/` 67 章正文 | AI 辅助正文未做全量查重；第三方引用比例无法自动排除 | 保留来源/引用与移除通道；正式出版前查重 | **中**；正式出版/商用前逐章查重与真实律师复核 |
| LGL2-05 | L1/L2 | low | accepted_residual | E1 PDF 字体 | 嵌入 16 个字体子集（Noto CJK、TeX Gyre、DejaVu Sans Mono、AR PL UKai 等）；正式印刷需核对字体许可/署名 | 仓库不分发字体文件；记录 `pdffonts` 证据 | 低；出版/排版方正式印刷前复核 |
| LGL2-06 | L4/L5 | low | mitigated | `AI_GENERATION_DISCLOSURE.md`、README/CITATION | AI 辅助披露需独立可检索；境内平台发布要配置平台侧 AI 标识 | 独立披露文件存在并被 README/CITATION 引用 | 低；平台发布时按规则配置标识 |
| LGL2-07 | L6 | low | mitigated | `NOTICE` | 缺与第三方机构/模型/产品无隶属、无赞助、无背书声明 | NOTICE 已含非隶属声明；未使用第三方 logo | 低；正式出版前逐图复核第三方图表 |
| LGL2-08 | L8 | low | accepted_residual | GitHub 公开仓 | 跨境托管/出口管制/制裁未做专项分析 | 公开教材与 CPU 代码未见明显受控技术；许可证公开透明 | 低；正式跨境商用前真实律师复核，必要时境内镜像 |
| LGL2-09 | L2/L4 | low | mitigated | `CONTRIBUTING.md:52` | “PDF/EPUB 不作为本版交付承诺”与已交付 E1 PDF 矛盾 | round_20 改为区分已交付 E1 A4 PDF 与正式出版 EPUB/排版；TB-9-002 verified | 低 |
| LGL2-10 | L4 | low | accepted_residual | `.github/workflows/ci.yml` | Actions 使用 `@v4`/`@v5` 可变标签非 commit SHA，未显式最小 permissions | CI 仅跑公开测试/lint，无 secrets；后续 pin SHA 加固 | 低；不阻断本次开源发布 |

## 四、分工作流结论（摘要）

- **L1 版权与出版合同**：版权署名与分层许可清楚；已发布 CC 副本不可撤回，出版社若要求独家/首发，需在合同里区分纸本/增订版与既有开源版；正式出版前逐章查重（LGL2-04）。
- **L2 开源许可**：round_20 修复后 LICENSE 明文覆盖 `frontier/`、`papers/`、`publication/plots_png/`、`.github/` 与配置元数据；`publication/*.py` 仍为 MIT；`prompt_injections` 是唯一未获上游确认的许可冲突项（LGL2-02），已按严格口径署名并保留移除通道，不得声称“已获上游确认”。
- **L3 数据与隐私**：未发现作者个人邮箱或私钥；LongPIBench 数据卡声明合成；公开数据未逐条 PII 审核；已补私密报告/移除通道（LGL2-03）。
- **L4 平台治理**：GitHub 仓库规范；提示注入数据为防御性公开研究数据且有边界；境内平台同步时需按平台规则做 AI 标识与内容审核；CI 供应链加固为低风险建议（LGL2-10）。
- **L5 AI 治理**：开源教材/代码不是对外生成式 AI 服务；集中披露 AI 辅助、模拟审稿/法务/读者；不得写“真实第三方认证”。
- **L6 商标/人格权**：书名描述性使用；第三方名称仅指称/引用；非隶属声明已补；未用第三方 logo；正式出版前核对图片/引文并做商标检索。
- **L7 责任与 takedown**：按现状提供 + 免责/不构成专业意见；有移除通道；跨法域免责条款效力需真实律师判断。
- **L8 跨境/出口管制/社区**：公开开源教材与 CPU 代码，未见明显受控技术；GitHub 托管与跨境访问属一般平台/出口规则议题，正式商用前复核；贡献许可已补。

## 五、发布前 checklist

- [x] `LICENSE` 第 1 节覆盖 `book/`、`docs/`、`plots/`、`publication/`（文档/模板/`*.tex`/`*.latex`/`plots_png/`）、`frontier/`、`papers/`、`review/`、`legal/`、`reports/`、`outputs/`、`logs/`、`data/` 文档、`.github/`、根元数据与 `pyproject.toml`/`requirements-lock.txt`。
- [x] `NOTICE` 版本为 `v2.3-B72-E1`，含第三方数据/非隶属声明。
- [x] `CONTRIBUTING.md` 有贡献入站许可，且 PDF 口径与 E1 交付一致。
- [x] `AI_GENERATION_DISCLOSURE.md` 存在并被 README/CITATION 引用。
- [x] `prompt_injections` DATA_CARD/README 写保守 CC BY 4.0 口径、保留原卡、移除通道。
- [x] `SECURITY.md` 与 `data/open/README.md` 写数据/版权移除流程。
- [x] E1 zip 重打并同步 LICENSE 与交付清单；顶层与 `dist/` SHA 更新；包内 95 行 SHA 校验通过。
- [x] 保留“模拟审稿/模拟法务/模拟读者/非正式出版/AI 辅助”声明。
- [ ] 正式出版/商用前：逐章查重（LGL2-04）、上游书面确认或改下载脚本（LGL2-02）、公开数据 PII 专项（LGL2-03）、跨境/出口专项（LGL2-08）、字体印刷许可（LGL2-05），以及真实律师意见。

## 六、正式出版/商用前请真实律师回答的问题

1. CC BY-NC-SA 4.0 开源副本与出版社独家/首发条款如何并存？需要何种“增订版/纸本版”边界？
2. 67 章正文 AI 辅助生成部分的版权归属、查重阈值与引用比例是否满足出版方要求？
3. `prompt_injections` 上游许可冲突如何取得书面确认？如不能，改下载脚本/合成样例的替代方案是否可接受？
4. UCI SMS、HC3、LongPIBench 等公开数据的个人信息/敏感信息风险如何做专项评估与跨境传输合规？
5. 在中国境内以教材/课程/付费培训方式提供时，生成式 AI 与深度合成标识义务、平台/网信要求如何落到页面与 PDF？
6. 商业出版、付费培训、企业内训是否需要单独的著作权许可/商标许可/合同？
7. PDF 嵌入字体（Noto CJK、TeX Gyre、DejaVu、AR PL UKai 等）在正式印刷/商业发行下的许可与署名要求？
8. 教材错误/实验结论导致教学或工程损失的免责条款在目标法域是否有效？是否需要 E&O 保险？
9. 第三方机构/模型名称、论文引用、图表是否存在商标/版权/不正当竞争风险？正式出版前逐图如何清权？
10. 公开 GitHub 仓库的跨境托管/出口管制/制裁合规，以及境内镜像与社区运营的主体与流程？

## 七、附件

- `issue_log.csv`（10 项）、`evidence_log.csv`（10 条）
- `roles/L1.md`–`L8.md`（8 个角色，每角色 4 席，见 `panel_roster.csv`）
- `outputs/legal_decision.md`
- `sources.md`、`legal_manifest.json`、`README.md`

> 再次声明：以上为**模拟法务复核**，不是真实律师意见；未联系任何第三方、未做法律尽调、未核验 2026 年最新法规/判例。正式出版、商业发行或付费培训前，请由具备资质的真实律师复核。