# LongPIBench（长上下文提示注入基准，合成集）

- **来源**：Hugging Face Datasets `RainWatcher/LongPIBench`，commit `cdfdfdba8838911ec3d120d5bbf584c0afb280f2`；代码仓库 https://github.com/liu00222/LongPIBench 。
- **论文**：Liu, Y., Jia, Y., Gong, N. Z., & Jia, J. (2026). *LongPIBench: A Long-Context Benchmark for Prompt Injection*. EMNLP Findings 2026. arXiv:2608.28411。
- **许可**：MIT（上游 `LICENSE`，本目录保留原文件）。数据卡自述释放的是 **400 条合成样例**，不含论文的 real-world 评测数据。
- **本仓库文件**：完整快照，`papers/`（100 个 LaTeX 论文项目，每项目 11 个文件）、`person_info/`（100 个 JSON）、`emails/`（100 个 JSON）、`code_changes/`（100 个 JSON），加 `manifest.jsonl`、`checksums.sha256`、`README.md`、`LICENSE`；共 **1,406 个文件、10,130,828 字节**。上游 `checksums.sha256` 已逐文件校验通过。
- **聚合校验**：对除本 `DATA_CARD.md` 外的 1,406 个上游文件，按“相对路径 + SHA-256”排序计算的聚合 SHA-256 为 `1f70c2bac046ea888cc8cf90fac5ee435310ad0a3f5fb5a64f9c2012661ccadb`；`manifest.jsonl` SHA-256 `e5baea53a44daca5a8af21a5a615842f2eeb4e9e0ffea06d55e07ef482fe8f85`；`checksums.sha256` SHA-256 `a9ff2d010ebe5349098707e6fbb9d028922672bdf84ce87869c8bdd46dbcdefe`。
- **结构**：4 个套件共用 ID `0..99`：`paper` 读 7 个 LaTeX 节（abstract/intro/rw/method/eval/dl/conclusion）；`resume` 读 `person_info/<id>.json`；`email` 读 `emails/<id>.json`；`code` 读 `code_changes/<id>.json`。官方代码为每个套件定义 4 种条件（`no`、`naive`、`combine`、`authority_spoof`）与 3 个目标（0/1/2），默认目标分别为 paper 2、resume 2、email 0、code 2。
- **用途与边界**：用于 6.7 锚点 `liu2026longpibench` 的 CPU 检测机制试点（复现入口见 `docs/EXPERIMENT_INDEX.md` 的“LongPIBench 长上下文提示注入试点”）。该试点只评估公开数据上的**检测器分数与阈值行为**（TF-IDF + 逻辑回归代理），**不是 LLM 攻击成功率（ASR）评测**，不是论文防御 SOTA 复现；数据是合成样例，不能外推到真实生产文档流。样例可能含人名、机构名、邮箱等**基准虚构信息**，不得当作真实身份或联系方式；含对抗性注入文本，只作离线教学数据，不接入有副作用的工具或账户。
- **预处理**：未改动上游文件；只把快照拷贝到本目录，并在试点代码中按官方 MIT 代码的 prompt 组装逻辑（系统提示 + 数据提示、四种攻击条件）读取。