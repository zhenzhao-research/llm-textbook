# 卷 0 前沿快照（v2.3）— 数学与工程基础

## 版头

- 截至日期：2026-12
- 负责人：卷 0 责任人（B0 起草，B15 由主笔执行补全）
- 上次更新：2026-12-25
- 下次复核：2027-03-31
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 0.1 按 §7.2 适用豁免：检索到的 2026 近作均为 LoRA 训练动力学/低秩适配应用，归属 4.7，不直接改写 SVD 最优近似与条件数结论；候选与排除理由见 `frontier/search_log.md` 与 `frontier/anchors.yaml` 的 `excluded_candidates`。
- 0.2 已登记 2 条锚点：`phan2026klbounds`（B，2026-10-09，自归一化 KL 估计的有限样本界 log 2）、`shinnick2026beyondppl`（B，2026-09-30，1% 抽象预训练提升多跳推理但 PPL 相近）。主题：KL 从定义走向可估计证书，PPL 的能力代表性受到直接检验。
- 0.3 已登记 2 条锚点：`su2026adamwstability`（B，2026-11-08，AdamW 不动点稳定性与持续振荡）、`chooi2025dpadamw`（B，2025-11-11，DP 设置下解耦权重衰减与偏差修正）。主题：AdamW 的解耦衰减与收敛保证被更细致地审视。
- 0.4 已登记 2 条锚点：`zhang2026precisionlaws`（B，2026-02-22，高维线性回归中的精度 scaling law）、`tang2025quantconv`（B，2025-10-24，浮点量化下自适应优化器收敛）。主题：低精度不是无损压缩，量化误差改变有效模型/数据容量，且 Adam 对权重与二阶矩量化更敏感。
- 0.5 已登记 2 条锚点：`kim2026iam`（B，2026-05-29，无标签局部不一致性度量泛化差距）、`lovig2026decoupled`（B，2026-04-30，解耦下降使训练误差跟踪测试误差）。主题：泛化差距的观测与正则不再只依赖留出验证集，但结论各有分布假设。
- 0.6 已登记 2 条锚点：`zhang2026backpropoptimal`（B，2026-05-27，合成梯度在样本效率上可优于反向传播的条件）、`mahapatra2026gradient`（B，2026-08-09，梯度检查点/累积等显存策略基准）。主题：反向传播作为默认信用分配被重新审视，其显存代价与替代策略被系统测量。

## 3 个争议

1. 基础工具章是否必须绑定应用近作：`phan2026klbounds` 讨论的是带重要性权重的 KL 估计而非定义本身，`su2026adamwstability` 讨论连续时间动力学而非更新式；强行纳入会让基础章被应用细节稀释，但完全不提又可能错过“PPL 不代表能力”（`shinnick2026beyondppl`）这类会改写教学边界的证据。本版采取“定义不变、边界提示”的折中。
2. PPL 能否作为语言模型质量的主指标：`shinnick2026beyondppl` 显示预训练数据组成不同而 PPL 相近时多跳推理可差 3.9 F1；但 PPL 仍是训练损失的直接指数变换、跨词表不可比，问题在于把 PPL 当充分统计量而非 PPL 本身失效。
3. 低精度训练的可行性边界：`tang2025quantconv` 给出尾数位随迭代对数增长的近全精度速率，`zhang2026precisionlaws` 区分乘性/加性量化对有效模型规模的不同影响；两者均为理论模型，真实大模型训练中哪些状态必须保留高精度仍缺统一结论。

## 2 个可能被推翻的判断

1. 判断：在良态缩放特征下，高阶多项式“训练误差更低但测试误差更高”是可靠的过拟合诊断。｜依据：本章 0.5 Lab 中 degree 25 训练 MSE 0.0569 低于 degree 3 的 0.0661，测试 MSE 0.0779 高于 0.0692（ridge=1e-6）。｜推翻信号：测试误差的排序可能随样本量、正则强度与特征缩放变化；当 n 很大或加足够强 ridge 时，高 degree 未必更差。｜若推翻修改：0.5 的诊断同时报告训练/测试差距与验证曲线，不把单一 degree 对比当定理，并加入 n 与 λ 的联合扫描。
2. 判断：手写反向传播与 autograd 在 float64 下应达到 1e-8 量级一致。｜依据：本章 0.6 Lab 的 gradcheck 最大差 2.78e-17。｜推翻信号：使用非平滑激活（如 ReLU 在 z≈0 的掩码跳变）或框架默认 float32/混合精度时，差值会因舍入与掩码约定放大；`zhang2026backpropoptimal` 还指出反向传播并非在所有反馈设定下样本效率最优，但它不否定链式法则计算正确性。｜若推翻修改：0.6 的 gradcheck 明确 dtype、容差和零点约定，并区分“实现误差”与“学习规则优劣”。

## 观察项（未核验）

- 低精度训练与量化理论：`tang2025quantconv`、`zhang2026precisionlaws` 均为 ICLR/预印本理论，待核对后续正式出版版本与适用范围；3.4、3.6 引用时再联合复核。
- 优化器新变体（Muon、二阶方法）在 0.3 只作为选读线索，不进本章正文结论；待 2.5 优化动力学章复核。
- `lovig2026decoupled` 的 decoupled descent 依赖高斯混合设定，是否可扩展到一般深度网络尚未知。

## 豁免说明

本卷无强近作章：0.1 为 A 类 exempt（理由、批准人、日期与复核期见 `frontier/coverage.yaml`）；其余 5 章（0.2–0.6）均为 B 类 required，每章 2 条 B 级预印本锚点，全部落在 18 个月窗口（2025-06-25 至 2026-12-25）内且每章至少 1 条在 12 个月窗口内。

## 本卷学生延伸阅读 3–5 条

1. Shannon (1948), *A Mathematical Theory of Communication*; Cover & Thomas, *Elements of Information Theory*（第 2 章）.
2. Kingma & Ba (2014), *Adam*; Loshchilov & Hutter (2017), *Decoupled Weight Decay Regularization*.
3. Williams, Waterman & Patterson (2009), *Roofline: An Insightful Visual Performance Model*.
4. Geman, Bienenstock & Doursat (1992), *Neural Networks and the Bias/Variance Dilemma*.
5. Baydin et al. (2017), *Automatic Differentiation in Machine Learning: a Survey*.