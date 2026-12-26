# 4.4 可验证奖励强化学习（RLVR）

> v2.3 修订正文（B27）｜B 类 required｜FAST｜建议学时 10h｜对应 `llmbook/posttrain/grpo.py`、`labs/v04/ch04_bandit.py`、`labs/v04/ch04_rlvr.py`

## 定位与先修

承接 4.2/4.3 的偏好与 KL 框架、1.7 的采样与 logprob、0.2 的期望与方差、附录 H.1（策略梯度定理与 GAE）。本章讨论的奖励不是学习型奖励模型，而是由规则、解析器或执行结果直接给出的可验证奖励（数学答案、测试通过、格式合法）。主线是 REINFORCE → RLOO/GRPO 的推导链，以及两个可复现 CPU Lab：bandit 上的序列级优势、可验证算术上的 token 级闭环。

理解 RLVR 的关键，是先把它和 4.2、4.3 的偏好优化区分开。RLHF/DPO 的奖励或偏好来自人类比较，学到的奖励模型只是人类偏好的代理，训练目标越高不一定代表回答越正确；RLVR 的奖励来自一个确定性的验证器：数学题可以代入答案核对，代码题可以运行单元测试，格式题可以用解析器检查。验证器不完美，也不覆盖所有能力，但在它覆盖的范围内，奖励与正确性之间的联系是明确的。于是问题从“如何学习奖励模型”变成了“如何用稀疏、可验证的 0/1 奖励做策略梯度优化”，以及“如何在高方差、组内全对/全错、验证器有噪声时保持训练稳定”。

本章的推导链是：从带 KL 的期望奖励目标出发，利用策略梯度定理得到 REINFORCE；用只依赖问题 \(x\) 的基线降低方差；用同一问题的多次采样构造 RLOO 与 GRPO 组内基线；再把序列级优势广播到 token，得到带重要性比与 clip 的 token 级代理目标。两个 Lab 分别验证两个层面：Lab A 在 8 臂 bandit 上比较四种基线的梯度二阶矩与奖励，回答“减均值是否真的降方差”；Lab B 在两位数加减上跑通从采样、验证、组内优势到 token 更新的完整闭环，回答“通过率是否真的上升、KL/熵/长度是否受控”。两个 Lab 都是 toy，不能外推为真实 LLM 的通用推理能力，但它们把公式中的每个量都落到了可检查的读数上。

读者在学本章前应能写出 \(\nabla_\theta\log\pi_\theta(a|s)\) 的含义，知道 log 概率、熵、KL 的基本性质，并理解 4.2 的 KL 正则与 4.3 的参考模型角色。如果这些前置不牢，后面很容易把 \(\pi_{\text{old}}\)、\(\pi_\theta\)、\(\pi_{\text{ref}}\) 混为一谈；本章第 6、7 小节会专门用一张角色对照表把三者分开。

## 学习目标

1. 从期望奖励目标推出 REINFORCE 梯度，解释 baseline 为何无偏且能降方差。
2. 写出 RLOO 与 GRPO 的组内基线和标准化优势，说明 \(G=1\) 或组内全对/全错时为何失效。
3. 实现 token 级重要性采样、clip 与 KL 估计器，分清 \(\pi_\theta\)、\(\pi_{\text{old}}\) 与 \(\pi_{\text{ref}}\) 三个角色。
4. 在 bandit 与可验证算术任务上跑通闭环，用通过率、KL、熵、长度四类指标判断算法是否真起作用。
5. 能指出 toy 实验的外推边界，并识别格式分与正确性奖励混用带来的 reward hacking 风险。

## 知识点清单

- 必修：可验证奖励、规则验证器、REINFORCE、baseline 降方差、RLOO、GRPO、组采样、token 级优势、重要性比、clip、KL 估计器、熵坍缩、长度偏置、pass@k。
- 选读：critic 取舍、组内标准化稳定性、工具环境信用分配、RLVR 数据课程、噪声验证器下的相变。

**可验证奖励（verifiable reward）**：由规则、解析器、执行器或单元测试直接判定的奖励，典型取值是正确 1、错误 0，也可以带格式合法性等辅助分。它的优点是客观、可复现、不易被语言模型“讨好”，缺点覆盖范围有限，且解析器自身可能有 bug、题目可能歧义、验证器可能被表面格式欺骗。可验证不等于绝对正确，本章要求把验证器口径当作实验设计的一部分。

**规则验证器**：把模型输出解析成可检查对象的函数。例如数学题提取最后一个数字并与参考答案比对，代码题在沙箱运行测试，格式题检查是否含指定标签。验证器要定义清楚失败类型：解析失败、答案格式合法但错误、答案正确但格式不合法、验证器异常。把解析失败直接计 0 是常见做法，但应单独记录 `parse_fail`，否则无法区分“不会做”和“格式没学会”。

**REINFORCE**：用 \(\mathbb E[(R-b)\nabla_\theta\log\pi_\theta(y|x)]\) 估计策略梯度。它不需要值函数网络，只需要可采样的策略与可计算的 log 概率；代价是方差大，尤其在长序列、稀疏奖励和巨大词表下。理解 REINFORCE 的关键是 score function 恒等式 \(\mathbb E[\nabla_\theta\log\pi_\theta]=0\)，它是 baseline 无偏性的基础。

**baseline 降方差**：从奖励中减去一个不依赖当前采样动作、只依赖条件的基线 \(b(x)\)。它不改变梯度期望，但可以显著降低方差。若基线依赖当前动作 \(y\)，则 \(\mathbb E[b(y)\nabla\log\pi]\) 一般不为 0，会引入偏差；RLOO 的留一法之所以合法，是因为对第 \(i\) 条样本，基线只依赖其他样本，在固定其他样本后仍是与 \(y_i\) 无关的常数。

**RLOO 与 GRPO**：RLOO 用同一问题其余 \(G-1\) 条样本的平均奖励作为第 \(i\) 条的基线；GRPO 直接用组内均值做基线，并常把优势除以组内标准差。两者都不训练 critic，靠多次采样获得相对比较。GRPO 的标准化要谨慎：减均值降低方差，除以小标准差会放大优势，可能反而提高梯度二阶矩；\(G=1\) 或组内全对/全错时优势为 0，没有学习信号。

**token 级优势与重要性比**：给定序列优势 \(A_i\)，把它广播到该回答的每个 token。若数据由旧策略 \(\pi_{\text{old}}\) 采样，当前策略为 \(\pi_\theta\)，逐 token 比率 \(\nho_t=\pi_\theta(y_t|s_t)/\pi_{\text{old}}(y_t|s_t)\) 校正分布差。on-policy 时 \(\nho_t\approx1\)；离策略复用旧数据时必须校正，clip 只是限制更新幅度，不是重要性采样的替代品。

**KL 估计器**：监控当前策略与参考策略的距离，常用逐 token \(\log(\pi_\theta/\pi_{\text{ref}})\) 的样本平均；它是 KL 的一个无偏估计（在样本来自 \(\pi_\theta\) 时），但单样本方差大。二次形式只是局部近似，log 比很大时有偏。必须把 KL 与相对 \(\pi_{\text{old}}\) 的比率分开：前者约束不要远离参考模型，后者校正离策略数据分布。

**熵坍缩、长度偏置与 pass@k**：策略熵持续下降到接近 0，表示输出趋于确定，可能过早收敛到单一模式；长度持续上升表示策略利用长度相关奖励或验证器漏洞；pass@1 是单次采样通过率，pass@k 是 \(k\) 次采样至少一次通过的估计，二者不能混报。判断训练是否真起作用，要同时看通过率、KL、熵、长度、解析失败率与留出集，而不是只看训练奖励。

## 核心公式与推导

### 1. 优化目标

对问题 \(x\sim\mathcal D\)，策略 \(\pi_\theta\) 采样回答 \(y\)，验证器给出 \(R(x,y)\in\{0,1\}\)（或带格式分的辅助信号）。目标为

\[
J(\theta)=\mathbb E_{x\sim\mathcal D,\,y\sim\pi_\theta(\cdot\mid x)}
\left[R(x,y)-\beta\,\mathrm{KL}\big(\pi_\theta(\cdot\mid x)\,\|\,\pi_{\text{ref}}(\cdot\mid x)\big)\right].
\]

假设奖励可由规则或执行结果判定，不需要学习 RM；KL 相对冻结的参考模型 \(\pi_{\text{ref}}\)，不是相对采样时的旧策略 \(\pi_{\text{old}}\)。

### 2. REINFORCE 梯度

由策略梯度定理（H.1）：

\[
\nabla_\theta J(\theta)
=\mathbb E\left[\big(R(x,y)-b(x)\big)\nabla_\theta\log\pi_\theta(y\mid x)\right],
\]

其中 \(\log\pi_\theta(y\mid x)=\sum_t\log\pi_\theta(y_t\mid x,y_{<t})\) 是整条序列的 log 概率之和。单条轨迹估计 \(g=R\nabla_\theta\log\pi_\theta\) 无偏，但方差随奖励波动、序列长度和动作空间增大。实现时不能只对最后一个 token 求梯度。

### 3. Baseline 降方差

对只依赖问题 \(x\) 的基线 \(b(x)\)：

\[
\mathbb E_{y\sim\pi_\theta}\left[b(x)\nabla_\theta\log\pi_\theta(y\mid x)\right]
=b(x)\nabla_\theta\sum_y\pi_\theta(y\mid x)=0.
\]

因此 \(R-b(x)\) 不改变梯度期望，但能吸收问题难度带来的共同波动。若基线依赖被采样动作 \(y\)，上式不再成立，会引入偏差。bandit 中常用问题相关的常数基线；序列任务中可用同问题多次采样的统计量。

### 4. RLOO 留一法基线

对同一问题采样 \(G\) 条回答 \(y_1,\dots,y_G\)，奖励 \(R_i\)。RLOO 的基线是其余 \(G-1\) 条的平均：

\[
b_i=\frac{1}{G-1}\sum_{j\ne i}R_j,\qquad
A_i^{\mathrm{RLOO}}=R_i-b_i=\frac{G}{G-1}\left(R_i-\bar R\right).
\]

留一法避免第 \(i\) 条自己进入基线，\(G=1\) 时无定义。它仍是无偏的，但每条样本的基线随自身被排除而变化，梯度二阶矩通常低于无基线。

### 5. GRPO 组内相对优势

GRPO 不训练独立 critic，而是对同一问题采样 \(G\) 条回答，用组内统计量作为基线。最常用的标准化形式为

\[
A_i^{\mathrm{GRPO}}
=\frac{R_i-\operatorname{mean}(R_{1:G})}
{\operatorname{std}(R_{1:G})+\varepsilon},
\qquad
\operatorname{std}\ \text{使用总体标准差（unbiased=False）}.
\]

序列优势 \(A_i\) 广播到该回答的每个 token（或按 token logprob 加权）。两个边界：\(G=1\) 时标准差为 0、优势为 0；组内全对或全错时 \(R_i-\bar R=0\)，信号消失。标准化会改变优势尺度：在 4 臂 bandit 中，`grpo_std` 的奖励均值更高，但其梯度二阶矩反而可能高于无基线，因为除以小标准差把优势放大了。这是本章 Lab 要显式讨论的教学点：**降方差的是“减均值”，不是“除以标准差”**。

### 6. Token 级重要性采样与 clip

数据由旧策略 \(\pi_{\text{old}}\) 采样，更新后的策略为 \(\pi_\theta\)，逐 token 定义

\[
\rho_t=\frac{\pi_\theta(y_t\mid x,y_{<t})}{\pi_{\text{old}}(y_t\mid x,y_{<t})},\qquad
L^{\mathrm{CLIP}}
=-\mathbb E\left[\sum_t\min\left(\rho_t\hat A_t,\ 
\operatorname{clip}(\rho_t,1-\varepsilon,1+\varepsilon)\hat A_t\right)\right].
\]

本章 `grpo_loss` 返回带 mask 平均的负代理目标；`grpo_token_loss` 在此基础上加入 \(\beta\cdot\mathrm{KL}\)。实现注意：on-policy 时 \(\rho_t\approx1\)；off-policy 复用旧数据必须校正（接 4.6），不能把“有 clip”当作“无需校正”；clip 过松失去约束，过紧抑制学习。

### 7. KL 项估计

标准（无偏）估计器按 \(\pi_\theta\) 采样的 token 求平均：

\[
\widehat{\mathrm{KL}}_t=\log\frac{\pi_\theta(y_t\mid\cdot)}{\pi_{\text{ref}}(y_t\mid\cdot)},\qquad
\widehat{\mathrm{KL}}=\frac{1}{T}\sum_t\widehat{\mathrm{KL}}_t.
\]

二次形式 \(\frac12(\log\pi_\theta-\log\pi_{\text{ref}})^2\) 只有在 log 比很小时才是 KL 的局部近似，一般有偏，只能作快速诊断。实现中 `kl_penalty` 返回逐 token 的 \(\log\pi_\theta-\log\pi_{\text{ref}}\)，由调用方按 mask 求均值；不要把它与相对 \(\pi_{\text{old}}\) 的对数比混淆。监控时同时看 KL、策略熵、平均长度和解析失败率：熵持续下降到接近 0 是坍缩信号，长度持续上升是长度偏置信号。

### 8. Score function 恒等式与 REINFORCE 的无偏性

对任意不依赖动作 \(y\) 的可微函数 \(b(x)\)，有

\[
\mathbb E_{y\sim\pi_\theta(\cdot|x)}\left[b(x)\nabla_\theta\log\pi_\theta(y|x)\right]
=b(x)\sum_y\pi_\theta(y|x)\frac{\nabla_\theta\pi_\theta(y|x)}{\pi_\theta(y|x)}
=b(x)\nabla_\theta\sum_y\pi_\theta(y|x)=b(x)\nabla_\theta1=0.
\]

这就是 score function 恒等式。由此可以证明 baseline 不引入偏差：对任意只依赖 \(x\) 的 \(b(x)\)，

\[
\mathbb E\left[(R-b(x))\nabla_\theta\log\pi_\theta(y|x)\right]
=\mathbb E\left[R\nabla_\theta\log\pi_\theta(y|x)\right]-b(x)\mathbb E\left[\nabla_\theta\log\pi_\theta(y|x)\right]
=\nabla_\theta J(\theta).
\]

无偏性成立的前提是求和/积分与求导可交换、策略对动作的支撑固定（动作被采样的概率为正）。如果某动作概率被截断为 0 或策略使用 top-k 硬截断，恒等式可能不成立。还要注意，这里的 \(b(x)\) 可以是任何只依赖问题的函数，包括一个可学习的价值网络 \(V_\psi(x)\)；只要它不同时依赖当前采样动作 \(y\)，就不会破坏无偏性。当使用 \(V_\psi(x)\) 时，我们通常用回归损失训练它拟合 \(\mathbb E[R|x]\)，但即使它不完美，baseline 仍无偏，只会影响方差。

为什么 baseline 能降方差？对固定 \(x\)，设 \(g=R\nabla_\theta\log\pi_\theta\)。用全期望公式与 score 恒等式可得 \(\mathbb E[g]=\nabla_\theta J\)。目标是用 \(g_b=(R-b(x))\nabla_\theta\log\pi_\theta\) 估计它。计算二阶矩：

\[
\mathbb E\|g_b\|^2=\mathbb E\|R\nabla_\theta\log\pi\|^2-2b\,\mathbb E[R\|\nabla_\theta\log\pi\|^2]+b^2\mathbb E\|\nabla_\theta\log\pi\|^2.
\]

对 \(b\) 求导并令其为 0，最优基线是

\[
b^*(x)=\frac{\mathbb E[R\|\nabla_\theta\log\pi\|^2\mid x]}{\mathbb E[\|\nabla_\theta\log\pi\|^2\mid x]},
\]

它近似于奖励的期望值，但不是简单的平均奖励，因为不同动作的梯度范数不同。实践中用常数基线或组内均值作为近似，已经能显著降低方差。Lab A 中 `grpo_mean` 与 `rloo` 的二阶矩都低于 `none`，直接验证了“减均值”这一项的作用。注意这是二阶矩的比较，不是偏差比较；无偏性要求基线不依赖当前动作，RLOO 通过留一法满足这一点。

### 9. RLOO 的无偏性与留一法

对同一问题采样 \(G\) 条回答 \(y_1,\dots,y_G\)。对第 \(i\) 条，定义

\[
b_i=\frac{1}{G-1}\sum_{j\ne i}R_j,\qquad A_i=R_i-b_i.
\]

在本章 Lab 中，这些样本由同一个旧策略采样，然后用于估计梯度。给定除第 \(i\) 条外的其他样本，\(b_i\) 是常数；因此对第 \(i\) 条的期望，\(b_i\nabla\log\pi_\theta(y_i|x)\) 的均值为 0（前提是 \(y_i\) 来自当前策略或已用重要性比校正）。所以 \(A_i\) 的期望梯度等于 \(R_i\nabla\log\pi\) 的期望梯度，无偏。代数上，

\[
R_i-b_i=R_i-\frac{1}{G-1}\sum_{j\ne i}R_j=\frac{G}{G-1}\left(R_i-\bar R\right),
\]

其中 \(\bar R=\frac{1}{G}\sum_jR_j\)。因此 RLOO 等价于组内中心化后再乘 \(\frac{G}{G-1}\)。\(G=1\) 时分母 \(G-1=0\)，留一法没有定义；实现必须对 \(G=1\) 单独处理，否则会出现除零或 NaN。\(G=2\) 时 \(b_1=R_2\)、\(b_2=R_1\)，优势退化为 \(R_1-R_2\) 与 \(R_2-R_1\)，虽然可以用，但方差很大。

### 10. GRPO 标准化的尺度效应

GRPO 的未标准化形式与组内均值基线基本相同：\(A_i=R_i-\bar R\)。标准化形式再除以组内标准差：

\[
A_i^{\mathrm{std}}=\frac{R_i-\bar R}{\sigma_R+\varepsilon}.
\]

在 Lab A 的 4 臂 bandit 中，`grpo_mean` 的奖励均值 0.639、梯度二阶矩 0.01644；`grpo_std` 的奖励均值 0.862、梯度二阶矩 0.16162。为什么标准化后二阶矩反而比无基线 `none` 的 0.08894 还高？原因是：当组内奖励差异很小或样本很少时，\(\sigma_R\) 很小，除以它会放大优势；即使奖励排序相同，梯度幅度被放大数倍，二阶矩自然上升。标准化不改变优势的符号与相对排序，但改变尺度，让不同问题/不同 batch 的梯度尺度更一致；这是一种方差—稳定性的权衡，不是“标准化一定降方差”。如果组内全对或全错，\(R_i-\bar R=0\)，优势为 0；若再加 \(\varepsilon\) 也只是 0。此时没有学习信号，训练应跳过或增加采样，而不是强行标准化。

### 11. Token 级重要性采样、clip 与 KL 的角色

考虑一个回答 \(y=(y_1,\dots,y_T)\)，旧策略 \(\pi_{\text{old}}\) 采样，当前策略 \(\pi_\theta\) 更新。序列重要性比可写成逐 token 比的乘积：

\[
\frac{\pi_\theta(y|x)}{\pi_{\text{old}}(y|x)}=\prod_{t=1}^T\frac{\pi_\theta(y_t|x,y_{<t})}{\pi_{\text{old}}(y_t|x,y_{<t})}=\prod_t\rho_t.
\]

直接使用序列级乘积作为重要性权重会因连乘而方差爆炸；PPO/GRPO 类方法用逐 token 比率 \(\rho_t\) 与 token 级代理目标，并把优势广播到每个 token。`grpo_loss` 的 clip 形式为

\[
L_{\text{CLIP}}=-\mathbb E\left[\sum_t\min\left(\rho_t\hat A,\ \operatorname{clip}(\rho_t,1-\varepsilon,1+\varepsilon)\hat A\right)\right],
\]

其中 \(\hat A\) 是该回答的序列优势（可广播到每个 token）。对负优势，clip 的作用区间与正优势不同：\(\rho>1+\varepsilon\) 时负优势的未裁剪项更负，min 会选未裁剪项，继续推动 \(\rho\) 降低；\(\rho<1-\varepsilon\) 时裁剪项固定，梯度为 0，阻止继续压低概率。这一细节在 4.2 已推导，本章实现时不要把它简化为“统一截断”。

三个策略角色必须分清：\(\pi_{\text{ref}}\) 是冻结的参考模型，用于 KL 正则，约束新策略不要偏离初始行为；\(\pi_{\text{old}}\) 是采样数据的旧策略，用于重要性比校正离策略；\(\pi_\theta\) 是当前要更新的策略。on-policy 训练中 \(\pi_{\text{old}}\) 与 \(\pi_\theta\) 接近但不完全相同，KL 则相对固定的 \(\pi_{\text{ref}}\) 计算。把 KL 写成相对 \(\pi_{\text{old}}\) 会失去对参考模型的约束；把重要性比写成相对 \(\pi_{\text{ref}}\) 会校正错误的数据分布。

### 12. KL 估计器与熵监控

设样本 \(y_t\sim\pi_\theta(\cdot|s_t)\)。KL 的定义为

\[
\mathrm{KL}(\pi_\theta\|\pi_{\text{ref}})=\mathbb E_{y_t\sim\pi_\theta}\left[\log\frac{\pi_\theta(y_t|s_t)}{\pi_{\text{ref}}(y_t|s_t)}\right].
\]

用单样本 \(\log\pi_\theta(y_t|s_t)-\log\pi_{\text{ref}}(y_t|s_t)\) 估计是无偏的，但方差大；实现中 `kl_penalty` 返回逐 token 的对数差，再按 mask 求平均。二次形式 \(\frac12(\log\pi_\theta-\log\pi_{\text{ref}})^2\) 只有在 log 比接近 0 时近似 KL，不能当作无偏估计。策略熵 \(H(\pi)=-\sum_a\pi(a)\log\pi(a)\) 衡量输出多样性；如果熵持续下降接近 0，策略可能已坍缩到单一答案，即使奖励不低也要警惕。KL 与熵应一起看：KL 大说明偏离参考模型远，熵低说明输出集中；两者都低可能只是策略确定但不一定正确，需要结合留出通过率。

### 13. pass@k 的定义与阶梯

给定一个题目，单次采样通过的概率为 \(p\)；如果每次采样独立，\(k\) 次至少一次通过的概率为 \(1-(1-p)^k\)。但语言模型多次采样并不独立，且不同题目难度不同，因此实践中用无偏估计器或重采样统计，并明确口径。本章 Lab B 报告 `sampled_pass_rate` 与 `argmax` 通过率：前者是采样一次的平均正确率，后者是取概率最高答案的正确率。pass@1 是单次采样口径，不能与 argmax 准确率混报；pass@k 也不能和训练损失直接比较。

**RLVR 与偏好优化、可验证性边界**：把 RLVR 与 4.2/4.3 并排，可以看到奖励来源、优化方式和数据覆盖的三角关系。RLHF 用人类比较训练 RM，优点是能覆盖难以程序化验证的开放任务（有用性、语气、安全性），缺点是 RM 可能被策略欺骗、需要在线采样与大量人工；DPO 把 RM 消掉、离线训练，成本低但无法利用新采样反馈；RLVR 用规则验证器替代人类/RM，奖励清晰、可复现，适合数学、代码、格式与工具调用结果可检查的任务，但它只覆盖“能被验证器判定的部分”，对开放式写作、复杂事实一致性、多步推理中的过程正确性仍无能为力。更重要的是，验证器本身也可能有偏：题目歧义、解析器只认一种格式、单元测试覆盖不足、答案泄漏，都会把噪声注入奖励。2026 年锚点 `rad2026rlver` 讨论的正是噪声验证器下学习与崩溃的相变：当验证器对错误答案的假阳性率过高时，策略学到的可能是“骗过验证器”而不是“真正解题”。因此本章 Lab B 特意把解析失败率与格式分单列：如果只看通过率上升而不看解析失败与格式分，就可能把格式投机误判为能力提升。

从工程决策看，选择 RLVR 的前提是“任务有可靠验证器”且“验证器覆盖的错误模式与目标一致”。如果任务没有可靠规则，强行写一个规则验证器会引入比学习型 RM 更硬的偏差；如果验证器只能判定最终答案而不能判定过程，策略可能学会凑答案、猜格式或利用测试漏洞。对真实系统通常需要组合：可验证任务用 RLVR，开放任务用人类偏好或独立 judge，最终评测用未参与训练的第三方评测集。本章的两个 Lab 只建立机制直觉：bandit 看基线，算术看闭环；它们不构成对真实任务验证器设计的完整指南。

## Lab 规格

本章两个 Lab 均只依赖 CPU：numpy、torch(CPU)、matplotlib；单 Lab 预算 ≤10 分钟。**B1.0 收口**：v2.3 规划的两位数加减已在 B1.0 恢复为正式 Lab B（B0 的模 4 缩微已移除）；它仍只用于验证训练闭环、监控字段和断言逻辑，不外推到真实 LLM 的通用推理能力。

### Lab A：Bandit 序列级优势

- **入口**：`python -m labs.v04.ch04_bandit`（实测约 0.44 秒）。
- **环境**：\(K=8\) 臂 bandit，隐藏均值 `mu = linspace(0.1, 0.9, 8)`；每次从 softmax 策略采样 \(G\) 个臂，奖励 \(R=\operatorname{clip}(\mu_a+\mathcal N(0,0.15^2),0,1)\)。
- **配置**：`G ∈ {2,4,8}`，基线类型 `none / rloo / grpo_mean / grpo_std`，200 步，`lr=0.15`，每格 2 个种子（42、43）。
- **模块**：`labs/v04/ch04_bandit.py` 中的 `advantages(rewards, kind)`、`run_once(...)`；共享库 `llmbook/posttrain/grpo.py` 中的 `grpo_advantages`、`grpo_loss`、`grpo_token_loss`、`kl_penalty`、`categorical_entropy`。
- **输出**：`outputs/v04/ch04_bandit.json`（含 `config/metrics/assertions/runtime_sec`；顶层主结果为 `G=4, baseline_type=grpo_std, seed=42`，另含 `aggregate` 与 `runs`），图 `plots/v04_ch04_bandit_reward.svg`。
- **实测结果**（2026-12-25，种子 42/43 平均）：
  - \(G=4\) 梯度二阶矩：`none=0.08894`、`rloo=0.02805`、`grpo_mean=0.01644`、`grpo_std=0.16162`；
  - \(G=4\) 奖励均值：`none=0.69696`、`rloo=0.68570`、`grpo_mean=0.63903`、`grpo_std=0.86173`；
  - `grpo_mean` 的二阶矩随 \(G\) 增大下降：\(G=2\) 为 `0.01821`，\(G=8\) 为 `0.01282`。
- **断言**：`G4_mean_baseline_reduces_grad_second_moment`、`G4_rloo_reduces_grad_second_moment`、`G8_grad_second_moment_lt_G2`、`G4_baseline_improves_reward_mean` 全部通过。
- **判读**：降方差看“减均值”（`grpo_mean`、`rloo` 均低于 `none`）；标准化 `grpo_std` 把优势放大，二阶矩高于 `none`，但收敛到的奖励均值更高；不能把“二阶矩更低”当成唯一好坏标准。若回报上升只伴随熵崩溃到单臂、种子间不稳，记为未起作用。

### Lab B：两位数加减的 token 级闭环

- **入口**：`python -m labs.v04.ch04_rlvr`（实测约 24.2 秒）。
- **任务**：固定范围合成题 900 道（800 训练 / 100 留出，固定 seed=42）：加法 \(a,b\in[10,49]\) 且 \(a+b\le 99\)；减法 \(a\in[10,59]\)、\(b\in[10,a]\)（结果非负）；加减各半。回答为 2 个数字 token（十位、个位），结果 00..99 前导零补齐；验证器解析两位数答案，正确=1、错误=0，格式分单列，解析失败计 0 并记 `parse_fail`。
- **模型**：`TwoDigitArithmeticPolicy`：42 维独热特征（a 十位/个位、运算符、b 十位/个位）+ 单隐层 64（tanh）+ 十位头（10 类）+ 条件个位头（10 类）；参考模型 \(\pi_{\text{ref}}\) 是初始策略冻结副本。
- **配置**：\(B=16\)，\(G=16\)，6000 步，Adam `lr=0.005`，`clip_eps=0.2`，`beta=0.05`；优势按序列奖励组内标准化后广播到两个答案 token。
- **模块**：`labs/v04/ch04_rlvr.py` 的 `TwoDigitArithmeticPolicy`、`parse_answer`、`verify_arithmetic`、`make_problem_bank`、`main`；`llmbook/posttrain/grpo.py` 的 `grpo_advantages`、`grpo_token_loss`、`categorical_entropy`。
- **输出**：`outputs/v04/ch04_rlvr.json`（`pass_rate`、`pass_rate_initial`、`sampled_pass_rate`、`train_pass_rate`、`kl`、`entropy`、`length_mean`、`parse_fail_rate`、`format_score_mean`、`G`、`beta`、`history`，另含 `parser_check`）与 `plots/v04_ch04_rlvr_monitor.svg`。
- **实测结果**（2026-12-25）：
  - 留出 argmax 通过率：`0.000 → 0.110`（100 题中 11 题）；训练 argmax 通过率：`0.00625 → 0.3113`；留出单次采样 `sampled_pass_rate=0.110`；
  - 最终 `kl=2.2101`，`entropy=0.08284`，`length_mean=2.0`，`parse_fail_rate=0.0`，`format_score_mean=1.0`；
  - 解析器/验证器口径与张量准确率之差 `1.79e-9`；7/7 条断言通过：留出提升、训练提升、解析失败 0、格式分 1、长度 2、`|kl|<3`、验证器一致。
- **判读**：留出题相对初始策略方向性上升，且训练/留出均提升、KL 有限、长度与解析失败受控，说明闭环确实在优化可验证奖励；但留出绝对通过率仅 11%，仍是 toy 规模，不能外推为通用算术或真实 LLM 推理能力。长度固定为 2，因此本 Lab 不展示长度偏置；长度偏置需在 4.6 的可变长度回答中观察。若留出停滞而仅训练上升，应判为过拟合，不能宣称泛化。

### 两个 Lab 的联合判读与边界

把 Lab A 与 Lab B 放在一起看，可以得到三条相互独立的证据。第一，Lab A 证明“减均值基线降低梯度二阶矩”这一数学结论在具体数值上成立：在 \(G=4\) 的 4 臂 bandit 中，`none=0.08894`、`rloo=0.02805`、`grpo_mean=0.01644`，而 `grpo_std=0.16162`。后者的二阶矩比无基线还高，说明标准化不是方差缩减工具，而是把优势归一化到稳定尺度；教学中常把“GRPO 标准化”与“降方差”混为一谈，这个读数就是反例。`grpo_mean` 的二阶矩随 \(G\) 从 2 的 0.01821 降到 8 的 0.01282，也说明组内样本越多，均值基线估计越稳、方差越小。第二，Lab A 的奖励均值显示 `grpo_std=0.86173` 高于 `none=0.69696`、`rloo=0.68570`、`grpo_mean=0.63903`。为什么标准化组奖励更高？在这个 bandit 中，标准差归一化放大了不同臂之间的相对差异，使 softmax 策略更快集中到高奖励臂；但这也增加了梯度二阶矩与早期不稳定风险。不能仅以奖励均值断言算法更好，还要看种子间方差、熵坍缩、是否利用表面特征。第三，Lab B 证明闭环能“真的学习”：留出 argmax 通过率 0.000→0.110，训练 0.00625→0.3113，KL=2.2101 有限，熵=0.08284，长度固定为 2，解析失败 0.0，格式分 1.0，验证器与张量准确率差 1.79e-9。它说明在干净验证器、固定长度、小模型、简单任务的条件下，REINFORCE/GRPO 风格的 token 级更新可以提升可验证正确性。但它没有证明真实 LLM 的通用推理能力：模型只有 42 维输入特征和两个输出 token，回答空间是 100 个两位数，任务分布固定且没有自然语言；把 11% 留出通过率外推为“大模型数学能力”是不成立的。

**若要把 toy 结论迁移到真实任务，至少需要回答四个问题。** 其一，验证器是否覆盖真实错误？Lab B 的验证器只是整数比较，无歧义；真实数学题可能有多种等价写法、单位、舍入与证明步骤，解析器误判会直接变成噪声奖励。其二，奖励是否稀疏？两位数加减的随机正确率约 1%，Group 采样中容易出现全错组，优势为 0；真实任务若更难，需要通过课程、提示、部分分或更密集的可验证中间步骤缓解，但这会引入新的奖励设计偏差。其三，长度是否可变？Lab B 固定输出两位 token，无法观察长度偏置；真实任务中回答长度受策略控制，若奖励与长度相关，策略会倾向冗长或截断。其四，模型是否有记忆？Lab B 训练 800 题、留出 100 题，题面特征随机；真实 benchmark 可能泄漏到预训练语料，导致通过率虚高。只有逐项检查这些问题，才能判断一个 RLVR 结果是否可信。

**监控指标的读法。** `pass_rate` 是留出 argmax 通过率，反映当前策略在留出题上的最高概率答案是否正确；`sampled_pass_rate` 是采样一次的正确率，反映策略分布；两者差距大说明概率质量分散或 argmax 与采样不一致。`train_pass_rate` 上升而 `pass_rate` 停滞是过拟合信号；`kl` 快速上升说明偏离参考模型，需检查学习率与 \(\beta\)；`entropy` 快速下降到接近 0 说明输出分布坍缩，需要提高温度、加熵正则或检查奖励是否把概率推到极端；`parse_fail_rate` 上升说明格式在退化，即使奖励模型给格式分也不能忽视；`length_mean` 变化说明长度策略在改变。把这些指标与 `history` 曲线一起看，才能判断一个训练运行是“真的学会”还是“找到奖励漏洞”。



<!-- auto-figures:start -->
### 本章图表

![图 4.4-1 老虎机奖励与 REINFORCE 基线](../../plots/v04_ch04_bandit_reward.svg)

*图 4.4-1　老虎机奖励与 REINFORCE 基线。数据来源：本章 Lab 生成的 `plots/v04_ch04_bandit_reward.svg`。读法：横轴为 step，纵轴为滑动平均奖励；比较不同 bandit/REINFORCE 基线的学习速度。*

![图 4.4-2 RLVR 训练监控：通过率、KL 与熵](../../plots/v04_ch04_rlvr_monitor.svg)

*图 4.4-2　RLVR 训练监控：通过率、KL 与熵。数据来源：本章 Lab 生成的 `plots/v04_ch04_rlvr_monitor.svg`。读法：横轴为 step，纵轴为两位数算术 exact match 准确率；结合 KL/熵监控看 RLVR 是否真起作用。*

<!-- auto-figures:end -->

## 常见误区

1. baseline 使用依赖动作的 \(b(y)\)，把有偏估计当成降方差。
2. 把 GRPO 说成“去掉 critic 的 PPO”，忽略组内基线和标准化；把 `grpo_std` 的低/高梯度二阶矩简单当作算法优劣。
3. 把 KL 估计里的 \(\pi_{\text{ref}}\) 写成 \(\pi_{\text{old}}\)；把二次近似当作标准 KL。
4. 混淆 pass@1 与 pass@k，或把 `sampled_pass_rate` 与 argmax 准确率混报。
5. \(G\) 过小仍做组内标准化；组内全对/全错时仍期待非零优势。
6. 把 toy 算术通过率外推为真实 LLM 的通用推理能力，或把格式分计入主奖励。

**误区展开**：第一条的根源是把 baseline 当成“任意减去一个数都能降方差”。数学上无偏性的关键是 score function 恒等式中 \(\mathbb E[\nabla_\theta\log\pi]=0\)；一旦基线依赖动作 \(y\)，这个期望不再为 0，减去的项会系统性地改变梯度方向。工程上常见错误是用当前样本的奖励减去当前样本的预测值（例如用同一个样本拟合的方差），这会把正优势压小甚至翻号。正确做法是用问题级常数、组内其他样本均值、或冻结的价值网络。第二条则混淆了 GRPO 的两个操作：减均值是降方差的中心化，除标准差是尺度标准化；后者不保证降低二阶矩，组内方差小时反而放大梯度。Lab A 的四个基线正是为了把这层区别量化。第三条的 KL 与重要性比有不同参照系：KL 约束策略相对冻结参考模型的距离，重要性比校正旧采样策略与当前策略的分布差；把两者写成同一个符号会让训练目标与数据校正同时失效。第四条关于 pass@k：\(1-(1-p)^k\) 只在每次采样独立同分布时成立，语言模型采样受温度、前缀与题目难度影响，不能直接套公式；报告时要写清 r 次采样、k 取值与估计器。第五条要记住组内全对/全错时 \(R_i-\bar R=0\)，标准化后仍是 0；这时不是算法失败，而是题目难度不适配，应该调整采样温度、换课程题目或引入部分分。第六条是外推风险：Lab B 的输入是 42 维独热特征、输出是两个数字 token，和真实语言模型的自然语言推理、长链思维、工具调用有本质差异；把 toy 算术通过率写成“模型学会了数学”是不严谨的。正确的表述是：Lab B 验证了 token 级策略更新、验证器解析与组内优势的闭环在 toy 任务上可以工作，并暴露了 KL、熵、解析率等监控项的必要性；真实能力需要真实模型、真实数据与独立评测。

**如何把误区转化为检查清单**：写实验报告时逐项自问——基线是否只依赖问题/组内其他样本？是否报告了 \(G\) 与组内全对/全错比例？\(\pi_\theta,\pi_{\text{old}},\pi_{\text{ref}}\) 是否分开？KL 用的是哪种估计器、是否有二次近似误用？pass@1、argmax、sampled 是否清楚标注？格式分是否计入主奖励、是否单独消融？留出集是否与训练题来源隔离、是否固定？只有这些都能回答，才可以把一个 RLVR 实验称为“可复核”。


## 习题

1. ★（约 3 分钟）写出 REINFORCE 单样本梯度式，并说明为何无偏。答案要点：策略梯度定理；\(\mathbb E[\nabla_\theta\log\pi_\theta]=0\)。
2. ★（约 3 分钟）解释 baseline 为什么只能依赖状态/问题，不能依赖动作。答案要点：否则 \(\mathbb E[\nabla\log\pi\cdot b(y)]\ne0\)，有偏。
3. ★★（约 6 分钟）写出 RLOO 留一基线与 GRPO 标准化优势，说明 \(G=1\) 失效原因。答案要点：留一法无可留；组内标准差为 0，优势趋零。
4. ★★（约 6 分钟）解释序列优势如何广播到 token 步，写出 token 级重要性比 \(\rho_t\)。答案要点：\(A_i\) 广播；\(\rho_t\) 逐 token 求比。
5. ★★★（约 12 分钟）推导“减不依赖 \(y\) 的基线不改梯度期望”，并结合 Lab A 解释为何 `grpo_std` 的二阶矩反而更高。答案要点：协方差分解；除标准差放大优势，减均值才降二阶矩。
6. ★★★（约 12 分钟）在 Lab B 基础上分离格式分与正确性奖励，观察先套格式还是先提正确率。答案要点：两阶段曲线记录，接 4.6 的 reward hacking 讨论。

### 习题详解

**解答 1（REINFORCE 单样本梯度）**：目标 \(J(\theta)=\mathbb E_{y\sim\pi_\theta}[R(y)]\)。对期望求导，利用 score function 恒等式 \(\nabla_\theta\pi_\theta=\pi_\theta\nabla_\theta\log\pi_\theta\)，得到 \(\nabla_\theta J=\mathbb E[R(y)\nabla_\theta\log\pi_\theta(y)]\)。当从 \(\pi_\theta\) 采样一条 \(y\) 时，\(R(y)\nabla_\theta\log\pi_\theta(y)\) 是梯度的无偏估计，因为样本分布正好是期望中的分布。这里 \(\log\pi_\theta(y)\) 是整条序列所有 token log 概率之和，不是最后一个 token 的 log 概率。无偏性依赖“样本来自当前策略”与“动作支撑固定”；若样本来自旧策略，必须用重要性比校正。

**解答 2（baseline 为什么不能依赖动作）**：若基线为 \(b(y)\)，则 \(\mathbb E[b(y)\nabla_\theta\log\pi_\theta(y)]=\sum_y\pi_\theta(y)b(y)\nabla_\theta\log\pi_\theta(y)=\sum_y b(y)\nabla_\theta\pi_\theta(y)=\nabla_\theta\mathbb E[b(y)]\)。如果 \(b\) 依赖 \(y\)，\(\mathbb E[b(y)]\) 一般也依赖 \(\theta\)（因为分布 \(\pi_\theta\) 变了），其梯度不为 0，于是减去 \(b(y)\) 会改变原梯度，产生偏差。若 \(b(x)\) 只依赖问题 \(x\)，对固定 \(x\) 有 \(\nabla_\theta\mathbb E[b(x)]=0\)，所以无偏。RLOO 的留一基线对第 \(i\) 条样本只依赖其他样本，在给定其他样本时是常数，因此合法；但它需要至少两条样本且样本要在同一问题下成组。

**解答 3（RLOO 与 GRPO 边界）**：RLOO 定义 \(b_i=\frac{1}{G-1}\sum_{j\ne i}R_j\)，优势 \(A_i=R_i-b_i=\frac{G}{G-1}(R_i-\bar R)\)；GRPO 标准化优势 \(A_i=(R_i-\bar R)/(\operatorname{std}(R)+\varepsilon)\)（总体标准差）。当 \(G=1\) 时，RLOO 的分母 \(G-1=0\) 无法计算，留一法不存在；GRPO 的组内标准差为 0，分子 \(R_i-\bar R=0\)，优势为 0，没有梯度信号。实现中要对 \(G=1\) 跳过组基线或改为单样本 REINFORCE（无基线），对全对/全错组要跳过更新或调整采样，而不是把 0 当正常优势继续训练。

**解答 4（序列优势广播与 token 重要性比）**：对回答 \(y=(y_1,\dots,y_T)\)，若整条序列只得到一个奖励 \(R_i\) 与组内优势 \(A_i\)，最简做法是把 \(A_i\) 广播到每个 token：\(\hat A_t=A_i\)。若使用旧策略 \(\pi_{\text{old}}\) 采样的数据更新当前策略 \(\pi_\theta\)，定义逐 token 比率 \(\rho_t=\frac{\pi_\theta(y_t|x,y_{<t})}{\pi_{\text{old}}(y_t|x,y_{<t})}\)，代理目标为 \(-\sum_t\min(\rho_t\hat A_t,\operatorname{clip}(\rho_t,1-\varepsilon,1+\varepsilon)\hat A_t)\)。注意：序列级乘积 \(\prod_t\rho_t\) 才是整条序列的重要性比；逐 token 比率与广播优势的组合是 PPO/GRPO 的近似目标，不是精确的序列级策略梯度。若序列长度不同，还需明确是按 token 平均还是求和，以及是否做长度归一化。

**解答 5（减基线不改期望，但标准化会放大）**：对只依赖 \(x\) 的常数 \(b\)，\(\mathbb E[b\nabla\log\pi]=b\nabla\sum_y\pi_y=b\nabla1=0\)，所以 \(R-b\) 的梯度期望等于 \(R\) 的梯度期望。二阶矩最优基线近似为 \(\mathbb E[R\|\nabla\log\pi\|^2]/\mathbb E[\|\nabla\log\pi\|^2]\)，减均值降低了奖励共同波动带来的方差。GRPO 标准化再除以组内标准差：若组内差异小，\(\sigma\) 很小，优势被放大，梯度二阶矩升高。因此 Lab A 中 `grpo_mean` 的二阶矩 0.01644 低于 `none` 的 0.08894，而 `grpo_std` 为 0.16162 高于 `none`；但标准化的奖励均值 0.86173 更高，说明它在收敛速度与稳定性之间做了不同取舍。结论：降方差来自“减均值”，不是“除以标准差”。

**解答 6（格式分与正确性奖励分离）**：设计两阶段实验：阶段一只用正确性奖励 \(R_{\text{correct}}\)，阶段二用 \(R_{\text{correct}}+\lambda R_{\text{format}}\)（或先格式后正确性的课程）。每阶段记录训练/留出通过率、格式分、解析失败率、KL、熵与平均长度，并画学习曲线。若格式分权重过大，策略可能先学会“套格式”而不提升正确率，甚至用格式骗分；若正确性奖励稀疏，先学格式可提供密集信号，但必须随着正确率提升降低格式权重，并检查最终评测只看正确性时是否回退。核心是不要将格式分混入主奖励后仍用“通过率提升”解释结果，必须分项报告并做消融；这与 4.6 的 reward hacking 讨论直接相连。

## 论文地图（v2.3）

- **经典必读（3–5 篇）**：Williams (1992), *Simple Statistical Gradient-Following Algorithms for Connectionist Reinforcement Learning*（REINFORCE）；Schulman et al. (2017), *Proximal Policy Optimization Algorithms*；Shao et al. (2024), *DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models*（GRPO）；Ahmadian et al. (2024), *Back to Basics: Revisiting REINFORCE-Style Optimization for Learning from Human Feedback in LLMs*（RLOO）。
- **前沿锚点（≥2 条，18 个月内，至少 1 条在 12 个月内）**：
  - `zhang2026conspo`：*Revisiting Reinforcement Learning with Verifiable Rewards from a Contrastive Perspective*，arXiv:2605.12969，2026-05-13，B 级/预印本，状态“争议”，阅读层级 `extension`。关系：用序列级对数概率对比目标挑战 GRPO 的 clip ratio 路线，本章保留 GRPO 作为教学基线并把它标为争议前沿。核验：2026-12-25。
  - `rad2026rlver`：*Rate or Fate? RLVεR: Reinforcement Learning with Verifiable Noisy Rewards*，arXiv:2601.04411，2026-01-07，B 级/预印本，状态“争议”，阅读层级 `debate`。关系：验证器有噪声时，学习/崩溃由 Youden 指数 \(J=\mathrm{TPR}-\mathrm{FPR}\) 的符号决定；提醒 Lab B 的“验证器干净”假设，并支撑本章的 KL/熵/通过率监控。核验：2026-12-25。
- **状态与争议**：2025 年的 DAPO（arXiv:2503.14476）与 GSPO（arXiv:2507.18071）作为扩展背景保留在论文地图，但不占本批 2 条锚点配额；2026 年的争论集中在三处：clip ratio 目标是否最优、验证器噪声下的相变、长度偏置与熵坍缩的药方。
- **检索记录**：2026-12-25 按 v2.3 §7.4 执行，查询式、背景核验与排除记录见 `frontier/search_log.md`；台账 `frontier/anchors.yaml`，覆盖状态 `frontier/coverage.yaml`（4.4 required/FAST，`last_verified_at: 2026-12-25`）。

## 章末验收

1. 两个 Lab 都跑通，`outputs/v04/ch04_bandit.json` 与 `outputs/v04/ch04_rlvr.json` 的 assertions 全为 `passed: true`。
2. 能从 \(J(\theta)\) 推到 REINFORCE、baseline、RLOO/GRPO 与 token 级 clip 更新。
3. 能说清 RLOO/GRPO 的基线、无 critic 取舍，以及 \(\pi_\theta/\pi_{\text{old}}/\pi_{\text{ref}}\) 三个角色。
4. 能用通过率、KL、熵、长度四类指标判断 Lab 是否真起作用，并写出“toy 不外推”的三条边界。

## 衔接

- 用到：4.2/4.3 的目标与 KL、1.7 的采样与 logprob、0.2 期望方差、附录 H.1。
- 被引用：4.5（测试时计算对照）、4.6（off-policy 校正与监控）、6.6（agentic RL）、8.2（pass@k）、9.3/9.4（代码与数学可验证任务）。
- 不用会怎样：会把“奖励上升”误当成“能力提升”，无法识别 KL 误用、熵坍缩、长度偏置和噪声验证器导致的假学习。

> 跨章综合题：见附录 I（`docs/appendices/I_cross_chapter_problems.md`）卷 4 的两道综合题（I.4.1、I.4.2）。
