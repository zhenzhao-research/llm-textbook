# Textbook Review Round — 大模型教科书 v2.3-E1 电子教学版（v2.5.2 round_28 发布后一致性复核）

- 日期：2026-12-28
- 教材类型：self-study（自学指南）
- 阶段门：Stage 9 — 发布与维护（public_release 公开电子教学版）
- 配置：full（T1–T17，全部为同一模型模拟角色，未调用子 agent）
- 模式声明：模拟审稿；真实外部读者=0、真实外部机构=0。本轮不新增真人审稿或外部验证。
- 复核范围：round_27 → round_28 无书稿正文/代码/发布资产改动；定向复核 GitHub Release `v2.3-E1` 官方资产与正文、tag `v2.3-E1`、`release_manifest.json` 与公开下载副本一致性，关闭 `TB-9-015`。
- 授权依据：用户明确回复“好。我认可你的建议，去做吧”，授权 push main、更新 `v2.3-E1` Release 资产与正文、将 tag `v2.3-E1` 对齐审稿源码提交 `94f6929`、新建 round_28 复核关闭 `TB-9-015`。
- 书稿／资产哈希（自 `94f6929` 起未变）：
  - 全本 Markdown：`book/大模型教科书_v2.3_全本阅读版.md` — `a9c5d1f8a2f9f22105c4a3f983767d3caeeb00d09327fb2427892b6fd6e32d7b`（26,100 行 / 3,932,086 字节）
  - PDF：`dist/大模型教科书_v2.3-E1_电子教学版_A4.pdf` — `0d96a60982dff737a5b7adb3c9846b8c81c6dd30409ae8fcfbbbbd30dd2a9473`（20,319,093 字节 / 1,505 页）
  - zip：`dist/大模型教科书_v2.3-E1_电子教学版_20261227.zip` — `a7eb38e5fa1f471e8c9114098146f431123ccd70b5dab529dfc33437618b9a4a`（36,889,051 字节 / 178 成员）
- 代码仓：`https://github.com/zhenzhao-research/llm-textbook`；`base_commit=032f3e2`、`target_commit=94f6929`；`git diff --stat 94f6929..032f3e2 -- . ':(exclude)review'` 为空；`origin/main=032f3e2`，`v2.3-E1` tag 指向 `94f6929`。
- 外部实践卡：`scout_card.md`（沿用 round_27 同日来源，5 条公开来源、4 类检索覆盖；本轮不新增检索，不冒充新增外部验证）。
- 利益冲突声明：无；17 位角色均为同一模型模拟，不是独立真人审稿。

## 一、独立审稿意见与复核角色

17 份角色意见见 `roles/T1.md`–`roles/T17.md`。T1–T12、T14、T17 的意见与 round_27 一致（书稿、代码与公开读者层未改）；T13、T15、T16 已在 round_28 更新为发布后复核结论。

| 角色 | 判断 | 关注点摘要 | 文件 |
|---|---|---|---|
| T1 学科资深作者 | PASS（模拟，本角色范围） | 正文/公式/读数未改，round_27 结论保持 | `roles/T1.md` |
| T2 学科反方 / 纠错人 | PASS（模拟，本角色范围） | 反向抽样无新概念硬伤 | `roles/T2.md` |
| T3 教学设计师 | PASS（模拟，本角色范围） | 学习路径 A–D 学时口径保持 | `roles/T3.md` |
| T4 学习科学专家 | PASS（模拟，本角色范围） | 目标—练习—反馈闭环保持 | `roles/T4.md` |
| T5 冷读者 | PASS（模拟，本角色范围） | round_27 冷读记录继承，书稿哈希未变 | `roles/T5.md` |
| T6 中文技术编辑 | PASS（模拟，本角色范围） | 术语与限定语保持 | `roles/T6.md` |
| T7 术语与一致性编辑 | PASS（模拟，本角色范围） | 13 文件 reader scan CLEAN；PACKAGE_MAP 未改 | `roles/T7.md` |
| T8 习题与测评专家 | PASS（模拟，本角色范围） | 360/360 目标覆盖与题库保持 | `roles/T8.md` |
| T9 配套代码工程审稿人 | PASS（模拟，本角色范围） | 代码未改；consistency 复跑通过 | `roles/T9.md` |
| T10 教学代码审稿人 | PASS（模拟，本角色范围） | 源码差异为空；zip 成员校验通过 | `roles/T10.md` |
| T11 数据 / 安全 / 合规审稿人 | PASS（模拟，本角色范围） | 0/0 外部计数与单一声明一致 | `roles/T11.md` |
| T12 图表与无障碍审稿人 | PASS（模拟，本角色范围） | 76 SVG 与 PDF 页数保持 | `roles/T12.md` |
| T13 排版与出版技术专家 | PASS（模拟，本角色范围） | 官方 Release 三资产哈希与 manifest 一致；tag→94f6929 | `roles/T13.md` |
| T14 教师 / 授课者视角 | PASS（模拟，本角色范围） | 教师用书与路径可排课 | `roles/T14.md` |
| T15 版权与出版合规专家 | PASS（模拟，本角色范围） | Release 正文旧口径清零；8 载体 disclosure CLEAN | `roles/T15.md` |
| T16 元审稿人（教材主编） | PASS（模拟） | TB-9-015 可关闭；门槛证据齐全，stage 9 PASS（模拟） | `roles/T16.md` |
| T17 外部实践侦察官 | PASS（模拟，本角色范围） | 沿用外部实践卡；不替代内容/合规判断 | `roles/T17.md` |

## 二、元审稿整合

- 问题跟踪数：6（blocking 2、major 2、minor 2，全部 `verified` 关闭）；未关 blocking=0、未关 major=0、未关 minor=0。
- 本轮新增问题：0。
- 主要分歧：无。
- 门决策：PASS（模拟）——8 项阶段 9 关口条件全部 PASS（以 `outputs/gate_decision_stage9.md` 为准）。
- 决策理由：`TB-9-015` 的关闭条件已满足：官方 GitHub Release 三资产已替换为候选版本、正文旧口径清零并保留边界声明、tag 对齐 `94f6929`；下载回验与 `verify_release.py` 12/12 PASS。
- 发布通道说明：当前执行环境无 GitHub Release 写 token/`gh` 登录；经用户授权后，用一次性 GitHub Actions workflow（临时分支 `release-update-temp`，仅提交 workflow 与 Release 正文）调用仓库 `GITHUB_TOKEN` 替换官方 Release 资产并更新正文，随后删除临时分支；最终验收全部以 GitHub 官方 Release 页面/下载 URL 为准，未用临时 CDN 或临时链接替代发布页。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题与复核结论 | 证据 |
|---|---|---|---|---|---|---|---|
| TB-9-009 | 9 | T15 提 / T13 复定 | blocking | verified | CITATION.cff；扫描配置 | 声明指针与 8 载体/13 文件 CLEAN 保持，复核关闭 | EV-9-037 |
| TB-9-011 | 9 | T3 提 / T4 复定 | major | verified | docs/00_front_matter.md | 路径学时口径保持，复核关闭 | EV-9-038 |
| TB-9-012 | 9 | T9 提 / T10 复定 | major | verified | 5 章 Lab 规格；PACKAGE_MAP | 5 章运行入口与模块表保持，复核关闭 | EV-9-039 |
| TB-9-013 | 9 | T13 提 / T7 复定 | minor | verified | PACKAGE_MAP 0.1/4.4/5.1 | 三篇样章核心模块保持，复核关闭 | EV-9-040 |
| TB-9-014 | 9 | T15 提 / T7 复定 | minor | verified | 公开维护文档 | 旧批次/旧计数清零，13 文件扫描 CLEAN | EV-9-041 |
| TB-9-015 | 9 | T13 提 / T15 复定 | blocking | verified | GitHub Release v2.3-E1；dist/ | 官方 Release PDF/zip/SHA256SUMS 与 manifest 一致；正文旧口径 0 命中；tag→94f6929；复核关闭 | EV-9-044; EV-9-048 |

## 三、发布后一致性回验

- Release API：`release id=498908826`、tag `v2.3-E1`、更新于 `2026-12-27T22:28:08Z`（北京时间 2026-12-28 06:28:08）；原始 JSON 见 `outputs/release_api_v2.3-E1.json`。
- 官方下载回验（`outputs/release_download_sha256.txt`）：
  - `llm-textbook_v2.3-E1_teaching-edition_A4.pdf`：20,319,093 字节，`0d96a609…`；
  - `llm-textbook_v2.3-E1_teaching-edition_20261227.zip`：36,889,051 字节，`a7eb38e5…`；
  - `SHA256SUMS.txt`：228 字节，`275bbc2c…`，校验 PDF 与 zip 两行。
- tag：remote `refs/tags/v2.3-E1` → annotated tag `1958afc` → commit `94f6929`（`outputs/tag_check.txt`）。
- Release 正文：旧口径“22 轮/100 个模拟专家席位/1000 名合成读者”0 命中；保留模拟审稿、模拟法务、模拟读者、非正式出版、无 ISBN、未经三审三校、真实外部读者/机构 0/0、`94f6929` 指针。
- `verify_release.py --manifest review/round_28/release_manifest.json --root . --policy review/round_28/release_policy.json --downloaded-dir /tmp/round28_release_downloads`：12/12 PASS、0 error、0 warning（`outputs/verify_release.json`）；其中 Markdown 由已校验 zip 的 `02_全本阅读版/` 解出比对，checksum 副本与 Release `SHA256SUMS.txt` 同字节补齐，以覆盖 manifest 的 4 个 artifact。
- 读者层/披露/仓库一致性：`scan_reader_leaks.py` 13 文件 CLEAN（skip=0、error=0）；`check_disclosure_once.py` 8 载体 CLEAN（6 full + 2 pointer、error=0）；`sync_disclosure.py --check` OK；`check_repo_consistency.py` OK（3200 路径 missing=0、zip members checked）。
- 继承证据：`objective_matrix.csv`（360/360 covered）、`assessment_blueprint.csv`（360/360）、`code_book_map.csv`（68/68 ok）、`cold_read_report.md`、`release_rehearsal_report.md` 与 `rehearsal_feedback_log.csv`（rounds=1、candidate `a7eb38e5…`、7 条反馈均模拟）均来自 round_27/round_26；书稿源自 `94f6929` 未改，故未重复全书内容审读与全量 pytest，本轮只做发布后定向复验与快速一致性复跑。

## 四、下一门

- 阶段 9 门决策：PASS（模拟），未关 blocking=0、major=0；这是模拟审稿结论，不是正式审稿通过或真人三审三校。
- 后续：把 round_28 归档提交推送到 `origin/main`；不再改动 `v2.3-E1` Release 资产或移动 tag，除非有新的授权与变更。
- 边界：真实外部读者=0、真实外部机构=0；AI 辅助披露与“非正式出版”限定语必须继续保留。