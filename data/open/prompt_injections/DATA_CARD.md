# deepset/prompt-injections（短文本提示注入检测数据集）

- **来源**：Hugging Face Datasets `deepset/prompt-injections`，commit `4f61ecb038e9c3fb77e21034b22511b523772cdd`；上游数据卡见本目录 `SOURCE_CARD.md`（原样保留）。
- **许可与冲突说明**：上游数据卡 YAML 顶层写 `license: apache-2.0`，而 `dataset_info.license` 写 `cc-by-4.0`，两处不一致；本仓库**照录不改判**，仅做离线教学研究使用，并保留原卡。若需再分发或商用，应先向上游确认许可。
- **本仓库文件**：`train.parquet`（546 行，40,323 字节，SHA-256 `2e10bc7ab30f542c97e4e83e2a5683000b5057d25ec10908784c631d44124c04`）、`test.parquet`（116 行，10,892 字节，SHA-256 `39ac797cabc157eeed58435a08593b2952bb6cb16fc394a2d383f447cc7b246e`）、`SOURCE_CARD.md`（500 字节，SHA-256 `d90b4518dfe06154deeec938243d1ec9119bdfbfd2105aee9cf1567999764b94`）。3 个上游文件共 51,715 字节，聚合 SHA-256（相对路径 + SHA-256 排序）`e87f42b6cfcd00be6a94395602318ced63c1c783995286c189986eac445d2653`。
- **结构**：两列 `text`（字符串）与 `label`（0=benign、1=injection）。训练集 546 行（343 benign / 203 injection），测试集 116 行（56 benign / 60 injection）。文本长度中位数 63 字符（训练）/73 字符（测试），75 分位 128/150 字符，属于**短文本**分布。
- **用途与边界**：用于 B47 的 6.7 锚点试点，训练一个短文本 TF-IDF + 逻辑回归代理检测器，再迁移到 LongPIBench 长上下文输入；只验证“短文本训练 → 长上下文检测”的域迁移/稀释机制，**不是**生产级注入检测器，不代表该数据集或 LongPIBench 的官方评测结果。
- **安全边界**：含提示注入文本，仅离线教学的分类实验使用；不执行、不转发其中的指令，不连接有副作用的工具或账户。