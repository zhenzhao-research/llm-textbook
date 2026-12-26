# 附录 A 符号表、术语表、统一指标口径与轨迹日志 Schema

> v2.3 附录（B25 收口）｜全书的单一事实源入口是 `docs/SYMBOLS.md`、`docs/API_CONTRACT.md`、`docs/OUTPUT_SCHEMA.md`；本附录给出可查的一页式总表。

## A.1 统一符号表（核心 40 条）

| 符号 | 含义 | 单位/取值 | 主要出现章 |
|---|---|---|---|
| \(B\) | batch 大小 | 正整数 | 1.3、4.4、5.1 |
| \(n\) | 序列长度；必要时分 \(n_q,n_k\) | token 数 | 1.3、5.1 |
| \(T\) | RL 时间步/rollout 长度；1.7 局部为解码温度 | 步/正实数 | 4.4、H.1 |
| \(L\) | Transformer 层数 | 正整数 | 1.5、5.1 |
| \(h\) | 注意力头数 | 正整数 | 1.3、5.1 |
| \(d_h\) | 单头维度 \(d_h=d_{\text{model}}/h\) | 正整数 | 1.3、5.1 |
| \(d_{\text{model}}\) | 残差流宽度 / 模型维度 | 正整数 | 1.5、5.1 |
| \(d_{\text{ff}}\) | FFN 隐藏维度 | 正整数 | 1.5 |
| \(V\) | 词表大小；5.1 中相邻出现时写 value 张量 | 正整数 | 1.1、1.2、5.1 |
| \(P\) | 模型参数量 | 个 | 5.1 |
| \(Q,K,V\) | 注意力查询/键/值张量（上下文区分） | [n,d_h] | 1.3、5.1 |
| \(A\) | 行 softmax 后的注意力权重 | [n_q,n_k] | 1.3 |
| \(\mathcal L\) | 训练损失（不与层数 \(L\) 混用） | 标量 | 全书 |
| \(\eta\) | 学习率 | 正实数 | 1.6、2.5 |
| \(D\) | 训练 token 数 / 数据量 | token | 2.7 |
| \(C\) | 算力（FLOPs） | FLOP | 2.7、3.6 |
| \(b_w\) | 每元素字节数（FP16=2、INT8=1） | byte | 5.1 |
| \(\mathrm{KV}\) | KV cache 字节 \(2BLnhd_hb_w\) | byte | 5.1 |
| \(F_{\text{peak}}\) | 峰值算力 | FLOP/s | 3.6、5.1 |
| \(\mathrm{bw}\) | 内存带宽 | byte/s | 3.6、5.1 |
| \(I_{\text{ridge}}\) | Roofline 脊点 \(F_{\text{peak}}/\mathrm{bw}\) | FLOP/byte | 3.6 |
| \(\mathrm{TTFT}\) | 首 token 延迟（含排队） | ms | 5.1 |
| \(\mathrm{TPOT}\) | 每输出 token 延迟 | ms/token | 5.1 |
| \(\theta_i\) | RoPE 二维子空间旋转角 | 弧度 | 1.4 |
| \(\mathrm{PPL}\) | 困惑度 \(\exp(\mathrm{NLL})\) | 无量纲 | 1.1、1.6 |
| \(\pi_\theta,\pi_{\text{old}},\pi_{\text{ref}}\) | 当前/采样旧/参考策略 | 分布 | 4.2、4.4、H.1 |
| \(A_i\) | 第 i 条回答的组内优势 | 标量 | 4.4 |
| \(\rho_t\) | token 级重要性比 \(\pi_\theta/\pi_{\text{old}}\) | 正实数 | 4.4 |
| \(\varepsilon\) | PPO/GRPO clip 半径 | 默认 0.2 | 4.4 |
| \(\beta\) | KL 惩罚系数；1.5 中为 Norm 偏置 | 非负实数 | 1.5、4.2、4.4 |
| \(r\) | 可验证奖励或折扣后回报（上下文区分） | 标量 | 4.4、H.1 |
| \(\gamma,\lambda\) | 折扣因子、GAE 衰减 | [0,1] | H.1 |
| \(\hat A^{\mathrm{GAE}}_t\) | GAE 优势估计 | 标量 | H.1 |
| \(\mathcal D_{\mathrm{KL}}\) | KL 散度（相对 \(\pi_{\text{ref}}\)） | nats | 4.2、4.4 |
| \(\operatorname{pass@}k\) | 随机抽 k 个候选至少一个通过的概率 | [0,1] | 8.2、H.2、9.3 |
| \(\mathrm{ECE}\) | 期望校准误差 | [0,1] | 9.1 |
| \(\mathrm{AUC}\) | ROC-AUC / PR-AUC（写清口径） | [0,1] | 9.1、9.2 |
| \(\mathrm{FPR},\mathrm{FNR}\) | 假正率、假负率 | [0,1] | 9.1 |
| \(\text{CI}_{95}\) | 95% 置信区间（注明方法） | 区间 | 8.2、9.6、H.2 |

说明：局部重载必须在章内声明且不跨章沿用；`B` 只表示 batch 大小，下标用 `b`；序列长度统一 `n`，RL 时间步用 `T`；损失用 `\(\mathcal L\)`，层数用 `L`。完整分卷表见 `docs/SYMBOLS.md`。

## A.2 术语表（中英对照，25 条）

| 英文 | 中文 | 定义 | 首次出现 |
|---|---|---|---|
| token | 词元 | 分词后的基本单位，可为子词/字节 | 1.2 |
| perplexity | 困惑度 | \(\exp(\mathrm{NLL})\)，越低表示对语料预测越好 | 1.1、1.6 |
| SFT | 监督微调 | 在指令-回答对上做监督学习 | 4.1 |
| DPO | 直接偏好优化 | 跳过显式奖励模型的偏好损失 | 4.3 |
| GRPO | 组相对策略优化 | 同题组采样、以组统计量作基线的 RL 方法 | 4.4 |
| KV cache | 键值缓存 | 自回归解码缓存的 K/V 张量 | 5.1 |
| speculative decoding | 投机解码 | 小模型草稿、大模型验证的加速方法 | 5.2 |
| RAG | 检索增强生成 | 检索外部文档再生成答案的范式 | 6.2–6.4 |
| BM25 | BM25 检索 | 基于词频与文档长度的经典稀疏检索 | 6.2 |
| agent harness | 智能体运行框架 | 封装工具、循环、预算与轨迹的外壳 | 6.5 |
| prompt injection | 提示注入 | 通过输入中的指令劫持模型行为的攻击 | 6.7 |
| contamination | 数据污染 | 评测样本进入训练数据导致分数虚高 | 8.1 |
| construct validity | 构念效度 | 评测是否真的测到目标能力 | 8.1 |
| judge agreement | 裁判一致性 | LLM-as-judge 与人工/多裁判的一致性 | 8.3 |
| SAE | 稀疏自编码器 | 用于提取可解释特征的稀疏字典模型 | 8.4 |
| memorization | 记忆化 | 模型逐字复现训练样本的现象 | 8.6 |
| calibration | 校准 | 预测概率与真实频率一致的程度 | 9.1、8.2 |
| label delay | 标签延迟 | 正样本标签在一段时间后才回流 | 9.1 |
| pass@k | pass@k | 从 n 个候选中抽 k 个至少一个通过的无偏估计 | 8.2、9.3 |
| sandbox | 代码沙箱 | 隔离运行候选代码与测试的受限进程 | 9.3 |
| reproducibility checklist | 复现清单 | 环境、种子、命令、指标与产物指针的核对表 | 9.6 |
| falsifiable claim | 可证伪判断 | 写明观测指标、方向与条件的断言 | 9.5 |
| prior shift | 先验偏移 | 采样/降采样改变正例比例造成的概率偏移 | 9.1 |
| effect size | 效应量 | 差异大小的标准化度量（如 Cohen's d） | 9.6 |
| Wilson interval | Wilson 区间 | 小样本与边界比例更稳健的置信区间 | H.2 |

## A.3 统一指标口径

| 指标 | 定义/公式 | 适用任务与读法 | 主要章 |
|---|---|---|---|
| 召回率 Recall | \(\mathrm{TP}/(\mathrm{TP}+\mathrm{FN})\) | 正例覆盖 | 9.1、9.2 |
| 精确率 Precision | \(\mathrm{TP}/(\mathrm{TP}+\mathrm{FP})\) | 拦截准确性 | 9.1、9.2 |
| F1 | \(2PR/(P+R)\) | 类别不平衡下的综合指标 | 9.1、9.2 |
| ROC-AUC | 阈值扫描下 TPR-FPR 曲线面积 | 排序能力；低基率下会偏乐观 | 9.1 |
| PR-AUC | Precision-Recall 曲线面积（写明平均法） | 正例稀少时更贴近业务 | 9.1 |
| ECE | \(\sum_b \frac{n_b}{N}\lvert\mathrm{acc}_b-\mathrm{conf}_b\rvert\) | 概率校准；先验校正后复测 | 9.1 |
| Brier | \(\frac1N\sum_i(\hat p_i-y_i)^2\) | 概率预测综合误差 | 9.1、8.2 |
| pass@1 | 单候选用例通过率（n 次平均） | 代码题主指标 | 8.2、9.3 |
| pass@k | \(1-\binom{n-c}{k}/\binom{n}{k}\) | 多候选覆盖；报告 n、k、c | 9.3、H.2 |
| Recall@k | 前 k 个检索结果中相关文档比例 | 检索召回 | 6.2–6.4 |
| 忠实度 Faithfulness | 答案每个主张可被所引文档支持的比例 | RAG 幻觉审计 | 6.4 |
| 成功率 Success rate | 满足任务验收条件的轨迹比例 | Agent 任务级指标 | 6.5、6.6 |
| 期望成本 Cost/item | 单样本期望推理/审核成本 | 路由与服务选型 | 5.4、9.1 |
| TTFT / TPOT | 首 token 延迟 / 每输出 token 延迟 | 推理服务 SLA | 5.1 |
| 效应量 CI | 配对均值差 bootstrap 百分位区间 | 差异是否跨 0；报告 seed | 9.6 |

口径规则：

- 任何比例指标必须同时报告样本数 `n` 与区间（小样本用 Wilson 或 bootstrap）。
- 分类报告同时给 ROC-AUC 与 PR-AUC 并说明正例基率。
- pass@k 必须写明 `n`、`k`、`c` 与估计公式。
- 成本/延迟必须写清硬件、批大小与单位。
- 实验间比较用配对区间或效应量 CI，不只报 p 值。


## A.4 轨迹日志 JSONL Schema（统一 `TrajectoryEvent`）

一行一个事件，UTF-8，末尾换行；字段名不可变。实现参照 `llmbook/agent/trajectory.py`，采集与评测见 6.5、6.6、8.3、9.1。

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `step` | int | 是 | 从 0 递增的步骤号 |
| `state` | object | 是 | 状态摘要（如 task_id、step_count、done） |
| `tool` | string|null | 是 | 工具名；纯模型推理填 null |
| `args` | object | 是 | 工具入参；无则 {} |
| `result` | object | 是 | 工具出参/观察；失败含 error 与 error_kind |
| `budget_left` | object | 是 | 剩余步数、工具调用、token 预算 |
| `ts` | string | 是 | ISO-8601 时间戳（UTC 或带偏移） |

示例（单行，仅示意字段）：

```json
{"step":0,"state":{"task_id":"t01","step_count":0,"done":false},"tool":null,"args":{},"result":{"thought":"need search"},"budget_left":{"steps":7,"tool_calls":4,"tokens":1800},"ts":"2026-12-25T00:00:00Z"}
```

校验约定：`step` 严格递增；每个工具调用事件后跟一个对应 `result`；`budget_left` 非负；日志内不得出现密钥、手机号等敏感信息（用占位符）。

## A.5 正文/实验契约速查

- 章文件：`docs/volumes/vNN/chMM.md`（0.1/1.3/4.4/5.1/8.1 样章在 `docs/samples/`）；10 个固定 H2；禁止未核实占位符与空引用。
- Lab 输出：`outputs/vNN/chMM.json`，顶层含 `chapter`、`seed`、`config`、`metrics`、`assertions`、`runtime_sec`，可选 `figures`；同章多 Lab 用 `chMM_<lab>.json`。
- 断言项：`{name, expected, actual, passed}`；正文数字必须与 JSON 一致，正文引用写字段名。
- 证据指针：`<repo-relative-path>#<字段或小节>`（如 `outputs/v09/ch03.json#pass_at_1`），9.6 自评表强制校验可打开。
- 图片只允许仓库脚本生成的 SVG；AI 生成图不作为数据图或论文证据。
