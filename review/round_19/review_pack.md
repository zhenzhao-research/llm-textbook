# Textbook Review Round — 大模型教科书 GitHub 发布版（v2.3-B72-E1）

- 日期：2026-12-27
- 教材类型：self-study（自学指南）；学科包：cs_code.md（计算机 / 大模型）
- 阶段门：Stage 9 — 发布与维护（GitHub 发布结构审阅）
- 配置：full（T1–T16 全开）
- 模式声明：**模拟审稿**。本轮为 **100 个模拟专家席位**（同一模型分角色；`panel_roster.csv` 100 行、`is_simulated=true`），不是 100 位独立真人专家，不产出正式审稿结论。另设 `legal/round_01/` 模拟外部法务团队（8 角色 32 席，非真实律师、非法律意见）。
- 审稿范围：GitHub 发布版（原 commit `ed072aa39944d41caf3fd78e36db86e1b33e2cf5`）：README、LICENSE/NOTICE、CONTRIBUTING/SECURITY、第三方数据卡、CI、publication、review 索引、Release 资产（PDF/zip/SHA）与发布声明；共 32 个审读单元。**未重审 67 章正文**（round_18 已审，正文未变）。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `bdeb1641dbe3689b0188e1bc4e8c64ec8e3fe89c4df06306f513cfd093fa97cb`（GitHub 版；规范版 `063adc7b...`，仅差 2 行合并说明与 76 张图相对路径）
  - 代码仓：`.` @ `ed072aa`
  - E1 PDF：1,518 页 / 20,364,632 字节 / SHA-256 `0530a0f6d409b18d2bd5ae423155fd92f0c1a5844b60535bb067a649a54bb4f8`
  - E1 zip（修复后）：39,183,230 字节 / SHA-256 `727143f7788be0820e7d12dfe94e79fcec498bffebb25b5f2d26b0d9e8745491`
- 利益冲突声明：无（模拟审稿）。

## 一、独立审稿意见（16 个角色聚合视图）

完整意见见 `roles/T1.md`–`roles/T16.md`；每个角色 6 席，共 96 席 + 4 个复核席（T16 主席、T13 Release 复核、T9 CI 复核、T15 许可复核）。不把席位票数当证据。

- **T1 学科资深作者（模拟）**：正文未改；67 章/68 Lab/10 项目/619 原习题/256 练习册题/76 图/134 锚点与 PACKAGE_MAP、B72 报告一致。
- **T2 反方 / 纠错人（模拟）**：未发现把模拟当真实；3 条 major（依赖、zip、LICENSE/NOTICE）是发布前必须修复项。
- **T3 教学设计师（模拟）**：首通路径清楚；依赖说明需补齐（TB-9-006）。
- **T4 学习科学（模拟）**：README 结构由浅入深；两个 SHA 口径需一句解释（TB-9-004）。
- **T5 冷读者（模拟）**：只读 README 可跑通 `ch01_lowrank`；依赖扫描发现干净环境缺包（TB-9-001）；详见 `cold_read_report.md`。
- **T6 中文技术编辑（模拟）**：版本号与措辞总体统一；NOTICE/README_DETAILED/CHANGELOG 需同步（TB-9-003、TB-9-010）。
- **T7 术语一致性（模拟）**：bdeb/063adc 口径需解释；review 索引需更新（TB-9-004、TB-9-009）。
- **T8 习题测评（模拟）**：本轮未改题；题目/答案未回退，无新问题。
- **T9 代码工程（模拟）**：依赖缺失是最大发布阻塞；修复后 pytest 415 passed、collect 415、可选库屏蔽可收集；build 脚本/包内重建一致。
- **T10 教学代码（模拟）**：首通 Lab 无需 GPU/付费 API；锁文件修复后初学者可按 README 安装。
- **T11 数据与合规（模拟）**：无作者个人邮箱/密钥；LongPIBench 为合成；prompt_injections 许可冲突需保守分发与移除通道（TB-9-007）。
- **T12 图表与无障碍（模拟）**：全仓相对链接除模板占位符外无缺失；book/ 76 张图路径已为 `../plots/`。
- **T13 排版出版（模拟）**：PDF 未变；zip 内构建说明/脚本过期需重打（TB-9-002）；convert_svgs 可选依赖需说明（TB-9-008）。
- **T14 教师视角（模拟）**：教师入口清楚；正文未变，无新问题。
- **T15 版权与出版合规（模拟）**：LICENSE 范围/NOTICE 版本/贡献许可/prompt_injections 需修；已加模拟法务团队 32 席复核。
- **T16 元审稿（模拟）**：首轮 CONDITIONAL（3 major open）；修复并复核后 **PASS（模拟）**；3 major + 7 minor 全关闭；0 blocking / 0 open major。

## 二、元审稿整合

- 去重后问题数：**10**（blocking 0 / major 3 / minor 7）；修复后全部 `verified`（3 major + 7 minor 关闭）。详见 `issue_log.csv`、`evidence_log.csv`（16 条证据）。
- 主要分歧：无 blocking 级分歧。T9/T16 对“未做全新 venv 在线安装”保留不确定点，以静态导入闭包 + 可选库屏蔽收集 + 当前环境 415 passed 作为复验；T13/T15 对 zip 必须重打无分歧；T11 对 prompt_injections 选择“保留数据 + 严格署名 + 移除通道”而非删除（删除会破坏 B47 测试中的 parquet SHA 断言），并把它列为残余风险。
- **门决策：PASS（模拟）**（首轮 `CONDITIONAL`；修复后 PASS）。0 open blocking、0 open major；Stage 9 自动关口条件均满足（`outputs/gate_decision_stage9.md`、`decision_log.csv`）。
- 决策理由：用户要求的 GitHub 发布版审稿与模拟外部法务审阅均已完成；所有发布前 major/minor 已修复并有证据；正文未改，不重复审 67 章。PASS 仅为模拟门结论，不等于正式出版通过，也不替代真实律师意见。

| ID | 阶段 | 角色 | 严重度 | 状态 | 位置 | 问题 | 必须的修改或证据 | 复核方式 |
|---|---|---|---|---|---|---|---|---|
| TB-9-001 | 9 | T9 | major | verified | requirements-lock.txt、pyproject.toml | 干净环境缺 pandas/scikit-learn/transformers/peft 等，pytest 收集失败 | 补锁依赖；静态依赖扫描 + collect + 415 passed | T16（模拟） |
| TB-9-002 | 9 | T13 | major | verified | dist/E1 zip | zip 内 README_构建说明哈希过期、构建脚本旧快照 | 同步 staging、重打 zip 727143f7...、更新 SHA | T16（模拟） |
| TB-9-003 | 9 | T15 | major | verified | LICENSE、NOTICE | 适用目录漏 book/reports/publication 等；NOTICE 仍 B58 | 更新 LICENSE/NOTICE 并同步 zip | T16（模拟） |
| TB-9-004 | 9 | T1/T7 | minor | verified | README.md | 未解释 bdeb 与 063adc 两个全本哈希 | README 加一句说明 | T16（模拟） |
| TB-9-005 | 9 | T15 | minor | verified | CONTRIBUTING.md | 缺贡献入站许可 | 增贡献许可段 | T16（模拟） |
| TB-9-006 | 9 | T3/T6 | minor | verified | requirements-lock、README | lock 头部旧版本；依赖说明不全 | 更新头部与 README | T16（模拟） |
| TB-9-007 | 9 | T11 | minor | verified | prompt_injections DATA_CARD | 上游许可冲突缺分发口径与移除通道 | 加保守 CC BY 4.0 口径与 takedown | T16（模拟） |
| TB-9-008 | 9 | T13 | minor | verified | publication/README | convert_svgs 可选依赖未说明 | 加可选依赖段与 CHROMIUM_BIN | T16（模拟） |
| TB-9-009 | 9 | T7/T16 | minor | verified | review/README、PACKAGE_MAP | round_19 未索引 | 更新为 round_01–round_19 + legal/ | T16（模拟） |
| TB-9-010 | 9 | T6 | minor | verified | README_DETAILED、CHANGELOG | 仅写规范版哈希 | 顶部加 GitHub 版说明与记录 | T16（模拟） |

## 三、分歧与未决问题

- 无 blocking/major 未决；残余不确定点：①未做全新 venv 在线 pip 安装（大包网络耗时），以依赖静态闭包 + 可选包屏蔽收集 + 当前环境 415 passed 复验；②prompt_injections 未获上游书面确认，按保守口径缓解并列为法务残余风险；③真实外部审稿/法务/读者仍为 0。真实律师意见、正式出版查重与商用授权见 `legal/round_01/`。

## 四、对齐矩阵更新

本轮为发布结构审阅，不重审学习目标；`objective_matrix.csv` 与 `assessment_blueprint.csv` 保持空壳（0 行），沿用 `review/round_18/` 的 360/360 目标覆盖记录。

## 五、代码—书映射核验

见 `code_book_map.csv`：68 条（ok 68 / stale 0 / failed 0 / missing 0）；沿用 round_18 的 68 章 Lab 命令，本轮复核首通与全量 pytest/build。

## 六、下一门

- 允许进入：**GitHub 公开开源发布（保留模拟/非正式审稿/非法律意见声明）**；不授权正式出版或商业发行。
- 未关闭项：round_18 的 3 条 minor open（长句/overfull/测评蓝图）仍在；round_19 无未关闭 blocking/major。
- 正式出版/商用前：真实律师审阅（`legal/round_01/legal_review_report.md` 第六节 10 问）、逐章查重、上游 prompt_injections 确认或改下载脚本、公开数据 PII 专项、字体/图表清权。

## 附：本轮指标（validate_pack.py 输出）

| 指标 | 数值 |
|---|---|
| 目标覆盖率 | 不适用（发布结构审阅；沿用 round_18 的 360/360） |
| 示例可运行率（ok / 全部示例） | 68/68 = 100% |
| 冷读通过率 | 通过（模拟冷读；依赖问题已记 TB-9-001 并修复） |
| 习题覆盖率 | 不适用（未改题；沿用 round_18） |
| 本轮新增开放 issue 数 | 0（10 条均已 verified） |
