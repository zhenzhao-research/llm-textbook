# 复现模板：9.4 可验证数学工具调用实验

## 基本信息

- 随机种子：固定种子 94（题目集与顺序固定；无随机采样）
- 环境：Python 3.12.11；sympy 1.14.0；numpy 2.5.5；无 GPU、无网络
- 指标与核对口径：verdict∈{对,错,不确定}；verified=对的数量/30；工具闭环率=closed_loop=True/30
- 运行命令：`python -m labs.v09.ch04_science`

## 清单

| 编号 | 检查项 | 需要的证据指针 | 必需 | 已填 |
|---|---|---|---|---|
| R01 | data_source | 数据集名称、版本、下载地址与校验和（SHA256） | 是 | 待填 |
| R02 | data_license | 数据许可条款与使用边界（能否再分发/商用） | 是 | 待填 |
| R03 | code_commit | 代码仓库地址与精确 commit / 打包含 hash | 是 | 待填 |
| R04 | environment | 语言、依赖库版本、硬件与操作系统 | 是 | 待填 |
| R05 | random_seeds | 全部随机种子与重复次数；结果是否跨种子稳定 | 是 | 待填 |
| R06 | hyperparameters | 超参搜索空间、最终取值与选择依据 | 是 | 待填 |
| R07 | metrics_definition | 指标定义、口径、聚合方式与置信区间 | 是 | 待填 |
| R08 | baseline_comparison | 对照基线及同预算对比（不是只跑自己的方法） | 是 | 待填 |
| R09 | ablation_or_control | 消融/负对照，用于排除混淆因素 | 是 | 待填 |
| R10 | compute_budget_boundary | 算力预算与不能复现的环节（如大模型训练）声明 | 是 | 待填 |
| R11 | artifacts_and_verification | 原始输出、日志与可机器核对的判定脚本/哈希 | 是 | 待填 |
| R12 | statistical_evidence | 样本量、效应量与显著性检验（区分 demo 与统计结论） | 否 | 待填 |

## 边界声明

- CPU 环境仅完成任务：符号求核对、模板化工具调用与清单校验；未训练或下载任何大模型。
- 30 道小题的通过率不代表通用数学能力，只验证本 Lab 的核对器与工具闭环可运行、可复现。
- 若换用不同 sympy 版本，符号化简结果可能变化；须记录版本并重跑。

