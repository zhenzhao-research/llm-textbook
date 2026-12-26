# 完整报告 — 大模型教科书（v2.3-B72 语言与源同步修订版）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_17 ｜ 版本：2.3-B72 ｜ 范围：B72 语言与排版修订：源文件圈号/枚举/标签段转列表、列表空行与行内代码 LaTeX 同步、26 处截断行内数学修复、前言与版本边界回写、全本/BOOK_HASH/测试断言同步；抽审受影响章节与全书一致性
- 配置：standard ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 角色：T3, T6, T7, T9, T13, T15, T16（全部为模拟）
- 声明：本轮为模拟审稿（simulated review），不等同于真人三审三校，不产出正式审稿结论。
- 生成日期：2026-12-26

## 2. 门决策

**PASS**（模拟） — 未关 blocking 0，未关 major 0

| 关口条件 | 结果 | 说明 |
|---|---|---|
| manifest_complete | PASS | OK |
| evidence_complete | PASS | OK |
| code_runnable | PASS | ok 68 \| failed 0 \| missing 0 \| stale 0 |

## 3. 问题清单（按严重度）

| ID | 严重度 | 状态 | 角色 | 位置 | 问题 | 证据 | 必须动作 |
|---|---|---|---|---|---|---|---|
| TB-3-003 | major | verified | T3/T6 | docs/volumes、docs/samples、B64–B71 练习册、附录、教师用书 | B71 源文件仍以单句承载大量并列枚举：214 处圈号长段（含粗体段）、14 处题解圈号段、6 处题解标签段、19 处第一/第二式、8 处一是/二是式、4 处第一步/第二步式、9 处标签模板段，共 274 处；B71 的 92 处圈号列表化只在出版预处理生效。 | EV-3-003 | 在源文件按原顺序转项目列表，保留编号、数学、答案要点与语义；不增删题。 |
| TB-6-002 | major | verified | T13/T6 | docs 源 vs work_publish/build_publication.py 出版预处理 | B71 出版层修复未回写源文件：47 处列表前缺空行、3 处行内代码 LaTeX 字面量、26 处截断行内数学未闭合、92 处圈号列表化只在 PDF 生效，导致 docs/全本与出版版可能漂移。 | EV-6-002 | 全部同步回 docs 源并重建全本/出版 LaTeX；出版脚本只做检查不做二次改写。 |
| TB-7-003 | major | verified | T7/T15 | docs/00_front_matter.md 与全本前言 | B71 的前言语言修订（前置要求、首个成功承诺 10+30 分钟、版本边界 5 条、勘误条目）只在出版预处理器中生效，docs 源与全本仍是旧长段落和 B71 版本号。 | EV-7-003 | 将前言修订回写 docs 源并升版 B72；历史 B71 报告保持原样。 |
| TB-3-004 | minor | open | T3/T6 | 章节正文剩余长句（非列表/表格/标题） | 列表化后正文仍有 191 句 ≥95 汉字、其中 48 句 ≥120 汉字，集中在技术定义、推导与综合判断；部分长句保留并行信息是合理的，本轮未逐句改写。 | EV-3-004 | 若用户仍反馈卡顿，下一版只挑读者标记的段落做人工润色，不再全量转换。 |
| TB-6-003 | minor | open | T13 | work_publish/book.passS2.log、book.tex | PDF 仍有 73 处 overfull hbox（与 B71 passR2 完全相同），最大 25.26pt，其中 3 处 >20pt：书稿 5255–5260（长 JSON 浮点串）、38974（窄表头 permission+）、78557–78559（长数学链）。 | EV-6-003 | B72 未恶化；不强行改表宽/改源以免牵动全本 hash；登记下版处理；B72 明示保留。 |
| TB-9-002 | minor | verified | T13/T15 | pyproject.toml、README.md、tools/、tests/、docs/validation/simulated/ | B72 改全本后版本入口、8 个 workbook 标题断言、BOOK_HASH 与包地图需要同步；否则测试或模拟复算会失败。 | EV-9-002 | 同步所有当前版本入口；历史 B71 报告不改写。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-3-003 | TB-3-003 | text_quote | docs 源 54 个文件 + work_publish/b72_copyedit_report.json | b72_copyedit 两轮：circled 105+109、answer_circled 14、answer_labeled 6、di_yi 14+5、steps 4、yi_shi 4+4、bold_labels 8+1；合计 274 处转列表。 | T16（模拟） |
| EV-6-002 | TB-6-002 | text_quote | docs 源 + work_publish/build_publication.py 日志 | 源同步补 47 处列表空行（24+23）、3 处行内代码 LaTeX 字面量、26 处截断行内数学；出版日志三项为 0、圈号转换为 0。 | T16（模拟） |
| EV-7-003 | TB-7-003 | text_quote | docs/00_front_matter.md | B72 前言：约 10 分钟跑通、约 30 分钟读懂；当前版本与外部验证边界 5 条；沿用 B71 模拟值 0.8953/8.5470；真实外部 0/1000、0 家。 | T16（模拟） |
| EV-9-002 | TB-9-002 | text_quote | 全本阅读版 + docs/validation/simulated/run_third_party_replication.py + tests | 全本 SHA-256 063adc7b6bc08b0b952d0d4f0fa6fda1f2a4d45f8ba4252ead5aa9422aef99b7；BOOK_HASH 同值；B72 模拟第三方复算 90/90；pytest 415 passed。 | T16（模拟） |
| EV-3-004 | TB-3-004 | text_quote | docs/volumes、docs/samples 正文 | 列表化后非表/列表/标题行统计：≥95 汉字 191 句，≥120 汉字 48 句。 | T16（模拟） |
| EV-6-003 | TB-6-003 | text_quote | work_publish/book.passS2.log | Overfull 73 处（B71 passR2 同 73、同前 3 值：25.25742/20.85638/20.4476pt），PDF 1518 页，errors 0。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-3-003 [major] B71 源文件仍以单句承载大量并列枚举：214 处圈号长段（含粗体段）、14 处题解圈号段、6 处题解标签段、19 处第一/第二式、8 处一是/二是式、4 处第一步/第二步式、9 处标签模板段，共 274 处；B71 的 92 处圈号列表化只在出版预处理生效。（分歧：no）
- TB-6-002 [major] B71 出版层修复未回写源文件：47 处列表前缺空行、3 处行内代码 LaTeX 字面量、26 处截断行内数学未闭合、92 处圈号列表化只在 PDF 生效，导致 docs/全本与出版版可能漂移。（分歧：no）
- TB-7-003 [major] B71 的前言语言修订（前置要求、首个成功承诺 10+30 分钟、版本边界 5 条、勘误条目）只在出版预处理器中生效，docs 源与全本仍是旧长段落和 B71 版本号。（分歧：no）
- TB-9-002 [minor] B72 改全本后版本入口、8 个 workbook 标题断言、BOOK_HASH 与包地图需要同步；否则测试或模拟复算会失败。（分歧：no）
- TB-3-004 [minor] 列表化后正文仍有 191 句 ≥95 汉字、其中 48 句 ≥120 汉字，集中在技术定义、推导与综合判断；部分长句保留并行信息是合理的，本轮未逐句改写。（分歧：no）

## 6. 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
