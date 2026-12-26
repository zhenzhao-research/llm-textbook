# 全书符号表（v2.3-E1）

首次出现时按本表统一；若某章需要局部重载，必须在章内显式声明，且不跨章沿用。

## 模型与张量

| 符号 | 含义 | 形状/单位 | 出现章 |
|---|---|---|---|
| \(B\) | batch 大小 | 正整数 | 1.3、4.4、5.1 |
| \(n\) | 序列长度；必要时区分 \(n_q,n_k,n_{\text{in}},n_{\text{out}}\) | token 数 | 1.3、5.1 |
| \(L\) | Transformer 层数 | 正整数 | 1.5、5.1 |
| \(h\) | 注意力头数 | 正整数 | 1.3、5.1 |
| \(d_h\) | 每头维度，\(d_h=d_{\text{model}}/h\) | 正整数 | 1.3、5.1 |
| \(d_{\text{model}}\) | 残差流宽度 | 正整数 | 1.3、1.5、5.1 |
| \(d_{\text{ff}}\) | FFN 隐藏维度 | 正整数 | 1.5、5.1 |
| \(V\) | 词表大小 | 正整数 | 1.5、5.1 |
| \(P\) | 模型参数量（按 1.5 口径） | 个 | 5.1 |
| \(Q,K,V\) | 查询/键/值张量 | 单头 \([n_q,d_h]\), \([n_k,d_h]\), \([n_k,d_h]\)；多头加头维 | 1.3、5.1 |
| \(S\) | 注意力打分 \(QK^\top/\sqrt{d_h}\) | \([n_q,n_k]\) | 1.3 |
| \(A\) | 行 softmax 后的注意力权重 | \([n_q,n_k]\)，每行和为 1 | 1.3 |
| \(O\) | 注意力输出 \(AV\)（单头） | \([n_q,d_h]\) | 1.3 |
| \(M\) | 加法 mask | \([n_q,n_k]\)，屏蔽位 \(-\infty\) | 1.3 |
| \(W_Q,W_K,W_V,W_O\) | 注意力四个无偏置投影 | \([d_{\text{model}},d_{\text{model}}]\) | 1.3 |

说明：5.1 的 KV cache 公式中 \(V\) 表示 value 张量或 value 宽度；词表大小在 5.1 的 `GPTConfig` 里仍用 `vocab_size`，正文避免在同一段同时使用两种 \(V\)。mask 约定：布尔 `True=可见`；字符串 `"causal"` 为下三角；`is_causal=True` 只支持 \(n_q=n_k\)。

## 卷 1 语言模型、分词与训练

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(c,w\) | 上下文与下一 token（或字符） | — | 1.1 |
| \(N(c),N(c,w)\) | 上下文计数与续接计数 | 非负整数 | 1.1 |
| \(p_\alpha(w\mid c)\) | 加性平滑条件概率 | 分布 | 1.1 |
| \(\alpha\) | 加性平滑系数（1.1 局部；与 0.1 LoRA、4.4 clip 半径重载，章内声明） | \(>0\) | 1.1、0.1、4.4 |
| \(d\) | 回退绝对折扣（1.1 局部；与 4.4 的 \(d_{\text{model}}\) 无关） | \((0,1)\) | 1.1 |
| \(\mathcal V\) | 词表集合；\(V=\lvert\mathcal V\rvert\) 为词表大小 | 集合 / 正整数 | 1.1、1.2 |
| \(\mathrm{NLL}\), \(\mathrm{PPL}\) | 负对数似然、困惑度 \(\exp(\mathrm{NLL})\) | nats/token、无量纲 | 1.1、1.6 |
| bytes/token，chars/token | BPE 压缩率指标 | 比值 | 1.2 |
| \(m\) | BPE 合并次数（`n_merges`） | 非负整数 | 1.2 |
| \(\theta_i\) | RoPE 第 \(i\) 个二维子空间在位置 \(p\) 的旋转角 \(\theta_i=p\cdot 10000^{-2i/d_h}\) | 弧度 | 1.4 |
| \(\gamma,\beta\) | Norm 的可学习增益/偏置；H.1 的 \(\gamma,\lambda\) 是 RL 折扣/GAE 衰减 | 向量 / 标量 | 1.5、H.1 |
| \(\mu,\sigma^2\) | RMSNorm / LayerNorm 的均方/均值与方差统计 | 标量 | 1.5 |
| \(\eta_{\max},\eta_{\min}\) | 学习率峰值与余弦下限 | 正实数 | 1.6 |
| \(k,p\) | top-k 的候选数与 top-p 的累积概率阈值 | 整数、\((0,1]\) | 1.7 |
| \(T\) | 解码温度（1.7 局部；与序列长度 \(T\) 重载，章内声明） | \(>0\) | 1.7 |
| \(\mathrm{repeat}_{3}\) | 续写中重复 3-gram 率定义 \(1-\lvert\text{unique trigrams}\rvert/\lvert\text{trigrams}\rvert\) | \([0,1]\) | 1.7 |

## 训练与 RL

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(x\) | 问题/提示 | — | 4.4 |
| \(y\) | 回答/轨迹 | token 序列 | 4.4 |
| \(\pi_\theta\) | 当前策略 | 分布 | 4.4、H.1 |
| \(\pi_{\text{old}}\) | 采样时的旧策略 | 分布 | 4.4 |
| \(\pi_{\text{ref}}\) | 冻结参考策略（KL 锚点） | 分布 | 4.4 |
| \(R(x,y)\) | 可验证奖励（0/1） | 标量 | 4.4 |
| \(G\) | 同问题组采样数 | 正整数 | 4.4 |
| \(A_i\) | 第 \(i\) 条回答的组内优势 | 标量 | 4.4 |
| \(\rho_t\) | token 级重要性比 \(\pi_\theta/\pi_{\text{old}}\) | 正实数 | 4.4 |
| \(\varepsilon\) | clip 半径（`clip_eps`） | 默认 0.2 | 4.4 |
| \(\beta\) | KL 惩罚系数 | 非负实数 | 4.2、4.4 |
| \(b(x)\), \(b(s)\) | 只依赖状态的 baseline | 标量 | 4.4、H.1 |
| \(\delta_t\) | 一步 TD 误差 | 标量 | H.1 |
| \(\gamma,\lambda\) | 折扣因子、GAE 衰减 | \([0,1]\) | H.1 |
| \(\hat A_t^{\mathrm{GAE}}\) | GAE 优势估计 | 标量 | H.1 |
| \(\mathrm{KL}\) | Kullback–Leibler 散度 | nats | 4.4 |

## 推理与系统

| 符号 | 含义 | 单位 | 出现章 |
|---|---|---|---|
| \(b_w\) | 每元素字节数（FP16=2，INT8=1） | byte | 5.1 |
| \(W\) | 权重总字节 \(P b_w\) | byte | 5.1 |
| \(\mathrm{KV}\) | KV cache 字节，\(2BLnhd_hb_w\) | byte | 5.1 |
| \(I\) | 算术强度，FLOP/byte | FLOP/byte | 3.6、5.1 |
| \(I_{\text{ridge}}\) | Roofline 脊点 \(F_{\text{peak}}/\text{bw}\) | FLOP/byte | 3.6、5.1 |
| \(F_{\text{peak}}\) | 峰值算力（TFLOP/s 或 FLOP/s，写清单位） | FLOP/s | 5.1 |
| \(\mathrm{bw}\) | 内存带宽（GB/s 或 byte/s，写清单位） | byte/s | 5.1 |
| TTFT | time to first token（含排队） | ms | 5.1 |
| TPOT | time per output token（单步 decode 均时） | ms | 5.1 |
| `seed` | 随机种子（样章固定 42） | 整数 | 所有 Lab |

## 低秩与评测

| 符号 | 含义 | 出现章 |
|---|---|---|
| \(U,\Sigma,V^\top\) | 紧 SVD 三因子 | 0.1 |
| \(r\) | 截断秩或 LoRA rank | 0.1、4.7 |
| \(\alpha\) | LoRA 缩放分子；`lora_decompose` 中 \(BA\approx(\alpha/r)W_r\) | 0.1、4.7 |
| \(G_n(t)\) | 样本 \(t\) 的 n-gram 集合 | 8.1 |
| \(\operatorname{overlap}_n(t)\) | n-gram 命中率 \(|G_n(t)\cap C_n|/|G_n(t)|\) | 8.1 |
| \(\kappa(A)\) | 条件数 \(\|A\|\|A^{-1}\|\) | 0.1 |

## 单位换算约定（样章实测）

- `bw_gbps` 按 \(10^9\) byte/s 计；`flops_peak_tps` 按 \(10^{12}\) FLOP/s 计。
- 时间输出用毫秒；吞吐输出用 tokens/s。
- 5.1 的 JSON 同时保留 `measured_bw_gbps` 与 `measured_flops_tps`，避免与 GPU 标称值混淆。
- 内存：\(1\ \text{GiB}=2^{30}\) byte；公式算出的 KV 例子 8,589,934,592 byte 恰好等于 8 GiB。

## 卷 2 数据与预训练（2.1–2.3）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(K\) | 领域/类别个数 | 正整数 | 2.1、2.3 |
| \(D_i,D\) | 领域 \(i\) 的文档数、总文档数 | 篇 | 2.1 |
| \(T_i,T\) | 领域 \(i\) 的 token 数、总 token 数 | token | 2.1 |
| \(L_i,L\) | 领域/文档平均长度 | token/篇 | 2.1、2.3 |
| \(d_i\) | 文档数占比 \(D_i/D\) | \([0,1]\) | 2.1 |
| \(w_i^{\mathrm{tok}}, \pi_i\) | 目标 token 占比（\(\sum_i\pi_i=1\)） | \([0,1]\) | 2.1、2.3 |
| \(\tilde p_i,p_i,p_i^*\) | 原始/归一化/按目标 token 占比反推的文档采样权重 | 概率分布 | 2.1、2.3 |
| \(N_i,N\) | 领域 \(i\) 分到的文档配额、总配额 | 篇 | 2.3 |
| \(q_i,a_i,\rho\) | 主体混合、退火混合、退火阶段 token 比例 | 分布、\((0,1)\) | 2.3 |
| \(S_i(r),A,B\) | 文档 \(d\) 的字符 n-gram 集合（2.2 正文记 \(S_n(d)\)）、两文档集合 | 集合 | 2.2 |
| \(J(A,B)\) | 字符 n-gram Jaccard 相似度 \(|A\cap B|/|A\cup B|\) | \([0,1]\) | 2.2 |
| \(\pi\)（排列） | MinHash 的随机排列（仅在 2.2 局部使用，与 4.4 策略 \(\pi_\theta\) 无关） | 排列 | 2.2 |
| \(h_\pi(X)\) | 集合 \(X\) 在排列下的 MinHash 值 | 整数 | 2.2 |
| \(k,\mathrm{num\_perm}\) | MinHash 签名分量个数 | 正整数 | 2.2 |
| \(b,r\) | LSH band 数与每个 band 的行数，\(k=br\) | 正整数 | 2.2 |
| \(P_{\mathrm{cand}}(s;b,r)\) | 相似度 \(s\) 下至少共享一个 band 的候选概率 | \([0,1]\) | 2.2 |
| \(\hat J\) | 由签名分量一致比例得到的 Jaccard 无偏估计 | \([0,1]\) | 2.2 |
| \(G_n(x),c(d,x)\) | 基准样例的字符 n-gram 集合、训练文档对基准的覆盖率 | 集合、\([0,1]\) | 2.2 |
| \(\tau\) | 污染标记阈值；也用作 2.3 时间/温度局部符号时章内声明 | \((0,1]\) | 2.2 |
| \(n_i,r_i,E_i,E\) | 候选池唯一 token 数、曝光倍率、领域/总消费 token 数 | token、无量纲 | 2.3 |
| \(\Delta(w)\) | 配比 \(w\) 相对均匀组的验证损失差 | nats/token | 2.3 |
| \(\bar\Delta,s_\Delta,\mathrm{SE}\) | 多种子平均损失差、差值样本标准差、标准误 | nats/token | 2.3 |
| \(\mathrm{profile\ token}\) | 正则画像 token：英文词块/数字/汉字单字/标点各计 1 | 无量纲 | 2.1–2.3 |

说明：2.2 的 \(\pi\) 是随机排列，与 RL 策略 \(\pi_\theta\) 不同章使用且正文已显式区分；2.2 的 \(T\) 可能指总 token 数（2.1 口径）或温度（1.7 局部），章内按上下文声明；2.3 的 \(S\) 表总训练步数，与 1.3 的注意力打分 \(S\) 不在同一章共用。`profile_tokens` 不是 BPE token，正文中涉及 2.1–2.3 的 token 数默认指画像 token，涉及 1.2/1.6/2.3 Lab 的 BPE 流则单独注明。


## 卷 2 目标、优化稳定性与分布式（2.4–2.6）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| P、C、S（FIM） | 原序列切出的前缀、中间段（待生成）、后缀；重排后 S 在 `<MID>` 前为可见条件、C 不可见且计损 | token 段 | 2.4 |
| `<MID>`、`<PRE>`、`<SUF>` | FIM 的中间/前缀/后缀特殊 token；本库 `mask_fim` 的 `special_ids` 记录实际 id | 整数 | 2.4 |
| \(n_{\text{targets}}\) | 计入损失的目标 token 数（CLM \(n-1\)；MLM 所选位置数；FIM \(|C|\)；packing 段内下一 token 位置总数） | 个 | 2.4 |
| `loss_mask` | 布尔目标掩码（True 计损）；与 `targets` 形状相同 | bool/位置 | 2.4 |
| \(\mathcal T\) | 单个优化器步内累积的 micro-batch 数（2.5 记 `n_accum`、`grad_accum`；2.6 记 `N_accum`） | 正整数 | 2.5、2.6 |
| \(\eta_s\) | 第 \(s\) 步学习率（`0` 起始下标） | 实数 | 2.5 |
| \(\eta_{\max},\eta_{\min}\) | 峰值/最小学习率 | 实数 | 2.5 |
| \(w,T\) | warmup 步数、调度总步数（\(0\le w<T\)） | 步 | 2.5 |
| \(\rho_{\text{recomp}}\) | 激活重计算折算系数（2.6 默认 0.25；不重计为 1） | 无量纲 | 2.5、2.6 |
| \(\|g\|_2\) | 裁剪前全参数梯度全局 L2 范数（ZeRO-3 下需跨分片归约平方和） | 实数 | 2.5、2.6 |
| \(\epsilon_{\text{clip}}\) / `clip_norm` | 全局梯度范数裁剪阈值；`≤0` 表示关闭 | 实数 | 2.5、2.6 |
| \(\mathrm{scale}\) | `loss_scale`：只乘在反传损失上用于坏 batch/大梯度注入，不改原始考核损失 | 实数 | 2.5 |
| \(\mathcal Z_{\text{loss}},\lambda\) | z-loss（log-sum-exp 的平方均值）与系数（典型 \(10^{-4}\)） | 实数 | 2.5 |
| \(N_d,N_t,N_p,N_e,N_s\) | 数据/张量/流水线/专家/序列并行度；`dp,tp,pp,ep,sp` | 正整数 | 2.6 |
| \(N\) | `world_size` \(=N_dN_tN_pN_e\) | 正整数 | 2.6 |
| \(P_{\text{eff}}\) | 单 rank 有效参数（先除 TP/PP，MoE 再按 \(f_{\text{MoE}}/N_e\) 折算保存量） | 个 | 2.6 |
| \(s_w,s_g,s_o\) | ZeRO 各阶段对权重/梯度/优化器状态（含 fp32 主权重）的 DP 分片因子 | 由 stage 决定 | 2.6 |
| \(b_w,b_g,b_o,b_m,b_a\) | 权重/梯度字节、AdamW 矩字节（\(2\times4\) B）、fp32 主权重字节（mp 时 4 B）、激活字节 | byte/参数 | 2.6 |
| \(M_{\text{static}},M_{\text{act}},M_{\text{AG}}\) | 单 rank 静态显存、激活显存、ZeRO-3 all-gather 临时峰值；\(M_{\text{total}}\) 为三者之和 | B（正文用十进制 GB） | 2.6 |
| \(E_{\text{act}}\) | saved-for-backward 激活元素数（\(L/(N_p)\) 层 × 每 micro-batch 保存量，再除 \(N_tN_s\) 并乘 PP 在途/重计算系数） | 元素数 | 2.6 |
| \(S\) | 每 rank 用于梯度同步的张量字节（2.6 中 \(=P_{\text{eff}}b_g\)；区别于 1.3 的注意力打分 \(S\) 与 2.3 的总步数 \(S\)） | B | 2.6 |
| \(C_{\text{AR}}, C_{\text{DDP}}, C_{\text{ZeRO3}}\) | ring all-reduce 单 rank 发送量 \(2S(N_d-1)/N_d\)；DDP 与 ZeRO-1/2 同量；ZeRO-3/FSDP 为 \(3S(N_d-1)/N_d\) | B/步 | 2.6 |
| \(X\) | 单次 TP all-reduce 的全宽激活字节 \(B\cdot T\cdot d\cdot b_a\) | B | 2.6 |
| \(C_{\text{TP}},C_{\text{PP}},C_{\text{EP}}\) | 张量并行每层 4 次 all-reduce（乘 \(L\) 与 micro-batch 数）；流水线边界 2 次点对点；专家并行 2 次 all-to-all 粗估 | B/步 | 2.6 |
| \(L_{\text{MoE}},f_{\text{MoE}}\) | MoE 层数、MoE 参数占比（稠密模型 \(f_{\text{MoE}}=0\)，不允许 \(N_e>1\)） | 个、\([0,1)\) | 2.6 |

说明：2.6 的显存/流量均为十进制 GB（\(1\text{ GB}=10^9\text{ B}\)），区别于 5.1 的 GiB（\(2^{30}\) B）；2.6 的 \(S\)、\(B\)、\(V\)、\(d\)、\(h\)、\(L\) 为局部记号（\(S\)=梯度张量字节；\(B\)=micro-batch；\(V\)=词表大小；\(d\)=d_model；\(h\)=头数；\(L\)=层数），不与 2.1–2.3 的 \(S/T/L\) 混用；2.4 的 `ObjectiveModel` 关闭位置编码（`use_rope=False`）以隔离掩码/packing 效应，其损失是各自目标上的 token 平均交叉熵（nats/token）。


## 卷 2 Scaling Laws 与长上下文（2.7–2.8）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(C\) | 训练计算量（默认前向+反向估算）；2.7 为总训练 FLOPs，2.8 不重用 | FLOPs | 2.7 |
| \(N,D\) | 参数量（常用非嵌入参数）、训练 token 数；2.7 点集里是模型参数与 token 预算 | 个、token | 2.7 |
| \(L(N,D)\) | 多变量缩放损失面 \(L_\infty+A N^{-\alpha}+B D^{-\beta}\) | nats/token | 2.7 |
| \(L_\infty,A,B,\alpha,\beta\) | 不可约损失、参数项/数据项系数与指数；本库主拟合固定 \(L_\infty=1.69\)，\(\alpha,\beta\) 由数据拟合 | 实数、正数 | 2.7 |
| \(M\) | 参与拟合的公开数据点数（主拟合 208，敏感性全点 244） | 个 | 2.7 |
| \(N^*,D^*\) | 给定 \(C\) 下的最优参数/ token 分配；\(N^*\propto C^{\beta/(\alpha+\beta)}\)、\(D^*\propto C^{\alpha/(\alpha+\beta)}\) | 个、token | 2.7 |
| \(D^*/N^*\) | 每参数 token 数；由 \(\alpha A/(\beta B)\) 决定（2.7 文本亦写作 tokens/param） | token/参数 | 2.7 |
| \(D_{\text{eff}},\eta\) | 有效数据量；token 有效性（多 epoch/派生 token 相对新鲜 token 的价值），qin2026cdscaling 记为 \(\eta\) | token、无量纲 | 2.7 |
| \(C_{\text{total}},C_{\text{train}},C_{\text{infer}},R\) | 训练+推理总成本、训练成本、推理成本、部署推理次数 | FLOPs、次 | 2.7 |
| \(p,m,d_h\) | 查询/键位置，RoPE 头维度（\(d_h\) 为偶数） | 位置、维 | 2.8 |
| \(\theta_j(p),\omega_j,\text{base}\) | 第 \(j\) 对维在位置 \(p\) 的旋转角、角速度 \(\text{base}^{-2j/d_h}\)、基频（默认 10000） | rad、无量纲 | 2.8 |
| \(R(\theta)\) | 二维旋转矩阵，满足 \(R(a)^\top R(b)=R(b-a)\) | 矩阵 | 2.8 |
| \(L_{\text{train}},L_{\text{target}},r\) | 训练长度、目标长度、外推比 \(r=L_{\text{eval}}/L_{\text{train}}\)（Lab 中 64/512/8） | token/字符、无量纲 | 2.8 |
| \(p',\text{factor}\) | PI 映射后的位置 \(p'=(L_{\text{train}}/L_{\text{target}})p\)；缩放因子 \(\text{factor}=L_{\text{target}}/L_{\text{train}}\) | 位置、无量纲 | 2.8 |
| \(\text{base}'\) | NTK-aware 放大的基频 \(\text{base}\cdot s^{d_h/(d_h-2)}\)，\(s=L_{\text{target}}/L_{\text{train}}\) | 无量纲 | 2.8 |
| \(\rho,\text{Acc}(L,\rho),\overline{\text{Acc}}(L)\) | needle 相对位置、长度 \(L\) 位置 \(\rho\) 的准确率、按位置平均准确率 | \([0,1]\) | 2.8 |
| \(c\)（2.8） | 2.8 的上下文长度或压缩率局部记号，章内按上下文声明；与 3.1 容量因子 \(c\) 不同章复用 | 按上下文 | 2.8 |

说明：2.7 的 \(N,D\) 与 1.5/6 的层数/词表等局部符号不同章；2.7 的 \(D\) 是训练 token 数，不与 2.8 的缓存/数据记号混用；2.8 的 \(\text{factor}\) 在 `rope_apply` 中与 `L_target/L_train` 同义，位置插值接口 `interpolate_pos` 返回 \(p'\)。

## 卷 3 混合专家（3.1）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(E,N_e\) | 专家数（正文常写 \(E\)，代码 `num_experts`） | 正整数 | 3.1 |
| \(k\) | 每 token 激活专家数（top-\(k\)） | \(1\le k\le E\) | 3.1 |
| \(d_{\text{model}},d_{\text{ff}}\) | 隐状态维度、每个 SwiGLU 专家中间维度 | 维 | 3.1 |
| \(x_i,s_i,p_i\) | 第 \(i\) 个 token 隐状态、路由 logits \(s_i=x_iW_g\)、全专家 softmax 概率 \(p_i\) | 向量 | 3.1 |
| \(W_g\) | 路由器权重（无偏置，形状 \(d_{\text{model}}\times E\)） | 矩阵 | 3.1 |
| \(S_i,g_{i,e},E_e(\cdot)\) | token \(i\) 的 top-\(k\) 专家集合、选中项归一化门控权重、第 \(e\) 个专家网络；\(y_i=\sum_{e\in S_i}g_{i,e}E_e(x_i)\) | 集合、标量、函数 | 3.1 |
| \(c\)（容量因子） | 容量因子 `capacity_factor`；每专家容量 \(\lceil cNk/E\rceil\)（\(N\) 为 batch token 数，代码中 `cap=max(1,ceil(cf*N*k/E))`） | 正实数或 None | 3.1 |
| \(N,k\)（容量式） | 3.1 容量/负载式中的 token 数 \(N\) 与 top-\(k\)；与 2.7 的参数量 \(N\) 不同章 | 个、整数 | 3.1 |
| \(f_e,P_e\) | 专家 \(e\) 的硬 assignment 比例（按 \(Nk\) 归一化）、平均全专家路由概率 | \([0,1]\) | 3.1 |
| \(L_{\text{aux}}\) | Switch 式负载均衡辅助损失 \(E\sum_e f_eP_e\)；均匀时为 1，全部塌缩到单一专家时约 \(E\) | 标量 | 3.1 |
| \(N_{\text{total}},N_{\text{act}}\) | 单层 MoE 总参数 \(d_{\text{model}}E+E\cdot3d_{\text{model}}d_{\text{ff}}\)、单 token 前向激活参数 \(d_{\text{model}}E+k\cdot3d_{\text{model}}d_{\text{ff}}\) | 个 | 3.1 |
| \(\tilde f_e,H_{\text{assign}}\) | 保留 assignment 归一化计数、归一化 assignment 熵 \(-\frac{1}{\log E}\sum_e\tilde f_e\log\tilde f_e\in[0,1]\) | \([0,1]\) | 3.1 |
| `capacity_overflow` / `overflow_tokens` | 被容量截断丢弃的 assignment 总数 / 所有 assignment 均被丢的 token 数；`overflow_rate=overflow_tokens/N` | 个、比例 | 3.1 |

说明：3.1 的 `active_params` 只统计单层 MoE 的路由器与 top-\(k\) 专家参数（不含 attention/embedding/其他层），不要与整模型激活参数或 2.7 的 \(N\) 混用；3.1 的 \(E\) 是专家数，不与 2.8 的期望符号混用。

## 卷 3 注意力变体与 KV 压缩（3.2）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(h,n_h\) / \(g,n_{kv}\) | 查询头数 / KV 头数；GQA 中 \(1\le g\le h\)，\(g=h\) 为 MHA、\(g=1\) 为 MQA | 正整数（整除 \(h\)） | 3.2 |
| \(r\) | MLA 的 KV latent 秩（`kv_rank`）；\(r=d\) 时 `from_mha` 截断 SVD 精确重构 | \(1\le r\le d\) | 3.2 |
| \(d_h\) | 每头维度 \(d/h\)；MLA 的 `kv_meta` 仍按 \(d/h\) 记账 | 维 | 3.2 |
| \(B_{\text{KV}}^{\text{MHA}},B_{\text{KV}}^{\text{GQA}},B_{\text{KV}}^{\text{MLA}}\) | 单层 KV 字节：\(2BThd_hb_w\)、\(2BTgd_hb_w\)、\(BTrb_w\)（只存 latent，不含 decoupled RoPE key 与 Q 投影） | B | 3.2 |
| \(W_{dkv},W_{uk},W_{uv}\) | MLA 下投影 \(d\to r\)、上投影 K/V \(r\to d\) 的因子矩阵；SVD 构造时 \(W_{dkv}=V_r^\top\)、\(W_{uk}=U_{k,r}\Sigma_r\)、\(W_{uv}=U_{v,r}\Sigma_r\) | 矩阵 | 3.2 |

说明：3.2 的 `gqa_kv_bytes` 按单层、自注意力、无流水批次计算；`cosine_to_mha` 只衡量未训练构造的相对原 MHA 输出的数值接近度，不是质量指标；MLA 在 3.2 不含解耦 RoPE 与矩阵吸收。

## 卷 3 IO 感知注意力（3.3）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(Q,K,V,O\) | 查询/键/值/输出张量（单层，合批与头），每个元素 \(b_w\) 字节 | 字节数 | 3.3 |
| \(T\) | 序列长度（3.3 局部，非训练 token 总数） | 正整数 | 3.3 |
| \(t,B_t\) | tile 尺寸（`tile`）与 tile 数 \(B_t=\lceil T/t\rceil\) | token、个 | 3.3 |
| \(I_{\text{naive}},I_{\text{tiled}}\) | 虚拟单层 HBM IO：\(Q+K+V+O+4hT^2b_w\) 与 \(Q+O+B_t(K+V)\) | B | 3.3 |
| \(m,l,\text{acc}\) | online softmax 的行最大值、指数和、未归一化加权值和 \(acc=\sum e^{s-m}V\) | 标量/向量/矩阵 | 3.3 |
| \(\alpha\) | rescaler \(e^{m_{\text{old}}-m_{\text{new}}}\)；全屏蔽块以安全 max 防 NaN | \([0,1]\) | 3.3 |

说明：3.3 的 IO 模型为教学虚拟 HBM 记账，不折半因果三角、不计 SRAM、融合开销与 GPU kernel 实测；`tile=4/8` 的 IO 高于 naive 是模型边界而非硬件结论。

## 卷 3 量化（3.4）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(b\) | 量化位宽（`bits`），2–16；常见 4/8 | bit | 3.4 |
| \(s,z\) | 每组 scale 与 zero（对称 \(z=0\)；全零组 \(s=1\)） | 实数 | 3.4 |
| \(q_{\max},q_{\min}\) | 对称 \(2^{b-1}-1\)（2-bit 时 1）；非对称 \(0,2^b-1\) | 整数 | 3.4 |
| \(G\) | 分组大小（沿最后一维，末组补 0）；`bytes_ratio≈b/16`（fp32 基准，不含 scale/zero 元数据与打包） | 元素、无量纲 | 3.4 |
| \(H,U\) | 校准 Hessian \(H=X^\top X/n+\delta\,\overline{\mathrm{diag}(H)}I\) 与上三角 Cholesky 因子 \(U=\mathrm{chol}(H^{-1})^\top\) | \(d_{\text{in}}\times d_{\text{in}}\) | 3.4 |
| \(W,X\) | 权重 \([d_{\text{out}},d_{\text{in}}]\)、校准激活 \([n_{\text{cal}},d_{\text{in}}]\) | 矩阵 | 3.4 |
| \(\mathrm{MSE},\cos\) | 权重/输出重构均方误差与余弦相似度；GPTQ headline 用独立 \(X_{\text{test}}\) 与结构化校准 | 实数、[-1,1] | 3.4 |

说明：3.4 的量化是 weight-only 仿真（int32 概念整数，不打包、无整数 kernel）；GPTQ 为教学版（无 act-order、非 bit-exact）；随机校准与结构化校准的残差差异是口径演示，不是通用优越性证据（E23）。

## 卷 3 蒸馏与剪枝（3.5）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(z_s,z_t\) | 学生/教师 logits | \([B,T,V]\) | 3.5 |
| \(T_{\text{dist}},\alpha\) | 蒸馏温度（>0）与软标签权重 \(\alpha\in[0,1]\)；损失 \((1-\alpha)\mathrm{CE}+\alpha T_{\text{dist}}^2\mathrm{KL}(\text{student}\|\text{teacher})\) | 实数、无量纲 | 3.5 |
| \(\mathcal{L}_{\text{CE}}\) | 只在 `labels!=-100` 位置计的平均交叉熵；KL 对所有位置计 | nats/token | 3.5 |
| \(h_{\text{keep}},c_{\text{keep}}\) | 剪枝后保留的头索引与 SwiGLU 中间通道索引；至少留 1 | 整数集合 | 3.5 |
| \(\rho_{\text{nom}},\rho_{\text{actual}}\) | 名义裁剪比例（head/FFN）与实际总参数下降比例 `pruned_ratio`（例 0.25 名义→0.2254 总参数） | \([0,1)\) | 3.5 |
| \(P_{\text{model}}\) | `count_parameters` 计入全部参数（含每 block RMSNorm \(2dL\)），与 `param_count(cfg)` 相差 \(2dL\) | 个 | 3.5 |

说明：3.5 的 Lab 是 4 模式合成序列记忆任务、单 seed、字符级小模型；`pruned_ratio` 为总参数比例而非名义裁剪比例；剪枝是结构化维度裁剪，不是稀疏掩码。

## 卷 3 Roofline 与 MFU（3.6）

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(P\) | 参数量（3.6 的 12 层 d=768 配置 137,822,976）；与 3.1 的 \(P_e\) 专家概率不相干 | 个 | 3.6 |
| \(I\) / AI | 算术强度 `flops/bytes` | FLOP/B | 3.6 |
| \(R\) | 脊点 `ridge_point = peak_flops / bw`（2026-12-25 CPU 标定 19.425；卷 3 项目假设 A100 级 153.016） | FLOP/B | 3.6 |
| \(\text{MFU}_{\text{bound}}\) | 可达 MFU 上界 `attainable_flops/peak`；`AI>=R` 时 1，否则 `AI/R`；不是实测 MFU | \([0,1]\) | 3.6 |
| \(F_{\text{train}}\) | 训练步 FLOPs \(3\cdot B(2PT+4LT^2d)\)（不含重算） | FLOPs | 3.6 |
| \(M_w,M_{\text{act}},M_{\text{KV}}\) | 权重/激活/KV 字节；`activation` 元素数 \(L(BT(8d+4d_{ff})+BhT^2)+2BTd\)，`recompute=True` 乘 0.25 | B | 3.6 |
| \(B_{\text{seq}},T\) | 批大小与序列长度；3.6 的 `decode_step_estimate` 用 `context_len` | token | 3.6 |
| `mfu` / `est_time_s` | JSON 的训练/解码可达上界与下界时间 `max(compute,memory)`；`bound` 按 `AI>=ridge` 归 compute | 无量纲、s | 3.6 |

说明：3.6 的 CPU 标定峰值/带宽来自本机 `bench_cpu_*` 实测（共享主机有噪声）；卷 3 项目的 A100-80GB 级硬件是显式假设而非实测；训练字节不含梯度/优化器/通信/碎片，重算只乘激活内存系数、不把重算 FLOPs 加回 `train_flops`（E25/E27）。

<!-- FINAL_APPENDIX_A -->
## 卷 4–9、H.2 与附录 A 补全

本表只列卷 4–9、H.2 与附录 A 新增且在正文/实验中出现的符号；一页式核心 40 条、术语 25 条与指标口径见 `docs/appendices/A_symbols_glossary.md`。

| 符号 | 含义 | 单位/取值 | 出现章 |
|---|---|---|---|
| \(R(x,y)\) | 可验证奖励（正确性/格式分） | 标量 | 4.4、9.3 |
| \(\hat A^{\mathrm{GAE}}_t\) | GAE 优势估计 | 标量 | H.1 |
| \(\beta\) | DPO/RLVR 的 KL 或温度系数；Norm 偏置在同章声明 | 非负实数 | 4.2–4.4 |
| \(r_{\mathrm{eff}}\) | LoRA 缩放 \(\alpha/r\) 后的有效秩 | 正实数 | 4.7 |
| \(\lambda\) | 模型合并权重；GAE 衰减（仅 H.1） | \([0,1]\) | 4.8、H.1 |
| \(\mathrm{KV}\) | KV cache 字节 \(2BLnhd_hb_w\) | byte | 5.1、5.4 |
| \(\mathrm{TTFT},\mathrm{TPOT}\) | 首 token 延迟 / 每输出 token 延迟 | ms、ms/token | 5.1、5.3 |
| \(\mathrm{AI}\) | 算术强度 FLOP/byte | FLOP/B | 3.6、5.1 |
| \(\mathrm{ECE}\) | 期望校准误差 | \([0,1]\) | 8.2、9.1 |
| \(\mathrm{PR\text{-}AUC}\) | 精确率-召回率曲线下面积（写平均法） | \([0,1]\) | 9.1 |
| \(\mathrm{FPR},\mathrm{FNR}\) | 假正率、假负率 | \([0,1]\) | 9.1 |
| \(\hat p_{\mathrm{adj}}\) | 先验校正后的概率 | \([0,1]\) | 9.1 |
| \(\operatorname{pass@}k\) | 抽 k 个候选至少一个通过的概率；无偏估计 \(1-\binom{n-c}{k}/\binom{n}{k}\) | \([0,1]\) | 8.2、9.3、H.2 |
| \(\mathrm{CI}_{95}\) | 95% 置信区间（注明 Wilson/bootstrap） | 区间 | 8.2、9.6、H.2 |
| \(d_z\) | 配对效应量 Cohen's \(d_z\) | 无量纲 | 9.6 |
| \(\mathrm{DEFF}\) | 聚类设计效应，样本量乘数 | ≥1 | H.2 |

说明：分类阈值、成本系数、检测器特征名（如 `marker_count`、`discourse_order`）与复现清单编号（C01–C08、R01–R12）属于字段名而非数学符号，分别在 9.1、9.2、9.4、9.6 与附录 A/F 中定义。
