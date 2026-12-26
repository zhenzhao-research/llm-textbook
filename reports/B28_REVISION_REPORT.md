# B28 正文扩写报告（卷 4 全部完成）

> 日期：2026-12-25｜范围：4.4–4.8｜前置：B27 已完成 4.1–4.3

## 1. 本批改动

B27 首批完成 4.1–4.3 后，B28 将卷 4 剩余五章全部从 B26 精要稿改写为完整修订正文，使卷 4 八章全部达到 8,000 中文字符目标。

| 章节 | 文件 | 中文字符 | 主要补充 |
|---|---|---:|---|
| 4.4 可验证奖励强化学习（RLVR） | `docs/samples/v04_ch04_rlvr.md` | 8,077 | score function 恒等式、REINFORCE 无偏性、baseline 二阶矩、RLOO、GRPO 尺度效应、token 级重要性采样/clip/KL、pass@k、Lab A/B 联合判读、验证器边界、习题详解 |
| 4.5 推理模型与测试时计算 | `docs/volumes/v04/ch05.md` | 8,093 | CoT、ORM/PRM、best-of-N、self-consistency、pass@N 与手算、PRM 聚合与信用分配、MCTS/重排、长链漂移、Lab 的 N 曲线与投票非单调解释、习题详解 |
| 4.6 RL 工程与稳定性 | `docs/volumes/v04/ch06.md` | 8,128 | rollout/训练解耦、off-policy 与 TIS 公式/手算、引擎一致性、reward hacking 判据、监控指标、四层复盘、可审计六阶段流水线、Checkpoint/接口/告警、Lab 读数解释、习题详解 |
| 4.7 参数高效微调 PEFT | `docs/volumes/v04/ch07.md` | 8,001 | LoRA 分解/参数量/α/r 缩放/初始化、合并等价、SVD 低秩假设、LoRA/Adapter/Prefix/全参对照、QLoRA/DoRA/多适配器、显存估算、Lab r=1/2/4 读数解释、习题详解 |
| 4.8 合成数据、蒸馏与模型合并 | `docs/volumes/v04/ch08.md` | 8,000 | 拒绝采样、Self-Instruct 与递归坍缩、教师-学生蒸馏、任务向量与合并干扰、λ 扫描、多样性指标、Lab 读数解释、本章知识闭环、习题详解 |

## 2. 关键 Lab 读数已写入正文

- 4.4：`none` 二阶矩 0.08894、`rloo` 0.02805、`grpo_mean` 0.01644、`grpo_std` 0.16162；Lab B 留出 argmax 从 0.000 升至 0.140，KL 2.2116、熵 0.09911、验证器差 2.98e-9。
- 4.5：N=1/2/4/8 时 pass@N=0.39625/0.63375/0.8825/0.97958，majority_vote=0.39625/0.37583/0.50417/0.61167，PRM 排序准确率 1.0。
- 4.6：`proxy_only` 的 mean_proxy=0.999742、mean_true=0.0；`mixed` 的 mean_proxy=0.751461、mean_true=0.999479；hacking 判据 `proxy_gain>0.10 and true_gain<0.05`，proxy_gain=0.41664、true_gain=-0.3125。
- 4.7：base valid loss=0.29368/acc=0.890625；r=1/2/4 训练后 valid_acc=0.90625/0.921875/0.890625，可训练参数占比 11.05%/19.9%/33.2%，merge_max_diff 为 1e-5 量级。
- 4.8：专家 A/B 基线均 0.37；λ=0.25 最优均值 0.725，A_drop=0.28、B_drop=0.19；拒绝采样 120→61 且过滤后准确率 1.0；递归生成熵 1.9986→1.3619。

## 3. 验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | 67 篇中 11 篇 ≥8,000 中文字符，56 篇待扩写 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550 |
| `python tools/build_appendices.py` | 67 章、402 题、134 锚点、133 唯一作品、133 BibTeX、dup=0、assertions 7/7 |
| `python -m pytest -q` | 268 passed, 2 warnings |

测试更新：`tests/test_b27_depth_progress.py` 扩为覆盖卷 4 全部八章（含 4.4 样章），并兼容样章“实测结果/判读”小节命名。

## 4. 仍未达标与下一步

1. 全库仍有 56/67 篇低于 8,000 中文字符；第四轮十专家复评均分 6.1/10，仍未达到 9.9。
2. 下一批（B29）建议从卷 5 开始：5.1–5.6 六章统一扩写，按“推导—手算例—Lab 读数解释—误区—习题详解”结构补齐。
3. 4.5、4.7、4.8 仅略高于阈值 1–128 字，后续编辑须避免删减正文，并在扩写其他卷时同步做全库字数回归。