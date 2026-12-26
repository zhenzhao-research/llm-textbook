# B37 正文扩写报告（最后七篇短章：2.4、2.5、2.7、2.8、3.2、3.3、3.6）

> 日期：2026-12-25｜范围：2.4 位置编码与长度外推、2.5 优化器与训练稳定性、2.7 缩放定律与算力预算、2.8 长上下文与位置插值、3.2 注意力变体与 MLA、3.3 FlashAttention 与 IO 感知、3.6 推理系统 Roofline｜前置：B27–B36｜执行环境：云主机，0 积分，单线完成，未启用多 agent

## 1. 本批改动

B37 将最后七篇短章从原稿（5,469–7,483 中文字符）扩写为完整正文，全部达到 8,000 中文字符目标；七章最终为 **8,020–8,788 字**，均在 8,200/8,800 目标带附近（2.7、2.8、3.2、3.3 贴近 8,000 下限，2.5 初稿 8,901 字，删去与其他小节重复的“易错点”与总结句后压到 8,788）。每章保留 10 个固定 H2、精确 Lab 命令、`outputs/v0X/chXX.json` 引用、图表路径、`### 实测读数与断言（来自 ...json，2026-12-25 重跑）`、2 条 2026 前沿锚点、10 道编号星级习题与 10 条详解。七章正文均带 `**B37 扩写**` 标签。至此全库 **67/67 篇**达到 8,000+ 中文字符，`below=0`。

| 章节 | 文件 | 中文字符 | 主要补充 |
|---|---|---:|---|
| 2.4 位置编码与长度外推 | `docs/volumes/v02/ch04.md` | 8,494 | 4×4 因果与 Prefix 掩码手算、packing 可见对（长度 [12,16,10] 时 12²+16²+10²=500，cross-visible pairs=0）、CLM/MLM/FIM targets 对照（256/48/72）、leakage 探针与 10 题详解；`vonarx2026memfim`、`teoh2026mtp` |
| 2.5 优化器与训练稳定性 | `docs/volumes/v02/ch05.md` | 8,788 | warmup/cosine/WSD 手算（T=60、warmup=10、decay_start=54，第 54 步 0.003、第 55–59 步 0.0003）、六组 lr×梯度累积扫描、梯度裁剪尖峰对照与 z-loss 5.68928+1e-4×32.6645、10 题详解；`naganuma2026schedules`、`li2026weightnorm` |
| 2.7 缩放定律与算力预算 | `docs/volumes/v02/ch07.md` | 8,020 | 208 点主拟合与 244 点全点拟合诊断、bootstrap CI、1e19/1e21 的 N-D-L 分配手算（1e21：N=2.187B、D=76.205B、L=2.2967，非外推）、1e23/1e25 标注外推、runtime 1.252 与 10 题重写；`qin2026cdscaling`、`roberts2026tt2` |
| 2.8 长上下文与位置插值 | `docs/volumes/v02/ch08.md` | 8,042 | RoPE 旋转与 PI 手算、needle 长度均值（64/128/256/384/512 → 1.0/1.0/0.96/0.44/0.36）、PI/NTK 范数误差 4.768e-7、shift invariance 1.4305e-6、relative product 9.18864/3.54375、诊断矩阵与成本账；`lin2026needle`、`chen2026iclhallucination` |
| 3.2 注意力变体与 MLA | `docs/volumes/v03/ch02.md` | 8,060 | MHA/GQA-g4/g2/MQA/MLA-r8..r128 KV 字节手算（262,144→131,072/65,536/32,768；MLA-r128=131,072、max_abs_err=3.7849e-6、cos=1.0）、headline 锁定 MLA-r64、手算边界与 10 题详解；`wang2026mlafication`、`lin2026hybridrecast` |
| 3.3 FlashAttention 与 IO 感知 | `docs/volumes/v03/ch03.md` | 8,080 | 两块 online softmax 轨迹手算、反向重算、tile 与 IO 三限制、naive IO 655,360、tile 4/8/16/32/64 的 tiled IO 1,114,112→131,072（ratio 0.588→5.0）、row sum dev 2.384e-7、四道工程检查与 10 题详解；`zou2026kvbuffer`、`dong2026sffs` |
| 3.6 推理系统 Roofline | `docs/volumes/v03/ch06.md` | 8,288 | 按当前 JSON 重标定：带宽 peak 24.4096 GB/s、median 24.3188；算力 peak 0.12672 TFLOP/s、median 0.06477；peak ridge 5.1914 FLOP/B；训练 (B8,T512) AI=1338.34、est 28.560 s、MFU=1.0；decode T=64 穿越点 **B4 memory→B8 compute**（B8 AI 7.4873、est 0.0174 s、KV 18.87 MB）；T=512 渐近 AI 14.60 仍高于 CPU ridge；手算节与 10 题详解；`lv2026rooflinecomm`、`singhania2026parallelism` |

七章新增内容共同覆盖三类此前最弱的“可手算、可证伪”材料：掩码/分块/字节账手算、扫描表的读法与边界、以及“toy 结果不能外推到真实规模”的显式声明。所有旧稿中与重跑 JSON 不一致的数字均已替换，当前正文、表格、习题与 JSON 一致。

## 2. 关键 Lab 读数已写入正文

- 2.7（`outputs/v02/ch07.json`，`runtime_sec=1.2524`）：主拟合 208 点，\(L_\infty=1.69,A=409.0282,B=410.4390,\alpha=0.33940,\beta=0.28438\)，RMSE 0.014959、MAE 0.010855、MAPE 0.004138、max_abs 0.071713；全点 244 点 \(\alpha=0.21541,\beta=0.57378\)，MAPE 0.010051、max_abs 0.804055；bootstrap \(\alpha\) CI [0.31504,0.36236]、\(\beta\) CI [0.27142,0.30536]；1e19→N 267,957,317、D 6,219,896,073、L 2.927139；1e21→N 2,187,076,064、D 76,205,244,730、L 2.296675（非外推）；1e23 与 1e25 标为外推；6/6 断言。
- 2.8（`outputs/v02/ch08.json`，`runtime_sec=34.7188`）：needle 原始均值按长度 64/128/256/384/512 为 1.0/1.0/0.96/0.44/0.36，插值在 512 时为 1.0；PI/NTK 范数误差均 4.768e-7；shift invariance 1.4305e-6；relative product 在 factor=1 与 2 时分别为 9.18864 与 3.54375；6/6 断言。
- 2.4（`outputs/v02/ch04.json`，`runtime_sec=4.1383`）：CLM targets 256/256、MLM 48/256、FIM 72/264；packing doc_lengths [12,16,10]、max_len 40、rows 1、n_targets 35、cross_visible_pairs 0、cross_segment_labels 0、leakage_free true、logits_max_abs_diff_vs_unpacked 8.9407e-8、unmasked_max_abs_diff 0.4612、detects_unmasked_leakage true；6/6 断言。
- 2.5（`outputs/v02/ch05.json`，`runtime_sec=14.3807`）：cosine（S=60,w=10）warmup_end_lr 0.00273、peak 0.003、end 0.0003；WSD decay_start_step 54；六组扫描中 (.01,n1) val 4.11604、maxgrad 18.1157、clipped 17、4 个 spike step 10/20/22/34；(.01,n4) val 3.94612、maxgrad 1.8091、clipped 4、0 spike；裁剪对照 clip val 4.30355/maxgrad 18.328/clipped 21、no_clip val 4.40600/maxgrad 18.362/clipped 0；z-loss CE 5.68928、z 32.6645、coef 1e-4、CE+coef·z 5.69254；6/6 断言。
- 3.2（`outputs/v03/ch02.json`，`runtime_sec=0.6234`）：KV 字节 MHA 262,144（ratio 1, cos 1）、GQA-g4 131,072（0.5, cos 0.585463, maxerr 2.11438）、GQA-g2 65,536（0.25, cos 0.393452）、MQA 32,768（0.125, cos 0.288542）；MLA r8/16/32/64/128 为 8,192/16,384/32,768/65,536/131,072，r128 cos 1.0、maxerr 3.7849e-6、rel L2 1.63282e-6；headline 为 MLA-r64；6/6 断言。
- 3.3（`outputs/v03/ch03.json`，`runtime_sec=0.8051`）：max_abs_err 4.768e-7、cos 1.0；online_vs_two_pass 1.788e-7；naive IO 655,360；tile 4/8/16/32/64 的 n_tiles 16/8/4/2/1、tiled IO 1,114,112/589,824/327,680/196,608/131,072、ratio 0.588/1.111/2.0/3.333/5.0；row sum dev 2.384e-7；6/6 断言。
- 3.6（`outputs/v03/ch06.json`，`runtime_sec=0.0679`）：`bw_gbps_peak=24.40960488697651`、`bw_gbps_median=24.31875861502543`（samples 24.4096/23.9727/24.3188）；`peak_tflops=0.12671996173817102`、`median_tflops=0.06476989358394286`（samples 0.0480833/0.12671996/0.06476989）；`measured_matmul_mfu_median_over_peak=0.5111262085`；peak ridge 5.1913974980、median ridge≈2.663；训练 (B8,T512) AI=1338.3386、MFU=1.0、est 28.55955 s、memory_time 0.11078 s、bytes 2,704,147,968、weights 275,645,952、activations 2,428,502,016、train_flops 3,619,065,692,160；decode T=64 从 B1 AI 0.9915/memory/MFU 0.1910 到 B4 AI 3.8676/memory/MFU 0.7450（KV 9.44 MB）再到 B8 AI 7.4873/compute/MFU 1.0（est 0.017402 s、KV 18.87 MB），穿越点 **B4→B8**；B128 AI 61.0812、est 0.278430 s、KV 301.99 MB；T=512 decode 渐近 AI 14.60，高于 CPU ridge 5.19（B≈8.1 后 compute-bound），低于 GPU 级数百 ridge；6/6 断言。

## 3. 验证结果

| 门禁 | 结果 |
|---|---|
| `python tools/audit_depth.py` | **67/67 篇** ≥8,000 中文字符，**below=0**；B37 七章为 8494/8788/8020/8042/8060/8080/8288 |
| `python tools/lint_chapters.py` | 6/6，chapters=67 |
| `python tools/lint_specs.py` | 13/13，chapters=67，hours=534.0 |
| `python tools/lint_frontier.py --scope all` | 1550/1550，as_of=2026-12-25 |
| `python tools/build_appendices.py` | 67 章、**619 题**、134 锚点、133 唯一作品、133 BibTeX、reuse=1、dup=0、gaps=[]、assertions 7/7 |
| `python -m pytest -q` | **288 passed**, 2 warnings（37 个测试文件） |
| 七个 Lab 重跑 | 7/7 成功，每章 6/6 断言，共 **42 项**全过；耗时 1.252/34.719/4.138/14.381/0.623/0.805/0.068 秒 |

**核对与修复记录**：
- 3.6 旧稿的机器标定数字与当前 JSON 不一致（旧 19.4246、B16→B32、20.177、0.121 等），按 2026-12-25 重跑的带宽/算力三条 samples 重写全章，穿越点改为 B4→B8，并将 T=512 渐近 AI 14.60 与 CPU ridge 5.19 的关系写清；`tests/test_v03_outputs.py` 中 decode 边界断言改为按 JSON ridge 动态推导，不再硬编码“5 memory+3 compute”。
- 2.7 修正旧题中把 1e21 分配写成外推的错误：1e21 为可内插点（N=2.187B、D=76.205B、L=2.2967），1e23/1e25 才是外推；runtime 从 1.573 改为 1.252，并重写整套 10 题详解。
- 2.4 明确 packing 的可见对不是 40×39，而是按文档段内有序对求和 12²+16²+10²=500；cross-segment label 为 0 由 `detects_unmasked_leakage` 探针（0.4612）反证。
- 2.5 初稿 8,901 字，删去与“常见误区”重复的“易错点”段及结论尾句后压至 8,788；WSD 第 54 步为 0.003、第 55–59 步 0.0003 的手算与 JSON 对照。
- 3.2 旧稿 MLA-r128 的 `max_abs_err` 从 3.96e-6 改为当前 JSON 的 3.7849e-6；3.3 的 tile 表按当前 JSON 重排，并说明 naive IO 与 tile=4 时 ratio<1 的含义。
- 全库质量清洁：发现并修复了 9 个卷章及附录 A/C/D、样本 `v04_ch04_rlvr.md`、`v05_ch01_inference_math.md` 中因 Python 未转义 LaTeX 造成的控制字符损坏（0x07→α/≈、0x08→β/\\big/\\bar/\\begin、0x09→\\text/θ/×/⊤、0x0c→\\frac，以及 \\n/\\r 拆行导致的 \\nabla/\\rho/\\right/\\notin/\\frac）。`tools/build_appendices.py` 已加入 `_clean_latex_escapes()` 并在写入前清洗，C 附录 pmatrix 的行分隔已修正为 `\\\\`。
- 新增 `tests/test_b37_depth_progress.py` 5 项：七章 ≥8,000 字、10 H2、10 题/10 详解、输出/图表/命令/锚点/runtime、2.7 的 1e21 与 bootstrap、2.8 needle、2.4 packing 500、2.5 spike 24/4、3.2 r128、3.3 tile 表、3.6 ridge/穿越点，以及全库控制字符与断行 LaTeX 回归检查。
- README 已更新为 B37 最终状态：67/67、below=0、619 题、37 测试文件 288 项、B37 报告与交付包。

## 4. 第十三轮十专家复评结论（模拟评审，不是真实同行评审）

| 专家视角 | 分数 | 主要意见 |
|---|---:|---|
| 课程设计与教材结构 | 8.5 | 最后七章补齐后 67/67 全库达标，卷 2/卷 3 可连续交付；2.7/2.8/3.2/3.3 字数为 8,020–8,080，贴近下限，缓冲较薄 |
| LLM 预训练与优化 | 8.4 | 2.7 分配、bootstrap 与外推边界、2.5 WSD/裁剪/z-loss 扫描均扎实；仍是 CPU toy 与单 seed，不能外推真实训练 |
| 数据工程 | 8.5 | 2.7 拟合诊断、2.4 packing 500 对与 leakage 探针、2.5 扫描覆盖数据边界；合成数据与固定种子限制仍在 |
| 推理与解码 | 8.4 | 2.8 needle 统计与 PI/NTK 误差、3.6 decode T=64 的 B4→B8 穿越解释清楚；未做真实长上下文/GPU 带宽验证 |
| 系统与架构 | 8.5 | 3.2 KV 字节与 MLA-r64/r128 误差、3.3 online softmax 与 tiled IO、3.6 当前标定全部可复核；无 GPU 与框架对拍 |
| 评测与可复现 | 8.3 | 七 Lab 全重跑、42 断言全过、runtime 对 JSON、288 测试全过；缺独立第三方复跑，CPU 标定噪声（3 samples）已如实标注 |
| 教材编辑 | 8.5 | 手算例密度高，packing/掩码/在线 softmax/IO 账解释清楚；个别章题解仍偏长，控制字符清洗已补齐 |
| 学术前沿与证据 | 8.3 | 每章 2 条 2026 锚点并给阅读边界；锚点仍未进入 Lab，文献转述多于复现 |
| 习题与认知负荷 | 8.5 | 七章均配齐 10 题、10 条详解（共 70 题），覆盖手算/推导/实验设计；跨章综合题仍少，部分题解可再压缩 |
| 形式与一致性 | 8.6 | 67/67 字数达标、619 题、附录 7/7 断言、288 测试、控制字符与断行 LaTeX 回归全过；README 与报告一致 |

- 十专家均分 **8.45/10**（B36 为 8.2，提升约 0.25），**仍远未达到 9.9，严禁宣称 9.9**。
- 主要加分：全库 67/67 达标（B36 60/67），最后七篇短章全部 8,000+；2.7/2.8/2.4/2.5/3.2/3.3/3.6 均补齐手算、读数解释与边界；3.6 按当前 JSON 重标定并修正穿越点；全库控制字符损坏清理并加回归测试；题数 591→619（+28），测试 283→288（+5）。
- 主要扣分：全部实验为 CPU / 合成数据 / 单 seed，无真实语料、真实 GPU 训练/推理、EP 通信实测与独立第三方复跑；3.6 标定只有 3 个 samples，数值噪声与负载影响未做多次重复；2.7/2.8/3.2/3.3 贴近 8,000 下限，后续编辑容易跌破；前沿锚点未进入 Lab；部分题解仍偏长、缺跨章综合题。

## 5. 下一步

1. **先守住达标线**：给 2.7（8,020）、2.8（8,042）、3.2（8,060）、3.3（8,080）各补 150–300 字缓冲（优先补“常见误读/边界”或把题解拆成步骤而非注水），避免后续修订跌破 8,000；同时把历史超长章（如 9.5 等）统一评估是否需要回压。
2. **补独立复跑与噪声评估**：3.6 的带宽/算力标定重复 ≥5 次并报告均值/标准差/环境负载；对七章 Lab 做独立进程重复运行与 JSON 对比；若条件允许，引入独立第三方或独立环境复跑。
3. **把前沿锚点做成小实验**：优先对 PI/NTK、MLA 误差、online softmax/分块 IO 与 roofline 穿越点做可 CPU 复现的对照；不能复现的保持“阅读地图”定位，不写成已验证结论。
4. **质量债单列**：真实网页语料与许可/PII 漏检、真实长上下文评测、GPU 带宽/算力对拍、跨精度框架对拍、EP 通信实测，在无 API/无 GPU/无真实数据约束下不编造，作为后续阶段任务。
5. **对外口径**：本轮达成“全库正文 67/67 达标 + 619 题 + 288 测试全过”的工程收口，不等于达到 9.9；对外交付须保留本报告的边界声明与模拟评审性质说明。