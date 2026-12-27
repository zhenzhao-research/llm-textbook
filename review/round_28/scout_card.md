# 外部实践卡 — 大模型教科书 v2.3-E1 电子教学版（round_28 发布后一致性复核，沿用 round_27 外部实践卡） v2.3-E1

- 日期：2026-12-28
- 角色：外部实践侦察官（模拟）
- 审稿范围：发布后一致性复核（round_28）；外部实践卡沿用 round_27 同日来源，不新增检索
- 检索方式：联网检索（T17 仅使用公开网页与书稿/发布元数据，不查看 issue_log.csv、evidence_log.csv 或其他角色输出）
- 联网豁免：否
- 联网豁免原因：不适用
- 检索日期：2026-12-28（说明：本轮沿用 round_26/round_27 同日抓取并核验的外部实践来源，复核其仍适用于本轮发布门；未新增外部来源，不把沿用冒充新增检索。）

## 1. 检索式与覆盖

| 来源类别 | 检索式 | 是否覆盖 | 说明 |
|---|---|---|---|
| 官方文档 / 标准 / 公告 | `UNESCO OER Recommendation 2019 official text quality inclusive accessible open educational resources`；`GitHub Docs managing releases about releases assets official` | 是 | 检索到 UNESCO 官方建议全文与 GitHub Docs 发布管理文档；用于核对开放教材质量/包容性边界与发布页作为交付面的责任。 |
| 行业文章 / 实践报告 | `BCcampus open textbook review criteria accessibility diversity workload rubrics` | 是 | 检索到 BCcampus/俄勒冈 OER 评审 rubric 与 Rebus 开放教材评审指南；用于核对内容准确性、可访问性、模块化与界面检查维度。 |
| 开源仓库 / 现成教材或模板 | `Open Textbook Review Rubric OER Commons`；`Rebus guide publishing open textbooks review template` | 是 | 命中 OER Commons 的 BCcampus rubric 模板与 Rebus 的 Review Guide Template；作为可改造的评审清单来源。 |
| 教材 / 学术文献 | `self-study textbook estimated study hours course workload Carnegie credit hour official guidance` | 是 | 检索到 UW–Madison 学分学时政策与 RIT/BGSU 的 time-on-task 说明；用于核对“建议学时必须与逐章求和/路径声明一致”的透明度要求。 |

## 2. 有效来源

| 编号 | 来源标题 | URL | 访问日期 | 证据等级（A/B/C） | 采纳/改造/拒绝 | 适用边界 |
|---|---|---|---|---|---|---|
| S1 | Recommendation on Open Educational Resources (OER) — UNESCO Legal Affairs | https://www.unesco.org/en/legal-affairs/recommendation-open-educational-resources-oer | 2026-12-28 | A | 采纳 | 开放教材的许可、包容性与质量边界；是规范性建议，不是对某本书的内容结论。 |
| S2 | Managing releases in a repository — GitHub Docs | https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository | 2026-12-28 | A | 采纳 | 发布页/资产/标签是读者的实际下载交付面；发布资产更新后必须重新核对说明与下载副本。 |
| S3 | Criteria for Open Textbook Review（含 BCcampus/俄勒冈 OER rubric） | https://ctl.uregina.ca/assets/oer-review-rubric-en-1.pdf | 2026-12-28 | B | 改造 | 内容准确性、相关性、可访问性、模块化、界面等评审维度；不把加权分数当正式审稿结论。 |
| S4 | The Rebus Guide to Publishing Open Textbooks — Review Guide Template | https://press.rebus.community/the-rebus-guide-to-publishing-open-textbooks/chapter/review-guide-template/ | 2026-12-28 | B | 改造 | 开放教材评审的综合性、模块化、结构与界面检查；适用于自查/模拟审稿，不替代真人审稿。 |
| S5 | The Credit Hour — UW–Madison Policy Library | https://policy.wisc.edu/library/UW-1011 | 2026-12-28 | A | 采纳 | 学时声明应以总学习时间与构成说明保持一致；是美国高校学分口径，不等同中文自学教材的强制标准。 |

## 3. 未查到 / 未核实项

- 未查到针对“中文大模型系统教材”的公开同行评审基准或公开真实外部读者试读数据；本书真实外部读者与机构仍按 manifest 记为 0。
- 未核实任何外部来源对本书具体章节内容的正确性作出背书；T17 仅提供外部评审实践与发布实践参照，不替代 T1/T13/T15/T16 的内容、版权与出版判断。
- 未核实公开网络上的第三方链接在 2026-12-28 之后是否持续可用；引用链接均记录访问日期。

## 4. 对教材与发布的影响

- 按 S1、S3、S4 的评审维度，模拟审稿需把“读者能否从目录/包地图找到正文、Lab 入口与输出”“学习路径学时是否与逐章声明一致”“AI/模拟声明是否位于读者主界面”作为可核验项，而不是只看文件数量。
- 按 S2，README 指向 GitHub Releases 并给出 PDF/zip SHA-256 时，公开 Release 的资产就是读者实际拿到的交付副本；本地 `verify_release.py` 通过不能替代“公开下载副本与文档一致”的复核。
- 按 S5 的口径，534 小时量级的全书学时声明必须能由逐章建议学时求和解释；路径裁剪表应写清包含章节与计算口径，避免把“核心章节集合”与“折算讲授时长”混写。

## 5. 给 T1/T13/T15/T16 的建议

- 继续把 `CITATION.cff`、`SECURITY.md`、`docs/README_DETAILED.md`、`docs/STYLEGUIDE.md` 纳入公开读者层扫描边界；本轮已纳入并通过（13 文件 reader scan CLEAN、8 载体 disclosure CLEAN）。
- 在发布门把“公开 Release 下载副本”和本地 manifest 分栏登记；未获用户上传授权时，保留公开 Release 不一致 blocking，不得同时宣称新哈希已可从 Release 下载。
- 下一轮若用户授权上传，更新 Release 后应重新核对公开资产 SHA-256/正文与本地 manifest，再重跑 `verify_release.py`、`gate_runner.py`；本卡不构成真实外部试读或正式审稿结论。