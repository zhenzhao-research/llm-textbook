# 卷 3 前沿快照（v2.3）— 架构演进

## 版头

- 截至日期：2026-12
- 负责人：卷 3 责任人（B1.4–B1.6 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-03-25（3.1、3.3 为 FAST，90 天窗口）；2027-06-23（3.2、3.4、3.5、3.6 为 STABLE，180 天窗口）
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 3.1 混合专家（MoE）：`li2026slicingmoe`（arXiv:2605.11689，2026-05-12，B）扫描 2,000+ 次预训练（最高 6.6B 总参数），联合考察专家数、专家维度、层内异构专家、共享专家与负载均衡机制；摘要报告各激活参数规模下总 MoE 参数继续提升性能（极端激活/总参数比 1/128），最优专家尺寸几乎只依赖激活参数，而共享专家、异构专家与均衡设置相对专家数与粒度影响较小，dropless routing 有一致收益。`jin2026silentdeath`（arXiv:2612.17604，2026-12-10，B）报告稀疏 MoE 的“silent expert death”：损失平滑、稳态路由看似均衡但整组低层 routed experts 已失功能，归因于注意力饥饿与 Pre-Norm 梯度稀释；提出训练初期给首个 MoE 层加临时下一 token 预测辅助损失 LLAL（<0.4% 额外 FLOPs、零推理开销），摘要报告 1.20× 计算效率提升、下游准确率改善至 180B 并间接改善负载均衡。
- 3.2 注意力变体：`wang2026mlafication`（arXiv:2610.17202，2026-10-12，B）把 MLA 转换推进到现代架构：QKNorm 兼容、校准 KNorm、参数高效蒸馏、contribution-aware Partial-RoPE 与 activation-aware joint KV 初始化；摘要报告在 MHA/GQA、QKNorm 与 MoE 模型上保持性能，Qwen3-30B-A3B 上相对 BF16 GQA 最高 5.35× serving 吞吐、结合 4-bit KV 量化 KV footprint 降 94.73%。`lin2026hybridrecast`（arXiv:2612.04818，2026-12-03，B）把 Qwen3 转成 GQA-Mamba2 混合体：Qwen3-8B 的 36 层中 17 层换 Mamba2、19 层保留 GQA，四阶段恢复约用 150 亿 token（为原 36T 预训练 token 的 0.042%）；摘要报告 GSM8K 93.48、MMLU-Redux 90.70（保留原 97.5%/97.7%），1,024 cached tokens 时 cache 降 35.0%、8,192 时降 45.7%，蒸馏单步从 394.8s 降到 9.3s。二者共同说明 KV 压缩/混合化需要转换、校准与恢复成本，不是无代价替换。
- 3.3 FlashAttention / IO 感知：`zou2026kvbuffer`（arXiv:2605.19049，v3 2026-11-17，NeurIPS 2026，B）把 IO 感知从 FlashAttention 延伸到线性注意力服务：KVBuffer 缓冲近期 K/V，使 decode 可分块计算、延迟批量更新状态，投机解码可并行验证且不存临时状态，短上下文直接从缓冲 K/V 计算；在 SGLang 的 Qwen3.5/Nemotron-3 上摘要报告批量 decode 最高 1.47× 加速、验证 4 个 draft 时最大请求数 5×。`dong2026sffs`（arXiv:2612.36450，2026-12-22，B）在 online softmax 的分块框架内同时做稀疏与低精度：低于 running row max 相对阈值的 score 置零，其余指数用 FP8 计算，并跳过被判定为全零的 PV 块；3 个 Qwen 模型/3 个选择题基准平均准确率相对 FP16 softmax 降 0.72 个百分点，32K 时 Qwen3-4B 的 RULER CWE 98.7% vs 参考 99.3%，prefill 可跳过 92.6% score 指数与 40.2% 可跳过 PV 块。
- 3.4 量化：`mohamed2026prokv`（arXiv:2612.19709，2026-12-12，B）指出 KV cache 量化崩溃的一个具体来源：key 上存在所有 token 共享的大偏移，量化范围被它吃掉；PRO-KV 从请求 prompt 估一个均值，在 RoPE 之前减去并在之后精确加回，无需训练、校准或改 cache 格式；摘要报告在 6 个模型族、最长 256K 上下文恢复精度，Qwen3-4B 在 TurboQuant 下 AIME 从 1 题升到 38/60，而 RoPE 后再减均值可能更差。`zhao2026calibrationforward`（arXiv:2612.26652，2026-12-16，B）挑战“PTQ 是 (base model, calibration data, hyperparameters) 的确定映射”：Llama-3.1-8B-Instruct 的 GPTQ W4A16 校准前向在默认 PyTorch SDPA 下因异构长度样本选择不同 cuDNN attention kernel，跨进程非 bitwise 可复现；摘要报告 224 个 packed tensor 中 221 个不同、130K single-needle 在 .20–.80 间波动而 PPL 只差 0.012，主张把 calibration execution/backend/stream 纳入 artifact recipe。
- 3.5 蒸馏与剪枝：`nema2026compression`（arXiv:2611.00464，2026-10-30，B）用 4 个 2.7B–7B SLM、72 个压缩配置加 48 个顺序分析做因子消融：摘要报告 INT8 量化几乎无损（<0.5% 准确率降），NF4+L1 magnitude pruning 在全部 16 个组合中崩溃，LoRA 恢复最多降 97% 困惑度且对照显示恢复主要来自 LoRA 适配本身而非蒸馏信号；可行配置间压缩顺序不显著（ANOVA p=0.96），但决定 NF4+pruning 是否可行；非结构化剪枝在 CPU 上无时延/内存收益。`mishra2026pruningfragility`（arXiv:2611.22234，2026-11-17，B）检验“reasoning importance 可被忠实测量”的假设：在 4 个小 reasoning 模型上，按最终答案 token 打分会饱和（NLL 1e-4–1e-3），用于指导头剪枝相对按 reasoning token 打分损失 27.6/32.2 个准确率点，而困惑度几乎不动甚至在 7B 反向；单神经元效应在测量噪声附近，组效应与成员效应求和符号在 90% 组中相反，可复现重要性需约 100 个神经元粒度；reasoning-specific 重要性不可从通用重要性分离。
- 3.6 性能建模：`lv2026rooflinecomm`（arXiv:2612.26201，2026-12-16，B）把经典 compute-memory roofline 扩展为计算/显存/网络通信联合模型：从 tensor 切分、通信模式与数据依赖推导资源需求；摘要报告对 Llama-8B 投影，加入 collective communication 后性能上限收紧 5.1–10.4×，把实测达到上限的比例从 7–15% 修正到约 74%，MoE dispatch 的 stage barrier 所需带宽可至少是单遍内存核算全重叠的 3 倍，GLM/DeepSeek 路由 trace 中位因子 5.07/4.56。`singhania2026parallelism`（arXiv:2612.17570，2026-12-10，B）在两台 TOP500 超算上系统评测多节点 LLM 推理的 tensor/pipeline/data/expert 并行组合，覆盖 dense 与 MoE 及多种 workload，并提出基于 KV-cache 容量与通信代价的性能模型解释吞吐/时延瓶颈；该工作为系统实测与性能建模，不是本章闭式的直接验证。
- 本卷 B1.4 登记 3.1 一条章、2 条锚点；B1.5 登记 3.2–3.4 三章、6 条锚点；B1.6 登记 3.5–3.6 两章、4 条锚点。全卷 6 章共 12 条锚点（全为 B 级预印本/会议论文，均在 18 个月与 12 个月窗口内；核对日 2026-12-25，18m: 2025-06-25..2026-12-25，12m: 2025-12-25..2026-12-25）；全库覆盖 25/67 章、50 条锚点。

## 3 个争议

1. **长上下文 KV 的主路线是 MLA/混合线性注意力，还是 GQA+KV 量化/偏移修正等分层改造**：`wang2026mlafication` 摘要报告 MLA 转换在 Qwen3-30B-A3B 上 5.35× serving 吞吐、KV footprint 降 94.73%（含 4-bit KV 量化），`lin2026hybridrecast` 报告 36 层中 17 层换 Mamba2 后 8K cache 降 45.7%、仅用 0.042% 预训练 token 恢复；`mohamed2026prokv` 则主张不改架构、只在 RoPE 前减均值即可在 6 个模型族/最长 256K 恢复 KV 量化精度（Qwen3-4B AIME 1→38/60）。反方：MLA/混合转换都需校准/恢复/新 kernel（MLA 的 decoupled RoPE/矩阵吸收、Mamba2 的层替换与恢复训练），吞吐与质量数字来自特定模型/预印本；PRO-KV 的零训练均值修正可能只覆盖“共享偏移”这一类失败，不能替代一般离群处理。教材处理：3.2 用 `MLAAttention.from_mha` 与 `GroupedQueryAttention.from_mha` 教学对照说明低秩/共享头的 KV 字节与未训练余弦下降（GQA-g4 0.585、MLA-r64 0.844），3.4 用分组量化/GPTQ/校准分布实验讲清偏移与尺度，不把任何单一方案写成通用最优。
2. **压缩/剪枝是否可以任意叠加，蒸馏与重要性指标是否可信**：`nema2026compression` 报告 INT8 几乎无损但 NF4+L1 magnitude pruning 在全部 16 个组合中崩溃，LoRA 恢复最多降 97% 困惑度且恢复主要来自 LoRA 适配本身，非结构化剪枝在 CPU 上无时延/内存收益；`mishra2026pruningfragility` 报告按最终答案 token 的 reasoning importance 会饱和，用于指导头剪枝可损失 27.6/32.2 准确率点而 PPL 几乎不动，importance 在 90% 组中不可加。反方：小模型（2.7B–7B）与 4 个 reasoning 模型的因子消融未必外推到更大模型/更多训练，PPL 仍是通用基线，结构化剪枝/量化的组合在合适顺序和恢复预算下可能成立。教材处理：3.5 用 2 层教师/1 层学生合成任务、magnitude 结构化头/FFN 通道剪枝与 60 步蒸馏恢复，正文明确单 seed 合成结果不构成真实 LLM 预测，并提示 PPL 与任务准确率/结构恢复的差异；3.4 的量化 Lab 用独立测试集与随机/结构化校准对照，不把校准内 MSE 当泛化。
3. **单卡 roofline/MFU 是否足以指导分布式推理，通信与 KV 容量是否应进同一屋顶**：`lv2026rooflinecomm` 报告加入 collective communication 后 Llama-8B 性能上限收紧 5.1–10.4×，实测达到上限比例从 7–15% 修正为约 74%，MoE dispatch stage barrier 带宽至少是单遍内存核算全重叠的 3×，GLM/DeepSeek 路由 trace 中位因子 5.07/4.56；`singhania2026parallelism` 在 TOP500 上显示 tp/pp/dp/ep 最优组合受 KV-cache 容量与通信共同决定。反方：这类联合模型依赖特定实现、互连与 workload，5.1–10.4×/3×/5.07 等数字不能直接搬到任意集群；单卡 roofline 仍是定位算子瓶颈、做趋势判断的廉价工具。教材处理：3.6 用 CPU 标定（0.1794 TFLOP/s、9.23 GB/s、脊点 19.42）与闭式显存/roofline 账讲清单卡边界，正文明确 `mfu` 是可达上界非实测 MFU、CPU 标定不能外推 GPU/多节点，并把通信扩展列为论文地图/观察项；3.6 不建模通信。

## 2 个可能被推翻的判断

1. 判断：KV cache 压缩越激进/架构越新，长上下文推理一定越快且质量不降；GQA/MLA/线性混合可无代价替代 MHA/GQA。｜依据：`wang2026mlafication` 的 5.35×/94.73% 与 `lin2026hybridrecast` 的 45.7% cache 降幅均是预印本且伴随转换/恢复/新 kernel；3.2 Lab 中未训练 GQA-g4 余弦仅 0.585、MLA-r64 0.844，r128 才 1.0；`mohamed2026prokv` 说明 KV 量化失败可来自共享偏移而非架构本身。｜推翻信号：独立复现显示 MLA/混合转换在多种模型上无需大规模恢复且质量/吞吐收益稳定，或 PRO-KV 类零训练修正能在所有 KV 量化器/模型上消除失败。｜若推翻修改：3.2 的 MLA/GQA 质量边界小节与 Lab 增加“转换后校准/恢复”实验，3.4 的 KV 量化小节加入偏移修正对照，并更新 anchors 的 reading/status。
2. 判断：蒸馏/剪枝/量化可按任意顺序叠加，PPL 下降可代表剪枝/压缩安全，reasoning importance 可用于指导结构化剪枝。｜依据：`nema2026compression` 的 NF4+pruning 16/16 崩溃、LoRA 恢复主要来自适配本身、非结构化剪枝 CPU 无收益；`mishra2026pruningfragility` 的 27.6/32.2 准确率点损失而 PPL 几乎不动、90% 组 importance 符号相反。｜推翻信号：更大规模、多种子、多模型族研究证明这些交互可忽略、PPL 与任务准确率一致且 reasoning importance 可加。｜若推翻修改：3.5 压缩交互/剪枝准则小节重写，Lab 增加 PPL 与准确率双指标及多 seed 恢复对照，3.4 量化组合实验补充与剪枝的交互。

## 观察项（未核验）

- `wang2026mlafication` 的 Qwen3-30B-A3B 5.35× serving 吞吐、KV footprint 降 94.73%、QKNorm/Partial-RoPE/蒸馏等均为预印本摘要报告，未独立复现；3.2 Lab 的 MLA 由 SVD 构造，只缓存共享 latent c，未计 decoupled RoPE key、Q 低秩投影、矩阵吸收、对齐与框架开销，也未训练/下游评测。
- `lin2026hybridrecast` 的 17/36 层 Mamba2、150 亿 token 恢复、GSM8K 93.48、MMLU-Redux 90.70、8K cache 降 45.7%、蒸馏 394.8s→9.3s 为预印本报告，未独立复现；3.2 不实现 Mamba2/混合转换或恢复训练，相关数字只进论文地图。
- `zou2026kvbuffer` 的 SGLang Qwen3.5/Nemotron-3 批量 decode 最高 1.47×、验证 4 draft 最大请求数 5× 为预印本/NeurIPS 2026 报告，未独立复现；3.3 Lab 只验证 `tiled_attention` 与全局 softmax 的数值等价和虚拟 HBM 字节，不实现线性注意力、KVBuffer 或投机解码。
- `dong2026sffs` 的 0.72pp 平均准确率降、32K RULER CWE 98.7% vs 99.3%、92.6% score 指数/40.2% PV 块跳过率均为预印本报告；3.3 Lab 不实现 FP8、稀疏阈值或跳过 PV 块，tile=4/8 的 IO 反超（ratio 0.588/1.111）是虚拟模型的 tile 边界教学现象，不代表真实 GPU 实测。
- `mohamed2026prokv` 的 6 模型族/256K 恢复、Qwen3-4B AIME 1→38/60 为预印本报告；3.4 Lab 是权重 PTQ/GPTQ 教学仿真，不实现 RoPE 前减均值、TurboQuant 或 KV cache 在线量化，不能用来验证 PRO-KV。
- `zhao2026calibrationforward` 的 Llama-3.1-8B-Instruct 224 个 packed tensor 中 221 个不同、130K needle .20–.80 波动、PPL 差 0.012 为单作者预印本，未独立复现；3.4 Lab 只展示随机/结构化校准分布会改变 GPTQ 残差（structured 1.586 vs random 109.758），不模拟 cuDNN 非确定性或跨进程打包差异。
- `nema2026compression` 的 INT8 <0.5% 准确率降、NF4+L1 16/16 崩溃、LoRA 降 97% 困惑度、ANOVA p=0.96、非结构化剪枝 CPU 无收益为预印本报告；3.5 Lab 只做合成模式记忆任务（V=32、4 模式、单 seed）上的 logit 蒸馏与 magnitude 结构化剪枝/恢复，不复现 2.7B–7B SLM 因子消融。
- `mishra2026pruningfragility` 的 NLL 1e-4–1e-3 饱和、27.6/32.2 准确率点损失、90% 组符号相反、约 100 神经元粒度均为预印本报告；3.5 Lab 只用 magnitude 准则与 teacher loss，不实现 reasoning token 归因、组效应/成员效应或任务准确率评测。
- `lv2026rooflinecomm` 的 5.1–10.4× 收紧、7–15%→约 74%、3× stage barrier 带宽、5.07/4.56 路由中位因子均为预印本摘要报告，未独立复现；3.6 Lab/卷 3 项目均不建模通信、并行或 MoE 路由，CPU 标定（0.1794 TFLOP/s、9.23 GB/s、脊点 19.42、median/peak 0.2659）只针对当前共享云主机且每次重跑会波动；`mfu` 是可达上界非实测 MFU。
- `singhania2026parallelism` 的 TOP500 多节点并行实验/性能模型为预印本报告；3.6 不执行分布式推理、不验证 tp/pp/dp/ep 组合，卷 3 项目的 7B 方案用假设的 A100-80GB 级参考参数（312 TFLOP/s、2039 GB/s、80GB）与 40% MFU 假设做解析预算，不是实测集群结果。
- `coverage.yaml` 中 3.1–3.6 为 B 类 required；3.1（FAST）、3.3（FAST）最近核验 2026-12-25，3.2/3.4/3.5/3.6（STABLE）最近核验 2026-12-25；全库覆盖 25/67 章、50 条锚点，`lint_frontier.py --scope all` 仍因未覆盖全部 67 章而预期失败，不是内容错误。

## 豁免说明

本卷无豁免章：3.1–3.6 均为 required、B 类（3.1 与 3.3 为 FAST，其余为 STABLE），均已登记 2 条 B 级锚点并通过 `lint_frontier.py` 逐章检查；卷 3 其余章节将在后续批次按 `coverage.yaml` 补齐。全库 `--scope all` 当前仍因 coverage 25/67 而预期失败；0.1 的豁免归卷 0、有效期至 2027-06-30，不在本卷范围。

## 本卷学生延伸阅读 3–5 条

1. Shazeer (2020), *GLU Variants Improve Transformer*（3.1/3.5 结构基础）.
2. Ainslie et al. (2023), *GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints*（3.2）.
3. Dao et al. (2022), *FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness*（3.3）.
4. Frantar et al. (2022), *GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers*（3.4）.
5. Williams, Waterman & Patterson (2009), *Roofline: An Insightful Visual Performance Model for Multicore Architectures*（3.6；并读 Hinton et al. 2015 *Distilling the Knowledge in a Neural Network* 补 3.5）.
