# 前沿与公开数据实验复现索引

正文以实验名称引用下列实验；本表给出当前仓库中的脚本入口与输出文件。所有实验只使用 CPU，运行前请先按 `data/open/README.md` 准备公开数据或开源模型缓存。

| 实验名称 | 章节 | 脚本入口 | 冻结输出 |
|---|---|---|---|
| 前沿锚点解析探针 I | 2.4、2.5、2.7、2.8、3.2、3.3、3.6 | `labs/frontier/b37_anchor_probes.py` | `outputs/vApp/b37_anchor_probes.json` |
| 前沿锚点解析探针 II | 1.2、1.4、2.2、3.4、5.2、6.3、8.2、9.2 | `labs/frontier/b41_anchor_probes.py` | `outputs/vApp/b41_anchor_probes.json` |
| 前沿锚点解析探针 III | 0.3、1.1、2.3、3.1、4.3、4.4、5.2、5.4、6.5、7.3、8.1、9.3 | `labs/frontier/b42_anchor_probes.py` | `outputs/vApp/b42_anchor_probes.json` |
| 前沿锚点解析探针 IV | 0.6、1.1、1.3、1.7、3.4、4.2、4.5、4.7、4.8、8.3、9.1 | `labs/frontier/b43_anchor_probes.py` | `outputs/vApp/b43_anchor_probes.json` |
| 前沿锚点解析探针 V | 0.2、0.4、0.5、1.5、1.6、4.6、6.6、8.6、9.4 | `labs/frontier/b44_anchor_probes.py` | `outputs/vApp/b44_anchor_probes.json` |
| 前沿锚点解析探针 VI | 0.3、0.5、0.6、1.2、1.4、2.2、4.3、4.4、4.5、4.7、4.8、5.3、6.5、7.3、8.2 | `labs/frontier/b45_anchor_probes.py` | `outputs/vApp/b45_anchor_probes.json` |
| 领域数据试点（分布漂移、校准与遗忘） | 8.1、8.6、9.1 | `labs/frontier/b46_domain_data_pilots.py` | `outputs/vApp/b46_domain_data_pilots.json` |
| 公开数据审计（UCI Adult 官方文件字段级核对等） | 数据卡 | `tools/audit_open_data.py` | `outputs/vApp/b47_open_data_audit.json` |
| LongPIBench 长上下文提示注入试点 | 6.7 | `labs/frontier/b47_longpibench_pilot.py` | `outputs/vApp/b47_longpibench_pilot.json` |
| CODS 2025 榜单预测效度试点 | 6.6 | `labs/frontier/b48_leaderboards_pilot.py` | `outputs/vApp/b48_leaderboards_pilot.json` |
| SmolLM2-135M 压缩交互试点 | 3.5 | `labs/frontier/b49_compression_pilot.py` | `outputs/vApp/b49_compression_pilot.json` |
| 压缩稳定性、LoRA 多 seed 与 CPU 系统观测 | 3.5 | `labs/frontier/b50_compression_stability.py` | `outputs/vApp/b50_compression_stability.json` |
| tiny-SAE steering 机制试点 | 8.4 | `labs/frontier/b51_sae_steering_pilot.py` | `outputs/vApp/b51_sae_steering_pilot.json` |
| HC3 改写攻击鲁棒性试点（原始双向改写协议） | 9.2 | `labs/frontier/b52_paraphrase_robustness.py` | `outputs/vApp/b52_paraphrase_robustness.json` |
| 改写协议复核（严格 AI-only）与 T5 / NLI 扩展 | 9.2 | `labs/frontier/b53_paraphrase_protocol_replication.py` | `outputs/vApp/b53_paraphrase_protocol_replication.json` |
| T5 三 seed 稳定性与冷启动复核 | 9.2 | `labs/frontier/b54_t5_seed_stability.py` | `outputs/vApp/b54_t5_seed_stability.json` |
| Qwen 三 seed 稳定性复核 | 9.2 | `labs/frontier/b55_qwen_seed_stability.py` | `outputs/vApp/b55_qwen_seed_stability.json` |

## 通用复现约定

- 在仓库根目录用 `python -m labs.frontier...` 或 `python tools/...` 运行；依赖见 `pyproject.toml`。
- 模型权重不随仓库分发，按 `data/open/README.md` 的固定 revision 与 SHA-256 缓存到本机目录。
- 冻结 JSON 的 `runtime_sec` 是运行记录，随机器负载波动；正文数值以当前冻结 JSON 为准，复跑时不应要求 `runtime_sec` 完全相同。
- 实验边界与不能声称的结论，见各章正文、相关数据卡与 `docs/OUTPUT_SCHEMA.md`。