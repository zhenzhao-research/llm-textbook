# 领域数据锚点三档资源分诊表（B52）

> 对象：剩余 30 条 `needs_domain_data` 锚点（均为 `literature_anchor_not_in_lab`）。分档只表示进入 Lab 的资源门槛，不表示论文质量、重要性或已完成验证。

## 1. 档位定义与统计

| 档位 | 标签 | 条数 | 含义 | 下一步 |
|---|---|---:|---|---|
| `public_small_probe` | 公开小数据集可试点 | 0 | 只需公开小规模数据与 CPU 代码，无需预训练模型权重或私有数据。 | 先核验公开数据许可与体量并写数据卡，再做机制试点；未核实前只写候选。 |
| `needs_open_model` | 需开源预训练模型/权重 | 18 | 数据可公开，但机制验证需要加载开源模型权重、生成器或检索/嵌入模型；CPU 可能慢跑或需 GPU。 | 先核实模型许可、体量与 CPU 可行性；优先选小模型做明确标注的机制切面。 |
| `needs_private_or_large` | 需私有、受控或大规模数据/算力 | 12 | 依赖私有/敏感数据、人工评分、大规模语料/训练算力或高门槛工具链。 | 保留文献锚点；等有许可数据或算力预算再评估，不用合成结果冒充领域证据。 |

合计 30 条 / 30 个唯一 bibkey。B47 已把 `liu2026longpibench` 用公开数据试点移入 Lab，B48 已把 `patel2026leaderboards` 用 CODS 2025 公开榜单切片移入 Lab，B49 已把 `nema2026compression` 用 SmolLM2-135M + WikiText-2 节选移入 Lab；其余锚点分档与下一步均为作者单人机械归类，无第二人复核。

## 2. 逐条分诊

| 章 | 锚点 ID | 档位 | 标题 | 所需资源 | 下一步 |
|---|---|---|---|---|---|
| 2.1 | `ryan2026generative` | `needs_private_or_large` | Generative Curation Yields Bigger and Better Data for Pretraining LLMs | 生成式数据策展用于 LLM 预训练；需要大规模预训练语料与训练算力 | 保留文献锚点；等有许可预训练语料与小模型训练预算再评估 |
| 2.1 | `vanoort2026gptnl` | `needs_private_or_large` | GPT-NL Public Corpus: A Permissively Licensed, Dutch-First Dataset fo… | GPT-NL 荷兰语公开语料规模大且需核实许可与快照大小 | 先核实许可、体量与下载可行性，再决定是否做纯语料统计切面 |
| 3.5 | `mishra2026pruningfragility` | `needs_open_model` | The Fragility of Reasoning-Importance Attribution for Pruning Languag… | 推理重要性归因用于剪枝；需开源 LM 与推理 benchmark | 选开源小模型与短推理集做归因重排稳定性切面，不声称论文全量 |
| 4.1 | `huang2026tessy` | `needs_private_or_large` | How to Fine-Tune a Reasoning Model? A Teacher-Student Cooperation Fra… | 教师-学生协作微调推理模型；需要多个模型微调与训练算力 | 保留文献；等有训练算力预算再评估 |
| 4.1 | `necula2026quality` | `needs_private_or_large` | "High-Quality" Data for Early-Stage Instruction Tuning: An Empirical … | 高质量指令数据对早期指令微调的影响；需指令数据与微调算力 | 可先核验公开指令集许可，但训练需 GPU 或预算，暂不试点 |
| 6.1 | `upasani2026specprefill` | `needs_open_model` | Cross-Family Speculative Prefill: Training-Free Long-Context Compress… | 跨家族 speculative prefill 长上下文压缩；需多个开源长上下文 LLM | 等可加载至少两个开源长上下文模型并评估 CPU 成本后再做 |
| 6.1 | `tungsununtham2026effcomp` | `needs_private_or_large` | EffComp: Efficient Prompt Compression via Hybrid Reinforcement & Supe… | 混合强化与监督的提示压缩器训练；需训练算力与 LLM | 保留文献；不把推理启发式写成 RL 压缩器结果 |
| 6.2 | `mahabaduge2026sinhala` | `needs_open_model` | Evaluating Sparse, Dense, and Hybrid Retrieval-Augmented Generation f… | 僧伽罗语稀疏/稠密/混合 RAG；需僧伽罗语语料与检索/生成模型 | 先核验公开僧伽罗语语料；模型可先用多语言小模型做检索切面 |
| 6.2 | `gunjal2026hybridscheme` | `needs_private_or_large` | Hybrid Retrieval for Government Scheme Search in English and Marathi | 英语与马拉地语政府方案检索；语料许可未核验且需多语言检索模型 | 先核验政府语料许可与可得性；暂不试点 |
| 6.4 | `jain2026cuer` | `needs_open_model` | CUE-R: Beyond the Final Answer in Retrieval-Augmented Generation | RAG 过程评估（不止最终答案）；需 LLM 生成轨迹与标注数据 | 先核验论文数据公开性；可用开源小模型跑少量轨迹 |
| 6.4 | `leung2026citationverify` | `needs_open_model` | Do You Need a Frontier Model as a Citation Verifier? Benchmarking Rub… | 引用核验器基准；需引用核验数据与模型评测 | 核验公开数据与轻量模型，先做规则或小模型切面 |
| 6.7 | `kurakin2026agentswarm` | `needs_open_model` | Scaling Adaptive Prompt Injection Attacks with Agent Swarms | 自适应提示注入多智能体攻击；需攻击、目标与裁判 LLM | 用开源小模型做有限轮次机制切面，不声称攻击 SOTA |
| 7.5 | `gong2026mosstokenizer` | `needs_private_or_large` | MOSS-Audio-Tokenizer: Scaling Audio Tokenizers for Future Audio Found… | 音频 tokenizer 扩展；需大规模音频语料与训练算力 | 保留文献；不把文本 tokenizer 结果冒充音频 tokenizer |
| 7.5 | `eom2026siamctc` | `needs_private_or_large` | SiamCTC: Learning Speech Representations through Monotonic Temporal A… | 语音表示单调时间对齐；需语音语料与训练算力 | 保留文献 |
| 7.6 | `li2026knowhal` | `needs_open_model` | KnowHal: A Knowledge-Driven Benchmark for Comprehensive Multimodal Ha… | 知识驱动多模态幻觉基准；需公开基准数据与 VLM 推理 | 先核验基准公开性；开源小 VLM 可跑子集 |
| 7.6 | `lu2026vtkbench` | `needs_open_model` | VTK-Bench: A Diagnostic Benchmark for Distinguishing Language Priors … | 语言先验诊断基准；需基准数据与 VLM 推理 | 核验数据许可，子集加开源小 VLM |
| 7.1 | `hernandez2026vitexplainer` | `needs_open_model` | ViT-Explainer: An Interactive Walkthrough of the Vision Transformer P… | ViT 交互解释；需开源 ViT 权重与图像样例 | 可加载小 ViT 做解释演示切面，CPU 可行但非论文全量 |
| 7.1 | `alam2026spatialblindspot` | `needs_open_model` | The Spatial Blindspot of Vision-Language Models | VLM 空间盲区；需开源 VLM 权重与空间问答样例 | 需能跑 VLM 的权重与算力；CPU 仅可做极小模型演示 |
| 7.2 | `s2026wheretolook` | `needs_open_model` | Where To Look? : Causal Tracing of Vision Encoders in VLM | VLM 视觉编码器因果追踪；需 VLM 权重与干预实验 | 保留文献；待有可跑的小 VLM 与算力 |
| 7.2 | `kim2026integral` | `needs_open_model` | Let Vision-Language Models Generate Images through Their Representati… | VLM 表示生成图像；需 VLM 与图像生成模型 | 保留文献；需生成模型权重与算力 |
| 8.3 | `zhang2026ratercentral` | `needs_private_or_large` | Auditing Multimodal LLM Raters: Central Tendency Bias in Clinical Ord… | 临床有序评估 MLLM 评分者中心趋势偏差；涉及临床评分数据（私有或敏感） | 无授权不碰临床数据；保留文献锚点 |
| 8.4 | `ma2026planpatching` | `needs_open_model` | Where's the Plan? Locating Latent Planning in Language Models with Li… | 定位 LLM 潜在规划（线性探针）；需开源 LLM 与规划数据集 | 可用小 LM 加公开或合成规划集做探针稳定性切面 |
| 8.5 | `deng2026personateaming` | `needs_open_model` | PersonaTeaming: Supporting Persona-Driven Red-Teaming for Generative … | Persona 驱动红队；需生成模型与人类或模拟评审数据 | 用开源小模型做 persona 提示多样性切面，不声称人评 |
| 8.5 | `yuan2026agenticred` | `needs_open_model` | AgenticRed: Evolving Agentic Systems for Red-Teaming | 演化式 agent 红队；需攻击与目标 LLM | 开源小模型有限轮次机制切面 |
| 8.7 | `iyer2025semanticgrading` | `needs_open_model` | Towards Transparent AI Grading: Semantic Entropy as a Signal for Huma… | 语义熵预测人工评分分歧；需 ASAP-SAS 与多次 LLM 生成或蕴含模型 | 核验 ASAP-SAS 许可；小 NLI 模型加小 LM 做子集 |
| 8.7 | `lin2026fase` | `needs_open_model` | FASE: Fast Adaptive Semantic Entropy for Code Quality | 代码质量快速自适应语义熵；需代码 LM 与代码数据集 | 需代码 LM；保留文献 |
| 9.3 | `zhao2026cgmia` | `needs_open_model` | Keep Evaluation Fair: Detecting Data Leakage in Code Generation Bench… | 代码生成 benchmark 数据泄漏成员推断；需代码生成模型与 HumanEval 类数据 | HumanEval 公开可访问已核实；需先选开源小代码模型 |
| 9.4 | `hsiang2026leandojov2` | `needs_private_or_large` | LeanDojo-v2: A Comprehensive Library for AI-Assisted Theorem Proving … | LeanDojo-v2 定理证明库；需 Lean 工具链、证明语料与模型或算力 | 保留文献；工具链与算力门槛高 |
| 9.6 | `xu2026scalingrepro` | `needs_private_or_large` | Scaling Reproducibility: An AI-Assisted Workflow for Large-Scale Repl… | AI 辅助大规模复制 384 篇政治学论文；需论文全文或数据与人工复核成本 | 保留文献；数据与复核成本高 |
| 9.6 | `coakley2026openairepro` | `needs_private_or_large` | The Shift Toward Open and Reproducible AI Research | AI 会议十年论文开放与复现统计；需大规模文献元数据集 | 可考虑 OpenAlex 公开元数据，但体量大且偏描述统计；保留观察 |
