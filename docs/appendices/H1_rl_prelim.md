# H.1 RL 最小前置：策略梯度、baseline 与 GAE

> v2.3 附录样章（B0）｜供 4.2、4.4、6.6 回查｜建议学时 3h｜对应 `labs/vH/h01_rl_prelim.py`

## 定位与先修

本附录只补 4.4 直接需要的四个工具：MDP/回报记号、策略梯度定理、baseline 无偏降方差、GAE(\(\lambda\))。先修 0.2（期望与方差）、0.3（链式法则）；不要求测度论。概率部分若需补，见 H.2。

## 学习目标

1. 写出 MDP 五元组、轨迹、回报与折扣因子。
2. 写出状态值 \(V^\pi\)、动作值 \(Q^\pi\)、优势 \(A^\pi\)，解释 Bellman 期望方程。
3. 用 likelihood-ratio 推导策略梯度定理，说明 baseline 为何无偏且降方差。
4. 推导 GAE(\(\lambda\)) 的递推式，验证 \(\lambda=0\) 和 \(\lambda=1\) 两个端点。
5. 区分 on-policy 与 off-policy，理解序列级与 token 级重要性比率的差异。

## 知识点清单

- 必修：MDP \((S,A,P,r,\gamma)\)、轨迹、回报 \(G_t\)、策略 \(\pi_\theta\)、\(V^\pi\)、\(Q^\pi\)、优势 \(A^\pi\)、策略梯度定理（likelihood-ratio 形式）、baseline、GAE、on/off-policy、重要性采样。
- 选读：得分函数（score function）估计、优势估计偏差-方差权衡、序列级比率与 token 级比率的方差比较。

## 核心公式与推导

### 1. 策略梯度定理

对目标 \(J(\theta)=\mathbb E_{\tau\sim\pi_\theta}[R(\tau)]\)，若可交换求导与期望：

\[
\nabla_\theta J(\theta)
=\mathbb E_{\tau\sim\pi_\theta}\left[\sum_t \nabla_\theta\log\pi_\theta(a_t\mid s_t)\,A^\pi(s_t,a_t)\right].
\]

推导只用 \(\nabla_\theta\pi_\theta=\pi_\theta\nabla_\theta\log\pi_\theta\)，把轨迹概率的梯度变成各步 log 概率梯度之和；reward-to-go \(G_t\) 可替代 \(A^\pi\) 的直观是：过去奖励与当前动作无关，其条件期望为零，但只有在无额外 baseline 等条件下才不会引入偏差。实际实现中通常用优势估计 \(\hat A_t\)，它既降方差又保留无偏性。

### 2. Baseline 无偏与降方差

对只依赖状态 \(s\) 的基线 \(b(s)\)：

\[
\mathbb E_{a\sim\pi_\theta}\left[\nabla_\theta\log\pi_\theta(a\mid s)\,b(s)\right]
=b(s)\sum_a \pi_\theta(a\mid s)\frac{\nabla_\theta\pi_\theta(a\mid s)}{\pi_\theta(a\mid s)}
=b(s)\nabla_\theta\sum_a\pi_\theta(a\mid s)=0.
\]

因此把 \(A\) 换成 \(A-b(s)\) 不改变梯度期望，却可吸收问题难度带来的共同波动、降低二阶矩。注意：\(b\) 不能依赖被采样动作 \(a\)，否则 \(b(a)\) 不能提出求和号，会有偏；在组采样中，GRPO 用同组样本的均值/标准差作为依赖问题 \(x\) 的基线（见 4.4）。

### 3. 优势与 GAE(\(\lambda\))

定义一步 TD 误差

\[
\delta_t=r_t+\gamma V(s_{t+1})-V(s_t),
\]

以及广义优势估计

\[
\hat A^{\mathrm{GAE}(\gamma,\lambda)}_t
=\sum_{l\ge 0}(\gamma\lambda)^l\delta_{t+l}
=\delta_t+\gamma\lambda\hat A^{\mathrm{GAE}}_{t+1}.
\]

两个端点：\(\lambda=0\) 时 \(\hat A_t=\delta_t\)；\(\lambda=1\) 时 \(\hat A_t=\sum_{l\ge0}\gamma^l r_{t+l}-V(s_t)=G_t-V(s_t)\)（有限无终止步时把末端 \(V\) 视为 0）。\(\lambda\) 在偏差与方差之间折中：越大越接近 Monte Carlo 回报，方差越大；越小越依赖价值函数，偏差越大。

### 4. On-policy、off-policy 与重要性比率

当数据由 \(\pi_{\text{old}}\) 采样、要评估 \(\pi_\theta\) 时，按轨迹分解

\[
\rho(\tau)=\prod_t\frac{\pi_\theta(a_t\mid s_t)}{\pi_{\text{old}}(a_t\mid s_t)}.
\]

序列级比率乘在整个回报上，长序列下方差随长度指数增长；token 级版本在每个 token 用 \(\rho_t\) 并对 token 求和/平均，是 PPO/GRPO 的常见写法（见 4.4）。注意三点：\(\pi_{\text{old}}\) 必须与采样引擎同路径计算 logprob；clip 只是代理目标的约束，不替代对 \(\pi_{\text{ref}}\) 的 KL 监控；多步 off-policy 校正会放大方差，不能只因为“公式能写”就直接复用旧数据。

## Lab 规格

- **入口**：`python -m labs.vH.h01_rl_prelim`（CPU，预算 ≤5 分钟；实测约 0.08 秒）。
- **数据**：4 臂 Bernoulli bandit，均值 \(\mu=[0.1,0.3,0.6,0.9]\)，初始化策略均匀 \(\pi=[0.25,0.25,0.25,0.25]\)，基线 \(b=\pi^\top\mu=0.475\)；4000 次采样。
- **步骤**：
  1. 对每次采样计算 \(g_{\text{no}}=R\nabla\log\pi(a)\) 与 \(g_{\text{base}}=(R-b)\nabla\log\pi(a)\)，统计梯度二阶矩。
  2. 在 8 步合成轨迹上（\(\gamma=0.9\)，同步长奖励与价值）按反向递推计算 GAE(0) 与 GAE(1)。
  3. 断言 GAE(0) 等于 \(\delta_t\)，GAE(1) 等于 \(G_t-V_t\)。
- **输出**：`outputs/vH/h01_rl_prelim.json`，包含 `bandit` 与 `gae` 两组字段。
- **实测结果**（2026-12-25）：无 baseline 梯度二阶矩 `0.35325`，有 baseline `0.18688125`，比值 `0.5290`；GAE(0) 最大误差 `0.0`，GAE(1) 与闭式回报减价值最大误差 `4.44e-16`。
- **判读边界**：该实验只证明“此 bandit 构造下 baseline 降二阶矩”，不证明所有 RL 任务都如此；GAE 断言只校验递推与定义一致，不评价价值函数估得准不准。

## 常见误区

1. 把 baseline 写成依赖动作的 \(b(a)\)，还以为仍然无偏。
2. 把 \(G_t\) 直接当作“无偏优势”却忽略它包含未来动作的因果条件期望。
3. 把 GAE 的 \(\lambda\) 当作折扣因子，与 \(\gamma\) 混在一起。
4. 用裁剪后的 ratio 代替重要性采样校正，导致 off-policy 估计有偏。
5. 在序列级比率里省略长度归一化，又在长序列上直接外推。

## 习题

- ★ 写出 MDP 五元组、回报 \(G_t\) 与折扣回报定义。
- ★ 解释 baseline 为什么只能依赖状态/问题，不能依赖动作。
- ★★ 从定义推导 GAE 的递推式，并说明 \(\lambda=0,1\) 各退化为什么。
- ★★ 用一条两步轨迹手算 \(\delta_0,\delta_1,\hat A_0^{\mathrm{GAE}(\lambda)}\)。
- ★★★ 在 4 臂 bandit 上实现有/无 baseline 的梯度估计，比较二阶矩并解释基线为何是 0.475。
- ★★★ 说明序列级比率 \(\prod_t\rho_t\) 在长序列上为何比 token 级平均更容易爆炸。

## 论文地图（v2.3）

- **经典必读**：Sutton & Barto, *Reinforcement Learning: An Introduction*（第 13 章策略梯度）；Williams (1992), *Simple Statistical Gradient-Following Algorithms for Connectionist Reinforcement Learning*（REINFORCE）；Schulman et al. (2016), *High-Dimensional Continuous Control Using Generalized Advantage Estimation*（GAE）。
- **扩展阅读**：Schulman et al. (2017), *Proximal Policy Optimization Algorithms*（接 4.4 的 clip 代理目标）。
- **状态与争议**：策略梯度定理与 GAE 是成熟教学基线；争议集中在“优势估计如何与组采样、clip、KL 组合”（见 4.4 前沿锚点）。本附录不涉前沿锚点配额。
- **检索记录**：不适用（附录 H.1 不进入 coverage 章清单）。

## 章末验收

1. H.1 Lab 断言全部通过，能复述两个实测数值及其含义。
2. 能独立写出策略梯度定理、baseline 无偏性证明与 GAE 递推。
3. 能回答“4.2 的 GAE 与 4.4 的组内基线分别是什么、各自解决什么问题”。

## 衔接

用到 0.2、0.3；被 4.2（偏好优化中的 KL 框架）、4.4（RLVR 的组内优势与 token 级目标）、6.6（agentic RL 的信用分配）引用。