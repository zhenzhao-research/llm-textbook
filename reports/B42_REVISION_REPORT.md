# B42 锚点探针扩样报告（+12 条 CPU 锚点探针 + 台账 34/134 + 正文读数门禁扩到 50 条/16 章）

> 日期：2026-12-25｜范围：从 B41 剩余 53 个 CPU 候选中再选 12 条补 CPU 机制探针、重建锚点/剩余分诊台账、把正文关键数字门禁从 31 条扩到 50 条（16 章）、测试与文档同步｜前置：B27–B41｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. B42 口径与改动总览

B42 直接执行 B41 十专家意见里排最前的两项：**从剩余 53 个唯一 CPU 候选中补 8–12 条探针**、**把 `readings_manifest.yaml` 从只覆盖复跑暴露过的 31 条扩到更多章节**。本轮不改任何章节正文、不重跑 68 章 Lab（B40 的 `repro_b40_fast/slow.json` 仍为全量复跑结果）。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 锚点扩样 | 新增 `labs/frontier/b42_anchor_probes.py`，从 B41 剩余 CPU 候选中选 12 条，各做 1 个 CPU 最小机制探针 | **12 条锚点、36/36 断言通过**、seed=42、总耗时 0.1222 秒；fresh-vs-fresh 除 `runtime_sec` 外完全一致（测试覆盖） |
| 锚点台账 v2 | `tools/build_anchor_levels.py` 合并 B37+B41+B42 三个探针源，输出 `llmbook.anchor_verification_levels.v2` | **34/134 已进 Lab**（32 条 `cpu_mechanism_probe` + 2 条 `analytic_probe_no_hardware`）+ 100 条 `literature_anchor_not_in_lab`；66 章有锚点 |
| 剩余分诊 | `frontier/ANCHOR_TRIAGE.md` 由 builder 重生成，只列仍未进 Lab 的 100 行（99 个唯一 bibkey） | `cpu_probe_candidate` **42 行 / 41 个唯一候选**、`needs_domain_data` 38、`needs_hardware_or_cluster` 15、`survey_or_position` 5；B41 的 111 条原始分诊 YAML 保留 |
| 正文读数门禁 | `frontier/readings_manifest.yaml` 新增 19 条读数，覆盖 2.4、2.7、2.8、3.2、3.3、8.2 六章 | 门禁从 31 条/10 章扩到 **50 条/16 章，50/50 通过**；旧值黑名单 18/18 通过 |
| 测试/文档 | 新增 `tests/test_b42_anchor_probes.py` 5 项；更新 B40/B41 计数断言；README/`OUTPUT_SCHEMA.md` 同步 B42 | `pytest` **312 passed**；JSON 103 个、SVG 76 个、测试文件 42 个；全部门禁通过 |

**未改动**：全部 67 章正文与字数、66 个既有章 Lab 的冻结 JSON/SVG、`papers/bibliography.bib`、`frontier/anchors.yaml`、B41 的 111 条原始分诊 YAML。B42 探针输出只写 `outputs/vApp/b42_anchor_probes.json`，不进入任何章节 Lab 冻结输出。

## 2. 12 条新增 CPU 锚点探针

文件：`labs/frontier/b42_anchor_probes.py`；运行：`python -m labs.frontier.b42_anchor_probes`；输出：`outputs/vApp/b42_anchor_probes.json`（`lab=b42_anchor_probes`，`seed=42`）。

| 章 | 锚点 ID | 探针验证的机制切面 | 断言数 | 耗时（秒） |
|---|---|---|---:|---:|
| 0.3 | `su2026adamwstability` | 1D 二次损失下，x=0 是固定点但有限学习率邻域不收敛，二周期振幅为 η/(2−ηλ) | 3 | 0.0012 |
| 1.1 | `magnusson2026count` | bigram 计数模型精确给出经验条件分布；加计数即可适配新域（0 梯度步）；表大小=唯一 n-gram 数 | 3 | 0.0000 |
| 2.3 | `wen2026dataschedules` | 2 维二次损失（曲率 1/16）上，数据顺序固定时高 LR 放在尖锐阶段会越过稳定界，协同调度才收敛 | 3 | 0.0001 |
| 3.1 | `jin2026silentdeath` | 硬 top-1 路由只更新被选专家会让 3 个专家静默死亡；短暂负载均衡可救回并保持高准确率 | 3 | 0.0222 |
| 4.3 | `wang2026unbiaseddpo` | 对称标签噪声 ε 把最优 logit 压向 0；(q−ε)/(1−2ε) 反演恢复真值，修正后真值处梯度为 0 | 3 | 0.0000 |
| 4.4 | `rad2026rlver` | 带噪可验证奖励 E[r]=(1−2ε)p+ε；ε=0.5 为排序分界；5 次多数投票降低等效噪声并拉大奖励差 | 3 | 0.0001 |
| 5.2 | `kumar2026specspec` | 两级嵌套投机的接受概率是 α1·α2；期望接受前缀为几何级数和，嵌套会降低每轮接受 token 数 | 3 | 0.0517 |
| 5.4 | `eldenk2026uniference` | 两阶段 FIFO 离散事件仿真：事件序可重复、makespan=11、stage2 忙碌 9s+空闲 2s 守恒 | 3 | 0.0000 |
| 6.5 | `he2026mcpaudit` | MCP 工具安全：静态作用域阻断越权调用，动态污点阻断“读秘密→外发”，无害外发放行 | 3 | 0.0000 |
| 7.3 | `su2025flowkl` | 1D 线性高斯流匹配路径：端点 KL 闭式、沿路径 dKL/dt 积分等于端点 KL（误差 <1e-9）、MC 对照 | 3 | 0.0374 |
| 8.1 | `lbath2026trace` | 精确 McNemar 符号检验：500 个零假设数据集误报率受 0.05 控制、20/0 真实污染被检出、对称且可复算 | 3 | 0.0089 |
| 9.3 | `barakat2026passk` | 概率质量从“单点强”分散到多提示可让 pass@1 从 0.30 降到 0.25、pass@4 从 0.508 升到 0.607 | 3 | 0.0003 |

- 总计 **12 条锚点、36/36 断言通过**；`runtime_sec=0.1222`，最大单探针耗时来自 5.2 嵌套投机模拟（0.0517 秒）。
- 同一新代码 fresh-vs-fresh 比较：除 `runtime_sec` 外完全一致（`test_b42_probe_lab_is_deterministic_excluding_runtime`）。
- 边界：全部为解析/toy 维度的机制切面，**不是论文全量实验复现**；每条探针的 `boundary` 字段逐条写明不能声称什么（例如 `su2026adamwstability` 只用符号归一化理想化、不含 Adam 一/二阶矩；`kumar2026specspec` 不含论文 draft 架构或端到端加速实测）。

## 3. 锚点台账与剩余分诊

产物：`outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`。`tools/build_anchor_levels.py` 现在强制：探针源必须存在、ID 不得重复、任何未进 Lab 的锚点必须在 `anchor_triage.yaml` 中有分类，否则 `SystemExit`。

| 等级 | B41 | B42 | 含义 |
|---|---:|---:|---|
| `cpu_mechanism_probe` | 20 | **32** | 已进 CPU Lab 的机制探针（B37 14 + B41 8 + B42 12 中的 32 条） |
| `analytic_probe_no_hardware` | 2 | **2** | 3.6 的解析探针，不计硬件证据 |
| `literature_anchor_not_in_lab` | 112 | **100** | 仍为论文地图/正文锚点，但全部有分诊类别与下一步 |
| 合计 | 134 | **134** | 66 章有锚点 |

剩余 100 行（99 个唯一 bibkey）的分诊统计：

| 类别 | B41 | B42 剩余 | 说明 |
|---|---:|---:|---|
| `cpu_probe_candidate` | 54 行 / 53 唯一 | **42 行 / 41 唯一** | B42 兑现 12 条；其余仍只是“可做”，未实现 |
| `needs_domain_data` | 38 | 38 | 需要真实语料/公开基准/预训练模型/人工评分；未硬造 |
| `needs_hardware_or_cluster` | 15 | 15 | 按用户 B39 口径不计入指标，不包装成硬件实测 |
| `survey_or_position` | 5 | 5 | 综述/立场/报告，保留为论文地图观察项 |
| 合计 | 112 行 / 111 唯一 | **100 行 / 99 唯一** | — |

- B41 的 `frontier/anchor_triage.yaml` 保留原始 111 个唯一 bibkey 的分类记录；builder 生成 `ANCHOR_TRIAGE.md` 时只列仍未进 Lab 的 100 行，避免把已实现探针的条目继续混在“待分诊”表里。
- 边界：分诊是作者按论文标题/摘要与方法类型做的单人归类，不是论文质量评价，也没有第二人复核。

## 4. 正文读数门禁扩到 50 条/16 章

文件：`frontier/readings_manifest.yaml`、`tools/audit_readings.py`；输出：`outputs/vApp/audit_readings.json`。

- **新增 19 条读数**：2.4（CLM/MLM/FIM loss 3 条）、2.7（alpha/beta/RMSE 3 条）、2.8（RoPE 相对内积因子 2 条 + 首条训练 loss 1 条）、3.2（KV 字节/压缩比/cosine/最大误差 4 条）、3.3（IO 约简比/最大误差 2 条）、8.2（Wilson 上界/bootstrap 配对差/mcnemar 统计量与 p 值 4 条）。
- **当前读数 50/50 通过**，覆盖 16 个章节文件；**旧值黑名单 18/18 通过**。
- 门禁的诚实边界仍写在 JSON `note` 中：**只验证 manifest 覆盖的 50 条读数与 18 条黑名单**；新增章节/读数需要补 manifest，不是对全部正文数字的自动证明。
- 测试：`test_b41_readings_audit_recomputes_and_passes` 已更新为 50/50；`test_b42_readings_manifest_expanded_to_50` 断言 50 条、16 个文件、18 条旧值。

## 5. 测试、门禁与文档同步

| 门禁 | 结果 |
|---|---|
| `python -m pytest -q` | **312 passed**，2 warnings（42 个测试文件；B42 新增 5 项） |
| `python -m labs.frontier.b42_anchor_probes` | 12 锚点、36/36 断言、`runtime_sec=0.1222` |
| `python tools/build_anchor_levels.py` | total=134，probed=34，levels=32/2/100；triage=42/38/15/5（100 行，99 唯一） |
| `python tools/audit_readings.py` | `readings=50/50 stale=18/18 all_ok=True`（16 章） |
| `python tools/audit_depth.py` | 67/67 篇 ≥8,000，below=0（B42 未改正文；2.5=8,800、3.6=8,649、3.5=8,990、4.7=8,016） |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、619 题、134 锚点、133 作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 8/8 |
| 交付物计数 | `outputs/` **103** 个 JSON、`plots/` **76** 个 SVG、`tests/` **42** 个测试文件、pytest 收集 **312** 项 |

README 已从 B41 口径更新为 B42：标题改为“B42 锚点探针扩样”，代码行加入 `b42_anchor_probes.py`，证据行改为 34/134 已进 Lab（32 CPU 机制 + 2 解析）+ 100 条文献锚点（42 行/41 个唯一 CPU 候选），读数门禁改为 50 条/16 章，计数改为 103 JSON / 42 测试文件 / 312 项；`docs/OUTPUT_SCHEMA.md` 增第 13 节登记 B42 探针，并把 B41 读数门禁条目更新为 50 条/16 章。

## 6. 第十八轮十专家复评摘要（模拟评审，不是真实同行评审）

| 专家视角 | B41 | B42 | 主要变化 |
|---|---:|---:|---|
| 课程设计与教材结构 | 9.27 | 9.30 | 更多前沿锚点有可运行 Lab，剩余候选池更清晰；课程结构未改 |
| LLM 预训练与优化 | 8.92 | 9.02 | 0.3/1.1/2.3 新探针；2.4/2.7/2.8 读数纳入自动门禁；仍小模型单 seed |
| 数据工程 | 9.12 | 9.15 | 2.4/2.7/2.8 读数纳入门禁；本轮未新增数据抽检或第二公开集 |
| 推理与解码 | 8.98 | 9.10 | 3.1 MoE 静默死亡、5.2 嵌套投机、5.4 DES 新探针；仍是 toy 维度、无真实 kernel |
| 系统与架构 | 9.12 | 9.30 | 34/134 已进 Lab，剩余 CPU 候选 41 个唯一；系统类探针仍为解析/玩具 |
| 评测与可复现 | 9.62 | 9.72 | 50/50 读数 + 18/18 旧值门禁，B42 探针确定性测试，312 项通过；仍同机同执行者 |
| 教材编辑 | 9.32 | 9.45 | 读数门禁覆盖 16 章 50 条，防漂移面扩大；3.5/4.7 仍贴近字数边界 |
| 学术前沿与证据 | 9.38 | 9.58 | +12 条 CPU 探针、36/36 断言；剩余 100 条全部有分诊；41 个唯一 CPU 候选待实现 |
| 习题与认知负荷 | 9.15 | 9.15 | 本轮未动附录 I；仍无外部试做标定 |
| 形式与一致性 | 9.42 | 9.52 | 103 JSON / 42 测试文件 / 312 项、README/OUTPUT_SCHEMA 同步；`repro_b39.json` 已标历史 |
| **均分** | **9.23** | **9.33** | **未达 9.9；不凑分、不宣称达标** |

**十专家模拟均分 9.33/10**（B41 为 9.23，提升约 0.10）。**仍远未达到 9.9，不得对外宣称 9.9**。

主要剩余差距：
1. **100/134 条锚点仍未进 Lab**；其中 41 个唯一 CPU 候选只是分诊为“可做”，尚未实现探针；34 条已进 Lab 也全是 CPU toy/解析切面，不是论文全量复现。
2. **同机同执行者**：B40 的 68 章 ×2 复跑与 B41/B42 探针都在同一台云主机完成；5.1/3.6 标定字段与墙钟/RSS 字段被投影或忽略，不能替代第三方/异构环境或真实硬件。
3. **正文数字门禁只覆盖 50 条读数/16 章和 18 条旧值**，不是全库数字自动证明；新增章节仍需补 manifest。
4. **38 条需领域数据的锚点未做**；WikiText 抽检仍是正则启发式，不是人工审读或法务合规审核；仍只有 WikiText-2 一个公开集。
5. **附录 I 难度/用时是作者自评**，没有外部读者试做；2.5=8,800、3.5=8,990、4.7=8,016 仍在字数边界附近。
6. **模拟评审不是真实同行评审**；9.9 目标在当前“CPU-only、无真实业务数据、单人执行”的证据层不可达。

## 7. 下一步建议

1. **继续消化 41 个唯一 CPU 候选**：下一轮再选 10–15 个机制最清楚、与已有 Lab 不重复的候选补探针；仍坚持“单机制、显式假设、边界声明”，不为把 34 变成 50 硬造。
2. **领域数据类 38 条**：只挑 2–3 条能用许可清楚的公开小数据集验证的（如评测/校准/检索类），先写数据卡与协议再决定是否引入；其余保持文献锚点。
3. **硬件/集群类 15 条**：按用户 B39 口径不再计入指标，不补假实测；在台账中保留边界说明。
4. **读数门禁继续扩面**：优先覆盖剩余有正文冻结读数的章节；每次重冻 JSON 后先跑 `audit_readings.py`。
5. **附录 I 外部试做**：若用户能提供 3–5 名读者试做 4–6 道综合题，再回填真实用时/错误点；未做前保持“作者自评”。
6. 目标 9.9 保持不变；每轮按现有证据重新打分，不凑分。
