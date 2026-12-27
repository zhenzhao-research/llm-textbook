# Textbook Review Round — 大模型教科书 v2.3-E1 电子教学版（v2.5.2 round_26 全书独立复审）

- 日期：2026-12-28
- 教材类型：self-study（自学指南）
- 类型专属必查项：首个成功承诺约 10 分钟首通 Lab，抽样记录显示 `python -m labs.v00.ch01_lowrank` 退出码 0、`all_passed=True`；前置诊断、排错指南与学完自查清单（各章章末验收）见各卷导引、章末验收、附录与教师用书；模拟冷读报告见 `cold_read_report.md`（继承自 round_25，书稿哈希复核一致）。
- 阶段门：Stage 9 — 发布与维护（public_release 公开电子教学版）
- 配置：full（T1–T17，全部为同一模型模拟角色，未调用子 agent）
- 模式声明：模拟审稿 17 位（非独立证据，非真人审稿）；真实外部读者=0、真实外部机构=0。
- 审稿范围：全文：67 章 + 附录 A–J + 教师用书 + 8 册补充练习册 + 68 个 CPU Lab + E1 发布资产；`round_scope=full_book`，独立全书复审，不复用 round_25 的 PASS 结论。
- 外部实践卡：`scout_card.md`（5 条公开来源，4 类检索；外部实践侦察为模拟，不等同真实外部验证）
- 书稿路径与版本哈希：
  - `/home/user/Doubao/chats/38461897580526082/llm-textbook/book/大模型教科书_v2.3_全本阅读版.md` — `7581923e23df2bbba3c926edd2867faf1773f2e6575ebf2b2a44d55d0947721d`（26,088 行 / 3,931,204 字节）
  - 本地 PDF：`dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf` — `4b5aff3537fdcf17cc11ea675fc67ee870a14e698996653bcf7d9a1458c44776`（20,318,280 字节）
  - 本地 zip：`dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip` — `a53dced33a96988b2e7687aa0996be77ae3aeeff9e2ac99447e77b3ab607df10`（36,887,909 字节，178 成员）
  - 代码仓：`/home/user/Doubao/chats/38461897580526082/llm-textbook`；`base_commit=825e7ea`、`target_commit=f9c3945`；`git status --porcelain` 仅 `?? review/round_26/`，源文件未改。
- 利益冲突声明：无；17 位角色均为同一模型模拟，不是独立真人审稿；未使用子 agent。

## 一、独立审稿意见（round_26 全书复审）

17 份完整意见见 `roles/T1.md`–`roles/T17.md`（角色隔离；T5 仅读书稿；T17 先出 `scout_card.md` 且未看 issue/evidence log）。本轮独立复审新发现 6 条问题：2 条 blocking、2 条 major、2 条 minor，全部 open。汇总如下：

| 角色 | 判断 | 关注点摘要 | 文件 |
|---|---|---|---|
| T1 学科资深作者 | CONDITIONAL | 内容/公式/抽样复跑 Lab 未见阻断错误；前言路径学时与逐章求和不一致；PACKAGE_MAP 有导航缺口 | `roles/T1.md` |
| T2 学科反方 / 纠错人 | CONDITIONAL | 抽样概念与读数可复算；发现路径学时冲突；公开维护文档有过程词 | `roles/T2.md` |
| T3 教学设计师 | CONDITIONAL | 360/360 目标对齐；路径 A–D 学时少算约一倍；缺独立自查清单页 | `roles/T3.md` |
| T4 学习科学专家 | CONDITIONAL | 练习—反馈闭环成立；路径学时会破坏自学计划；缺周进度模板 | `roles/T4.md` |
| T5 冷读者 | CONDITIONAL | 首通可跑、概念可复述；被路径学时表困惑；部分 Lab 规格缺命令 | `roles/T5.md` |
| T6 中文技术编辑 | CONDITIONAL | 正文语序与术语稳定；公开维护文档有少量过程措辞 | `roles/T6.md` |
| T7 术语与一致性编辑 | CONDITIONAL | 主术语与目标一致；3 篇样章核心模块为“—”；维护文档残留过程字段 | `roles/T7.md` |
| T8 习题与测评专家 | CONDITIONAL | 619+256 题与 360 目标覆盖成立；开放题 rubric 可更细 | `roles/T8.md` |
| T9 配套代码工程审稿人 | CONDITIONAL | pytest 417 passed、抽样 5 Lab exit 0；5 章 Lab 规格缺 `python -m` 入口 | `roles/T9.md` |
| T10 教学代码审稿人 | CONDITIONAL | 教学代码可读可跑；5 章入口文档缺失影响上机；JSON 字段可加说明 | `roles/T10.md` |
| T11 数据 / 安全 / 合规审稿人 | PASS | 公开数据许可、离线 CPU、无密钥/PII；SECURITY 旧计数为 minor | `roles/T11.md` |
| T12 图表与无障碍审稿人 | CONDITIONAL | 76 SVG 有 title/desc；Tagged:no 与 73 overfull 为已披露限制 | `roles/T12.md` |
| T13 排版与出版技术专家 | BLOCK（模拟） | 公开 Release 旧哈希与本地不一致；CITATION.cff 过程数据未纳入扫描；另有 PACKAGE_MAP 缺口 | `roles/T13.md` |
| T14 教师 / 授课者视角 | CONDITIONAL | 教案/提问/组卷可用；路径学时与 5 章 Lab 入口影响排课 | `roles/T14.md` |
| T15 版权与出版合规专家 | BLOCK（模拟） | CITATION.cff 公开引用文件残留旧模拟过程数据；Release 口径不一致；维护文档 minor | `roles/T15.md` |
| T16 元审稿人 | BLOCK（模拟） | 6 条问题（blocking 2 / major 2 / minor 2）未关；证据可追溯、无定级分歧；门决策 BLOCK | `roles/T16.md` |
| T17 外部实践侦察官 | CONDITIONAL | 4 类检索、5 条来源；支持发布一致性与学时透明；无真实外部审读基准 | `roles/T17.md` |

## 二、元审稿整合

- 去重后问题数：6（blocking 2 / major 2 / minor 2）；全部 `open`，未关闭 blocking/major 为 0 的说法不成立。
- 主要分歧：无；每条 blocking/major 均由不同角色提出并复定，`created_by_role` 与 `verified_by_role` 不同；T17 不参与定级。
- 门决策：BLOCK（模拟）——`gate_runner.py` 阶段 9 判定（以 `outputs/gate_decision_stage9.md` 为准）。
- 决策理由：TB-9-009（公开 `CITATION.cff` 残留旧模拟过程数据且扫描漏项）与 TB-9-010（公开 GitHub Release v2.3-E1 仍是旧哈希，本地文档/manifest 却是新哈希）未关闭；另有 TB-9-011（路径学时）、TB-9-012（5 章 Lab 入口）两条 major 与 2 条 minor。
- 彩排与继承证据口径：`review_manifest.json` 的 `rehearsal` 与 `release_rehearsal_report.md`、`release_manifest.json`、`release_policy.json` 继承自 round_25（`review.round=round_25`、`source.target_commit=96b596d`、`candidate_sha256=a53dced3…`）；本轮只抽检当前本地资产哈希与 round_25 报告一致，不把继承彩排冒充 round_26 新彩排。公开发布状态与本地新资产存在差异，修完 blocking 后须重建候选、重做彩排并更新 Release（需用户授权上传）。

| ID | 阶段 | 角色 | 严重度 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|
| TB-9-009 | 9 | T15 提 / T13 复定 | blocking | CITATION.cff:14-15；disclosure_check.json；reader_leak_rules.json | 公开引用文件仍写“100 个模拟专家席位（累计 22 轮，is_simulated=true）”“1000 名模拟读者”，且不在 7 载体/9 文件扫描内，CLEAN 为假阴性 | 将 CITATION.cff 纳入公开读者层扫描并清除旧过程数据，只保留版本/许可/作者/权威声明指针 | 重跑 `check_disclosure_once.py` 与 `scan_reader_leaks.py`，并人工复核 CITATION；T15/T13 复核关闭 |
| TB-9-010 | 9 | T13 提 / T15 复定 | blocking | GitHub Release v2.3-E1；README.md:51；EDITION:27；RELEASE:11-12 | 公开 Release PDF/zip 大小与 SHA-256（65d45a9b…/a8a4ebff…）与本地文档/manifest（4b5aff35…/a53dced3…）不一致；Release 正文仍为旧口径；本地 main 领先 origin/main 2 提交 | 在获用户授权后 push 并更新 Release 资产与正文，确保下载副本与 manifest/文档一致；未授权前不得宣称新哈希已发布 | 重新抓取 GitHub Release API 与本地 `SHA256SUMS.txt`/manifest 比对；T13/T15 复核关闭 |
| TB-9-011 | 9 | T3 提 / T4 复定 | major | docs/00_front_matter.md:21-25；全本 180-184 行 | 路径 A/B/C/D 标称约 70/180/120/120h，但所含章节章首建议学时求和为 153/322/222.5/269.5h；全书 534h 与前言一致 | 统一“按章首建议学时相加”口径并重算四条路径；若为讲授折算须给公式与排除项 | 自动求和脚本重算并与前言/全本对照；T3/T4 复核关闭 |
| TB-9-012 | 9 | T9 提 / T10 复定 | major | 2.7/2.8/3.2/3.3/3.4 `## Lab 规格`；PACKAGE_MAP:73,74,76,77,78 | 5 章 Lab 规格段无 `python -m ...` 入口，PACKAGE_MAP 的 Lab 入口列为“—”，但对应 labs 脚本存在且手跑 exit 0 | 在每章 Lab 规格首行补固定入口代码块，重建 PACKAGE_MAP，使其 Lab 入口列非空 | 重跑 `build_package_map.py` 与 `check_repo_consistency.py`；T9/T10 复核关闭 |
| TB-9-013 | 9 | T13 提 / T7 复定 | minor | docs/PACKAGE_MAP.md:54,84,89 | 0.1/4.4/5.1 三篇样章核心模块列为“—”，但章首引用 llmbook/foundations/linalg.py、llmbook/posttrain/grpo.py、llmbook/inference/kvcache.py；生成器未匹配“对应 llmbook/…” | 修 `tools/build_package_map.py` 回退规则并重建表，使 3 行显示真实模块 | 重跑生成器与一致性检查，人工对照 3 篇章首；T13/T7 复核关闭 |
| TB-9-014 | 9 | T15 提 / T7 复定 | minor | docs/README_DETAILED.md:63-65；docs/STYLEGUIDE.md:59；SECURITY.md:7 | 公开维护文档仍出现 `B0–B25` 批次、`is_simulated=true`、旧“1000 名读者”表述；未纳入 9 文件 reader scan | 按读者/贡献者边界改写为中性归档说明，清理旧计数并纳入公开文档扫描范围 | 重读三文件并重跑 `scan_reader_leaks.py`；T15/T7 复核关闭 |

## 三、累计矩阵与继承证据归属

- `objective_matrix.csv`：360 行，全部 `covered`，SHA-256 与本轮 manifest 登记一致（继承自 round_25，独立抽查 67 章学习目标逐条一致）。
- `assessment_blueprint.csv`：360 行（题量 360，覆盖目标 360/360），继承自 round_25；本轮复核行数与目标映射无空项。
- `code_book_map.csv`：68 行全部 `ok`，继承自 round_25；本轮复跑 `pytest` 与 5 个章节 Lab exit 0，未发现新代码失败。
- `scout_card.md`：本轮新检索 4 类来源、5 条有效公开来源（访问日期 2026-12-28），不继承 round_25 来源卡。
- `cold_read_report.md`：从 round_25 继承，顶部已加 round_26 归属说明；当前书稿哈希一致，T5 角色意见按当前书稿重写，不冒充新独立冷读。
- `release_manifest.json` / `release_policy.json`：当前为 round_25 副本（`review.round=round_25`、`review.decision=PASS`、`source.target_commit=96b596d`），只用于核对本地资产哈希；本轮 `verify_release.py` 对本地资产 PASS，但公开 GitHub Release 不一致已登记 TB-9-010，不能把该 PASS 表述为 round_26 发布门通过。
- 归属口径：上述继承证据在 `evidence_log.csv` 的 EV-9-032/033/034/035 与本表说明中登记；不将 round_25 的 PASS 结论、彩排通过或 7/9 文件 CLEAN 外推为 round_26 全部公开文件干净。

## 四、对齐矩阵更新

见 `objective_matrix.csv`（360/360 `covered`，360 条均有 `exercise_ref`）。测验蓝图见 `assessment_blueprint.csv`（360/360）；覆盖矩阵见 `coverage_matrix.csv`（10 个区域，含公开资产 blocked 与真实外部验证 not_done）。本轮新增 gap 0；独立抽查确认 67 章章首目标与矩阵逐字一致。

## 五、代码—书映射核验

见 `code_book_map.csv`。ok 68 / stale 0 / failed 0 / missing 0。round_26 实跑：`pytest` 417 passed / 3 warnings；`lint_chapters` 6/6、`lint_frontier` 122/122、`lint_specs` 13/13、`audit_readings` 101/101、`audit_depth` PASS、`audit_open_data --no-write` 4/4、`check_repo_consistency.py` 6 generators `drift=0` PASS。手工复跑 2.7/2.8/3.2/3.3/3.4 五个 Lab 均 exit 0（运行产生的跟踪输出已 `git checkout --` 恢复）；`disclosure_check` 7 载体 CLEAN、`reader_scan` 9 文件 CLEAN（但二者 targets 不含 CITATION.cff，故不能覆盖 TB-9-009）。`verify_release.py` 对本地 4 资产/11 检查 PASS（继承 manifest 指向 round_25，仅证明本地资产一致）。

## 六、下一门

- 允许进入：Stage 9 BLOCK（模拟），不可进入发布门；不得把本轮表述为正式审稿结论。
- 未关闭项：blocking 2（TB-9-009、TB-9-010）、major 2（TB-9-011、TB-9-012）、minor 2（TB-9-013、TB-9-014），全部 open。
- 下一轮需要的角色：T15/T13 处理 CITATION 与 Release 一致性（Release 更新需用户明确授权），T3/T4 重算路径学时，T9/T10 补 5 章 Lab 入口，T7/T13 修 PACKAGE_MAP 与维护文档；修后重跑机检、彩排、manifest/policy 重建与阶段 9 复审。
- 边界提醒：真实外部读者=0、真实外部机构=0；所有审稿角色为同一模型模拟，不带“独立外部验证”含义。

## 附：本轮指标（口径见 SKILL.md「指标定义」）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（status=covered / 全部目标） | 100%（360/360，继承矩阵 + 抽样复核） |
| 示例可运行率（ok / 全部示例） | 100%（68/68，映射状态 ok；5 个章节 Lab 手跑 exit 0） |
| 冷读通过率 | 模拟冷读 1/1（继承 round_25 记录，书稿哈希一致；非真人） |
| 习题覆盖率（有 exercise_ref / 全部目标） | 100%（360/360） |
| 本轮问题关闭数 | 0 / 6 未关（blocking 2、major 2、minor 2 均 open） |
| 发布前模拟彩排 | 继承 round_25：rounds=2、32 条反馈、T1–T16 全覆盖；不冒充 round_26 新彩排 |
| 外部实践卡 | 5 条有效来源，4 类检索均覆盖，访问日期 2026-12-28 |