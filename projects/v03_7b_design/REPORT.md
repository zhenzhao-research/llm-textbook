# 卷 3 卷末项目：7B 级稠密 Transformer 训练/推理方案设计

**范围**：7.11B decoder-only 模型（RoPE、SwiGLU、RMSNorm、tied embedding）的训练预算、单卡显存账与长上下文推理 KV 布局选型。**方法**：复用 `llmbook.config`、`llmbook.perf.memory`、`llmbook.perf.roofline` 与 `llmbook.nn.mla` 的解析闭式，9 条断言全过（`results.json`），图为 `figure.svg`。**参考硬件**：A100-80GB 级（fp16 dense 312 TFLOP/s、HBM2e 2039 GB/s、80 GB），是显式设计假设，**不是本机实测、不是采购建议**；所有时间为解析界，不是 benchmark。随机种子 42。

## 1. 模型与训练方案

配置 \(L=32,d=4096,h=32,d_h=128,d_{\text{ff}}=12288,V=32000\)，tied embedding，按 1.5 口径参数 \(P=7,110,397,952\)（7.11B），fp16 权重 14.22 GB。训练取 1T tokens（140.6 tokens/参数，约为 Chinchilla 20 tokens/参数 的 7 倍，偏重推理质量；200B/1T/2T 分别对应 0.89/4.45/8.89 天，见 JSON `token_scenarios`）。微批 \(B=1,T=4096\)，梯度累积 256 步凑 1,048,576 token 全局批；`training_step_estimate` 给出微步 AI=2868.32 FLOP/B、远高于脊点 153.02，compute-bound，峰值下 0.6447 s/微步、memory_time 0.0344 s。总训练量 \(4.910\times10^{22}\) FLOPs；峰值下 4.99 GPU-year，按 40% MFU 规划为 12.47 GPU-year，1024 卡约 **4.45 天**（35% MFU 时 5.08 天）。40% 是规划假设，不是实测 MFU。

**显存**：微步 \(B=1,T=4096\) 的 saved-for-backward 激活 55.90 GB；按 2.6/本章 `recompute×0.25` 近似降至 13.98 GB。优化器/梯度/主权重按 16 B/参数（fp16 权重 2 + 梯度 2 + fp32 主权重 4 + Adam m/v 8）计 113.77 GB。单卡不切分时权重+激活 183.89 GB（重算后 141.96 GB）>80 GB；8 路 FSDP/ZeRO-3 后状态 16.00 GB/卡，加激活重算合计 **29.97 GB/卡**（若用 FlashAttention 消除 \(T^2\) score 激活项，按本账下界为 21.38 GB/卡），在 80 GB 内留有约 50 GB 余量。**方案**：8 路 FSDP/ZeRO-3 + activation checkpointing + FlashAttention + 1M token 全局批的梯度累积；不采用单卡权重+激活 70 GB 的“勉强塞进 80 GB”路线，因为优化器状态放不下。注意 `activation_bytes` 公式仍含 \(BhT^2\) 项，FlashAttention 的实际激活结构不同，此账偏保守。

## 2. 长上下文推理：KV 布局与吞吐

8K 上下文、fp16 时，MHA 单序列 KV=4.295 GB；GQA-g4（4 个 KV 头）0.537 GB（精确为 MHA 的 **1/8**）；MLA-r512 仅潜变量 0.268 GB（**1/16**，不含 RoPE key/对齐），加 64 维 RoPE key 为 0.302 GB（1/14.2）。在 80 GB 中预留 2 GB workspace 后，三种布局 8K 下最大 batch 分别约 **14 / 118 / 237**（MLA+RoPE 为 211），32K 下为 **3 / 29 / 59**。decode 步时（与 3.6 同口径 `FLOPs=2PB`，参考峰/带宽填 `roofline_bound`）如下：

| 布局（8K） | KV/序列 | 80GB 最大 B | B=1 步时 | B=16 步时 | B=64 步时 | B=64 AI | B=64 token/s（理论） |
|---|---:|---:|---:|---:|---:|---:|---:|
| MHA | 4.295 GB | 14 | 9.08 ms | 40.68 ms | 141.78 ms（放不下） | 3.15 | 451 |
| GQA-g4 | 0.537 GB | 118 | 7.24 ms | 11.19 ms | **23.83 ms** | 18.73 | 2,686 |
| MLA-r512 | 0.268 GB | 237 | 7.11 ms | 9.08 ms | **15.40 ms** | 28.98 | 4,156 |
| MLA-r512+RoPE64 | 0.302 GB | 211 | 7.12 ms | 9.34 ms | 16.45 ms | 27.13 | 3,890 |

全部配置在 8K、B≤64 下都是 **memory-bound**（最大 AI 28.98<153.02）：即使 B=64，KV/权重读取仍主导，参考加速器无法在 80 GB 容量内把 7B 8K decode 推到 compute-bound；GQA/MLA 的收益是**减少字节、降低时延、提高容量**，不是跨脊点。上下文从 2K→8K→32K（B=1），GQA 步时 7.04→7.24→8.03 ms，MLA 7.01→7.11→7.50 ms，均逼近权重-only 下界 14.22 GB/2039 GB/s=6.97 ms；MHA 从 7.50→9.08→15.40 ms，32K 时仅能容纳 batch≈3。若把 decode attention 的 \(4LTd\) 项算回分子（8K 时占 23.2%），AI 仍远低于脊点，结论不变。

**选型**：基线采用 **GQA-g4**——在 80 GB 上支持 8K×64 并发，步时比 MHA 低约 6 倍，KV 降至 1/8，工程成熟，且相对 MLA 已拿到大部分“接近权重-only 下界”的收益（32K B=1：8.03 vs 7.50 ms，仅 7% 差距）。**MLA-r512 作为二期可选**：8K×64 步时 15.40 ms（比 GQA 快 1.55×）、最大 batch≈2×，但引入 decoupled RoPE key/矩阵吸收、kernel 支持与质量验证成本；在质量未验证前不替换基线。MHA 不作为 8K 服务候选（8K 最大 batch 仅 14，64 并发放不下）。

## 3. 边界与风险

1. 参考硬件参数是假设的 A100-80GB 级规格，不是本机测量；换 H100/B200 或不同 dtype，脊点与时间需重算，但公式与决策方法不变。2. 训练时间为峰值解析界 × 假设 MFU（40%/35%），未计通信、优化器 kernel、数据加载、故障恢复与 checkpoint 开销；实际集群需加 10–20% 运行余量。3. `activation_bytes` 用含 \(BhT^2\) 的教学闭式且重算×0.25 是近似；FlashAttention 会消除 score 矩阵的 HBM 存储，真实激活更低但重算 FLOPs 未入本账。4. decode `2PB` 省略 attention FLOPs；8K 时该占比 23.2%，已另列 attention-aware 值，所有变体仍 memory-bound。5. GQA/MLA 的投影矩阵参数略少于 MHA（约 0.87–0.94B），权重字节仍保守按 7.11B 计，未回收参数；MLA 为简化潜变量口径，不含对齐、框架元数据、分页/碎片，也未做矩阵吸收的 kernel 实测。6. 方案未训练模型、未评测困惑度/下游质量，也未验证数据配比、污染与长上下文 RoPE 外推（2.8）；训练 token 预算与架构选择需在真实训练/评测中 gate。7. 本文件为 2 页内报告；完整数值、逐项断言与复现命令在 `results.json` 与 `run_project.py`，复核记录见 `REVIEW.md`。
