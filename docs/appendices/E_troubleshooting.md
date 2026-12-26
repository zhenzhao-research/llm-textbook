# 附录 E 排错清单与调试路径

> v2.3 附录（B25 收口）｜按“症状 → 先查 → 再查 → 修复/验证”使用；所有命令在仓库根目录执行。

## E.1 训练类：NaN / loss 爆炸 / 不收敛

| 症状 | 先查 | 再查 | 修复与验证 |
|---|---|---|---|
| loss = NaN | 数据是否有 NaN/inf；是否 `log(0)`；学习率是否过大 | 打印首步 logits 范围、梯度范数；查除零 | 输入断言 + clip_grad_norm_ + 降 lr；单步复跑验证有限 |
| loss 突然 spike | 梯度范数、数据批是否异常、是否有 bad token | 对比 clip 前后梯度；查 optimizer 状态 | 梯度裁剪、warmup、z-loss；固定 seed 复现 spike（2.5 有注入实验） |
| val 不降 | 学习率/调度、batch 大小、数据泄漏或标签错位 | 过拟合一个小 batch（≤32 样本） | 先过拟合再调正则；确认 split 与 causal mask |
| 结果每次不同 | 是否设 seed；是否用多线程非确定操作 | RNG 生成器是否跨模块共享 | 固定 `numpy`/`torch` seed，单线程对照；记录 seed 到 JSON |
| 梯度消失/爆炸 | 初始化方差、Norm 位置、残差缩放 | 各层梯度范数直方图 | 调初始化/温度，检查 mask 与缩放 \(1/\sqrt{d_h}\) |

## E.2 形状与数值类

| 症状 | 排查 | 验证 |
|---|---|---|
| `size mismatch` | 逐行打印张量 shape；确认 `[B,n,d_model]` 约定与转置 | 用 `assert` 固定输入输出 shape；小 batch 手算元素数 |
| softmax 全 0/NaN | 是否对错误维度做 softmax、mask 用了 `-inf` 整行 | 检查每行和=1；整行被 mask 时用安全值 |
| 概率不归一 | log-softmax 与 softmax 混用；温度符号 | 固定 2 类手算对照；检查是否 logits 未减 max |
| 浮点差异大 | fp16 溢出/累加精度、CPU 与 CUDA 差异 | 用 float64 对拍；报告绝对/相对误差与容差 |

## E.3 显存 / 内存 / CPU 运行

| 症状 | 先查 | 修复 |
|---|---|---|
| CUDA OOM | batch/序列长度、KV cache、激活是否保留计算图 | 降 batch、梯度累积、gradient checkpointing、推理用 `no_grad`；用 `memory.py` 估算先算后跑 |
| CPU Lab 太慢 | 是否用了大模型/大矩阵；是否重复编译 | 降维度先验证机制；复用缓存；用 `time` 与 JSON `runtime_sec` 记录 |
| 多进程卡死 | fork 与线程冲突；队列未关闭 | 用 `spawn` 或 `python -m` 入口；加超时；测试完 `join` |
| 沙箱运行卡住 | 死循环、sleep、内存超限 | 必须设墙钟超时 + 进程组 `SIGKILL`；限制内存/CPU；见 `llmbook/domain/codesandbox.py` |

## E.4 评测 / 统计类

| 症状 | 先查 | 再查 | 修复 |
|---|---|---|---|
| 指标与正文不一致 | 是否读的最新 JSON；seed/配置是否一致 | 重跑 Lab 对比断言 | 以 JSON 为准改正文或重跑；记录到 ERRATA |
| 低基率下 AUC 高但误报多 | 正例基率、采样/降采样、阈值 | 看 PR-AUC、PR 曲线与期望成本 | 先验校正；报 PR/召回/精确率；用成本阈值而非 0.5 |
| 置信区间宽度为 0 | 是否用了 Wald 且 k=0/n | 样本量 n | 换 Wilson 或 bootstrap（H.2、8.2） |
| 多个模型比较显著性 | 是否配对、是否多重比较 | 只看不一致对（McNemar） | 配对检验 + Holm/BH 校正 |
| pass@k 异常偏高 | 候选是否独立、题目是否相同、n/k/c 口径 | 是否用了简化公式 | 用组合无偏估计并报告 n/k/c |

## E.5 仓库与契约类（lint / pytest / 渲染失败）

| 症状 | 原因 | 修复 |
|---|---|---|
| `lint_frontier.py` 失败“coverage 缺章” | 新章未登记 anchors/coverage | 写 `new_anchors_bXX.json` → `register_anchors.py` → 重跑 lint |
| 失败“时间窗外/证据等级” | published 超出 18m/12m 窗口或 tier 非 B | 换近作或按规范豁免并记录 reason |
| 渲染缺“论文地图”或 H2 数不对 | 章 md 不是 10 个固定 H2 | 对照模板补齐，跑 `render_chapters.py --chapters ...` 重生成 |
| JSON 断言失败 | 随机种子/阈值/数据变化 | 不硬编码绕过；检查改动是否合理，更新实现并记录 |
| 正文出现未核实占位符 | 占位符残留 | 删除或补真实来源；无来源不写 arXiv 编号 |

## E.6 环境与依赖

- 推荐 Python 3.11/3.12，`pip install numpy scipy matplotlib torch pytest pyyaml`；无 GPU 也能跑完全部 CPU Lab（耗时较长的 9.3/9.6 约 30s，其余 <30s）。
- 所有脚本从仓库根以 `python -m labs.vNN.chMM_slug` 运行；路径问题先确认当前目录不是 `labs/`。
- 复现失败时先保存 `python -V`、`pip freeze`、命令、`outputs/` JSON 与错误日志，再开 issue/ERRATA 条目。
