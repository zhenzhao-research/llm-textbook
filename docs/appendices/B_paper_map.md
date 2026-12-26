# 附录 B 全库论文地图去重索引

> v2.3 附录（B26 修订）｜数据源 `frontier/anchors.yaml`、`papers/bibliography.bib`、各章“论文地图（v2.3）”｜索引日期 2026-12-25。

## B.1 去重规则

- 一篇论文只设一个**主属章节**：以该论文最先支撑的核心方法/结论所在章为准；其它章引用同一 bibkey 时在关系说明中标注主属章，不重复登记 BibTeX 条目。
- 同一 bibkey 在 `papers/bibliography.bib` 只出现一次；本次修订后为 **133 条 BibTeX**，对应 **134 条锚点 / 133 篇唯一作品**（4.5 主属的 `velasco2026ttcgame` 在 9.5 作为跨章引用复用一次）。
- 经典必读 3–5 篇/章由章内“论文地图”维护；前沿锚点每章 2 条 B 级近作，来源为 arXiv，证据等级与状态只取 `共识/争议/可能被推翻`。
- 本索引按卷生成，行内给出 arXiv/DOI 链接；使用前以 arXiv abs 页或出版方页面复核。

## B.2 卷 0 前沿锚点（卷 0 数学与工程基础）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 0.1 | — | （豁免/无锚点） | — | — | — | — |
| 0.2 | `phan2026klbounds` | Universal Bounds for Self-Normalized Kullback-Leibler Estimation | 2026-10-09 | 争议 | instructor/B | https://arxiv.org/abs/2610.12851 |
| 0.2 | `shinnick2026beyondppl` | Lasting Effects of Abstract Pretraining Beyond Perplexity | 2026-09-30 | 争议 | extension/B | https://arxiv.org/abs/2609.38764 |
| 0.3 | `su2026adamwstability` | A Stability Analysis of AdamW: Unstable Equilibria and Non-Convergence | 2026-11-08 | 争议 | instructor/B | https://arxiv.org/abs/2611.11526 |
| 0.3 | `chooi2025dpadamw` | DP-AdamW: Investigating Decoupled Weight Decay and Bias Correction in Private Deep Learning | 2025-11-11 | 争议 | extension/B | https://arxiv.org/abs/2511.07843 |
| 0.4 | `zhang2026precisionlaws` | Scaling Laws for Precision in High-Dimensional Linear Regression | 2026-02-22 | 争议 | instructor/B | https://arxiv.org/abs/2602.19241 |
| 0.4 | `tang2025quantconv` | A Convergence Analysis of Adaptive Optimizers under Floating-point Quantization | 2025-10-24 | 争议 | extension/B | https://arxiv.org/abs/2510.21314 |
| 0.5 | `kim2026iam` | Inconsistency-Aware Minimization: Improving Generalization with Unlabeled Data | 2026-05-29 | 争议 | instructor/B | https://arxiv.org/abs/2605.31324 |
| 0.5 | `lovig2026decoupled` | Decoupled Descent: Exact Test Error Tracking Via Approximate Message Passing | 2026-04-30 | 争议 | extension/B | https://arxiv.org/abs/2604.27883 |
| 0.6 | `zhang2026backpropoptimal` | Is Backpropagation Optimal? When Synthetic Gradients Improve Sample Efficiency | 2026-05-27 | 争议 | instructor/B | https://arxiv.org/abs/2605.27946 |
| 0.6 | `mahapatra2026gradient` | Gradient Under Microscope: Benchmarking Resource Utilization of Memory-Efficient Gradient Computation Methods | 2026-08-09 | 争议 | extension/B | https://arxiv.org/abs/2608.08961 |

## B.3 卷 1 前沿锚点（卷 1 语言模型、分词与训练）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 1.1 | `das2026tree` | What's in a Tree? Hierarchical n-gram Models as Controlled Approximators of Language | 2026-11-17 | 争议 | extension/B | https://arxiv.org/abs/2611.23093 |
| 1.1 | `magnusson2026count` | The COUNT: Counting N-grams Unlocks Scaling on Host Memory and Training-Free Adaptation | 2026-10-14 | 争议 | extension/B | https://arxiv.org/abs/2610.20456 |
| 1.2 | `alqahtani2026tokenizers` | Stop Taking Tokenizers for Granted: They Are Core Design Decisions in Large Language Models | 2026-01-19 | 争议 | extension/A | https://arxiv.org/abs/2601.13260 |
| 1.2 | `smith2026expansion` | In-Place Tokenizer Expansion for Pre-trained LLMs | 2026-07-16 | 争议 | extension/B | https://arxiv.org/abs/2607.15232 |
| 1.3 | `lai2026msa2` | MiniMax Sparse Attention 2: Hardware-Efficient Long-Context Modeling at Frontier Scale | 2026-12-04 | 争议 | extension/B | https://arxiv.org/abs/2612.07395 |
| 1.3 | `kubicek2026lsa` | Latent Sparse Attention: Towards Subquadratic Ultra-Long Context Attention | 2026-10-30 | 争议 | extension/B | https://arxiv.org/abs/2610.42147 |
| 1.4 | `zhu2026rirope` | Native Position Reindexing for Sparse Attention | 2026-11-27 | 争议 | extension/B | https://arxiv.org/abs/2611.37952 |
| 1.4 | `zilberman2026decay` | On the Long-Range Decay of RoPE Inner Products | 2026-12-21 | 争议 | debate/B | https://arxiv.org/abs/2612.34444 |
| 1.5 | `kanavalau2026tapernorm` | Gated Normalization Removal and Scale Anchoring in Pre-Norm Transformers | 2026-02-11 | 争议 | extension/B | https://arxiv.org/abs/2602.10408 |
| 1.5 | `trochelmann2026kitenorm` | KiteNorm: Variance Regularisation for Stable and Scalable Post-LN Transformers | 2026-11-09 | 争议 | debate/A | https://arxiv.org/abs/2611.12729 |
| 1.6 | `joseph2026minigpt` | MiniGPT: Rebuilding GPT from First Principles | 2026-05-17 | 共识 | instructor/B | https://arxiv.org/abs/2605.17398 |
| 1.6 | `teke2026ufakzeka` | ufakzeka-1: Building and Evaluating a 151M-Parameter Turkish Language Model from Scratch | 2026-09-18 | 争议 | debate/B | https://arxiv.org/abs/2609.25081 |
| 1.7 | `wang2026decoding` | Beyond Tokens: A Survey on Decoding Methods for Large Language and Vision-Language Models | 2026-08-14 | 共识 | extension/B | https://arxiv.org/abs/2608.14797 |
| 1.7 | `zenn2026likely` | When are likely answers right? On Sequence Probability and Correctness in LLMs | 2026-06-25 | 争议 | debate/B | https://arxiv.org/abs/2606.27359 |

## B.4 卷 2 前沿锚点（卷 2 数据、优化与缩放）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 2.1 | `ryan2026generative` | Generative Curation Yields Bigger and Better Data for Pretraining LLMs | 2026-12-01 | 争议 | extension/B | https://arxiv.org/abs/2612.02061 |
| 2.1 | `vanoort2026gptnl` | GPT-NL Public Corpus: A Permissively Licensed, Dutch-First Dataset for LLM Pre-training | 2026-04-01 | 共识 | extension/A | https://arxiv.org/abs/2604.00920 |
| 2.2 | `spiesberger2026softcontam` | Soft Contamination Means Benchmarks Test Shallow Generalization | 2026-02-12 | 争议 | extension/B | https://arxiv.org/abs/2602.12413 |
| 2.2 | `wang2026subdoc` | Scalable Frequency- and Length-Aware Subdocument Deduplication for Large Language Model Pretraining | 2026-08-04 | 争议 | debate/B | https://arxiv.org/abs/2608.03089 |
| 2.3 | `wen2026dataschedules` | Data Schedules and Learning Rate Schedules Should Be Designed Together | 2026-10-21 | 争议 | debate/B | https://arxiv.org/abs/2610.29348 |
| 2.3 | `xu2026datastrategies` | Data Strategies for Large Language Models: A Unified Perspective on the Training Lifecycle | 2026-10-15 | 共识 | extension/B | https://arxiv.org/abs/2610.21681 |
| 2.4 | `vonarx2026memfim` | Memorization Dynamics of Fill-in-the-Middle Pretraining | 2026-05-21 | 争议 | extension/B | https://arxiv.org/abs/2605.22981 |
| 2.4 | `teoh2026mtp` | Multi-Token Prediction Done Right | 2026-10-28 | 争议 | debate/B | https://arxiv.org/abs/2610.38331 |
| 2.5 | `naganuma2026schedules` | What do near-optimal learning rate schedules look like? | 2026-03-11 | 争议 | debate/B | https://arxiv.org/abs/2603.10301 |
| 2.5 | `li2026weightnorm` | Weight-Norm Criticality: A Mechanism for Loss Spikes Induced by the Normalization and Weight Decay | 2026-07-23 | 争议 | extension/B | https://arxiv.org/abs/2607.21005 |
| 2.6 | `wang2026vescalefsdp` | veScale-FSDP: Flexible and High-Performance FSDP at Scale | 2026-02-25 | 争议 | extension/B | https://arxiv.org/abs/2602.22437 |
| 2.6 | `fan2026gtp` | Generalized Tensor Parallelism: Powering Trillion-Parameter LLM Training at 10+ EFLOP/s | 2026-11-24 | 争议 | extension/B | https://arxiv.org/abs/2611.32057 |
| 2.7 | `qin2026cdscaling` | Bridging Compute- and Data-Optimal Pretraining | 2026-07-28 | 争议 | debate/B | https://arxiv.org/abs/2607.25271 |
| 2.7 | `roberts2026tt2` | Test-Time Scaling Makes Overtraining Compute-Optimal | 2026-04-01 | 争议 | extension/B | https://arxiv.org/abs/2604.01411 |
| 2.8 | `lin2026needle` | Beyond the Needle's Illusion: Decoupled Evaluation of Evidence Access and Use under Semantic Interference at 326M-Token Scale | 2026-01-28 | 争议 | debate/B | https://arxiv.org/abs/2601.20276 |
| 2.8 | `chen2026iclhallucination` | A Mechanistic Analysis of In-Context Learning and Out-of-Context Hallucination | 2026-11-18 | 争议 | extension/B | https://arxiv.org/abs/2611.24000 |

## B.5 卷 3 前沿锚点（卷 3 架构与效率）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 3.1 | `li2026slicingmoe` | Slicing and Dicing: Configuring Optimal Mixtures of Experts | 2026-05-12 | 争议 | extension/B | https://arxiv.org/abs/2605.11689 |
| 3.1 | `jin2026silentdeath` | Starved by Attention: Mitigating Silent Expert Death in Sparse MoEs via Transient Language-Modeling Auxiliary Loss | 2026-12-10 | 争议 | extension/B | https://arxiv.org/abs/2612.17604 |
| 3.2 | `wang2026mlafication` | MLAfication: Efficiently Enabling High-Fidelity MLA for Modern LLMs | 2026-10-12 | 争议 | extension/B | https://arxiv.org/abs/2610.17202 |
| 3.2 | `lin2026hybridrecast` | Hybrid-Recast: Converting Qwen3 to a GQA-Mamba2 Hybrid | 2026-12-03 | 争议 | extension/B | https://arxiv.org/abs/2612.04818 |
| 3.3 | `zou2026kvbuffer` | KVBuffer: IO-aware Serving for Linear Attention | 2026-05-18 | 争议 | extension/B | https://arxiv.org/abs/2605.19049 |
| 3.3 | `dong2026sffs` | SFFS: Sparse FlashAttention with FP8 Softmax | 2026-12-22 | 争议 | extension/B | https://arxiv.org/abs/2612.36450 |
| 3.4 | `mohamed2026prokv` | Your KV Cache Quantizer Forgot to Subtract the Mean: Pre-RoPE Offset Removal with PRO-KV | 2026-12-12 | 争议 | extension/B | https://arxiv.org/abs/2612.19709 |
| 3.4 | `zhao2026calibrationforward` | The Calibration Forward Is Part of the Artifact: Build Nondeterminism and Calibration-Execution Sensitivity in Weight-Only LLM Quantization | 2026-12-16 | 争议 | debate/B | https://arxiv.org/abs/2612.26652 |
| 3.5 | `nema2026compression` | Compression Technique Interactions in Small Language Models: A Factorial Ablation Study | 2026-10-30 | 争议 | debate/B | https://arxiv.org/abs/2611.00464 |
| 3.5 | `mishra2026pruningfragility` | The Fragility of Reasoning-Importance Attribution for Pruning Language Models | 2026-11-17 | 争议 | extension/B | https://arxiv.org/abs/2611.22234 |
| 3.6 | `lv2026rooflinecomm` | A Roofline Analysis of Communication in Distributed LLM Inference | 2026-12-16 | 争议 | debate/B | https://arxiv.org/abs/2612.26201 |
| 3.6 | `singhania2026parallelism` | Evaluating Parallelism Strategies in LLM Inference via Performance Modeling and Benchmarking | 2026-12-10 | 争议 | extension/B | https://arxiv.org/abs/2612.17570 |

## B.6 卷 4 前沿锚点（卷 4 后训练与对齐）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 4.4 | `zhang2026conspo` | Revisiting Reinforcement Learning with Verifiable Rewards from a Contrastive Perspective | 2026-05-13 | 争议 | extension/B | https://arxiv.org/abs/2605.12969 |
| 4.4 | `rad2026rlver` | Rate or Fate? RLVεR: Reinforcement Learning with Verifiable Noisy Rewards | 2026-01-07 | 争议 | debate/B | https://arxiv.org/abs/2601.04411 |
| 4.1 | `huang2026tessy` | How to Fine-Tune a Reasoning Model? A Teacher-Student Cooperation Framework to Synthesize Student-Consistent SFT Data | 2026-03-23 | 争议 | instructor/B | https://arxiv.org/abs/2604.14164 |
| 4.1 | `necula2026quality` | "High-Quality" Data for Early-Stage Instruction Tuning: An Empirical Study of Data Quality Metrics | 2026-10-25 | 争议 | extension/B | https://arxiv.org/abs/2610.33969 |
| 4.2 | `viswanathan2026discretizing` | Discretizing Reward Models | 2026-06-19 | 争议 | instructor/B | https://arxiv.org/abs/2606.21795 |
| 4.2 | `jin2026drto` | Distributionally Robust Token Optimization in RLHF | 2026-03-27 | 争议 | extension/B | https://arxiv.org/abs/2604.08577 |
| 4.3 | `wang2026unbiaseddpo` | Unbiased Alignment for Large Language Models with Noisy Preferences | 2026-07-03 | 争议 | instructor/B | https://arxiv.org/abs/2607.03248 |
| 4.3 | `ji2026tlrsdpo` | TLRS-DPO: Token-Level Risk Scoring for Better Direct Preference Optimization | 2026-11-08 | 争议 | extension/B | https://arxiv.org/abs/2611.11232 |
| 4.5 | `velasco2026ttcgame` | Test-Time Compute Games | 2026-01-29 | 争议 | instructor/B | https://arxiv.org/abs/2601.21839 |
| 4.5 | `zuo2026adaptive` | Adaptive Test-Time Compute Allocation with Evolving In-Context Demonstrations | 2026-04-22 | 争议 | extension/B | https://arxiv.org/abs/2604.21018 |
| 4.6 | `roth2026hackenv` | Hack-Verifiable Environments: Towards Evaluating Reward Hacking at Scale | 2026-05-20 | 争议 | instructor/B | https://arxiv.org/abs/2605.20744 |
| 4.6 | `khalifa2026countdown` | Countdown-Code: A Testbed for Studying The Emergence and Generalization of Reward Hacking in RLVR | 2026-03-07 | 争议 | extension/B | https://arxiv.org/abs/2603.07084 |
| 4.7 | `zhang2026hybridlora` | Hybrid-LoRA: Bridging Full Fine-Tuning and Low-Rank Adaptation for Post-Training | 2026-05-12 | 争议 | instructor/B | https://arxiv.org/abs/2605.18822 |
| 4.7 | `zhang2026geora` | GeoRA: Geometry-Aware Low-Rank Adaptation for RLVR | 2026-01-14 | 争议 | extension/B | https://arxiv.org/abs/2601.09361 |
| 4.8 | `zheng2026comerge` | CoMerge: Conflict-Driven Preference Optimization for Multi-Task Model Merging | 2026-09-02 | 争议 | instructor/B | https://arxiv.org/abs/2609.02273 |
| 4.8 | `ba2026synthselect` | Training-Aware Target Coverage for Synthetic Data Selection | 2026-09-30 | 争议 | extension/B | https://arxiv.org/abs/2610.00814 |

## B.7 卷 5 前沿锚点（卷 5 推理系统）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 5.1 | `li2026atrium` | Atrium: Toward Oracle-Level KV Cache Management | 2026-12-23 | 争议 | extension/B | https://arxiv.org/abs/2612.38356 |
| 5.1 | `behnam2026bridgekv` | BridgeKV: Large-Model Prefill and Small-Model Decoding for LLM Inference via KV Cache Translation | 2026-11-09 | 争议 | instructor/B | https://arxiv.org/abs/2611.11761 |
| 5.1 | `aws2026elasticache` | Announcing distributed KV caching for self-hosted LLMs with Amazon ElastiCache | 2026-11-18 | 争议 | debate/C | https://aws.amazon.com/blogs/database/announcing-distributed-kv-caching-for-self-hosted-llms-with-amazon-elasticache/ |
| 5.2 | `kumar2026specspec` | Speculative Speculative Decoding | 2026-03-03 | 争议 | instructor/B | https://arxiv.org/abs/2603.03251 |
| 5.2 | `xia2026relaxedspec` | A Practical Investigation of Training-free Relaxed Speculative Decoding | 2026-07-09 | 争议 | extension/B | https://arxiv.org/abs/2607.08690 |
| 5.3 | `zhou2026servingoptim` | Position: LLM Serving Needs Mathematical Optimization and Algorithmic Foundations, Not Just Heuristics | 2026-05-02 | 争议 | instructor/B | https://arxiv.org/abs/2605.01280 |
| 5.3 | `masood2026rapidserve` | RAPID-Serve: Resource-efficient and Accelerated P/D Intra-GPU Disaggregation | 2026-01-16 | 争议 | extension/B | https://arxiv.org/abs/2601.11822 |
| 5.4 | `eldenk2026uniference` | UNIFERENCE: A Discrete Event Simulation Framework for Developing Distributed AI Models | 2026-03-27 | 争议 | instructor/B | https://arxiv.org/abs/2603.26469 |
| 5.4 | `zhang2026basiskv` | BasisKV: Value Latents for Communication and Key Routing | 2026-11-02 | 争议 | extension/B | https://arxiv.org/abs/2611.02583 |
| 5.5 | `jiang2026kvsurvey` | Towards Efficient Large Language Model Serving: A Survey on System-Aware KV Cache Optimization | 2026-07-09 | 争议 | instructor/B | https://arxiv.org/abs/2607.08057 |
| 5.5 | `hua2026evoserve` | EvoServe: Evolving LLM Inference Serving Systems through Recursive Self-Improvement | 2026-12-16 | 争议 | extension/B | https://arxiv.org/abs/2612.27311 |
| 5.6 | `zou2026enerinfer` | EnerInfer: Energy-Aware On-Device LLM Inference | 2026-06-22 | 争议 | instructor/B | https://arxiv.org/abs/2606.23001 |
| 5.6 | `liu2026leanstream` | LeanStream: A Speculate-and-Refine Streaming Framework for Efficient on-Device LLM Inference | 2026-09-02 | 争议 | extension/B | https://arxiv.org/abs/2609.03079 |

## B.8 卷 6 前沿锚点（卷 6 RAG 与 Agent）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 6.1 | `upasani2026specprefill` | Cross-Family Speculative Prefill: Training-Free Long-Context Compression with Small Draft Models | 2026-03-03 | 争议 | instructor/B | https://arxiv.org/abs/2603.02631 |
| 6.1 | `tungsununtham2026effcomp` | EffComp: Efficient Prompt Compression via Hybrid Reinforcement & Supervised Learning | 2026-11-02 | 争议 | extension/B | https://arxiv.org/abs/2611.02766 |
| 6.2 | `mahabaduge2026sinhala` | Evaluating Sparse, Dense, and Hybrid Retrieval-Augmented Generation for Sinhala Question Answering | 2026-12-01 | 争议 | instructor/B | https://arxiv.org/abs/2612.01982 |
| 6.2 | `gunjal2026hybridscheme` | Hybrid Retrieval for Government Scheme Search in English and Marathi | 2026-11-19 | 争议 | extension/B | https://arxiv.org/abs/2611.26514 |
| 6.3 | `liu2026gpuanns` | GPU-Accelerated Algorithms for Graph Vector Search: Taxonomy, Empirical Study, and Research Directions | 2026-02-10 | 争议 | instructor/B | https://arxiv.org/abs/2602.16719 |
| 6.3 | `dabod2026rerankgate` | When Reranking Hurts: Uncertainty-Based Gating for Few-Shot Reranking | 2026-06-30 | 争议 | extension/B | https://arxiv.org/abs/2606.31087 |
| 6.4 | `jain2026cuer` | CUE-R: Beyond the Final Answer in Retrieval-Augmented Generation | 2026-04-07 | 争议 | instructor/B | https://arxiv.org/abs/2604.05467 |
| 6.4 | `leung2026citationverify` | Do You Need a Frontier Model as a Citation Verifier? Benchmarking Rubric LLMs for Deep-Research Source Attribution | 2026-07-09 | 争议 | extension/B | https://arxiv.org/abs/2607.08700 |
| 6.5 | `feng2026agentmodular` | Building LLM Agent Systems the Deep Learning Way: From Modular Design to Architecture Search | 2026-10-04 | 争议 | instructor/B | https://arxiv.org/abs/2610.04961 |
| 6.5 | `he2026mcpaudit` | Hybrid Analysis for Secure MCP Tool Use in LLM Agents | 2026-07-28 | 争议 | extension/B | https://arxiv.org/abs/2607.25297 |
| 6.6 | `bellibatlu2026audit` | Do Agent Benchmarks Do What They Say? An Executable-Contract Audit of Tool-Using Agent Environments | 2026-09-29 | 争议 | instructor/B | https://arxiv.org/abs/2609.37315 |
| 6.6 | `patel2026leaderboards` | Beyond Static Leaderboards: Predictive Validity for the Evaluation of LLM Agents | 2026-06-18 | 争议 | extension/B | https://arxiv.org/abs/2606.19704 |
| 6.7 | `liu2026longpibench` | LongPIBench: A Long-Context Benchmark for Prompt Injection | 2026-08-28 | 争议 | instructor/B | https://arxiv.org/abs/2608.28411 |
| 6.7 | `kurakin2026agentswarm` | Scaling Adaptive Prompt Injection Attacks with Agent Swarms | 2026-11-09 | 争议 | extension/B | https://arxiv.org/abs/2611.11861 |

## B.9 卷 7 前沿锚点（卷 7 多模态）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 7.3 | `clemente2026coupledguidance` | Coupled Guidance for Flow Matching | 2026-10-29 | 争议 | instructor/B | https://arxiv.org/abs/2610.40109 |
| 7.3 | `su2025flowkl` | On Flow Matching KL Divergence | 2025-11-07 | 争议 | extension/B | https://arxiv.org/abs/2511.05480 |
| 7.4 | `wu2026qwenimageflash` | Qwen-Image-Flash: Rethinking the Training Recipe for Few-Step Distillation | 2026-06-02 | 争议 | instructor/B | https://arxiv.org/abs/2606.03746 |
| 7.4 | `wen2026fourstep` | Four-Step Text-Bearing Image Generation via Distillation with Local Response Regularization and Teacher-Guided Training | 2026-11-09 | 争议 | extension/B | https://arxiv.org/abs/2611.12042 |
| 7.5 | `gong2026mosstokenizer` | MOSS-Audio-Tokenizer: Scaling Audio Tokenizers for Future Audio Foundation Models | 2026-02-11 | 争议 | instructor/B | https://arxiv.org/abs/2602.10934 |
| 7.5 | `eom2026siamctc` | SiamCTC: Learning Speech Representations through Monotonic Temporal Alignment | 2026-06-01 | 争议 | extension/B | https://arxiv.org/abs/2606.02220 |
| 7.6 | `li2026knowhal` | KnowHal: A Knowledge-Driven Benchmark for Comprehensive Multimodal Hallucination Evaluation | 2026-08-04 | 争议 | instructor/B | https://arxiv.org/abs/2608.03782 |
| 7.6 | `lu2026vtkbench` | VTK-Bench: A Diagnostic Benchmark for Distinguishing Language Priors and Text Modal Bias in Visual Language Models | 2026-11-25 | 争议 | extension/B | https://arxiv.org/abs/2611.33725 |
| 7.1 | `hernandez2026vitexplainer` | ViT-Explainer: An Interactive Walkthrough of the Vision Transformer Pipeline | 2026-04-02 | 争议 | instructor/B | https://arxiv.org/abs/2604.02182 |
| 7.1 | `alam2026spatialblindspot` | The Spatial Blindspot of Vision-Language Models | 2026-01-15 | 争议 | extension/B | https://arxiv.org/abs/2601.09954 |
| 7.2 | `s2026wheretolook` | Where To Look? : Causal Tracing of Vision Encoders in VLM | 2026-08-11 | 争议 | instructor/B | https://arxiv.org/abs/2608.10758 |
| 7.2 | `kim2026integral` | Let Vision-Language Models Generate Images through Their Representations | 2026-11-23 | 争议 | extension/B | https://arxiv.org/abs/2611.31237 |

## B.10 卷 8 前沿锚点（卷 8 评测、可解释与安全）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 8.1 | `lbath2026trace` | A Randomized Framework for Validating Benchmark Contamination Claims | 2026-12-08 | 争议 | debate/B | https://arxiv.org/abs/2612.13256 |
| 8.1 | `schaeffer2026contamination` | Quantifying the Effect of Test Set Contamination on Generative Evaluations | 2026-01-07 | 争议 | extension/B | https://arxiv.org/abs/2601.04301 |
| 8.1 | `aiindex2026` | The AI Index 2026 Annual Report (Chapter 2: Technical Performance) | 2026-04-13 | 共识 | instructor/C | https://hai.stanford.edu/assets/files/ai_index_report_2026_chapter_2_technical.pdf |
| 8.2 | `anglin2026nestedci` | Estimating Uncertainty in Classifier Performance with Applications to Large Language Models and Nested Data | 2026-06-24 | 共识 | instructor/B | https://arxiv.org/abs/2606.26422 |
| 8.2 | `perezgonzalez2026severity` | Severity, Tests, Confidence Intervals, and Power Intervals | 2026-12-07 | 争议 | extension/B | https://arxiv.org/abs/2612.12103 |
| 8.3 | `zhang2026ratercentral` | Auditing Multimodal LLM Raters: Central Tendency Bias in Clinical Ordinal Scoring | 2026-05-11 | 共识 | instructor/B | https://arxiv.org/abs/2605.16386 |
| 8.3 | `sargent2026pprank` | Prediction-Powered LLM Ranking with Adaptively Collected Human Feedback | 2026-11-09 | 争议 | extension/B | https://arxiv.org/abs/2611.13186 |
| 8.4 | `ma2026planpatching` | Where's the Plan? Locating Latent Planning in Language Models with Lightweight Mechanistic Interventions | 2026-05-08 | 争议 | instructor/B | https://arxiv.org/abs/2605.07984 |
| 8.4 | `jorgensen2026saesteer` | Steering LLMs? Actually, Sparse Autoencoders can outperform simple baselines | 2026-05-29 | 争议 | extension/B | https://arxiv.org/abs/2605.31183 |
| 8.5 | `deng2026personateaming` | PersonaTeaming: Supporting Persona-Driven Red-Teaming for Generative AI | 2026-05-07 | 共识 | instructor/B | https://arxiv.org/abs/2605.05682 |
| 8.5 | `yuan2026agenticred` | AgenticRed: Evolving Agentic Systems for Red-Teaming | 2026-01-20 | 争议 | extension/B | https://arxiv.org/abs/2601.13518 |
| 8.6 | `sajith2026dfmu` | DFMU: Data-Frugal Machine Unlearning | 2026-06-24 | 争议 | extension/B | https://arxiv.org/abs/2606.25410 |
| 8.6 | `gaucher2026robustmia` | A Simple Presentation of Robust Membership Inference Attacks | 2026-10-27 | 争议 | instructor/B | https://arxiv.org/abs/2610.36458 |
| 8.7 | `iyer2025semanticgrading` | Towards Transparent AI Grading: Semantic Entropy as a Signal for Human-AI Disagreement | 2025-08-06 | 共识 | instructor/B | https://arxiv.org/abs/2508.04105 |
| 8.7 | `lin2026fase` | FASE: Fast Adaptive Semantic Entropy for Code Quality | 2026-06-08 | 争议 | extension/B | https://arxiv.org/abs/2606.09800 |

## B.11 卷 9 前沿锚点（卷 9 行业与前沿：风控、对抗、代码、科学、开放问题与可复现）

| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |
|---|---|---|---|---|---|---|
| 9.1 | `cortes2026deferral` | Optimized Deferral for Imbalanced Settings | 2026-04-30 | 共识 | instructor/B | https://arxiv.org/abs/2604.27723 |
| 9.1 | `kothandaraman2026paar` | Resource-Bounded Adaptive AI for Fraud Detection: Prevalence-Aware Retraining under Delayed Supervision | 2026-12-12 | 争议 | extension/B | https://arxiv.org/abs/2612.19729 |
| 9.2 | `shportko2026paraphrase` | Paraphrasing Attack Resilience of Various AI-Generated Text Detection Methods | 2026-05-14 | 争议 | instructor/B | https://arxiv.org/abs/2605.14240 |
| 9.2 | `koike2025detectormia` | Machine Text Detectors are Membership Inference Attacks | 2025-10-22 | 争议 | extension/B | https://arxiv.org/abs/2510.19492 |
| 9.3 | `barakat2026passk` | Prompt Interference in LLM Post-Training: Why Pass@k Optimization Can Degrade Pass@1 | 2026-02-24 | 争议 | instructor/B | https://arxiv.org/abs/2602.21189 |
| 9.3 | `zhao2026cgmia` | Keep Evaluation Fair: Detecting Data Leakage in Code Generation Benchmarks via Membership Inference Attacks | 2026-09-09 | 争议 | extension/B | https://arxiv.org/abs/2609.09865 |
| 9.4 | `xu2025patternaware` | Learning How to Use Tools, Not Just When: Pattern-Aware Tool-Integrated Reasoning | 2025-09-27 | 争议 | instructor/B | https://arxiv.org/abs/2509.23292 |
| 9.4 | `hsiang2026leandojov2` | LeanDojo-v2: A Comprehensive Library for AI-Assisted Theorem Proving in Lean | 2026-11-06 | 共识 | extension/B | https://arxiv.org/abs/2611.09048 |
| 9.5 | `velasco2026ttcgame` | Test-Time Compute Games | 2026-01-29 | 争议 | instructor/B | https://arxiv.org/abs/2601.21839 |
| 9.5 | `chen2026worldmodelroadmap` | A Definition and Roadmap for World Models | 2026-07-07 | 争议 | extension/B | https://arxiv.org/abs/2607.06401 |
| 9.6 | `xu2026scalingrepro` | Scaling Reproducibility: An AI-Assisted Workflow for Large-Scale Replication and Reanalysis | 2026-02-17 | 争议 | instructor/B | https://arxiv.org/abs/2602.16733 |
| 9.6 | `coakley2026openairepro` | The Shift Toward Open and Reproducible AI Research | 2026-06-15 | 争议 | extension/B | https://arxiv.org/abs/2606.16974 |

## B.3 跨章共用经典（主属章速查）

| 经典 | bibkey（如入库） | 主属章 | 其它引用章 |
|---|---|---|---|
| Attention Is All You Need (2017) | `vaswani2017attention` | 1.3 | 3.2、3.3、5.2、7.1、8.4 |
| Chinchilla Scaling Laws (2022) | `hoffmann2022chinchilla` | 2.7 | 3.6、5.4 |
| BPE (2016) | `sennrich2016bpe` | 1.2 | 7.6、9.3 |
| RAG (2020) | `lewis2020rag` | 6.2 | 6.4、8.3 |
| DP/DPO/PPO (2017–2023) | `rafailov2023dpo` 等 | 4.3 | 4.4、6.6 |
| pass@k / Codex (2021) | `chen2021codex` | 8.2 | 9.3、H.2 |
| Chain-of-thought (2022) | `wei2022cot` | 4.4 | 6.6、9.5 |
| SAE / dictionary learning (2023) | `cunningham2023sae` | 8.4 | 8.7 |

总计 **67** 章、**134** 条前沿锚点，去重后 **133** 篇唯一作品、**133** 个唯一 bibkey；同文异键重复数：**0**；跨章同键引用：**1** 处（主属优先章已在表中先出现；9.5 复用 4.5 主属的 `velasco2026ttcgame`）。
若同一作品需在多章出现，其它章只保留作者（年份）·题名并在章末“前沿锚点”注明主属章，不再占用该章 2 条锚点名额。

## B.4 维护流程

1. 新锚点先写入 `frontier/new_anchors_bXX.json`（字段：chapter、bibkey、title、authors、published、venue、url、retrieved_at、evidence_tier、kind、status、reading、relation、verified_at、verified_by）。
2. 运行 `python tools/register_anchors.py frontier/new_anchors_bXX.json` 登记 `anchors.yaml`、`coverage.yaml` 与 `papers/bibliography.bib`。
3. 先跑 `python tools/lint_frontier.py --chapter X`，再重跑本脚生成附录 B；所有计数以本页面与 JSON 元数据为准。
