# 完整报告 — 大模型教科书（v2.3-B71 出版润色版）（Stage 9）

> **模拟审稿 · 非正式审稿结论** — 本报告由 `render_report.py` 生成；不等同于真人三审三校，正式出版以真人三审三校为准。

## 1. 概况

- 轮次：round_16 ｜ 版本：2.3-B71 ｜ 范围：全书 67 章 + 附录 A–J + 10 个卷末项目 + 68 个章节 Lab + B64–B71 练习册 + 出版 PDF
- 配置：full ｜ 类型：self-study ｜ 目标：code+book
- 学科包：cs_code.md
- 角色：T1, T2, T3, T4, T5, T6, T7, T8, T9, T10, T11, T12, T13, T14, T15, T16（全部为模拟）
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
| TB-0-001 | major | verified | T3/T5 | 全本阅读版 前言“首个成功承诺” | 原“30 分钟跑通 0.1 Lab 并读懂 JSON/两张图”把“跑通”和“读懂”合并，超过 self-study 类型“首个成功承诺 ≤10 分钟”的硬检查口径。 | EV-0-001 | 拆为约 10 分钟跑通命令、约 30 分钟读懂 JSON 与图；说明首次安装依赖另计。 |
| TB-3-001 | major | verified | T6/T5 | 正文冒号引出的 92 处圈号长段（遍及 0.1、0.2、9.2 等 62 个文档） | 以“：①…；②…；③…”把 3 项以上并列信息压进一个超长句，PDF 中形成大段密集文字，读者难以逐项定位，是用户反馈“句子不流畅”的主要来源之一。 | EV-3-001 | 在出版预处理中将冒号引出的 ≥3 项圈号长段转为项目列表，保留原文语义/数学/术语。 |
| TB-7-001 | major | verified | T6/T15 | 全本阅读版 前言“当前版本与外部验证边界” | 原段把 B58–B71 十余份修订报告和 B60–B71 模拟报告各排成一串长句，并把模拟读者/模拟第三方/真实外部边界混在同一条，读者很难分辨版本、模拟证据与真实边界。 | EV-7-001 | 拆成版本、模拟读者、模拟第三方复算、真实外部状态、复现口径 5 条；保留 0/1000 与 0 家、is_simulated=true。 |
| TB-3-002 | minor | open | T5/T6 | 全书剩余长句（Lab 步骤、详解与推导） | 圈号段转列表后，body_source 中仍有 247 句 ≥95 汉字的句子（最长约 248 汉字），主要分布在 Lab 分步说明、详解和推导；部分是必要的技术长句，但未逐句做人工可读性改写。 | EV-3-002 | 下一版 B72 对 247 句逐句分级：能拆则拆，技术定义保留并加粗关键词；优先 Lab 步骤与详解。 |
| TB-7-002 | minor | verified | T6 | 全本阅读版 前言“AI 生成内容披露与人工核验” | 中文句子中直接写“提交 errata issue”，英文词混用不够顺。 | EV-7-002 | 改为“提交勘误条目（errata issue）”。 |
| TB-6-001 | minor | wontfix | T13 | work_publish/book.passR2.log | 排版仍有 73 处 overfull hbox，最大 25.26pt（passQ 同量级），主要是长表格/公式；无 missing character、无 undefined、无 LaTeX warning。 | EV-6-001 | 保持观察；若加印前更严格版式验收，再逐条处理最大 3 处 >20pt 的表格/公式。 |
| TB-9-001 | minor | wontfix | T13/T15 | docs 源 vs work_publish/build_publication.py 出版预处理 | 源文件仍有 47 处列表前缺空行、3 处行内代码 LaTeX 字面量；另有 92 处列表重排只在出版 PDF 预处理生效，docs 与全本 B71 哈希未变。 | EV-9-001 | 若改 docs 源，需升版 B72、重算全本 hash、BOOK_HASH 与验证证据；本轮按 B71 冻结源，仅做出版预处理。 |

## 4. 证据日志

| evidence_id | issue | 类型 | 位置 | 摘要 | 复核角色 |
|---|---|---|---|---|---|
| EV-0-001 | TB-0-001 | text_quote | 全本阅读版 前言“首个成功承诺” | 原句：- **30 分钟**：跑通 `python -m labs.v00.ch01_lowrank`，读懂 `outputs/v00/ch01.json` 的断言与两张图。 | T16（模拟） |
| EV-3-001 | TB-3-001 | text_quote | 正文冒号引出的 92 处圈号长段（遍及 0.1、0.2、9.2 等 62 个文档） | 例：0.1“常用的矩阵范数有三类：① Frobenius 范数…；② 谱范数…；③ 核范数…。”；9.2 单句 313 汉字含 ①–⑥。 | T16（模拟） |
| EV-7-001 | TB-7-001 | text_quote | 全本阅读版 前言“当前版本与外部验证边界” | 原段：版本 bullet 含 B58_REVISION_REPORT.md 至 B71_REVISION_REPORT.md 十余个文件名；外部验证 bullet 含十余份报告路径并以“真实外部状态仍为 0/1000 读者、0 家第三方机构”结尾。 | T16（模拟） |
| EV-7-002 | TB-7-002 | text_quote | 全本阅读版 前言“AI 生成内容披露与人工核验” | 原句：请按 `CONTRIBUTING.md` 提交 errata issue，不要静默修改正文。 | T16（模拟） |
| EV-3-002 | TB-3-002 | text_quote | 全书剩余长句（Lab 步骤、详解与推导） | 统计口径：body_source.md 非表/列表/标题行按句号问号感叹号切分，CJK 字数≥95 得 247 句；例“步骤①用 make_synthetic_weight() 生成...”。 | T16（模拟） |
| EV-6-001 | TB-6-001 | text_quote | work_publish/book.passR2.log | book.passR2.log: Overfull 73；最大 25.25742pt；Missing character 0；LaTeX Warning 0。 | T16（模拟） |
| EV-9-001 | TB-9-001 | text_quote | docs 源 vs work_publish/build_publication.py 出版预处理 | build log: inserted blank lines before 47 list blocks; fixed 3 inline-code LaTeX literals; converted 92 paragraphs. docs 源与 B71 全本 hash 保持 944b25ed...。 | T16（模拟） |

## 5. 未决问题与分歧

- TB-0-001 [major] 原“30 分钟跑通 0.1 Lab 并读懂 JSON/两张图”把“跑通”和“读懂”合并，超过 self-study 类型“首个成功承诺 ≤10 分钟”的硬检查口径。（分歧：no）
- TB-3-001 [major] 以“：①…；②…；③…”把 3 项以上并列信息压进一个超长句，PDF 中形成大段密集文字，读者难以逐项定位，是用户反馈“句子不流畅”的主要来源之一。（分歧：no）
- TB-7-001 [major] 原段把 B58–B71 十余份修订报告和 B60–B71 模拟报告各排成一串长句，并把模拟读者/模拟第三方/真实外部边界混在同一条，读者很难分辨版本、模拟证据与真实边界。（分歧：no）
- TB-7-002 [minor] 中文句子中直接写“提交 errata issue”，英文词混用不够顺。（分歧：no）
- TB-3-002 [minor] 圈号段转列表后，body_source 中仍有 247 句 ≥95 汉字的句子（最长约 248 汉字），主要分布在 Lab 分步说明、详解和推导；部分是必要的技术长句，但未逐句做人工可读性改写。（分歧：no）
- TB-6-001 [minor] 排版仍有 73 处 overfull hbox，最大 25.26pt（passQ 同量级），主要是长表格/公式；无 missing character、无 undefined、无 LaTeX warning。（分歧：no）
- TB-9-001 [minor] 源文件仍有 47 处列表前缺空行、3 处行内代码 LaTeX 字面量；另有 92 处列表重排只在出版 PDF 预处理生效，docs 与全本 B71 哈希未变。（分歧：no）

## 6. 指标

- 目标覆盖率：100%（360/360）
- 代码示例：ok 68 / stale 0 / failed 0 / missing 0

## 7. 下一步

- 本阶段门通过（模拟）。可进入下一阶段门；正式出版仍以真人三审三校为准。
