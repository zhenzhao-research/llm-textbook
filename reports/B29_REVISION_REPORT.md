# B29 正文扩写报告（卷 5 全部完成）

> 日期：2026-12-25｜范围：5.1–5.6｜前置：B27/B28 已完成卷 4 全部八章

## 1. 本批改动

B29 将卷 5 六章全部从 B26 精要稿（约 1 千中文字符）改写为完整修订正文，全部达到 8,000 中文字符目标。

| 章节 | 文件 | 中文字符 | 主要补充 |
|---|---|---:|---|
| 5.1 推理数学与瓶颈 | `docs/samples/v05_ch01_inference_math.md` | 8,036 | KV 容量与 GQA/MLA 变体、prefill/decode FLOPs 手算、算术强度/脊点、GQA 长上下文联合算例、TTFT/TPOT/吞吐与扫描表解释、修正与 `outputs/v05/ch01.json` 一致的实测读数、CPU 误差分解、报告清单、习题详解 |
| 5.2 解码加速 | `docs/volumes/v05/ch02.md` | 8,002 | 拒绝采样保分布严格推导、整链期望产出 \(\sum_{i=0}^m\alpha^i\)、最优候选长度差分、树状候选、批处理影响、与早退出/MTP 的边界、数值例、Lab 12 行网格与断言解释、习题详解 |
| 5.3 服务系统与调度 | `docs/volumes/v05/ch03.md` | 8,001 | M/M/1 与 Little 定律、静态 vs 连续批处理时间线手算、PagedAttention 分块与碎片、prefix caching、chunked prefill、PD 分离、抢占与公平性、模拟器状态机、8 行策略表读数与非单调解释、M/G/1 对照、副本路由、评估方案、习题详解 |
| 5.4 分布式推理 | `docs/volumes/v05/ch04.md` | 8,000 | TP all-reduce 公式与 11,010,048 字节手算、PP 气泡与效率代理、EP 路由通信、多副本 KV 传输、组合选型与 70B 算例、推理 vs 训练并行五点差异、通信字节到毫秒换算、评审清单、9 行策略表与断言解释、习题详解 |
| 5.5 部署与运维 | `docs/volumes/v05/ch05.md` | 8,003 | 含成功率/重试/闲置的单位 token 成本公式、4 行成本表逐项手算、峰值负载与副本数公式、4 档容量表与过载示例、三种引擎设计取向、量化/编译权衡、四层监控与 5.1 口径对齐、灰度/压测/复盘模板、成本敏感度、上线评审十问、习题详解 |
| 5.6 端侧与私有化 | `docs/volumes/v05/ch06.md` | 8,000 | 权重+KV+激活+运行时预算、4 组 1.5B/7B×4-bit/FP16 配置手算、端侧带宽/功耗/热约束、端侧 vs 服务端目标、私有化合规四维与云边混合、量化格式与按需下载、端云分流定量框架、私有化运维验收、质量—延迟—内存联合评测、Lab 10 行读数与断言解释、习题详解 |

## 2. 关键 Lab 读数已写入正文

- 5.1：`params=1,176,704`、`weights_bytes=2,353,408`、`kv_cache_bytes=655,360`、`prefill_flops=736,690,176`、`decode_flops_per_step=2,353,408`、`mem_read_per_step=3,008,768`、`ai_prefill=281.66`、`ai_decode=0.782`、`ridge_point=10.04`、`ttft_ms_est=6.918`、`tpot_ms_est=0.284`、`tokens_per_s_est=2551.68`、合成小模型实测 4.116 ms、误差 68.07%。
- 5.2：`close` 单步接受率 0.9630；m=1/2/4/8 的 `full_chain_accept=0.9630/0.9274/0.8601/0.7398`、`expected_tokens=1.963/2.890/4.644/7.778`、`theoretical_speedup=1.707/2.223/2.902/3.535`、`simulated_speedup=1.708/2.226/2.899/3.532`；`far m=8` 回落至 1.732；`distribution_tv_distance=0.01118`。
- 5.3：high_load `static` TTFT 均值 289.27、P99 577.47、TPOT 5.625、吞吐 3.045、利用率 0.389；`continuous` 均值 99.17、P99 223.19、TPOT 1.0、吞吐 6.753、利用率 0.863；4/4 断言通过。
- 5.4：TP world8 `activation_bytes=65,536`、`allreduce_per_layer=114,688`、`comm_bytes_per_step=11,010,048`；显存 TP/PP/replica 在 world8 为 1.402/1.3054/9.8632 GB；效率代理 0.9910/0.5623/1.0；KV 传输 44,040,192 字节、比例 7.0。
- 5.5：24h×2 元=48 元；`fp16_batch8` 有效 token 66,409,411.76、单位成本 0.00072279；`int8_batch16` 0.00036870；`compiled_batch32` 0.00023616；`no_quant` 重试率 0.15 时 0.00081491；峰值 4.0 负载 10.0 需 15 副本，3 副本时利用率 3.333、`slo_met=False`。
- 5.6：ctx 32/128/512 的 `kv_bytes=4,096/16,384/65,536`（总比 16）、`forward_ms=0.561/2.383/8.541`、`budget_total_mb=8.7213/8.7336/8.7827`、`peak_mem_mb=10.7213/10.7336/10.7827`；7B×4-bit 总 4.1711 GB 可装 8 GB，7B×FP16 总 14.6711 GB 不可装。

## 3. 验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | 67 篇中 17 篇 ≥8,000 中文字符，50 篇待扩写 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550 |
| `python tools/build_appendices.py` | 67 章、421 题、134 锚点、133 唯一作品、133 BibTeX、dup=0、gaps=[]、assertions 7/7 |
| `python -m pytest -q` | 269 passed, 2 warnings |

测试与工具更新：
- 新增 `tests/test_b29_depth_progress.py`，断言卷 5 六章（含 5.1 样章）≥8,000 中文字符并保留核心节。
- `tests/test_b26_revision_quality.py` 允许 B29 修订标签与编号式 `1. ★` 习题格式，保持 42 章修订清单。
- `tools/build_appendices.py` 的 `parse_exercises` 支持编号式星级习题，并将 `**详解**：` 作为答案解析分隔符；习题索引从 402 增至 421 条。

## 4. 仍未达标与下一步

1. 全库仍有 50/67 篇低于 8,000 中文字符；第五轮十专家复评均分 6.4/10，仍未达到 9.9。
2. 下一批（B30）建议从卷 6 开始（6.1–6.7 七章），按推导—手算例—Lab 读数解释—误区—习题详解结构补齐。
3. 5.4、5.6 恰好 8,000 字，5.2/5.3/5.5 仅超 1–3 字，后续编辑须保持字数回归测试，避免压缩正文。