# 卷 4 前沿快照（v2.3）— 后训练与强化学习

## 版头

- 截至日期：2026-12
- 负责人：卷 4 责任人（B0–B11 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-03-25（FAST 章，90 天内）
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 4.1–4.8 全部登记 2 条 B 级近作锚点，共 16 条；覆盖 SFT 数据质量、奖励模型离散化与鲁棒 RLHF、DPO 噪声与 token 级风险、测试时算力分配、reward hacking 可验证环境、LoRA/RLVR 几何、模型合并与合成数据选择。
- 共同主题：后训练从“单一算法配方”转向“数据分布—奖励信号—优化约束—评测反投机”的联合设计；2026 年多篇工作直接检验 KL、参考模型、代理奖励与低秩假设的边界。
- 4.4 保留 B0 样章两条锚点 `zhang2026conspo`（2026-05-13）与 `rad2026rlver`（2026-01-07）；DAPO/GSPO 仍作为扩展背景，不占本卷 2 条/章配额。

## 3 个争议

1. 连续奖励模型是否天然优于离散/可验证奖励：`viswanathan2026discretizing` 认为连续分数的细粒度敏感性可能是弱点，与 4.4 的 RLVR 路线形成对照。
2. 离线 DPO 家族能否替代在线 RLHF：`wang2026unbiaseddpo` 从噪声偏好校正角度推进 DPO，而 `ji2026tlrsdpo` 指出序列级目标缺少局部定位；离线假设与在线采样成本仍未收敛。
3. 合并与低秩适配是否“近似免费”：`zheng2026comerge` 把任务向量冲突变成优化问题，`zhang2026hybridlora` 与 `zhang2026geora` 则强调低秩子空间在 RLVR 中的几何限制。

## 2 个可能被推翻的判断

1. 判断：SFT 主要靠扩大合成数据量即可提升指令遵循。｜依据：4.1 Lab 中响应段监督可快速降低格式损失。｜推翻信号：师生分布错位与数据质量分桶实验稳定显示“更多数据反而变差”。｜若推翻修改：4.1 增加“数据选择与风格一致性”专节，并把质量对照列为本 Lab 必做项。
2. 判断：奖励模型只需追求更高成对排序准确率。｜依据：4.2 Lab 在合成偏好对上以 BT 损失训练。｜推翻信号：更高排序准确率的 RM 在策略优化下更易触发长度/格式投机。｜若推翻修改：4.2/4.6 联动加入“策略下奖励行为审计”，排序准确率降为次要指标。

## 观察项（未核验）

- 4.1 数据质量指标的可迁移性、4.2 分布鲁棒 token 优化的开源复现、4.5 测试时算力定价博弈的实证参数、4.8 CoMerge 在大模型上的独立复现，均列入下轮复核候选；不进入本章结论。
- 4.7 GeoRA 与 Hybrid-LoRA 的实验规模与数值未在本 Lab 复现；本卷仅采用其机制性结论。

## 豁免说明

本卷无豁免章。4.1–4.8 均为 required + FAST，`last_verified_at: 2026-12-25`；0.1 豁免仍属卷 0。

## 本卷学生延伸阅读 3–5 条

1. Ouyang et al. (2022), *Training language models to follow instructions with human feedback*.
2. Rafailov et al. (2023), *Direct Preference Optimization: Your Language Model is Secretly a Reward Model*.
3. Schulman et al. (2017), *Proximal Policy Optimization Algorithms*.
4. Hu et al. (2021), *LoRA: Low-Rank Adaptation of Large Language Models*.
5. `huang2026tessy`, `viswanathan2026discretizing`, `wang2026unbiaseddpo`, `zhang2026hybridlora` 等本卷 2026 锚点（按章论文地图查阅）。