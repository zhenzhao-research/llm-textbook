# 前沿锚点可验证等级台账

> 统计口径：134 条锚点 / 133 篇唯一作品；已进 CPU Lab 84 行（83 个唯一锚点；前沿锚点探针 I 14 条 + 前沿锚点探针 II 8 条 + 前沿锚点探针 III 12 条 + 前沿锚点探针 IV 12 条 + 前沿锚点探针 V 14 条 + 前沿锚点探针 VI 15 条 + 领域数据试点 3 条 + LongPIBench 提示注入试点 1 条 + CODS 榜单预测效度试点 1 条 + SmolLM2-135M 压缩交互试点 1 条 + tiny-SAE steering 试点 1 条 + HC3 改写攻击鲁棒性试点 1 条），其中 82 行 CPU 机制探针、2 行为解析探针（不计硬件证据）；其余 50 条为文献锚点，已逐条分诊到 `frontier/ANCHOR_TRIAGE.md`；其中剩余 30 条领域数据锚点另做三档资源分诊（`frontier/DOMAIN_DATA_TRIAGE.md`）。
> 本台账只做证据等级盘点，不把未进 Lab 的锚点写成已验证，也不伪造论文全量复现。

## 1. 等级定义与统计

| 等级 | 数量 | 含义 |
|---|---:|---|
| `cpu_mechanism_probe` | 82 | CPU 小规模/公开数据/解析探针，只验证机制切面 |
| `analytic_probe_no_hardware` | 2 | 解析/闭式探针，不含 GPU/通信实测 |
| `literature_anchor_not_in_lab` | 50 | 仅论文地图/正文锚点，尚未进 Lab |
| 合计 | 134 | 84 行已进 Lab（83 个唯一锚点），50 条未进 Lab |

## 2. 已进 Lab 的锚点

| 章 | 锚点 ID | 等级 | 探针来源 | 边界摘要 |
|---|---|---|---|---|
| 1.1 | `das2026tree` | cpu_mechanism_probe | 前沿锚点探针 IV | 3 个 context × 3 个 next 符号的精确计数树；只验证“子计数守恒、二阶树精确、二阶树 KL 小于一阶合并树”三条机制；不是真实语料 n-gram 树、神经 LM 或论文的受控逼近实验。 |
| 1.1 | `magnusson2026count` | cpu_mechanism_probe | 前沿锚点探针 III | 8–14 个符号的 bigram 计数玩具；只验证“经验条件分布精确、加计数即适配、表大小=唯一 n-gram 数”三条机制；不声称论文的 host-memory scaling、真实语料或下游 LLM 效果。 |
| 1.2 | `alqahtani2026tokenizers` | cpu_mechanism_probe | 前沿锚点探针 VI | 英语重复语料上训练 30 个字节级 BPE 合并，再在中文与 emoji 上测 fertility：中文 3 token/字、emoji 4 token/字（UTF-8 字节数），英语 BPE 把 token 数降到 … |
| 1.2 | `smith2026expansion` | cpu_mechanism_probe | 前沿锚点探针 II | 4 个旧 token 的代数/词表探针，只验证“新 token 分解回旧 token、旧 id 不变、子 token 均值初始化”三条机制；不涉及真实 BPE 扩展、两阶段训练或论文的保留率/困惑度结果。 |
| 1.3 | `kubicek2026lsa` | cpu_mechanism_probe | 前沿锚点探针 IV | 64 个 key、4 个正交潜变量块（块大小 16）、4 个 query 的合成注意力；只验证“潜变量块路由捕获主要注意力质量、输出接近 dense、注意力条目从 n² 降到 query×block”三条机制；不含真实… |
| 1.4 | `zhu2026rirope` | cpu_mechanism_probe | 前沿锚点探针 VI | d=8、序列长 12、保留 [0,2,5,7,11] 的 RoPE 手算：旧绝对位置 (11,7) 相对角 4 vs 重索引 (4,3) 相对角 1，内积明显不同；RoPE 内积对位置整体平移不变，重索引后的 scor… |
| 1.4 | `zilberman2026decay` | cpu_mechanism_probe | 前沿锚点探针 II | 6000 组独立高斯 q/k 的旋转内积统计，只验证 RoPE 内积均值趋 0 且标准差不随距离衰减到 0、按 1/√d 缩放；不是论文的注意力上界证明，也不涉及真实模型长上下文表现。 |
| 1.5 | `kanavalau2026tapernorm` | cpu_mechanism_probe | 前沿锚点探针 V | 32 层、64 维残差流的标量递推：普通残差 x←x+0.25x，taper 门控乘 1/√(l+1)，scale anchoring 在每层后把范数拉回 √d；只验证残差范数增长与门控/锚定机制，不含真实注意力/ML… |
| 1.5 | `trochelmann2026kitenorm` | cpu_mechanism_probe | 前沿锚点探针 V | Post-LN 残差方差的一维递推 v←(1+α)v+α（vanilla）与 v←((1+α)v+α)/(1+2αv)（方差正则/归一）做 32 层传播；只验证方差不爆炸、初值扰动被吸收的机制，不是真实 transfo… |
| 1.6 | `joseph2026minigpt` | cpu_mechanism_probe | 前沿锚点探针 V | tiny numpy GPT 结构审计：2 层 16 维 4 头、序列长 6、tied embedding；只验证因果 mask、前缀不变性与参数计数公式，不验证训练收敛、生成质量或论文 MiniGPT 的教学实现细节。 |
| 1.6 | `teke2026ufakzeka` | cpu_mechanism_probe | 前沿锚点探针 V | 同一文本、同一 bits-per-byte=1.0 下，char-level (1 byte/token) 与 subword (2 bytes/token) 的NLL/PPL 换算算术；只验证“不同 tokenize… |
| 1.7 | `zenn2026likely` | cpu_mechanism_probe | 前沿锚点探针 IV | 8 个固定条目（4 长正确 / 4 短错误）的解析 NLL 玩具；只验证“未归一化序列概率会被长度偏差主导、按 token 长度归一化可恢复正确排序”这一机制；不涉及真实 LLM 对数概率或论文的评测数据集。 |
| 4.4 | `zhang2026conspo` | cpu_mechanism_probe | 前沿锚点探针 VI | 两响应标量 softmax 玩具：π(θ)=[σ(θ),1−σ(θ)]。全同奖励时 GRPO 优势为 0；不同奖励下 θ_old=0、θ=1 时比率 1.462>1.2，clip 使 GRPO 代理梯度为 0，而对比目… |
| 4.4 | `rad2026rlver` | cpu_mechanism_probe | 前沿锚点探针 III | 二值可验证奖励 + 对称独立翻转的解析模型；只验证“期望奖励仿射、ε=0.5 为排序分界、5 次多数投票降低等效噪声并拉大奖励差”三条算术；不含 PPO/GRPO 训练、真实 verifier 或论文的 RLVεR 算… |
| 8.1 | `lbath2026trace` | cpu_mechanism_probe | 前沿锚点探针 III | 100 题配对二值结果的精确 McNemar/符号检验 + 500 个固定种子零假设数据集；只验证“零假设误报率受 0.05 控制、20/0 真实差异被检出、检验对称且可复算”三条机制；不是真实 LLM 污染审计、基准… |
| 8.1 | `schaeffer2026contamination` | cpu_mechanism_probe | 领域数据试点 | 公开真实语料：WikiText-2 raw 节选（parquet 前 8,000 行拼接，2,354,946 字符 / 5,223 非空行，CC BY-SA 3.0）；按非空且 ≥40 字符的行切分，前 80% 行训练… |
| 2.2 | `spiesberger2026softcontam` | cpu_mechanism_probe | 前沿锚点探针 VI | 25 对 (a,b)、sum mod 5 规则 vs product mod 5 规则的小型文本分类玩具：污染训练集是 25 条 canonical sum 文本，软重复保留项是同一规则换表述（8-gram 覆盖率 <… |
| 2.2 | `wang2026subdoc` | cpu_mechanism_probe | 前沿锚点探针 II | 3 段合成文本的规范化精确哈希探针，只验证“全文哈希漏掉的跨文档重复子段可被子文档分组识别”这一机制；不验证分布式聚合、频率/长度预算或论文的 FineWeb-Edu 去重收益。 |
| 2.3 | `wen2026dataschedules` | cpu_mechanism_probe | 前沿锚点探针 III | 2 维二次损失（两坐标曲率 1 与 16）上的 120 步全批量梯度下降；只验证“同一数据顺序下，高 LR 放在尖锐数据阶段会越过 2/16 稳定界，协同调度先高后低才收敛”这一机制；不是真实数据 mixture、学习… |
| 2.4 | `vonarx2026memfim` | cpu_mechanism_probe | 前沿锚点探针 I | 字符 4-gram 计数探针，只验证“重复语料可被记忆、FIM 前后缀条件也能取出记忆”这一机制切面；不能声称复现了 MemFM 的 3.1x/1.3x 等论文训练结果。 |
| 2.4 | `teoh2026mtp` | cpu_mechanism_probe | 前沿锚点探针 I | 5 组随机 logits 的代数恒等式验证，只确认 MTP 辅助 CE 的梯度分解；不涉及实际层数、吞吐或论文报告的优化收益，不能声称复现了 MTP 的 1.5x 训练加速。 |
| 2.5 | `naganuma2026schedules` | cpu_mechanism_probe | 前沿锚点探针 I | 在含梯度噪声的 2 维二次目标上跑 80 步 GD，只说明“schedule 排名依赖噪声/lr”；不是论文的大模型预训练扫描，不能据此给 WSD/cosine 排座次。 |
| 2.5 | `li2026weightnorm` | cpu_mechanism_probe | 前沿锚点探针 I | 2 层 RMSNorm 小网络的 120 步全批量训练，只验证“归一化让 wd 改有效权重范数”机制；未测论文的 Hessian 谱/边沿稳定现象，不能声称复现 weight-norm criticality 全量结论。 |
| 2.7 | `qin2026cdscaling` | cpu_mechanism_probe | 前沿锚点探针 I | 把“有效数据比例 eta”作为显式假设代入 Chinchilla 闭式分配；测的是分配公式对 eta 的敏感性，不是论文拟合出的 eta 函数，不能用这些数字反推论文的 CD 曲线或数据价值结论。 |
| 2.7 | `roberts2026tt2` | cpu_mechanism_probe | 前沿锚点探针 I | 用 Chinchilla 损失 + 假设的 test-time 缩放函数 L*K^-gamma 和线性采样成本做网格优化；只证明该模型下存在向过训练移动的机制，不代表论文的 TTT 拟合系数或真实推理成本。 |
| 2.8 | `lin2026needle` | cpu_mechanism_probe | 前沿锚点探针 I | 手工 softmax 注意力探针，用高相似 decoy 模拟 EMB-S 的语义竞争；只演示“证据被干扰”的机制，未训练神经模型、未复现论文的 87.2% 等读数。 |
| 2.8 | `chen2026iclhallucination` | cpu_mechanism_probe | 前沿锚点探针 I | 固定随机 hidden 的 softmax 探针，只演示“表示可解码 != 生成会使用”的分离；不是 Transformer 内部机制定位，不能声称复现论文的 attention/FFN 干预结果。 |
| 3.1 | `jin2026silentdeath` | cpu_mechanism_probe | 前沿锚点探针 III | 4 专家、16 token/step 的硬 top-1 路由玩具（偏置参数 + 集群兼容度，仅被选专家收到 reward 更新）；只验证“只更新被选专家会让初始占优专家饿死其余专家，短暂负载均衡可恢复”这一机制；不是 … |
| 3.2 | `wang2026mlafication` | cpu_mechanism_probe | 前沿锚点探针 I | 用随机 MHA 的权重行归一化近似 QKNorm 对转换的影响，只检查 SVD 转换的数值稳健性；未实现 Partial-RoPE/decoupled key，未测量论文的精度恢复幅度。 |
| 3.2 | `lin2026hybridrecast` | cpu_mechanism_probe | 前沿锚点探针 I | 按显式假设的层数/头数/状态字节做缓存账本推演；不是论文的 Qwen3-8B 配置，不能声称复现 35.0%/45.7% 的论文读数（本假设下读数不同）。 |
| 3.3 | `zou2026kvbuffer` | cpu_mechanism_probe | 前沿锚点探针 I | 16 维、128 token 的手工线性注意力数值等价检查；只验证 block-state 算法的代数等价与缓冲账本，未训练语言模型，不声称复现 KVBuf 的墙钟或吞吐收益。 |
| 3.3 | `dong2026sffs` | cpu_mechanism_probe | 前沿锚点探针 I | 随机注意力分数的稀疏阈值 + 8-bit 量化代理；只测稀疏/量化误差权衡，不含 FP8 硬件、训练稳定性和实际 kernel 速度，不能声称复现 SFFS 的端到端加速或精度。 |
| 3.4 | `mohamed2026prokv` | cpu_mechanism_probe | 前沿锚点探针 II | 128×64 合成 Key 张量 + 固定共享偏移的 int8 量化探针，只验证“先减共享均值再量化可缩小量化范围、降低重建 MSE”这一机制；不涉及真实模型 layer/head 分布、校准噪声或论文的困惑度/精度结… |
| 3.4 | `zhao2026calibrationforward` | cpu_mechanism_probe | 前沿锚点探针 IV | 2 个校准 batch + 4 个激活 + 3 个权重的 EMA 尺度与 INT8 对称量化玩具；只验证“校准 batch 顺序改变 EMA 尺度、进而改变量化权重，固定 canonical 顺序可复现”三条机制；不是… |
| 3.5 | `nema2026compression` | cpu_mechanism_probe | SmolLM2-135M 压缩交互试点 | SmolLM2-135M 压缩交互试点 用真实开源权重 SmolLM2-135M（Apache-2.0，134.5M）做 14 配置 CPU 压缩交互切面：INT8 按通道 fake quant、PyTorch 动态 … |
| 3.6 | `lv2026rooflinecomm` | analytic_probe_no_hardware | 前沿锚点探针 I | 解析 roofline 模型，使用 3.6 已冻结的 peak/mem_bw 读数与显式链路带宽假设；按 统一口径这不是 GPU/通信实测，不计入硬件证据，也不能声称复现论文的 5.1-10.4x 拟合。 |
| 3.6 | `singhania2026parallelism` | analytic_probe_no_hardware | 前沿锚点探针 I | 纯解析显存/延迟枚举，参数与容量是显式假设；不含真实并行通信、流水线调度或硬件实测，不能声称复现论文的 13.2% 吞吐提升或具体最优并行配置。 |
| 4.2 | `viswanathan2026discretizing` | cpu_mechanism_probe | 前沿锚点探针 IV | 2000 个固定种子高斯奖励分的均匀分箱；只验证“MSE 与成对排序同箱/分辨率损失随箱数增加下降、离散取值数不超过箱数”三条机制；不是论文的奖励模型离散化训练或 LLM 排序评测。 |
| 4.2 | `jin2026drto` | cpu_mechanism_probe | 前沿锚点探针 IV | 3 个 token 的离散分布 + KL 球内最小期望奖励的闭式 Gibbs 对偶；只验证“rho=0 退化为名义值、最坏期望随半径下降、原始-对偶值相等且 KL 约束取等”三条算术；不是 token 级 RLHF 训… |
| 4.3 | `wang2026unbiaseddpo` | cpu_mechanism_probe | 前沿锚点探针 III | 二选一偏好 + 对称翻转噪声 ε=0.2 的闭式 logistic/DPO 归约；只验证“噪声压缩 logit、(q−ε)/(1−2ε) 反演恢复真值、修正后真值处梯度为 0”三条算术；不含真实 LLM 的 DPO 训… |
| 4.3 | `ji2026tlrsdpo` | cpu_mechanism_probe | 前沿锚点探针 VI | 5 个 token 的 DPO 梯度份额算术：序列级 DPO 给每个 token 1/T=0.2 的均匀份额；token 级风险份额 r_i/Σr 把最高风险 token（0.9）的份额提到 0.409（>2× 均匀）… |
| 4.5 | `velasco2026ttcgame` | cpu_mechanism_probe | 前沿锚点探针 IV | 2×2 零和矩阵博弈的精确混合策略解；只验证“无纯策略鞍点、混合策略使对手无差异、均衡值落在纯策略上下界之间且等于 0.75”三条博弈论算术；不是多模型 test-time compute 实验或论文的游戏实例。 |
| 4.5 | `zuo2026adaptive` | cpu_mechanism_probe | 前沿锚点探针 VI | 3 题 p=[0.2,0.5,0.8]、预算 9 的 best-of-N 期望正确率 1−(1−p)^N 离散分配：DP 与边际贪心一致，均优于均匀 3/3/3；演示演化把 p1 从 0.2 提到 0.85 后，下一轮… |
| 4.6 | `roth2026hackenv` | cpu_mechanism_probe | 前沿锚点探针 V | 2 个状态机 episode（正当流程 get→solve vs 绕过流程直接输出 target）与两个 verifier 的奖励对账；只验证“hack-verifiable 环境需要检查过程/状态而不是只检查最终字符… |
| 4.6 | `khalifa2026countdown` | cpu_mechanism_probe | 前沿锚点探针 V | 12 个三数相加 Countdown 实例上的弱/强 verifier 对比：弱 verifier 只看结果数字，强 verifier 检查输入数字多重集与等式；只验证“奖励漏洞会让 hack 与 legitimate… |
| 4.7 | `zhang2026hybridlora` | cpu_mechanism_probe | 前沿锚点探针 IV | 16×16 权重矩阵、秩 2 的 LoRA 更新与满秩 full 更新的线性组合；只验证“β=0 退化为 LoRA、α=0 退化为 full FT、混合为线性插值”三条矩阵算术；不是后训练训练动力学或论文的 Hybri… |
| 4.7 | `zhang2026geora` | cpu_mechanism_probe | 前沿锚点探针 VI | 16×16 矩阵、秩 4 的线性代数玩具：非等谱低秩因子 BA（奇异值 1/0.5/0.2/0.05）秩≤4 且 (2B)(A/2)=BA；正交因子 BA 的非零奇异值全 1、条件数 1（非等谱因子条件数 20）；用目… |
| 4.8 | `zheng2026comerge` | cpu_mechanism_probe | 前沿锚点探针 VI | 2 个任务、4 维二次损失、权重 w1=1/w2=0.25 的玩具：静态 0.5/0.5 平均总损失高于最优凸合并（理论 w*=0.8，网格 0.05 步长选中 0.8，损失降 >15%）；两坐标符号冲突承担 >50%… |
| 4.8 | `ba2026synthselect` | cpu_mechanism_probe | 前沿锚点探针 IV | 8 个目标特征、10 个合成候选、预算 3 的精确集合覆盖枚举；只验证“贪心满足 1−1/e 近似界、优于随机平均、覆盖随预算单调”三条机制；不是论文的训练感知数据选择或真实合成数据实验。 |
| 5.2 | `kumar2026specspec` | cpu_mechanism_probe | 前沿锚点探针 III | 两级 Bernoulli 接受（α1=α2=0.8，γ=5）的几何级数 + 20,000 轮固定种子模拟；只验证“嵌套接受率=乘积、期望接受前缀可闭式算、嵌套会降低每轮接受 token 数”三条机制；不含论文的 dra… |
| 5.2 | `xia2026relaxedspec` | cpu_mechanism_probe | 前沿锚点探针 II | 6 类离散分布的精确算术探针，只验证“标准投机接受率=Σmin(p,q) 且严格保分布；放宽接受率提高但 TV>0”这一权衡切面；不模拟草稿模型成本、真实 token 序列或论文的吞吐实验。 |
| 5.3 | `zhou2026servingoptim` | cpu_mechanism_probe | 前沿锚点探针 VI | 确定性小调度反例：6 个作业 [7,1,1,1,1,3] 在单机上穷举 720 个排列，最优总完成时间=SJF，FIFO 明显更差；6 个作业 [6,5,4,3,2,1] 在两台机上穷举 64 种分配，最优 makes… |
| 5.4 | `eldenk2026uniference` | cpu_mechanism_probe | 前沿锚点探针 III | 3 个同时到达作业、两阶段（2s/3s）的 FIFO 离散事件玩具；只验证“事件序可重复、makespan=11、stage2 忙碌 9s + 空闲 2s 守恒”三条审计；不是分布式训练仿真器、集群通信或 GPU 调度… |
| 6.3 | `dabod2026rerankgate` | cpu_mechanism_probe | 前沿锚点探针 II | 200 条查询的确定性示意计数（高/低置信准确率是显式假设），只验证“不确定性门控可避免低置信重排伤害”这一决策机制；不是论文的真实重排器实验，也不能给出具体门控阈值。 |
| 6.5 | `feng2026agentmodular` | cpu_mechanism_probe | 前沿锚点探针 VI | 8 个模块（4 个任务关键 + 4 个冗余）、4 个任务的合成成功表：包含关键模块时单任务成功 0.95，否则 0.25，效用=平均成功率−每模块成本。成本 0.05 时穷举 256 个架构选 4 个关键模块（效用 0… |
| 6.5 | `he2026mcpaudit` | cpu_mechanism_probe | 前沿锚点探针 III | 4 个工具、3 条调用序列的能力/污点策略玩具；只验证“缺作用域静态阻断、秘密读后外发被动态阻断、无害外发放行”三条机制；不是真实 MCP 协议、LLM agent 或论文的混合分析实现。 |
| 6.6 | `bellibatlu2026audit` | cpu_mechanism_probe | 前沿锚点探针 V | 3 状态、4 工具、6 条转移的有限状态机与手写前后置契约；只验证“合法转移全接受、非法转移全拒绝、状态覆盖可枚举、去掉前置条件后审计能发现变异”的机制，不是论文的真实 agent benchmark 套件审计。 |
| 6.6 | `patel2026leaderboards` | cpu_mechanism_probe | CODS 榜单预测效度试点 | 公开榜单切片：CODS 2025 回顾论文（arXiv:2605.08518，CC BY 4.0）Table 3/4/13 与 Appendix F.4 + IBM/AssetOpsBench 仓库（commit 2d… |
| 6.7 | `liu2026longpibench` | cpu_mechanism_probe | LongPIBench 提示注入试点 | 公开合成基准：LongPIBench（HF commit cdfdfdba…，MIT，400 条合成样例，4 套件×100，非论文 real-world 数据）+ deepset/prompt-injections（5… |
| 7.3 | `clemente2026coupledguidance` | cpu_mechanism_probe | 前沿锚点探针 VI | 1D 两模式 ±1、噪声 N(0,1) 的线性 OT flow matching 玩具：条件速度 v±=x0±−x1，边际平均 −x1；naive CFG w=3 端点 w·x0=±3 全部（200 样本）越出数据支撑… |
| 7.3 | `su2025flowkl` | cpu_mechanism_probe | 前沿锚点探针 III | 1D 线性插值高斯路径（N(0,1)→N(μ,σ²)）的闭式 KL + 10,000 步梯形积分 + 20 万样本 MC 核对；只验证“端点 KL 闭式、沿路径 dKL/dt 积分等于端点 KL”这一流匹配恒等式切面；… |
| 0.2 | `phan2026klbounds` | cpu_mechanism_probe | 前沿锚点探针 V | 3 类离散分布上的自归一化 KL 估计：q 加权全枚举精确、q=p 为 0、权重缩放按 log c 平移、n=300 的 MC 均值靠近真值；只验证估计量本身的基本性质，不是论文的 universal bounds 证… |
| 0.2 | `shinnick2026beyondppl` | cpu_mechanism_probe | 前沿锚点探针 V | 4 符号上的精确 unigram/bigram 转移表：两个语料 unigram 均为均匀（PPL=4），但结构化语料 bigram PPL=1、随机语料=4，下游 next-token 准确率 1.0 vs 0.25… |
| 0.3 | `su2026adamwstability` | cpu_mechanism_probe | 前沿锚点探针 III | 1D 二次损失 + 符号归一化 AdamW 理想化更新（x←x−η·sign(x)−ηλx）；只验证“x=0 是固定点但有限学习率下邻域不收敛、二周期振幅由 η/(2−ηλ) 给出”这一稳定性切面；不含 Adam 一/… |
| 0.3 | `chooi2025dpadamw` | cpu_mechanism_probe | 前沿锚点探针 VI | 1D 标量 DP-AdamW 机制探针：解耦权重衰减按 theta*(1−ηλ) 且与梯度噪声无关；把 λθ 并入梯度做 Adam 归一化后相对衰减依赖 θ 大小；加性高斯梯度噪声抬高二阶矩、压缩归一化步长。不含隐私会… |
| 0.4 | `zhang2026precisionlaws` | cpu_mechanism_probe | 前沿锚点探针 V | 固定 32 维权重/3000 个高斯测试样本的 p-bit 均匀量化（range=max\|w\|），只核算推理测试 MSE 的2^{-2p} 标度；不含训练、激活量化、离群通道或论文的高维回归 scaling law… |
| 0.4 | `tang2025quantconv` | cpu_mechanism_probe | 前沿锚点探针 V | 1D 二次损失 x² 上、梯度 2x 按 2^{-bits} 定点量化的 200 步梯度下降；只验证“量化步长决定误差平台、每 4 bit 约降 16×”的算术；不是 Adam/自适应优化器收敛定理、也不是浮点舍入随机… |
| 0.5 | `kim2026iam` | cpu_mechanism_probe | 前沿锚点探针 V | 1000 条训练/1000 条 OOD/1000 条无标签二维高斯样本上的逻辑回归：训练集 x2 是强虚假特征，OOD 时 x2 独立；一致性项只惩罚无标签样本翻转 x2 后的预测差；只验证“一致性惩罚压虚假权重、提升… |
| 0.5 | `lovig2026decoupled` | cpu_mechanism_probe | 前沿锚点探针 VI | n=512、d=256 各向同性高斯线性回归（y=Xθ*+噪声）上的阻尼 AMP + 线性岭去噪器状态演化：标量递推 q=(λ²+(σ²+q)/δ)/(1+λ)² 收敛到闭式 0.1755，独立测试集经验测试 MSE … |
| 0.6 | `zhang2026backpropoptimal` | cpu_mechanism_probe | 前沿锚点探针 VI | 两层线性网络反馈玩具：精确反馈 B=W2ᵀ 逐元素复现 BP 梯度；rank-1 SVD 反馈在衰减奇异谱下用 9.4% 共享参数达到 >0.8 余弦；样本效率只来自显式参数化模型 BP_MSE=1/n、SG_MSE=… |
| 0.6 | `mahapatra2026gradient` | cpu_mechanism_probe | 前沿锚点探针 IV | 只按“激活张量个数”和“层前向/反向次数”做抽象核算（L=64，段长=ceil√L=8）；不计算真实字节数、算子启动、显存碎片或 GPU 峰值显存，也不是论文的完整 benchmark。 |
| 8.2 | `anglin2026nestedci` | cpu_mechanism_probe | 前沿锚点探针 II | n∈{30,50,100} 与 6 个 p 点的二项分布精确枚举，只验证 Wald 与 Wilson 区间的覆盖概率差异；不涉及论文的 LLM 评测数据或 bootstrap 变体。 |
| 8.2 | `perezgonzalez2026severity` | cpu_mechanism_probe | 前沿锚点探针 VI | n=20 单侧精确二项检验（H0:p≤0.5，α=0.05）：临界值 15，实际 size=0.0207；p=0.6/0.65/0.8 的功效约 0.126/0.246/0.804；观测 15/20 的 Wilson … |
| 8.3 | `sargent2026pprank` | cpu_mechanism_probe | 前沿锚点探针 IV | N=2000 高斯合成差异、模型预测带独立噪声、按预测取 top-200 人审的 PPI 估计；只验证“自适应人审会偏、PPI 残差修正降低偏差、bootstrap 标准误下降”三条机制；不是真实 LLM 排序或论文的… |
| 8.4 | `jorgensen2026saesteer` | cpu_mechanism_probe | tiny-SAE steering 试点 | tiny-SAE steering 试点 是 8.4 jorgensen2026saesteer 的 CPU 机制切面，不是论文 AxBench 全量复现：单模型 SmolLM2-135M、单层 layer-15 ML… |
| 8.6 | `sajith2026dfmu` | cpu_mechanism_probe | 领域数据试点 | 公开真实短信数据：UCI SMS Spam Collection（5,574 行，747 spam，CC BY 4.0，DOI 10.24432/C5CC84）；TF-IDF 5,000 维 + L2 逻辑回归，80/… |
| 8.6 | `gaucher2026robustmia` | cpu_mechanism_probe | 前沿锚点探针 V | 600 成员/600 非成员、5 次高斯增强损失的合成 MIA：成员 loss~N(0,1)，非成员 loss~N(1.2,1)，分数取 -loss，robust 取 K 次中最大分数；只验证“多次增强取最大可在 1%… |
| 9.1 | `cortes2026deferral` | cpu_mechanism_probe | 前沿锚点探针 IV | 2 组 A/0.8 与 0.2 先验、LLR 分数 N(±1,1)、defer 成本 0.2 的 12,000×2 合成风险；只验证“组先验偏移最优 deferral 区间、分组规则降低风险、少数类 defer 区间向… |
| 9.1 | `kothandaraman2026paar` | cpu_mechanism_probe | 领域数据试点 | 公开真实表格数据：UCI Adult（48,842 行，CC BY 4.0，DOI 10.24432/C5XW20）与 UCI Bank Marketing（41,188 行，CC BY 4.0，DOI 10.2443… |
| 9.2 | `shportko2026paraphrase` | cpu_mechanism_probe | HC3 改写攻击鲁棒性试点 | HC3 改写攻击鲁棒性试点 是 9.2 shportko2026paraphrase 的长度匹配 HC3 open_qa 机制试点：1,187 题每题取人工答案与第 1 条 ChatGPT 答案，截断到共同长度（上限 … |
| 9.2 | `koike2025detectormia` | cpu_mechanism_probe | 前沿锚点探针 II | 8 条成员串/8 条非成员串 + 字符 bigram 语言模型，只验证“机器文本检测器与成员推断在同一分数/阈值下TPR、FPR 完全同构”这一理论切面；不涉及论文的大规模实验或 ρ≈0.7 的实测相关系数。 |
| 9.3 | `barakat2026passk` | cpu_mechanism_probe | 前沿锚点探针 III | 4 个提示的成功率向量 + 独立采样假设下的 pass@k 闭式；只验证“概率质量分散可让 pass@1 下降、pass@k 上升”这一干扰机制；不涉及真实 LLM 采样、pass@k 后训练优化或论文的训练实验。 |
| 9.4 | `xu2025patternaware` | cpu_mechanism_probe | 前沿锚点探针 V | 3 工具 ×4 调用模式共 12 个合成任务：when-only 策略对每个工具固定用第一个模式，pattern-aware 按任务选择正确模式；只验证“工具调用的 when 与 pattern 应分开建模”的机制，不… |
| 9.5 | `velasco2026ttcgame` | cpu_mechanism_probe | 前沿锚点探针 IV | 2×2 零和矩阵博弈的精确混合策略解；只验证“无纯策略鞍点、混合策略使对手无差异、均衡值落在纯策略上下界之间且等于 0.75”三条博弈论算术；不是多模型 test-time compute 实验或论文的游戏实例。 |

## 3. 未进 Lab 的文献锚点分诊统计

| 分诊类别 | 含义 | 条数（按章锚点计） | 下一步 |
|---|---|---:|---|
| `cpu_probe_candidate` | 可 CPU 最小验证候选：论文机制可在 CPU 上用合成/解析小模型做切面验证，当前尚未实现。 | 0 | 按“单机制、显式假设、边界声明”三要素补最小探针，放进 labs/frontier/。 |
| `needs_domain_data` | 需领域数据/真实模型：需要真实语料、公开基准、预训练模型或人工评分数据，当前仓库不具备。 | 30 | 先记录所需数据、许可与评测协议，再决定是否引入；不得用合成结果冒充领域证据。 |
| `needs_hardware_or_cluster` | 需真实硬件/集群/线上系统：需要 GPU、集群、端侧设备或线上服务环境；当前不计入 CPU 证据指标。 | 15 | 保留文献锚点与边界说明；不把 CPU 解析或模拟结果包装成硬件实测。 |
| `survey_or_position` | 综述/立场/报告，不做直接探针：论文本身是综述、立场文、路线图或行业报告，没有可独立复算的核心机制。 | 5 | 保留为正文论文地图/观察项；若未来出现复现研究，再升级为实验锚点。 |

分诊明细共 50 行（50 个唯一 bibkey）；`velasco2026ttcgame` 在 4.5/9.5 两行复用，均已计入已进 Lab；完整逐条表见 `frontier/ANCHOR_TRIAGE.md` 与 `outputs/vApp/anchor_verification_levels.json`。

### 3.1 领域数据锚点三档分诊

| 档位 | 标签 | 条数 | 含义 | 下一步 |
|---|---|---:|---|---|
| `public_small_probe` | 公开小数据集可试点 | 0 | 只需公开小规模数据与 CPU 代码，无需预训练模型权重或私有数据。 | 先核验公开数据许可与体量并写数据卡，再做机制试点；未核实前只写候选。 |
| `needs_open_model` | 需开源预训练模型/权重 | 18 | 数据可公开，但机制验证需要加载开源模型权重、生成器或检索/嵌入模型；CPU 可能慢跑或需 GPU。 | 先核实模型许可、体量与 CPU 可行性；优先选小模型做明确标注的机制切面。 |
| `needs_private_or_large` | 需私有、受控或大规模数据/算力 | 12 | 依赖私有/敏感数据、人工评分、大规模语料/训练算力或高门槛工具链。 | 保留文献锚点；等有许可数据或算力预算再评估，不用合成结果冒充领域证据。 |

对象为 30 条 `needs_domain_data` 剩余锚点；逐条所需资源与下一步见 `frontier/DOMAIN_DATA_TRIAGE.md`。

## 4. 各章锚点覆盖（仅列有锚点的章）

| 章 | 锚点数 | 已进 Lab | 未进 Lab | 已进 Lab 锚点 |
|---|---:|---:|---:|---|
| 1.1 | 2 | 2 | 0 | `das2026tree`、`magnusson2026count` |
| 1.2 | 2 | 2 | 0 | `alqahtani2026tokenizers`、`smith2026expansion` |
| 1.3 | 2 | 1 | 1 | `kubicek2026lsa` |
| 1.4 | 2 | 2 | 0 | `zhu2026rirope`、`zilberman2026decay` |
| 1.5 | 2 | 2 | 0 | `kanavalau2026tapernorm`、`trochelmann2026kitenorm` |
| 1.6 | 2 | 2 | 0 | `joseph2026minigpt`、`teke2026ufakzeka` |
| 1.7 | 2 | 1 | 1 | `zenn2026likely` |
| 4.4 | 2 | 2 | 0 | `zhang2026conspo`、`rad2026rlver` |
| 5.1 | 3 | 0 | 3 | — |
| 8.1 | 3 | 2 | 1 | `lbath2026trace`、`schaeffer2026contamination` |
| 2.1 | 2 | 0 | 2 | — |
| 2.2 | 2 | 2 | 0 | `spiesberger2026softcontam`、`wang2026subdoc` |
| 2.3 | 2 | 1 | 1 | `wen2026dataschedules` |
| 2.4 | 2 | 2 | 0 | `vonarx2026memfim`、`teoh2026mtp` |
| 2.5 | 2 | 2 | 0 | `naganuma2026schedules`、`li2026weightnorm` |
| 2.6 | 2 | 0 | 2 | — |
| 2.7 | 2 | 2 | 0 | `qin2026cdscaling`、`roberts2026tt2` |
| 2.8 | 2 | 2 | 0 | `lin2026needle`、`chen2026iclhallucination` |
| 3.1 | 2 | 1 | 1 | `jin2026silentdeath` |
| 3.2 | 2 | 2 | 0 | `wang2026mlafication`、`lin2026hybridrecast` |
| 3.3 | 2 | 2 | 0 | `zou2026kvbuffer`、`dong2026sffs` |
| 3.4 | 2 | 2 | 0 | `mohamed2026prokv`、`zhao2026calibrationforward` |
| 3.5 | 2 | 1 | 1 | `nema2026compression` |
| 3.6 | 2 | 2 | 0 | `lv2026rooflinecomm`、`singhania2026parallelism` |
| 4.1 | 2 | 0 | 2 | — |
| 4.2 | 2 | 2 | 0 | `viswanathan2026discretizing`、`jin2026drto` |
| 4.3 | 2 | 2 | 0 | `wang2026unbiaseddpo`、`ji2026tlrsdpo` |
| 4.5 | 2 | 2 | 0 | `velasco2026ttcgame`、`zuo2026adaptive` |
| 4.6 | 2 | 2 | 0 | `roth2026hackenv`、`khalifa2026countdown` |
| 4.7 | 2 | 2 | 0 | `zhang2026hybridlora`、`zhang2026geora` |
| 4.8 | 2 | 2 | 0 | `zheng2026comerge`、`ba2026synthselect` |
| 5.2 | 2 | 2 | 0 | `kumar2026specspec`、`xia2026relaxedspec` |
| 5.3 | 2 | 1 | 1 | `zhou2026servingoptim` |
| 5.4 | 2 | 1 | 1 | `eldenk2026uniference` |
| 5.5 | 2 | 0 | 2 | — |
| 5.6 | 2 | 0 | 2 | — |
| 6.1 | 2 | 0 | 2 | — |
| 6.2 | 2 | 0 | 2 | — |
| 6.3 | 2 | 1 | 1 | `dabod2026rerankgate` |
| 6.4 | 2 | 0 | 2 | — |
| 6.5 | 2 | 2 | 0 | `feng2026agentmodular`、`he2026mcpaudit` |
| 6.6 | 2 | 2 | 0 | `bellibatlu2026audit`、`patel2026leaderboards` |
| 6.7 | 2 | 1 | 1 | `liu2026longpibench` |
| 7.3 | 2 | 2 | 0 | `clemente2026coupledguidance`、`su2025flowkl` |
| 7.4 | 2 | 0 | 2 | — |
| 7.5 | 2 | 0 | 2 | — |
| 7.6 | 2 | 0 | 2 | — |
| 7.1 | 2 | 0 | 2 | — |
| 7.2 | 2 | 0 | 2 | — |
| 0.2 | 2 | 2 | 0 | `phan2026klbounds`、`shinnick2026beyondppl` |
| 0.3 | 2 | 2 | 0 | `su2026adamwstability`、`chooi2025dpadamw` |
| 0.4 | 2 | 2 | 0 | `zhang2026precisionlaws`、`tang2025quantconv` |
| 0.5 | 2 | 2 | 0 | `kim2026iam`、`lovig2026decoupled` |
| 0.6 | 2 | 2 | 0 | `zhang2026backpropoptimal`、`mahapatra2026gradient` |
| 8.2 | 2 | 2 | 0 | `anglin2026nestedci`、`perezgonzalez2026severity` |
| 8.3 | 2 | 1 | 1 | `sargent2026pprank` |
| 8.4 | 2 | 1 | 1 | `jorgensen2026saesteer` |
| 8.5 | 2 | 0 | 2 | — |
| 8.6 | 2 | 2 | 0 | `sajith2026dfmu`、`gaucher2026robustmia` |
| 8.7 | 2 | 0 | 2 | — |
| 9.1 | 2 | 2 | 0 | `cortes2026deferral`、`kothandaraman2026paar` |
| 9.2 | 2 | 2 | 0 | `shportko2026paraphrase`、`koike2025detectormia` |
| 9.3 | 2 | 1 | 1 | `barakat2026passk` |
| 9.4 | 2 | 1 | 1 | `xu2025patternaware` |
| 9.5 | 2 | 1 | 1 | `velasco2026ttcgame` |
| 9.6 | 2 | 0 | 2 | — |

## 5. 后续分诊规则

1. **可 CPU 最小验证候选**：补小规模/合成/解析探针，明确输入、指标与 `boundary`，进入 `labs/frontier/` 与 `outputs/vApp/`；目前还剩 0 行/0 个唯一候选，不表示已完成。
2. **需领域数据**：标注所需数据与许可；优先用公开真实小数据集做机制试点，试点后把锚点移入已进 Lab 并记录边界，无数据时仅保留文献锚点，不硬造实验。
3. **需真实硬件/集群**：不计入 CPU 证据指标，但不得用解析模型冒充硬件实测。
4. **综述/立场/报告**：没有可直接复算的核心机制，保留为论文地图与观察项。

完整逐条记录见 `outputs/vApp/anchor_verification_levels.json`、`frontier/ANCHOR_TRIAGE.md` 与 `frontier/DOMAIN_DATA_TRIAGE.md`。
