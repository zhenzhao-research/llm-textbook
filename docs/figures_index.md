# 全书图索引（76 张 SVG）

> 由 `python tools/build_figure_index.py` 生成；每张图含 alt 与图注；章内已嵌入 71 张，另有 5 张项目/公开数据图在此统一索引。

## v00_ch01_lowrank_error（章内已嵌入）

![图 v00_ch01_lowrank_error 低秩近似误差随秩变化](../plots/v00_ch01_lowrank_error.svg)

*图 v00_ch01_lowrank_error　低秩近似误差随秩变化。文件：`plots/v00_ch01_lowrank_error.svg`。读法：横轴为秩 r，纵轴为相对 Frobenius 重构误差（对数刻度），看误差随秩上升的下降速度与拐点。*

## v00_ch01_singular_spectrum（章内已嵌入）

![图 v00_ch01_singular_spectrum 奇异值谱与低秩截断](../plots/v00_ch01_singular_spectrum.svg)

*图 v00_ch01_singular_spectrum　奇异值谱与低秩截断。文件：`plots/v00_ch01_singular_spectrum.svg`。读法：横轴为奇异值序号，纵轴为奇异值（对数刻度），看谱衰减多快以及截断保留多少能量。*

## v00_ch02_prob（章内已嵌入）

![图 v00_ch02_prob 熵、交叉熵与 KL 的数值示例](../plots/v00_ch02_prob.svg)

*图 v00_ch02_prob　熵、交叉熵与 KL 的数值示例。文件：`plots/v00_ch02_prob.svg`。读法：横轴为温度 T，纵轴为熵/经验 KL；看温度升高时分布变平、KL 如何变化。*

## v00_ch03_optim（章内已嵌入）

![图 v00_ch03_optim 优化器轨迹与学习率扫描](../plots/v00_ch03_optim.svg)

*图 v00_ch03_optim　优化器轨迹与学习率扫描。文件：`plots/v00_ch03_optim.svg`。读法：横轴为优化步，纵轴为目标函数值；比较不同学习率/优化器的下降轨迹与振荡。*

## v00_ch04_numerics（章内已嵌入）

![图 v00_ch04_numerics 数值稳定性、FLOPs 与字节账](../plots/v00_ch04_numerics.svg)

*图 v00_ch04_numerics　数值稳定性、FLOPs 与字节账。文件：`plots/v00_ch04_numerics.svg`。读法：横轴为 token 或算术强度，纵轴为概率/FLOPs per byte；看数值稳定与内存—计算瓶颈切换。*

## v00_ch05_ml_basics（章内已嵌入）

![图 v00_ch05_ml_basics 偏差-方差分解与学习曲线](../plots/v00_ch05_ml_basics.svg)

*图 v00_ch05_ml_basics　偏差-方差分解与学习曲线。文件：`plots/v00_ch05_ml_basics.svg`。读法：横轴为 ridge 正则强度或训练样本数，纵轴为测试 MSE；看欠拟合/过拟合与最优正则位置。*

## v00_ch06_mlp（章内已嵌入）

![图 v00_ch06_mlp MLP 训练损失与准确率](../plots/v00_ch06_mlp.svg)

*图 v00_ch06_mlp　MLP 训练损失与准确率。文件：`plots/v00_ch06_mlp.svg`。读法：横轴为训练步，纵轴为交叉熵与训练准确率；看手写反向传播是否收敛。*

## v00_project_decision_boundary（项目/公开数据图）

![图 v00_project_decision_boundary v00 project decision boundary](../plots/v00_project_decision_boundary.svg)

*图 v00_project_decision_boundary　v00 project decision boundary。文件：`plots/v00_project_decision_boundary.svg`。读法：二维特征平面上的颜色区域为 MLP 决策边界，叠加训练点；看两类是否可分。*

## v00_project_learning_curve（项目/公开数据图）

![图 v00_project_learning_curve v00 project learning curve](../plots/v00_project_learning_curve.svg)

*图 v00_project_learning_curve　v00 project learning curve。文件：`plots/v00_project_learning_curve.svg`。读法：横轴为训练样本数，纵轴为测试准确率；看学习曲线是否随样本增加趋于平台。*

## v01_ch01_ngram_ppl（章内已嵌入）

![图 v01_ch01_ngram_ppl n-gram 困惑度随阶数变化](../plots/v01_ch01_ngram_ppl.svg)

*图 v01_ch01_ngram_ppl　n-gram 困惑度随阶数变化。文件：`plots/v01_ch01_ngram_ppl.svg`。读法：横轴为 n-gram 阶数或训练语料比例，纵轴为验证困惑度 PPL；看阶数/数据量增益及饱和。*

## v01_ch02_bpe_scan（章内已嵌入）

![图 v01_ch02_bpe_scan BPE 词表扫描与压缩率](../plots/v01_ch02_bpe_scan.svg)

*图 v01_ch02_bpe_scan　BPE 词表扫描与压缩率。文件：`plots/v01_ch02_bpe_scan.svg`。读法：横轴为目标词表大小，纵轴为压缩率/有效 token 数/原字节占比；看词表增大时压缩收益与序列长度权衡。*

## v01_ch03_attention_heads（章内已嵌入）

![图 v01_ch03_attention_heads 多头注意力的分头输出](../plots/v01_ch03_attention_heads.svg)

*图 v01_ch03_attention_heads　多头注意力的分头输出。文件：`plots/v01_ch03_attention_heads.svg`。读法：横轴为 key 位置，纵轴为 query 位置，色块深浅为注意力权重；看多头是否学到不同位置模式。*

## v01_ch03_attention_single_head（章内已嵌入）

![图 v01_ch03_attention_single_head 单头注意力权重与位置](../plots/v01_ch03_attention_single_head.svg)

*图 v01_ch03_attention_single_head　单头注意力权重与位置。文件：`plots/v01_ch03_attention_single_head.svg`。读法：横轴为 key 位置，纵轴为 query 位置，色块为单头因果注意力权重；看下三角与位置衰减。*

## v01_ch04_extrapolation（章内已嵌入）

![图 v01_ch04_extrapolation 位置探针外推：训练内与超长位置准确率](../plots/v01_ch04_extrapolation.svg)

*图 v01_ch04_extrapolation　位置探针外推：训练内与超长位置准确率。文件：`plots/v01_ch04_extrapolation.svg`。读法：横轴为位置，纵轴为 previous-token 检索准确率/top-1 margin；比较训练内与超长位置的曲线。*

## v01_ch04_position_encoding（章内已嵌入）

![图 v01_ch04_position_encoding 位置编码：正弦编码矩阵与 RoPE 旋转角](../plots/v01_ch04_position_encoding.svg)

*图 v01_ch04_position_encoding　位置编码：正弦编码矩阵与 RoPE 旋转角。文件：`plots/v01_ch04_position_encoding.svg`。读法：左图横轴为位置 i、纵轴为维度 d（正弦编码矩阵），右图看 RoPE 旋转角随位置线性增长；角度单位 rad。*

## v01_ch05_block_structure（章内已嵌入）

![图 v01_ch05_block_structure Transformer 块结构与参数量账本](../plots/v01_ch05_block_structure.svg)

*图 v01_ch05_block_structure　Transformer 块结构与参数量账本。文件：`plots/v01_ch05_block_structure.svg`。读法：按 Pre-LN Transformer 块的数据流看图，对照旁注参数量账本；无坐标轴，按模块顺序阅读。*

## v01_ch06_training_curve（章内已嵌入）

![图 v01_ch06_training_curve MiniGPT 训练损失曲线](../plots/v01_ch06_training_curve.svg)

*图 v01_ch06_training_curve　MiniGPT 训练损失曲线。文件：`plots/v01_ch06_training_curve.svg`。读法：横轴为优化步，纵轴为 token 交叉熵（nats）；看 MiniGPT 在合成语料上的下降与收敛。*

## v01_ch07_strategy_table（章内已嵌入）

![图 v01_ch07_strategy_table 解码策略对比（贪心/束搜索/采样）](../plots/v01_ch07_strategy_table.svg)

*图 v01_ch07_strategy_table　解码策略对比（贪心/束搜索/采样）。文件：`plots/v01_ch07_strategy_table.svg`。读法：按行看贪心/束搜索/采样在各提示上的输出与指标，按列比较策略；强制 24 token 的行用于观察惩罚。*

## v02_ch01_profile（章内已嵌入）

![图 v02_ch01_profile 数据画像：长度分布与领域占比](../plots/v02_ch01_profile.svg)

*图 v02_ch01_profile　数据画像：长度分布与领域占比。文件：`plots/v02_ch01_profile.svg`。读法：横轴为每文档 token 数，纵轴为文档数；看长度长尾与领域文档/ token 占比差异。*

## v02_ch02_clean_dedup（章内已嵌入）

![图 v02_ch02_clean_dedup 数据清洗与去重漏斗](../plots/v02_ch02_clean_dedup.svg)

*图 v02_ch02_clean_dedup　数据清洗与去重漏斗。文件：`plots/v02_ch02_clean_dedup.svg`。读法：横轴为处理阶段，纵轴为保留文档数或 profile token 数；看清洗/去重漏斗每步损失。*

## v02_ch03_mix（章内已嵌入）

![图 v02_ch03_mix 数据配比与领域验证损失](../plots/v02_ch03_mix.svg)

*图 v02_ch03_mix　数据配比与领域验证损失。文件：`plots/v02_ch03_mix.svg`。读法：看各领域实际 token 占比与验证交叉熵（nats/token）两幅柱图，比较采样权重与损失变化。*

## v02_ch04_objectives（章内已嵌入）

![图 v02_ch04_objectives 训练目标对比与梯度稳定性](../plots/v02_ch04_objectives.svg)

*图 v02_ch04_objectives　训练目标对比与梯度稳定性。文件：`plots/v02_ch04_objectives.svg`。读法：横轴为位置/训练步，纵轴为 query 位置或被 masking 位置交叉熵（nats/token）；比较各训练目标可见性与损失。*

## v02_ch05_stability（章内已嵌入）

![图 v02_ch05_stability 训练稳定性扫描与 loss spike](../plots/v02_ch05_stability.svg)

*图 v02_ch05_stability　训练稳定性扫描与 loss spike。文件：`plots/v02_ch05_stability.svg`。读法：三行看学习率、损失、梯度范数；注意第 20 步坏 batch 注入后的 spike 与裁剪效果。*

## v02_ch06_distributed（章内已嵌入）

![图 v02_ch06_distributed 并行显存与通信账本](../plots/v02_ch06_distributed.svg)

*图 v02_ch06_distributed　并行显存与通信账本。文件：`plots/v02_ch06_distributed.svg`。读法：横轴为并行配置，纵轴为每 rank 显存（十进制 GB）与每步通信量（GB）；看切分后显存/流量的权衡。*

## v02_ch07_scaling（章内已嵌入）

![图 v02_ch07_scaling 缩放规律拟合与最优分配](../plots/v02_ch07_scaling.svg)

*图 v02_ch07_scaling　缩放规律拟合与最优分配。文件：`plots/v02_ch07_scaling.svg`。读法：横轴为非嵌入参数 N 或算力 C（FLOPs），纵轴为损失（nats/token）；看等 D 拟合曲线、最优点与虚线外推边界。*

## v02_ch08_longctx（章内已嵌入）

![图 v02_ch08_longctx 长上下文位置插值与位置-准确率曲线](../plots/v02_ch08_longctx.svg)

*图 v02_ch08_longctx　长上下文位置插值与位置-准确率曲线。文件：`plots/v02_ch08_longctx.svg`。读法：左图横轴为相对针位置、纵轴为准确率；右图横轴为评测上下文长度、纵轴为平均准确率；看外推衰减。*

## v02_open_wikitext（项目/公开数据图）

![图 v02_open_wikitext v02 open wikitext](../plots/v02_open_wikitext.svg)

*图 v02_open_wikitext　v02 open wikitext。文件：`plots/v02_open_wikitext.svg`。读法：横轴为针相对位置，纵轴为 end loss/下一字符准确率；看 WikiText-2 开放语料上的检索与损失。*

## v03_ch01_moe（章内已嵌入）

![图 v03_ch01_moe MoE 路由、容量溢出与负载均衡](../plots/v03_ch01_moe.svg)

*图 v03_ch01_moe　MoE 路由、容量溢出与负载均衡。文件：`plots/v03_ch01_moe.svg`。读法：看压力路由下保留分配比例与负载均衡辅助损失随利用率的变化；柱高为比例/损失值。*

## v03_ch02_attention_variants（章内已嵌入）

![图 v03_ch02_attention_variants GQA/MQA/MLA 的 KV 字节与误差](../plots/v03_ch02_attention_variants.svg)

*图 v03_ch02_attention_variants　GQA/MQA/MLA 的 KV 字节与误差。文件：`plots/v03_ch02_attention_variants.svg`。读法：看不同注意力变体的 KV cache（KiB）柱图，以及 MLA 截断误差/余弦随 latent rank 的曲线。*

## v03_ch03_flash_attention（章内已嵌入）

![图 v03_ch03_flash_attention 分块注意力的数值误差与 IO 账](../plots/v03_ch03_flash_attention.svg)

*图 v03_ch03_flash_attention　分块注意力的数值误差与 IO 账。文件：`plots/v03_ch03_flash_attention.svg`。读法：横轴为 tile size，纵轴为与全局 softmax 的最大误差（对数）和虚拟 HBM 流量（KiB）；看数值一致性与 IO 拐点。*

## v03_ch04_quantization（章内已嵌入）

![图 v03_ch04_quantization 对称/非对称量化与 GPTQ 误差](../plots/v03_ch04_quantization.svg)

*图 v03_ch04_quantization　对称/非对称量化与 GPTQ 误差。文件：`plots/v03_ch04_quantization.svg`。读法：横轴为 group size，纵轴为权重 MSE（对数）/输出 MSE；比较对称/非对称量化与 GPTQ 误差。*

## v03_ch05_distill_prune（章内已嵌入）

![图 v03_ch05_distill_prune 蒸馏与结构化剪枝恢复曲线](../plots/v03_ch05_distill_prune.svg)

*图 v03_ch05_distill_prune　蒸馏与结构化剪枝恢复曲线。文件：`plots/v03_ch05_distill_prune.svg`。读法：横轴为训练步，纵轴为验证 token 交叉熵；看蒸馏曲线与剪枝后恢复过程是否回到基线。*

## v03_ch06_roofline（章内已嵌入）

![图 v03_ch06_roofline Roofline 脊点与 batch 穿越](../plots/v03_ch06_roofline.svg)

*图 v03_ch06_roofline　Roofline 脊点与 batch 穿越。文件：`plots/v03_ch06_roofline.svg`。读法：横轴为算术强度（FLOP/byte），纵轴为可达性能/可达 MFU；随 batch 增大穿越脊点。*

## v04_ch01_sft_curves（章内已嵌入）

![图 v04_ch01_sft_curves SFT 损失、回答 NLL 与 exact match](../plots/v04_ch01_sft_curves.svg)

*图 v04_ch01_sft_curves　SFT 损失、回答 NLL 与 exact match。文件：`plots/v04_ch01_sft_curves.svg`。读法：横轴为训练步，纵轴为训练损失（nats）；比较 response-only 与 full-sequence mask 的下降曲线。*

## v04_ch02_reward_ppo（章内已嵌入）

![图 v04_ch02_reward_ppo 奖励模型与 PPO/裁剪目标](../plots/v04_ch02_reward_ppo.svg)

*图 v04_ch02_reward_ppo　奖励模型与 PPO/裁剪目标。文件：`plots/v04_ch02_reward_ppo.svg`。读法：横轴为训练步，纵轴为平均奖励/平均长度；看 reward model 与 PPO 裁剪目标训练时的趋势。*

## v04_ch03_dpo_beta（章内已嵌入）

![图 v04_ch03_dpo_beta DPO 的 β 扫描与偏好边界](../plots/v04_ch03_dpo_beta.svg)

*图 v04_ch03_dpo_beta　DPO 的 β 扫描与偏好边界。文件：`plots/v04_ch03_dpo_beta.svg`。读法：横轴为 β，纵轴为偏好准确率与平均 |log ratio|；看偏好拟合与参考模型漂移的权衡。*

## v04_ch04_bandit_reward（章内已嵌入）

![图 v04_ch04_bandit_reward 老虎机奖励与 REINFORCE 基线](../plots/v04_ch04_bandit_reward.svg)

*图 v04_ch04_bandit_reward　老虎机奖励与 REINFORCE 基线。文件：`plots/v04_ch04_bandit_reward.svg`。读法：横轴为 step，纵轴为滑动平均奖励；比较不同 bandit/REINFORCE 基线的学习速度。*

## v04_ch04_rlvr_monitor（章内已嵌入）

![图 v04_ch04_rlvr_monitor RLVR 训练监控：通过率、KL 与熵](../plots/v04_ch04_rlvr_monitor.svg)

*图 v04_ch04_rlvr_monitor　RLVR 训练监控：通过率、KL 与熵。文件：`plots/v04_ch04_rlvr_monitor.svg`。读法：横轴为 step，纵轴为两位数算术 exact match 准确率；结合 KL/熵监控看 RLVR 是否真起作用。*

## v04_ch05_test_time（章内已嵌入）

![图 v04_ch05_test_time 测试时计算与采样预算曲线](../plots/v04_ch05_test_time.svg)

*图 v04_ch05_test_time　测试时计算与采样预算曲线。文件：`plots/v04_ch05_test_time.svg`。读法：横轴为每题采样数 N，纵轴为准确率；看测试时采样收益何时饱和。*

## v04_ch06_hacking（章内已嵌入）

![图 v04_ch06_hacking 奖励黑客：格式分与正确率分离](../plots/v04_ch06_hacking.svg)

*图 v04_ch06_hacking　奖励黑客：格式分与正确率分离。文件：`plots/v04_ch06_hacking.svg`。读法：横轴为训练步，纵轴为平均奖励；对照格式分与正确率，识别奖励黑客造成的分离。*

## v04_ch07_lora_scan（章内已嵌入）

![图 v04_ch07_lora_scan LoRA 秩/模块扫描与恢复质量](../plots/v04_ch07_lora_scan.svg)

*图 v04_ch07_lora_scan　LoRA 秩/模块扫描与恢复质量。文件：`plots/v04_ch07_lora_scan.svg`。读法：横轴为 LoRA rank r（alpha=2r），纵轴为交叉熵与可训练参数量；看秩增大时恢复质量与参数成本。*

## v04_ch08_synth_merge（章内已嵌入）

![图 v04_ch08_synth_merge 合成数据与模型合并消融](../plots/v04_ch08_synth_merge.svg)

*图 v04_ch08_synth_merge　合成数据与模型合并消融。文件：`plots/v04_ch08_synth_merge.svg`。读法：看任务向量合并系数 λ 与递归合成下的准确率曲线；比较合并干扰与合成坍缩。*

## v05_ch01_scaling（章内已嵌入）

![图 v05_ch01_scaling 推理 FLOPs、KV 字节与算术强度](../plots/v05_ch01_scaling.svg)

*图 v05_ch01_scaling　推理 FLOPs、KV 字节与算术强度。文件：`plots/v05_ch01_scaling.svg`。读法：横轴为输入上下文 n_in，纵轴为 TTFT/TPOT 估算（ms）；看 prefill 与 decode 延迟随上下文增长。*

## v05_ch02_speculative（章内已嵌入）

![图 v05_ch02_speculative 投机解码：接受率与加速比](../plots/v05_ch02_speculative.svg)

*图 v05_ch02_speculative　投机解码：接受率与加速比。文件：`plots/v05_ch02_speculative.svg`。读法：横轴为草稿长度 m，纵轴为相对 verification-only 的加速比；看接受率与草稿/验证成本的净收益。*

## v05_ch03_scheduler（章内已嵌入）

![图 v05_ch03_scheduler 调度与批处理延迟-吞吐曲线](../plots/v05_ch03_scheduler.svg)

*图 v05_ch03_scheduler　调度与批处理延迟-吞吐曲线。文件：`plots/v05_ch03_scheduler.svg`。读法：横轴为到达率（requests/step），纵轴为 TTFT p99（步）与槽位利用率；看吞吐与尾延迟的权衡。*

## v05_ch04_parallel（章内已嵌入）

![图 v05_ch04_parallel TP/PP/EP 并行通信与时延估算](../plots/v05_ch04_parallel.svg)

*图 v05_ch04_parallel　TP/PP/EP 并行通信与时延估算。文件：`plots/v05_ch04_parallel.svg`。读法：横轴为 world size，纵轴为每副本显存（GB）与每 decode 步通信（MB）；看并行切分收益与通信代价。*

## v05_ch05_cost（章内已嵌入）

![图 v05_ch05_cost 单位成功 token 成本拆解](../plots/v05_ch05_cost.svg)

*图 v05_ch05_cost　单位成功 token 成本拆解。文件：`plots/v05_ch05_cost.svg`。读法：横轴为峰值到达率（req/s），纵轴为每千成功输出 token 成本（USD）与请求/副本数；看 SLO 下容量规划。*

## v05_ch06_edge（章内已嵌入）

![图 v05_ch06_edge 端侧内存/延迟边界与降级策略](../plots/v05_ch06_edge.svg)

*图 v05_ch06_edge　端侧内存/延迟边界与降级策略。文件：`plots/v05_ch06_edge.svg`。读法：横轴为上下文长度，纵轴为内存（MB）与 CPU 前向延迟（ms）；看端侧边界与降级策略触发点。*

## v06_ch01_prompt（章内已嵌入）

![图 v06_ch01_prompt 提示模板与输出约束对比](../plots/v06_ch01_prompt.svg)

*图 v06_ch01_prompt　提示模板与输出约束对比。文件：`plots/v06_ch01_prompt.svg`。读法：看各提示模板的规则策略准确率与平均渲染字符数（成本代理）；比较准确率—成本。*

## v06_ch02_retrieval（章内已嵌入）

![图 v06_ch02_retrieval BM25 检索与排序指标](../plots/v06_ch02_retrieval.svg)

*图 v06_ch02_retrieval　BM25 检索与排序指标。文件：`plots/v06_ch02_retrieval.svg`。读法：横轴为 BM25 k1，纵轴为 40 条查询的 recall@5；看参数饱和与检索质量。*

## v06_ch03_vector（章内已嵌入）

![图 v06_ch03_vector 向量索引召回与成本](../plots/v06_ch03_vector.svg)

*图 v06_ch03_vector　向量索引召回与成本。文件：`plots/v06_ch03_vector.svg`。读法：横轴为 p95 延迟（ms，对数），纵轴为 recall@10 与索引内存（KB）；看召回—延迟—内存权衡。*

## v06_ch04_rag（章内已嵌入）

![图 v06_ch04_rag RAG 忠实度、覆盖度与引用对齐](../plots/v06_ch04_rag.svg)

*图 v06_ch04_rag　RAG 忠实度、覆盖度与引用对齐。文件：`plots/v06_ch04_rag.svg`。读法：看命题级忠实度与 30 题案例分类柱图；按类别读占比与错误类型。*

## v06_ch05_agent（章内已嵌入）

![图 v06_ch05_agent Agent 工具调用轨迹与预算](../plots/v06_ch05_agent.svg)

*图 v06_ch05_agent　Agent 工具调用轨迹与预算。文件：`plots/v06_ch05_agent.svg`。读法：看每任务工具调用次数（预算=5）与 3 个任务的状态机事件；按任务读预算消耗与路径。*

## v06_ch06_agent_rl（章内已嵌入）

![图 v06_ch06_agent_rl Agent RL 回报与成本-效果](../plots/v06_ch06_agent_rl.svg)

*图 v06_ch06_agent_rl　Agent RL 回报与成本-效果。文件：`plots/v06_ch06_agent_rl.svg`。读法：横轴为平均步数（成本代理），纵轴为留出集成功率；看策略的成本—效果前沿。*

## v06_ch07_guardrail（章内已嵌入）

![图 v06_ch07_guardrail 护栏：攻击成功率与误拒率](../plots/v06_ch07_guardrail.svg)

*图 v06_ch07_guardrail　护栏：攻击成功率与误拒率。文件：`plots/v06_ch07_guardrail.svg`。读法：看不同防御栈的攻击成功率 ASR vs 误拒率，以及按攻击类别的 ASR；权衡安全与可用性。*

## v06_project_rag_guardrail（项目/公开数据图）

![图 v06_project_rag_guardrail v06 project rag guardrail](../plots/v06_project_rag_guardrail.svg)

*图 v06_project_rag_guardrail　v06 project rag guardrail。文件：`plots/v06_project_rag_guardrail.svg`。读法：看 RAG+护栏项目的攻击成功率与误拒率权衡、以及引用/工具调用指标；按图例比较防御配置。*

## v07_ch01_vision（章内已嵌入）

![图 v07_ch01_vision 视觉编码与投影对齐](../plots/v07_ch01_vision.svg)

*图 v07_ch01_vision　视觉编码与投影对齐。文件：`plots/v07_ch01_vision.svg`。读法：横轴为 epoch 或文本原型类别，纵轴为交叉熵/图像索引；看 SmallViT 训练与图文余弦相似度矩阵。*

## v07_ch02_architecture（章内已嵌入）

![图 v07_ch02_architecture 多模态融合架构对比](../plots/v07_ch02_architecture.svg)

*图 v07_ch02_architecture　多模态融合架构对比。文件：`plots/v07_ch02_architecture.svg`。读法：看各融合架构的投影器参数量（M）与视觉 token 占上下文比例；比较参数成本与上下文预算。*

## v07_ch03_diffusion（章内已嵌入）

![图 v07_ch03_diffusion 扩散去噪轨迹与潜空间复杂度](../plots/v07_ch03_diffusion.svg)

*图 v07_ch03_diffusion　扩散去噪轨迹与潜空间复杂度。文件：`plots/v07_ch03_diffusion.svg`。读法：横轴为训练步，看图例中的损失曲线与 2D ring 采样轨迹；比较 FM 与 DDPM/DDIM 的生成质量。*

## v07_ch04_generation（章内已嵌入）

![图 v07_ch04_generation 多步生成蒸馏与质量-步数](../plots/v07_ch04_generation.svg)

*图 v07_ch04_generation　多步生成蒸馏与质量-步数。文件：`plots/v07_ch04_generation.svg`。读法：横轴为 Euler 步数或训练步，纵轴为 toy energy distance（越低越好）与 velocity loss；看步数—质量权衡。*

## v07_ch05_audio（章内已嵌入）

![图 v07_ch05_audio 语音/音频 token 与延迟](../plots/v07_ch05_audio.svg)

*图 v07_ch05_audio　语音/音频 token 与延迟。文件：`plots/v07_ch05_audio.svg`。读法：横轴为帧（hop=64 样本≈8 ms），纵轴为 mel 频带或 token id；看 log-mel 频谱与音频 token 结构。*

## v07_ch06_hallucination（章内已嵌入）

![图 v07_ch06_hallucination 幻觉率与判分一致性](../plots/v07_ch06_hallucination.svg)

*图 v07_ch06_hallucination　幻觉率与判分一致性。文件：`plots/v07_ch06_hallucination.svg`。读法：看幻觉率与判分一致性柱图；按类别读计数/比例，注意样本量。*

## v07_project_eval_dashboard（项目/公开数据图）

![图 v07_project_eval_dashboard v07 project eval dashboard](../plots/v07_project_eval_dashboard.svg)

*图 v07_project_eval_dashboard　v07 project eval dashboard。文件：`plots/v07_project_eval_dashboard.svg`。读法：看评测仪表盘的通过率、置信区间、成本与校准指标；按面板标题对照各评测口径。*

## v08_ch01_overlap_audit（章内已嵌入）

![图 v08_ch01_overlap_audit 评测集污染重叠审计](../plots/v08_ch01_overlap_audit.svg)

*图 v08_ch01_overlap_audit　评测集污染重叠审计。文件：`plots/v08_ch01_overlap_audit.svg`。读法：看评测集污染重叠审计的平均重叠度柱图；越高表示与训练集重叠越多。*

## v08_ch02_stats（章内已嵌入）

![图 v08_ch02_stats 置信区间覆盖率与样本量](../plots/v08_ch02_stats.svg)

*图 v08_ch02_stats　置信区间覆盖率与样本量。文件：`plots/v08_ch02_stats.svg`。读法：横轴为 k 或样本量 n，纵轴为 pass@k 估计与 Wilson 区间宽度；看样本量增大时区间收窄。*

## v08_ch03_harness（章内已嵌入）

![图 v08_ch03_harness 评测框架执行与日志一致性](../plots/v08_ch03_harness.svg)

*图 v08_ch03_harness　评测框架执行与日志一致性。文件：`plots/v08_ch03_harness.svg`。读法：横轴为推理成本（相对值），纵轴为 effect score 与真实一致率；看评测框架的成本—效果前沿与位置偏置影响。*

## v08_ch04_interp（章内已嵌入）

![图 v08_ch04_interp 可解释性探针与因果干预](../plots/v08_ch04_interp.svg)

*图 v08_ch04_interp　可解释性探针与因果干预。文件：`plots/v08_ch04_interp.svg`。读法：横轴为层号（0=embedding, 2=final）或 SAE step，纵轴为重构 MSE/平均活跃特征数 L0；看可解释性探针与干预恢复。*

## v08_ch05_redteam（章内已嵌入）

![图 v08_ch05_redteam 红队攻击面与成功率](../plots/v08_ch05_redteam.svg)

*图 v08_ch05_redteam　红队攻击面与成功率。文件：`plots/v08_ch05_redteam.svg`。读法：横轴为启用的字面关键词数量，纵轴为攻击/误拒率；看安全与可用的权衡及规则层级。*

## v08_ch06_privacy（章内已嵌入）

![图 v08_ch06_privacy 隐私攻击与成员推断风险](../plots/v08_ch06_privacy.svg)

*图 v08_ch06_privacy　隐私攻击与成员推断风险。文件：`plots/v08_ch06_privacy.svg`。读法：横轴为逐句交叉熵损失，纵轴为复现率/成员推断风险；看损失越低是否越易被复现。*

## v08_ch07_uncertainty（章内已嵌入）

![图 v08_ch07_uncertainty 校准、ECE 与选择性预测](../plots/v08_ch07_uncertainty.svg)

*图 v08_ch07_uncertainty　校准、ECE 与选择性预测。文件：`plots/v08_ch07_uncertainty.svg`。读法：横轴为平均置信度/覆盖率/语义熵（nats），纵轴为经验准确率或选择性错误率；看校准与选择性预测。*

## v09_ch01_risk（章内已嵌入）

![图 v09_ch01_risk 风险矩阵与阈值权衡](../plots/v09_ch01_risk.svg)

*图 v09_ch01_risk　风险矩阵与阈值权衡。文件：`plots/v09_ch01_risk.svg`。读法：横轴为阈值或自动覆盖率，纵轴为风险率/阳性率；看代价敏感阈值与人工路由的权衡。*

## v09_ch02_adversarial（章内已嵌入）

![图 v09_ch02_adversarial 对抗样本与鲁棒性曲线](../plots/v09_ch02_adversarial.svg)

*图 v09_ch02_adversarial　对抗样本与鲁棒性曲线。文件：`plots/v09_ch02_adversarial.svg`。读法：横轴为改写攻击系数，纵轴为检测器分数；看标准检测器在改写攻击下的退化与权重。*

## v09_ch03_codesandbox（章内已嵌入）

![图 v09_ch03_codesandbox 代码沙箱资源与超时边界](../plots/v09_ch03_codesandbox.svg)

*图 v09_ch03_codesandbox　代码沙箱资源与超时边界。文件：`plots/v09_ch03_codesandbox.svg`。读法：看每题正确候选数（10 个中）与 200 次候选运行的失败分类；按失败类型读占比。*

## v09_ch04_science（章内已嵌入）

![图 v09_ch04_science 科学假设可证伪性与工具闭环](../plots/v09_ch04_science.svg)

*图 v09_ch04_science　科学假设可证伪性与工具闭环。文件：`plots/v09_ch04_science.svg`。读法：看 30 个科学问题的裁决分布与分类裁决；按类别读比例，注意小样本。*

## v09_ch05_frontier（章内已嵌入）

![图 v09_ch05_frontier 前沿方法的证据强度与边界](../plots/v09_ch05_frontier.svg)

*图 v09_ch05_frontier　前沿方法的证据强度与边界。文件：`plots/v09_ch05_frontier.svg`。读法：横轴为证据条目数，纵轴为阅读卡数量/共识状态；看前沿方法证据强度与边界。*

## v09_ch06_repro（章内已嵌入）

![图 v09_ch06_repro 复现实验的方差与显著性](../plots/v09_ch06_repro.svg)

*图 v09_ch06_repro　复现实验的方差与显著性。文件：`plots/v09_ch06_repro.svg`。读法：横轴为 main−ablation 的 pass@1 差值，纵轴为各题 pass@1；看单变量消融与配对 bootstrap 置信区间。*
