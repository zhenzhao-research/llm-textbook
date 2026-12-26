# 前沿文献锚点逐条分诊表（B52 剩余未进 Lab）

> 对象：未进 Lab 的 50 行文献锚点（50 个唯一 bibkey）。本表只做分诊与下一步建议，不把候选写成已验证。

## 1. 分诊类别

| 类别 | 标签 | 含义 | 下一步 |
|---|---|---|---|
| `cpu_probe_candidate` | 可 CPU 最小验证候选 | 论文机制可在 CPU 上用合成/解析小模型做切面验证，当前尚未实现。 | 按“单机制、显式假设、边界声明”三要素补最小探针，放进 labs/frontier/。 |
| `needs_domain_data` | 需领域数据/真实模型 | 需要真实语料、公开基准、预训练模型或人工评分数据，当前仓库不具备。 | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| `needs_hardware_or_cluster` | 需真实硬件/集群/线上系统 | 需要 GPU、集群、端侧设备或线上服务环境；按用户 B39/B40 口径可不计入指标。 | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| `survey_or_position` | 综述/立场/报告，不做直接探针 | 论文本身是综述、立场文、路线图或行业报告，没有可独立复算的核心机制。 | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |

统计：`cpu_probe_candidate` 0、`needs_domain_data` 30、`needs_hardware_or_cluster` 15、`survey_or_position` 5。

领域数据三档分诊：`public_small_probe` 0、`needs_open_model` 18、`needs_private_or_large` 12（逐条见 `frontier/DOMAIN_DATA_TRIAGE.md`）。

## 2. 逐条分诊

| 章 | 锚点 ID | 类别 | 领域数据档位 | 标题 | 下一步 |
|---|---|---|---|---|---|
| 1.3 | `lai2026msa2` | `needs_hardware_or_cluster` | — | MiniMax Sparse Attention 2: Hardware-Efficient Long-Context Modeling … | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 1.7 | `wang2026decoding` | `survey_or_position` | — | Beyond Tokens: A Survey on Decoding Methods for Large Language and Vi… | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |
| 5.1 | `li2026atrium` | `needs_hardware_or_cluster` | — | Atrium: Toward Oracle-Level KV Cache Management | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 5.1 | `behnam2026bridgekv` | `needs_hardware_or_cluster` | — | BridgeKV: Large-Model Prefill and Small-Model Decoding for LLM Infere… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 5.1 | `aws2026elasticache` | `needs_hardware_or_cluster` | — | Announcing distributed KV caching for self-hosted LLMs with Amazon El… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 8.1 | `aiindex2026` | `survey_or_position` | — | The AI Index 2026 Annual Report (Chapter 2: Technical Performance) | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |
| 2.1 | `ryan2026generative` | `needs_domain_data` | `needs_private_or_large` | Generative Curation Yields Bigger and Better Data for Pretraining LLMs | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 2.1 | `vanoort2026gptnl` | `needs_domain_data` | `needs_private_or_large` | GPT-NL Public Corpus: A Permissively Licensed, Dutch-First Dataset fo… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 2.3 | `xu2026datastrategies` | `survey_or_position` | — | Data Strategies for Large Language Models: A Unified Perspective on t… | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |
| 2.6 | `wang2026vescalefsdp` | `needs_hardware_or_cluster` | — | veScale-FSDP: Flexible and High-Performance FSDP at Scale | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 2.6 | `fan2026gtp` | `needs_hardware_or_cluster` | — | Generalized Tensor Parallelism: Powering Trillion-Parameter LLM Train… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 3.1 | `li2026slicingmoe` | `needs_hardware_or_cluster` | — | Slicing and Dicing: Configuring Optimal Mixtures of Experts | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 3.5 | `mishra2026pruningfragility` | `needs_domain_data` | `needs_open_model` | The Fragility of Reasoning-Importance Attribution for Pruning Languag… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 4.1 | `huang2026tessy` | `needs_domain_data` | `needs_private_or_large` | How to Fine-Tune a Reasoning Model? A Teacher-Student Cooperation Fra… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 4.1 | `necula2026quality` | `needs_domain_data` | `needs_private_or_large` | "High-Quality" Data for Early-Stage Instruction Tuning: An Empirical … | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 5.3 | `masood2026rapidserve` | `needs_hardware_or_cluster` | — | RAPID-Serve: Resource-efficient and Accelerated P/D Intra-GPU Disaggr… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 5.4 | `zhang2026basiskv` | `needs_hardware_or_cluster` | — | BasisKV: Value Latents for Communication and Key Routing | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 5.5 | `jiang2026kvsurvey` | `survey_or_position` | — | Towards Efficient Large Language Model Serving: A Survey on System-Aw… | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |
| 5.5 | `hua2026evoserve` | `needs_hardware_or_cluster` | — | EvoServe: Evolving LLM Inference Serving Systems through Recursive Se… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 5.6 | `zou2026enerinfer` | `needs_hardware_or_cluster` | — | EnerInfer: Energy-Aware On-Device LLM Inference | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 5.6 | `liu2026leanstream` | `needs_hardware_or_cluster` | — | LeanStream: A Speculate-and-Refine Streaming Framework for Efficient … | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 6.1 | `upasani2026specprefill` | `needs_domain_data` | `needs_open_model` | Cross-Family Speculative Prefill: Training-Free Long-Context Compress… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 6.1 | `tungsununtham2026effcomp` | `needs_domain_data` | `needs_private_or_large` | EffComp: Efficient Prompt Compression via Hybrid Reinforcement & Supe… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 6.2 | `mahabaduge2026sinhala` | `needs_domain_data` | `needs_open_model` | Evaluating Sparse, Dense, and Hybrid Retrieval-Augmented Generation f… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 6.2 | `gunjal2026hybridscheme` | `needs_domain_data` | `needs_private_or_large` | Hybrid Retrieval for Government Scheme Search in English and Marathi | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 6.3 | `liu2026gpuanns` | `needs_hardware_or_cluster` | — | GPU-Accelerated Algorithms for Graph Vector Search: Taxonomy, Empiric… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 6.4 | `jain2026cuer` | `needs_domain_data` | `needs_open_model` | CUE-R: Beyond the Final Answer in Retrieval-Augmented Generation | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 6.4 | `leung2026citationverify` | `needs_domain_data` | `needs_open_model` | Do You Need a Frontier Model as a Citation Verifier? Benchmarking Rub… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 6.7 | `kurakin2026agentswarm` | `needs_domain_data` | `needs_open_model` | Scaling Adaptive Prompt Injection Attacks with Agent Swarms | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.4 | `wu2026qwenimageflash` | `needs_hardware_or_cluster` | — | Qwen-Image-Flash: Rethinking the Training Recipe for Few-Step Distill… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 7.4 | `wen2026fourstep` | `needs_hardware_or_cluster` | — | Four-Step Text-Bearing Image Generation via Distillation with Local R… | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| 7.5 | `gong2026mosstokenizer` | `needs_domain_data` | `needs_private_or_large` | MOSS-Audio-Tokenizer: Scaling Audio Tokenizers for Future Audio Found… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.5 | `eom2026siamctc` | `needs_domain_data` | `needs_private_or_large` | SiamCTC: Learning Speech Representations through Monotonic Temporal A… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.6 | `li2026knowhal` | `needs_domain_data` | `needs_open_model` | KnowHal: A Knowledge-Driven Benchmark for Comprehensive Multimodal Ha… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.6 | `lu2026vtkbench` | `needs_domain_data` | `needs_open_model` | VTK-Bench: A Diagnostic Benchmark for Distinguishing Language Priors … | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.1 | `hernandez2026vitexplainer` | `needs_domain_data` | `needs_open_model` | ViT-Explainer: An Interactive Walkthrough of the Vision Transformer P… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.1 | `alam2026spatialblindspot` | `needs_domain_data` | `needs_open_model` | The Spatial Blindspot of Vision-Language Models | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.2 | `s2026wheretolook` | `needs_domain_data` | `needs_open_model` | Where To Look? : Causal Tracing of Vision Encoders in VLM | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 7.2 | `kim2026integral` | `needs_domain_data` | `needs_open_model` | Let Vision-Language Models Generate Images through Their Representati… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 8.3 | `zhang2026ratercentral` | `needs_domain_data` | `needs_private_or_large` | Auditing Multimodal LLM Raters: Central Tendency Bias in Clinical Ord… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 8.4 | `ma2026planpatching` | `needs_domain_data` | `needs_open_model` | Where's the Plan? Locating Latent Planning in Language Models with Li… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 8.5 | `deng2026personateaming` | `needs_domain_data` | `needs_open_model` | PersonaTeaming: Supporting Persona-Driven Red-Teaming for Generative … | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 8.5 | `yuan2026agenticred` | `needs_domain_data` | `needs_open_model` | AgenticRed: Evolving Agentic Systems for Red-Teaming | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 8.7 | `iyer2025semanticgrading` | `needs_domain_data` | `needs_open_model` | Towards Transparent AI Grading: Semantic Entropy as a Signal for Huma… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 8.7 | `lin2026fase` | `needs_domain_data` | `needs_open_model` | FASE: Fast Adaptive Semantic Entropy for Code Quality | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 9.3 | `zhao2026cgmia` | `needs_domain_data` | `needs_open_model` | Keep Evaluation Fair: Detecting Data Leakage in Code Generation Bench… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 9.4 | `hsiang2026leandojov2` | `needs_domain_data` | `needs_private_or_large` | LeanDojo-v2: A Comprehensive Library for AI-Assisted Theorem Proving … | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 9.5 | `chen2026worldmodelroadmap` | `survey_or_position` | — | A Definition and Roadmap for World Models | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |
| 9.6 | `xu2026scalingrepro` | `needs_domain_data` | `needs_private_or_large` | Scaling Reproducibility: An AI-Assisted Workflow for Large-Scale Repl… | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| 9.6 | `coakley2026openairepro` | `needs_domain_data` | `needs_private_or_large` | The Shift Toward Open and Reproducible AI Research | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
