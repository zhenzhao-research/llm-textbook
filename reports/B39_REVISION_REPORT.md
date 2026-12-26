# B39 广度证据补充报告（开放数据 + 14 锚点进 Lab + 跨章综合题 + 3.6 median 敏感性 + 扩容复跑）

> 日期：2026-12-25｜范围：WikiText-2 公开数据 Lab、14 条前沿锚点 CPU 探针、附录 I 的 20 道跨章综合题、3.6 七轮 median 口径敏感性、9 个目标的独立进程复跑审计｜前置：B27–B38｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. B39 口径与改动总览

按用户 B39 锁定口径执行：**可使用开源数据集；项目只有 CPU，无 GPU/集群/通信实测不再计入指标；同机稳定复现即可；14 条前沿锚点必须进入 Lab；补足跨章综合题；并尽量吸收其他专家意见（3.6 median 口径敏感性、稳定复跑扩容）**。本批不做新章扩写，而是把 B38 复评中“只能在真实语料上做、可在 CPU 复现、属于教材结构缺口”的意见落到可复核文件。

| 方向 | 落地内容 | 关键结果 |
|---|---|---|
| 开放数据 | 新增 `labs/v02/open_wikitext.py`，在 WikiText-2 前 8,000 行（2,354,946 字符，CC BY-SA 3.0）上复核 2.4/2.5/2.8 三个目标 | 6/6 断言通过，`runtime_sec=49.276`，输出 `outputs/v02/open_wikitext.json` 与 `plots/v02_open_wikitext.svg`；真实文本读数已写入三章正文 |
| 前沿锚点进 Lab | 新增 `labs/frontier/b37_anchor_probes.py`，为七章共 14 条锚点各做一个 CPU 最小探针 | 14 探针、42/42 断言通过，`runtime_sec=0.305`，输出 `outputs/vApp/b37_anchor_probes.json`；每个探针带 `boundary`“只测机制切面” |
| 跨章综合题 | 新增静态附录 `docs/appendices/I_cross_chapter_problems.md`，10 卷×2 题共 20 题，每题含涉及章节、详解与边界 | 42,290 字符（15,033 中文字符），20 题/20 详解/20 处“涉及章节”；不改各章 10 题/10 详解布局 |
| 3.6 median 敏感性 | 新增 `tools/calib_median_sensitivity.py`，区分单次冻结 median 与 7 轮 median-per-round | `outputs/v03/ch06_calibration_sensitivity.json`：单次 frozen median ridge=2.6634；7 轮 median-per-round ridge 中位 6.6644（2.8091–7.8158）；合并 14 次判定 B4 memory 13/14、B8 compute 10/14、B16 compute 14/14 |
| 稳定复跑扩容 | `tools/repro_audit.py` 扩到 9 个目标（原七章 + open_wikitext + 14 锚点），2 次独立进程 | 18/18 次通过、零 mismatch、原产物字节恢复；写 `outputs/vApp/repro_b39.json`，保留旧 `repro_b37.json` 七章记录 |
| 文档/测试 | 新增 `tests/test_b39_broad_evidence.py` 5 项；更新 README、数据 README（补 excerpt SHA）、3.6 正文与 B39 报告 | `pytest` 296 passed（39 文件）；JSON 96 个、SVG 76 个；README 标 B39 |

**未改动冻结口径**：B37 七个章 Lab 的冻结 `outputs/v0X/chXX.json` 及 SVG 未被改写；3.6 冻结主 JSON `outputs/v03/ch06.json` 仍为 peak 标定 headline；B39 只新增 4 个 JSON（`open_wikitext.json`、`b37_anchor_probes.json`、`ch06_calibration_sensitivity.json`、`repro_b39.json`）与 1 个 SVG（`plots/v02_open_wikitext.svg`）。旧 `outputs/vApp/repro_b37.json` 仍保留七章 ×2 次结果，供 B38 回归测试使用。

## 2. 开放数据 Lab：WikiText-2（真实文本）

**数据与许可**：下载 HuggingFace `Salesforce/wikitext` 的 `wikitext-2-raw-v1/train-00000-of-00001.parquet`，截取前 8,000 行按 UTF-8 原样拼接为 `data/open/wikitext2/train_first8000_raw.txt`（含空行 2,354,946 字符、5,223 个非空行、400 篇 ≥80 字符文档）。源 parquet SHA-256 `e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7`；节选文件 SHA-256 `4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b`；许可 CC BY-SA 3.0（随源数据集卡，节选用途与署名/相同方式共享已写入 `data/open/wikitext2/README.md`）。

**实测读数**（`python -m labs.v02.open_wikitext`，seed=42，6/6 断言通过，runtime 49.276 s）：

| 复核目标 | 配置与读数 | 写入章节 |
|---|---|---|
| 2.4 预训练目标 | 真实 BPE 词表 300、模型词表 304（3 层小模型、seq_len=32、stream_tokens=80,213）；CLM loss 5.7265→3.9474、MLM 5.7394→3.8474、FIM 5.7110→3.5901；真实文档 packing 5 篇各 48 token、`n_targets=235`、`max_len=256`、`cross_visible_pairs=0`、`cross_segment_labels=0`、`logits_max_abs_diff_vs_unpacked=1.043e-7`；普通因果 mask 差 0.3911 | 2.4 B39 小节 |
| 2.5 学习率与稳定性 | lr∈{1e-3,3e-3,1e-2}×累积{1,4} 共 6 组，最优 lr=0.01、n_accum=4、val_end=4.25024；尖峰注入后 clip 组 val_end=4.30350、max_grad=42.254、clipped=12，no_clip 组 val_end=4.39605、max_grad=53.469、clipped=0 | 2.5 B39 小节 |
| 2.8 长上下文 needle | 真实文本 filler、字符词表 257、2 层 d=64、1200 步、train_len=64、每格 10 shots、final_loss=8.311e-4；原始 RoPE 平均准确率 64/128/256/384/512 → 0.94/0.92/0.72/0.60/0.50；PI → 0.94/0.86/0.70/0.62/0.62（PI 只在 384/512 略高、128/256 反低） | 2.8 B39 小节 |

**边界**：这是 2.35M 字符节选上的玩具规模 CPU 模型（3 层 / 2 层、词表 304/257、单 seed），`stream_tokens` 只是节选；结论用于检验“换真实文本后机制与量级是否仍可复现”，不能当作语言模型能力排名或论文复现。2.4 的三种目标仍是不同监督构造，损失绝对值不可直接横比；2.8 每格 10 shots 仍有显著二项噪声，PI 的 384/512 优势只作线索。许可合规仅做到“保留源许可与 SHA 记录”，未做全量语料 PII/毒性扫描。

## 3. 14 条前沿锚点全部进入 CPU Lab

`python -m labs.frontier.b37_anchor_probes`（runtime 0.305 s，14 探针 / 42 断言全过）为每章两条锚点各建一个最小探针；所有探针均带 `boundary` 字段，明确“只测机制切面，不声称复现论文全量结果”。3.6 的两项为解析模型，按用户口径**不计入硬件证据**。

| 章 | 锚点 ID | 探针读数（摘） | 明确边界 |
|---|---|---|---|
| 2.4 | `vonarx2026memfim` | WikiText-2 片段字符 4-gram：重复语料 LTR 准确率 0.9467 对唯一语料 0.8267；同前后缀 decoy 下 FIM 1.00 对 0.1429 | 只测“重复可记忆 + FIM 条件可取出”，不声称 MemFM 的 3.1×/1.3× |
| 2.4 | `teoh2026mtp` | 5 组随机 logits 验证 CE 梯度=KL 梯度+残差恒等式，`max_abs_err=1.11e-16` | 只测梯度代数分解，不测 MTP 加速比例 |
| 2.5 | `naganuma2026schedules` | 含梯度噪声 2 维二次目标 80 步：低噪声 constant 0.0385 最优、中噪声 WSD 0.0477 最优、高噪声 cosine 0.0595 最优（三赢家） | 只测 schedule 排名随噪声/lr 变化，不宣称复制论文三负载搜索 |
| 2.5 | `li2026weightnorm` | 2 层 RMSNorm 小网络 wd 0→1：w1 范数 10.9004→0.5059（相关 −0.9182），loss 0.3714→1.5669 | 只测 wd 收缩尺度不变权重，未测 Hessian 临界现象 |
| 2.7 | `qin2026cdscaling` | Chinchilla 闭式 C=1e21：η=1/0.75/0.5/0.25 → N*=1.824/1.602/1.334/0.975B，η=0.25 时 N* 为 0.535 倍、损失高 0.1516 | η 是显式假设，不是论文拟合；无 GPU 实测 |
| 2.7 | `roberts2026tt2` | baseline D/N=40.2 → 含 test-time 成本 K=512 时 D/N=183.8（4.57×）、N*=0.372×、objective 0.7740；γ=0.2、c=3e8 为教学假设 | 解析敏感性，不反推论文 TTT 拟合系数 |
| 2.8 | `lin2026needle` | decoy 相似度 0→0.999：目标注意力质量 0.5828→0.3728、decoy 0.0209→0.3738，答案由对翻错 | 手工 softmax 注意力模拟，不是真实 Transformer 干预 |
| 2.8 | `chen2026iclhallucination` | 线性探针角色解码 1.0；先验权重 β=0/2/4/6/8 时输出准确率 1.0/0.985/0.75/0.52/0.52 | 高斯/手工探针，不声称复现 326M-token EMB-S |
| 3.2 | `wang2026mlafication` | 随机 MHA r=64 SVD：基线 cosine 0.86936/rel_l2 0.49436；权重行归一化后 0.85319/0.5216 | 未实现 Partial-RoPE/QKNorm 校准/蒸馏，不评价论文 5.35× 吞吐 |
| 3.2 | `lin2026hybridrecast` | 36 层 19 GQA+17 Mamba2 假设下，T=1024/2048/4096/8192 节省 35.42%/41.32%/44.27%/45.75% | 配置是假设，只算缓存账，未做 Qwen3-8B 转换/质量恢复 |
| 3.3 | `zou2026kvbuffer` | T=128,d=16,chunk=32：分块线性注意力与逐 token 递推最大绝对差 2.27e-13；缓冲 1,792 元素对全量 KV 4,096（0.4375） | 只说明数学等价与账本潜力，不是 kernel 时延 |
| 3.3 | `dong2026sffs` | τ=0/1/2/3/4/6：全部 query-key 保留比例 0.508/0.077/0.234/0.393/0.473/0.506，top-1 全一致，max_abs_err 0.0117/2.446/0.822/0.480/0.200/0.0088 | τ 越大阈值越宽松、保留越多；只演示稀疏/量化误差权衡，非 SFFS 0.72pp/92.6% 读数 |
| 3.6 | `lv2026rooflinecomm` | 冻结 CPU peak 0.1267 TFLOP/s、带宽 24.41 GB/s 下扫描 TP∈{1,2,4,8,16}×链路 0.1/1/10 GB/s：15 组中 4 组 comm-bound（如 TP=16、0.1 GB/s 时 comm/compute=13.56） | 解析模型，不含 GPU/通信实测，不计入硬件证据 |
| 3.6 | `singhania2026parallelism` | 7B/8 卡/80GB 假设枚举 10 个 TP×PP×DP 组合，9 个显存可行，最佳 TP=2/PP=1/DP=4（总显存 57.34 GB、估计时延 21.64 s） | 纯解析假设，不含真实并行通信/超算实测 |

**覆盖与边界**：14 条锚点已全部出现在七章正文 B39 小节并可由 JSON/脚本复算；但这 14 条只是 134 条锚点中的一小部分，探针是机制切面，不是论文全量复现；每条边界已写入正文与 JSON，3.6 两项明确标“解析模型，不含 GPU/通信实测”。B39 口径不再因缺少 GPU/集群/通信实测扣分，但解析模型也不能被当作硬件证据。

## 4. 附录 I：20 道跨章综合题

`docs/appendices/I_cross_chapter_problems.md` 新增 10 卷×2 题共 20 题，每题含**题目、涉及章节、详解**，并在总览表列出串联章节。每卷两题至少串 3 章，共覆盖 0.1–9.6 的核心公式/系统账/评测口径；与各章原有 10 题/10 详解并行，不改变章内计数，不加新的 H2。

代表性数值（全部在题面给出假设并附详解）：卷 0 二次型 GD 10 步 \(f=0.0947\) 与稳定上限 \(\eta<0.1\)；卷 1 400 万 token / 1e8 参数 1 epoch \(C=2.4e15\) 与 \(D/N=0.4\)，注意力 4.29 GFLOPs/32 MiB 分数矩阵/4 MiB KV；卷 2 去重 50 亿→24 亿 token、200 亿预算需 8.33 epoch（有效 token 100 亿），7B/8 卡 MFU0.4 训练 70.9 天；卷 3 MoE 激活 2B + GQA KV 34.36GB vs MLA-r512 8.59GB、AI≈1.67，INT4 group32 0.5625 B/param +30% 剪枝理论 5.08×；卷 4 DPO 损失 0.6783/0.7083、GRPO 优势 [1,-1,-1,1]、LoRA 0.3906% 与 pass@8 0.8322；卷 5 decode KV 4.295GB、投机加速 2.101、TP=2 每步 all-reduce 1.31MB；卷 6 2M×768 向量 6.144GB、扫描 3072 TFLOPs、候选 recall 交集 0.73 与上限 0.92、Agent 48 步/ASR Wilson [8.1%,26.1%]；卷 7 1024→256 visual token、4.72MB 注意力矩阵、288,000 视频 token vs 250 语音 token、配比加权 0.82→0.80；卷 8 Wilson [65.41%,77.76%]、样本量约 1721、泄漏虚高 1.2pp、ECE 0.05；卷 9 标签延迟低估 1.8pp、先验偏移 \(p_d=0.0833\)、低基率精确率 7.5%/44.7%/89.0%、pass@5 无偏 0.9167 对近似 0.8319。

**边界**：题设中的 7B/8 卡、300 TFLOP/s、80GB、2 TB/s 等均为显式教学假设，不是本机硬件实测；部分分析题的数值由同一执行者计算并交叉复查，但尚无外部读者试做/难度标定，附录 I 的难度与区分度仍需后续验证。

## 5. 3.6 median 口径敏感性（修正“2.66 是典型 median”的误读）

工具：`python tools/calib_median_sensitivity.py`，输出 `outputs/v03/ch06_calibration_sensitivity.json`。区分两种容易混淆的“median 口径”：

| 口径 | matmul TFLOP/s | 带宽 GB/s | ridge（FLOP/B） | 首个 compute batch | headline est（s） |
|---|---:|---:|---:|---:|---:|
| 单次冻结 peak（`ch06.json`） | 0.126720 | 24.4096 | 5.1914 | B8 | 28.56 |
| 单次冻结 median（同一运行内） | 0.064770 | 24.3188 | 2.6634 | B4（B2→B4 穿越） | 55.88 |
| 7 轮 median-per-round（每轮内 median matmul / median 带宽） | 0.16398（轮中位） | 24.6024（轮中位） | **6.6644**（范围 2.8091–7.8158） | B4 1 轮 / B8 4 轮 / B16 2 轮 | 22.07（18.81–52.37） |

- 单次冻结运行的 median ridge 2.6634 来自该次 3 个 matmul 样本 median 偏低（0.06477，低于 7 轮绝大多数轮内 median 约 0.159–0.192），是**低尾示例**，不能当作该机器的“典型 median”。
- 7 轮 median-per-round 的 ridge 中位 6.6644，与 7 轮 peak ridge 中位 6.8376 接近；首个 compute batch 在 7 轮中为 B4 有 1 轮、B8 有 4 轮、B16 有 2 轮。
- 合并 peak 7 轮与 median-per-round 7 轮共 14 次判定：**B4 memory 13/14、B8 compute 10/14、B16 compute 14/14**。因此稳健结论是 B4 多为 memory-bound、B16 必 compute-bound、B8 是穿越带；3.6 正文保留 2.663 作为“单次运行内 median 口径敏感性”示例，同时新增本段以纠正以偏概全。
- 边界：这些仍是共享 CPU 标定与解析 roofline 的敏感性分析；不改变冻结主 JSON 的 peak 口径 headline，也不是 GPU 实测。

## 6. 独立进程复跑扩容（9 目标 ×2 次 = 18/18）

工具：`python tools/repro_audit.py --runs 2 --timeout 300`；对 7 个 B37 章 Lab（2.4、2.5、2.7、2.8、3.2、3.3、3.6）+ `labs.v02.open_wikitext`（2.4-open）+ `labs.frontier.b37_anchor_probes`（frontier）各启动 2 个全新 Python 进程，重跑后与冻结 JSON 逐字段对拍（忽略所有含 `runtime` 的耗时字段，浮点 rtol=1e-6/atol=1e-9；3.6 只比较硬件无关不变量），运行后把 JSON/SVG 按字节恢复。新报告写 `outputs/vApp/repro_b39.json`；旧 `repro_b37.json` 保留七章记录以兼容 B38 回归测试。

| 目标 | 2 次复跑总墙钟（含启动） | mismatch | 断言 | 原产物字节恢复 |
|---|---:|---:|---|---|
| 2.7 | 12.87 s | 0 / 0 | 6/6 全过 | 是 |
| 2.8 | 80.14 s | 0 / 0 | 5/5 全过 | 是 |
| 2.4 | 17.25 s | 0 / 0 | 6/6 全过 | 是 |
| 2.5 | 38.13 s | 0 / 0 | 6/6 全过 | 是 |
| 3.2 | 9.27 s | 0 / 0 | 6/6 全过 | 是 |
| 3.3 | 11.30 s | 0 / 0 | 6/6 全过 | 是 |
| 3.6 | 10.43 s | 0 / 0 | 6/6 全过 | 是 |
| 2.4-open | 108.80 s | 0 / 0 | 6/6 全过 | 是 |
| frontier | 10.32 s | 0 / 0 | 42/42 全过 | 是 |

- 18/18 次独立进程运行全部通过，断言全过，对拍零 mismatch（`max_abs_diff=0`、`max_rel_diff=0`），原 JSON/SVG 运行后字节一致。
- 边界：这是同一台云主机、同一执行者组织的独立进程复跑；覆盖 9/68 个章 Lab 目标（其中 1 个是开放数据扩展、1 个是 14 锚点探针），仍不是第三方/异构环境复跑；3.6 的硬件标定字段未做确定性对拍，由第 5 节敏感性实验单独刻画；open_wikitext 单次约 54 s，全量 68 Lab 的 2 次复跑成本仍偏高。

## 7. 门禁与验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | **67/67 篇** ≥8,000 中文字符，**below=0**；B39 后七章字数为 2.4=8705、2.5=8974、2.7=8367、2.8=8449、3.2=8386、3.3=8427、3.6=8849 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、619 题、134 锚点、133 作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 7/7；附录 I 为静态文件，不被覆盖 |
| `python -m pytest -q` | **296 passed**, 2 warnings（39 个测试文件；新增 B39 测试 5 项） |
| 开放数据 Lab | `python -m labs.v02.open_wikitext`：6/6 断言，runtime 49.276 s；输出 JSON + SVG |
| 锚点 Lab | `python -m labs.frontier.b37_anchor_probes`：14 探针、42/42 断言，runtime 0.305 s |
| 3.6 median 敏感性 | `python tools/calib_median_sensitivity.py`：单次 frozen median ridge 2.6634；7 轮 median-per-round ridge 中位 6.6644；B4 memory 13/14、B8 compute 10/14、B16 compute 14/14 |
| 复跑审计 | `python tools/repro_audit.py --runs 2`：9 目标×2 次=18/18 通过，零 mismatch，原产物字节恢复（`outputs/vApp/repro_b39.json`） |
| 交付物计数 | `outputs/` 96 个 JSON、`plots/` 76 个 SVG、`tests/` 39 个测试文件；README 与数据 README（含 excerpt SHA）已更新 |

## 8. 第十五轮十专家复评摘要（模拟评审，不是真实同行评审）

| 专家视角 | B38 | B39 | 主要变化 |
|---|---:|---:|---|
| 课程设计与教材结构 | 8.6 | 9.0 | 附录 I 补 20 道跨章综合题，10 卷×2，不改章内 10 题结构 |
| LLM 预训练与优化 | 8.5 | 8.7 | WikiText-2 真实 token 复核 2.4/2.5，3.6 补 median-per-round 敏感性；仍小模型单 seed |
| 数据工程 | 8.5 | 8.8 | 公开数据许可/SHA/真实文档 packing 入正文；仍未做全量 PII/毒性审计 |
| 推理与解码 | 8.5 | 8.7 | 3.6 median 口径与解析通信/并行探针补盲；按口径不计无 GPU 扣分，仍非硬件实测 |
| 系统与架构 | 8.6 | 8.9 | MLA/KV/Flash/量化的锚点探针进 Lab（仅机制切面），边界写清 |
| 评测与可复现 | 8.8 | 9.0 | 9 目标×2 次独立进程复跑、开放数据可复算；仍同机同执行者、非全 68 Lab |
| 教材编辑 | 8.5 | 8.8 | 附录 I 题干/详解/边界齐全，三章补 JSON 路径；3.6 长段落仍密 |
| 学术前沿与证据 | 8.3 | 9.1 | 14 条锚点全部进 Lab（42/42），每条有 boundary；仍只是机制切面、非论文全量复现 |
| 习题与认知负荷 | 8.5 | 9.0 | 20 道跨章题覆盖 0–9 卷，带详解与边界；尚无外部试做/难度标定 |
| 形式与一致性 | 8.7 | 8.9 | 296 测试、96 JSON、76 SVG、README/报告/附录/数据 README 对齐；打包 SHA 交付时复核 |

**十专家模拟均分 8.89/10**（B38 为 8.55，提升约 0.34）。**仍远未达到 9.9，不得对外宣称 9.9**。主要提升：公开数据 Lab 6/6、14 锚点进 Lab 42/42、附录 I 20 题、3.6 median 敏感性修正、复跑扩到 9 目标 18/18。主要剩余差距：① 14/134 条锚点有 Lab，且均为机制切面/解析探针，不能替代论文复现；② 开放数据只覆盖三章的小模型节选，单 seed，无全量 PII/许可细审；③ 复跑只覆盖 9/68 个章 Lab 目标，非第三方/异构；④ 跨章题无外部试做难度/区分度；⑤ 模拟专家评审非真实同行评审，9.9 目标在当前证据层仍不可达。

## 9. 下一步建议

1. 把复跑审计继续扩到更多低耗时章（例如按 `--only`/分批），但把全 68 Lab 的 2 次复跑留作独立批次，避免单次 5 分钟以上。
2. 把其余锚点按“可 CPU 验证/只能解析/需真实硬件”三类盘点；优先为 2.7/2.8/3.2/3.3/3.6 之外的可验证锚点补最小探针，而不是给不可验证项硬造结果。
3. 给附录 I 做一轮外部可读性/难度校准（例如抽样试做、估计用时与错误率），并检查 2.5 是否回压到 8,800 内或明确接受 8,974。
4. 开放数据方向若继续：补许可清单、PII/毒性抽检与第二个公开数据集，至少做双 seed；真实业务/GPU/第三方复跑仍列为不可编造的证据债。
5. 目标 9.9 保持不变；每轮按现有证据重新打分，不凑分、不把模拟评审写成真实同行评审。