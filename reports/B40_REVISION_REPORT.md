# B40 稳定复现与导航报告（全 68 章 Lab ×2 复跑 + 锚点台账 + 附录 I 索引 + 字数回压）

> 日期：2026-12-25｜范围：全 68 个章 Lab 独立进程 ×2 复跑审计、首轮 10 个失败项修复、锚点可验证等级台账、附录 I 难度/用时索引与 67 章反向导航、2.5 字数回压、3.6 长段压缩、数据边界声明、附录元数据与 README｜前置：B27–B39｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. B40 口径与改动总览

按用户 B39 锁定口径继续：**可使用开源数据集；只有 CPU，无 GPU/集群/通信实测不计入指标；同机稳定复现即可，但要能稳定复现；14 条前沿锚点进 Lab；补足跨章综合题；吸收其他专家意见**。B40 不再新增章节，重点是把 B39 专家指出的“复跑只覆盖 9/68 个章 Lab、锚点缺等级台账、附录 I 缺难度/导航、2.5 仍 8,974、3.6 长段、数据边界未写、`finalize_docs.py` 会重置 README”逐项落地。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 全 68 章复跑 | `tools/repro_audit.py` 重写为 v2：自动发现 68 个章 Lab，`--all-chapter`/`--only`/`--max-runtime`/`--out`/`--scope`；按 baseline runtime 分快批 58 + 慢批 10 | **68/68 章 Lab、136/136 次独立进程运行通过、零 mismatch（rtol=1e-6/atol=1e-9）、JSON/SVG 字节恢复**；快批 `repro_b40_fast.json`、慢批 `repro_b40_slow.json` |
| 首轮失败修复 | 首次快批 10 个目标不通过 + 慢批首次并发超时/吞吐字段失败，逐项定位 | 4 个时间/延迟/RSS 观测字段→忽略 token；5.1 硬件标定→`_project_5_1` 结构投影；2.6 DDP 参考→单线程；3.4/3.5/4.1/4.7/7.4 过时数值→固定单线程/刷新 JSON 与正文；1.6 `tokens_per_sec`→忽略；超时捕获为单目标失败 |
| 锚点台账 | 新增 `tools/build_anchor_levels.py`，输出 `outputs/vApp/anchor_verification_levels.json` 与 `frontier/ANCHOR_LEVELS.md` | 134 条锚点：12 条 `cpu_mechanism_probe` + 2 条 `analytic_probe_no_hardware`（3.6，不计硬件证据）+ 120 条 `literature_anchor_not_in_lab`；66 章有锚点（0.1 无） |
| 附录 I 导航 | 静态附录 I 增加“作者自评难度/建议用时索引”；62 篇正文 + 5 个样章末尾增加反向导航，不改 H2 | 20 题索引（★★/★★★、25–50 分钟）+ 67 章“见附录 I（I.x.1、I.x.2）”；题面/详解/涉及章节仍 20/20/20 |
| 字数与编辑 | 2.5 从 8,974 回压到 8,800；3.6 两段长段落压缩到 8,649；同步 3.4/3.5/4.1/4.7/7.4 与 2.6 的过时数值 | 2.5=8,800、3.6=8,649、3.5=8,990、4.7=8,016；全库 67/67 篇 ≥8,000、below=0 |
| 边界/元数据 | 数据 README 增“用途与边界（B40 补充）”；`build_appendices.py` 登记静态 I；README 警告 `finalize_docs.py` | 明确未做全量 PII/毒性/版权/法务审核；`appendices.json` 为 `appendix: "A-I"` + `static_appendices` 20 题；README 标 B40 |
| 文档/测试 | 新增 `tests/test_b40_repro_navigation.py` 5 项；更新 README、契约/模式文档、测试与 B40 报告 | `pytest` 301 passed（40 文件）；JSON 99 个、SVG 76 个；B40 十专家模拟 9.11/10（B39 8.89） |

**未改动冻结口径**：B37 七个章 Lab 的 `outputs/v0X/chXX.json` 与 SVG 均按字节恢复（除 B40 为修正过时冻结基线而主动重冻的 3.4/3.5/4.1/4.7/7.4 与 2.6 六份 JSON，其数值变更在下表列明）；3.6 主 JSON 仍为 peak 标定 headline；`outputs/vApp/repro_b37.json` 与 `repro_b39.json` 保留为历史记录，B38/B39 回归测试继续依赖。

## 2. 全 68 章 Lab 独立进程复跑审计（v2）

### 2.1 工具改动

- **自动发现**：`discover_chapter_targets()` 从 `labs/vXX/ch*.py` 的 `write_json`、JSON 字面量、文件名推导出全部 68 个章 Lab 目标及各自输出 JSON/图；不再手写目标清单。
- **筛选参数**：`--all-chapter` + `--max-runtime 10` 选快批 58 个；慢批 10 个用 `--only` 显式列出；默认不带参数仍跑 B39 九目标并写 `repro_b39.json`，保持历史兼容。
- **比较口径**：忽略所有时间/吞吐/延迟/RSS 观测字段（`runtime`、`elapsed`、`timing`、`wall_clock`、`wallclock`、`duration`、`latency`、`p50_ms`、`p95_ms`、`forward_ms`、`tpot_ms`、`rss_delta`、`peak_mem_mb`、`tokens_per_sec`）；浮点 `rtol=1e-6, atol=1e-9`；3.6 只比硬件无关字段；5.1 另做 `_project_5_1` 结构投影（参数、KV 字节、AI、bound/sweep 结构、断言名/结果），不比较 CPU 带宽/FLOPs 标定与派生耗时。
- **鲁棒性**：每次运行前后按字节保存/恢复 JSON 与 SVG；`subprocess.TimeoutExpired` 现在被捕获为单目标失败记录（不再中断整批，B40 慢批首次并发超时暴露并修复）。
- **报告 schema**：`llmbook.repro_audit.v2`，写入 `comparison_policy`（含忽略 token 清单与 3.6/5.1 说明）。

### 2.2 首轮快批 10 个失败：现象、归因、修复

| 目标 | 首轮现象（旧冻结 → 复跑） | 归因 | 处理与结果 |
|---|---|---|---|
| `v01/ch07_decoding` | `elapsed_ms_total` 不同；语义字段一致 | 墙钟字段 | 忽略 `elapsed`；重测通过 |
| `v05/ch06_edge` | `forward_ms`、`tpot_ms_proxy`、`peak_mem_mb`/`rss_delta_mb` 不同 | 计时/RSS 观测 | 忽略对应 token；重测通过 |
| `v06/ch03_vector_index` | `p50_ms`/`p95_ms` 延迟不同 | 延迟观测 | 忽略 latency/p50_ms/p95_ms；重测通过 |
| `v05/ch01_inference` | `ridge_point`、带宽/FLOPs、`ttft_ms_est`/`tpot_ms_est`/`tokens_per_s_est`/`tiny_prefill_measured_ms` 等大范围变化 | CPU 标定随负载变化，派生时间不可逐次对拍 | 加 `_project_5_1` 只比较结构字段；重测通过 |
| `v02/ch06_distributed` | DDP `ddp_grad_max_diff` 1.118e-08→1.490e-08，`assertions[5].detail` 字符串变 | 参考单进程未固定线程，父进程多线程 BLAS 与 worker 单线程归约顺序不同 | `_single_process_reference()` 加 `torch.set_num_threads(1)`；重冻 JSON，2.6/API/OUTPUT_SCHEMA 同步 1.490e-08；重测通过 |
| `v03/ch04_quantization` | GPTQ 测试输出 MSE 1.586438→1.583016、权重 MSE 0.017140→0.017091、structured `max_abs_err` 6.914398→6.914722 | BLAS 线程数导致 Cholesky/量化边界抖动；冻结 JSON 为旧线程结果 | Lab 加 `torch.set_num_threads(1)`；重冻 JSON；3.4 正文、API_CONTRACT、ERRATA、OUTPUT_SCHEMA、`test_v03_outputs.py` 同步 1.58302/0.017091/6.915；重测通过 |
| `v03/ch05_distill_prune` | 教师 0.116110→0.113140、蒸馏 0.116862→0.114154、剪后 0.136222→0.130548、恢复 0.117730→0.114992 | 同上（线程归约影响训练/剪枝） | Lab 加 `torch.set_num_threads(1)`；重冻 JSON；3.5 正文/API/OUTPUT_SCHEMA 同步；重测通过 |
| `v04/ch01_sft` | `response_loss_end` 0.160111→0.163504、`response_nll` 0.660863→0.661138；`exact_match` 仍 0.55 | 同上 | Lab 加 `torch.set_num_threads(1)`；重冻 JSON；4.1 正文同步 0.1635/0.6611；重测通过 |
| `v04/ch07_peft_lora` | `lora_scan[*].merge_max_diff` 1.14e-05→1.53e-05 | 同上（ULP 级） | Lab 加 `torch.set_num_threads(1)`；重冻 JSON；4.7 正文同步 1.53e-05；重测通过 |
| `v07/ch04_generation` | `fm_loss_last` 0.216084→0.218654；`step_sweep` 2/4/8/16 步距离/方差整体略移 | Lab 已单线程，冻结 JSON 为旧代码结果 | 重冻 JSON；7.4 正文的 fm_loss、序列、扫描表、断言读法同步（0.2187、0.1700→0.0902 等）；重测通过 |

慢批首次运行时还暴露两个问题并已处理：① `v01/ch06_train_gpt` 的 `tokens_per_sec` 是墙钟吞吐，首次对拍失败；忽略 `tokens_per_sec` 后通过（48.2 s / 2 次）。② 慢批与快批并发时 `v02/ch03_mix` 在 300 s 超时并把整批中断；改为串行、`--timeout 600` 并把 `TimeoutExpired` 捕获为单目标失败记录，修复后 10/10 通过。首批失败未被隐藏，均在 B40 报告中列出。

慢批首轮另暴露 4 个不通过项，也已逐项归因并修复，最终复跑 10/10：`v09/ch03_codesandbox` 的断言字符串含 `runtime=xx s` 墙钟值，已在 `_skip_runtime` 中用正则归一化；`v04/ch04_rlvr`、`v08/ch04_interp`、`v08/ch06_privacy` 的冻结 JSON 过时（同一新代码 fresh-vs-fresh 复跑为 0 差异，旧冻结 JSON 与新跑有差异），已按新值重冻 JSON，并同步 4.4、8.4、8.6 正文数值。慢批首次结果快照与归因均保留在报告中，不隐藏首轮失败。

### 2.3 最终复跑结果

**快批（58 目标 ×2 次）**：`outputs/vApp/repro_b40_fast.json`，`all_ok=true`，116 次运行、累计 552 条断言全部通过、mismatch=0、原产物字节恢复。快批 8 个目标存在容差内微差（`max_abs_diff>0`），最大绝对差为 `v04/ch03_dpo` 的 1.9e-6；除 `v01/ch03_attention` 一个近零字段（abs≈4.3e-11、rel≈0.269，按 abs 容差通过）外，其余 `max_rel_diff` 最大约 9.45e-7，均在 rtol=1e-6/atol=1e-9 内；其余字段逐值一致。报告不把它说成逐字节数值相等。

**慢批（10 目标 ×2 次）**：`outputs/vApp/repro_b40_slow.json`，`all_ok=true`。

| 目标 | 输出 JSON | 两次运行 wall（秒） | 断言数 | mismatch | JSON/SVG 字节恢复 |
|---|---|---:|---:|---:|---|
| `v01/ch06_train_gpt` | `outputs/v01/ch06.json` | 25.7 / 22.5 | 8 | 0 | 是 |
| `v02/ch02_dedup` | `outputs/v02/ch02.json` | 19.6 / 19.4 | 7 | 0 | 是 |
| `v02/ch03_mix` | `outputs/v02/ch03.json` | 28.7 / 26.7 | 6 | 0 | 是 |
| `v02/ch05_stability` | `outputs/v02/ch05.json` | 20.5 / 18.3 | 6 | 0 | 是 |
| `v02/ch08_longctx` | `outputs/v02/ch08.json` | 42.7 / 40.2 | 5 | 0 | 是 |
| `v04/ch04_rlvr` | `outputs/v04/ch04_rlvr.json` | 23.6 / 21.6 | 7 | 0 | 是 |
| `v08/ch04_interp` | `outputs/v08/ch04.json` | 22.5 / 23.1 | 4 | 0 | 是 |
| `v08/ch06_privacy` | `outputs/v08/ch06.json` | 19.1 / 17.4 | 4 | 0 | 是 |
| `v09/ch03_codesandbox` | `outputs/v09/ch03.json` | 25.5 / 25.9 | 4 | 0 | 是 |
| `v09/ch06_repro` | `outputs/v09/ch06.json` | 25.7 / 25.0 | 4 | 0 | 是 |

- 快批 58 + 慢批 10 = **68/68 章 Lab**；连同 B39 的 2 个扩展目标（开放数据 Lab、14 锚点探针）共 **70 目标 / 140 次运行**，全部通过、零 mismatch、字节恢复。
- 边界：这是同一台云主机、同一执行者；5.1/3.6 的硬件标定字段与 1.7/5.6/6.3/1.6 的延迟/吞吐/RSS 字段不参与语义对拍，单列为观测值；不替代第三方/异构环境复跑。

## 3. 锚点可验证等级台账

工具：`python tools/build_anchor_levels.py`，输出 `outputs/vApp/anchor_verification_levels.json` 与 `frontier/ANCHOR_LEVELS.md`。台账从 `frontier/anchors.yaml` 与 B39 探针 JSON 推导，避免手工重复录入：

| 等级 | 数量 | 含义 |
|---|---:|---|
| `cpu_mechanism_probe` | 12 | 已进 B39 CPU Lab 的机制探针，只验证机制切面，不声称论文全量复现 |
| `analytic_probe_no_hardware` | 2 | 3.6 的 `lv2026rooflinecomm`、`singhania2026parallelism`，解析模型，不含 GPU/通信实测 |
| `literature_anchor_not_in_lab` | 120 | 目前仅为论文地图/正文锚点，`probe_json=null`，下一步需逐条分诊 |
| 合计 | 134 | 覆盖 66 章（0.1 基础章无锚点） |

- 每条记录含 `chapter`、`anchor_id`、`title`、`level`、`probe_json`、`boundary`；66 章中 7 章有已进 Lab 锚点（2.4/2.5/2.7/2.8/3.2/3.3/3.6），其余 59 章锚点全为文献级。
- 台账的诚实边界：`14/134` 已进 Lab（10.4%），其中 12 条 CPU 机制 + 2 条解析；**不把 120 条未进 Lab 锚点写成已验证**，也不为覆盖率硬造探针。

## 4. 附录 I 索引、反向导航与字数回压

### 4.1 附录 I 难度/用时索引与章节反向导航

- `docs/appendices/I_cross_chapter_problems.md` 新增“## 难度与建议用时索引（作者自评，非外部实测）”：20 题逐题给 ★★/★★★ 与 25–50 分钟建议用时；明确“作者自评，尚未做外部试读标定”。附录 I 现 43,447 字符（598 行），20 题/20 详解/20 处“涉及章节”保持不变。
- 62 篇正文 + 5 个样章（共 67 个章节文件）末尾新增 `> 跨章综合题：见附录 I（...）卷 x 的两道综合题（I.x.1、I.x.2）。`；不改任何 H2、不改章内 10 题/10 详解结构，`lint_chapters.py` 仍 6/6。

### 4.2 字数回压与边界观察

| 章节 | B39 中文字符 | B40 中文字符 | 说明 |
|---|---:|---:|---|
| 2.5 | 8,974 | **8,800** | 回压到上沿内；保留 4.2502、4.3035、4.3961、42.25、53.47 等 B39 读数；B37 测试仍过 |
| 3.6 | 8,849 | **8,649** | 压缩“为什么训练 compute-bound 而 decode 穿越”与“重计算”两段（CJK 约 −200）；仍 ≥B38 的 8,500 门槛 |
| 3.5 | — | 8,990 | 因刷新数值的句子接近 9,000 上沿，列为 B41 编辑红线 |
| 4.7 | — | 8,016 | 接近 8,000 下沿，列为 B41 编辑红线 |

全库 `audit_depth.py`：67/67 篇 ≥8,000，`below=0`（无低于目标的章）。3.4/3.5/4.1/4.7/7.4 与 2.6 的正文数值已与重冻 JSON 对齐（见 2.2 表）。

### 4.3 数据边界、附录元数据与 README

- `data/open/wikitext2/README.md` 新增“用途与边界（B40 补充）”：仅用于离线 CPU 教学 Lab；**未做全量 PII、毒性、偏见、版权逐条扫描或法务级许可审核**；节选可能含人名/争议表述/攻击性语言；再分发需保留来源、节选 SHA-256、CC BY-SA 3.0 署名与相同方式共享并自行完成合规复核。
- `tools/build_appendices.py` 现把静态 I 登记进 `outputs/vApp/appendices.json`（`appendix: "A-I"`、`static_appendices: [{path, chars, lines, static: true, questions: 20}]`），并新增 `static_appendix_i_present` 断言；重跑该脚本只重写 A–G，不覆盖 I。
- `README.md` 标 B40，更新 99 JSON、76 SVG、40 测试文件、70 目标/140 次运行、锚点台账与 B40 复跑命令；在快速开始明确警告：**不要运行 `tools/finalize_docs.py`**（会重置 README 到旧生成段并覆盖 B40 更新；确需运行先备份）。

## 5. 门禁与验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | 67/67 篇 ≥8,000 中文字符，**below=0**；2.5=8,800、3.6=8,649、3.5=8,990、4.7=8,016 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、619 题、134 锚点、133 作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 8/8；静态 I 20 题登记；附录 I 不被覆盖 |
| `python -m pytest -q` | **301 passed**, 2 warnings（40 个测试文件；B40 新增 `test_b40_repro_navigation.py` 5 项） |
| 快批复跑 | `repro_b40_fast.json`：58/58 目标、116/116 次运行、552 条断言通过、零 mismatch、字节恢复 |
| 慢批复跑 | `repro_b40_slow.json`：10/10 目标、20/20 次运行通过、零 mismatch、字节恢复 |
| 锚点台账 | `build_anchor_levels.py`：134 条 = 12 CPU 机制 + 2 解析 + 120 文献；66 章有锚点；台账 MD/JSON 齐 |
| 附录 I / 导航 | I 43,447 字符、20 题/20 详解/20 涉及章节；67/67 章节末尾有反向导航且无 `。 >` 粘连 |
| 交付物计数 | `outputs/` 99 个 JSON、`plots/` 76 个 SVG、`tests/` 40 个测试文件；README/数据 README/契约/模式文档已同步 |

## 6. 第十六轮十专家复评摘要（模拟评审，不是真实同行评审）

| 专家视角 | B39 | B40 | 主要变化 |
|---|---:|---:|---|
| 课程设计与教材结构 | 9.0 | 9.25 | 附录 I 难度/用时索引 + 67 章反向导航，不改 H2 |
| LLM 预训练与优化 | 8.7 | 8.85 | 2.5 回压 8,800；3.6 长段压缩；仍小模型单 seed |
| 数据工程 | 8.8 | 8.95 | 数据 README 明确未做全量 PII/毒性/法务审核；仍单公开集 |
| 推理与解码 | 8.7 | 8.85 | 5.1 只比硬件无关结构字段；仍无 GPU/真实 kernel |
| 系统与架构 | 8.9 | 9.00 | 68 章 Lab 复跑覆盖 + 5.1 投影；120 锚点未进 Lab |
| 评测与可复现 | 9.0 | 9.45 | 68/68×2、零 mismatch、字节恢复、超时捕获；仍同机同执行者 |
| 教材编辑 | 8.8 | 9.15 | 2.5/3.6 压缩、6 份数值漂移修复、README 警示；3.5/4.7 贴近字数边界 |
| 学术前沿与证据 | 9.1 | 9.20 | 134 锚点三级台账；120 条仍未验证 |
| 习题与认知负荷 | 9.0 | 9.15 | 难度/用时索引 + 反向导航；无外部试做 |
| 形式与一致性 | 8.9 | 9.25 | 40 测试文件/301 项、99 JSON、76 SVG、appendices A–I；SHA 已生成并写入 `B40_DELIVERY_SHA256.txt` |

**十专家模拟均分 9.11/10**（B39 为 8.89，提升约 0.22）。**仍远未达到 9.9，不得对外宣称 9.9**。主要剩余差距：① 120/134 条锚点仍为文献锚点，14 条探针仅机制切面；② 全 68 Lab 复跑为同一云主机/同一执行者，且 5.1/3.6 标定字段与时间/RSS 字段被投影或忽略；③ 2.5 已到 8,800 上沿、3.5 8,990/4.7 8,016 贴近边界；④ 附录 I 难度/用时为作者自评，无外部试做；⑤ JSON→正文一致性仍靠人工，复跑暴露 5 处过时数值；⑥ 模拟评审非真实同行评审。

## 7. 下一步建议

1. **锚点分诊**：给 120 条文献锚点逐条标“可 CPU 最小验证 / 需领域数据 / 需真实硬件”，优先挑 5–10 条可验证项补探针；不要为覆盖率硬造。
2. **一致性门禁**：加一个“正文关键数字从 JSON 自动抽取比对”的轻量脚本/测试，防止 3.4/3.5 这类冻结 JSON 与正文漂移再次发生。
3. **外部试做**：找 3–5 名目标读者试做附录 I 的 4–6 题，回填真实用时/错误点；未做前保持“作者自评”。
4. **字数红线**：3.5 不超过 9,000、4.7 不低于 8,000；2.5 若再加内容先删同等中文句数。
5. 目标 9.9 保持不变；每轮按现有证据重新打分，不凑分、不把模拟评审写成真实同行评审。