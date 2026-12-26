# 公开数据集与开源权重登记（B55）

| 目录 | 数据集 | 版本/规模 | 许可 | 本仓库用途 | 来源 DOI / URL |
|---|---|---|---|---|---|
| `wikitext2/` | WikiText-2 raw 节选 | parquet 前 8,000 行拼接（5,223 非空行），2,354,946 字符 | CC BY-SA 3.0 | 已有：open_wikitext / B46 污染探针（8.1） | https://huggingface.co/datasets/Salesforce/wikitext ；DOI 见原 README |
| `uci_adult/` | UCI Adult | 48,842 行 × 15 列 | CC BY 4.0 | B46 prevalence-shift / 校准探针（9.1） | 10.24432/C5XW20 |
| `uci_bank_marketing/` | UCI Bank Marketing | 41,188 行 × 21 列 | CC BY 4.0 | B46 prevalence-shift / 校准探针（9.1） | 10.24432/C5K306 |
| `uci_sms_spam/` | UCI SMS Spam Collection | 5,574 行（747 spam） | CC BY 4.0 | B46 data-frugal 遗忘探针（8.6） | 10.24432/C5CC84 |
| `longpibench/` | LongPIBench 合成集 | 100 个 ID × 4 套件，1,406 文件，10,130,828 字节 | MIT | B47 长上下文提示注入检测试点（6.7） | https://huggingface.co/datasets/RainWatcher/LongPIBench ；HF commit `cdfdfdba…` |
| `prompt_injections/` | deepset/prompt-injections | 546 train + 116 test 短文本（两列 text/label） | 上游卡冲突：顶层 Apache-2.0 / dataset_info CC-BY-4.0（照录）；本仓库按更严格 CC BY 4.0 署名口径分发，保留原卡、异议即移除 | B47 短文本注入检测器训练/测试（6.7） | https://huggingface.co/datasets/deepset/prompt-injections ；HF commit `4f61ecb0…` |
| `cods2025_leaderboard/` | CODS 2025 AssetOpsBench 公开榜单切片 | 11 队终榜 + top-8×2 轨匿名公开/隐藏分 + 论文汇总/评分口径表 + 300 行提交日志无用户名汇总 | 论文 CC BY 4.0；仓库 Apache-2.0（commit `2d66c753…`） | B48 榜单预测效度/并列/权重敏感性 CPU 机制试点（6.6） | https://arxiv.org/abs/2605.08518 ；https://github.com/IBM/AssetOpsBench/tree/neurips_2026_codabench |
| `smollm2_135m/` | SmolLM2-135M 开源权重（卡，不含 270 MB 权重文件） | 134,515,008 参数；revision `93efa2f0…`；本地只存数据卡与哈希，权重按需下载 | Apache-2.0 | B49 压缩交互因子消融 CPU 机制试点（3.5） | https://huggingface.co/HuggingFaceTB/SmolLM2-135M |
| `hc3/` | HC3 `open_qa.jsonl` 子集 | 1,187 题，2,910,828 字节；每题人工 + 3 条 ChatGPT 答案 | CC BY-SA 4.0 | B52–B55 改写攻击下的 AI 文本检测鲁棒性与多 seed 稳定性 CPU 机制试点（9.2） | https://huggingface.co/datasets/Hello-SimpleAI/HC3 |

- **个人数据/敏感信息与移除**：这些公开数据未逐条做人工 PII 审核；如发现真实个人姓名、邮箱、账号或其他不应公开的信息，请通过 GitHub 仓库的私密安全报告渠道联系（不要在公开 Issue 贴原文），核实后移除或脱敏并更新数据卡与 SHA 记录。
- **prompt_injections 分发口径**：上游 metadata 存在 Apache-2.0 / CC-BY-4.0 两处标注，本仓库按更严格的 CC BY 4.0 署名要求分发（保留原卡；不商用；权利人异议即移除），详见 `prompt_injections/DATA_CARD.md`。
- 所有数据集均为公开研究/教学数据；本仓库只做离线 CPU 机制验证，不发布再分发版本以外的衍生数据。
- 每个目录的 `README.md`（B47 的两个新目录为 `DATA_CARD.md`）记录原始来源、引用、许可、文件 SHA-256、预处理与不能声称的边界；数据可能含 PII/敏感内容，未做逐条法务或人工内容审核。
- **B46 数据审计（B47）**：`outputs/vApp/b47_open_data_audit.json` 记录 Adult/Bank/SMS 的行列、缺失/重复、标签分布、文本长度。Adult 的 UCI 官方文件 `official/adult.data`、`official/adult.test` 已随仓库收录并完成字段级 diff：`adult_official_diff.verified=true`、48,842 行、字段值差异 0、字段数差异 0、`exact_equal_after_normalization=true`（规范化后字段级一致，不是逐字节一致）。
- **B48 榜单效度数据**：`cods2025_leaderboard/DATA_CARD.md` 记录论文 Table 3/4/13 与 Appendix F.4 的口径差异（Planning Spearman 0.69 vs 0.62；最大位移 8 vs 6）照录不取舍；top-8 是图示脚本匿名切片，不是全样本；提交日志只保留无用户名汇总，源 CSV 不入库。
- **B49 开源权重**：`smollm2_135m/DATA_CARD.md` 记录 `HuggingFaceTB/SmolLM2-135M` 的 Apache-2.0 许可、固定 revision 与模型文件 SHA-256；**270 MB 权重不进入仓库/交付 zip**，脚本按需从 Hugging Face 下载到 `LLMBOOK_SMOLLM2_DIR` 或默认缓存；配套 WikiText-2 节选沿用 CC BY-SA 3.0。
- **B52 HC3 数据**：`hc3/DATA_CARD.md` 记录 `Hello-SimpleAI/HC3` 的 `open_qa.jsonl`（CC BY-SA 4.0，2,910,828 字节，SHA-256 `4d968e1e…`）及 B52 的长度匹配截断/按题切分；只取 `open_qa` 子集，未下载全量 `all.jsonl`（约 73.7MB）。改写器 `Qwen2.5-1.5B-Instruct-GGUF`（Apache-2.0，revision `91cad511…`，GGUF SHA-256 `6a1a2eb6…`）与 `distilbert-base-uncased`（Apache-2.0，revision `12040acc…`）只在本地缓存，权重不进仓库/zip。
- **B53 协议纠正与模型**：B53 不改 B52 数据与缓存，只复用 HC3 `open_qa` 与 B52 的 Qwen 缓存，把测试协议纠正为“100 条人工文本原样、只改写 100 条 AI 文本”，并新增 `Vamsi/T5_Paraphrase_Paws`（MIT，revision `0cdb80eb…`，model.safetensors SHA-256 `f4a7d691…`，891,646,390 字节）与 `cross-encoder/nli-deberta-v3-xsmall`（Apache-2.0，revision `a1508764…`，model.safetensors SHA-256 `4e4fc497…`，283,353,172 字节）两个本地权重；权重同样不进仓库/zip。
- **B54 稳定性复核**：不新增数据/权重；复用 HC3 `open_qa` 与 B53 的 `Vamsi/T5_Paraphrase_Paws`（MIT）、`cross-encoder/nli-deberta-v3-xsmall`（Apache-2.0），T5 只改写 100 条 AI 文本并扩到 seed 53/54/55 三次采样（缓存 `/tmp/b54_t5_ai_seed_{53,54,55}.json`），Qwen 仍为 B52 的 `/tmp/b52_paraphrase_cache.json`；冷启动复核重生成 Qwen 200 条与 T5 三个 seed，结果分别与 B52/B53 冻结缓存 200/200、100/100 逐条一致。
- **B55 Qwen 稳定性复核**：不新增数据/权重；复用同一 HC3 `open_qa` 子集与 B53 的 Qwen2.5-1.5B-Instruct GGUF（Apache-2.0，revision `91cad511…`，GGUF SHA-256 `6a1a2eb6…`，1,117,320,736 字节）和 NLI 权重；Qwen 只改写 100 条 AI 文本并扩到 seed 52/53/54 三次采样（seed 52 完整重生成 200 条，seed 53/54 各 100 条；缓存 `/tmp/b55_qwen_seed52_all200.json`、`/tmp/b55_qwen_ai_seed_{53,54}.json`，均为可再生缓存、不进仓库/zip）；冷启动无缓存重跑证实 seed 52 与 B53 严格 Qwen 指标逐项一致（max abs diff 0.0）；跨机器/跨 torch/CPU 版本确定性按用户口径不纳入指标。
- **尚未引入的候选**：其余领域数据锚点的三档分诊见 `frontier/DOMAIN_DATA_TRIAGE.md`，不把候选写成已验证。
