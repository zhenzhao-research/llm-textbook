# SmolLM2-135M 开源预训练权重卡（B49）

## 模型

- 模型：`HuggingFaceTB/SmolLM2-135M`（base 预训练小语言模型，非 instruct/chat）。
- 来源：https://huggingface.co/HuggingFaceTB/SmolLM2-135M
- 固定 revision / commit：`93efa2f097d58c2a74874c7e644dbc9b0cee75a2`（2025-02-06 最后更新）。
- 许可：**Apache License 2.0**（模型卡 `license: apache-2.0`；上游同时应保留 NOTICE/版权声明；本仓库只记录来源与哈希，不分发权重文件）。
- 参数量：**134,515,008**（safetensors BF16；`totalFileSize=269,060,552` 字节，约 256.6 MiB）。
- 架构：LlamaForCausalLM，30 层，hidden 576，9 个注意力头，3 个 KV 头，head_dim 64，intermediate 1536，vocab 49,152，tie_word_embeddings=true，max_position_embeddings=8192。
- 模型卡训练说明：135M 版本在 2 万亿 token 的公开/整理英文语料上预训练（FineWeb-Edu、DCLM、The Stack 等）；模型卡列出 HellaSwag 42.1、ARC 43.9、PIQA 68.4、MMLU 31.5 等零样本参考值。**这些是上游自报，不是 B49 的测量结果**，B49 不重跑这些基准。
- 下载方式：B49 脚本默认读取 `LLMBOOK_SMOLLM2_DIR`（本机 `~/models/smollm2-135m`）；若目录不存在，按固定 revision 使用 `huggingface_hub.snapshot_download` 缓存到 Hugging Face 默认缓存。**270 MB 权重不进入 Git 仓库/交付 zip**，交付包只含本卡、哈希与复现脚本。

## 文件哈希（SHA-256，本地复核）

| 文件 | 字节数（约） | SHA-256 |
|---|---:|---|
| `model.safetensors` | 269,060,552 | `80521b40281d6ce74e35c9282c22539e75aa0ac8578892b2a59955ef78d55da1` |
| `config.json` | 704 | `1d556eab73b69c7f11f64c557a2f9c6f440bd4c6b89bb2584a6b498c92603843` |
| `tokenizer.json` | 2.1 MB | `9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c` |
| `README.md`（模型卡） | 6.2 KB | 见上游固定 revision（B49 数据卡不复制全文） |

## 配套公开数据（复用 B46）

- `data/open/wikitext2/train_first8000_raw.txt`：Salesforce/wikitext `wikitext-2-raw-v1` 的 train 前 8,000 行拼接，2,354,946 字符，5,223 非空行；SHA-256 `4d71c04cf575d8d837fe71fcb4d3e3d07934ac851f75dd94752e6fe114889f5b`；许可 **CC BY-SA 3.0**（来源、派生与免责详见 `data/open/wikitext2/README.md`）。
- B49 的确定性切分：保留 `len(line.strip()) >= 40` 的行共 **3,777** 行；前 80% = **3,021** 行训练，后 20% = **756** 行测试。按 SmolLM2 分词器逐行分词后以 EOS id 0 连接（不加额外 bos）：训练流约 **430,156** token，测试流约 **105,258** token；只取前 24 个 128-token 块作 LoRA 训练（3,072 token）、前 16 个 128-token 块作 PPL 评测（2,048 token）。这是离线 CPU 教学切面，不是 WikiText-2 全量测试集 PPL，也不能与上游模型卡的零样本准确率直接比较。

## 用途与边界

- 用途：3.5 节 `nema2026compression` 的 **CPU 小模型压缩交互切面**——用真实开源预训练权重检查 INT8、NF4、25% L1 非结构化剪枝、量化/剪枝顺序与 LoRA 恢复在 135M 模型和 2,048 token 评测上的关系。
- **不是论文全量复现**：原论文用 4 个 2.7B–7B SLM、72 个压缩配置 + 48 个顺序分析；B49 是 135M 模型、1 个模型、1 个 seed、2,048 token PPL 的小切面，不能把 B49 的百分比当论文结论的定量验证。
- 方法实现是 PyTorch eager 的 **fake quant**（权重反量化后前向）与手工 L1 mask，不是 bitsandbytes / GPTQ / llama.cpp 的量化 kernel；因此：
  - 不报告真实 GPU 显存/时延收益；非结构化剪枝用稠密张量存储，**没有**真实内存/速度收益（只报告名义稀疏率与 PPL）；
  - `torch.ao.quantization.quantize_dynamic` 的 CPU 动态 INT8 作为额外对照（per-tensor、含激活量化、排除 `lm_head`），不等同于论文所用的 INT8 配方；结果对实现粒度敏感。
- **不是 LLM benchmark 准确率**：只有 WikiText-2 held-out 2,048 token 的下一 token 困惑度（PPL），未跑 HellaSwag/ARC/MMLU、生成质量或安全评测；不能外推到指令/对话模型、其他语言或其他模型规模。
- **LoRA 恢复是小预算代理**：r=8、α=16、7 个投影模块、6 步 AdamW（lr=3e-4，batch=4，128 token）、seed=49；仅用于比较“只加 LoRA 不压缩”与“压缩后加 LoRA”的对照，不能当成原论文 2.7B–7B 的训练配方或长期恢复效果。
- 计算环境：Linux、4 核 CPU、8 GB RAM、无 GPU；同一台云主机、同一 PyTorch/transformers/peft 版本、固定 seed；**同机稳定复现**，不声称跨平台数值一致。
- 数据/模型合规：Apache-2.0 权重只按需下载、不打包再分发；WikiText-2 节选沿用 CC BY-SA 3.0 署名与相同方式共享；未做全文 PII/版权逐条扫描，不把 WikiText 生成内容用于对外发布或安全结论。
- 与仓库其他批次关系：B46 用同一 WikiText 节选做 bigram 污染检测，B47 用 LongPIBench 做提示注入，B48 用 CODS 2025 做榜单预测效度；B49 首次加载真实开源预训练权重，但仍只测机制切面。