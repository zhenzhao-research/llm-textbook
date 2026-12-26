# 卷 2 前沿快照（v2.3）— 预训练数据与目标

## 版头

- 截至日期：2026-12
- 负责人：卷 2 责任人（B1.4 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-06-23（2.1–2.8：2.7 为 FAST 90 天、其余为 STABLE 180 天窗口）
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 2.1 预训练数据全景：`ryan2026generative`（arXiv:2612.02061，2026-12-01，B）提出 GC-LLM 与 GC-Cascade，把 HTML 正文抽取/过滤交给自然语言规范驱动的 LLM，固定 Common Crawl 池产出相对 DCLM 13.5×、Nemotron-CC 1.3× token，蒸馏筛选器与 LLM 决策一致率 94.6%，并构建 17.1T token 的 Atlantic-CC；`vanoort2026gptnl`（LREC 2026 接收，arXiv:2604.00920，2026-04-01，A）发布 21 个荷兰语集合 36B token 的宽松许可语料，另附 207B 英文、232B 代码与 48B 德/丹语材料，全部以 CC-BY 再分发。
- 2.2 数据清洗与去重：`spiesberger2026softcontam`（arXiv:2602.12413，v1 2026-02-12 / v2 2026-11-07，B）报告 Olmo 3 后训练语料含 CodeForces 测试集 76% 题目、MBPP 100% 题目的语义重复（SemDs），软污染在留出项上最多提升 22pp、现实污染率 10–11pp，但只是同基准浅层泛化；`wang2026subdoc`（arXiv:2608.03089，2026-08-04，B）把子文档重复检测与副本保留解耦，按频率/长度分配自适应副本预算，在 FineWeb-Edu 与含代码网页语料上所评设置整体最佳。
- 2.3 数据配比与课程：`wen2026dataschedules`（arXiv:2610.29348，v1 2026-10-21 / v2 2026-10-28，B）显示 PT→MT 数据调度与学习率调度耦合：学习率全程衰减时提前混入 MT 更好，恒定学习率时结论反转，且宜在 MT 数据进入后才衰减学习率；`xu2026datastrategies`（arXiv:2610.21681，2026-10-15，B）把数据策略统一为预算分配政策，按决策粒度、模型依赖与时间自适应性分类，指出细粒度策略成本高、跨尺度迁移证据有限。
- 2.4 预训练目标与训练范式：`vonarx2026memfim`（arXiv:2605.22981，2026-05-21，B，MemFM @ ICML 2026 接收）对照 FIM 与 LTR 的记忆化动力学，报告 FIM 更常恢复短/部分匹配片段、LTR 更常对长精确续写给高置信，FIM 逐字提取随重复近似线性增长，原生 FIM 探针显示后缀上下文不足、回忆仍强依赖前缀；`teoh2026mtp`（arXiv:2610.38331，v1 2026-10-28 / v2 2026-11-23，B，单作者预印本）将标准 MTP 交叉熵梯度分解为 KL 自蒸馏项与低 SNR 残差，称残差在共享输出头时与 NTP/多 token 学习冲突并随规模放大，提出 straight-through 梯度路由恢复 KL 梯度。
- 2.5 优化动力学与训练稳定性：`naganuma2026schedules`（arXiv:2603.10301，v1 2026-03-11 / v2 2026-03-12，B）用参数化调度族搜索并分离 base LR，在线性回归、CIFAR-10、Wikitext103 上发现 warmup 与 decay 是稳健特征，但常见 schedule family 在这些负载上并非最优、形状依赖其他优化超参；`li2026weightnorm`（arXiv:2607.21005，v1 2026-07-23 / v3 2026-12-12，B，AAAI 接收论文的扩展版本）提出 weight-norm criticality：归一化引入尺度不变分量，weight decay 持续缩小其范数，decay 增大时范数趋零、尖锐度上升并触发 loss spikes。
- 2.6 分布式训练系统：`wang2026vescalefsdp`（arXiv:2602.22437，v1 2026-02-25 / v3 2026-04-21，B）指出现有 FSDP 固定 element/row 分片与 block 结构计算（block 量化、Shampoo/Muon）不兼容，提出 RaggedShard 与结构感知规划实现零拷贝 FSDP 通信、原生支持 block-wise 量化与非逐元素优化器，摘要报告吞吐 +5%–66%、显存 -16%–30%，扩展到数万 GPU；`fan2026gtp`（arXiv:2611.32057，v1 2026-11-24 / v2 2026-12-01，B，40 页/22 图）把 DP/TP/SP/CP/FSDP 统一为 generalized tensor parallelism 特例：每层参数与激活均可分区、使用时 all-gather 重建，GTP 中参数 all-gather 是 GEMM 输入的可选预处理而 FSDP 通常在整 block 前 all-gather，摘要称支撑万亿参数、10+ EFLOP/s。
- 2.7 Scaling Laws：`qin2026cdscaling`（arXiv:2607.25271，2026-07-28，B）提出 Compute-Data scaling laws 与 token 有效性 η，在 Dolma-3、14M–600M 参数上拟合发现 η 依赖模型大小、tokens/参数比与派生数据量并饱和，把训练分为 compute-bound/data-bound/model-bound 三区；`roberts2026tt2`（arXiv:2604.01411，2026-04-01，B）提出 Train-to-Test scaling laws，联合优化模型大小、训练 token 与 test-time 采样数，摘要报告八个下游任务上计入推理成本后最优点移向显著 overtraining 区域且经后训练仍保留。
- 2.8 长上下文与上下文学习：`lin2026needle`（arXiv:2601.20276，2026-01-28，B）用 EMB-S 把证据访问与端到端 QA 解耦，在 64K–326M token 阶梯上报告良性 NIAH 饱和的系统在语义干扰下证据访问显著退化；`chen2026iclhallucination`（arXiv:2611.24000，2026-11-18，B，25 页/6 图）以“动态上下文中的功能角色”分析 ICL 与上下文外幻觉，发现角色信息可在内部被表示却不稳定约束输出，提出一阶角色效应分解与阈值式交互。
- 本卷 2.1–2.8 共 16 条锚点（每章 2 条，均为 A/B 级：2.1 含 1 条 A 级会议 + 1 条 B 级预印本，其余 15 条为 B 级预印本）；全部在 18 个月窗口内，且 16 条都在 12 个月窗口内（核对日 2026-12-25；18m: 2025-06-25..2026-12-25，12m: 2025-12-25..2026-12-25）。

## 3 个争议

1. **数据整理、污染检测与配比能否用更复杂/生成式/联合策略稳定获益**：`ryan2026generative` 用 LLM 按规范从 HTML 抽取/过滤，报出更高 token 产出与 bpb 改善；反方担忧 LLM 推理成本、规范敏感性、蒸馏级联的分布偏差与输出许可/污染不可审计。`spiesberger2026softcontam` 显示语义重复可绕过字符去重并抬高同基准分数，`wang2026subdoc` 挑战“每组只留一篇”主张按频率/长度保留副本预算；`wen2026dataschedules` 发现配比/数据调度结论随学习率调度反转，`xu2026datastrategies` 指出细粒度数据策略成本高、跨尺度迁移证据有限。教材处理：2.1–2.3 把生成式整理、语义/子文档去重、联合数据—学习率调度作为 extension/debate 边界，保留画像、数据卡、MinHash/LSH 与单 seed 固定步数 Lab 边界，不把 13.5× 或任何单一阈值写成普适最优。
2. **预训练目标、优化配方与并行系统能否脱离模型规模、重复轮次与负载单独选最优**：`teoh2026mtp` 主张标准 MTP 梯度含与 NTP 冲突的低 SNR 残差并随规模放大（单作者预印本，待独立复现）；`vonarx2026memfim` 显示 FIM 与 LTR 的记忆化模式不同，只测一种跨度/探针会漏细节；`naganuma2026schedules` 显示常见 schedule family 在三种负载上并非最优、形状依赖其他优化超参；`li2026weightnorm` 把 loss spike 机制扩展到归一化与 weight decay 交互的 weight-norm criticality（AAAI 论文扩展预印本）；`wang2026vescalefsdp` 与 `fan2026gtp` 则分别用 RaggedShard 与 generalized tensor parallelism 挑战固定均匀分片。反方认为标准 CLM/FIM、cosine/WSD、全局裁剪与 Megatron 风格 TP/PP/DP、ZeRO/FSDP 仍是可靠工程基线，新目标的收益高度依赖规模/实现且新并行框架尚缺独立复现。教材处理：2.4–2.6 给出可复算掩码/调度/累积/裁剪公式、均匀分片计算器与 CPU Gloo DDP toy Lab，把 MTP、FIM 记忆化、调度形状、spike 多因与新分片列为争议与观察项，不写成通用配方。
3. **下一阶段应继续堆参数/数据，还是把预算转向数据有效性、长上下文与推理成本**：`qin2026cdscaling` 用 token 有效性 η 指出数据受限区与 compute/data/model 三区，`roberts2026tt2` 把 test-time 采样计入后最优点移向 overtraining，`lin2026needle` 挑战“良性 NIAH 饱和=长上下文已解决”，`chen2026iclhallucination` 指出上下文信息“有表示”不等于“会被使用”。反方认为 Chinchilla 式 20 tokens/param 与常规 NIAH 分数仍是快速可用的工程基线，新框架依赖特定数据/任务/采样预算，跨尺度外推证据有限。教材处理：2.7–2.8 给出公开数据点拟合、外推边界与 64→512 字符 passkey 探针，把数据受限、推理感知、语义干扰与 ICL 机制列为 extension/debate 边界，不把预印本拟合指数写死为推荐配置。

## 2 个可能被推翻的判断

1. 判断：标准 MTP 只是在主 NTP 损失外“免费加辅助头”，共享输出头也不会产生梯度冲突，因此可直接默认开启。｜依据：Gloeckle 等（2024）报告 MTP 提升规划/推理速度，但 `teoh2026mtp` 的梯度分解称标准 MTP CE 梯度含与 NTP 冲突的低 SNR 残差、随规模放大，straight-through 路由才能恢复 KL 梯度。｜推翻信号：独立团队在多种子、多模型规模与共享/独立输出头设置下复现 MTP 稳定优于 NTP-only，且给出梯度无冲突/冲突可忽略的证据与可复现实测加速比。｜若推翻修改：2.4 将 MTP 从 debate 选读升为扩展推荐，补 MTP Lab（附加头前向/反向与梯度范数对比），更新 `coverage.yaml` 复核记录与 `frontier/anchors.yaml` 的 reading/status。
2. 判断：Chinchilla 的“约 20 tokens/参数”是普适配方，且良性 NIAH 接近满分就说明长上下文能力已解决。｜依据：`qin2026cdscaling` 用 token 有效性 η 指出数据受限区与 compute/data/model 三区，`roberts2026tt2` 计入 test-time 采样后最优点移向 overtraining；`lin2026needle` 在语义干扰与多文档金证据下发现良性 NIAH 饱和的系统证据访问显著退化，`chen2026iclhallucination` 发现角色信息有内部表示却不稳定约束输出。｜推翻信号：独立团队在多种数据分布、模型规模与推理预算下证明单一 20 tokens/param 配方稳定最优，且语义干扰/多文档/解耦证据访问评测中良性 NIAH 分数仍能预测端到端长文能力。｜若推翻修改：2.7–2.8 重写资源分配与长上下文评测建议，升级或降级相关锚点 reading/status，并在 Lab 中补多分布与语义干扰对照。

## 观察项（未核验）

- `ryan2026generative` 的 13.5×/1.3× token 倍率、94.6% 决策一致率与最多 12.9% bpb 改善均来自其预印本特定 Common Crawl 池与模型规模（157M/1B/2.9B），尚未见独立复现；2.1 Lab 不使用这些数字作默认值。
- `spiesberger2026softcontam` 的 76%/100% 语义重复比例限定于 Olmo 3 后训练语料及其 embedding/SemD 判定，不能外推为所有基准的污染率；2.2 的字符污染检测不覆盖语义改写，已将软污染列为观察与争议。
- `wang2026subdoc` 的自适应副本预算在 FineWeb-Edu 与含代码网页语料上的“整体最佳”是摘要所述评测设置内的结果，尚未核对完整训练成本与下游跨任务稳健性；2.2 Lab 仍采用简单每组留一篇。
- `wen2026dataschedules` 的理论模型与实验设定（固定总计算、固定 MT token 预算、特定 PT/MT 混合）尚需在更多模型规模、学习率族与数据域上验证；2.3 Lab 固定 cosine 学习率，不检验联合最优。
- `xu2026datastrategies` 为综述性统一框架，其分类与“跨尺度迁移证据有限”的判断不构成新经验定律；不进入 Lab 断言。
- `vonarx2026memfim` 的记忆化结果来自 FineWeb-Gutenberg 重复语料与特定探针/跨度设置，MemFM @ ICML 2026 接收信息按 arXiv comment 登记；不同跨度、探针格式、模型规模与重复轮次下排序可能变化，2.4 Lab 不训练 FIM 记忆化探针，只验证掩码/计数/packing 阻断。
- `teoh2026mtp` 为单作者预印本，梯度分解、KL 恢复与 straight-through 路由结论尚待独立复现；其“随规模放大”的冲突判断未在本 Lab 验证，2.4 仅作 debate 边界，不做 MTP 训练。
- `naganuma2026schedules` 的结论限于线性回归、CIFAR-10、Wikitext103 三种负载与其搜索空间，不等于真实大模型预训练的最优调度形状；2.5 Lab 只实现 cosine/WSD/constant 三种标准族，不实现任意参数化调度搜索。
- `li2026weightnorm` 为 AAAI 接收论文的扩展预印本（v3 2026-12-12），weight-norm criticality 的理论与实验设置需按原文核对；2.5 Lab 只做固定 weight_decay=0.01 的 toy 扫描，不扫 weight decay、不验证尖锐度/权重范数曲线，只把机制写入 spike 排查路径。
- `wang2026vescalefsdp` 的吞吐 +5%–66%、显存 -16%–30% 与数万 GPU 扩展均为摘要报告，未在本 Lab 复现；2.6 计算器仍按均匀分片与理想 ring 通信估算，不模拟 RaggedShard 或 block 量化。
- `fan2026gtp` 为 40 页/22 图预印本，其“万亿参数、10+ EFLOP/s”与 GTP 对 FSDP/TP 的统一主张依赖特定实现/集群，尚未见独立复现；2.6 只借用其“分区维度/重建时机”读码视角，不将其吞吐写入策略表。
- `qin2026cdscaling` 的 Compute-Data scaling laws 与 η 饱和结果来自 Dolma-3、14M–600M 参数，尚未在更大模型与多数据分布上验证；2.7 Lab 只用公开 Fig. 4 数字化点拟合，不检验 η，也不把其分区阈值当通用准则。
- `roberts2026tt2` 的 Train-to-Test scaling laws 依赖八个下游任务、pass@k 与具体 test-time 采样预算，最优点移向 overtraining 的幅度会随推理次数与计费方式变化；2.7 仅作推理感知边界，不改写 Chinchilla 训练侧拟合。
- `lin2026needle` 的 EMB-S 与 64K–326M token 结论来自其特定参考语料与解码/评测协议，尚未见独立复现；2.8 Lab 是 64→512 字符合成 passkey 探针，不复现 326M 规模，也不把良性 NIAH 当通用长文能力。
- `chen2026iclhallucination` 的角色效应分解与阈值式交互为预印本机制分析，模型族与探针范围有限；2.8 只借用“表示不等于使用”的边界，未在 Lab 做机制可解释性验证。
- `coverage.yaml` 中 2.7 为 B 类 required/FAST、2.8 为 B 类 required/STABLE，2.4–2.6 为 B 类 required/STABLE，最近核验均为 2026-12-25；全库覆盖 20/67 章，`lint_frontier.py --scope all` 最近一次 609/845、首个失败 `coverage_covers_all_67` present=20/67，仍属未覆盖全部 67 章的预期失败，不是内容错误。

## 豁免说明

本卷无豁免章：2.1–2.8 均为 required、B 类（2.7 为 FAST，其余 STABLE），已各登记 2 条 A/B 级锚点（共 16 条；全库 40 条）并通过 `lint_frontier.py --chapter` 检查。本卷其余章节将在后续批次按 `coverage.yaml` 补齐；当前 `--scope all` 仍因未覆盖全部 67 章而预期失败。

## 本卷学生延伸阅读 3–5 条

1. Bavarian et al. (2022), *Efficient Training of Language Models to Fill in the Middle*.
2. Hoffmann et al. (2022), *Training Compute-Optimal Large Language Models*.
3. Rajbhandari et al. (2020), *ZeRO: Memory Optimizations Toward Training Trillion Parameter Models*.
4. Peng et al. (2023), *YaRN: Efficient Context Window Extension of Large Language Models*.
5. Xie et al. (2023), *DoReMi: Optimizing Data Mixtures Speeds Up Language Model Pretraining*.