# 卷 5 前沿快照（v2.3）— 推理与部署

## 版头

- 截至日期：2026-12
- 负责人：卷 5 责任人（B9 负责 5.1，B12 负责 5.2–5.6 由主笔执行）
- 上次更新：2026-12-25
- 下次复核：2027-03-31
- 版次冻结日 F：终审后填

## 近 18 个月关键进展

- 5.1 已登记 3 条锚点：`li2026atrium`（B，2026-12-23）、`behnam2026bridgekv`（B，2026-11-09）、`aws2026elasticache`（C，2026-11-18）。主题：KV cache 管理从容量公式走向 agentic 会话命中率、异构 KV 翻译与分布式缓存层级。
- 5.2 已登记 2 条锚点：`kumar2026specspec`（B，2026-03-03，对草稿过程再做投机）、`xia2026relaxedspec`（B，2026-07-09，放宽无损约束的训练-free 变体）。主题：从“单层草稿-验证加速比”转向嵌套投机与分布偏移权衡。
- 5.3 已登记 2 条锚点：`zhou2026servingoptim`（B，2026-05-02，主张服务调度数学优化）、`masood2026rapidserve`（B，2026-01-16，GPU 内 P/D 分离）。主题：连续批处理成为默认后，研究焦点转向 P/D 资源分离与调度优化基础。
- 5.4 已登记 2 条锚点：`eldenk2026uniference`（B，2026-03-27，分布式推理离散事件仿真）、`zhang2026basiskv`（B，2026-11-02，KV 压缩联合通信与路由）。主题：用可复现模拟研究张量/流水并行与 KV 传输，而非依赖多机实测。
- 5.5 已登记 2 条锚点：`jiang2026kvsurvey`（B，2026-07-09，系统感知 KV 优化综述）、`hua2026evoserve`（B，2026-12-16，持续演化服务配置）。主题：部署从静态容量估算走向 KV 基础设施与成本-时延-质量联合监控。
- 5.6 已登记 2 条锚点：`zou2026enerinfer`（B，2026-06-22，端侧能耗与热约束）、`liu2026leanstream`（B，2026-09-02，端侧推测-精炼流式执行）。主题：端侧瓶颈从“能否跑”转向 DRAM 分层、能耗/热与隐私回退。

## 3 个争议

1. KV 缓存的管理目标：最大化命中率还是最小化显存占用？`Atrium` 强调 agentic 会话的命中率，传统 paged KV 更关注块利用率与显存上限。
2. prefill 与 decode 是否必须同一模型：`BridgeKV` 用 KV 翻译把大模型 prefill 与小模型 decode 拼接，挑战“同一模型两阶段”的成本口径。
3. 投机解码的“无损”是否不可让步：`xia2026relaxedspec` 等放宽分布一致性换取吞吐，与 5.2 的拒绝采样保分布形成直接张力；工程上接受率数字与真实用户体验的分歧也需报告。

## 2 个可能被推翻的判断

1. 判断：投机解码只用“单步接受率 × 候选长度”即可选型。｜依据：本章 `expected_speedup` 与 m 扫描显示候选过长和草稿差距会令加速比回落。｜推翻信号：嵌套投机或树形验证把草稿生成本身的串行瓶颈消掉，使 `kumar2026specspec` 一类方案成为默认实现。｜若推翻修改：5.2 保留接受率推导，新增嵌套/树形验证成本模型与端到端实测口径。
2. 判断：continuous batching 在高负载下总优于 static，且利用率越高越好。｜依据：本章离散事件模拟器在 λ=3.2 时 continuous 的 TTFT p99 与利用率均更优。｜推翻信号：实际引擎中 P/D 分离或 chunked prefill 令“连续批处理”不再是关键变量，或高利用率引发 SLO 违约。｜若推翻修改：5.3 增加 P/D 分离与 chunked prefill 模拟器分支，并把 SLO 违约率列为主指标。

## 观察项（未核验）

- FastKV（ACL Findings 2026）、TileKV（arXiv:2612.12029）、BraidKV（arXiv:2612.16196）、ELIAS（arXiv:2612.13901，边缘-云协同自适应投机）、EdgeVisor（arXiv:2612.08632，移动端协同推理）：下轮刷新候选，不进正文结论。
- 安全侧：Secure Speculative Decoding（arXiv:2610.08678）提示草稿-验证可能改变侧信道暴露面，本章未展开，留待卷 9 安全部署复核。

## 豁免说明

本卷 5.1 为 required、C 类（含 1 条 C 级官方工程报告）。5.2–5.6 均为 B 类 required，每章 2 条 B 级预印本锚点，无豁免章；所有锚点均在 18 个月窗口内且每章至少 1 条在 12 个月窗口内。

## 本卷学生延伸阅读 3–5 条

1. Kwon et al. (2023), *Efficient Memory Management for Large Language Model Serving with PagedAttention*.
2. Leviathan et al. (2023), *Fast Inference from Transformers via Speculative Decoding*；Chen et al. (2023), *Accelerating Large Language Model Decoding with Speculative Sampling*.
3. Zheng et al. (2023), *SGLang: Efficient Execution of Structured Language Model Programs*.
4. Li et al. (2026), *Atrium*；Behnam et al. (2026), *BridgeKV*（前沿锚点）。
5. Kumar et al. (2026), *Speculative Speculative Decoding*；Jiang et al. (2026), *A Survey on System-Aware KV Cache Optimization*（前沿锚点）。