# B43 锚点探针续扩与读数扩面报告（+12 条 CPU 锚点探针 + 台账 47 行/46 唯一 + 剩余 CPU 优先级表 + 读数门禁 65 条/31 章）

> 日期：2026-12-25｜范围：从 B42 剩余 41 个唯一 CPU 候选中再选 12 条补 CPU 机制探针、重建锚点/剩余分诊台账、生成按章优先级表、把正文关键数字门禁从 50 条/16 章扩到 65 条/31 章、测试与文档同步｜前置：B27–B42｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. B43 口径与改动总览

B43 直接延续 B42 十专家意见：**继续消化剩余 CPU 候选（再补 10–15 条探针）**、**继续扩 `readings_manifest.yaml`**、**补剩余 CPU 候选的按章优先级表**。本轮不改任何章节正文、不重跑 68 章 Lab（B40 的 `repro_b40_fast/slow.json` 仍为全量复跑结果），也不引入新的公开数据集。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 锚点续扩 | 新增 `labs/frontier/b43_anchor_probes.py`，从 B42 剩余 41 个唯一 CPU 候选中再选 12 条，各做 1 个 CPU 最小机制探针 | **12 条锚点、36/36 断言通过**、seed=43、总耗时 0.0632 秒；fresh-vs-fresh 除 `runtime_sec` 外完全一致（测试覆盖） |
| 锚点台账 v2 | `tools/build_anchor_levels.py` 合并 B37+B41+B42+B43 四个探针源，新增 `n_probed_unique`/`n_probes` 区分行数与唯一 ID | **47 行/46 个唯一锚点已进 Lab**（45 行 `cpu_mechanism_probe` + 2 行 `analytic_probe_no_hardware`；`velasco2026ttcgame` 在 4.5/9.5 复用两行）+ 87 条 `literature_anchor_not_in_lab` |
| 剩余分诊 | `frontier/ANCHOR_TRIAGE.md` 由 builder 重生成，只列仍未进 Lab 的 87 行（87 个唯一 bibkey） | `cpu_probe_candidate` **29 行/29 个唯一候选**、`needs_domain_data` 38、`needs_hardware_or_cluster` 15、`survey_or_position` 5；B41 的 111 条原始分诊 YAML 保留 |
| 按章优先级 | 新增 `tools/build_anchor_priority.py` → `outputs/vApp/anchor_priority.json`、`frontier/ANCHOR_PRIORITY.md` | 剩余 29 行/23 章：**P0 15、P1 13、P2 1**（`zhou2026servingoptim` 服务/立场类例外）；规则机械化、可重算 |
| 正文读数门禁 | `frontier/readings_manifest.yaml` 新增 15 条读数，覆盖 0.2/0.4/1.1/1.5/2.1/2.2/3.1/4.2/4.5/4.6/5.2/6.1/7.1/8.3/9.1 十五章 | 门禁从 50 条/16 章扩到 **65 条/31 章，65/65 通过**；旧值黑名单 18/18 通过 |
| 测试/文档 | 新增 `tests/test_b43_anchor_probes.py` 5 项；更新 B40/B41/B42 计数断言；README/`OUTPUT_SCHEMA.md` 同步 B43 | `pytest` **317 passed**；JSON 105 个、SVG 76 个、测试文件 43 个；全部门禁通过 |

**未改动**：全部 67 章正文与字数、68 个章 Lab 的冻结 JSON/SVG、`papers/bibliography.bib`、`frontier/anchors.yaml`、B41 的 111 条原始分诊 YAML。B43 探针输出只写 `outputs/vApp/b43_anchor_probes.json` 与 `anchor_priority.json`，不进入任何章节 Lab 冻结输出。

## 2. 12 条新增 CPU 锚点探针

文件：`labs/frontier/b43_anchor_probes.py`；运行：`python -m labs.frontier.b43_anchor_probes`；输出：`outputs/vApp/b43_anchor_probes.json`（`lab=b43_anchor_probes`，`seed=43`）。

| 章 | 锚点 ID | 探针验证的机制切面 | 关键读数 | 断言数 | 耗时（秒） |
|---|---|---|---|---:|---:|
| 0.6 | `mahapatra2026gradient` | L=64 层全存激活 vs 段长 √L=8 的 checkpoint 峰值/重算账本 | 全存 64 个激活，checkpoint 峰值 16，降 4×；层计算 128→192（1.5×） | 3 | 0.0000 |
| 1.1 | `das2026tree` | 3 context 的层级 n-gram 树计数守恒与阶数收益 | order-1 对二阶真值 KL=0.4260，order-2 KL=0（误差 0） | 3 | 0.0002 |
| 1.3 | `kubicek2026lsa` | 4 个正交潜变量块路由的稀疏注意力 | 捕获 98.97% dense 注意力质量；输出 cosine=0.99998；注意力条目 256→64 | 3 | 0.0292 |
| 1.7 | `zenn2026likely` | 序列原始 NLL vs 长度归一化 NLL 对正确率排序的影响 | 4 长正确/4 短错误：原始排序正确率 0.0，长度归一化后 1.0 | 3 | 0.0184 |
| 3.4 | `zhao2026calibrationforward` | 校准 batch 顺序改变 EMA 尺度，进而改变 INT8 权重量化 | A→B 尺度 1.875 vs B→A 1.125（差 0.75）；量化权重最大差 0.0709 | 3 | 0.0001 |
| 4.2 | `viswanathan2026discretizing` | 2000 个奖励分均匀分箱的 MSE 与同箱分辨率损失 | MSE 6.869→0.000946（2→64 箱）；同箱率 0.485→0.0294 | 3 | 0.0019 |
| 4.2 | `jin2026drto` | 3-token KL 球内最坏期望奖励的 Gibbs 对偶 | 名义 0.4；ρ=0.05/0.2/0.5 最坏值 0.2015/0.0066/-0.2029；原始=对偶、KL 约束取等 | 3 | 0.0039 |
| 4.5 | `velasco2026ttcgame` | 2×2 零和 test-time compute 矩阵博弈混合均衡 | [[3,0],[0,1]] 无纯鞍点；p=q=0.25；均衡值 0.75 | 3 | 0.0000 |
| 4.7 | `zhang2026hybridlora` | `W0 + α·BA + β·ΔW_full` 的秩与端点插值 | β=0 更新秩 2；α=0 秩 16；α=β=0.5 与端点平均误差 5.55e-17 | 3 | 0.0008 |
| 4.8 | `ba2026synthselect` | 8 目标/10 候选/预算 3 的集合覆盖贪心 | 贪心覆盖 8 = 最优 8；随机平均 5.585；覆盖 ≥ (1−1/e)·opt=5.057 | 3 | 0.0016 |
| 8.3 | `sargent2026pprank` | N=2000 合成差异、top-200 自适应人审的 PPI 估计 | 朴素人审偏差 1.592，PPI 偏差 0.368；bootstrap SE 0.0396→0.0306 | 3 | 0.0029 |
| 9.1 | `cortes2026deferral` | 先验 0.8/0.2 两组 LLR 分数的 deferral 阈值 | 全局风险 0.1367，分组规则 0.0897（降 0.0470）；两组 defer 区间中点 -1.386/+1.386 | 3 | 0.0037 |

- 总计 **12 条锚点、36/36 断言通过**；`runtime_sec=0.0632`，最大单探针耗时来自 1.3 潜变量块注意力（0.0292 秒）。
- 同一新代码 fresh-vs-fresh 比较：除 `runtime_sec` 外完全一致（`test_b43_probe_lab_is_deterministic_excluding_runtime`）。
- 边界：全部为解析/toy 维度的机制切面，**不是论文全量实验复现**；每条探针的 `boundary` 字段逐条写明不能声称什么（例如 0.6 只按激活张量个数和层前向/反向次数核算，不含真实显存字节；4.5 只是 2×2 玩具博弈；8.3 是合成高斯差异+合成人审，不是真实 LLM 排序或在线反馈协议）。

## 3. 锚点台账与剩余分诊

产物：`outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`。`tools/build_anchor_levels.py` 强制：探针源必须存在、ID 不得重复、任何未进 Lab 的锚点必须在 `anchor_triage.yaml` 中有分类，否则 `SystemExit`。

| 等级 | B41 | B42 | B43 | 含义 |
|---|---:|---:|---:|---|
| `cpu_mechanism_probe` | 20 | 32 | **45 行** | 已进 CPU Lab 的机制探针（B37 14 + B41 8 + B42 12 + B43 12，按行计） |
| `analytic_probe_no_hardware` | 2 | 2 | **2 行** | 3.6 的解析探针，不计硬件证据 |
| `literature_anchor_not_in_lab` | 112 | 100 | **87 行** | 仍为论文地图/正文锚点，但全部有分诊类别与下一步 |
| 合计 | 134 | 134 | **134 行** | 唯一已进 Lab 锚点 B41 22 → B42 34 → **B43 46**；B43 行数 47（`velasco2026ttcgame` 跨 4.5/9.5 复用两行） |

剩余 87 行（87 个唯一 bibkey）的分诊统计：

| 类别 | B41 | B42 剩余 | B43 剩余 | 说明 |
|---|---:|---:|---:|---|
| `cpu_probe_candidate` | 54 行 / 53 唯一 | 42 行 / 41 唯一 | **29 行 / 29 唯一** | B43 兑现 12 个唯一（`velasco2026ttcgame` 同时消掉 4.5/9.5 两行）；其余仍只是“可做”，未实现 |
| `needs_domain_data` | 38 | 38 | 38 | 需要真实语料/公开基准/预训练模型/人工评分；本轮未硬造 |
| `needs_hardware_or_cluster` | 15 | 15 | 15 | 按用户 B39 口径不计入指标，不包装成硬件实测 |
| `survey_or_position` | 5 | 5 | 5 | 综述/立场/报告，保留为论文地图观察项 |
| 合计 | 112 行 / 111 唯一 | 100 行 / 99 唯一 | **87 行 / 87 唯一** | — |

- B41 的 `frontier/anchor_triage.yaml` 保留原始 111 个唯一 bibkey 的分类记录；builder 生成 `ANCHOR_TRIAGE.md` 时只列仍未进 Lab 的 87 行，避免把已实现探针继续混在“待分诊”表里。
- 边界：分诊是作者按论文标题/摘要与方法类型做的单人归类，不是论文质量评价，也没有第二人复核。

## 4. 剩余 CPU 候选按章优先级表

文件：`tools/build_anchor_priority.py`；输出：`outputs/vApp/anchor_priority.json`（schema `llmbook.anchor_priority.v1`）、`frontier/ANCHOR_PRIORITY.md`。

| 优先级 | 规则 | 条数 | 章节示例 |
|---|---|---:|---|
| P0 | 该章尚无任何锚点进 Lab（整章空白） | **15** | 0.2、0.4、0.5、1.5、1.6、4.6、6.6、8.6、9.4 共 9 章；其中前六章各 2 条 |
| P1 | 该章已有 1 条锚点进 Lab、剩 1 条 CPU 候选 | **13** | 0.3、0.6、1.2、1.4、2.2、4.3、4.4、4.5、4.7、4.8、6.5、7.3、8.2 |
| P2 | 服务/立场类候选先复核是否保留 | **1** | 5.3 `zhou2026servingoptim` |
| 合计 | — | **29 行 / 23 章** | — |

- 优先级只由“该章当前已进 Lab 锚点数”和少量服务/立场类例外机械推导，不表示论文质量或重要性；完整逐条表见 `frontier/ANCHOR_PRIORITY.md`。
- P0 的 15 行集中在 0.x/1.x 基础章与 4.6/6.6/8.6/9.4 等整章空白，可作为下一轮（B44）优先清单。

## 5. 正文读数门禁扩到 65 条/31 章

文件：`frontier/readings_manifest.yaml`（`revision: B43`）；输出：`outputs/vApp/audit_readings.json`。

- **新增 15 条读数**：0.2 KL(p‖q)=0.4120、0.4 参数量 1060372、1.1 训练字符 9798、1.5 实际参数 1177728、2.1 token 总数 124454、2.2 去重后 1320、3.1 路由熵 0.956、4.2 RM train loss 0.3939、4.5 单样本基线 0.40、4.6 reward hacking true gain −0.3125、5.2 TV 距离 0.0112、6.1 压缩比 0.3279、7.1 正样本均值 0.7099、8.3 kappa 0.8476、9.1 base rate 0.0475。
- **当前读数 65/65 通过**，覆盖 31 个章节文件；**旧值黑名单 18/18 通过**。
- 门禁的诚实边界仍写在 JSON `note` 中：**只验证 manifest 覆盖的 65 条读数与 18 条黑名单**；新增章节/读数需要补 manifest，不是对全部正文数字的自动证明。
- 测试：B41 的读数测试更新为 65/65；B42 的读数测试更新为 65 条/31 文件；`test_b43_readings_manifest_expanded_to_65` 断言 65/65、31 文件、18/18、`revision: B43`。

## 6. 测试、门禁与文档同步

| 门禁 | 结果 |
|---|---|
| `python -m pytest -q` | **317 passed**，2 warnings（43 个测试文件；B43 新增 5 项） |
| `python -m labs.frontier.b43_anchor_probes` | 12 锚点、36/36 断言、`runtime_sec=0.0632` |
| `python tools/build_anchor_levels.py` | total=134，probed_rows=47，probed_unique=46，probes=46，levels=45/2/87；triage=29/38/15/5（87 行，87 唯一） |
| `python tools/build_anchor_priority.py` | chapters=23，candidates=29，P0 15/P1 13/P2 1 |
| `python tools/audit_readings.py` | `readings=65/65 stale=18/18 all_ok=True`（31 章） |
| `python tools/audit_depth.py` | 67/67 篇 ≥8,000，below=0（B43 未改正文；2.5=8,800、3.6=8,649、3.5=8,990、4.7=8,016） |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| 交付物计数 | `outputs/` **105** 个 JSON、`plots/` **76** 个 SVG、`tests/` **43** 个测试文件、pytest 收集 **317** 项 |

README 已从 B42 口径更新为 B43：标题改为“B43 锚点探针续扩与读数扩面”，代码行加入 `b43_anchor_probes.py` 与 `build_anchor_priority.py`，证据行改为 47 行/46 唯一已进 Lab + 87 条文献锚点（29 行/29 个唯一 CPU 候选），读数门禁改为 65 条/31 章，计数改为 105 JSON / 43 测试文件 / 317 项；`docs/OUTPUT_SCHEMA.md` 增第 14 节登记 B43 探针、优先级表与读数扩面。

## 7. 第十九轮十专家复评摘要（模拟评审，不是真实同行评审）

| 专家视角 | B42 | B43 | 主要变化 |
|---|---:|---:|---|
| 课程设计与教材结构 | 9.30 | 9.38 | 新增按章 P0/P1/P2 优先级表，剩余候选可排期；课程大纲未改 |
| LLM 预训练与优化 | 9.02 | 9.12 | 0.6/1.1/1.3/1.7 新探针；仍是 toy、单 seed |
| 数据工程 | 9.15 | 9.20 | 2.1/2.2 读数纳入门禁；本轮未新增数据抽检或第二公开集 |
| 推理与解码 | 9.10 | 9.15 | 3.4 校准顺序、4.5 TTC 博弈、4.7 Hybrid-LoRA 新探针；无新 5.x |
| 系统与架构 | 9.30 | 9.38 | 0.6 checkpoint 账本、优先级表；29 个 CPU 候选待做 |
| 评测与可复现 | 9.72 | 9.78 | 65/65 + 18/18、317 项通过、B43 探针确定性；未重跑 68 章 Lab |
| 教材编辑 | 9.45 | 9.52 | 读数门禁覆盖 31 章 65 条；3.5/4.7 仍贴近边界 |
| 学术前沿与证据 | 9.58 | 9.68 | +12 条 CPU 探针/36 断言，47 行/46 唯一已进 Lab；87 条未进 Lab |
| 习题与认知负荷 | 9.15 | 9.15 | 本轮未动附录 I；仍无外部试做标定 |
| 形式与一致性 | 9.52 | 9.58 | 105 JSON / 43 测试文件 / 317 项、README/OUTPUT_SCHEMA 同步 |
| **均分** | **9.33** | **9.39** | **未达 9.9；不凑分、不宣称达标** |

**十专家模拟均分 9.39/10**（B42 为 9.33，提升约 0.06）。**仍远未达到 9.9，不得对外宣称 9.9**。

主要剩余差距：
1. **87/134 条锚点仍未进 Lab**；其中 29 个唯一 CPU 候选只是分诊为“可做”，尚未实现探针；46 个已进 Lab 锚点也全是 CPU toy/解析切面，不是论文全量复现。
2. **同机同执行者**：B40 的 68 章 ×2 复跑与 B41/B42/B43 探针都在同一台云主机完成；B43 未重跑 68 章 Lab；5.1/3.6 标定字段与墙钟/RSS 字段被投影或忽略，不能替代第三方/异构环境或真实硬件。
3. **正文数字门禁只覆盖 65 条读数/31 章和 18 条旧值**，不是全库数字自动证明；新增章节仍需补 manifest。
4. **38 条需领域数据的锚点未做**；WikiText 抽检仍是正则启发式，不是人工审读或法务合规审核；仍只有 WikiText-2 一个公开集。
5. **附录 I 难度/用时是作者自评**，没有外部读者试做；2.5=8,800、3.5=8,990、4.7=8,016 仍在字数边界附近。
6. **模拟评审不是真实同行评审**；9.9 目标在当前“CPU-only、无真实业务数据、单人执行”的证据层不可达。

## 8. 下一步建议

1. **优先消化 P0 的 15 行 CPU 候选**：从 0.2/0.4/0.5/1.5/1.6 等整章空白里选 10–15 条机制最清楚的补探针；仍坚持“单机制、显式假设、边界声明”，不为把 46 变成更多硬造。
2. **领域数据类 38 条**：只挑 2–3 条能用许可清楚的公开小数据集验证的（如评测/校准/检索类），先写数据卡与协议再决定是否引入；其余保持文献锚点。本轮未做，不伪装已做。
3. **硬件/集群类 15 条**：按用户 B39 口径不再计入指标，不补假实测；在台账中保留边界说明。
4. **读数门禁继续扩面**：优先覆盖剩余有正文冻结读数的章节；每次重冻 JSON 后先跑 `audit_readings.py`。
5. **附录 I 外部试做**：若用户能提供 3–5 名读者试做 4–6 道综合题，再回填真实用时/错误点；未做前保持“作者自评”。
6. 目标 9.9 保持不变；每轮按现有证据重新打分，不凑分。
