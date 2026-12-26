# SmolLM2-135M 权重卡（B49）

本目录不存放 270 MB 权重文件，只存放 `DATA_CARD.md` 与复现说明；权重按固定 revision 从 Hugging Face 拉取，落到 `LLMBOOK_SMOLLM2_DIR`（默认 `~/models/smollm2-135m`）或 Hugging Face 缓存。

- 模型：`HuggingFaceTB/SmolLM2-135M`，revision `93efa2f097d58c2a74874c7e644dbc9b0cee75a2`，Apache-2.0，134,515,008 参数。
- 数据：复用 `data/open/wikitext2/train_first8000_raw.txt`（CC BY-SA 3.0，SHA-256 `4d71c04c…`）；3,777 行按 80/20 切成 3,021 行训练、756 行测试，固定取 24 个训练块 + 16 个评测块（每块 128 token）。
- 运行：`LLMBOOK_SMOLLM2_DIR=/path/to/smollm2-135m python -m labs.frontier.b49_compression_pilot`；输出 `outputs/vApp/b49_compression_pilot.json`。
- 边界：CPU 小模型压缩交互切面（INT8/NF4/25% L1 剪枝/顺序/LoRA 对照），不是论文 2.7B–7B、72+48 配置的全量复现，也不是 benchmark 准确率或真实部署收益。