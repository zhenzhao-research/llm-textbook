# Textbook Review Round — 大模型教科书 v2.3-E1 电子教学版（v2.5.2 round_27 大修复审）

- 日期：2026-12-28
- 教材类型：self-study（自学指南）
- 类型专属必查项：首个成功承诺约 10 分钟首通 Lab，实跑 `python3 -m labs.v00.ch01_lowrank` 退出码 0、`all_passed=True`；前言新增学习路径学时口径与脚注；5 章 Lab 运行入口已补；模拟冷读见 `cold_read_report.md`（round_27 新写，T5 仅用书稿路径与书内命令）。
- 阶段门：Stage 9 — 发布与维护（public_release 公开电子教学版）
- 配置：full（T1–T17，全部为同一模型模拟角色，未调用子 agent）
- 模式声明：模拟审稿 17 位（非独立证据，非真人审稿）；真实外部读者=0、真实外部机构=0。
- 审稿范围：全文：67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产；`round_scope=full_book`，独立全书复审。
- 外部实践卡：`scout_card.md`（5 条公开来源，4 类检索覆盖；本轮沿用 round_26 同日抓取来源并复核适用性，不是新增检索，也不等同真实外部验证）
- 书稿路径与版本哈希：
  - `/home/user/Doubao/chats/38461897580526082/llm-textbook/book/大模型教科书_v2.3_全本阅读版.md` — `a9c5d1f8a2f9f22105c4a3f983767d3caeeb00d09327fb2427892b6fd6e32d7b`（26,100 行 / 3,932,086 字节）
  - 本地 PDF：`dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf` — `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473`（20,319,093 字节 / 1,505 页）
  - 本地 zip：`dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip` — `a7eb38e5fa1f471e8c9114098146f431123ccd70b5dab529dfc33437618b9a4a`（36,889,051 字节 / 178 成员）
  - 代码仓：`/home/user/Doubao/chats/38461897580526082/llm-textbook`；`base_commit=f9c3945`、`target_commit=94f6929`；`git status --short` 仅 `?? review/round_27/`，已跟踪源文件未改。
- 利益冲突声明：无；17 位角色均为同一模型模拟，不是独立真人审稿；未使用子 agent。

## 一、独立审稿意见（round_27 大修复审）

17 份完整意见见 `roles/T1.md`–`roles/T17.md`（T5 仅读书稿；T17 只用公开来源与发布元数据）。本轮复核登记 6 条跟踪问题：5 条 round_26 可修问题复核关闭（`verified`），1 条公开 Release 不一致作为 `TB-9-015` 延续为未关 blocking；本轮没有新增 blocking/major/minor。汇总如下：

| 角色 | 判断 | 关注点摘要 | 文件 |
|---|---|---|---|
| T1 学科资深作者 | PASS（模拟，本角色范围） | 公式、形状与 Lab 读数一致；5 章入口与学时修复通过 | `roles/T1.md` |
| T2 学科反方 / 纠错人 | PASS（模拟，本角色范围） | 反向抽样未发现概念硬伤；边界说明克制 | `roles/T2.md` |
| T3 教学设计师 | PASS（模拟，本角色范围） | 路径学时 A–D 与逐章求和平差为 0；教师用书可用 | `roles/T3.md` |
| T4 学习科学专家 | PASS（模拟，本角色范围） | 目标—练习—反馈闭环成立；学时口径明确 | `roles/T4.md` |
| T5 冷读者（目标读者） | PASS（模拟，本角色范围） | 首通 exit 0；书内可直接找到路径与 5 章 Lab 入口 | `roles/T5.md` |
| T6 中文技术编辑 | PASS（模拟，本角色范围） | 术语统一、限定语完整；仅有风格偏好 | `roles/T6.md` |
| T7 术语与一致性编辑 | PASS（模拟，本角色范围） | PACKAGE_MAP 与维护文档对齐；13 文件 CLEAN | `roles/T7.md` |
| T8 习题与测评专家 | PASS（模拟，本角色范围） | 360/360 目标覆盖；619+256 题分层清楚 | `roles/T8.md` |
| T9 配套代码工程审稿人 | PASS（模拟，本角色范围） | 5 章 Lab 入口、3 样章模块补齐；pytest 417 passed | `roles/T9.md` |
| T10 教学代码审稿人 | PASS（模拟，本角色范围） | 首通 exit 0；68 个 code_book_map ok；一致性通过 | `roles/T10.md` |
| T11 数据 / 安全 / 合规审稿人 | PASS（模拟，本角色范围） | 0/0 外部计数、数据卡与单一声明一致 | `roles/T11.md` |
| T12 图表与无障碍审稿人 | PASS（模拟，本角色范围） | 76 SVG 索引一致；Tagged: no 已披露 | `roles/T12.md` |
| T13 排版与出版技术专家 | BLOCK（模拟） | 本地候选资产自洽；公开 Release 仍是旧资产与旧正文 | `roles/T13.md` |
| T14 教师 / 授课者视角 | PASS（模拟，本角色范围） | 教师用书与路径可排课；补充练习册可回炉 | `roles/T14.md` |
| T15 版权与出版合规专家 | BLOCK（模拟） | CITATION 已清且扫描 CLEAN；公开 Release 口径仍旧 | `roles/T15.md` |
| T16 元审稿人（教材主编） | BLOCK（模拟） | 5 条 verified；TB-9-015 未关；本地彩排完成但发布门仍 BLOCK | `roles/T16.md` |
| T17 外部实践侦察官 | PASS（模拟，本角色范围） | 外部实践支持学时透明与 Release 交付面一致性；无独立定级权 | `roles/T17.md` |

## 二、元审稿整合

- 问题跟踪数：6（blocking 1 open / 5 verified 关闭：blocking 1、major 2、minor 2）；未关 blocking=1、未关 major=0、未关 minor=0。
- 本轮新增问题：0；所有新增检查均未形成新的 blocking/major/minor。
- 主要分歧：无；T13/T15 提出并复定 TB-9-015，T16 汇总；T17 不参与定级。
- 门决策：BLOCK（模拟）——`gate_runner.py` 阶段 9 判定，以 `outputs/gate_decision_stage9.md` 为准。
- 决策理由：5 条可修源问题均已关闭；但 GitHub Release v2.3-E1 仍为旧 PDF/zip 与旧模拟审稿正文（22 轮、100 个模拟专家席位、1000 名合成读者），本地新候选未获用户上传授权，TB-9-015 未关闭；阶段 9 不得写成 PASS。
- 彩排与继承证据口径：`review/round_27/release_rehearsal_report.md` 与 `rehearsal_feedback_log.csv` 是 round_27 新候选的 rounds=1 模拟彩排（candidate_sha256 `a7eb38e5…`），7 条反馈均带“（模拟）”、无未关 blocking/major；`objective_matrix.csv`、`assessment_blueprint.csv`、`code_book_map.csv` 从 round_26 继承（教材内容与代码未改，360/360 覆盖、68/68 ok），已在 EV-9-046 与 review_pack 说明中标注。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题与复核结论 | 证据 |
|---|---|---|---|---|---|---|---|
| TB-9-009 | 9 | T15 提 / T13 复定 | blocking | verified | CITATION.cff；扫描配置 | CITATION 旧过程数据已清除，改为权威声明指针；8 载体 disclosure CLEAN、13 文件 reader scan CLEAN，复核关闭 | EV-9-037 |
| TB-9-011 | 9 | T3 提 / T4 复定 | major | verified | docs/00_front_matter.md:21-27 | 路径 A–D 已改为 153/322/222.5/269.5h 并补脚注；67 章逐项求和 delta=0，复核关闭 | EV-9-038 |
| TB-9-012 | 9 | T9 提 / T10 复定 | major | verified | 2.7/2.8/3.2/3.3/3.4 Lab 规格；PACKAGE_MAP | 5 章段首均有 `python -m ...` 入口；PACKAGE_MAP 入口列非空，复核关闭 | EV-9-039 |
| TB-9-013 | 9 | T13 提 / T7 复定 | minor | verified | PACKAGE_MAP 0.1/4.4/5.1 | 三篇样章核心模块已显示 linalg.py、grpo.py、kvcache.py，复核关闭 | EV-9-040 |
| TB-9-014 | 9 | T15 提 / T7 复定 | minor | verified | README_DETAILED、STYLEGUIDE、SECURITY | 旧批次/旧计数/旧布尔表述已清理并纳入 13 文件扫描，复核关闭 | EV-9-041 |
| TB-9-015 | 9 | T13 提 / T15 复定 | blocking | open | GitHub Release v2.3-E1；dist/ | 公开 Release 仍为旧 PDF 20,320,395/65d45a9b…、旧 zip 36,928,500/a8a4ebff…、旧正文；本地候选 PDF 20,319,093/0d96a609…、zip 36,889,051/a7eb38e5… 未获授权上传，未关闭 | EV-9-044 |

## 三、累计矩阵与继承证据归属

- `objective_matrix.csv`：360 行，全部 `covered`，继承自 round_26；本轮抽查 67 章目标与前言/章首契约，未发现变化。
- `assessment_blueprint.csv`：360 行（覆盖 360/360），继承自 round_26；本轮复核目标映射无空项。
- `code_book_map.csv`：68 行全部 `ok`，继承自 round_26；本轮复跑 pytest 与首通命令，未发现新代码失败。
- `scout_card.md`：沿用 round_26 同日来源并复核适用性（5 条有效公开来源，访问日期 2026-12-28），在卡中明确说明不是新增检索。
- `cold_read_report.md`：round_27 新写模拟冷读，书稿哈希 `a9c5d1f8…`；T5 仅读书稿，结论为首通可复现、路径与 Lab 入口自洽、无新阻断。
- `release_manifest.json` / `release_policy.json`：round_27 新生成（`review.round=round_27`、`review.decision=BLOCK`、`source.target_commit=94f6929`）；`verify_release.py` 11 项检查中 10 项为 true、仅 `review.decision=BLOCK` 为 false（1 error / 0 warning），证明本地 4 资产、178 成员 zip、checksums、读者层、披露、彩排均通过；因公开 Release 未更新，不构成可发布结论。
- 归属口径：round_26 已关闭的 5 条问题保留原 ID 作为本轮 `verified` 跟踪记录；`TB-9-015` 对应 round_26 的公开 Release blocking；不将 round_26 的 PASS/彩排结论外推为 round_27 发布门通过。

## 四、对齐矩阵更新

见 `objective_matrix.csv`（360/360 `covered`，360 条均有 `exercise_ref`）。测验蓝图见 `assessment_blueprint.csv`（360/360）；覆盖矩阵见 `coverage_matrix.csv`（10 个区域；U-06 公开 Release `blocked`，其余 `reviewed`）。本轮新增 gap 0。

## 五、代码—书映射与实跑核验

见 `code_book_map.csv`。ok 68 / stale 0 / failed 0 / missing 0。round_27 实跑：

- `pytest -q`：417 passed / 3 warnings；`lint_chapters` 6/6；`lint_frontier` 122/122；`lint_specs` 13/13；`sync_disclosure.py --check` OK；`check_repo_consistency.py` 全量通过（6 生成器 drift=0、3200 路径引用 missing=0、hash/zip/checksums 通过）。
- 首通命令 `python3 -m labs.v00.ch01_lowrank` exit 0、all_passed=True；随后已用 `git checkout --` 恢复 Lab 重写的 `outputs/v00/ch01.json` 与 2 个 SVG，保持候选源与 zip 一致。
- 5 章 Lab 运行入口检查为 True；`PACKAGE_MAP` 0.1/4.4/5.1 模块与 5 章入口均非空；路径学时 A=153.0、B=322.0、C=222.5、D=269.5、E=534.0，delta=0。
- 读者层与声明：`scan_reader_leaks.py` 13 文件 CLEAN（skip=0、error=0、warning=0）；`check_disclosure_once.py` 8 载体 CLEAN（full 6 + pointer 2、error=0、warning=0）。
- `verify_release.py`：11 项检查中 10 项 true、1 项 false（`review.decision=BLOCK is not releasable`）；errors=1、warnings=0；`outputs/verify_release.json` 已存档。

## 六、下一门

- 允许进入：Stage 9 BLOCK（模拟），不可进入发布门；不得表述为正式审稿结论。
- 未关闭项：blocking 1（TB-9-015，公开 GitHub Release 未更新）；major 0；minor 0（本轮未新增未关 minor）。
- 解除条件：用户明确授权后 push 本地提交（至少 `52fe6c9`、`94f6929` 及 round_27 归档提交）、更新 GitHub Release v2.3-E1 资产与正文、推 tag（如需要），再重新抓取 API 与本地 SHA256SUMS/manifest 比对并重跑阶段 9 门禁。授权前不得 push、不得改 Release、不得宣称新哈希已发布。
- 下一轮需要的角色：T13/T15/T16 复定公开 Release 一致性；其余角色无需新增修复项，只需在更新后复核资产哈希与公开正文口径。
- 边界提醒：真实外部读者=0、真实外部机构=0；所有审稿角色为同一模型模拟，不带“独立外部验证”含义；公开发布内容在 Release 更新前仍是旧版本。

## 附：本轮指标（口径见 SKILL.md「指标定义」）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360，继承矩阵 + 抽样复核） |
| 示例可运行率（ok / 全部示例） | 100%（68/68，映射状态 ok；首通命令 exit 0） |
| 冷读通过率 | 模拟冷读 1/1（round_27 新写；非真人） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮问题关闭数 | 5 / 6 已 verified 关闭；未关 blocking 1（TB-9-015） |
| 发布前模拟彩排 | round_27 新候选：rounds=1、7 条反馈、T5/T14/T16 + T13/T15 + T9/T10 覆盖、open blocking=0、major=0 |
| 外部实践卡 | 5 条有效来源，4 类检索覆盖，访问日期 2026-12-28（沿用同日来源并复核） |