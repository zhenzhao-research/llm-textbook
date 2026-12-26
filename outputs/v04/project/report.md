# 卷 4 综合项目：后训练端到端报告

SFT → 奖励模型/PPO → DPO → GRPO → PRM → reward hacking → LoRA → 模型合并的整合验收；rubric 5/5（score 1.0）。

![项目总览](overview.svg)

## 1. SFT 与奖励模型

response-only SFT 的 valid exact match 0.55（full-mask 0.10）；RM holdout acc 0.95，但长度偏差相关 1.00，因此 PPO 必须加 KL 约束（无/有 KL 的长度 8.0 vs 4.3）。

## 2. 偏好优化与 RLVR

DPO 在 beta=0.05 训练准确率 1.00 但 OOD 0.50，说明高分不等于外推；GRPO pass rate 0.00→0.14，KL 2.21；bandit 对照 GRPO 均值基线将梯度二阶矩从 0.0889 降到 0.0164。

## 3. 防 reward hacking 与过程监督

proxy-only 优化下 proxy 1.000、true 0.000，检测器标记 True；PRM 排序准确率 1.00，pass@8 由 pass@1 0.40 升到 0.98。

## 4. LoRA 与模型合并

LoRA r=2 仅训练 19.9% 参数达到 valid acc 0.92，合并差 1.1e-05；两任务专精模型线性合并 λ=0.25 时 A/B 0.67/0.78，仍低于各自专精度，存在任务干扰。

## Rubric 核对

| 编号 | 标准 | 结果 | 说明 |
|---|---|---|---|
| R1 | SFT 只在回答区计损失优于全序列 mask，且验证指标真实提升 | 通过 | response loss 3.654→0.160；valid exact_match response-only 0.55 vs full-mask 0.10，NLL 0.661 vs 1.104。 |
| R2 | 奖励模型有 holdout 准确率、长度偏差诊断与 PPO-KL 对照 | 通过 | RM holdout acc 0.950；等质量长度偏差相关 1.00（说明奖励可能被长度劫持）；PPO 无 KL 约束 reward 1.20/KL 2.35/长度 8.0，有 KL 约束 reward 0.85/KL 0.25/长度 4.3。 |
| R3 | DPO beta 扫描与 GRPO 训练曲线同时报告 OOD/熵/KL，不只看训练准确率 | 通过 | DPO headline beta=0.05: train acc 1.00, OOD acc 0.50, log-ratio 33.0（过拟合/外推边界）；GRPO pass rate 0.00→0.14，KL 2.212，熵 0.099。 |
| R4 | 基线对照证明优势估计降低梯度方差；reward hacking 有检测实验 | 通过 | 梯度二阶矩 none 0.0889→grpo_mean 0.0164→rloo 0.0281；proxy-only 优化使 proxy 1.000 而 true 0.000，hacking 检测 detected=True（proxy gain 0.417, true gain -0.312）。 |
| R5 | LoRA 合并等价、权重合并缓解任务干扰且给出选参与局限 | 通过 | LoRA r=2 可训练占比 0.199、valid acc 0.922、合并最大差 1.1e-05；单任务专精后 merge λ=0.25 达 A/B 0.67/0.78（合并后仍低于各自专精度，干扰 A drop 0.28）；PRM 排序准确率 1.00。 |
