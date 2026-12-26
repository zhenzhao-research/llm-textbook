# 前沿检索日志（B0）

- 检索日期：2026-12-25
- 过程检查点 D：2026-12-25；窗口 `[2025-06-25, 2026-12-25]`，至少 1 条落在 `[2025-12-25, 2026-12-25]`。
- 检索库：arXiv（abs/html）、ACL Anthology、Semantic Scholar、Stanford HAI、AWS 官方博客。
- 核验方式：读 abs 页面标题/作者/提交日期/摘要；正文关系句只写摘要可支持的结论。
- 核验人：前沿主编（B0 由主笔执行）。

## 1.3 Attention

- 查询式：`2026 arXiv attention long context sparse attention LLM`、`MiniMax Sparse Attention 2`、`Latent Sparse Attention`。
- 入选：
  - `lai2026msa2` arXiv:2612.07395，2026-12-04，B 级。
  - `kubicek2026lsa` arXiv:2610.42147，2026-10-30，B 级。
- 排除示例：RiRoPE（arXiv:2611.37952）、SparDA（arXiv:2606.04511）、HiLS（arXiv:2607.02980）——与本章关系较远或可归入 3.2/3.3，留作 1.3 延伸阅读候选。

## 4.4 RLVR

- 查询式：`2026 arXiv RLVR GRPO reinforcement learning verifiable rewards`、`DAPO GRPO RLVR`、`GSPO`。
- 背景核验：DAPO arXiv:2503.14476（2025-03/05，B 级）、GSPO arXiv:2507.18071（2025-07，B 级）均超出 18 个月窗口下界（2025-06-25）或不在 12 个月窗口，作为经典/背景不占本批锚点配额。
- 入选：
  - `zhang2026conspo` arXiv:2605.12969，2026-05-13，B 级。
  - `rad2026rlver` arXiv:2601.04411，2026-01-07，B 级。
- 排除示例：Guided-RLVR（arXiv:2610.37041）、RLVR for Small Search Agents（arXiv:2609.28765）——探索/小模型方向，作为后续季度刷新候选。

## 5.1 推理数学与瓶颈

- 查询式：`2026 arXiv KV cache inference LLM prefill decode`、`2026 official technical report KV cache LLM serving`。
- 入选：
  - `li2026atrium` arXiv:2612.38356，2026-12-23，B 级。
  - `behnam2026bridgekv` arXiv:2611.11761，2026-11-09，B 级。
  - `aws2026elasticache` AWS Database Blog，2026-11-18，C 级（厂商报告）。
- 排除示例：FastKV（ACL Findings 2026）、TileKV（arXiv:2612.12029）、BraidKV（arXiv:2612.16196）——可归入 5.3/5.4 或下轮刷新候选。

## 8.1 评测科学

- 查询式：`2026 arXiv LLM evaluation benchmark validity contamination`、`2026 official evaluation report benchmark contamination`。
- 入选：
  - `lbath2026trace` arXiv:2612.13256，2026-12-08，B 级。
  - `schaeffer2026contamination` arXiv:2601.04301，2026-01-07，B 级。
  - `aiindex2026` Stanford HAI，The AI Index 2026 Annual Report（Chapter 2: Technical Performance），2026-04-13，C 级官方报告。
- 排除示例：Benchleaking Is Accelerating（arXiv:2611.21315）、The Reliability Gap in Benchmark Auditing（arXiv:2606.03305）——可作为 8.1 后续争议追踪，但本批不纳入配额。

## B1.1 卷 1 六章（1.1、1.2、1.4、1.5、1.6、1.7）

> 本批检索与核验日：2026-12-25；窗口与 B0 相同（18m: 2025-06-25..2026-12-25；12m: 2025-12-25..2026-12-25）。核验方式：用通用搜索定位候选，再用 web_fetch 读 arXiv abs 页面逐条核对标题、作者、提交日期、学科分类与摘要；关系句只写摘要支持的结论。核验人：卷 1 责任人（B1.1 由主笔执行）。

### 1.1 语言模型：n-gram 到神经语言模型

- 查询式：`n-gram language model tree tensor 2026 arXiv`、`counting n-grams host memory training-free adaptation 2026`、`hierarchical n-gram controlled approximators language 2026`。
- 入选：
  - `das2026tree` arXiv:2611.23093，2026-11-17，B 级/预印本，cs.CL。
  - `magnusson2026count` arXiv:2610.20456，2026-10-14，B 级/预印本，cs.CL。
- 说明：两条均直接围绕 n-gram 的层次容量或计数式扩展，与 1.1 的马尔可夫假设、稀疏性与 PPL 主线直接相关；不把其摘要中的吞吐/域适应数字写成正文结论。

### 1.2 分词与词表

- 查询式：`tokenizer subword BPE 2026 arXiv`、`tokenizer core design decision large language models 2026`、`tokenizer expansion pretrained LLM 2026`。
- 入选：
  - `alqahtani2026tokenizers` EACL 2026 (long, main), arXiv:2601.13260，2026-01-19，A 级/会议。
  - `smith2026expansion` arXiv:2607.15232，2026-07-16，B 级/预印本，cs.CL。
- 说明：前者提供“分词器是核心设计决策”的立场与报告口径，后者提供与本章公式 4 对应的词表扩展与精确子 token 分解；1.2 为 B 类，暂未配置 C 级官方技术报告槽位，已在 `v01_FRONTIER.md` 观察项注明。

### 1.4 位置编码

- 查询式：`RoPE rotary position embedding length extrapolation 2026`、`position reindexing sparse attention 2026`、`RoPE long-range decay inner products 2026`。
- 入选：
  - `zhu2026rirope` arXiv:2611.37952，2026-11-27，B 级/预印本，cs.AI。
  - `zilberman2026decay` arXiv:2612.34444，2026-12-21，B 级/预印本，stat.ML。
- 说明：`zhu2026rirope` 是 1.3 的观察项/延伸阅读候选，本次转入 1.4 作为“位置—稀疏注意力协同”的 extension 锚点（1.3 仍由原有两条 B 级锚点覆盖，不重复计配额）；`zilberman2026decay` 直接讨论 RoPE 长程内积，作为 debate 锚点。

### 1.5 Transformer Block 与模型配置

- 查询式：`Transformer block normalization SwiGLU Pre-LN RMSNorm 2026`、`TaperNorm normalization removal scale anchoring`、`KiteNorm Post-LN variance regularization`。
- 入选：
  - `kanavalau2026tapernorm` arXiv:2602.10408，2026-02-11，B 级/预印本，cs.LG。
  - `trochelmann2026kitenorm` NeurIPS 2026, arXiv:2611.12729，2026-11-09，A 级/会议。
- 说明：两条分别覆盖归一化结构边界（TaperNorm）与 Post-LN 稳定性（KiteNorm）；KiteNorm 只进“争议”，不把其规模对比写成本章默认结论。

### 1.6 从零训练一个 MiniGPT

- 查询式：`MiniGPT rebuilding GPT first principles 2026`、`GPT from first principles training implementation 2026`、`language model from scratch seed variance training recipe 2026`、`151M Turkish language model from scratch`。
- 入选：
  - `joseph2026minigpt` arXiv:2605.17398，2026-05-17，B 级/预印本，cs.CL。
  - `teke2026ufakzeka` arXiv:2609.25081，2026-09-18，B 级/预印本，cs.CL。
- 说明：MiniGPT 作为 instructor 级教学对照（字符级 + learned pos），ufakzeka-1 提供 seed 方差/规模边界提醒（debate）；两条的具体指标不进入本章 Lab 数值。

### 1.7 解码与生成

- 查询式：`decoding methods survey LLM 2026`、`sequence probability correctness decoding beam search 2026`、`top-k top-p repetition penalty analysis 2026`。
- 入选：
  - `wang2026decoding` ACM SIGKDD Explorations Newsletter 28(1), arXiv:2608.14797，2026-08-14，B 级/期刊。
  - `zenn2026likely` arXiv:2606.27359，2026-06-25，B 级/预印本，stat.ML。
- 说明：综述提供三范式框架（extension），zenn 直接挑战 logprob/beam 与正确性的关系（debate）；本章 Lab 的 2 条 prompt 结果只作机制演示。

## 0.1 线性代数与低秩结构（豁免检索留痕）

- 查询式：`2026 arXiv LoRA low-rank adaptation theory SVD`。
- 检索到候选：The Intruder Threshold（arXiv:2607.23711）、Low-Rank Adaptation Redux（arXiv:2604.21905）、LoRA-Squeeze（arXiv:2602.10993）等。
- 排除理由：这些工作均围绕 LoRA 微调/训练动力学/压缩，属于 4.7 的核心范围；0.1 的核心结论是经典 SVD 最优近似、投影与条件数，不以应用近作凑数。按 §7.2 申请豁免，记录于 `coverage.yaml` 与 `frontier/v00_FRONTIER.md`。

## B1.2 卷 2 三章（2.1、2.2、2.3）

> 本批检索与核验日：2026-12-25；窗口 18m: 2025-06-25..2026-12-25，12m: 2025-12-25..2026-12-25。核验方式：用通用搜索定位候选，再用 arXiv API/abs 页面逐条核对标题、完整作者列表、提交/更新日期、主学科分类与摘要；关系句只写摘要支持的结论，预印本未复现数字写入 `v02_FRONTIER.md` 观察项。核验人：卷 2 责任人（B1.2 由主笔执行）。

### 2.1 预训练数据全景

- 查询式：`LLM pretraining data curation 2026`、`generative curation pretraining LLM 2026`、`permissively licensed Dutch LLM corpus 2026`、`pretraining data licensing multilingual corpus 2026`。
- 入选：
  - `ryan2026generative` arXiv:2612.02061，2026-12-01，B 级/预印本，cs.CL。
  - `vanoort2026gptnl` LREC 2026 accepted，arXiv:2604.00920，2026-04-01，A 级/会议，cs.CL。
- 排除说明：检索到的其他 2026 数据整理工作若只提供单一数据集或缺少可核验的正式版本信息，未列入锚点；候选仅在季度刷新复核，不进入正文数值。

### 2.2 数据清洗与去重

- 查询式：`deduplication LLM pretraining 2026`、`soft contamination benchmark semantic duplicates 2026`、`subdocument deduplication frequency length aware pretraining 2026`。
- 入选：
  - `spiesberger2026softcontam` arXiv:2602.12413，v1 2026-02-12 / v2 2026-11-07，B 级/预印本，cs.LG。
  - `wang2026subdoc` arXiv:2608.03089，2026-08-04，B 级/预印本，cs.CL。
- 排除说明：未提供可复核的完整作者/版本元数据或仅讨论传统精确哈希、无法支撑章节边界的候选不列入；SemDeDup 作为经典选读，不作为 2026 前沿锚点。

### 2.3 数据配比与课程

- 查询式：`data mixture pretraining 2026`、`data schedule learning rate schedule mid-training 2026`、`data strategies training lifecycle survey 2026`。
- 入选：
  - `wen2026dataschedules` arXiv:2610.29348，v1 2026-10-21 / v2 2026-10-28，B 级/预印本，cs.LG。
  - `xu2026datastrategies` arXiv:2610.21681，2026-10-15，B 级/预印本，cs.CL。
- 排除说明：单点配方报告或缺少跨设置对照的工程技术博客未列入锚点，避免把未核验配方写成普遍结论；DoReMi、Dodge、Chinchilla、Data Mixing Laws 作为经典/选读。

## B1.3 卷 2 三章（2.4、2.5、2.6）

> 本批检索与核验日：2026-12-25；窗口 18m: 2025-06-25..2026-12-25，12m: 2025-12-25..2026-12-25。核验方式：用通用搜索定位候选，再用 arXiv API/abs 页面逐条核对标题、完整作者列表、提交/更新日期、主学科分类、摘要与 arXiv comment；关系句只写摘要支持的结论，预印本未复现数字写入 `v02_FRONTIER.md` 观察项。2.6 另读码核对 PyTorch 2.16 源码、NVIDIA/Megatron-LM 与 microsoft/DeepSpeed 主线文件（仅符号定位，非执行验证）。核验人：卷 2 责任人（B1.3 由主笔执行）。

### 2.4 预训练目标与训练范式

- 查询式：`fill-in-the-middle memorization pretraining 2026`、`multi-token prediction gradient conflict 2026`、`FIM memorization dynamics arXiv 2026`、`multi-token prediction done right arXiv 2026`。
- 入选：
  - `vonarx2026memfim` arXiv:2605.22981，v1 2026-05-21，B 级/预印本，cs.CL；arXiv comment 标注 MemFM @ ICML 2026 已接收。
  - `teoh2026mtp` arXiv:2610.38331，v1 2026-10-28 / v2 2026-11-23，B 级/预印本，cs.LG；单作者预印本。
- 排除说明：未提供可核验完整作者/版本元数据、或只重复标准 MTP/FIM 实现细节而无新机制证据的候选不列入；Bavarian 等（2022）FIM 原文、Gloeckle 等（2024）MTP 作为经典选读，不重复计入 2026 前沿配额。规划稿“Boulton 等 2023”经检索无对应文献，已按原文更正并记 E15。

### 2.5 优化动力学与训练稳定性

- 查询式：`learning rate schedule near-optimal 2026`、`loss spikes normalization weight decay criticality 2026`、`weight-norm criticality loss spikes arXiv 2026`。
- 入选：
  - `naganuma2026schedules` arXiv:2603.10301，v1 2026-03-11 / v2 2026-03-12，B 级/预印本，cs.LG。
  - `li2026weightnorm` arXiv:2607.21005，v1 2026-07-23 / v3 2026-12-12，B 级/预印本，cs.LG；arXiv comment 标注为 AAAI 接收论文的扩展版本。
- 排除说明：仅调参经验贴/单次开源的 WSD 配方报告不列入锚点（WSD 代表文献 Hu 等 2024 MiniCPM 作经典选读）；RAdam（arXiv:1908.03265）与 Tensor Programs V（arXiv:2203.03466）为经典/选读来源。规划稿“Hai 等 2024”经检索无对应文献，已按原文更正并记 E16。

### 2.6 分布式训练系统

- 查询式：`FSDP flexible sharding block quantization 2026`、`generalized tensor parallelism trillion parameter 2026`、`veScale-FSDP arXiv 2026`、`GTP EFLOP/s LLM training 2026`。
- 入选：
  - `wang2026vescalefsdp` arXiv:2602.22437，v1 2026-02-25 / v3 2026-04-21，B 级/预印本，cs.DC。
  - `fan2026gtp` arXiv:2611.32057，v1 2026-11-24 / v2 2026-12-01，B 级/预印本，cs.DC；40 页/22 图。
- 排除说明：只报集群利用率/单点配置的工程博客或缺少可核验 arXiv 元数据的候选不列入；经典必读 Li 等（2020）PyTorch Distributed、Rajbhandari 等（2020）ZeRO、Shoeybi 等（2019）Megatron-LM 及选读 Huang 等（2019）GPipe 不占 2026 前沿配额。读码仅定位主线源码符号（Megatron-LM `parallel_state.py`/`tensor_parallel/layers.py`/`pipeline_parallel/schedules.py`/`distrib_optimizer.py`；PyTorch FSDP1/FSDP2 的 `_flat_param.py`/`_runtime_utils.py`/`_fully_shard.py`/`_fsdp_param_group.py`/`_fsdp_collectives.py`；DeepSpeed `stage_1_and_2.py`/`stage3.py`/`partition_parameters.py`），未运行 GPU 分布式训练；预印本吞吐/显存数字全部写入观察项。

## B1.4 卷 2（2.7、2.8）与卷 3（3.1）三章

> 本批检索与核验日：2026-12-25；窗口 18m: 2025-06-25..2026-12-25，12m: 2025-12-25..2026-12-25。核验方式：先用通用搜索与 arXiv API 多组查询定位候选，再用 arXiv API/abs 页面逐条核对标题、完整作者列表、提交/更新日期、主学科分类与摘要；关系句只写摘要支持的结论，预印本未独立复现的数字写入 `v02_FRONTIER.md`/`v03_FRONTIER.md` 观察项。核验人：卷 2 责任人（2.7、2.8）与卷 3 责任人（3.1），B1.4 均由主笔执行。

### 2.7 Scaling Laws

- 查询式：`scaling laws 2026 compute-optimal data-optimal pretraining`、`token efficiency scaling law data constrained 2026`、`train-to-test scaling laws overtraining inference 2026`、`Chinchilla scaling laws 2026 arXiv`。
- 入选：
  - `qin2026cdscaling` arXiv:2607.25271，2026-07-28，B 级/预印本，cs.LG；主题为 Compute-Data scaling laws 与 token 有效性 η。
  - `roberts2026tt2` arXiv:2604.01411，2026-04-01，B 级/预印本，cs.LG；主题为 Train-to-Test scaling laws（训练+test-time 联合预算）。
- 排除说明：只重述 Chinchilla 拟合、缺少新数学结构或可核验比例的候选不列入；Hoffmann 等（2022）与 Epoch AI replication（arXiv:2404.10102）作为公开数据与经典必读，不占 2026 前沿配额；预印本拟合指数与配置阈值全部写入观察项，不作为推荐配方。

### 2.8 长上下文与上下文学习

- 查询式：`long context needle in a haystack 2026 arXiv`、`long context evaluation evidence access 2026`、`in-context learning hallucination mechanistic analysis 2026`、`ICL role representation hallucination 2026`。
- 入选：
  - `lin2026needle` arXiv:2601.20276，2026-01-28，B 级/预印本，cs.CL；主题为 Beyond the Needle's Illusion，EMB-S 解耦证据访问与端到端 QA。
  - `chen2026iclhallucination` arXiv:2611.24000，2026-11-18，B 级/预印本，cs.CL；主题为 In-Context Learning 与 Out-of-Context Hallucination 的机制分析。
- 排除说明：只报单一长上下文模型分数或工程博客式“支持 N K”的候选不列入；RoPE（Su 等 2021）、位置插值（Chen 等 2023）与 YaRN（Peng 等 2023）作为经典/选读，不占 2026 前沿配额；2.8 的受控 passkey Lab 为 64→512 字符合成探针，不宣称复现 326M 规模结果。

### 3.1 混合专家（MoE）

- 查询式：`mixture of experts scaling laws 2026 arXiv`、`MoE configuration optimal mixtures 2026`、`sparse MoE expert death load balance 2026`、`silent expert death mixture of experts 2026`。
- 入选：
  - `li2026slicingmoe` arXiv:2605.11689，2026-05-12，B 级/预印本，cs.LG；主题为 Slicing and Dicing: Configuring Optimal Mixtures of Experts：2,000+ 次预训练（最高 6.6B 总参数）扫描专家数/维度/异构/共享专家与负载均衡，摘要报告总 MoE 参数在固定激活参数下继续提升性能（极端 1/128）与 dropless routing 收益。
  - `jin2026silentdeath` arXiv:2612.17604，2026-12-10，B 级/预印本，cs.LG；主题为 Starved by Attention: Mitigating Silent Expert Death in Sparse MoEs：报告损失平滑、路由看似均衡但低层 routed experts 失功能的 silent expert death，归因注意力饥饿/Pre-Norm 梯度稀释，提出早期 LLAL 辅助损失（<0.4% 额外 FLOPs，摘要报告 1.20× 计算效率、改善至 180B）。
- 排除说明：只给单点加速比、缺少可核验元数据或只讲 dense→MoE 替换经验的候选不列入；Shazeer（2020）、Fedus 等（2022 Switch Transformer）、Jiang 等（2024 Mixtral）、Lepikhin 等（2020 GShard）作为经典/选读，不占 2026 前沿配额；3.1 Lab 的 E=4/8、k=1/2 扫描与两层 MoE 栈为教学构造，不复现 2,000+ 次配置扫描、dropless 训练或 LLAL 早期辅助损失。

## B1.5 卷 3 三章（3.2、3.3、3.4）

> 本批检索与核验日：2026-12-25；窗口 18m: 2025-06-25..2026-12-25，12m: 2025-12-25..2026-12-25。核验方式：用通用搜索与 arXiv API 多组查询定位候选，再以 arXiv API/abs 页面逐条核对标题、完整作者列表、提交/更新日期、主学科分类与摘要；关系句只写摘要支持的结论，预印本未独立复现数字写入 `v03_FRONTIER.md` 观察项。核验人：卷 3 责任人（B1.5 由主笔执行）。

### 3.2 注意力变体：MQA/GQA/MLA 与稀疏/线性

- 查询式：`MLA conversion modern LLM 2026`、`MLAfication high-fidelity MLA 2026`、`GQA Mamba2 hybrid conversion Qwen3 2026`、`Hybrid-Recast Qwen3 Mamba2 arXiv 2026`。
- 入选：
  - `wang2026mlafication` arXiv:2610.17202，2026-10-12，B 级/预印本，cs.LG；主题为 MLAfication: Efficiently Enabling High-Fidelity MLA for Modern LLMs，涉及 QKNorm 兼容/校准、蒸馏、Partial-RoPE、activation-aware joint KV 初始化。
  - `lin2026hybridrecast` arXiv:2612.04818，2026-12-03，B 级/预印本，cs.CL；主题为 Hybrid-Recast: Converting Qwen3 to a GQA-Mamba2 Hybrid，涉及层替换与四阶段恢复。
- 排除说明：只给单点 KV 压缩比例/无恢复实验的候选不列入；GQA（Ainslie 等 2023）、MQA（Shazeer 2019）、MLA（DeepSeek-V2，2024）与线性注意力经典文献作为必读/选读，不占 2026 前沿配额；3.2 Lab 的 GQA 由 MHA K/V 头分组平均、MLA 由 `[W_k;W_v]` 截断 SVD 构造，是未训练数值对照，不复现转换训练/恢复。

### 3.3 FlashAttention 与 IO 感知

- 查询式：`IO-aware serving linear attention KV buffer 2026`、`KVBuffer SGLang linear attention decode 2026`、`sparse FlashAttention FP8 softmax 2026`、`SFFS online softmax threshold PV block 2026`。
- 入选：
  - `zou2026kvbuffer` arXiv:2605.19049，v1 2026-05-18 / v3 2026-11-17，B 级/会议（NeurIPS 2026）；主题为 KVBuffer: IO-aware Serving for Linear Attention。
  - `dong2026sffs` arXiv:2612.36450，2026-12-22，B 级/预印本，cs.LG；主题为 SFFS: Sparse FlashAttention with FP8 Softmax。
- 排除说明：只报 kernel 加速比、无 online softmax 等价/误差口径或缺少可核验 arXiv 元数据的候选不列入；FlashAttention（Dao 等 2022）、FlashAttention-2（Dao 2023）、PagedAttention（Kwon 等 2023）作为经典/选读，不占 2026 前沿配额；3.3 Lab 为纯 PyTorch 分块数值模拟与 `count_io` 虚拟 HBM 账，不实现 CUDA/Triton、FP8 或稀疏跳过。

### 3.4 量化：KV 量化与权重 PTQ

- 查询式：`KV cache quantization pre-RoPE mean offset 2026`、`PRO-KV mean subtraction quantization 2026`、`calibration forward nondeterminism GPTQ 2026`、`calibration execution artifact weight-only quantization 2026`。
- 入选：
  - `mohamed2026prokv` arXiv:2612.19709，2026-12-12，B 级/预印本，cs.LG；主题为 Your KV Cache Quantizer Forgot to Subtract the Mean: Pre-RoPE Offset Removal with PRO-KV。
  - `zhao2026calibrationforward` arXiv:2612.26652，2026-12-16，B 级/预印本，cs.LG；主题为 The Calibration Forward Is Part of the Artifact: Build Nondeterminism and Calibration-Execution Sensitivity in Weight-Only LLM Quantization。
- 排除说明：只给某一量化格式精度表、缺少校准/评估边界说明的工程博客或单点候选不列入；GPTQ（Frantar 等 2022）、AWQ（Lin 等 2024）、SmoothQuant（Xiao 等 2023）、LLM.int8()（Dettmers 等 2022）作为必读/选读，不占 2026 前沿配额；3.4 Lab 是权重 PTQ/GPTQ 仿真，不实现在线 KV 量化、PRO-KV 或 cuDNN 非确定性复现。

## B1.6 卷 3 两章（3.5、3.6）与卷 3 项目

> 本批检索与核验日：2026-12-25；窗口同前。核验方式：arXiv API/abs 逐条核对标题、完整作者列表、提交/更新日期、主学科与摘要；关系句与数字只写摘要支持的结论，预印本未复现数字写入 `v03_FRONTIER.md` 观察项。核验人：卷 3 责任人（B1.6 由主笔执行）。卷 3 项目为本地解析计算与自检，不涉及外部检索。

### 3.5 蒸馏与剪枝

- 查询式：`compression technique interactions small language models factorial ablation 2026`、`INT8 NF4 pruning LoRA interaction SLM 2026`、`reasoning importance attribution pruning fragility 2026`、`pruning language models importance saturation 2026`。
- 入选：
  - `nema2026compression` arXiv:2611.00464，2026-10-30，B 级/预印本，cs.LG；主题为 Compression Technique Interactions in Small Language Models: A Factorial Ablation Study。
  - `mishra2026pruningfragility` arXiv:2611.22234，2026-11-17，B 级/预印本，cs.LG；主题为 The Fragility of Reasoning-Importance Attribution for Pruning Language Models。
- 排除说明：单点压缩配方、无因子对照或缺少可核验元数据的候选不列入；Hinton 等（2015）KD、DistilBERT（Sanh 等 2019）、SparseGPT（Frantar & Alistarh 2023）、Wanda（Sun 等 2023）作为经典/选读，不占 2026 前沿配额；3.5 Lab 为合成模式记忆任务与微型 MiniGPT（学生 11,360 参数、教师 84,288 参数）的单 seed 教学实验，不复现 2.7B–7B SLM 因子消融或 reasoning importance 实验。

### 3.6 性能建模与硬件效率

- 查询式：`roofline communication distributed LLM inference 2026`、`collective communication roofline MoE dispatch 2026`、`parallelism strategies LLM inference performance modeling benchmarking 2026`、`TOP500 LLM inference parallelism 2026`。
- 入选：
  - `lv2026rooflinecomm` arXiv:2612.26201，2026-12-16，B 级/预印本，cs.DC；主题为 A Roofline Analysis of Communication in Distributed LLM Inference。
  - `singhania2026parallelism` arXiv:2612.17570，2026-12-10，B 级/预印本，cs.DC；主题为 Evaluating Parallelism Strategies in LLM Inference via Performance Modeling and Benchmarking。
- 排除说明：只报单点吞吐/利用率、无解析模型或可核验元数据的工程博客不列入；Williams 等（2009）Roofline、Narayanan 等（2021）Megatron-LM、Korthikanti 等（2022）激活重计算作为必读，不占 2026 前沿配额；3.6 Lab 的 CPU 标定与卷 3 项目 7B 方案的 312 TFLOP/s/2039 GB/s/80GB 参考参数均为解析/假设，不是 GPU 实测或集群 benchmark。

### 卷 3 卷末项目（7B 级方案设计）

- 不涉及外部检索；实现 `projects/v03_7b_design/run_project.py`，复用 `llmbook.config`/`perf.memory`/`perf.roofline`/`nn.mla`，输出 `results.json`、`figure.svg`、`REPORT.md`、`REVIEW.md`；9 条断言全过，自检 95/100（非独立第三方评审）。

### B25 卷 9（9.1–9.6）前沿锚点检索

- 检索日期：2026-12-25；工具：`tools/arxiv_fetch.py`（abs 精确短语，submittedDate 2025-06-25..2026-12-25）＋ arXiv abs 页元数据核对。
- 9.1 查询：`learning to defer`、`fraud detection`、`label delay`。入选 `cortes2026deferral`（arXiv:2604.27723，2026-04-30，ICML 2026）与 `kothandaraman2026paar`（arXiv:2612.19729，2026-12-12）；排除纯图欺诈 GNN 与综述类结果（不直接对应代价敏感路由/延迟监督）。
- 9.2 查询：`machine-generated text detection`。入选 `shportko2026paraphrase`（arXiv:2605.14240，2026-05-14）与 `koike2025detectormia`（arXiv:2510.19492，2025-10-22）；排除多语种工具包与 SemEval 系统报告。
- 9.3 查询：`pass@k`、`code execution sandbox`、`code generation benchmark`。入选 `barakat2026passk`（arXiv:2602.21189，2026-02-24）与 `zhao2026cgmia`（arXiv:2609.09865，2026-09-09）；排除纯 RL 策略优化与低资源语言生成。
- 9.4 查询：`tool-integrated reasoning`、`formal theorem proving`。入选 `xu2025patternaware`（arXiv:2509.23292，2025-09-27）与 `hsiang2026leandojov2`（arXiv:2611.09048，2026-11-06）；排除多模态工具 Agent 与无线通信应用。
- 9.5 查询：`test-time compute`、`long-horizon agents`、`world models`。入选 `velasco2026ttcgames`（arXiv:2601.21839，2026-01-29）与 `chen2026worldmodelroadmap`（arXiv:2607.06401，2026-07-07）；排除图像生成 test-time scaling 与面向具体任务的 agent 训练技巧。
- 9.6 查询：`computational reproducibility`、`LLM peer review`、`reproducibility checklist`。入选 `xu2026scalingrepro`（arXiv:2602.16733，2026-02-17）与 `coakley2026openairepro`（arXiv:2606.16974，2026-06-15）；排除单向 LLM 评审意见分析与具体领域复现案例。
- 说明：以上仅据 arXiv 元数据与摘要登记，未复核全文数字；全部记 B 级预印本，12 条中每章均含 ≥1 条 2025-12-25 后近作；`status` 只取 共识/争议/可能被推翻，`reading` 每章 1 条 instructor、1 条 extension。
