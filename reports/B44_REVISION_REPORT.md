# B44 锚点探针续扩与读数再扩面报告（+14 条 P0 CPU 锚点探针 + 台账 61 行/60 唯一 + 剩余 73 条分诊 + 读数门禁 83 条/49 章）

> 日期：2026-12-25｜范围：把 B43 剩余 P0 的 15 个 CPU 候选中的 14 条补成 CPU 最小机制探针（保留 1 条 AMP 候选）、重建锚点/剩余分诊台账、重算剩余 CPU 优先级、把正文关键数字门禁从 65 条/31 章扩到 83 条/49 章、测试与文档同步｜前置：B27–B43｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. B44 口径与改动总览

B44 直接执行 B43 十专家意见中排在最前的两件事：**消化剩余 P0 CPU 候选**、**继续扩 `readings_manifest.yaml`**。本轮不改任何章节正文、不重跑 68 章 Lab、不引入新的公开数据集、不动附录 I。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| P0 锚点续扩 | 新增 `labs/frontier/b44_anchor_probes.py`，从 B43 剩余 P0 的 15 个 CPU 候选中选 14 条，各做 1 个 CPU 最小机制探针 | **14 条锚点、42/42 断言通过**、seed=44、总耗时 0.1294 秒；fresh-vs-fresh 除 `runtime_sec` 外完全一致（测试覆盖） |
| 锚点台账 v2 | `tools/build_anchor_levels.py` 合并 B37+B41+B42+B43+B44 五个探针源 | **61 行/60 个唯一锚点已进 Lab**（59 行 `cpu_mechanism_probe` + 2 行 `analytic_probe_no_hardware`；`velasco2026ttcgame` 在 4.5/9.5 复用两行）+ 73 条 `literature_anchor_not_in_lab` |
| 剩余分诊 | `frontier/ANCHOR_TRIAGE.md` 由 builder 重生成，只列仍未进 Lab 的 73 行（73 个唯一 bibkey） | `cpu_probe_candidate` **15 行/15 个唯一候选**、`needs_domain_data` 38、`needs_hardware_or_cluster` 15、`survey_or_position` 5；B41 的 111 条原始分诊 YAML 保留 |
| 按章优先级 | `tools/build_anchor_priority.py` 重算 → `outputs/vApp/anchor_priority.json`、`frontier/ANCHOR_PRIORITY.md` | 剩余 15 行/15 章：**P0 0、P1 14、P2 1**（`zhou2026servingoptim` 服务/立场类例外）；`lovig2026decoupled` 因 0.5 章已有 `kim2026iam` 进 Lab 而转为 P1 |
| 正文读数门禁 | `frontier/readings_manifest.yaml` 新增 18 条读数，覆盖 0.1/0.3/0.5/0.6/1.2/1.3/1.4/1.6/1.7/2.3/3.6/4.3/4.8/5.1/6.3/7.2/8.1/8.5 十八章 | 门禁从 65 条/31 章扩到 **83 条/49 章，83/83 通过**；旧值黑名单 18/18 通过 |
| 测试/文档 | 新增 `tests/test_b44_anchor_probes.py` 5 项；更新 B40/B41/B42/B43 计数断言；README/`OUTPUT_SCHEMA.md` 同步 B44 | `pytest` **322 passed**；JSON 106 个、SVG 76 个、测试文件 44 个；全部门禁通过 |

**未改动**：全部 67 章正文与字数、68 个章 Lab 的冻结 JSON/SVG、`papers/bibliography.bib`、`frontier/anchors.yaml`、B41 的 111 条原始分诊 YAML。B44 探针输出只写 `outputs/vApp/b44_anchor_probes.json` 与重算的台账/优先级/读数 JSON。

## 2. 14 条新增 CPU 锚点探针

文件：`labs/frontier/b44_anchor_probes.py`；运行：`python -m labs.frontier.b44_anchor_probes`；输出：`outputs/vApp/b44_anchor_probes.json`（`lab=b44_anchor_probes`，`seed=44`）。

| 章 | 锚点 ID | 探针验证的机制切面 | 关键读数 | 断言数 | 耗时（秒） |
|---|---|---|---|---:|---:|
| 0.2 | `phan2026klbounds` | 3 类分布的自归一化 KL 估计：q 加权全枚举、q=p、权重缩放与 MC 偏差 | q 加权全枚举 0.218012 精确等于真值；q=p 为 0；权重 ×2.5 按 ln2.5=0.9163 平移；n=300×500 次均值 0.21709，偏差 −0.00092 | 3 | 0.0425 |
| 0.2 | `shinnick2026beyondppl` | 同 unigram PPL、不同 bigram 结构对下游 next-token 准确率的影响 | 两个语料 unigram PPL 均=4；结构化 bigram PPL=1、随机=4；下游准确率 1.0 vs 0.25 | 3 | 0.0000 |
| 0.4 | `zhang2026precisionlaws` | 32 维权重 p-bit 均匀量化的测试 MSE 随精度 2^{-2p} 缩放 | p=3/5/7/9/11/14/16：MSE 0.1513→1.62e−9；log 误差斜率 −1.401，接近 −2ln2=−1.386 | 3 | 0.0062 |
| 0.4 | `tang2025quantconv` | 1D 二次损失上量化梯度下降的误差平台 | bits=4/8/12/16 末态 |x|=0.0125/7.81e−4/4.88e−5/3.05e−6；每 4 bit 比值 16.0；loss(16)=9.31e−12 | 3 | 0.0001 |
| 0.5 | `kim2026iam` | 无标签一致性惩罚压虚假特征权重、提升 OOD | ERM OOD acc 0.614、w2=21.016；IAM OOD acc 0.734、w2=0.633；但训练 acc 0.994→0.766 | 3 | 0.0550 |
| 1.5 | `kanavalau2026tapernorm` | Pre-Norm 残差范数：vanilla 指数增长 vs taper 门控 vs scale anchoring | 32 层末/初范数比：vanilla 1009.74、taper 8.549、anchored 1.000 | 3 | 0.0005 |
| 1.5 | `trochelmann2026kitenorm` | Post-LN 方差递推：无正则爆炸 vs 方差正则稳定 | 32 层末方差：vanilla 74.163、regularized 1.000；初值 1.2 扰动时 81.680 vs 1.000003 | 3 | 0.0000 |
| 1.6 | `joseph2026minigpt` | tiny numpy GPT 结构审计：因果 mask、前缀不变性、参数计数 | 上三角注意力最大值 0；改未来 token 对前缀 logits 最大差 0；实际参数 7712=公式 7712 | 3 | 0.0012 |
| 1.6 | `teke2026ufakzeka` | 同 BPB 下不同 bytes/token 的 raw PPL 不可直接比较 | BPB=1.0：1 byte/token → NLL 0.693、PPL 2；2 bytes/token → NLL 1.386、PPL 4；token 数 2000 vs 1000 | 3 | 0.0000 |
| 4.6 | `roth2026hackenv` | 弱/强 verifier 对“绕过流程直接报答案”的区分 | 捷径策略弱奖励 1.0、强奖励 0.0；正当策略两者均 1.0；弱奖励 gap=0 | 3 | 0.0000 |
| 4.6 | `khalifa2026countdown` | Countdown 弱/强 verifier 对“直接报 target”的区分 | 12 个实例：弱 verifier hack=1.0、强 verifier hack=0.0；合法表达式弱/强均 1.0 | 3 | 0.0003 |
| 6.6 | `bellibatlu2026audit` | 工具环境可执行契约：前后置条件、状态覆盖、契约变异 | 6 条转移=4 合法+2 非法，验证器 4 接受/2 拒绝；3/3 状态可达；删 use 前置后接受非法 A→use→C，变异被检出 | 3 | 0.0000 |
| 8.6 | `gaucher2026robustmia` | 多次增强取最大分数的 MIA 在 1% FPR 下的 TPR | 标准 TPR 0.1483、robust TPR 0.2933（+0.145），两者 FPR 均 0.01；600 成员/600 非成员、K=5 | 3 | 0.0231 |
| 9.4 | `xu2025patternaware` | 3 工具×4 调用模式：when-only vs pattern-aware | 12 个任务：when-only 准确率 0.25；pattern-aware 1.0；增益 0.75 | 3 | 0.0000 |

- 总计 **14 条锚点、42/42 断言通过**；`runtime_sec=0.1294`，最大单探针耗时来自 0.5 IAM 逻辑回归（0.0550 秒）。
- 同一新代码 fresh-vs-fresh 比较：除 `runtime_sec` 外完全一致（`test_b44_probe_lab_is_deterministic_excluding_runtime`）。
- 边界：全部为解析/toy 维度的机制切面，**不是论文全量实验复现**；每条探针的 `boundary` 字段逐条写明不能声称什么（例如 0.2 只验证估计量基本性质，不是 universal bounds 证明；0.4 只核算推理测试 MSE/量化梯度平台，不含训练全流程；0.5 的玩具里 IAM 也牺牲训练准确率，不是真实图像实验；1.5 只是标量递推，不含真实注意力/MLP 与训练稳定性；1.6 只审计结构，不验证训练；4.6/6.6/9.4 都是小状态机/小 verifier/合成任务，不是论文 benchmark 或 RL 训练）。

## 3. 锚点台账与剩余分诊

产物：`outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_LEVELS.md`、`frontier/ANCHOR_TRIAGE.md`。`tools/build_anchor_levels.py` 强制：探针源必须存在、ID 不得重复、任何未进 Lab 的锚点必须在 `anchor_triage.yaml` 中有分类，否则 `SystemExit`。

| 等级 | B42 | B43 | B44 | 含义 |
|---|---:|---:|---:|---|
| `cpu_mechanism_probe` | 32 | 45 | **59 行** | 已进 CPU Lab 的机制探针（B37 14 + B41 8 + B42 12 + B43 12 + B44 14，按行计） |
| `analytic_probe_no_hardware` | 2 | 2 | **2 行** | 3.6 的解析探针，不计硬件证据 |
| `literature_anchor_not_in_lab` | 100 | 87 | **73 行** | 仍为论文地图/正文锚点，但全部有分诊类别与下一步 |
| 合计 | 134 | 134 | **134 行** | 唯一已进 Lab 锚点 B42 34 → B43 46 → **B44 60**；B44 行数 61（`velasco2026ttcgame` 跨 4.5/9.5 复用两行） |

剩余 73 行（73 个唯一 bibkey）的分诊统计：

| 类别 | B42 剩余 | B43 剩余 | B44 剩余 | 说明 |
|---|---:|---:|---:|---|
| `cpu_probe_candidate` | 42 行 / 41 唯一 | 29 行 / 29 唯一 | **15 行 / 15 唯一** | B44 兑现 14 个唯一；剩余 14 个 P1 + 1 个 P2；`lovig2026decoupled`（AMP 状态演化）仍在候选 |
| `needs_domain_data` | 38 | 38 | 38 | 需要真实语料/公开基准/预训练模型/人工评分；本轮未硬造 |
| `needs_hardware_or_cluster` | 15 | 15 | 15 | 按用户 B39 口径不计入指标，不包装成硬件实测 |
| `survey_or_position` | 5 | 5 | 5 | 综述/立场/报告，保留为论文地图观察项 |
| 合计 | 100 行 / 99 唯一 | 87 行 / 87 唯一 | **73 行 / 73 唯一** | — |

- B41 的 `frontier/anchor_triage.yaml` 保留原始 111 个唯一 bibkey 的分类记录；builder 生成 `ANCHOR_TRIAGE.md` 时只列仍未进 Lab 的 73 行，避免把已实现探针继续混在“待分诊”表里。
- 边界：分诊是作者按论文标题/摘要与方法类型做的单人归类，不是论文质量评价，也没有第二人复核。

## 4. 剩余 CPU 候选按章优先级表

文件：`tools/build_anchor_priority.py`；输出：`outputs/vApp/anchor_priority.json`（schema `llmbook.anchor_priority.v1`）、`frontier/ANCHOR_PRIORITY.md`。

| 优先级 | 规则 | 条数 | 章节/候选 |
|---|---|---:|---|
| P0 | 该章尚无任何锚点进 Lab（整章空白） | **0** | B44 已把 B43 的 9 个 P0 空白章全部补上至少 1 条探针 |
| P1 | 该章已有 1 条锚点进 Lab、剩 1 条 CPU 候选 | **14** | 0.3 `chooi2025dpadamw`、0.5 `lovig2026decoupled`、0.6 `zhang2026backpropoptimal`、1.2 `alqahtani2026tokenizers`、1.4 `zhu2026rirope`、2.2 `spiesberger2026softcontam`、4.3 `ji2026tlrsdpo`、4.4 `zhang2026conspo`、4.5 `zuo2026adaptive`、4.7 `zhang2026geora`、4.8 `zheng2026comerge`、6.5 `feng2026agentmodular`、7.3 `clemente2026coupledguidance`、8.2 `perezgonzalez2026severity` |
| P2 | 服务/立场类候选先复核是否保留 | **1** | 5.3 `zhou2026servingoptim` |
| 合计 | — | **15 行 / 15 章** | — |

- 优先级只由“该章当前已进 Lab 锚点数”和少量服务/立场类例外机械推导，不表示论文质量或重要性；完整逐条表见 `frontier/ANCHOR_PRIORITY.md`。
- B44 后 P0 清零；剩余 15 条全部是 P1/P2，下一步可整批补齐 CPU 候选池。

## 5. 正文读数门禁扩到 83 条/49 章

文件：`frontier/readings_manifest.yaml`（`revision: B44`）；输出：`outputs/vApp/audit_readings.json`。

- **新增 18 条读数**：0.1 LoRA 固定误差 0.0747、0.3 Rosenbrock 末 loss 3.8256、0.5 测试 MSE 0.0773、0.6 参数量 1251、1.2 rare OOV 率 0.5556、1.3 未缩放打分标准差 25.4395、1.4 正弦外推内域 margin 0.586、1.6 token embedding 参数 99712、1.7 3-gram 重复率（无惩罚）0.4839、2.3 dialogue-heavy 验证损失降幅 2.1025、3.6 训练估算 28.5596 秒、4.3 平均 log ratio 33.0478、4.8 raw accuracy 0.5083、5.1 decode AI 0.782、6.3 FP32 精确内存 256000 字节、7.2 Q-Former-lite 参数 2500608、8.1 8 邻近重叠均值 0.0782、8.5 strict FNR 0.0333。
- **当前读数 83/83 通过**，覆盖 49 个章节文件；**旧值黑名单 18/18 通过**。
- 门禁的诚实边界仍写在 JSON `note` 中：**只验证 manifest 覆盖的 83 条读数与 18 条黑名单**；新增章节/读数需要补 manifest，不是对全部正文数字的自动证明。
- 测试：B41 的读数测试更新为 83/83；B42 的读数测试更新为 83 条/49 文件；B43 的读数测试更新为 83/83、49 文件、18/18、`revision: B44`；B44 新增 `test_b44_readings_manifest_expanded_to_83`。

## 6. 测试、门禁与文档同步

| 门禁 | 结果 |
|---|---|
| `python -m pytest -q` | **322 passed**，2 warnings（44 个测试文件；B44 新增 5 项） |
| `python -m labs.frontier.b44_anchor_probes` | 14 锚点、42/42 断言、`runtime_sec=0.1294` |
| `python tools/build_anchor_levels.py` | total=134，probed_rows=61，probed_unique=60，probes=60，levels=59/2/73；triage=15/38/15/5（73 行，73 唯一） |
| `python tools/build_anchor_priority.py` | chapters=15，candidates=15，P0 0/P1 14/P2 1 |
| `python tools/audit_readings.py` | `readings=83/83 stale=18/18 all_ok=True`（49 章） |
| `python tools/audit_depth.py` | 67/67 篇 ≥8,000，below=0（B44 未改正文；2.5=8,800、3.6=8,649、3.5=8,990、4.7=8,016） |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| 交付物计数 | `outputs/` **106** 个 JSON、`plots/` **76** 个 SVG、`tests/` **44** 个测试文件、pytest 收集 **322** 项 |

README 已从 B43 口径更新为 B44：标题改为“B44 锚点探针续扩与读数再扩面”，代码行加入 `b44_anchor_probes.py`，台账合并改为 B37+B41+B42+B43+B44，证据行改为 61 行/60 唯一已进 Lab + 73 条文献锚点（15 行/15 个唯一 CPU 候选），读数门禁改为 83 条/49 章，计数改为 106 JSON / 44 测试文件 / 322 项；`docs/OUTPUT_SCHEMA.md` 表格同步 B44 并增第 15 节登记 B44 探针、优先级与读数扩面。

## 7. 第二十轮十专家复评摘要（模拟评审，不是真实同行评审）

| 专家视角 | B43 | B44 | 主要变化 |
|---|---:|---:|---|
| 课程设计与教材结构 | 9.38 | 9.44 | P0 清零，15 章空白全部有探针；P1/P2 清单可排期；课程大纲未改 |
| LLM 预训练与优化 | 9.12 | 9.20 | 0.2/0.4/0.5/1.5/1.6 共 9 条新探针；仍是 toy、单 seed |
| 数据工程 | 9.20 | 9.21 | 新增 2.3/6.3 等读数，门禁 49 章；本轮未新增数据抽检、第二公开集或领域数据 |
| 推理与解码 | 9.15 | 9.19 | 4.6 两条 verifier 探针、4.8/5.1 读数；无新 5.x 探针，5.3 仍 P2 |
| 系统与架构 | 9.38 | 9.45 | 环境契约/patch 探针、全部 P0 空白章补齐；15 个 CPU 候选仍是 toy/待做 |
| 评测与可复现 | 9.78 | 9.79 | 83/83 + 18/18、322 项通过、B44 探针确定性；未重跑 68 章 Lab、仍同机同执行者 |
| 教材编辑 | 9.52 | 9.57 | 读数门禁覆盖 49 章 83 条；3.5/4.7 仍贴近边界 |
| 学术前沿与证据 | 9.68 | 9.74 | +14 条 CPU 探针/42 断言，61 行/60 唯一已进 Lab（45.5% 行）；73 条未进 Lab |
| 习题与认知负荷 | 9.15 | 9.15 | 本轮未动附录 I；仍无外部试做标定 |
| 形式与一致性 | 9.58 | 9.64 | 106 JSON / 44 测试文件 / 322 项、README/OUTPUT_SCHEMA 同步 |
| **均分** | **9.39** | **9.44** | **未达 9.9；不凑分、不宣称达标** |

**十专家模拟均分 9.44/10**（B43 为 9.39，提升约 0.05）。**仍远未达到 9.9，不得对外宣称 9.9**。

主要剩余差距：
1. **73/134 条锚点仍未进 Lab**；其中 15 个唯一 CPU 候选（14 P1 + 1 P2）只是分诊为“可做”，尚未实现；61 行已进 Lab 也全是 CPU toy/解析切面，不是论文全量复现。
2. **同机同执行者**：B40 的 68 章 ×2 复跑与 B41/B42/B43/B44 探针都在同一台云主机完成；B44 未重跑 68 章 Lab；5.1/3.6 标定字段与墙钟/RSS 字段被投影或忽略，不能替代第三方/异构环境或真实硬件。
3. **正文数字门禁只覆盖 83 条读数/49 章和 18 条旧值**，不是全库数字自动证明；新增章节仍需补 manifest；`doc` 中仍有约 18 章未登记读数。
4. **38 条需领域数据的锚点未做**；WikiText 抽检仍是正则启发式，不是人工审读或法务合规审核；仍只有 WikiText-2 一个公开集。
5. **附录 I 难度/用时是作者自评**，没有外部读者试做；2.5=8,800、3.5=8,990、4.7=8,016 仍在字数边界附近。
6. **模拟评审不是真实同行评审**；9.9 目标在当前“CPU-only、无真实业务数据、单人执行”的证据层不可达。

## 8. 下一步建议

1. **整批消化剩余 15 个 CPU 候选（B45）**：14 条 P1 + 1 条 P2，其中 `lovig2026decoupled`（AMP 状态演化）需要补最小实现，`zhou2026servingoptim` 先复核是否保留在 CPU 候选池；仍坚持“单机制、显式假设、边界声明”，不为把 60 变成更多硬造。
2. **领域数据类 38 条**：只挑 2–3 条能用许可清楚的公开小数据集验证的（如评测/校准/检索类），先写数据卡与协议再决定是否引入；其余保持文献锚点。本轮未做，不伪装已做。
3. **硬件/集群类 15 条**：按用户 B39 口径不再计入指标，不补假实测；在台账中保留边界说明。
4. **读数门禁继续扩面**：优先覆盖剩余有正文冻结读数的章节；每次重冻 JSON 后先跑 `audit_readings.py`。
5. **附录 I 外部试做**：若用户能提供 3–5 名读者试做 4–6 道综合题，再回填真实用时/错误点；未做前保持“作者自评”。
6. 目标 9.9 保持不变；每轮按现有证据重新打分，不凑分。
