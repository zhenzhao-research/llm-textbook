# 5.1 推理数学与瓶颈：KV cache、prefill/decode 与 Roofline

> v2.3 修订正文（B29）｜C 类 required｜STABLE｜建议学时 9h｜对应 `llmbook/inference/kvcache.py`、`llmbook/perf/roofline.py`、`labs/v05/ch01_inference.py`

## 定位与先修

本卷定标样章：把推理侧最常用的几张账（KV cache 容量、FLOPs、访存量、算术强度、TTFT/TPOT/吞吐）一次算清。先修 1.5 的模型配置与参数量、1.7 的自回归生成、3.6 的 roofline 概念。估算器是卷 5 后续调度、KV 传输与成本模型的公共底座。

### 先修自测与阅读路线（B57 教学补丁）

**5 分钟自测**：

- 写出 KV 容量 \(2BLnh d_h b_w\) 并说明因子 2。
- 判断 prefill/decode 各偏 compute 还是 memory，并说判据。
- 写出 TTFT/TPOT/吞吐的分母与排队归属。
- 解释 GB 与 GiB 的约 7.4% 差异会怎样放大容量错误。
- 说出估算器的至少两条外推边界。卡 2 题以上先回看 1.5 参数量、1.7 解码、3.6 roofline 或附录 C；30 分钟读 1–4 节并跑 Lab 基本情形，60 分钟加 5–7 节与扫描，120 分钟做 8–12 节与 I.5.1。Lab 复核：`python -c "import json; d=json.load(open('outputs/v05/ch01.json')); assert len(d['assertions'])==8 and all(a['passed'] for a in d['assertions']); print('8/8 passed')"`。


### 读前 60 秒：三本账与一条判据（B61 教学补丁）

本章只算三本账：**容量**（KV cache）、**计算**（FLOPs）、**带宽/时间**（访存与 TTFT/TPOT）。一条判据贯穿全章：算术强度 \(\mathrm{AI}=\mathrm{FLOPs}/\text{访存字节}\)，低于脊点 \(F_{\text{peak}}/\mathrm{bw}\) 就是 memory-bound（decode），高于则是 compute-bound（prefill）。开工前先统一单位：\(1\text{ GiB}=2^{30}\) 字节、\(1\text{ GB}=10^9\) 字节，二者差约 7.4%；代入后逐项消单位（字节、FLOPs、秒），对不上先停。最后记住：**TTFT 含排队，TPOT 不含排队**，吞吐的分母是“总耗时”。合上书能说出 KV 公式的因子 2 和三本账的对应关系，再往下读。

## 学习目标

1. 能手推 KV cache 容量公式，代入一组配置算对字节数。
2. 能区分 prefill 与 decode 的 FLOPs、访存量与算术强度，判断各自瓶颈。
3. 能定义并估算 TTFT、TPOT、吞吐，说明排队时间该记在哪一项。
4. 能在 CPU 上用合成张量量测带宽与算力，回填估算器并记录误差。
5. 能写出估算器的三条外推边界，不把 toy/CPU 数字直接外推到大模型或 GPU。

## 知识点清单

- 必修：自回归计算量、KV cache、prefill、decode、内存墙、roofline、算术强度、TTFT、TPOT、吞吐、批处理放大。
- 选读：投机解码预留、长上下文退化代价、连续批处理对算术强度的影响、前缀复用与分布式 KV cache。

## 核心公式与推导

### 0. 先看三张账：本章 Lab 的一组数（B57 教学补丁）

| 账 | 本章实测读数（`outputs/v05/ch01.json`） | 读法 |
|---|---|---|
| 参数/权重 | 1,176,704 参数；FP16 权重 2,353,408 字节 | decode 每步至少重读一遍权重 |
| KV（n=320,B=1） | 655,360 字节 | 随 \(B\) 与 \(n\) 线性增长，不把权重混入 KV |
| Prefill | 736,690,176 FLOPs；AI 281.66；脊点 10.04 | compute-bound |
| Decode/步 | 2,353,408 FLOPs；访存 3,008,768 字节；AI 0.782 | memory-bound |
| 时间 | TTFT 6.918 ms；TPOT 0.284 ms；2,551.68 token/s | CPU 标定下只作量级检查 |

先记这五个口径，再读后面公式：每个公式都要能落回这张表的一行；换配置或换机器必须重算，不能把表里的绝对值当大模型结论。

### 1. KV cache 容量

设层数 \(L\)、头数 \(h\)、每头维度 \(d_h\)、模型宽度 \(d_{\text{model}}=h d_h\)、序列长度 \(n\)（含输入与已生成 token）、批大小 \(B\)、每元素字节数 \(b_w\)（FP16 为 2，INT8 为 1）。每层要保存 K、V 各一份，每份形状为 \([B,n,h,d_h]\)：

\[
\mathrm{KV}=2\cdot B\cdot L\cdot n\cdot h\cdot d_h\cdot b_w
=2\cdot B\cdot L\cdot n\cdot d_{\text{model}}\cdot b_w.
\]

假设各头维度一致，没有 MLA/GQA 压缩；若有压缩，把 \(d_{\text{model}}\) 项替换成实际每层每 token 的 K/V 元素数。注意三个易错点：漏掉“K 与 V 两份”的因子 2、漏乘 \(B\) 或 \(b_w\)、把模型权重混进 KV cache。

**手算例**（Lab 内置）：\(L=32\)、\(h=32\)、\(d_h=128\)、\(h d_h=4096\)、\(n=4096\)、\(B=4\)。FP16 下

\[
\mathrm{KV}=2\times4\times32\times4096\times4096\times2
=8{,}589{,}934{,}592\ \text{bytes}=8\ \text{GiB},
\]

INT8 下恰好减半为 4 GiB。批大小从 1 增至 4 时容量严格乘 4。

**为什么 KV cache 能省计算却会吃显存。**没有缓存时，生成第 \(t\) 个 token 要把前 \(t-1\) 个 token 的 K、V 重新算一遍，累计计算量随序列长度平方增长；缓存把已算出的 K、V 存下来，每步只算新 token 的 query、key、value 并与历史 K、V 拼接，因此 decode 的注意力计算从 \(O(n^2)\) 降为 \(O(n)\)，代价是保存 \(2Lnh d_h\) 个数。也就是说，KV cache 是用显存容量换重复计算：容量按 token 线性增长，带宽按 token 线性增长，而计算只按 token 线性读一次历史 K/V。

**按 token 记账。**令 \(k=2Lhd_hb_w\) 为每个 token 的 KV 字节数，则总容量 \(B\cdot n\cdot k\)。上面的手算例中 \(k=2\times32\times32\times128\times2=524{,}288\) 字节，即每 token 0.5 MiB；\(B=4,n=4096\) 得 \(4\times4096\times0.5\text{ MiB}=8\text{ GiB}\)。实际部署还要加上临时激活、分页元数据与碎片；如果采用 GQA（如 8 个 KV 头而查询头 32 个），则只需存 8 个头的 K/V，容量降为原来的 \(1/4\)；MLA 把 K/V 压到低维潜向量，也应按“每层每 token 实际保存元素数”替换 \(h d_h\)，而不能机械套原式。容量估算的用途是反推最大并发：给定单卡剩余显存 \(M_{\text{kv}}\)，可容纳的 token 总数为 \(\lfloor M_{\text{kv}}/k\rfloor\)，再除以平均输入加输出长度就得到并发数上界，这是 5.3 调度与 5.4 分布式 KV 的起点。

**KV 读取的时间下界。**decode 每步除了读权重，还要读全部历史 KV。手算例中一步只读 KV 就需 \(8\text{ GiB}\)，若有效带宽为 1 TB/s，单步时间至少 8 ms，这意味着即使算力无限也快不起来。由此得到一条重要直觉：长上下文 decode 的 TPOT 往往由 KV 带宽而非矩阵乘决定；把 KV 量化到 INT8 会把这一步访存减半，但可能引入精度损失，需要按 3.4 的量化误差框架评估。

### 2. 单 token 前向 FLOPs 与 prefill/decode 分解

参数量按 1.5 口径：每层 \(4d_{\text{model}}^2+3d_{\text{model}}d_{\text{ff}}\)，加上嵌入 \(Vd_{\text{model}}\) 与最终 RMSNorm \(d_{\text{model}}\)；若输出头不共享再加 \(Vd_{\text{model}}\)。乘加按 2 FLOPs 计，单个 token 的线性层 FLOPs 约为 \(2P\)。

- **prefill**（一次处理 \(n_{\text{in}}\) 个输入 token）：
  \[
  \mathrm{FLOPs}_{\text{prefill}}
  \approx B\left(2P n_{\text{in}}+4L n_{\text{in}}^2d_{\text{model}}\right).
  \]
  括号第一项是权重矩阵乘，第二项是注意力打分与加权（\(h\) 个头合计；单头形式为 \(4L n_{\text{in}}^2 d_h\)，乘以 \(h\) 与 \(d_{\text{model}}=h d_h\) 互补）。实现中 \(n_{\text{in}}^2\) 项来自 \(QK^\top\) 和 \(AV\) 各 \(2L n_{\text{in}}^2 d_{\text{model}}\) 的乘加。

- **decode**（每步生成 1 个 token，批大小 \(B\)）：
  \[
  \mathrm{FLOPs}_{\text{decode}}=2PB.
  \]
  decode 的注意力打分只对新 token 的 query 与已有 \(n\) 个 key 计算，量级 \(O(n d)\)，相对 \(2PB\) 通常可忽略，因此主项不随 \(n\) 二次增长；但 KV 读取随 \(n\) 线性增长。

**把公式代入基本算例。**配置为 \(L=4,d_{\text{model}}=128,h=4,d_h=32,d_{\text{ff}}=512,V=1000\)，嵌入共享。参数量约 \(4Ld_{\text{model}}^2+3Ld_{\text{model}}d_{\text{ff}}+2Vd_{\text{model}}=4\times4\times16384+3\times4\times128\times512+2\times1000\times128=262{,}144+786{,}432+256{,}000\approx1{,}176{,}704\)，与 `params` 一致（差值来自 RMSNorm 等小项）。输入 \(n_{\text{in}}=256\)、输出 \(n_{\text{out}}=64\)、\(B=1\)、FP16：权重 \(W=2.353\text{ MB}\)；KV cache 为 \(2\times1\times4\times320\times128\times2=655{,}360\) 字节。

prefill 的权重项 \(2Pn_{\text{in}}\approx2\times1.1767\text{M}\times256\approx602.5\text{M}\) FLOPs，注意力项 \(4Ln_{\text{in}}^2d_{\text{model}}\approx4\times4\times65536\times128\approx134.2\text{M}\) FLOPs，合计约 736.7M FLOPs，对应 JSON 的 `prefill_flops=736,690,176`。这里注意注意力项约占两成、权重项约占八成：短输入时 prefill 仍以线性层为主，只有 \(n_{\text{in}}\) 超过约 \(2P/(4Ld_{\text{model}})\) 时才明显转为平方项主导；本算例交叉点约为 \(2\times1.1767\text{M}/(4\times4\times128)\approx1149\) token，属于长上下文边界。decode 每步只处理一个 token，FLOPs 为 \(2P\approx2.353\text{M}\)，与 `decode_flops_per_step` 一致，它与输入长度无关，只是查询与历史 KV 做点积的 \(O(n)\) 小项被并入常数误差。

**prefill 访存估算。**`prefill_bytes=2,615,552` 等于权重 \(2,353,408\) 加激活 \(4\times1\times256\times128\times2=262,144\)。注意激活粗估是 \(4Bn d_{\text{model}}b_w\)，来自 attention/MLP 中间张量与残差，是教学近似；真实内核还要读输出 logits、写回中间激活、读优化器状态不参与推理。prefill 的临时激活虽然被重复读写，但若用融合内核可减少，正文按保守口径统一计入。

### 3. 访存量、算术强度与 Roofline

权重字节 \(W=P\cdot b_w\)。prefill 阶段权重只读一次即可服务 \(n_{\text{in}}\) 个 token，实现把临时激活粗估为 `4 * B * n_in * d_model * dtype_bytes`：

\[
I_{\text{prefill}}=
\frac{\mathrm{FLOPs}_{\text{prefill}}}{W+4B n_{\text{in}}d_{\text{model}}b_w}.
\]

\(n_{\text{in}}\) 增大时分子二次增长、分母线性增长，\(I_{\text{prefill}}\) 上升，趋于 compute-bound。decode 每步必须重新读取全部权重与当前 KV：

\[
\mathrm{Bytes}_{\text{decode}}=W+\mathrm{KV}(n_{\text{in}}+n_{\text{out}}),
\qquad
I_{\text{decode}}=\frac{2PB}{W+\mathrm{KV}}.
\]

分母随 \(n\) 与 \(B\) 增大，\(I_{\text{decode}}\) 下降，典型落在 memory-bound。Roofline 脊点

\[
I_{\text{ridge}}=\frac{\text{peak FLOPs}}{\text{bandwidth}},
\]

当 \(I\ge I_{\text{ridge}}\) 判 compute-bound，否则 memory-bound。把 decode 当 compute-bound、或忽略 KV 增长导致 \(I_{\text{decode}}\) 进一步下降，是本章最常见的误解。

**JS 两阶段如何判瓶颈。**按基本算例：\(I_{\text{prefill}}=736{,}690{,}176/2{,}615{,}552=281.66\) FLOPs/byte，远高于脊点 \(I_{\text{ridge}}=0.1065\text{ TFLOP/s}\div10.602\text{ GB/s}\approx10.04\) FLOPs/byte，故为 compute-bound；典型时间下界是 FLOPs/峰值算力 \(=736.7\text{M}/0.1065\text{T}\approx6.92\text{ ms}\)（JSON `ttft_ms_est`）。decode 的 \(I_{\text{decode}}=2.353\text{M}/3.009\text{M}=0.782\) FLOPs/byte，远低于 10.04，故为 memory-bound；时间下界是访存/带宽 \(=3.009\text{M}/10.602\text{GB/s}\approx0.284\text{ ms}\)（JSON `tpot_ms_est`）。注意若 KV 为 INT8，`mem_read_per_step` 降为 \(W+327{,}680=2{,}681{,}088\) 字节，在算力不变时 TPOT 约降 10.9%，但 \(P\) 很大时 KV 在总访存中占比小，KV 量化的 decode 加速有限；反之在长上下文、小批量的 decode 中 KV 占主导，收益更明显。这个“权重项 vs KV 项”的比例判断，比背结论更重要。

**批处理如何移动算术强度。**decode 的权重读取量不随 \(B\) 变化，而 FLOPs 随 \(B\) 线性增长，因此
\[
I_{\text{decode}}(B)=\frac{2PB}{W+B\cdot \mathrm{KV}}
=\frac{2P}{W/B+\mathrm{KV}},
\]
随 \(B\) 增大从 \(2P/W\) 向上界 \(2P/\mathrm{KV}\) 逼近。也就是说，增大批大小能把 decode 从“每步只读一次权重却只算一个 token”的 memory-bound 状态向 compute-bound 推；但 \(B\) 受 KV 显存容量限制，且批内负载不均会引入 padded 计算，因此 5.3 才要用连续批处理而非简单定长批。反过来，长上下文会增大 \(\mathrm{KV}\)，降低所有 \(B\) 下的算术强度，所以在长上下文场景一味加批并不一定提高吞吐。

### 4. TTFT、TPOT 与吞吐

TTFT（time to first token）从请求到达到第一个输出 token 可见，包含排队与 prefill；TPOT（time per output token）是 decode 阶段每输出一个 token 的平均间隔，不含排队。估算器只算计算/访存时间，因而排队时间为 0：

\[
T_{\text{prefill}}=\max\left(\frac{\mathrm{FLOPs}_{\text{prefill}}}{F_{\text{peak}}},
\frac{\mathrm{Bytes}_{\text{prefill}}}{B_{\text{w}}}\right),\qquad
T_{\text{decode}}=\max\left(\frac{\mathrm{FLOPs}_{\text{decode}}}{F_{\text{peak}}},
\frac{\mathrm{Bytes}_{\text{decode}}}{B_{\text{w}}}\right),
\]

\[
\mathrm{TTFT}\approx T_{\text{prefill}},\qquad
\mathrm{TPOT}\approx T_{\text{decode}},\qquad
\text{吞吐}=\frac{B\cdot n_{\text{out}}}{T_{\text{prefill}}+n_{\text{out}}T_{\text{decode}}}.
\]

**把估算读数和扫描表连起来看。**在 `n_in=256,B=1` 时，输入从 64 增至 512，`kv_cache_bytes` 从 262,144 增至 1,179,648、`ai_decode` 从 0.900 降至 0.666、`tpot_ms_est` 从 0.247 ms 升至 0.333 ms：上下文越长，decode 每步读的 KV 越多，单步更慢，且算术强度更低，说明其 memory-bound 更严重。与此同时 `ttft_ms_est` 从 1.493 ms 升至 16.357 ms，约为 11 倍，大于输入 8 倍，原因是 prefill FLOPs 同时含线性与二次项，二次项在长输入下占比上升；`tokens_per_s_est` 从 3,703 降到 1,698，这是因为分母中 prefill 时间随输入增长而吞吐分子只计输出 token 数。把 \(B\) 从 1 提到 4：在 `n_in=64` 时吞吐从 3,703 升至 9,657，接近四倍但未到四倍，因为每 token 解码时间略升且 prefill 排队/固定项影响；在 `n_in=256` 时吞吐只从 2,552 升至 4,436，说明长输入下批处理收益被 prefill 成本稀释。这里估算器把所有耗时都当计算/访存、不模拟并发排队，因此只能解释趋势，不能当成线上吞吐预测。

估算器 `inference_estimate` 返回字段必须与正文一一对应：`params_M`、`weights_bytes`、`kv_cache_bytes`、`prefill_flops`、`decode_flops_per_step`、`mem_read_per_step`、`prefill_bytes`、`ai_prefill`、`ai_decode`、`ridge_point`、`bound_prefill`、`bound_decode`、`ttft_ms_est`、`tpot_ms_est`、`tokens_per_s_est`、`batch`、`seq_len_in`、`seq_len_out`、`dtype_bytes`、`bw_gbps`、`flops_peak_tps`、`seed`。注意 `kv_cache_bytes` 按 `n_in+n_out` 计算；`mem_read_per_step` 是权重加总 KV。

### 5. Roofline 的适用条件与常见误用

Roofline 把算子时间近似为 \(\max(\text{FLOPs}/F_{\text{peak}},\text{Bytes}/B_w)\)，它隐含了三个前提：算力与带宽可以同时打满其中一个、访存与计算完全重叠、没有启动与同步开销。真实 GPU 上还要考虑内核启动延迟、波次量化、shared memory 带宽与 L2 命中率，所以 roofline 给的是下界而非精确预测。比如 `decode` 的算术强度远低于脊点，按公式算出来的 TPOT 是很乐观的下界；线上还要叠加调度器轮转、采样与 detokenize、网络往返与输出流式传输。把这些项拆开可以指导优化方向：若 TPOT 高于下界很多而 GPU 利用率很低，问题可能在 batch 太小、内核切换频繁或 Python 调度；若 GPU 算力已接近饱和，则应考虑减少 FLOPs（蒸馏/剪枝）或改用更大 batch。

同样要区分“理论脊点”和“有效脊点”。标称峰值算力只在特定数据类型、特定矩阵形状（如 FP16 Tensor Core 的大矩阵乘）下达到；模型推理中 GEMV（向量矩阵乘）难以用满 Tensor Core，实际可达算力可能只有峰值的几分之一。因而文中算出的 `ridge_point=10.04` 只是这台 CPU 标定后的教学值；换到 GPU，脊点常在数百 FLOPs/byte，decode 更明显地落在 memory-bound 区。教材不要求背具体脊点，而要求用“算术强度—脊点”的框架解释不同硬件上同一算子的瓶颈差异。

### 6. 从“估算”到“可验证”的误差分解

CPU 标定与合成小模型对比的误差为 68.07%，为什么仍认为公式有用？因为估算器描述的是“流量下界”，而实测包含 PyTorch 调度、Python 循环、非融合算子、内存分配与冷启动等开销，这些属于实现层而不属于公式层。正确做法是记录误差并分解来源而不是假装吻合：

1. **模型结构差异**：合成模型为 `TransformerEncoderLayer`，含 LayerNorm、GELU、padding mask，和教材配置的 RMSNorm/共享嵌入并不等价，参数量与 FLOPs 都有差异。
2. **算子效率差异**：小矩阵在小 CPU 上难以达到 `bench_matmul` 测得的峰值；`bench_matmul` 的 256×256 矩阵乘比小模型每层的 128×128 乘更规整，实测峰值本身只是量级参照。
3. **同步与启动开销**：估算器假设一次 prefill 时间全部由 compute/bandwidth 决定，实测还包括线程池启动与多次内核调度。

因此 `est_vs_measured_error` 的作用是“确保同一量级、排查数量级错误”，而不是给出误差校准曲线。若估算误差出现 10 倍或 100 倍，往往意味着公式漏项（如把 FLOPs 当 bytes、忘记字节宽度、把 batch 乘错），而不是机器慢。这一点在 5.2–5.5 的成本与容量计算中同样适用。

### 7. 容量规划算例

假设部署一张 80 GB 显存的卡，模型为 32 层、32 头、每头 128 维、FP16、批大小 1。按每 token KV 字节 \(k=2\times32\times4096\times2=524{,}288\) 字节，权重若为 70B 参数占 140 GB 显然放不下，所以需要 4 卡张量并行或量化；按教学题简化忽略权重，仅 KV 可容纳 \(80\text{ GiB}/0.5\text{ MiB}=163{,}840\) token。若服务平均请求输入 4,000、输出 500，则每请求 4,500 token，约可并发 36 个请求。但如果一批里有请求输出 8,000 token，它就会把平均并发拉低，甚至触发抢占与重计算。这说明“平均显存够”不等于“服务稳定”：必须按长度分布的高分位或缓存分页管理来预留空间，这也是 5.3 调度器要处理内存碎片与抢占的原因之一。

### 8. 优化项该记在哪个时间账上

推理优化报告最常犯的错误，是把不同层级的指标混在一起。下面把常见手段按公式位置归类，便于判断它的收益上限：

- **减少 prefill FLOPs**：前缀缓存命中、剪枝、蒸馏、稀疏注意力。它只改变分子或输入长度，主要降低 TTFT 与 prefill 成本。注意前缀命中省掉的是对已缓存 token 的 prefill，而不是 decode 的 KV 读取；如果服务把缓存命中率当宣传指标，却不报告未命中请求的 TTFT 分布，就会掩盖长尾。
- **减少权重访存**：权重量化（FP16→INT8/INT4）、权重量化加低比特内核、权重共享。它降低 decode 的 \(W\) 项，也降低 prefill 权重读取，但通常不改变 FLOPs；对 memory-bound 的 decode 最有效，对 compute-bound 的 prefill 可能只省带宽不省时间。
- **减少 KV 访存与容量**：GQA、MLA、KV 量化、滑窗/稀疏注意力。它同时改变容量、decode 访存与长上下文算术强度；若模型本身是 MHA，换用 GQA 需要重训或至少微调，不能当成纯推理开关。
- **提高有效算力利用率**：融合算子、better kernel、TensorRT/ONNX 编译、显存布局优化。它不改公式中的理论量，只让实测更接近 \(\max(\text{FLOPs}/F,\text{Bytes}/B_w)\) 下界，收益上限就是把利用率从 30% 提到 80% 这类水平。
- **提高并行或批处理**：连续批处理、paged attention、tensor parallel。它们改变并发与每步实际处理的 token 数，收益必须结合排队时间与新引入的通信成本计算；张量并行能降低单卡权重与 KV，但每层 all-reduce 会增加 TPOT，在低延迟小 batch 场景可能得不偿失。

把优化手段投到错误瓶颈上，常出现“指标变好但用户体感不变”：例如对 compute-bound 的 prefill 做 KV INT8 量化，虽降低显存却几乎不降 TTFT；对 memory-bound 的 decode 做更多 FLOPs 的投机解码，若不扣草稿成本可能反而更慢。5.2 正是沿着这条线讨论“用更多计算换更少步数”的收益条件。

### 9. 三个易混概念的精确区分

**吞吐量与单请求延迟。**吞吐量是系统单位时间完成的 token 数（或请求数），延迟是单个请求从到达到结束的时间。增大 batch 通常提高吞吐（权重读取摊薄），但会提高单个请求的排队与 TPOT，因此“高吞吐”和“低延迟”往往需要不同 batch 策略与 SLO 分级。估算器 `tokens_per_s_est` 把总输出 token 除以单请求总时间，属于单请求口径下的有效速率；真实系统吞吐要用 \(B\) 条请求的完成量除以系统总时间，并考虑到达过程与批处理，两者不可直接比较。

**TTFT 与 TPOT 的边界。**TTFT 从请求到达开始，涵盖排队、调度、prefill 与首个 token 的采样/流式输出；TPOT 从第一个 token 产生后开始，是 decode 的平均步间隔。若系统把 prefill 和 decode 混在同一流水线，长 prefill 会阻塞 decode，造成其他请求 TPOT 抖动，这时单独报平均值会掩盖 P95/P99 长尾。严格定义应同时说明 percentile 与统计窗口。

**FLOPs 与延迟。**FLOPs 是工作量，延迟是工作量除以有效吞吐加上固定开销；同一算子在不同 batch、序列长度、硬件、内核下的延迟差异可达数量级。因此从 `prefill_flops` 小就推出“延迟一定小”是错的；从 `params` 小推出“一定快”也忽略了显存带宽与内核效率。教材始终要求同时报告算术强度、数据量、硬件标定和实测误差，就是为了防止单指标归因。

### 10. 长上下文、GQA 与批量的联合手算

把前面的公式放进一个更接近线上的算例：模型 \(L=80,d_{\text{model}}=8192,h=64,d_h=128\)，MHA 时每 token KV 为 \(2\times80\times8192\times2=2{,}621{,}440\) 字节（2.5 MiB）；若改为 GQA，KV 头数为 8，则每 token KV 仅 \(0.3125\text{ MiB}\)，8 倍压缩。输入 32k、输出 1k、FP16、单请求，MHA 的 KV 容量约 \(33{,}000\times2.5\text{ MiB}\approx80.6\text{ GiB}\)，已经放不下任何一张 80 GB 卡；GQA 后约 10.1 GiB，才可能给权重与激活留出空间。这说明长上下文推理的第一道门槛是容量而不是算力：先判断“放不放得下”，再讨论“快不快”。

再看 decode 带宽：上下文 32k 时 MHA 每步读 KV 约 80 GiB，GQA 约 10 GiB；若 HBM 有效带宽 3 TB/s，MHA 单步 KV 读取下界约 27 ms，GQA 约 3.4 ms。此时即便权重读取只需 \(2P/b_w\) 的几毫秒，KV 也成为主导。把上下文从 32k 缩到 8k，KV 线性降为四分之一，TPOT 下界也线性下降；因此在长上下文服务里，滑窗、稀疏注意力、KV 量化与 GQA 的收益常常比换更快 GPU 更直接。但必须警惕：滑窗会改变模型可见上下文与输出分布，KV 量化可能使长程依赖精度下降，不能把系统层的容量收益与算法质量割裂。

最后看批处理与容量约束。若 GQA 后每 token KV 为 0.3125 MiB，一张 80 GB 卡除权重（例如 FP16 70B 需 140 GB，放不下，需多卡）以外能分到的 KV 预算假设为 20 GiB，则最多约 65,536 token。若平均每请求 4k 输入 + 1k 输出（5k token），并发上界约 13；若某些请求 32k，单个请求就占近一半预算，会显著降低可调度并发。因此在 5.3 的调度器中，KV 预算应以 token block 为单位统一记账，按请求实际增长动态分配，而非按请求数平均切分。上述计算也解释了为什么“支持 128k 上下文”的模型在真实服务里通常要配合分页 KV、前缀共享与多卡并行，而不是单卡直接把最大长度乘上批量。

### 11. 一份可复现的推理估算报告应包含什么

把本章方法用于真实模型时，报告至少应包含以下要素，缺一项都会让结论难以复核。第一，**模型与硬件的完整配置**：层数、头数、KV 头数、头维、FFN 维、词表、是否共享嵌入、参数精度、KV 精度、权重与 KV 是否分卡。第二，**输入输出分布**：输入长度与输出长度的均值、P50/P95，批量与并发数；只给“平均 2k”会掩盖超长请求导致的显存与延迟长尾。第三，**硬件标定**：实测有效带宽、实测有效算力、测试形状、重复次数、是否预热；标称峰值只能作为参考列在旁边，不能替代实测。第四，**公式与口径**：KV 是否按 `n_in+n_out` 计、FFN 是 SwiGLU 还是普通 MLP、是否包含输出头、激活估算是多少倍、是否考虑通信。第五，**结果表**：权重字节、每 token KV、总 KV、prefill FLOPs、decode FLOPs/step、每步访存、算术强度、脊点、TTFT/TPOT 下界，并标明单位（ms、GB、GiB 与 GB 的差别）。第六，**误差与边界**：估算与实测差多少、差在哪、哪些结论仅对当前硬件与配置成立。

只有把“假设—公式—数值—验证”四件事同时写清，别人才可能复现或在另一张卡上重算。特别是单位：\(1\text{ GiB}=2^{30}\) 字节而 \(1\text{ GB}=10^9\) 字节，混用会带来约 7.4% 的偏差；带宽标注 GB/s 还是 GiB/s、算力标注 TFLOP/s 还是 FLOP/s，也可能造成千倍错误。本章 Lab 的 JSON 保留原始字段而不是只给格式化后的“8 GiB”，正是为了强制读者自己完成单位换算与一致性检查。

### 12. 综合自测：把三张账放进同一个问题

设某服务使用 40 层、64 头、\(d_h=128\)、\(d_{\text{model}}=4096\) 的 GQA 模型，KV 头数为 8，FP16 权重约 13B 参数，输入长度 8k、输出 1k，单卡权重占 26 GB，卡上余 40 GB 可用于 KV。先算每 token KV：\(2\times40\times8\times128\times2=163{,}840\) 字节，即 0.15625 MiB；9k token 的请求占约 1.4 GB，因此容量上并发约 28 条。再算 decode 访存：每步权重 26 GB 加 KV 1.4 GB，若有效带宽 1.5 TB/s，则 TPOT 下界约 18.3 ms；prefill 的模型 FLOPs 约 \(2\times13\text{B}\times8\text{k}=2.08\times10^{14}\)，若有效算力为 150 TFLOP/s，TTFT 下界约 1.39 s。结论是：输出 1k token 的总时间约 \(1.39+1000\times0.0183\approx19.7\) 秒，该系统在长输入场景更像“prefill 一次很贵、decode 每步受权重带宽拖累”；若把并发提到 28，权重读取被摊薄，但 KV 总读取与显存带宽竞争会迅速加剧，必须靠调度器限制并发或采用更激进的权重量化。这个自测不涉及新公式，却把容量、时间与批处理三条线连在一起，是进入 5.2 的最低门槛。

### 检查清单：自测后的六项核对（B63 教学补丁）

完成上述计算后，逐项检查：

1. 容量是否同时乘了 \(B\) 与 \(n_{\text{in}}+n_{\text{out}}\)？
2. 每 token 的 KV 是否用了实际的 KV 头数而不是查询头数？
3. 权重占 26 GB 是十进制 GB 还是 GiB，除以带宽时是否统一？
4. prefill 的 FLOPs 是否忽略了 \(4Ln^2d_{\text{model}}\)，还是错误地把它乘到 decode 每步？
5. 输出 1k token 的总时间是否把 prefill 计入而吞吐只算输出？
6. 并发 28 条时是否把 28 倍的 KV 总读取加回每步访存（如果共享权重，权重只读一次但 KV 各自读）？

任何一项答错，都会让结论量级偏离，应先修正单位与口径再讨论优化策略。把这套检查表贴在报告首页，比在附录里堆公式更能减少低级错误。

**一个常见追问：为什么不用“每 token 成本”单一数字比较模型？**因为成本由 prefill 与 decode 两段组成，且随输入长度、输出长度、批量与硬件变化。正确比较应固定工作负载（如输入 2k、输出 512、并发 16、SLO 为 P95 TTFT<2 s），分别报告 TTFT、TPOT、吞吐与单位请求成本。脱离工作负载谈“某模型每百万 token 更便宜”，往往掩盖了长输出或长输入下的带宽瓶颈与尾延迟，这也是 5.5 成本模型必须建立在 5.1 两阶段分解之上的原因。

**与 1.5 参数量公式的衔接。**本章不再重复推导参数量的线性层与嵌入项，但要注意两个口径差异：其一，1.5 按参数量计，不区分哪些参数参与前向激活，因此用 \(2P\) 估算 FLOPs 会把嵌入、输出头与 MoE 中未被激活的专家也算进去；对于稠密 Transformer 误差可接受，对于 MoE 必须改成“激活参数量”并单独统计路由与专家容量。其二，权重量化后参数量不变但每参数字节数 \(b_w\) 改变，因此 \(W=Pb_w\) 与算术强度都会变；不要在量化模型上仍用 FP16 的 \(W\)。把参数量、精度、激活参数与 KV 头数四项输入分开记录，最后，任何对外报告都应保留原始 JSON 与复现命令，使读者能够核查字段、单位与随机种子，从而复现本章的每个估算数字，并在模型结构改变时准确更新估算器字段，而不是继续沿用旧配置的默认值。所有对外结论都应附上配置、原始读数与复现命令，接受同行逐项复核；复核不通过则不得对外发布或用于容量采购决策，并需重新测量。

## Lab 规格

- **入口**：`python -m labs.v05.ch01_inference`（CPU，预算 ≤10 分钟；实测约 0.37 秒）。
- **配置**：`GPTConfig(n_layer=4, d_model=128, n_head=4, d_ff=512, vocab_size=1000, max_seq_len=512, tie_embeddings=True)`；基本情形 `n_in=256, n_out=64, B=1, dtype_bytes=2`；KV 手算例 `L=32,h=32,d_h=128,n=4096,B=4`。
- **模块与签名**：
  - `llmbook.inference.kvcache.kv_cache_bytes(L,h,d_h,n,B=1,dtype_bytes=2) -> int`；
  - `llmbook.perf.roofline.inference_estimate(cfg,n_in,n_out,B=1,dtype_bytes=2,bw_gbps=1000.0,flops_peak_tps=100.0,seed=0) -> dict`（`cfg` 支持 `GPTConfig` 或字段齐全的 mapping；批量参数名为 `B`，输出字段名为 `batch`）；
  - `llmbook.perf.bench.bench_cpu_bandwidth(gb=0.1,repeat=5)` 与 `bench_cpu_matmul(shape=256,repeat=5)`，返回 `samples_*`、`median_*`、`peak_*`；
  - `llmbook.config.param_count(cfg)` 与 `llmbook.perf.flops.count_flops(cfg,n_tokens)` 提供参数量与前向 FLOPs 交叉检查。
- **步骤**：
  1. 计算 KV 手算例并核对 FP16=8 GiB、INT8=4 GiB、B=4 是 B=1 的 4 倍。
  2. 用 `bench_cpu_bandwidth(gb=0.05, repeat=3)` 与 `bench_cpu_matmul(shape=256, repeat=3)` 量测本机 CPU 的带宽与乘加峰值，取中位数回填估算器（`seed=42`）。
  3. 跑基本情形，记录 `params_M/weights_bytes/kv_cache_bytes/prefill_flops/decode_flops_per_step/mem_read_per_step/ai_*/bound_*/ttft_ms_est/tpot_ms_est/tokens_per_s_est`。
  4. 扫描 \(n_{\text{in}}\in\{64,128,256,512\}\) 与 \(B\in\{1,4\}\)，观察 TTFT、TPOT、KV 与算术强度变化。
  5. 用 4 层 `torch.nn.TransformerEncoderLayer` 合成小模型测 prefill 墙钟时间，与 `ttft_ms_est` 比较，记录相对误差和误差说明。
- **输出**：`outputs/v05/ch01.json`（顶层 `chapter/seed/config/metrics/assertions/runtime_sec`，含 `bench_bw`、`bench_matmul`、`est_vs_measured_error`、`sweep` 等），图 `plots/v05_ch01_scaling.svg`。
- **实测结果**（2026-12-25，云主机 CPU，以本次 `outputs/v05/ch01.json` 为准）：
  - `params=1,176,704`（`params_M=1.176704`），`weights_bytes=2,353,408`；
  - 基本情形 `kv_cache_bytes=655,360`（按 `n_in+n_out=320` 与 `B=1` 计算）；`prefill_flops=736,690,176`；`decode_flops_per_step=2,353,408`；`mem_read_per_step=3,008,768`；`prefill_bytes=2,615,552`；
  - `ai_prefill=281.66`、`ai_decode=0.782`、`ridge_point=10.04`；`bound_prefill="compute"`、`bound_decode="memory"`；
  - CPU 标定 `measured_bw_gbps=10.6017`、`measured_flops_tps=0.10648`（即约 0.106 TFLOP/s，注意单位）；由它们回填得到 `ttft_ms_est=6.918 ms`、`tpot_ms_est=0.284 ms`、`tokens_per_s_est=2551.68`；
  - 合成 4 层 `TransformerEncoderLayer` prefill 实测 `4.116 ms`，估算相对误差 `68.07%`；该误差只作量级检查，不代表大模型误差。
- **断言**：`kv_fp16_example_8GiB`、`kv_int8_example_4GiB`、`kv_scales_with_batch`、`decode_is_memory_bound`、`prefill_is_compute_bound`、`all_contract_fields_present`、`tokens_per_s_positive`、`est_vs_measured_error_finite` 全部通过。
- **教学注记**：CPU 实测带宽/算力远低于 GPU 标称值，这是为了在无 GPU 环境里完整跑通“测量—回填—判定—误差”的流程；把 GPU 标称带宽直接填进 CPU 估算、或把本结果外推为 GPU 绝对延迟，都是错误的。

**怎样读 Lab 的三个数字。**第一，先看 `bound_prefill="compute"` 与 `bound_decode="memory"` 是否与手算一致；这是整套推理成本分析的开关。第二，看 `prefill_flops=736,690,176` 与 `decode_flops_per_step=2,353,408` 的比值约 313 倍，说明处理 256 个输入 token 的 prefill 计算量约等于 313 次单 token decode；于是当输入 256、输出 64 时，总时间该由 prefill 主导，正好对应 `ttft=6.918 ms` 大于 \(64\times0.284=18.2\text{ ms}\) 中的一部分——注意这里 64 步 decode 总计 18.2 ms，仍大于 prefill，因此“prefill 主导”要看输入输出比：本配置下输出步数多，整体仍 decode 时间占比更高。第三，看 `tokens_per_s_est=2551.68`：它是 \(64/(6.918+18.16)\text{ms}\times1000\approx2{,}552\)，不是单步 TPOT 的倒数。把公式和数字逐项对上，才能发现“拿 TPOT 倒数当吞吐”这类口径错误。

**误差为何是 68.07%，而不是 0。**CPU 标定工具测出内存拷贝带宽 10.60 GB/s、矩阵乘峰值 0.1065 TFLOP/s；这些是特定尺寸与线程条件下的中位数，不是硬件上限。合成 4 层 Transformer 的 prefill 实测 4.116 ms，低于估算的 6.918 ms，误差 68.07%。之所以会比估算还快，可能是因为估算器把 `prefill_flops` 与 `prefill_bytes` 分别除以峰值后取 max 得到 6.918 ms，而实际算子对缓存命中与小矩阵有更高有效吞吐；也可能合成模型的隐藏维/FFN 配置与估算模型不完全相同。无论方向如何，正确结论是“估算与实测同一毫秒量级，公式可用于初筛”，而不是“公式被证伪”或“公式精确”。在报告中必须同时写清模型差异、测量重复次数、是否预热与计时边界。

**Lab 设计意图与常见失败排查。**这个 Lab 不是让学员“跑一个脚本看数字”，而是建立“测硬件—算理论—回填估算—对照实测”的完整闭环。步骤 2 必须用本机实际测量值回填，不得抄 GPU 标称参数；如果 `bench_bw` 的样本间波动大于 20%，说明机器负载不稳，应重复测量并取中位数，报告中记录原始样本。步骤 4 的扫描要固定其它变量、只改一个维度，否则无法归因；把结果画成“算术强度 vs 脊点”的图，比只列毫秒数更能解释为什么 `B` 提高对 decode 有利、`n_in` 提高对 prefill 的平方项不利。步骤 5 若误差为负或极大，应首先检查计时是否包含预热、模型精度与估算器是否一致，而不是直接修改公式凑数。

若 `decode_is_memory_bound` 断言失败，优先检查 `bw_gbps` 与 `flops_peak_tps` 的单位与数量级：带宽给成 GB/s 而算力给成 TFLOP/s 时，脊点数值会差 \(10^3\) 到 \(10^6\)，判断完全翻转。若 `kv_cache_bytes` 与手算不一致，检查是否把 `n_in+n_out` 错写成只算输入、或把 `d_model` 与 `h d_h` 重复相乘。若吞吐为 0 或为负，检查公式分母是否漏加 prefill 时间。每条断言对应一个具体的符号或口径错误，排错时应回到公式逐项核对，而不是调随机种子。


<!-- auto-figures:start -->
### 本章图表

![图 5.1-1 推理 FLOPs、KV 字节与算术强度](../../plots/v05_ch01_scaling.svg)

*图 5.1-1　推理 FLOPs、KV 字节与算术强度。数据来源：本章 Lab 生成的 `plots/v05_ch01_scaling.svg`。读法：横轴为输入上下文 n_in，纵轴为 TTFT/TPOT 估算（ms）；看 prefill 与 decode 延迟随上下文增长。*

<!-- auto-figures:end -->

## 常见误区

1. **用同一个算术强度评估 prefill 与 decode。**prefill 一次读权重服务 \(n_{\text{in}}\) 个 token，算术强度可达数百；decode 每步重读全部权重与 KV，算术强度常小于 1。错用同一结论会导致把算力优化投到访存瓶颈上。
2. **KV 容量公式漏因子或混入权重。**漏掉 K/V 两份会少算一半，漏掉字节宽会把元素数当字节数，把权重加进 KV 会混淆“静态占用”与“随序列增长占用”。正确做法是先算每 token 字节数 \(k\)，再乘 \(B\cdot n\)。
3. **TTFT/TPOT/吞吐口径混乱。**把排队时间记入 TPOT、把 decode 记入 TTFT、用 TPOT 倒数冒充吞吐、或用单请求速率冒充系统吞吐，都会让优化前后不可比。报告必须写清起止点、percentile 与并发条件。
4. **拿标称峰值或 CPU 数字直接外推。**CPU 的 10.6 GB/s 与 0.106 TFLOP/s 不代表 GPU；标称峰值也未必是有效算力。回填估算器时要用同一环境下测得的数值，并说明外推边界。
5. **把 toy 误差当作“公式已验证精确”。**68.07% 的相对误差说明量级一致而非精确拟合；应记录误差来源、模型差异与计时边界，并在结论里标注“仅量级检查”。
6. **把 KV 量化当作无代价加速。**INT8 KV 能减半容量与带宽，但可能降低长程检索与数学推理精度；应按 3.4 的误差评估流程做任务级验证，并注意反量化开销。
7. **忽略 prefill 与 decode 的资源竞争。**同一 GPU 上长 prefill 会挤占 decode 的算力与带宽，造成 TPOT 长尾；估算器把两阶段分开算，不等于线上可以无限并发。


### 一页速查：5.1 口径检查清单（B62 教学补丁）

- **容量账**：\(\mathrm{KV}=2BLnh d_h b_w=2BLn d_{\text{model}}b_w\)，确认 K/V 因子 2、层数、batch、输入+输出长度和字节宽，缺一项就会差 2 倍或数量级。
- **计算账**：prefill 包含 \(4Ln^2d_{\text{model}}\) 的注意力二次项，decode 每步约 \(2PB\)；不要把 batch 重复乘进每一层。
- **带宽账**：decode 每步读权重 \(Pb_w\) 与全部 KV，算术强度 \(I=\mathrm{FLOPs}/\mathrm{Bytes}\) 与脊点 \(F_{\text{peak}}/B_w\) 比较，不能拿 prefill 的 AI 套 decode。
- **时间账**：TTFT 含排队与 prefill，TPOT 不含排队；吞吐是整请求或输出 token 的速率，不是 TPOT 的倒数。
- **单位账**：GB 与 GiB 差约 7.4%，ms 与 s、GB/s 与 TB/s、TFLOP/s 与 GFLOP/s 必须统一后再比较。
- **报告账**：写清工作负载、并发、P95、原始 JSON 与复现命令；只有量级一致的 CPU 估算不能外推为 GPU 绝对延迟。

## 习题

1. ★（约 3 分钟）写出 KV cache 容量公式，并代入一组给定配置手算字节数。**详解**：\(\mathrm{KV}=2BLnh d_h b_w=2BLnd_{\text{model}}b_w\)。取 \(L=32,h=32,d_h=128,n=4096,B=4,b_w=2\)，得 \(2\times4\times32\times4096\times4096\times2=8\text{ GiB}\)；检验单位：2（K/V）×4（batch）×32（层）×4096（token）×4096（每 token 元素）×2 字节。**常见错误**：漏掉 K/V 的因子 2，或把 \(d_{\text{model}}\) 与 \(h d_h\) 重复相乘。
2. ★（约 3 分钟）分别写出 prefill 与 decode 的 FLOPs 与访存特征，说明为什么 decode 典型是 memory-bound。**详解**：prefill \(\approx B(2Pn_{\text{in}}+4Ln_{\text{in}}^2d_{\text{model}})\)，一次读权重服务多个 token，算术强度高，典型 compute-bound；decode \(\approx2PB\)，每步重读全部权重与 KV，算术强度低，典型 memory-bound。**判据**：比较 \(I\) 与脊点 \(F_{\text{peak}}/B_w\)，不要凭“矩阵乘多”或“token 少”直觉判断。
3. ★★（约 6 分钟）推导 decode 算术强度随上下文长度 \(n\) 的变化趋势，并说明 KV 量化到 INT8 对它的影响。**详解**：\(I_{\text{decode}}(n)=\frac{2PB}{P b_w+\mathrm{KV}(n)}\)，其中 \(\mathrm{KV}(n)\propto n\)，故 \(I\) 随 \(n\) 单调下降并趋于 0。KV 从 FP16 变 INT8 时 \(\mathrm{KV}\) 减半，分母减小，\(I\) 上升；同时访存时间下降。若 KV 项在分母中占比 \(\alpha\)，访存时间近似变为 \(1-\alpha/2\) 倍，而非整个 decode 时间减半。**易错**：把 KV 量化说成“加速两倍”而不区分 KV 占比。
4. ★★（约 6 分钟）写出 TTFT、TPOT 与吞吐的定义，说明排队时间、批大小与上下文长度分别影响哪一项。**详解**：TTFT 从请求到达到首 token，排队与 prefill 都计入；TPOT 是 decode 阶段相邻输出 token 的平均间隔；吞吐是单位时间完成的输出 token 或请求数。排队主要抬高 TTFT（若分时复用也会抬高 TPOT），批大小摊薄权重读取提高吞吐但可能抬高单请求 TPOT，上下文长度抬高 TTFT（prefill 二次项）与 TPOT（KV 访存）。
5. ★★★（约 12 分钟）说明 CPU 标定流程：测什么、如何回填、误差从哪来、哪些结论不能外推；并解释 `est_vs_measured_error` 为什么只用于量级检查。**详解**：测内存拷贝带宽（中位数 GB/s）与矩阵乘算力（中位数 TFLOP/s），分别填入 `bw_gbps` 与 `flops_peak_tps`；误差来自拷贝/矩阵尺寸与模型算子不匹配、Python 调度、冷启动、线程数与缓存命中；不能把 CPU 上“decode 是 memory-bound”之外的绝对毫秒数、吞吐数或最优 batch 外推到大模型 GPU。该误差只说明同一量级、排查公式漏项。
6. ★★（约 6 分钟）设 \(L=32,h=32,d_h=128,n=4096,B=4,\text{FP16}\)，计算 KV cache；再算 INT8 后的值，并解释为何与批大小成线性。**详解**：FP16 为 8 GiB，INT8 为 4 GiB；公式中每层每 token 的 K/V 字节固定，容量是 \(B\) 个相同序列的加和，故严格线性。**追问**：若 GQA 把 KV 头从 32 降到 8，容量变为原来的 \(1/4\)，即 FP16 2 GiB。
7. ★★（约 6 分钟）给定 `n_in=256,B=1,n_out=64` 与 JSON 的估算结果，验证 `tokens_per_s_est` 与 `ttft/tpot` 的关系。**详解**：总时间约 \(6.918+64\times0.284=25.09\text{ ms}\)，输出速率 \(64/0.02509\approx2{,}551\) token/s，与 `2551.68` 一致；这说明吞吐字段按“输出 token 数除以单请求总时间”定义，不含批内并发放大。
8. ★★★（约 12 分钟）若把批量从 1 提到 8，预测 `ai_decode`、TPOT 与吞吐如何变化，并指出估算器没有建模的因素。**详解**：由 \(I_{\text{decode}}=2PB/(W+B\mathrm{KV})\)，\(B\) 增大使算术强度上升，访存摊薄，TPOT 下降、吞吐上升；但显存受 \(B\cdot\mathrm{KV}\) 限制，且真实系统队列、长度不齐、内核效率与通信开销未建模，因此只能作趋势预测，需 5.3 的离散事件仿真验证。

## 论文地图（v2.3）

- **经典必读（3–5 篇）**：Pope et al. (2023), *Efficient LLM Inference on CPUs*；Kwon et al. (2023), *Efficient Memory Management for Large Language Model Serving with PagedAttention*（vLLM）；Zheng et al. (2023), *SGLang: Efficient Execution of Structured Language Model Programs*（前缀复用与调度）；Aminabadi et al. (2022), *DeepSpeed-Inference*（系统级推理优化）。
- **前沿锚点（≥2 条，18 个月内，至少 1 条在 12 个月内；C 类章至少 1 条 C 级来源）**：
  - `li2026atrium`：*Atrium: Toward Oracle-Level KV Cache Management*，arXiv:2612.38356，2026-12-23，B 级/预印本，状态“争议”，阅读层级 `extension`。关系：agentic 会话中 KV 命中率而非仅算力决定 prefill 吞吐，支撑本章把 KV 容量、前缀复用与 TTFT 拆开分析；不改变 `kv_cache_bytes` 公式。核验：2026-12-25。
  - `behnam2026bridgekv`：*BridgeKV: Large-Model Prefill and Small-Model Decoding for LLM Inference via KV Cache Translation*，arXiv:2611.11761，2026-11-09，B 级/预印本，状态“争议”，阅读层级 `instructor`。关系：prefill/decode 可用不同规模模型并通过 KV 翻译衔接，提醒本章“同一模型两阶段”假设；成本字段可扩展，基础公式不变。核验：2026-12-25。
  - `aws2026elasticache`：*Announcing distributed KV caching for self-hosted LLMs with Amazon ElastiCache*，AWS Database Blog，2026-11-18，C 级/厂商官方工程报告（非同行评审），状态“争议”，阅读层级 `debate`。关系：分布式 KV cache 可降低 TTFT/成本，作为系统级工程线索；厂商自评数字不进入正文结论，本条满足 C 类章至少 1 条 C 级来源的要求。核验：2026-12-25。
- **状态与争议**：KV cache 容量与 prefill/decode 分解是成熟教学结论；争议在于 KV 管理目标（命中率 vs 显存占用）、prefill 与 decode 是否必须同模型、分布式缓存的收益边界。三个锚点均按“争议”登记，正文不把厂商数字当结论。
- **检索记录**：2026-12-25 按 v2.3 §7.4 执行，查询式与排除记录见 `frontier/search_log.md`；台账 `frontier/anchors.yaml`，覆盖状态 `frontier/coverage.yaml`（5.1 required/STABLE，C 类）。

## 章末验收

1. `python -m labs.v05.ch01_inference` 跑通，`outputs/v05/ch01.json` 的 assertions 全为 `passed: true`；`kv_fp16_example_8GiB` 与手算一致。
2. 能默写 KV 容量、prefill/decode FLOPs、算术强度、TTFT/TPOT/吞吐公式，并与估算器字段一一对应。
3. 能给出一组 CPU 标定后的带宽与算力，解释误差来源，并写出至少三条外推边界。
4. 能说清 C 级来源为何不是同行评审证据、正文如何使用它。

## 衔接

- 用到：1.5（配置与参数量）、1.7（自回归生成）、3.2（GQA/MLA 对 KV 公式的修改）、3.6（roofline）。
- 被引用：5.2（推理开销）、5.3（调度与批处理指标）、5.4（KV 传输与分布式缓存）、5.5（成本模型）。
- 不用会怎样：无法判断一个推理优化到底省的是算力、显存还是带宽；会把 prefill 的算力结论错套到 decode，也无法读懂 KV cache 管理与分布式缓存的报告。

**使用提醒**：本章所有估算数字都依赖配置与硬件标定，换模型或换机器必须重新计算，不能直接套用表格中的数值结论。

> 跨章综合题：见附录 I（`docs/appendices/I_cross_chapter_problems.md`）卷 5 的两道综合题（I.5.1、I.5.2）。
