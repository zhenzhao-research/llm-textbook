# Textbook Review Round — 大模型教科书 GitHub 发布版（v2.3-B72-E1）

- 日期：2026-12-27
- 教材类型：self-study（自学指南）；学科包：`cs_code.md`（计算机 / 大模型）
- 阶段门：Stage 9 — 发布与维护（GitHub 发布版独立复评）
- 配置：full（T1–T16 全开）
- 模式声明：**模拟审稿**。本轮为 **100 个模拟专家席位**（同一模型分角色；`panel_roster.csv` 100 行、`is_simulated=true`），不是 100 位独立真人专家，不产出正式审稿结论。另设 `legal/round_02/` 模拟外部法务团队（8 个角色 32 席，非真实律师、非法律意见）。
- 审稿范围：GitHub 发布版（基线 commit `703fe7ba384fc3e12e36fe607057b80eaab0b5c8`）：README、LICENSE/NOTICE、CONTRIBUTING、CITATION、第三方数据、CI、publication、review 索引、Release 资产（PDF/zip/SHA）与发布声明；共 32 个审读单元。**未重审 67 章正文**（round_18 已审，正文未变）。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `bdeb1641dbe3689b0188e1bc4e8c64ec8e3fe89c4df06306f513cfd093fa97cb`（GitHub 版；规范版 `063adc7b...`，仅差 2 行合并说明与 76 张图相对路径）
  - 代码仓：`.` @ `703fe7ba384fc3e12e36fe607057b80eaab0b5c8`
  - E1 PDF（未改）：1,518 页 / 20,364,632 字节 / SHA-256 `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8`
  - E1 zip（本轮重打）：39,183,311 字节 / SHA-256 `1f5faffea895d27045cb4122c3ce61c660e25cce84b07a6f2439b5b92e4c3548`
  - LICENSE（本轮更新）：SHA-256 `84b31ebec9e2afdbd92886ee266fc072520791ceea9dc9fb034b390429b8b704`
- 利益冲突声明：无（模拟审稿）。

## 一、独立审稿意见（16 个角色聚合视图）

完整意见见 `roles/T1.md`–`roles/T16.md`；每角色 6 席（96 席）+ 4 个复核席（T16 事实核验/门判定主席、T13 Release 资产复核、T9 代码/CI 复现复核、T15 许可/发布合规复核），共 100 席。不把席位票数当证据。

- **T1 学科资深作者（模拟）**：正文未改；67 章/68 Lab/10 项目/619 原习题/256 练习册题/76 图/134 锚点与 PACKAGE_MAP、B72 报告一致。
- **T2 反方 / 纠错人（模拟）**：未发现本轮把模拟写成真实；对“已交付电子教学版”的对外承诺逐项对照，抓出 LICENSE 适用文件缺口（TB-9-001）。
- **T3 教学设计师（模拟）**：首通路径与教学入口未改；模拟口径需与轮次索引保持同一口径（TB-9-003）。
- **T4 学习科学（模拟）**：README 结构由浅入深；模拟/实测边界清楚，无新问题。
- **T5 冷读者（模拟）**：只读 README 能定位下载与反馈；未发现新的断链或安装阻断，详见 `cold_read_report.md`。
- **T6 中文技术编辑（模拟）**：抓出 `CONTRIBUTING.md:52` PDF 口径与已交付 E1 PDF 矛盾（TB-9-002）；其余表述统一。
- **T7 术语一致性（模拟）**：抓出 1000 名模拟读者与 round_18/19 席位并列、来源不清（TB-9-003）；轮次索引需到 round_20。
- **T8 习题测评（模拟）**：本轮未改题；题目/答案未回退，无新问题。
- **T9 代码工程（模拟）**：本轮未改代码；依赖锁/CI 沿用 round_19 修复，68 条 code_book_map 全 ok。
- **T10 教学代码（模拟）**：首通 Lab 无需 GPU/付费 API；未发现新增问题。
- **T11 数据与合规（模拟）**：无作者个人邮箱/密钥；`prompt_injections` 许可冲突已在 round_19 保守处理，本轮移交给模拟法务 round_02（LGL2-02）。
- **T12 图表与无障碍（模拟）**：图片路径未改；无新增断链。
- **T13 排版出版（模拟）**：E1 PDF 未改；zip 内 LICENSE 与交付清单需随本轮更新并重打（TB-9-001）。
- **T14 教师视角（模拟）**：教师入口清楚；正文未变，无新问题。
- **T15 版权与出版合规（模拟）**：抓出 LICENSE 第 7 行漏 `frontier/`、`papers/`、`publication/plots_png/`、`.github/` 与配置元数据（TB-9-001）；更新后移交模拟法务 round_02 复核。
- **T16 元审稿（模拟）**：首轮 CONDITIONAL（1 major + 2 minor open）；修复并复核后 **PASS（模拟）**；3 项全关闭；0 blocking / 0 open major；round_18 的 3 条 minor 仍 open（正文未改）。

## 二、元审稿整合

- 去重后问题数：**3**（blocking 0 / major 1 / minor 2）；修复后全部 `verified`。详见 `issue_log.csv`、`evidence_log.csv`（6 条证据：首轮 3 条 + 闭环 3 条）。
- 主要分歧：无 blocking 级分歧。T15/T16 认为 LICENSE 适用文件缺口是发布前必须修的 major（公开开源许可范围必须可执行）；T6/T13 认为 CONTRIBUTING PDF 口径是 minor（容易误解但不改变许可）；T7/T16 认为模拟读者口径是 minor（数字本身已披露模拟，但来源与轮次需一致）。对“未重审 67 章正文”无分歧：正文哈希与 round_18 一致，本轮只审发布面与修复影响。
- **门决策：PASS（模拟）**（首轮 `CONDITIONAL`；修复后 PASS）。0 open blocking、0 open major；Stage 9 自动关口条件均满足（`outputs/gate_decision_stage9_initial.md`、`outputs/gate_decision_stage9.md`、`decision_log.csv`）。
- 决策理由：用户要求的第二轮 GitHub 发布版审稿与模拟法务复核均已完成；3 个问题均修复并复核；E1 zip 已用新 LICENSE 重打且包内 SHA 校验通过；正文未改，不重复审 67 章。PASS 仅为模拟门结论，不等于正式出版通过，也不替代真实律师意见。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|---|
| TB-9-001 | 9 | T15 | major | verified | LICENSE:7、16；frontier/、papers/、publication/plots_png/、.github/、pyproject.toml、requirements-lock.txt | LICENSE 第 7 行列出的 CC BY-NC-SA 适用文件漏 `frontier/`（32 tracked）、`papers/`（1 bib）、`publication/plots_png/`（76 PNG）、`.github/`（2）与配置元数据 | LICENSE 补全适用范围；同步 staging/zip；包内 95 行 SHA256SUMS 校验通过（EV-9-004） | T16（模拟） |
| TB-9-002 | 9 | T6/T13 | minor | verified | CONTRIBUTING.md:52 | 写“PDF/EPUB 排版不作为本版交付承诺”，与已交付 E1 PDF 矛盾 | 改为区分已交付 E1 A4 PDF 与正式出版 EPUB/排版（EV-9-005） | T16（模拟） |
| TB-9-003 | 9 | T7/T16 | minor | verified | README.md:12、14、22、61、89；CITATION.cff:15-16 | 1000 名模拟读者与 round_18/19 席位并列、来源不清；轮次索引停在 round_01–round_19 | 明确 round_18–round_20 每轮 100 席 + 另有 B71 1000 名模拟读者；同步 README/CITATION/review README/PACKAGE_MAP/RELEASE/CHANGELOG 到 round_20（EV-9-006） | T16（模拟） |

## 三、分歧与未决问题

- 无 blocking/major 未决。残余不确定点：① 未做全新 venv 在线 `pip install -r requirements-lock.txt`（大包网络耗时），沿用 round_19 的依赖静态闭包 + 可选包屏蔽收集 + 当前环境 415 passed 复验；② `prompt_injections` 未获上游书面确认，按保守 CC BY 4.0 署名并保留移除通道（模拟法务 LGL2-02 中风险）；③ 67 章正文未查重（模拟法务 LGL2-04），正式出版前必须做；④ 真实外部审稿/法务/读者仍为 0。真实律师意见、正式出版查重与商用授权见 `legal/round_02/`。
- 本轮不修改 67 章正文；`round_18` 的 3 条 minor（TB-3-004 长句、TB-6-003 overfull、TB-8-001 测评蓝图）保持 open，不影响本轮 Stage 9 发布面门。

## 四、对齐矩阵更新

本轮为发布版独立复评，不重审学习目标；`objective_matrix.csv` 与 `assessment_blueprint.csv` 保持空壳（0 行），沿用 `review/round_18/` 的 360/360 目标覆盖记录。

## 五、代码—书映射核验

见 `code_book_map.csv`：68 条（ok 68 / stale 0 / failed 0 / missing 0）；沿用 round_18/19 的 68 章 Lab 命令，本轮复核未见代码/路径漂移。

## 六、下一门

- 允许进入：**GitHub 公开开源发布（保留模拟/非正式审稿/非法律意见声明，完成发布前 checklist）**；不授权正式出版或商业发行。
- 未关闭项：round_18 的 3 条 minor open（长句/overfull/测评蓝图）仍在；round_20 无未关闭 blocking/major；模拟法务 round_02 的 6 项残余风险已披露（2 中 4 低）。
- 正式出版/商用前：真实律师审阅（`legal/round_02/legal_review_report.md` 第六节 10 问）、逐章查重、`prompt_injections` 上游书面确认或改下载脚本、公开数据 PII 专项、字体/图表清权、跨境/出口专项评估。

## 附：本轮指标（validate_pack.py / gate_runner.py 输出）

| 指标 | 数值 |
|---|---|
| 目标覆盖率 | 不适用（发布面独立复评；沿用 round_18 的 360/360） |
| 示例可运行率（ok / 全部示例） | 68/68 = 100% |
| 冷读通过率 | 1/1 模拟冷读通过（见 `cold_read_report.md`） |
| 习题覆盖率 | 不适用（正文未改） |
| 本轮新增开放 issue 数 | 0（首轮 1 major + 2 minor，全部 verified） |
| 证据条数 | 6（首轮 3 + 闭环 3） |
| 门决策 | PASS（模拟）；首轮 CONDITIONAL |

> 页眉声明：**模拟审稿 · 非正式审稿结论**。本轮为模拟审稿，不是出版社三审三校；另附 `legal/round_02/` 为模拟法务复核，非真实律师、不构成法律意见。