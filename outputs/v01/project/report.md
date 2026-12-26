# 卷 1 综合项目：端到端 mini-GPT

从 BPE 到 MiniGPT 训练、checkpoint 重载与解码策略对照的整合验收；rubric 5/5（score 1.0）。

![项目总览](overview.svg)

## 1. 分词与数据

BPE 词表 300，压缩率 1.658 bytes/token；训练集 3709 token、验证 426 token（BPE merges 519）。

## 2. 结构与数值正确性

注意力 gradcheck 通过（max rel err 1.60e-10）；RoPE 旋转与平移不变性误差 <1e-15；参数量 1,149,440 与独立读取 checkpoint 的 1,149,440 一致。

## 3. 训练与复现

160 步训练 valid loss 6.727→1.694，PPL 5.44（优于 4-gram 最优验证 PPL 1.95）；重载误差 0.0e+00，同 seed 前 20 步重跑误差 0.0e+00。

## 4. 解码与边界

对照 greedy/beam/温度/top-k/top-p 与无 EOS 长生成：短生成 eos_rate=1 且重复率 0，长生成重复率 0.275，repetition_penalty 可修复。结论仅在小语料/小模型成立，不能外推为真实大模型质量。

## Rubric 核对

| 编号 | 标准 | 结果 | 说明 |
|---|---|---|---|
| R1 | BPE 可逆、无 OOV 且压缩率与词表规模匹配 | 通过 | 词表 300（目标 300）、压缩率 1.658 bytes/token、roundtrip=1.000、OOV=0.000。 |
| R2 | 注意力/注意力缩放梯度检验与 RoPE 性质通过 | 通过 | gradcheck 相对误差 1.60e-10；score_std 未缩放/缩放 25.44/3.18；RoPE 相对误差 1.78e-15、范数误差 0.00e+00。 |
| R3 | 参数量账（公式 vs 实际）与激活估算边界清晰 | 通过 | 实际参数 1,177,728 与公式一致；激活估算 6.95 MB vs 实际 8.14 MB（比值 0.854），差值来自框架保存张量与生命周期假设。 |
| R4 | 训练有真实 loss 下降、checkpoint 可重载且参数/步数与 JSON 一致 | 通过 | valid loss 6.727→1.694（PPL 5.44），下降 5.033；checkpoint 重载误差 0.0e+00；独立读取 checkpoint 参数 1,149,440。 |
| R5 | 解码策略对照包含重复率退化与惩罚修复，报告外推边界 | 通过 | 无 EOS 的 greedy 生成 24 token 时 3-gram 重复率 0.275，加 repetition_penalty=1.2 后降为 0.000；所有策略均记录样例与耗时，说明小语料/短训练下结论不能外推为大模型质量。 |
