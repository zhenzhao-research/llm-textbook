# Textbook Review Round — 大模型教科书 v2.3-B59

- 日期：2026-12-26
- 教材类型：academic（学术教材）
- 阶段门：Stage 9 — 发布与维护（覆盖全书 Stage 0–9 追溯证据）
- 配置：full（T1–T16 全开）
- 模式声明：模拟审稿 16 位（T1–T16，同一模型角色扮演，非真人、非独立证据、非正式出版审稿）
- 审稿范围：全书 67 章（62 章 + 5 样章）与附录 A–J、前言/阅读指南、教师用书、章节契约、图表索引、配套代码 70 个入口、测试与发布维护材料
- 审稿方式：① 全书自动扫描（67 章固定 H2、619 道习题、70 个 `python -m` 入口、71 张章内嵌图、76 张 SVG、122 个 JSON、55 个测试文件、公式定界符、术语变体）；② 重点章抽读（1.4、2.5、2.7、2.8、3.5、3.6、4.2、4.7、8.2、9.2）；③ 工程复核（`pytest` 391 passed、`lint_chapters` 6/6、`lint_specs` 13/13、`lint_frontier` 122/122、`audit_readings` 101/101、`audit_depth` PASS、`code_book_runs.json` 70/70 逐条 rc=0、`objective_matrix` 360/360 covered、图注读法 71/71 + 索引 76/76）；④ 2 位模拟冷读者按 `cold_read_checklist.md` 记录复述/卡点/自测（`is_simulated=true`）。**未逐句通读 67 章**，不等于领域专家全稿精读。
- 书稿路径与版本哈希：
  - `book/大模型教科书_v2.3_全本阅读版.md` — `fdff76c3725154f877a1b2c5451826764b0656090b6933e480bffc82feec9f7d`
  - 代码仓：`.` @ `4a7179a`（tag `v2.3-B59`）
- 利益冲突声明：无真实外部利益相关方；全部意见为同一模型模拟角色，存在同源偏差，已保留分歧与不确定性。

## 一、独立审稿意见

### T1 学科资深作者（模拟）
- 审读范围：全书结构、公式口径、边界声明与重点章 1.4/2.5/2.7/3.5/3.6/4.7/8.2/9.2。
- 总体判断：PASS
- 三条主要优点：
  1. 1.4 的模块/函数名与仓库真实 API 对齐，`llmbook/nn/rope.py` 的 `apply_rope`、`sinusoidal_encoding` 与 Lab 函数可追溯。
  2. 读数纪律保持：`audit_readings` 101/101；3.5=8993 字（≤9000，margin 7）、4.7=8101 字（≥8000）；`audit_depth` 67/67 章达到 8000 字目标，special red lines PASS。
  3. 前言含读者画像、前置、534 学时、5 条路径、首个成功承诺、不教什么与同类书对标；B59 未破坏原有口径。
- Blocking：无。
- Major：无。
- Minor：B59 为给图注读法腾字数，2.5 压到 8797/8800、3.6 压到 8800/8800、3.5 保持在 8993/9000，边际很薄；下一版加正文时须同步核对字数红线。
- 必须向作者提出的 3 个问题：① 3.5 的 margin 7 是否留出后续勘误空间？② 2.7/2.8 的公开点集是否随数据更新标注版本？③ 若未来补真实读者数据，是否保留当前合成读数对照？
- 需要补充的材料：无阻断材料；正式出版前建议补领域专家逐章审读记录。

### T2 学科反方 / 纠错人（模拟）
- 审读范围：过度声称、反例、锚点验收口径、合成与真实数据边界。
- 总体判断：PASS
- 三条主要优点：
  1. 锚点口径明确：CPU 可做全部进 Lab；领域数据/硬件/集群/综述观察项不计入 Lab 承诺，措辞未因 B59 改版回退。
  2. 不把 1000 名合成读者、27 家模拟第三方写成真实证据；前言/README/validation 均标 `is_simulated=true` 与真实 0/1000、0 家。
  3. 3.5/4.7 与 3.6 的失效条件、单位与“不能外推真实 LLM/GPU”的边界仍在。
- Blocking：无。
- Major：无。
- Minor：少数“CPU 可做锚点全部进 Lab”的表述仍需紧跟括号说明观察项数量（现已有边界段，属可读性）。
- 必须向作者提出的 3 个问题：① 领域数据锚点中是否仍有可用公开数据但未进 Lab 的条目？② 硬件/集群观察项是否会在下一版被误写成实测？③ 外部验证 0/1000 的状态是否随版本更新？
- 需要补充的材料：锚点分诊逐条状态表（已有 ANCHOR_TRIAGE，可随下版更新）。

### T3 教学设计师（模拟）
- 审读范围：阶段 0–2 的前言、学时、章节契约、目标—习题—验收映射。
- 总体判断：PASS
- 三条主要优点：
  1. `docs/00_front_matter.md` 给出目标读者、前置诊断、534 总学时与 5 条学习路径、首个成功承诺、不教什么与同类书对标。
  2. 章节契约覆盖 67 章 360 条目标；B59 重建后 `objective_matrix.csv` 仍 360/360 covered，3 条人工覆盖均有 `mapping_source=manual_override`。
  3. 67 章 Lab 入口与章末验收一一对应，68 个章节 Lab（4.4 双 Lab）与 10 个卷末项目补足实践闭环。
- Blocking：无。
- Major：无。
- Minor：人工覆盖仅处理了 round_02 点名的 3 条，其余 357 条仍为 bigram 自动初配；本轮抽查未见断层，但不等于已逐条人工语义复核（已在 notes 标明）。
- 必须向作者提出的 3 个问题：① 5 条路径的学时是否互斥还是可重叠？② 后续自动映射调整是否必须保留 `mapping_source`？③ 章节契约 JSON 是否作为下游组卷的唯一来源？
- 需要补充的材料：若进入正式出版，建议补一轮 360 条映射的人工抽核记录。

### T4 学习科学专家（模拟）
- 审读范围：认知负荷、示例→练习过渡、检索与跨章回顾、模拟冷读记录。
- 总体判断：PASS
- 三条主要优点：
  1. 每章“学习目标→核心公式/推导→Lab→习题→章末验收”的固定结构降低检索成本，必修/选读标注帮助分层阅读。
  2. 619 题统一星级与预计用时，给自学者可规划的负荷预算；附录 D 619 题均有 1–2 句自检要点。
  3. B59 为 76 张图补充“读法：…”（轴含义、单位、比较要点），减少读者在图上自行猜变量。
- Blocking：无。
- Major：无。
- Minor：部分章（如 3.5、5.1）概念密度高，模拟冷读者仍需回看前置；建议章首“先修自测”再加一句“卡住先回看哪节”。
- 必须向作者提出的 3 个问题：① 每章 7–10 学时是否含 Lab 时间？② 跨章综合题是否在目录中可检索？③ 学习路径是否给零基础读者留补课入口？
- 需要补充的材料：真实读者耗时与错误率记录（按用户口径本轮不开展）。

### T5 冷读者（模拟）
- 审读范围：按 `cold_read_checklist.md` 模拟 2 位画像（CS 大三、转行工程师），抽读 1.4/2.5/3.5/3.6/8.2/9.2 与附录 D。
- 总体判断：CONDITIONAL（模拟冷读通过；无真人冷读，用户明确要求模拟口径）
- 三条主要优点：
  1. 两位模拟读者都能复述抽读章核心意思，并能做对至少 1 道自测题；未遇到“照书跑不通”的阻断。
  2. 1.4 运行命令与输出路径一致；术语首次出现有中文名/英文括注。
  3. B59 的图注读法与 2.5/3.6 图注压缩后仍能独立读懂“横轴/纵轴/看什么”，9.2 的图注读法问题（TB-6-003）已消除。
- Blocking：无。
- Major：无（真实冷读缺失按用户口径列为 wontfix，见 TB-8-001；不冒充真人记录）。
- Minor：2.5 压缩后“固定步数 vs 固定 token”两种口径仍需读两遍表头；建议下版表头加列名。
- 必须向作者提出的 3 个问题：① 1.4 的 RoPE 形状能否在首次出现处多给一句维度提示？② 2.5 表头能否加“固定步数/固定 token”列名？③ 图注读法中的单位是否能再覆盖非重点图？
- 需要补充的材料：真实目标读者冷读原始记录（按用户口径本轮不开展，0 名）。

### T6 中文技术编辑（模拟）
- 审读范围：重点章 1.4/2.5/3.5/4.2/8.2/9.2 的翻译腔、长句、术语首次定义、指代与中英混排；B59 新增图注读法句式。
- 总体判断：PASS
- 三条主要优点：
  1. “投机解码”“KV cache”等术语统一，论文原题保留大小写有说明；未发现同一概念两个中文名。
  2. 公式与中文句子的衔接自然；图注新增“读法：…”采用“横轴为…纵轴为…看…”的中文直述，没有模板套话堆砌。
  3. 每章常见误区采用“先断言误解→再给边界”的中文技术写作结构，便于扫读。
- Blocking：无。
- Major：无。
- Minor：2.5 压缩后个别段落指代“该组”需回看上文表格；3.5 为保字数删除了一句总结，段间过渡略紧。
- 必须向作者提出的 3 个问题：① “必修/选读”两行的位置是否全书一致？② 缩写首次出现是否都在同一章内展开？③ 代码注释中英混用是否有统一规则？
- 需要补充的材料：全书逐句编辑记录（本轮仅抽读）。

### T7 术语与一致性编辑（模拟）
- 审读范围：`docs/SYMBOLS.md`、`docs/STYLEGUIDE.md`、`term_sheet.csv`、版本水位、图表编号。
- 总体判断：PASS
- 三条主要优点：
  1. `term_sheet.csv` 含 12 条核心术语 + 174 条符号表条目（共 186 行），来源标 `docs/SYMBOLS.md`，可追溯。
  2. 版本水位统一 v2.3-B59：README、PACKAGE_MAP、STYLEGUIDE、SYMBOLS、附录 G、CHANGELOG 与 git tag 一致；PACKAGE_MAP 计数更新为 122 个 JSON（新增 `code_book_runs.json`）。
  3. 图表编号、图索引与读法句子由 `embed_figures.py`/`build_figure_index.py` 生成；`lint_chapters` 6/6 通过。
- Blocking：无。
- Major：无。
- Minor：`term_sheet.csv` 符号条目使用 LaTeX 符号作 `term_en`，后续给排版团队用可加一列纯文本名。
- 必须向作者提出的 3 个问题：① 5.1 的 `V` 双关是否在正文每处都显式消歧？② 图表编号是否由脚本生成而非手改？③ 新章节加入时版本水位由哪个脚本检查？
- 需要补充的材料：无阻断材料。

### T8 习题与测评专家（模拟）
- 审读范围：619 道习题、附录 D、章节契约、目标—习题—验收映射。
- 总体判断：PASS
- 三条主要优点：
  1. 619 题统一 `N. ★（约 X 分钟）` 体例，附录 D 619 题 0 占位，每题有 1–2 句自检要点；题号与正文一致。
  2. 360 条目标全部映射到题号与章末验收（360/360 covered）；B59 的 3 条人工覆盖写回 JSON 与 Markdown，保留 `mapping_source=manual_override`，不把自动初配冒充人工复核。
  3. 章末验收 checkbox 已解析进契约 JSON/Markdown，便于教师组卷和读者自测。
- Blocking：无。
- Major：无。
- Minor：除 3 条人工覆盖外，其余映射仍为自动初配；后续若改题号，需重跑 `build_chapter_contracts.py` 并复核 `mapping_source`。
- 必须向作者提出的 3 个问题：① 人工覆盖条目在下一版是否继续保留并纳入回归测试？② 619 题中开放题比例是否满足抗 AI 代答要求？③ 是否有题库按难度/章自动组卷脚本？
- 需要补充的材料：人工抽核其余自动映射的记录（非阻断）。

### T9 配套代码工程审稿人（模拟）
- 审读范围：`labs/` 98 个 .py、`llmbook/` 94 个 .py、70 个 code_book_map 入口、依赖锁、测试、`outputs/vApp/code_book_runs.json`。
- 总体判断：PASS
- 三条主要优点：
  1. `pytest` 391 passed；`lint_chapters`/`lint_specs`/`lint_frontier` 全过；依赖在 `pyproject.toml` 与 `requirements-lock.txt` 锁定。
  2. B59 新增 `tools/verify_code_book.py`，在临时副本逐条重跑 code_book_map 全部 70 条，`outputs/vApp/code_book_runs.json` 记录 total=70、passed=70、failed=0、verified_at=2026-12-26、Python 3.12.11，每条 rc=0；不覆盖正文冻结 JSON。
  3. 全本阅读版图片相对路径可从上级目录解析，不需要手工维护两套路径；70/70 期望输出在真实仓均存在。
- Blocking：无。
- Major：无。
- Minor：逐条重跑在临时副本执行（为保护冻结 JSON），日志记录的是副本内的输出存在性；复现时须按 `tools/verify_code_book.py` 说明使用副本。
- 必须向作者提出的 3 个问题：① `requirements-lock.txt` 是否含间接依赖？② 1.4 的 `4.532` 冻结值与 JSON 是否同步脚本检查？③ 跨机器/跨 torch 版本按用户口径忽略，是否在 README 写明？
- 需要补充的材料：无阻断；如需可把运行时快照纳入下一版可视化。

### T10 教学代码审稿人（模拟）
- 审读范围：章节 Lab 的可读性、最短路径、命名与注释、与正文对应。
- 总体判断：PASS
- 三条主要优点：
  1. 单文件可跑的章节 Lab 占多数，入口统一 `python -m labs.vXX.chYY_*`，输出 JSON 与正文读数对应。
  2. 1.4 的 Lab 函数名直白：`train_learned_positions`、`retrieval_metrics`、`extrapolation_probe`，与正文步骤一一对应。
  3. 错误示例/边界声明在代码注释与正文均有标注，没有把 toy 代码包装成生产实现；B59 重跑 70/70 未发现入口漂移。
- Blocking：无。
- Major：无。
- Minor：部分前沿 Lab（b51–b55）依赖本地缓存模型，首次读者需要先看 `data/open/README.md`。
- 必须向作者提出的 3 个问题：① 前沿 Lab 的最小缓存清单是否在单个文件可查？② 注释是否解释“为什么”而非重复“做什么”？③ 是否所有 Lab 都有 `if __name__ == "__main__"`？
- 需要补充的材料：前沿 Lab 缓存对照表（已有数据卡，可加链接）。

### T11 数据 / 安全 / 合规审稿人（模拟）
- 审读范围：数据许可、公开数据卡、敏感信息、攻击/安全内容边界、第三方模型许可。
- 总体判断：PASS
- 三条主要优点：
  1. 公开数据均登记在 `data/open/README.md` 与数据卡，未发现真实 PII、密钥或内网地址；模拟数据/合成结果有 `is_simulated=true`。
  2. 三套许可（正文/插图 CC BY-NC-SA 4.0、代码 MIT、第三方数据各自许可）写在 LICENSE/NOTICE/LICENSES。
  3. 安全类章节与对抗/评测 Lab 保留授权边界与“不用于攻击真实系统”的声明；B59 的 `code_book_runs.json` 只含命令与运行时，不含敏感信息。
- Blocking：无。
- Major：无。
- Minor：第三方模型权重的下载/缓存许可提示分散在数据卡与 Lab 注释，建议 README 增加汇总入口。
- 必须向作者提出的 3 个问题：① 公开数据快照校验和是否随数据卡保存？② 前沿模型权重是否再分发？③ 模拟数据的 `is_simulated` 是否所有文件都有？
- 需要补充的材料：无阻断材料；建议补权重许可汇总表。

### T12 图表与无障碍审稿人（模拟）
- 审读范围：71 张章内嵌图、76 张 SVG、`docs/figures_index.md`、alt/图注/读法/色彩。
- 总体判断：PASS
- 三条主要优点：
  1. 76/76 张 SVG 补齐 `<title>/<desc>`，`READING_NOTES` 覆盖 76/76；71/71 章内图注含“数据来源+读法：…”，`docs/figures_index.md` 76/76 条含读法。
  2. 67 章共 71 张章内图均嵌入 `### 本章图表`，有 alt 与独立图注；5 张项目/公开数据图在 `docs/figures_index.md` 统一登记。
  3. 读法句子写清轴含义、单位或比较要点（如 2.5 三行看学习率/损失/梯度范数、3.6 算术强度与可达 MFU、3.5 验证 token 交叉熵），可脱离正文理解图在讲什么。
- Blocking：无。
- Major：无。
- Minor：`docs/figures_index.md` 的图注使用文件级说明（`文件：plots/…svg`）而非章内图号；不追踪编号时可读，但跨索引查找章内图号需回章。未做灰度打印重渲染抽检。
- 必须向作者提出的 3 个问题：① 图中曲线除颜色外是否有线型/标记区分？② 每张图的单位是否都在坐标轴标题？③ 后续能否用脚本检查每张图注含“来源+读法”？
- 需要补充的材料：灰度打印抽检记录（本轮未做）。

### T13 排版与出版技术专家（模拟）
- 审读范围：Markdown 结构、编号、公式定界符、全本阅读版、多格式支持记录。
- 总体判断：PASS
- 三条主要优点：
  1. 67 章固定 10 个二级标题，编号与交叉引用一致；公式统一 `\(...\)`/`\[...\]`，抽查无 `$...$` 混用。
  2. 全本阅读版由脚本重建（22,815 行，含前言、67 章、附录 A–J、教师用书、章节契约、图表索引），无需手工合并；hash 与 B59 tag 对应。
  3. `docs/format_smoke.md` 记录 1.4/2.5/3.5 三章 Pandoc HTML 烟测 3/3 rc=0、stderr 空；PDF/EPUB 明确留待正式出版阶段。
- Blocking：无。
- Major：无。
- Minor：未做 PDF/EPUB 版式、书签与分页检查（按当前交付范围明确不做，属正式出版前工作）。
- 必须向作者提出的 3 个问题：① 正式出版是否计划从 Markdown 自动生成 PDF/EPUB？② 公式在目标平台是否都能渲染？③ 图表编号是否由脚本自动生成而非手改？
- 需要补充的材料：PDF/EPUB 版式样张（正式出版前）。

### T14 教师 / 授课者视角（模拟）
- 审读范围：`docs/teacher_guide.md`、67 章 45/90 分钟切分、课堂提问、作业、评分、试讲记录。
- 总体判断：PASS
- 三条主要优点：
  1. 教师用书 1718 行，覆盖 67 章 45/90 分钟切分、PPT/板书骨架、课堂提问、作业与评分标准、题库/组卷建议。
  2. 明确标出模拟试讲记录 `is_simulated=true`，未冒充真人试讲；与章节契约、习题编号对应。
  3. 章末验收与习题星级可直接用于布置作业和课堂小测；B59 后章节编号/题号未被破坏。
- Blocking：无。
- Major：无。
- Minor：TB-8-002 中真人教师试讲仍未做（按用户口径模拟）；建议正式开课前补一次 1 章真人试讲并记录。
- 必须向作者提出的 3 个问题：① 45/90 分钟切分是否含学生动手时间？② 课堂提问是否有参考答案？③ 组卷能否按星级自动抽题？
- 需要补充的材料：真人教师试讲记录（0 场，按用户口径本轮不开展）。

### T15 版权与出版合规专家（模拟）
- 审读范围：README、前言、LICENSE/NOTICE/LICENSES、CONTRIBUTING、CHANGELOG、errata、AI 披露、格式范围。
- 总体判断：PASS（模拟审稿口径；正式出版流程未启动）
- 三条主要优点：
  1. 三套许可在 LICENSE、NOTICE、LICENSES 与前言写清；作者/版权、AI 辅助生成披露与人工核验说明已进前言与 README。
  2. B59 补齐联系与格式政策：CONTRIBUTING 新增“联系作者”（不公开个人邮箱，统一走 `.github/ISSUE_TEMPLATE/errata.md` 与 PR）和“格式范围”；README 同步两条。
  3. CHANGELOG、CONTRIBUTING、errata 模板、V2.3.1_ERRATA E34–E42 与 git tag v2.3-B59 可追溯；HTML 抽章烟测已留档。
- Blocking：无。
- Major：无。
- Minor：正式出版仍需补 ISBN/CIP、三审三校与真人审稿流程（当前 Markdown 自出版范围不阻塞）；PDF/EPUB 版式检查留正式出版。
- 必须向作者提出的 3 个问题：① 正式出版时谁负责三审三校？② 图表版权是否全部为作者自制/可再分发？③ 引用文献的 bib 条目许可是否逐条核过？
- 需要补充的材料：正式出版前的出版流程清单；本轮自出版 Markdown 不需要。

### T16 元审稿人（教材主编，模拟）
- 审读范围：汇总 T1–T16 独立意见、round_02 24 条闭环复核（含 4 条新 minor）、矩阵与代码映射。
- 总体判断：PASS（模拟审稿口径；真实外部验证未做，正式出版前仍需真人三审三校）
- 三条主要优点：
  1. round_02 的 4 条 open minor 全部有关闭证据：TB-4-004 三条人工覆盖并写回 `mapping_source`；TB-5-003 70/70 逐条重跑 `outputs/vApp/code_book_runs.json`；TB-6-003 76/76 `READING_NOTES`、71/71 章内图注读法、76/76 图索引；TB-9-004 联系渠道 + HTML 烟测 + 格式范围。
  2. round_01/02 的 2 blocking / 13 major 复核未回退：`pytest` 391 passed、`lint_chapters` 6/6、`lint_specs` 13/13、`lint_frontier` 122/122、`audit_readings` 101/101、`audit_depth` PASS、`objective_matrix` 360/360、`code_book_map` 70/70。
  3. 模拟与真实证据严格分栏：1000 名合成读者、27/27 模拟第三方、2 位模拟冷读者均 `is_simulated=true`；真实外部状态 0/1000、0 家未变。
- Blocking：无。
- Major：无（TB-8-001 真实外部验证缺失按用户 2026-12-26 口径为 `wontfix`，已在书内明确边界）。
- Minor：无 open；round_02 残留的 4 条 minor 已关闭；仍有 2 条属于正式出版前动作（真人三审三校、PDF/EPUB 版式）不纳入当前 Markdown 交付门。
- 必须向作者提出的 3 个问题：① B60 是否只审 B59 变更与受影响章节？② 正式出版前是否计划真人试读/三审三校？③ 图注读法是否已纳入自动回归检查？
- 需要补充的材料：正式出版前的真人试读/三审三校记录（如启动）。

## 二、元审稿整合

- 去重后问题数：blocking 0 open / major 0 open（1 项 wontfix，见 TB-8-001）/ minor 0 open；round_02 的 4 条 minor 全部 verified，round_01/02 其余 19 条 verified。
- 主要分歧：
  - T5 因无真实外部读者给 CONDITIONAL；T16 认为在用户明确的“外部读者与第三方直接模拟”口径下，书内已诚实标注边界、不宣称真实证据，按范围变更记为 wontfix，不阻塞 Markdown 自学版交付；若进入正式出版，仍须真人三审三校与真人试读。
  - T12 对图索引未标章内图号给 minor 观察，但认为不构成 open issue（不影响读图与索引定位）；T13 同意。
  - T15 将 PDF/EPUB 与 ISBN/CIP 明确为正式出版前动作，按当前 Markdown 交付范围不记 open。
- 门决策：PASS（模拟审稿口径；非正式出版审稿结论）
- 决策理由：无未关闭 blocking / major（TB-8-001 为作者口径范围变更 wontfix）；objective_matrix 360/360 covered；code_book_map 70/70 ok 且逐条重跑通过；4 条 round_02 minor 全部 verified；无新 open issue。

| ID | 角色 | 严重度 | 本轮状态 | 位置 | 问题 | 关闭证据 / 复核方式 |
|---|---|---|---|---|---|---|
| TB-5-001 | T9（模拟） | blocking | verified | 1.4；llmbook/nn/rope.py | 1.4 旧文声称不存在的模块/符号 | 已改真实 API；符号扫描 0 残留；pytest 391 |
| TB-9-001 | T15（模拟） | blocking | verified | LICENSE；NOTICE；LICENSES | 缺许可与版权页 | 三套许可 + 前言；文件核对 |
| TB-0-001 | T3（模拟） | major | verified | docs/00_front_matter.md | 缺读者画像/前置/学时/路径/边界/对标 | 前言与 README；阶段 0 核对 |
| TB-2-001 | T3（模拟） | major | verified | docs/chapter_contracts.md | 无逐章契约与目标映射 | 67 章 360 条目标；objective 360/360 |
| TB-4-001 | T8（模拟） | major | verified | docs/appendices/D_exercise_answers.md | 274 行答案占位 | 解析器重建；619 题 0 占位 |
| TB-5-002 | T9（模拟） | major | verified | pyproject.toml；requirements-lock.txt | 依赖未锁 | 锁定 Python 3.12 与直接依赖；pytest 391 |
| TB-6-001 | T12（模拟） | major | verified | 67 章；plots/*.svg | 76 图未嵌入/无 alt/title | 71 条章内图 + 76/76 title/desc |
| TB-6-002 | T12（模拟） | major | verified | 1.4；2.8 | 2 个图路径不存在 | 改存在路径；全仓路径扫描 0 缺失 |
| TB-7-001 | T7（模拟） | major | verified | docs/PACKAGE_MAP.md | PACKAGE_MAP 停在旧版 | 脚本重建；122 JSON/76 SVG/24 tools |
| TB-7-002 | T7（模拟） | major | verified | docs/STYLEGUIDE.md | STYLEGUIDE 与 67 章冲突 | 重写为 B59 统一规范；lint 6/6 |
| TB-7-005 | T2（模拟） | major | verified | README；前言；ANCHOR_TRIAGE | 锚点口径含糊 | 口径逐句核对；lint_frontier 122/122 |
| TB-8-001 | T5（模拟） | major | wontfix | docs/00_front_matter.md；validation/simulated | 无真实冷读/第三方 | 用户明确模拟口径；不宣称真实证据；0/1000、0 家 |
| TB-8-002 | T14（模拟） | major | verified | docs/teacher_guide.md | 缺教师用书与试讲 | 1718 行教师用书 + 模拟试讲（is_simulated） |
| TB-9-002 | T15（模拟） | major | verified | CHANGELOG；CONTRIBUTING；errata；tag | 缺版本记录/反馈/标签 | CHANGELOG、反馈模板、git tag v2.3-B59 |
| TB-9-003 | T15（模拟） | major | verified | README；前言；LICENSE | 缺版权/联系/AI 披露 | 版权页、许可、AI 披露、联系政策 |
| TB-4-002 | T6（模拟） | minor | verified | 附录 D | 6 处 `\/` 范数损坏 | 改 `\Vert`/`\vert`；扫描 0 残留 |
| TB-4-003 | T8（模拟） | minor | verified | 67 章习题 | 体例不一、无用时 | 619 题统一编号+星级+用时 |
| TB-7-003 | T7（模拟） | minor | verified | README/SYMBOLS/附录 G | 版本水位混用 | 统一 v2.3-B59；grep 版本串 |
| TB-7-004 | T7（模拟） | minor | verified | 1.7；全书术语 | 术语变体 | 统一“投机解码”“KV cache”；扫描 0 冲突 |
| TB-3-001 | T1（模拟） | minor | verified | 1.4；ch04.json | 旧耗时 4.883 与 JSON 不符 | 改冻结记录 `4.532` 秒并注明以 JSON 为准 |
| TB-4-004 | T8（模拟） | minor | verified | chapter_contracts | 自动映射个别偏松（4.1-5、4.2-5、4.5-1） | 3 条人工覆盖写回，`mapping_source=manual_override`；360/360 |
| TB-5-003 | T9（模拟） | minor | verified | code_book_map | 未逐 Lab 重跑 | `code_book_runs.json`：70/70 rc=0，failed=0 |
| TB-6-003 | T12（模拟） | minor | verified | 章内图注；figures_index | 图注读法模板化 | 76/76 READING_NOTES；71/71 图注读法；76/76 索引读法 |
| TB-9-004 | T15（模拟） | minor | verified | README/CONTRIBUTING/format_smoke | 无邮箱；未做 PDF/EPUB | 联系渠道 + HTML 烟测 3/3；PDF/EPUB 留正式出版 |

## 三、分歧与未决问题

- **真实外部验证**：T5 认为无真人冷读/第三方独立复算，按正式出版标准给 CONDITIONAL；T16 按用户 2026-12-26 明确口径记为范围变更 `wontfix`，书内不宣称真实验证。**未决**：若进入正式出版/对外宣称“经读者验证”，必须先补真人三审三校与真实试读/第三方复算。
- **自动映射**：T8 认为 3 条人工覆盖已关闭点名问题，其余 357 条仍为自动初配；T3 同意并建议正式出版前做一轮抽核，不作为当前 open。
- **图索引编号**：T12 观察 `docs/figures_index.md` 未带章内图号，T13 认为索引以文件 stem 为主足够，不记 open。
- **真实外部读者/第三方模拟**：按用户口径，1000 名读者与 27 家第三方仍只作为模拟记录（`is_simulated=true`），不能写成真实证据。

## 四、对齐矩阵更新

见 `objective_matrix.csv`。360 条目标全部 `covered`，gap 数量：0；partial 0。360 条中 3 条为 B59 人工覆盖（4.1-5→第 3 题、4.2-5→第 3 题、4.5-1→第 5 题），其余为 bigram 自动初配 + 抽查，不等同于真实读者效果验证。

## 五、代码—书映射核验

见 `code_book_map.csv`。70/70 条 `ok`，每条 `verified_at` 记录 B59 逐条重跑 rc=0 与耗时；`outputs/vApp/code_book_runs.json`：total=70、passed=70、failed=0、verified_at=2026-12-26、Python 3.12.11。全局 `pytest` 391 passed；70/70 期望输出在真实仓存在。逐条重跑在临时副本执行，避免覆盖正文冻结 JSON（`tools/verify_code_book.py` 已说明）。

## 六、下一门

- 允许进入：Stage 9 发布维护（Markdown 自学版 / 内部评审稿）；正式出版前需补真人三审三校、真人试读、第三方复算与 PDF/EPUB 版式检查。
- 未关闭项：无 open；1 条 wontfix major（TB-8-001，按用户口径）。
- 下一轮需要的角色：T9（B60 变更若触代码）、T12（若改图/图注）、T15（如启动正式出版）。

## 附：本轮指标（可选）

| 指标 | 数值 |
|---|---|
| 目标覆盖率（objective 有闭环 / 总目标） | 360/360 = 100%（其中 3 条人工覆盖） |
| 示例可运行率（ok / 总示例） | 70/70 = 100%（B59 逐条重跑 rc=0；`code_book_runs.json`） |
| 冷读通过率 | 2/2 模拟读者（非真人；真实 0 名） |
| 习题覆盖率 | 619/619 有答案要点 |
| 图注读法覆盖 | 71/71 章内图注；76/76 图索引与 READING_NOTES |
| 本轮新增 open issue 数 | 0（round_02 4 条 minor 全部 verified；round_01/02 其余 19 条 verified） |
| 测试与门禁 | pytest 391 passed；lint_chapters 6/6；lint_specs 13/13；lint_frontier 122/122；audit_readings 101/101；audit_depth PASS |