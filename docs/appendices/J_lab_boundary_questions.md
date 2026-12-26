# 附录 J 看 Lab 输出回答边界（B52 新增 9 道 5 分钟小题）

> 新增：2026-12-25（B47 四道；B48 加 J.5；B49 加 J.6；B50 加 J.7；B51 加 J.8；B52 加 J.9）｜定位：配合 B46–B52 的公开数据/开源小模型试点，训练“读懂输出、说清边界”的能力。每题先看指定 JSON，用 1 段话回答，再对照参考答案；建议 5–8 分钟，作者自评用时，**尚无外部试做数据**。不替代各章习题与附录 I 的跨章综合题。

## 使用说明

1. 先打开 JSON 找到题目指定的字段，不要背结论；允许查 `data/open/` 的数据卡与 `docs/OUTPUT_SCHEMA.md` 第 17–23 节。
2. 答案必须包含三件事：**看到什么数**、**这个数支持什么**、**不能声称什么**。
3. 常见扣分：把公开小数据机制试点说成论文全量复现；把代理模型说成真实 LLM；把同机结果说成跨机器结论。

## J.1 8.1 污染试点的边界（对应 `probes.schaeffer2026contamination`）

**题目**：打开 `outputs/vApp/b46_domain_data_pilots.json`，找到 8.1 探针的 `nll` 与 `ten_pct_contamination_nll_drop`。10% 测试行污染把 NLL 从 7.2853 降到 7.1878；能否据此说“某真实 LLM 的训练集被污染了 10%”？写出至少 3 个不能外推点。

**参考答案**：不能。能说的是：在 WikiText-2 节选上，**词级插值 bigram 代理**的测试 NLL 随字面测试行污染比例单调下降，10% 污染已产生 0.0975 的降幅（约为满污染降幅 0.8236 的 11.8%），8-gram 检测在阈值 0.5 下对 75 条注入行 precision=recall=1.0、0 误报。不能外推：

- 这是 bigram 代理，不是真实 LLM 的 log-likelihood 或生成质量。
- 污染是直接追加测试行前缀的**字面复制**，抓不住改写/翻译/语义等价污染。
- 只用了单一 WikiText-2 节选，不能估计真实 benchmark 的污染率，也不能从 NLL 降幅反推“训练数据有 10% 被污染”。


## J.2 8.6 重训试点与 DFMU 的边界（对应 `probes.sajith2026dfmu`）

**题目**：打开同一 JSON 的 8.6 探针，看 `original`、`exact_retrain`、`frugal_retrain_25pct_5draws` 与 `gradient_ascent`。25% 保留集 5 次重训的成员 gap 均值约 0.0013、准确率均值 0.9648；能否说“DFMU 的模块重要性/参数编辑在 Transformer 上有效”？

**参考答案**：不能。能说的是：在 UCI SMS Spam（5,574 行）上，TF-IDF + L2 逻辑回归的**数据节约型重训**用 25% 保留集（1,090 条、5 次随机子集）达到平均准确率 0.9648、成员 gap 均值 0.0013（最大 0.0187），接近精确重训的 gap −0.0031；而仅对遗忘集做梯度上升后 gap 仍 0.0655，对照 spam 置信度从 0.8740 降到 0.6644，不是选择性遗忘。不能声称：

- 这是线性 TF-IDF 分类器，不是神经网络。
- 数据节约型重训不等于 DFMU 的模块重要性评分或参数编辑。
- 单数据切分、只有 5 次子集重复，不构成认证式遗忘/生产隐私保证。


## J.3 9.1 校准与延迟重训的边界（对应 `probes.kothandaraman2026paar`）

**题目**：打开同一 JSON 的 9.1 探针，看 Adult 的 `adult_naive_ece`、`adult_adjusted_ece` 与 4 批流的触发次数。PAAR-lite 只触发 2 次重训、平均 ECE 0.0076 接近 always-retrain 的 0.0074；能否说“线上延迟监督下的重训系统已经验证”？

**参考答案**：不能。能说的是：在 UCI Adult 与 Bank Marketing 表格数据上，先验偏移会使 naive ECE 升到 0.1074 / 0.0501，EM 校正后降到 0.0075 / 0.0113 且 AUC 不变；4 批流中 PAAR-lite 只在 2 个偏移批触发重训，平均 ECE 0.0076 / 0.0162，接近 always-retrain 的 0.0074 / 0.0159。不能声称：

- 这是表格逻辑回归的机制切面，不是 PAAR 的 BAF/FDH 合成欺诈数据或 AP 指标，Adult/Bank 不是欺诈交易数据。
- 4 批流、每批 1,500 条审计样本、阈值 δ=0.05 都是手工设定，没有真实标签延迟分布。
- always-retrain 对相同审计 prevalence 复用拟合结果是等价缓存，不表示线上调度器/存储层已经实现。


## J.4 6.7 长上下文提示注入检测的边界（B47，对应 `outputs/vApp/b47_longpibench_pilot.json`）

**题目**：打开 `outputs/vApp/b47_longpibench_pilot.json`，看 `longpibench.whole_context` 与 `chunked_primary.suites`。论文场景整段检测的 AUROC 只有 0.6423，50% 共享 500/250 分块后 combine 召回从 0.24 升到 0.48 但 clean FPR 从 0.06 升到 0.12；能否说“500 字符分块能修好长上下文提示注入检测”？

**参考答案**：不能。能说的是：在 LongPIBench 合成集上，短文本 `deepset/prompt-injections` 训练的 TF-IDF + 逻辑回归代理检测器，迁移到长上下文后默认阈值 0.5 会把 paper/email/code 的 clean 文档 98%–100% 判为阳性（分数饱和）；按偶数 ID clean 的 95 分位校准阈值后，整段检测在 paper/email 的 AUROC 只有 0.6423/0.5288，resume 为 0.9301、code 为 0.7961。500/250 分块（paper 平均每篇 145.53 块、全库 86,833 块）对 paper 的 combine 召回从 0.24 升到 0.48，但代价是 held-out clean FPR 从 0.06 升到 0.12；同时 resume naive 召回从 0.48 降到 0.14、code combine 从 0.30 降到 0.06；三档分块（500/1000/1500 字符）的 4 套件平均 AUROC 仅 0.6541 / 0.6399 / 0.6386，均远低于短文本 test 的 0.9485。不能声称：

- 这是检测器分数实验，不是 LLM 攻击成功率（ASR）评测。
- 不是论文 SOTA 防御复现，LongPIBench 只含 400 条合成样例，不含论文 real-world 数据。
- 不能从 4 个套件、单个代理检测器外推到其他模型、其他分块或线上文档流。


## J.5 6.6 榜单预测效度的边界（B48，对应 `outputs/vApp/b48_leaderboards_pilot.json`）

**题目**：打开 `outputs/vApp/b48_leaderboards_pilot.json`，看 `final_ranking`、`weight_sensitivity` 与 `top8_alignment`。11 队终榜按 `F=0.4*C_plan+0.6*C_exec` 复算的最大误差只有 0.0004，但两轨等权后 top-1 从 Smart Maint. Crew 换成 WaterLevel；top-8 图示切片里 Planning 的公开-隐藏 Spearman 是 −0.1307，Execution 是 −0.7518，而论文 Table 3 写 Planning 0.69、Execution −0.13。能否说“公开榜对隐藏榜没有预测力”或“论文算错了”？

**参考答案**：都不能。能说的是：11 队终榜可由 `0.4*C_plan+0.6*C_exec` 复算（最大绝对误差 0.0004，来自三位小数），官方前二差 0.227、第三/第四只差 0.001；把两轨等权后 top-1 换成 WaterLevel（前二差 0.398，与论文 Table 4 一致），执行权重 α 在 0–1 扫 1,001 格时官方第一只在 α∈[0.564,0.999] 的 43.56% 格子里唯一第一，说明“谁拿第一”依赖计分权重。top-8 图示切片（两轨各 8、公开分各仅 4 个不同值）里，Planning 公开-隐藏 Spearman 为 −0.1307（p=0.7576），并列内随机打破后 90% 区间约 [−0.5714, 0.381] 跨 0；Execution 为 −0.7518（p=0.0315），但对公开分并列打破后 95% 分位仍为 −0.4762——这是该**匿名、选择性截断的 top-8 切片**的读数，不是全样本。论文 Table 3 的 Planning 0.69（Fisher-z 95% CI [0.3563, 0.8676]）与 Appendix F.4 的 0.62 内部不一致，Execution −0.13 的 CI [−0.6355, 0.4535] 跨 0；本数据没有每队完整公开/隐藏分数对，不能裁决 0.69 与 0.62，也不能把 top-8 与全样本的差异说成“论文算错”。不能声称：

- 这是排行榜统计机制试点，不是 LLM Agent 能力评测，也不是论文全量复现。
- 8–20 队的小样本、并列/截断与计分口径足以改变相关系数，不能外推成“所有公开榜都无效”。
- 结论只适用于 CODS 2025 这份公开切片。


## J.6 3.5 小模型压缩交互的边界（B49，对应 `outputs/vApp/b49_compression_pilot.json`）

**题目**：打开 `outputs/vApp/b49_compression_pilot.json`，看 `configs` 下的 `nf4_b64`、`prune25_l1`、`nf4_then_prune25`、`int8_per_channel`、`lora_only_fp32` 与 `nf4_then_prune25_then_lora`。在 SmolLM2-135M 上，NF4 的 PPL 是 32.42、25% L1 剪枝是 40.44，两者叠加后升到 54.25/55.54；LoRA 把叠加配置拉回 46.22/47.16，而只加 LoRA（不压缩）就从 24.07 降到 23.29。能否说“已经复现论文的 NF4+L1 崩溃与 LoRA 恢复结论”？

**参考答案**：不能。能说的是：在 SmolLM2-135M（Apache-2.0，134,515,008 参数）与 WikiText-2 节选 2,048 token 的 CPU 切面上，INT8 按输出通道 weight-only fake quant 的 PPL 为 24.53（+1.91%），NF4 block=64 为 32.42（+34.66%），全局 25% L1 非结构化剪枝为 40.44（+68.01%）；NF4 后剪枝 54.25（+125.38%）、先剪后 NF4 55.54（+130.72%），都比单独任一项更差，顺序差 1.284 PPL（2.31%），INT8+剪枝则与只剪枝接近（40.54/40.39，差 0.152）。LoRA 对照（r=8、6 步）把 NF4→剪枝从 54.25 降到 46.22（-14.82%）、把剪枝→NF4 从 55.54 降到 47.16（-15.08%），但两者仍比 FP32 基线 24.07 高 92.0%/95.9%，比只加 LoRA 的 23.29 高 98.5%/102.6%；只加 LoRA 本身已有 3.27% 增益，证明“恢复”必须设只 LoRA 对照，而不能把下降都归因于修复压缩损伤。不能声称：

- 这是 135M 单模型、单 seed、2,048 token PPL 的 fake-quant 切片，不是原论文 2.7B–7B、72+48 配置的全量复现，NF4+L1 变差但未出现“崩溃”，不能照搬论文结论。
- PyTorch 动态 INT8 对照 PPL 74.94（+211.30%）说明实现粒度/激活量化会大幅改变结果，不能把某一种 INT8 配方写成“INT8 必几乎无损”。
- 非结构化剪枝在稠密张量中不节省存储/计算，未测真实显存/时延，未跑 benchmark 准确率，也不能外推到其他模型规模。


## J.7 3.5 稳定性与 CPU 系统观测的边界（B50，对应 `outputs/vApp/b50_compression_stability.json`）

**题目**：打开 `outputs/vApp/b50_compression_stability.json`，看 `block_stability`、`lora_seed_sweep` 与 `system`。B50 把 16 个评测块分成 4 折，折间排序 Spearman 最低 0.9868；LoRA 配置在 seed 49/50/51 下只加 LoRA 的 PPL 为 23.2850/23.2868/23.3042；系统观测里动态 INT8 的模型张量内存为 113.387 MB，而基线与 dense fake quant 为 538.06 MB。能否说“压缩配置的系统成本已经补齐，动态 INT8 可在生产更快，剪枝/NF4 省内存”？

**参考答案**：不能。能说的是：在 B49 同一 135M 模型、2,048 token PPL 切面上，16 个块的 4 折排序与全量排序一致性较高（Spearman 0.9868–0.9956）；只加 LoRA 在 3 个 seed 下均低于 FP32 基线（增益 3.268%/3.261%/3.189%），4 个压缩+LoRA 配置在 3 个 seed 下都低于对应压缩基线、仍高于 FP32 基线和只加 LoRA。系统观测只在同机 CPU、4 线程、独立子进程顺序采样：动态 INT8 的张量内存降到 113.387 MB，128-token prefill 中位 119.334 ms、16-token 生成中位 366.876 ms，而基线张量内存 538.06 MB、prefill 158.251 ms、生成 402.267 ms；INT8 按通道、NF4、剪枝等 dense fake quant 的张量内存仍是 538.06 MB，非结构化剪枝没有改变稠密张量形状。不能声称：

- 这是短样本、同机、非生产观测，不是吞吐、QPS、KV cache、能耗、真实显存上限或跨机器结论。
- 剪枝/fake quant 的峰值 RSS 受临时副本、掩码与分配器影响，剪枝配置峰值 RSS 可到 3,327/3,329 MB，但模型张量内存未变，不能据此说剪枝或 NF4 省内存。
- 动态 INT8 在本 CPU 实现上较快，但与论文量化粒度/激活量化配方不同，不能外推为“动态 INT8 在生产更快”。
- B50 是 B49 的补强审计，不新增锚点，也不是论文全量复现。


## J.8 8.4 tiny-SAE steering 的边界（B51，对应 `outputs/vApp/b51_sae_steering_pilot.json`）

**题目**：打开 `outputs/vApp/b51_sae_steering_pilot.json`，看 `steering.curve.k8.per_alpha["1.0"]`、`steering.random_summary`、`steering.curve.mean_diff.per_alpha["1.0"]` 与 `ppl_side_effect`。在 SmolLM2-135M layer-15 上，k=8 选中 SAE 特征的留出 shift 为 +0.0102（95% CI [+0.0092,+0.0112]），k=32 为 +0.0268，均值差基线 +0.0180，3 个随机 SAE 方向均值 +0.0163，控制概念 shift +0.0286；PPL 从 24.0717 变成 24.0456–24.0876。能否说“有监督选出的 SAE 特征具有概念特异性、优于简单基线，复现了论文的 SAE steering 结论”？

**参考答案**：不能。能说的是：在 135M 单模型、layer-15 MLP、自训 4× 字典 top-k SAE（k=8/32，d_dict=2,304）、WikiText-2 派生的“是否含数字”概念、200 条留出 prompt 上，所有方向先在 80 条训练 prompt 上做 alpha=+1 的因果方向校准，再做留出评估；k=8 的 alpha=+1 shift 为 +0.0102（CI 排除 0），alpha=-1 为 -0.0109，alpha=0.5/2.0 为 +0.0052/+0.0198，方向与剂量关系可测；k=32 的 shift 为 +0.0268（大于 k=8，但只能说明该 toy 设置下更大 k 的效应更强）。但同一留出集上均值差基线 +0.0180 大于 k=8，3 个随机 SAE 方向均值 +0.0163（最大 0.0335）也不低于 k=8，控制概念上的 shift +0.0286 反而大于目标概念 +0.0102，选择性为负；PPL 在 B49 同 16×128 块上 24.05–24.09（基线 24.0717，变化约 -0.11% 到 +0.07%）。不能声称：

- 选中 SAE 特征唯一因果、有概念选择性或优于均值差/随机方向。
- 已复现论文 AxBench 的 SAE 对 LoRA/简单基线排名，或高稀疏/低 L0 是否关键的结论。
- 这是生产 steering、生成质量或安全对齐评测（无 LoRA 对照、无多概念/多模型、无外部试做）。
- 公开 SAE 仓库 `EleutherAI/sae-SmolLM2-135M-64x` 的权重被使用过——其模型卡没有 license 字段，B51 只记录审计结果，未加载其 170,019,400 字节/层的权重，而是自训 tiny SAE。


## J.9 9.2 改写攻击鲁棒性的边界（B52，对应 `outputs/vApp/b52_paraphrase_robustness.json`）

**题目**：打开 `outputs/vApp/b52_paraphrase_robustness.json`，看 `provenance.data`、`clean_metrics`、`attacked_metrics`、`gaps` 与 `tradeoff`。HC3 `open_qa` 同题人工/首条 ChatGPT 答案按共同长度截断（964 对、测试 200 条）后，集成检测器干净 AUROC 0.9791、acc 0.94，改写后降到 0.8871、acc 0.795；DistilBERT 干净 0.9721、改写后 0.8991 反超集成。能否说“复现了论文 RoBERTa/Binoculars 的性能-鲁棒性两难并证明集成不抗改写”？

**参考答案**：不能。能说的是：在 CC BY-SA 4.0 的 HC3 `open_qa.jsonl`（1,187 题）上，每题取人工答案与第 1 条 ChatGPT 答案，共同截断到 `min(len_h,len_a,240)` 且 ≥100 字符（964 对；训练/验证/测试 764/100/100 对，按题不重叠；测试 200 条=100 人工+100 AI；各 split 平均配对长度差 3.5–4.1 字符、最大 22–26 字符）。用 Apache-2.0 的 Qwen2.5-1.5B-Instruct GGUF Q4_K_M 在 CPU 逐条改写测试集 AI 文本；改写非退化（空输出 0、完全照抄 0、词集合 Jaccard 均值 0.7122、字符 3-gram Jaccard 0.6776、字符长度比 1.0686）。四个检测器在干净集 AUROC：集成 0.9791 [0.9617,0.9920]、DistilBERT 0.9721 [0.9462,0.9911]、风格 RF 0.9434、TF-IDF 0.8903；改写后：DistilBERT 0.8991 [0.8522,0.9367]、集成 0.8871 [0.8356,0.9282]、风格 RF 0.8194、TF-IDF 0.7575。四个全部下降，平均 AUROC gap 0.10545、acc gap 0.14375；集成 acc gap 0.145（FNR 0.03→0.37，FPR 0.09→0.04）；集成“干净对正确样本”的条件攻击成功率为 0.1968、DistilBERT 0.2623（paired AUROC gap 95% CI 均排除 0）。干净排名（集成>DistilBERT>风格 RF>TF-IDF）与改写后排名（DistilBERT>集成>风格 RF>TF-IDF）发生前二互换，说明不能只看干净排名；但也不能照搬论文“原始最强受攻击损失最大”的结论——本试点集成 AUROC gap 0.0920 反小于 TF-IDF 的 0.1328，而集成 acc gap 0.145 又大于 TF-IDF 的 0.090，不同指标的韧性排序不一致（DistilBERT 的 AUROC gap 0.0730 最小）。不能声称：

- 这是论文 `shportko2026paraphrase` 的 RoBERTa/Binoculars/8 个 LLM judge 全量复现，本文只做 TF-IDF+LR、16 个手工风格特征+RF、2 epoch DistilBERT 和三者平均。
- 单一 1.5B 改写器、单次攻击、开放问答域、200 条测试的机制切面，不能外推所有改写器、所有域或生产鲁棒性。
- 没有人工语义保持/自然度评估和 ASR 评测，词 Jaccard 0.71 只证明实质改写，不证明语义完全保持。
- 同题人工/AI 答案共享问题语境，长度匹配削弱长度线索但未消除主题与风格分布差。
- 不改正文 101 条读数，也不声称 SOTA 检测器排名。


---

**批次说明**：J.1–J.3 对应 B46 三条公开数据试点（8.1/8.6/9.1），J.4 对应 B47 新增的 6.7 LongPIBench 试点，J.5 对应 B48 新增的 6.6 榜单预测效度试点，J.6 对应 B49 新增的 3.5 SmolLM2-135M 压缩交互试点，J.7 对应 B50 的 3.5 稳定性与 CPU 系统观测补强，J.8 对应 B51 新增的 8.4 tiny-SAE steering 试点，J.9 对应 B52 新增的 9.2 改写攻击鲁棒性试点（累计 **9 道**，覆盖 8.1/8.6/9.1/6.7/6.6/3.5/8.4/9.2；作者自评每道约 5 分钟，无外部读者试做，不得写成实测结论）。所有数字均可在对应 JSON 回查；题目为作者编写，**未做外部读者试做，难度与用时仅为作者自评**，不得写成实测结论。