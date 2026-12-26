# 卷 5 综合项目：mini 推理服务方案

以 CPU 可验证的模型整合单请求估算、投机解码、调度、并行通信、成本容量与压测；rubric 5/5（score 1.0）。

![项目总览](overview.svg)

## 1. 单请求与瓶颈

1.18M 参数模型权重 2.35 MB、KV 640 KB（B=1）；prefill=compute、decode=memory；估算 TTFT 6.92 ms、TPOT 0.284 ms（仅估算，不含排队）。

## 2. 投机解码

最优配置 m=8、blend=0.9：单 token 接受率 0.963，理论/模拟加速 3.54×/3.53×。加速取决于接受率、m 与草稿成本，分布失配时可能变慢。

## 3. 调度与并行

高负载 3.2 req/s 下 continuous batching 将平均 TTFT 289.3→99.2 ms、p99 577.5→223.2 ms，吞吐提升 2.22×；并行账本区分 TP 通信（每步 11.01 MB）与 KV 迁移（44.04 MB）。

## 4. 成本与容量

同等预算下 compiled_batch32 成本 $0.00024/1k tokens 最低；到达率 4.0 峰值需 15 副本；3 副本欠配置时 SLO met=False，不能按名义吞吐排班。

## Rubric 核对

| 编号 | 标准 | 结果 | 说明 |
|---|---|---|---|
| R1 | 单请求延迟/显存估算区分 prefill 与 decode 的瓶颈 | 通过 | 参数量 1,176,704、权重 2.35 MB、KV cache 640 KB；prefill 瓶颈=compute、decode 瓶颈=memory；ridge=10.04 FLOP/byte；TTFT≈6.92 ms、TPOT≈0.284 ms。 |
| R2 | 投机解码给出接受率-加速比曲线，记录理论/模拟/经验三种口径 | 通过 | 最优 m=8（gap=close, blend=0.9）：单 token 接受 0.963、全链 0.740、经验接受率 0.846；理论加速 3.54×、模拟 3.53×；草稿模型成本/分布失配是外推边界。 |
| R3 | 高负载下 continuous batching 的 TTFT/吞吐/利用率优于 static，并保留抢占记录 | 通过 | 到达率 3.2 时 static TTFT mean/p99 289.3/577.5 ms，continuous 99.2/223.2 ms；吞吐 3.04→6.75 tokens/s（2.22×），利用率 0.39→0.86；preemptions static/continuous=0/0。 |
| R4 | 并行通信账区分 TP/PP/副本的显存、效率代理与通信量 | 通过 | 48 层 4.83B 模型：TP2/PP2 单副本显存 5.03/4.93 GB、效率代理 0.999/0.750；world8 TP 每步通信 11.01 MB；KV 迁移携带 44.04 MB（单副本的 7 倍）。 |
| R5 | 成本/容量把失败重试、有效 token 与 SLO 欠配置纳入，不只看名义吞吐 | 通过 | 最低成本配置 compiled_batch32 $0.00024/1k tokens（成功率 0.99），最差 fp16_batch8_no_quant $0.00081；容量表满载利用率 0.67；欠配置（3 副本 vs 需 15）SLO met=False；小模型压测峰值内存 10.78 MB、TPOT 代理 8.54 ms。 |
