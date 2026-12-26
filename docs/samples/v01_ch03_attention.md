# 1.3 注意力机制：缩放点积、多头与梯度

> v2.3 正文样章（B0；B35 扩写）｜A 类 required｜STABLE｜建议学时 9h｜对应代码 `llmbook/nn/attention.py`、`labs/v01/ch03_attention.py`

## 定位与先修

本章承接 0.1（矩阵乘法、投影、范数）、0.2（softmax 作为归一化分布）、0.3（链式法则与梯度）、0.4（softmax 数值稳定性）、0.6（autograd 与反向传播），回答一个核心问题：**序列中的每个位置如何根据当前查询，从其他位置选择并聚合信息**。注意力（attention）把“查询—键—值”三组向量放进一个可微的加权平均里：查询与键的点积决定看谁，softmax 把打分变成概率，值被这些概率加权求和。它替代了 1.1 的固定 n-gram 窗口与循环网络的顺序瓶颈，是 1.4 RoPE、1.5 Transformer block、1.6 MiniGPT、1.7 解码以及 3.2/3.3 的 MQA/GQA/MLA、FlashAttention、稀疏与线性注意力的共同底座。

先修的关键接口有三个：矩阵形状（谁能和谁乘）、softmax 的行归一化（每一行概率和为 1）、链式法则（softmax 与矩阵乘法如何反向）。如果 0.4 的稳定 softmax 不熟，本章的 mask 与数值边界会难以理解；如果 0.6 的 autograd 不熟，`gradcheck` 与 `G_Q/G_K/G_V` 的检验会变成黑箱。本章 Lab 用单头 \(n=4,d_h=3\) 手算例与多头 \(B=2,n=9,d_{\text{model}}=16,h=4\) 样例，在 CPU 上完成 mask、解析梯度、autograd 对拍、缩放前后打分标准差与梯度范数对比，并导出注意力热图。

## 学习目标

1. 能写出缩放点积注意力的完整公式，说明 Q、K、V 三个投影的角色、张量形状与每个维度的含义。
2. 能从点积方差出发推导缩放因子 \(\sqrt{d_h}\)，解释不缩放时 softmax 饱和与梯度消失的机理，并区分“缩放防饱和”与“稳定 softmax 防溢出”。
3. 能实现因果 mask，区分“softmax 后乘 0”与“softmax 前加 \(-\infty\)”两种做法，说明全掩码行为何产生 NaN 以及如何避免。
4. 能实现多头注意力：投影、分头、并行打分、拼接与输出投影，算清时间与显存复杂度，并说明头数变化对参数量的影响。
5. 能推导 \(G_V,G_A,G_S,G_Q,G_K\) 的解析梯度，通过 float64 `gradcheck` 数值检验，并读懂单头/多头权重热图。
6. 能复述本章 Lab 的 7 条断言与边界说明，知道哪些数值可以外推到其他初始化、哪些只能用于解释饱和机理。

## 知识点清单

- 必修：Query（查询）、Key（键）、Value（值）、相似度打分、缩放点积注意力（scaled dot-product attention）、softmax 行归一化、因果 mask（causal mask）、上三角 mask、加法 mask 与布尔 mask、注意力权重矩阵、加权求和、多头注意力（multi-head attention）、分头与拼接、输出投影 \(W_O\)、注意力复杂度 \(O(n^2d+nd^2)\)、点积方差分析、softmax 饱和、softmax 雅可比、解析梯度、`gradcheck`、注意力权重热图、KV cache 接口。
- 选读：加性注意力（Bahdanau）与点积注意力（Luong）对比、相对位置注意力、注意力头角色多样性（Voita 等）、稀疏 mask 概览、attention dropout、MQA/GQA/MLA（3.2）、FlashAttention 的 tiling 与 online softmax（3.3）、induction heads（8.4）。
- 关键区分：① Q 与 K 做点积产生打分，V 被加权求和；Q/K/V 都来自同一输入时是自注意力（self-attention），来自不同来源时是交叉注意力（cross-attention）；② 缩放因子 \(1/\sqrt{d_h}\) 与稳定 softmax 的“减最大值”解决的是不同问题：前者控制 logits 方差与饱和，后者控制指数溢出；③ mask 是在 softmax 之前屏蔽，不是对概率做事后清零；④ 注意力权重是当层的信息混合比例，不是因果解释。

## 核心公式与推导

### 1. 单头缩放点积注意力与形状

给定查询矩阵 \(Q\in\mathbb R^{n_q\times d_h}\)、键矩阵 \(K\in\mathbb R^{n_k\times d_h}\)、值矩阵 \(V\in\mathbb R^{n_k\times d_h}\)。先算查询与每个键的缩放点积，再按查询行做 softmax，最后对值加权：
\[
S=\frac{QK^\top}{\sqrt{d_h}},\qquad
A=\operatorname{softmax}_{\text{row}}(S+M),\qquad
O=AV.
\]
这里 \(S,A\in\mathbb R^{n_q\times n_k}\)，\(O\in\mathbb R^{n_q\times d_h}\)，\(M\) 是加法 mask：保留位置取 0，屏蔽位置取 \(-\infty\)。第 \(i\) 个查询的输出为
\[
o_i=\sum_{j=1}^{n_k} A_{ij}v_j,\qquad
A_{ij}=\frac{\exp(S_{ij}+M_{ij})}{\sum_{j'=1}^{n_k}\exp(S_{ij'}+M_{ij'})}.
\]
注意 softmax 是沿**键维**逐行做的：每一行对应一个查询，行内 \(n_k\) 个权重之和为 1。把 softmax 做错到列方向，会得到每个键位置对所有查询之和为 1，形状虽不变但语义全错，且后续 `G_S` 的行归一化项也会对不上。

在自注意力中，输入 \(X\in\mathbb R^{n\times d_{\text{model}}}\) 经三个线性投影得到 \(Q=XW_Q,K=XW_K,V=XW_V\)，其中 \(W_Q,W_K,W_V\in\mathbb R^{d_{\text{model}}\times d_h}\)（单头时 \(d_h=d_{\text{model}}\)）。也可以不投影、直接把词嵌入当作 Q/K/V，但会失去可学习的查询/键/值子空间；标准 Transformer 的每个子层都用独立投影。交叉注意力中 Q 来自解码器、K/V 来自编码器，公式不变，只是 \(n_q\) 与 \(n_k\) 可能不同；因果 decoder 的 self-attention 则额外加下三角 mask。

### 2. 手算一行：\(n=4,d_h=3\)

取单个查询 \(q=(1,0,1)\)，键矩阵的四行分别为 \(k_1=(1,0,0)\)、\(k_2=(0,1,0)\)、\(k_3=(0,0,1)\)、\(k_4=(1,1,0)\)。先算未缩放点积 \(q\cdot k_j=(1,0,1,1)\)，除以 \(\sqrt{3}\approx1.732\) 得 \(S=(0.5774,0,0.5774,0.5774)\)。取指数：三个 \(e^{0.5774}=1.7813\)，一个 \(e^0=1.0\)，和为 \(3\times1.7813+1=6.3439\)，所以
\[
A=\left(\frac{1.7813}{6.3439},\frac{1}{6.3439},\frac{1.7813}{6.3439},\frac{1.7813}{6.3439}\right)\approx(0.2808,0.1576,0.2808,0.2808),
\]
行和为 1。再取值 \(v_1=(1,0,0)\)、\(v_2=(0,1,0)\)、\(v_3=(0,0,1)\)、\(v_4=(1,1,1)\)，加权求和：
\[
o=0.2808v_1+0.1576v_2+0.2808v_3+0.2808v_4\approx(0.5616,0.4384,0.5616).
\]
第一步维数为 \((4,3)\) 的 K 乘 \((3,1)\) 的 q 转置得 4 个打分；第二步是 4 个数的 softmax；第三步是权重与 \((4,3)\) 的 V 相乘得 3 维输出。若没有缩放，打分为 \((1,0,1,1)\)，指数后三个 \(e=2.7183\)、一个 1，和为 9.1548，权重变成 \((0.2970,0.1092,0.2970,0.2970)\)，更尖锐；缩放的作用就是让打分幅度变小、分布更平滑。这个例子里 \(d_h=3\) 仅用于手算，实际 RoPE 需要偶数头维（1.4），但注意力本身对任意正整数 \(d_h\) 都有定义。

### 3. 为什么要除以 \(\sqrt{d_h}\)：方差、饱和与梯度

假设 \(q,k\in\mathbb R^{d_h}\) 的各分量独立同分布、均值 0、方差 1，且 \(q\) 与 \(k\) 独立。点积
\[
s=q\cdot k=\sum_{r=1}^{d_h}q_rk_r
\]
的每一项均值为 0、方差为 \(\mathbb E[q_r^2]\mathbb E[k_r^2]=1\)，且项间不相关，因此
\[
\mathbb E[s]=0,\qquad \operatorname{Var}(s)=d_h,\qquad \operatorname{Std}(s)=\sqrt{d_h}.
\]
不缩放时，\(d_h=64\) 的标准差是 8，\(d_h=128\) 约 11.3；多个键的 logits 之间会出现约 \(\sqrt{d_h}\) 量级的差距，softmax 很容易把最大项推到接近 1、其余项接近 0。softmax 对 logits 的雅可比为
\[
\frac{\partial A_{ij}}{\partial S_{ik}}=A_{ij}(\delta_{jk}-A_{ik}),
\]
当某一项 \(A_{ij}\approx1\)、其余 \(\approx0\) 时，雅可比几乎全为 0，反向传播到 Q/K 的梯度被压到接近 0；这就是“饱和导致梯度消失”。除以 \(\sqrt{d_h}\) 后方差回到 1，打分保持在 softmax 的非饱和区，不同头维度下的梯度尺度也更一致。

要区分两件事：缩放因子解决的是**表示与优化**问题（logits 方差随 \(d_h\) 增长），不是“防止浮点溢出”。浮点溢出（例如 \(e^{1000}\) 变 inf）由 0.4 的稳定 softmax 解决：先减每行最大值，\(\operatorname{softmax}(x)=\operatorname{softmax}(x-\max_jx_j)\)，不改变输出。即使已经减最大值，如果未缩放且 logits 差异很大，softmax 仍会变成近似 one-hot，梯度仍会消失。反过来，缩放也不能替代稳定 softmax：缩放后的 logits 仍有很大可能超出 exp 的安全范围，尤其是混合精度或长序列训练时。

Lab 的自匹配探针把这一机理单独放大：令查询与键对齐，使未缩放打分具有较大方差，实测未缩放打分标准差 25.4395、缩放后 3.1799；未缩放梯度范数 \(4.2190\times10^{-14}\)，缩放后 \(1.0828\times10^{-2}\)，相差约 12 个数量级。注意：如果改用独立随机 Q/K，未缩放的梯度范数不一定更小，因为打分同时少了 \(1/\sqrt{d_h}\) 这个线性因子，梯度方向与幅度会随构造改变；Lab 故意采用“查询与键对齐”的自匹配序列，是为了让未缩放 softmax 先饱和、把饱和效应单独暴露出来。正文不把这个数值外推为“任意初始化下未缩放一定梯度消失”的结论；在真实模型里还要看 logits 分布、层归一化、残差与训练后的投影矩阵。

### 4. 因果 mask：加法、布尔与全掩码边界

解码器自回归生成时，位置 \(i\) 只能看到 \(j\le i\)，不能看到未来 token。因果 mask 定义为
\[
M_{ij}=\begin{cases}0,&j\le i,\\ -\infty,&j>i,\end{cases}
\]
然后计算 \(A=\operatorname{softmax}(S+M)\)。因为 \(e^{-\infty}=0\)，屏蔽位置的权重精确为 0（数值上在浮点 exp 下是 0），且 softmax 的分母只包含可见位置。也可以在实现中把 mask 写成布尔张量，约定 `True=可见`：先把所有可见位置保留原值、不可见位置填 \(-\infty\)，再 softmax；本包 `MultiHeadAttention.forward(..., mask="causal")` 与 `ScaledDotProductAttention.forward(..., is_causal=True)` 都走这一约定。两条入口不能重复叠加：若已经在 `ScaledDotProductAttention` 内加了因果 mask，又在外层传 `mask="causal"`，虽然结果通常仍相同（再屏蔽一次上三角），但在某些自定义 mask 组合时可能把对角线也屏蔽掉。

**为什么不能先 softmax 再乘 0**：假设先对完整打分做 softmax，然后把上三角权重乘 0。这样分子被清零，但分母还是对所有 \(n_k\) 个位置求和，保留位置的权重和小于 1，输出被整体缩小；更严重的是如果某一行全部被屏蔽（例如人为把未来位置全部置 0，包括对角），softmax 之前该行全为 \(-\infty\)，最大值为 \(-\infty\)，减最大值出现 \(-\infty-(-\infty)=\text{NaN}\)，反向传播也会传播 NaN。即使先 softmax 后乘 0 在“每行至少留一个可见位”时不会 NaN，它仍然改变了概率归一化，不再是无偏的加权平均。正确做法只有一种：在 softmax 之前屏蔽，并保证每行至少有一个可见位置（标准因果 mask 下位置 0 看到自己，故安全）；如果确实需要全屏蔽行，应显式把该行输出置零或把其 logits 替换为有限安全值，而不是让 NaN 进入反向。

**mask 与梯度**：屏蔽位置在 softmax 输出为 0，因此这些位置的 \(G_S\) 也为 0；但它们对应的未屏蔽位置仍会受到行归一化项影响，不能简单把上三角的 \(G_S\) 设零就完事，必须先把 \(G_A=G_OV^\top\) 算出、再按 softmax 雅可比求 \(G_S\)，最后乘 mask（或利用 \(A\) 已为 0 使 \(G_S\) 自动为 0）。实现里先算 \(G_S=A\odot(G_A-(\sum_jA_{ij}G_{A,ij})\mathbf1^\top)\)，其中 \(A\) 的屏蔽位置为 0，故对应 \(G_S\) 自然为 0。若你手工把 mask 作用在打分矩阵上、却没有让 \(A\) 的屏蔽位为 0，梯度就会错。

### 5. softmax 反向与 Q/K/V 解析梯度

设损失对注意力输出的梯度为 \(G_O=\partial L/\partial O\in\mathbb R^{n_q\times d_h}\)。由 \(O=AV\) 得
\[
G_V=A^\top G_O\in\mathbb R^{n_k\times d_h},\qquad
G_A=G_OV^\top\in\mathbb R^{n_q\times n_k}.
\]
对每一行 \(i\)，记 \(a=\operatorname{softmax}(s)\)，上游梯度为 \(g=\partial L/\partial a\)。softmax 的雅可比是
\[
J_{jk}=\frac{\partial a_j}{\partial s_k}=a_j(\delta_{jk}-a_k).
\]
反向传播是向量-雅可比积 \(g_s=J^\top g\)：
\[
(g_s)_k=\sum_j g_j a_j(\delta_{jk}-a_k)
=g_k a_k-a_k\sum_j g_j a_j
=a_k\Bigl(g_k-\sum_j a_jg_j\Bigr).
\]
写成矩阵形式：
\[
G_S=A\odot\Bigl(G_A-\bigl((A\odot G_A)\mathbf1_{n_k}\bigr)\mathbf1_{n_k}^\top\Bigr),
\]
其中 \((A\odot G_A)\mathbf1\) 是每行 \(A_{ij}G_{A,ij}\) 的和，广播相减后再逐元素乘 \(A\)。若把 softmax 的雅可比误写成对角阵 \(A\odot G_A\)，就漏掉了行内归一化项，`gradcheck` 误差会很大；这是本章 Lab 特意用 `softmax_grad_max_error=0.0` 检查的对象。

最后对打分公式 \(S=QK^\top/\sqrt{d_h}\) 求导。设 \(G_S\in\mathbb R^{n_q\times n_k}\)，则
\[
G_Q=\frac{G_SK}{\sqrt{d_h}}\in\mathbb R^{n_q\times d_h},\qquad
G_K=\frac{G_S^\top Q}{\sqrt{d_h}}\in\mathbb R^{n_k\times d_h}.
\]
形状核对：\(G_S\) 是 \((n_q,n_k)\)，乘 \(K\) \((n_k,d_h)\) 得 \((n_q,d_h)=Q\) 的形状；\(G_S^\top\) \((n_k,n_q)\) 乘 \(Q\) \((n_q,d_h)\) 得 \((n_k,d_h)=K\) 的形状。若 \(S=QK^\top\) 写成 \(KQ^\top\)，\(G_Q\) 与 \(G_K\) 的转置位置会互换，必须和形状约定一致。加上 mask 时，只需在 \(G_S\) 上乘可见 mask（或由于 \(A\) 已为 0 自动为 0）；若某行全屏蔽，softmax 输出 NaN，反向 NaN，故实现必须先防全屏蔽。`attention_gradients` 返回的 `G_Q,G_K,G_V` 应与 `torch.autograd.grad` 的结果逐元素比较，Lab 在 float64 下最大相对误差 \(1.60\times10^{-10}\)，远小于 \(10^{-4}\) 阈值，`gradcheck_passed=true`。注意 `torch.autograd.gradcheck` 默认用数值差分对比解析梯度，适合小张量、float64；大模型训练中不会每步做 gradcheck，而是靠单元测试与少量小张量对拍。

### 6. 多头注意力：分头、拼接与输出投影

设模型宽度 \(d_{\text{model}}\)、头数 \(h\)、每头维度 \(d_h=d_{\text{model}}/h\)。四个无偏置投影为 \(W_Q,W_K,W_V,W_O\in\mathbb R^{d_{\text{model}}\times d_{\text{model}}}\)。先把输入 \(X\in\mathbb R^{n\times d_{\text{model}}}\) 投影到 \(Q,K,V\in\mathbb R^{n\times d_{\text{model}}}\)，再按最后一维切成 \(h\) 份，每头 \(Q_i,K_i,V_i\in\mathbb R^{n\times d_h}\)。对每一头独立做缩放点积注意力：
\[
O_i=\operatorname{Attn}\left(QW_{Q,i},KW_{K,i},VW_{V,i}\right)\in\mathbb R^{n\times d_h},
\]
把 \(h\) 个输出按头拼接成 \(O_{\text{cat}}\in\mathbb R^{n\times d_{\text{model}}}\)，再乘输出投影：
\[
O=O_{\text{cat}}W_O\in\mathbb R^{n\times d_{\text{model}}}.
\]
在 batch 实现中，形状通常是 \(Q,K,V\in\mathbb R^{B\times h\times n\times d_h}\)，打分 \(S\in\mathbb R^{B\times h\times n_q\times n_k}\)，权重 \(A\) 同形，每头输出 \(O_i\in\mathbb R^{B\times h\times n_q\times d_h}\)，转置拼回 \(B\times n_q\times d_{\text{model}}\)。Lab 的多头样例 \(B=2,n=9,d_{\text{model}}=16,h=4\)，所以 \(d_h=4\)，`mha_out_shape=[2,9,16]`、`weights_shape=[2,4,9,9]`；若把 `[B,h,n,d_h]` 与 `[B,n,h,d_h]` 转置错，`weights_shape` 会变成 `[2,9,4,9]` 或在 `W_O` 处报形状错。

**参数量**：四个投影各 \(d_{\text{model}}^2\)，共 \(4d_{\text{model}}^2\)；若带偏置再加 \(4d_{\text{model}}\)，本包 Lab 的 block 使用无偏置投影，所以注意力参数是 \(4d_{\text{model}}^2=4\times16^2=1024\)（多头样例的模型）或按 1.5 的 \(d=128\) 得 65,536。头数 \(h\) 不改变总参数量：固定 \(d_{\text{model}}\) 时，把 \(h\) 从 4 改成 8，只是每头维度从 \(d/4\) 变成 \(d/8\)，四个 \(d\times d\) 投影仍是 \(4d^2\)；改变的是注意力的形状、每头表达粒度与计算并行度。输出投影 \(W_O\) 不是可选项：若去掉 \(W_O\)，多头输出只是各头直接拼接，缺少跨头线性混合，表达能力会受限；第 7 题会设计一个对照实验验证。

**复杂度**：每头打分 \(Q_iK_i^\top\) 需约 \(2n^2d_h\) FLOPs，加权 \(A_iV_i\) 再需约 \(2n^2d_h\)，合计 \(4n^2d_h\)；乘 \(h\) 头为 \(4n^2d_{\text{model}}\)，即 \(O(n^2d)\)。四个投影 \(XW\) 各约 \(2nd^2\)，共 \(8nd^2=O(nd^2)\)；输出投影再加 \(O(nd^2)\)。所以总时间主项为
\[
O(n^2d+nd^2),
\]
其中 \(d=d_{\text{model}}\)。当 \(n\gg d\) 时注意力平方项主导，当 \(n\ll d\) 时投影项主导。显存方面，训练时保存的打分/权重矩阵为 \(B h n_q n_k\) 个元素（每头一份），K/V 缓存推理时按层保存的 K、V 各 \(B n d_{\text{model}}\) 个元素；当序列长度翻倍时，注意力计算量与打分显存约变为 4 倍，K/V cache 约变为 2 倍。这解释了为什么长上下文推理的瓶颈从参数转向 KV cache 与注意力带宽（5.1），也解释了 FlashAttention 为什么通过分块与重算避免物化 \(n\times n\) 矩阵（3.3）。

### 7. 多头热图怎么读、不能读出什么

Lab 生成两张图：`plots/v01_ch03_attention_single_head.svg` 与 `plots/v01_ch03_attention_heads.svg`。单头热图取小样例的一行或一个头的权重，行是查询位置、列是键位置，纵轴向下；因果 mask 下上三角应为空白或 0，非零权重只出现在下三角（含对角线），每一行非零权重之和为 1。`causal_upper_weights_max=0.0` 与 `weights_row_sum_max_error=1.19e-7` 分别检查这两点；后者是 float32 归约误差，阈值 \(10^{-6}\) 内。多头热图画 `[B,h,n,n]` 中某个 batch 的 4 个头，可以看到不同头的权重模式可能不同（有的看前一个位置、有的看自己、有的分散），但这只是当层、当前输入下的信息混合比例，**不能**单凭热图推出模型为何做出某个预测，也不能把“某个头权重高”直接解释成语义重要度。注意力权重可能被后续层、MLP、残差与归一化改写，热图更适合用来检查 mask 是否生效、是否有退化的全零/均匀模式、以及不同头是否塌缩成相同模式。

### 8. Lab 规格、实测读数与断言

Lab 入口 `python -m labs.v01.ch03_attention`，在 CPU 上运行，固定 `seed=42`，不下载数据。模块 `llmbook/nn/attention.py` 提供 `ScaledDotProductAttention(dropout=0.0).forward(q,k,v,mask=None,is_causal=False,return_weights=False,scale=True)`、`MultiHeadAttention(d_model,n_heads,dropout=0.0).forward(x_q,x_k=None,x_v=None,mask=None,return_weights=False)`，以及辅助函数 `scaled_dot_product_attention`、`softmax_grad`、`attention_gradients`。步骤：

- 在 \(n=4,d_h=3\) 单头上手算一行，核对打分、softmax 与输出。
- 用 `is_causal=True` 与 `mask="causal"` 分别检查上三角权重为 0。
- 用 `attention_gradients` 与 `torch.autograd.gradcheck` 对照 Q/K/V 解析梯度。
- 构造查询与键对齐的自匹配序列，比较不缩放与缩放的打分标准差与梯度范数。
- 画单头热图与多头权重热图并写 JSON/断言。


本次重跑耗时 2.443 秒，关键读数：`gradcheck_passed=true`，`gradcheck_max_rel_error=1.6019194304384143e-10`，`gradcheck_max_abs_error` 同为 \(1.60\times10^{-10}\)，`softmax_grad_max_error=0.0`，`causal_upper_weights_max=0.0`，`weights_row_sum_max_error=1.1920928955078125e-07`，`mha_out_shape=[2,9,16]`，`weights_shape=[2,4,9,9]`，`score_std_unscaled=25.43953113067659`，`score_std_scaled=3.1799413913345735`，`grad_norm_unscaled=4.219024353761107e-14`，`grad_norm_scaled=0.010828128246306674`。七条断言全部通过：`gradcheck_passed`（对拍通过）、`manual_grad_max_rel_error`（相对误差低于 \(10^{-4}\)）、`softmax_grad_max_error`（softmax 梯度手算与函数一致）、`causal_upper_weights_zero`（上三角为 0）、`attention_row_sum_error`（行和误差低于 \(10^{-6}\)）、`unscaled_score_std_gt_scaled`（未缩放打分标准差更大）、`unscaled_grad_norm_lt_scaled`（未缩放梯度范数更小）。

读这些数时注意三点。第一，`softmax_grad_max_error=0.0` 是同一份数值路径下的精确一致，不代表软件库整体没有误差；`weights_row_sum_max_error=1.19e-7` 来自 float32 行和与 1 的差，说明 softmax 归一化正确到单精度。第二，`gradcheck_max_rel_error=1.60e-10` 是 float64 下的手工解析梯度与 autograd 对拍，阈值 \(10^{-4}\) 留出了足够余量；若改用 float32，误差通常会升到 \(10^{-6}\)–\(10^{-5}\)，阈值也要放宽。第三，`score_std_scaled=3.18` 大于 1 并不矛盾：方差分析假设独立同分布、单位方差，而自匹配探针的 Q/K 高度对齐，缩放后打分仍有较大方差；它仍显著低于未缩放的 25.44，因此能说明缩放把分布拉回较可训练的范围。梯度范数 \(4.22\times10^{-14}\) 与 \(1.08\times10^{-2}\) 的对比同样只针对自匹配构造，不应外推为“所有未缩放注意力都梯度消失”。

### 9. 前沿锚点与争议边界

第一条 `lai2026msa2`（*MiniMax Sparse Attention 2: Hardware-Efficient Long-Context Modeling at Frontier Scale*，arXiv:2612.07395，2026-12-04，B 级/预印本，争议，`extension`）挑战“理论 FLOPs 省一半就会端到端加速”的直觉：稀疏注意力可能减少 \(QK^\top\) 的理论计算，但索引器、softmax、内存搬运与硬件利用率会让实际收益打折扣，且长上下文还需要与位置编码、KV cache 协同。它支撑本章复杂度分析不要把 \(O(n^2d)\) 的代数式直接当成延迟承诺，要区分 scorer 与主注意力、理论 FLOPs 与实际吞吐。第二条 `kubicek2026lsa`（*Latent Sparse Attention: Towards Subquadratic Ultra-Long Context Attention*，arXiv:2610.42147，2026-10-30，B 级/预印本，争议，`extension`）说明长上下文稀疏路线的索引器成本仍可能是二次的，提醒本章 \(O(n^2)\) 账本要分清主注意力与选键 scorer。两条锚点均标“争议”，不改变 \(QK^\top\)、softmax 与 \(AV\) 的核心推导；本章 Lab 仍实现稠密单头/多头注意力，不实现稀疏变体。

### 10. 工程实现检查清单与常见故障

实现注意力时按六步自检：

- 检查形状：\(Q\) 的最后一维等于 \(K\) 的最后一维，\(K\) 与 \(V\) 的序列长度相同，\(n_q\) 与 \(n_k\) 可以不同。
- 检查缩放：打分除以 \(\sqrt{d_h}\)，不要写成 \(d_h\) 或漏掉。
- 检查 mask：在 softmax 之前把屏蔽位填 \(-\infty\)，保证每行至少一个可见位置，不把 `is_causal` 与外层 `mask="causal"` 重复叠加。
- 检查 softmax 稳定：先减每行最大值再 exp，避免 nan/inf，但减最大值不替代缩放。
- 检查 softmax 反向：必须包含行内归一化项，屏蔽位 \(G_S\) 为 0，用 `gradcheck` 在 float64 小张量上验证。
- 检查多头：投影后分头、每头独立 softmax、拼接后必须乘 \(W_O\)，输出形状回到 `[B,n,d_model]`。常见故障包括：把 softmax 按列做导致行和不为 1；把 `QK^T` 写成 `KQ^T` 导致形状在方形时静默正确却语义翻转；dropout 只在训练模式开启、评估时忘记切换；mask 用 \(-\min\) 浮点数而不是 \(-\infty\)，在极端 logits 下仍可能泄漏；以及多头 `W_O` 忘记加偏置或误加偏置导致参数量与 1.5 的公式对不上。这些故障大多能在小张量 \(n=4,d_h=3\) 上手算或 gradcheck 时被抓住。


### 11. Padding mask、组合 mask 与批量实现

真实训练是按 batch 拼接不等长序列的，短序列在右侧用 `<pad>` 补齐；这些 pad 位置既不应被查询看到，也不应作为键被其他位置注意到。实现上通常有两类 mask：**因果 mask**限制“只看过去”，形状可广播为 \(1\times1\times n\times n\) 的下三角；**padding mask**标记每个样本的真实长度 \(L_b\le n\)，形状为 \(B\times1\times1\times n\)（或展开为 \(B\times1\times n\times n\)），键位置 \(j\ge L_b\) 被屏蔽。两者组合时用逻辑与（只有“过去且非 pad”才可见）：\(M^{\text{total}}=\operatorname{causal}\land\operatorname{pad}\)。若组合顺序或广播方向写错，比如把 \(B\times1\times1\times n\) 与 \(1\times1\times n\times n\) 直接相加而不是逻辑与，可能出现某些样本看到 pad、或把其他样本的 pad 长度套到自己身上的错误；Lab 的单样本样例没有 pad，真实 MiniGPT 数据管线（1.6）则需要单独处理。

批量实现还要注意“查询位置本身也可能是 pad”。对 pad 查询，输出没有意义，损失函数应使用 `ignore_index` 忽略这些位置，否则模型会被迫学习预测 pad 后的内容，浪费容量并让 PPL 口径混乱。若某条查询的可见集合为空（例如一条长度 0 的序列、或外部 mask 把包括自身在内的所有位置屏蔽），softmax 前该行全为 \(-\infty\)，结果 NaN；常见保护是给每行至少保留一个安全键（如自身或一个可学习的 sink token），或在 softmax 后把全屏蔽行显式置零并阻止其梯度进入 loss。注意“把全屏蔽行的 logits 改成 0”会让该行输出均匀平均所有 V（包括 pad），并不等于“输出零”，所以更稳妥的做法是同时把该行输出清零。 dropout 也属于批量实现细节：注意力 dropout 通常在 softmax 权重 \(A\) 上、乘 V 之前施加，训练时按概率丢弃部分权重并放大保留项，评估时关闭；它不会改变形状与行和期望，但会让注意力权重在两次前向间不同，因此做 determinism 检查时要切换 `eval()`。

### 12. 复杂度与 KV cache 的手算

用本章 Lab 的配置 \(B=2,n=9,d_{\text{model}}=16,h=4\) 手算一次多头自注意力的主项。打分与加权：每头 \(QK^\top\) 约 \(2n^2d_h=2\times81\times4=648\) FLOPs，\(AV\) 再加 648，共 1296；乘 4 头为 5184，即 \(4n^2d=4\times81\times16=5184\)。四个输入投影各 \(2nd^2=2\times9\times256=4608\)，共 18,432；输出投影再加 4608，总计 \(5184+23040=28224\) FLOPs（这里只算矩阵乘主项，忽略 softmax、偏置、mask 与逐元素开销）。可见在这个小样例里投影项（23,040）远大于注意力项（5,184），因为 \(n=9<d=16\)；当 \(n\) 增大到 64、\(d=128\) 时，注意力项 \(4\times64^2\times128=2{,}097{,}152\)；四个输入投影共 \(4\times2nd^2=8\times64\times16384=8{,}388{,}608\)，输出投影 \(2\times64\times16384=2{,}097{,}152\)，总投影约 10,485,760，总 FLOPs 约 12,582,912，注意力项约占 16.7%。随着 \(n\) 继续增大到 1024，\(4n^2d=4\times1{,}048{,}576\times128\approx5.37\times10^8\)，而投影仍为 \(8nd^2\approx1.34\times10^8\)，注意力项开始主导；这印证了 \(n\gg d\) 时 \(O(n^2d)\) 主导、\(n\ll d\) 时 \(O(nd^2)\) 主导的分界。

再看推理 KV cache。设 \(L=4\) 层、\(B=2\)、\(n=64\)、\(d_{\text{model}}=128\)，以 float16（2 字节）存 K/V：每层 K 和 V 各 \(B\times n\times d_{\text{model}}=2\times64\times128=16{,}384\) 个元素，两份共 32,768 个元素；乘 4 层为 131,072 个元素；乘 2 字节得 262,144 字节，约 0.25 MiB。若 \(n\) 翻到 512，同一配置的 KV cache 约 2.0 MiB；若层数 32、\(d=4096\)、\(n=4096\)、\(B=1\)，则 \(2\times32\times4096\times4096\times2\) 字节 \(=2^{31}\) 字节，约 2 GiB，这还没有算注意力打分与临时缓冲。参数显存可能只有十几 GB，长上下文时 KV cache 会成为主要矛盾；这也是 3.2 的 MQA/GQA/MLA（共享或压缩 K/V）与 5.1 的 PagedAttention、KV 量化、前缀复用的动机。注意训练时不需要“历史 KV cache”，但需要保存每层的 K、V 与打分矩阵用于反向，显存随 \(Bhn^2\) 增长；推理时只算一行查询（自回归逐 token），每步复杂度从训练的 \(O(n^2d)\) 降到 \(O(nd)\) 每层，长上下文的瓶颈从计算转向读取历史 KV 的带宽。

### 13. 与循环网络、卷积的接口比较

把注意力放进序列建模谱系里，可以更清楚它改了什么。循环网络（RNN/LSTM）按时间步顺序更新隐状态，任意两个位置的信息传递路径长度最多为 \(O(n)\)，难以并行且长程梯度易衰减；卷积网络（CNN/TCN）用局部核堆叠，路径长度 \(O(n/k)\)（\(k\) 为核宽），并行度高但需要多层才能看到远处。自注意力在每一层里让任意两个位置直接交互，路径长度 \(O(1)\)，训练时可以对整段序列并行计算打分矩阵；代价是计算量 \(O(n^2d)\) 与显存 \(O(Bhn^2)\)，以及需要位置编码（1.4）告诉模型顺序，否则它对输入排列是置换等变的（causal mask 只限制可见范围，不告诉模型绝对距离）。因此注意力不是“无条件优于 RNN/CNN”，而是在长程依赖、并行训练与平方成本之间的取舍；在 \(n\) 较小或需要极长流式序列时，循环/状态空间模型、线性注意力或分块稀疏注意力仍有价值，这也是 3.5 与前沿锚点讨论的主题之一。

### 14. 头数、头维与表达能力的权衡

固定 \(d_{\text{model}}=64\) 时，取 \(h=1\) 得到单头 \(d_h=64\)，取 \(h=8\) 得到 8 个 \(d_h=8\) 的头，四投影参数量都是 \(4\times64^2=16{,}384\)。头数增加带来两件事：

- 一是多个头可以在不同子空间学习不同的注意力模式（例如有的头看前一个 token、有的头看句首、有的头分散看全局），
- 二是每个头的打分/加权矩阵变小、并行度更高；但头维 \(d_h\) 太小会限制每个头对 Q/K 的表示容量，打分方差也按 \(\sqrt{d_h}\) 变化，缩放后仍需合适的初始化。经验上常见 \(d_h=64\) 或 \(128\)，但这不是定律；头数过多时一些头可能学成相同模式（头塌缩），头数过少时表达能力受限。要判断“多头是否真的有用”，应做固定参数量的对照：保持 \(d_{\text{model}}\) 与总参数相同，只改 \(h\)，在同一数据、种子与训练预算下比较验证损失、不同头的权重相似度与消融某个头后的性能；本章 Lab 只展示多头形状与热图，不声称“头越多越好”。第 8 题去掉 \(W_O\) 的对照也是同样的实验设计原则：固定其他条件，只改一个结构因素，并报告多次随机种子的差异。


### 15. 自注意力、交叉注意力与因果注意力的接口

同一个 `ScaledDotProductAttention` 模块可以服务三种接口，区分点在 Q、K、V 的来源与 mask。**自注意力**（self-attention）中 Q/K/V 来自同一个序列 \(X\)，形状均为 \(B\times n\times d_{\text{model}}\)，若用于 encoder（如 BERT 式双向编码）则不加因果 mask，每个位置可以看全序列；若用于 decoder 则加因果 mask，位置 \(i\) 只看 \(j\le i\)。**交叉注意力**（cross-attention）中 Q 来自解码器当前序列 \(Y\in\mathbb R^{B\times n_q\times d_{\text{model}}}\)，K/V 来自编码器输出或检索上下文 \(Z\in\mathbb R^{B\times n_k\times d_{\text{model}}}\)，于是 \(S\in\mathbb R^{B\times h\times n_q\times n_k}\)，\(O\in\mathbb R^{B\times h\times n_q\times d_h}\)。交叉注意力通常不需要因果 mask（解码器位置可以看完整上下文），但要加 padding mask 屏蔽上下文中的 pad；在编码器-解码器架构中，K/V 在每个解码层重复使用，因此可以缓存或预计算，而 Q 每步变化。**因果自注意力加 KV cache** 是 decoder-only 生成的核心：逐步解码时只有新 token 的 Q 需要计算，历史 K/V 从 cache 读取后拼接，当前步的打分只有 \(1\times n\)，复杂度从训练时的 \(O(n^2d)\) 降到每层 \(O(nd)\)。这三类接口共享同一套打分、mask、softmax 与梯度公式，只是输入来源与可见性不同；如果写代码时把交叉注意力的 Q 与 K/V 混淆、或给交叉注意力误加因果 mask，输出形状可能仍然正确，但语义完全变了。因此本章要求先能准确说出“谁查询、谁被查询、谁被加权”，再动手写形状与 mask。

## Lab 规格

- **Lab 名**：多头注意力——mask、梯度检验与热图。
- **入口**：`python -m labs.v01.ch03_attention`（本次重跑 `2.443` 秒；CPU ≤10 分钟；固定 `seed=42`，不下载数据）。
- **模块与签名**：`llmbook/nn/attention.py` 提供 `ScaledDotProductAttention(dropout=0.0).forward(q,k,v,mask=None,is_causal=False,return_weights=False,scale=True)`；`MultiHeadAttention(d_model,n_heads,dropout=0.0).forward(x_q,x_k=None,x_v=None,mask=None,return_weights=False)`；辅助函数 `scaled_dot_product_attention`、`softmax_grad`、`attention_gradients`。单头手算例 \(n=4,d_h=3\)；多头样例 \(B=2,n=9,d_{\text{model}}=16,h=4\)。
- **步骤**：① 手算单头一行，核对打分、softmax、输出；② 用 `is_causal=True` 与 `mask="causal"` 检查上三角权重为 0；③ 用 `attention_gradients` 与 `torch.autograd.gradcheck` 对照 Q/K/V 解析梯度；④ 构造查询与键对齐的自匹配序列，比较不缩放与缩放的打分标准差与梯度范数；⑤ 画单头热图与多头权重热图，行=查询、列=键、纵轴向下；⑥ 写 JSON 与断言。
- **输出**：`outputs/v01/ch03.json`（顶层 `chapter/seed/config/metrics/assertions/runtime_sec`）；图 `plots/v01_ch03_attention_single_head.svg` 与 `plots/v01_ch03_attention_heads.svg`。
- **依赖**：Python 3.12、NumPy、PyTorch CPU、Matplotlib；无网络、无 GPU。

**运行方式（在仓库根目录执行，精确命令）**：

```bash
python -m labs.v01.ch03_attention
```

**输出文件**：`outputs/v01/ch03.json`。

**图表**：`plots/v01_ch03_attention_single_head.svg`、`plots/v01_ch03_attention_heads.svg`。

### 实测读数与断言（来自 `outputs/v01/ch03.json`）

- 运行耗时：`2.443` 秒；随机种子：`42`。

| 指标 | 实测值 |
|---|---|
| `gradcheck_passed` | `true` |
| `gradcheck_max_rel_error` | `1.6019194304384143e-10` |
| `gradcheck_max_abs_error` | `1.6019194304384143e-10` |
| `softmax_grad_max_error` | `0.0` |
| `causal_upper_weights_max` | `0.0` |
| `weights_row_sum_max_error` | `1.1920928955078125e-07` |
| `mha_out_shape` | `[2, 9, 16]` |
| `weights_shape` | `[2, 4, 9, 9]` |
| `score_std_unscaled` | `25.43953113067659` |
| `score_std_scaled` | `3.1799413913345735` |
| `grad_norm_unscaled` | `4.219024353761107e-14` |
| `grad_norm_scaled` | `0.010828128246306674` |

- 断言：**7/7 通过**。
  - `gradcheck_passed`（pass）
  - `manual_grad_max_rel_error`（pass）
  - `softmax_grad_max_error`（pass）
  - `causal_upper_weights_zero`（pass）
  - `attention_row_sum_error`（pass）
  - `unscaled_score_std_gt_scaled`（pass）
  - `unscaled_grad_norm_lt_scaled`（pass）


<!-- auto-figures:start -->
### 本章图表

![图 1.3-1 单头注意力权重与位置](../../plots/v01_ch03_attention_single_head.svg)

*图 1.3-1　单头注意力权重与位置。数据来源：本章 Lab 生成的 `plots/v01_ch03_attention_single_head.svg`。读法：横轴为 key 位置，纵轴为 query 位置，色块为单头因果注意力权重；看下三角与位置衰减。*

![图 1.3-2 多头注意力的分头输出](../../plots/v01_ch03_attention_heads.svg)

*图 1.3-2　多头注意力的分头输出。数据来源：本章 Lab 生成的 `plots/v01_ch03_attention_heads.svg`。读法：横轴为 key 位置，纵轴为 query 位置，色块深浅为注意力权重；看多头是否学到不同位置模式。*

<!-- auto-figures:end -->

## 常见误区

1. 把缩放因子写成 \(d_h\)，或把它说成纯粹的工程防溢出技巧；缩放的依据是点积方差随 \(d_h\) 增长、softmax 容易饱和，防溢出是稳定 softmax 的职责。
2. 先做 softmax 再乘 0 实现 mask，导致分母仍包含被屏蔽项、输出被整体缩小，全屏蔽行还会出现 0/0 或 NaN；正确做法是 softmax 前加 \(-\infty\)。
3. 多头拼接后忘记 \(W_O\)，把“多头”误当成简单的重复计算；缺少输出投影会失去跨头线性混合，参数与表达能力都对不上。
4. 推 softmax 梯度时只写对角项 \(A\odot G_A\)，漏掉行内归一化项 \(A\odot((A\odot G_A)\mathbf1\mathbf1^\top)\)，导致 gradcheck 误差很大。
5. 把注意力权重直接当作因果解释：它只是当层的信息混合权重，后续层、MLP 与残差都会改变表示，不能单独推出模型为何做出某个预测。
6. 把 softmax 沿键维错做成沿查询维，或把 \(QK^\top\) 写成 \(KQ^\top\)；方形 \(n_q=n_k\) 时后者不会报形状错，却把“查询看键”变成“键看查询”，语义翻转。
7. 把 Lab 自匹配探针的“未缩放梯度 4.22e-14”当成所有初始化的规律；独立随机 Q/K 下未缩放还少了线性缩放因子，梯度对比不一定同向，探针只为放大饱和效应。
8. 长上下文只算 \(O(n^2d)\) 的 FLOPs 就预测延迟；实际还受 softmax、显存带宽、索引器/稀疏选择、KV cache 与硬件利用率影响（见前沿锚点与 3.3/5.1）。

## 习题

1. ★（约 3 分钟）写出 Q/K/V 投影前后的形状变化，并指出四个线性层的权重矩阵维度。
   **详解**：设输入 \(X\in\mathbb R^{B\times n\times d_{\text{model}}}\)，\(W_Q,W_K,W_V\in\mathbb R^{d_{\text{model}}\times d_{\text{model}}}\)；投影后 \(Q,K,V\) 均为 \(B\times n\times d_{\text{model}}\)，按头切成 \(B\times h\times n\times d_h\)（\(d_h=d_{\text{model}}/h\)）。每头注意力输出 \(B\times h\times n\times d_h\)，拼回 \(B\times n\times d_{\text{model}}\)，再乘 \(W_O\in\mathbb R^{d_{\text{model}}\times d_{\text{model}}}\)。四个投影各 \(d_{\text{model}}^2\) 参数，无偏置时共 \(4d_{\text{model}}^2\)。

2. ★（约 3 分钟）判断一段代码中的 mask 是“乘 0”还是“加 \(-\infty\)”，说明哪一种会在全掩码行产生 NaN。
   **详解**：若代码在 softmax 之后执行 `weights = weights * mask`，是“乘 0”：分母仍含被屏蔽项，保留位置行和小于 1，但不会因全掩码产生 NaN（只会得到全 0 或除零后乘 0，视实现）；若在 softmax 之前执行 `scores = scores.masked_fill(~mask, -inf)`，是“加 \(-\infty\)”：全掩码行所有分数为 \(-\infty\)，减最大值出现 \(-\infty-(-\infty)=\text{NaN}\)，softmax 输出 NaN。正确做法是 softmax 前加 \(-\infty\)，并保证每行至少一个可见位置。

3. ★★（约 6 分钟）从独立同分布分量假设出发，逐步推导点积方差为 \(d_h\)，说明除以 \(\sqrt{d_h}\) 后方差为何回到 1。
   **详解**：设 \(q_r,k_r\) 独立、均值 0、方差 1，则 \(\mathbb E[q_rk_r]=0\)，\(\operatorname{Var}(q_rk_r)=\mathbb E[q_r^2]\mathbb E[k_r^2]-0=1\)，不同 \(r\) 的项不相关，故 \(\operatorname{Var}(\sum_r q_rk_r)=\sum_r1=d_h\)，标准差 \(\sqrt{d_h}\)。除以 \(\sqrt{d_h}\) 后方差为 \(d_h/(\sqrt{d_h})^2=1\)。当 Q/K 相关或方差不为 1 时，缩放后方差不一定恰好 1（如 Lab 自匹配探针），但仍按 \(d_h\) 归一化了量级。

4. ★★（约 6 分钟）写出 \(G_V,G_A,G_S,G_Q,G_K\) 的链式表达式，并用一个 \(2\times2\) 小张量手工核对 softmax 梯度。
   **详解**：\(G_V=A^\top G_O\)，\(G_A=G_OV^\top\)；逐行 \(G_S=A\odot(G_A-((A\odot G_A)\mathbf1)\mathbf1^\top)\)；\(G_Q=G_SK/\sqrt{d_h}\)，\(G_K=G_S^\top Q/\sqrt{d_h}\)。\(2\times2\) 例：令 \(s=(0,0)\)，则 \(A=(0.5,0.5)\)；上游 \(g=(1,0)\)，则 \(G_S=0.5((1,0)-0.5\cdot(1,0))=0.5(0.5,-0.5)=(0.25,-0.25)\)。用雅可比核对：\(J=\begin{pmatrix}0.25&-0.25\\-0.25&0.25\end{pmatrix}\)，\(Jg^\top=(0.25,-0.25)\)，一致；若漏掉行内项，只写 \(A\odot g=(0.5,0)\)，就错了。

5. ★★（约 6 分钟）手算 \(q=(1,0,1)\)、\(K\) 行 \((1,0,0),(0,1,0),(0,0,1),(1,1,0)\)、\(V\) 行 \((1,0,0),(0,1,0),(0,0,1),(1,1,1)\) 在 \(d_h=3\) 下的注意力输出。
   **详解**：未缩放打分 \(q\cdot k=(1,0,1,1)\)，除以 \(\sqrt3\approx1.732\) 得 \((0.5774,0,0.5774,0.5774)\)；指数为三个 1.7813 和一个 1，和 6.3439，权重 \((0.2808,0.1576,0.2808,0.2808)\)。加权：第一维 \(0.2808\times1+0.2808\times1=0.5616\)；第二维 \(0.1576\times1+0.2808\times1=0.4384\)；第三维 \(0.2808\times1+0.2808\times1=0.5616\)，故 \(o\approx(0.5616,0.4384,0.5616)\)。

6. ★★（约 6 分钟）推导单头注意力对 \(Q\) 与 \(K\) 的梯度，并说明形状如何与参数对应。
   **详解**：\(S=QK^\top/\sqrt{d_h}\)，\(dL/dS=G_S\)。对 \(Q\)：\(\partial L/\partial Q=G_SK/\sqrt{d_h}\)，因为 \(\partial S_{ij}/\partial Q_{ir}=K_{jr}/\sqrt{d_h}\)，求和后为 \((G_SK)_{ir}/\sqrt{d_h}\)，形状 \((n_q,n_k)(n_k,d_h)=(n_q,d_h)\)。对 \(K\)：\(\partial L/\partial K=G_S^\top Q/\sqrt{d_h}\)，形状 \((n_k,n_q)(n_q,d_h)=(n_k,d_h)\)。若 Q/K/V 由 \(X\) 投影得到，再链式乘 \(W_Q,W_K,W_V\) 即可。

7. ★★（约 6 分钟）计算多头注意力 \(d_{\text{model}}=16,h=4,n=9\) 的 Q/K/V/O 参数量（无偏置）与打分张量元素数。
   **详解**：四个投影各 \(16\times16=256\)，共 1024。Q/K/V 形状 \(B\times4\times9\times4\)（\(d_h=4\)）；打分 \(S\) 每 batch 每头 \(9\times9=81\)，共 \(B\times4\times81\) 个元素；Lab \(B=2\) 时为 \(2\times4\times9\times9=648\) 个权重元素，对应 `weights_shape=[2,4,9,9]`。头数改成 8 时 \(d_h=2\)，参数量仍 1024，但打分张量仍为 \(B\times8\times9\times9\)，头数加倍使权重元素数加倍。

8. ★★★（约 12 分钟）实现一个去掉 \(W_O\) 的对照多头版本，在小任务上观察表达能力差异，并解释输出投影的作用。
   **详解**：去掉 \(W_O\) 后，各头输出直接拼接成 \(n\times d_{\text{model}}\)，下一层只能看到每个头独立的子空间，缺少跨头的线性混合；某些跨头关系（例如头 A 的输出与头 B 的输出需要相加/组合）只能靠后续 MLP 弥补。实验可固定数据、种子、参数量（把省下的 \(W_O\) 参数移到别处或比较同宽度），分别训练带/不带 \(W_O\) 的多头注意力，比较训练损失、验证准确率与收敛速度；结果依赖任务，不能预设必然差很多，但通常带 \(W_O\) 更稳定。解释时要区分“头数是并行子空间数”与“输出投影是跨头混合”，二者不是重复计算。

9. ★★★（约 12 分钟）用本章 Lab 的数值说明为什么不缩放会导致梯度消失，并指出这个结论的适用边界。
   **详解**：自匹配探针中未缩放打分标准差 25.44、缩放后 3.18；未缩放梯度范数 \(4.22\times10^{-14}\)、缩放后 \(1.08\times10^{-2}\)。原因是未缩放 logits 差异大，softmax 近似 one-hot，softmax 雅可比 \(A\odot(\cdot-\sum A\cdot)\) 被压到近 0，反向梯度随之消失；缩放让 logits 方差回到 1 量级，梯度可传。边界：这是“查询与键对齐”的合成构造，独立随机 Q/K 下未缩放还少了线性 \(1/\sqrt{d_h}\) 因子，梯度对比不一定同向；真实模型还受初始化、LayerNorm、残差与训练后的投影影响，不能把 12 个数量级外推为普遍规律。

10. ★★★（约 12 分钟）当序列长度 \(n\) 翻倍时，分析注意力计算量与 K/V 存储量各如何变化，说明这如何引出 5.1 的 KV cache 瓶颈。
    **详解**：打分 \(QK^\top\) 与加权 \(AV\) 的计算量主项约 \(4n^2d_{\text{model}}\)，\(n\to2n\) 时约变 4 倍；打分/权重张量元素数 \(Bhn^2\) 也变 4 倍（训练激活显存同步增长）。推理时 K/V cache 每层保存 K、V 各 \(B n d_{\text{model}}\) 个元素，\(n\to2n\) 只变 2 倍，但长上下文时它会超过参数显存，且每步解码要读取全部历史 KV，使带宽成为瓶颈；这就是 5.1 里 KV cache 容量与访存瓶颈的由来，也是 MQA/GQA/MLA 共享 K/V、FlashAttention 分块降低中间显存、稀疏注意力减少被看位置数的动机。

## 论文地图（v2.3）

必读｜Vaswani 等（2017）*Attention Is All You Need*（缩放点积与多头注意力）；Bahdanau、Cho & Bengio（2014）*Neural Machine Translation by Jointly Learning to Align and Translate*（加性注意力）；Luong、Pham & Manning（2015）*Effective Approaches to Attention-based Neural Machine Translation*（点积注意力与缩放前身）；Voita 等（2019）*Analyzing Multi-Head Self-Attention*（头角色分析）；Dao 等（2022）*FlashAttention*（分块与 online softmax，选读，见 3.3）。选读｜Shaw 等（2018）相对位置表示、Press 等（2022）ALiBi、MQA/GQA 与 MLA 论文。

### 前沿锚点（2 条，2026-12-25 核验）

1. **`lai2026msa2` · MiniMax Sparse Attention 2: Hardware-Efficient Long-Context Modeling at Frontier Scale**（arXiv:2612.07395，2026-12-04，B 级/预印本，状态：争议，阅读层级：`extension`）
   - 挑战“理论 FLOPs 省一半就会端到端加速”的直觉，支撑本章复杂度分析补上硬件效率与 softmax 开销；不改变 \(QK^\top\)/softmax 核心推导。

2. **`kubicek2026lsa` · Latent Sparse Attention: Towards Subquadratic Ultra-Long Context Attention**（arXiv:2610.42147，2026-10-30，B 级/预印本，状态：争议，阅读层级：`extension`）
   - 说明长上下文稀疏路线的索引器成本仍可能是二次的，提醒本章 \(O(n^2)\) 账本要区分 scorer 与主注意力；未改变稠密注意力基线。

### 状态与争议

稠密注意力的 \(O(n^2)\) 复杂度仍是教学基线；前沿争论在于稀疏注意力能否在真实硬件上兑现 FLOPs 收益，以及索引器/位置编码与稀疏召回是否耦合。两篇锚点均标为“争议”，不写进本章核心结论。

### 检索记录

- 检索日：2026-12-25；来源：arXiv API / 论文页摘要；关键词：sparse attention long-context、latent sparse attention、hardware-efficient attention；证据等级：B（预印本）。
- 本章锚点 bibkey：`lai2026msa2, kubicek2026lsa`。

## 章末验收

1. `python -m labs.v01.ch03_attention` 跑通，`outputs/v01/ch03.json` 中 7 项 assertions 全为 `passed: true`；能复述 2.443 秒与关键读数。
2. 能独立默写单头公式、缩放方差推导、softmax 雅可比与 \(G_Q/G_K/G_V/G_S\) 梯度，并用手算一行核对。
3. 能解释为何 `mask="causal"` 必须在 softmax 之前施加、如何保证每行至少保留一个有效位置，以及全屏蔽行为何 NaN。
4. 能给出多头复杂度 \(O(n^2d+nd^2)\) 的两项来源、参数 \(4d^2\) 与头数无关的原因，并说出它与 5.1 KV cache 的接口。
5. 能读懂单头/多头热图与三条边界说明，知道注意力权重不是因果解释、自匹配探针不能外推为任意初始化的规律。

## 衔接

用到：0.1 矩阵乘法与投影、0.2 softmax、0.3 链式法则、0.4 稳定 softmax、0.6 autograd 与反向传播。被引用：1.4（RoPE 作用于 Q/K）、1.5（block 内注意力子层）、1.6（MiniGPT 训练）、1.7（KV cache 与解码）、3.2（MQA/GQA/MLA/稀疏与线性注意力）、3.3（FlashAttention 的 tiling 与 online softmax）、5.1（KV cache 复用 K/V）、8.4（注意力权重与 induction heads 分析）。不用会怎样：无法读懂后续所有注意力变体与推理优化；会把“稀疏”“线性”“Flash”当成互不相干的技巧，而看不出它们都在改写本章的同一张复杂度账本。

> 跨章综合题：见附录 I（`docs/appendices/I_cross_chapter_problems.md`）卷 1 的两道综合题（I.1.1、I.1.2）。
