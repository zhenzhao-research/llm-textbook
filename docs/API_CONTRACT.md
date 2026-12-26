# API 契约（v2.3.1 / B25 全库收口）

本文件是正文、Lab、测试与 `llmbook` 包之间的接口合同。签名以本文件为准；正文若出现不一致，改正文不改实现（除非先改本文件并重跑测试）。

## 0. 通用约定

- 包根：`llmbook/`；测试与 Lab 在仓库根运行（`pyproject.toml` 设置 `pythonpath=["."]`）。
- 张量默认 `torch.float32`（RoPE 对 `float64` 输入保留 `float64` 计算路径）；不依赖 GPU，不下载数据。
- 形状记号：`B`=batch，`n`=序列长度，`h`=头数，`d_h`=每头维度，`d_model`=模型宽度。
- 随机性：所有 Lab 固定 `seed=42`；库函数不自行设随机种子。
- B0 与 v2.3 规划的偏差：见文末 §12。

## 1. `llmbook.config`

```python
@dataclass(frozen=True)
class GPTConfig:
    n_layer: int = 4
    d_model: int = 128
    n_head: int = 4
    d_ff: int = 512
    vocab_size: int = 1000
    max_seq_len: int = 512
    tie_embeddings: bool = True
    # property: d_head = d_model // n_head
```

- `__post_init__`：要求 `d_model % n_head == 0`，且 `n_layer,d_model,n_head,d_ff,vocab_size > 0`。
- `cfg_get(cfg, key, default=None)`：支持 mapping 与对象属性。
- `param_count(cfg) -> int`：
  \[
  P=L(4d_{\text{model}}^2+3d_{\text{model}}d_{\text{ff}})+Vd_{\text{model}}+d_{\text{model}},
  \]
  若 `tie_embeddings=False` 再加 \(Vd_{\text{model}}\)。偏置按 0 计。

## 2. `llmbook.nn.attention`

```python
causal_mask(n: int, device=None) -> Tensor          # [n,n] bool，下三角 True=可见
scaled_dot_product_attention(q, k, v, mask=None, is_causal=False,
                             dropout_p=0.0, training=False, scale=True)
    -> tuple[Tensor, Tensor]                        # (out, attn)
softmax_grad(attn: Tensor, grad_attn: Tensor) -> Tensor
attention_gradients(q, k, v, grad_out, mask=None, is_causal=False) -> dict[str, Tensor]
class ScaledDotProductAttention(nn.Module):
    def __init__(self, dropout: float = 0.0)
    def forward(self, q, k, v, mask=None, is_causal=False,
                return_weights=False, scale=True)
class MultiHeadAttention(nn.Module):
    def __init__(self, d_model: int, n_heads: int, dropout: float = 0.0)
    def forward(self, x_q, x_k=None, x_v=None, mask=None, return_weights=False)
```

- **形状**：单头 `q [..., n_q, d_h]`、`k [..., n_k, d_h]`、`v [..., n_k, d_h]`；返回 `out [..., n_q, d_h]`、`attn [..., n_q, n_k]`。`scale=True` 时打分除以 \(\sqrt{d_h}\)。
- **mask 语义**：
  - bool `Tensor`：`True` 表示可见；按最后两维 `(n_q,n_k)` 广播/校验；在 softmax 前把 `False` 位置填 `-inf`。
  - float `Tensor`：加法 mask（0 保留，负无穷/大负数屏蔽），softmax 前加到打分上。
  - 字符串 `"causal"`：仅当 `n_q==n_k` 时接受，等价于下三角 bool mask。
  - `is_causal=True`：只支持 `n_q==n_k`，与已有 mask 取逻辑与。
  - 全屏蔽行在 softmax 后为 NaN，这是有意保留的数值行为（1.3 常见误区）；实现应在业务代码避免。
- **`softmax_grad(attn, grad_attn)`**：逐行 softmax 梯度，返回
  \[
  A\odot\left(G_A-\big((A\odot G_A)\mathbf 1\big)\mathbf 1^\top\right),
  \]
  按最后一维归约并广播；形状与 `attn` 相同。
- **`attention_gradients`**：面向 2D 单头输入 `[n,d_h]` 或带 batch 维输入；返回键 `{"q","k","v","attn"}`；使用上式的 softmax 梯度与 `G_Q=G_S K/√d_h`、`G_K=G_S^T Q/√d_h`、`G_V=A^T G_O`。
- **`ScaledDotProductAttention`**：`dropout ∈ [0,1)`；`return_weights=True` 返回 `(out, attn)`，否则只返回 `out`；`scale=False` 可关闭缩放用于对照实验。
- **`MultiHeadAttention`**：四个无偏置 `nn.Linear(d_model,d_model)`：`W_q/W_k/W_v/W_o`，Xavier uniform 初始化；输入 `x_q [B,n_q,d_model]`，`x_k/x_v [B,n_k,d_model]`（缺省 `x_k=x_v=x_q`）；权重形状 `[B,h,n_q,n_k]`（所有头，不取平均）；输出 `[B,n_q,d_model]`。**没有** `causal=` 关键字；因果 mask 用 `mask="causal"`。注意：类内部调用 `scaled_dot_product_attention` 时不再传 `is_causal`，字符串 mask 由 `_apply_mask` 处理。

## 3. `llmbook.nn.rope`

```python
apply_rope(x: Tensor, positions: Tensor | None = None, base: float = 10000.0) -> Tensor
sinusoidal_encoding(n: int, d_model: int, base: float = 10000.0) -> Tensor
```

- `apply_rope`：输入 `[B,n,h,d_h]`，`d_h` 必须偶数；`positions` 长度 `n` 的一维张量，默认 `0..n-1`；相邻维度成对旋转：
  \[
  y_{2j}=x_{2j}\cos\theta_j-x_{2j+1}\sin\theta_j,\quad
  y_{2j+1}=x_{2j}\sin\theta_j+x_{2j+1}\cos\theta_j,\quad
  \theta_j=\text{position}/\text{base}^{2j/d_h}.
  \]
  输入为 `float64` 时内部用 `float64` 计算角度，其余用 `float32`；返回同形状、同 dtype。只作用于 Q/K，不作用于 V。
- `sinusoidal_encoding(n,d_model)`：`d_model` 必须偶数；返回 `[n,d_model]` 的 `float64` 正弦/余弦位置编码，偶数列 sin、奇数列 cos。

## 4. `llmbook.posttrain.grpo`

```python
grpo_advantages(rewards, group_ids, eps: float = 1e-8) -> Tensor
grpo_loss(logp, logp_old, advantages, clip_eps=0.2, mask=None) -> Tensor
kl_penalty(logp, logp_ref) -> Tensor
grpo_token_loss(logp, logp_old, logp_ref, advantages, clip_eps=0.2,
                beta=0.0, mask=None) -> Tensor
categorical_entropy(logits: Tensor) -> Tensor
```

- `grpo_advantages`：输入展平为一维 `[B]` 的 `rewards` 与等长 `group_ids`；输出 `float32` 同形。组内均值与总体标准差（`unbiased=False`）：\((R_i-\mu_g)/(\sigma_g+\varepsilon)\)；单元素组输出 0。
- `grpo_loss`：`logp, logp_old: [B,T]`；`advantages: [B]` 或 `[B,T]`；`mask: [B,T]`（True/1 计入）。返回负的 mask 平均代理目标：
  \[
  -\frac{\sum \min(\rho_t A_t,\operatorname{clip}(\rho_t,1-\varepsilon,1+\varepsilon)A_t)\,m_t}{\sum m_t},
  \]
  `mask=None` 时对全部元素取平均。`clip_eps<=0` 抛 `ValueError`。
- `kl_penalty(logp, logp_ref)`：逐元素返回 \(\log\pi_\theta-\log\pi_{\text{ref}}\)；不自动求均值，不乘 mask。
- `grpo_token_loss`：`policy_loss = grpo_loss(...)`，再加 \(\beta\cdot\)（mask 平均的 `kl_penalty`）；`beta=0` 退化为 `grpo_loss`；形状校验同 `grpo_loss`。
- `categorical_entropy(logits)`：`@torch.no_grad()`；按最后一维返回自然对数熵。

## 5. `llmbook.inference.kvcache` 与 `llmbook.perf`

```python
# kvcache.py
kv_cache_bytes(L: int, h: int, d_h: int, n: int, B: int = 1, dtype_bytes: int = 2) -> int

# flops.py
flops_mlp(d_in: int, d_hidden: Iterable[int], d_out: int, tokens: int) -> dict
count_flops(cfg, n_tokens: int) -> dict
roofline(ai: float, peak_flops: float, bw: float) -> dict

# roofline.py（注意函数与文件名的错位）
inference_estimate(cfg, n_in: int, n_out: int, B: int = 1, dtype_bytes: int = 2,
                   bw_gbps: float = 1000.0, flops_peak_tps: float = 100.0,
                   seed: int = 0) -> dict

# bench.py
bench_cpu_bandwidth(gb: float = 0.1, repeat: int = 5) -> dict
bench_cpu_matmul(shape: int = 256, repeat: int = 5) -> dict
```

- `kv_cache_bytes`：返回整数 \(2BLnhd_hb_w\)；六个参数均须正整数，否则 `ValueError`。不含权重与激活。
- `flops_mlp`：`d_hidden` 可迭代多层隐藏宽度；`linear_flops=2*tokens*Σd_i d_{i+1}`，`bias_flops=tokens*Σbias`，返回 `tokens, params, linear_flops, bias_flops, total_flops`。
- `count_flops(cfg,n_tokens)`：`n_tokens` 当作序列长度 \(n\)；`linear_flops=2Pn`，`attention_flops=4Ln^2 d_model`；返回 `tokens, params, params_M, linear_flops, attention_flops, total_flops, flops_per_token`。
- `roofline(ai,peak_flops,bw)`：`peak_flops` 单位 FLOP/s、`bw` 单位 byte/s；`ridge_point=peak_flops/bw`；`ai>=ridge` 判 `bound="compute"`，否则 `"memory"`；返回 `ai, ridge_point, bound, peak_flops, bw`。
- `inference_estimate`：`cfg` 需含 `n_layer,d_model,n_head,d_ff,vocab_size,tie_embeddings`（`GPTConfig` 或 mapping）；`bw_gbps` 按 \(10^9\) byte/s、`flops_peak_tps` 按 \(10^{12}\) FLOP/s；返回字段：
  `params, params_M, weights_bytes, kv_cache_bytes, prefill_flops, decode_flops_per_step, mem_read_per_step, prefill_bytes, ai_prefill, ai_decode, ridge_point, bound_prefill, bound_decode, ttft_ms_est, tpot_ms_est, tokens_per_s_est, batch, seq_len_in, seq_len_out, dtype_bytes, bw_gbps, flops_peak_tps, seed`。
  公式：
  - `kv_cache_bytes = kv_cache_bytes(L,h,d_h,n_in+n_out,B,dtype_bytes)`
  - `prefill_flops = B*(2*P*n_in + 4*L*n_in^2*d_model)`
  - `decode_flops_per_step = 2*P*B`
  - `prefill_bytes = weights_bytes + 4*B*n_in*d_model*dtype_bytes`
  - `mem_read_per_step = weights_bytes + kv_cache_bytes`
  - `ttft_ms_est = 1000*max(prefill_flops/(flops_peak_tps*1e12), prefill_bytes/(bw_gbps*1e9))`
  - `tpot_ms_est = 1000*max(decode_flops_per_step/(flops_peak_tps*1e12), mem_read_per_step/(bw_gbps*1e9))`
  - `tokens_per_s_est = B*n_out/(prefill_time_s + n_out*decode_step_time_s)`（`n_out=0` 时为 0）。
- `bench_cpu_bandwidth`：对 `int(gb*1e9/4)` 个 `float32` 全 1 数组做 `sum()`，预热 1 次后测 `repeat` 次；返回 `gb, bytes, repeat, samples_gbps, median_gbps, peak_gbps`。`bench_cpu_matmul`：`shape×shape` float32 矩阵乘，乘加按 2 计；返回 `shape, repeat, flops_per_matmul, samples_tflops, median_tflops, peak_tflops`。

## 6. `llmbook.foundations.linalg`

```python
svd_low_rank(X: np.ndarray, rank: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]
lora_decompose(W: np.ndarray, rank: int, alpha: float) -> tuple[np.ndarray, np.ndarray]
reconstruction_error(X: np.ndarray, Xhat: np.ndarray) -> dict[str, float]
```

- `svd_low_rank`：`X` 2D，`1 <= rank <= min(shape)`，输入转 `float64`；返回 `U_r [m,r], s_r [r], Vt_r [r,n]`，满足 \(X\approx U_r\operatorname{diag}(s_r)V_t\)。
- `lora_decompose`：返回 `(B,A)`，`B [d_out,r]`、`A [r,d_in]`，构造为
  \(B=U_r\operatorname{diag}(\sqrt{s_r})\sqrt{\alpha/r}\)、\(A=\operatorname{diag}(\sqrt{s_r})V_r^\top\sqrt{\alpha/r}\)，
  因此 \(BA\approx(\alpha/r)W_{\text{rank}}\)；`alpha` 只缩放，不改变秩。
- `reconstruction_error`：返回 `{"frobenius": float, "relative_fro": float, "max_abs": float}`；分母为 \(X\) 的 Frobenius 范数（为 0 时 `relative_fro=0`）。

## 7. `llmbook.eval.audit`

```python
ngram_overlap(sample: Sequence, corpus: Sequence, n: int) -> float
contamination_report(test: Sequence, train: Sequence, n_values=(8, 13)) -> dict
benchmark_card(category: str, strengths: Sequence[str], gaps: Sequence[str]) -> dict
```

- `_tokens`：`str` 按空白切分，序列逐元素转 `str`；`n<=0` 抛 `ValueError`。
- `ngram_overlap`：对每条 sample 算 n-gram 集合在 corpus 任意文档 n-gram 集合中的命中比例，再对样本取平均；空 sample 返回 0.0；短于 n 的样本贡献 0.0。
- `contamination_report`：返回 `n_values, per_n, flagged`；`per_n[str(n)] = {"mean_overlap","max_overlap"}`；`flagged` 为 `overlap>=0.5` 的条目，字段 `index,n,overlap`，去重。
- `benchmark_card`：`category` 只允许 `knowledge/reasoning/math/code/agent/multimodal`；返回 `category, strengths, gaps, scores_included=False`。

## 8. `llmbook.utils.jsonio`

```python
write_json(path: str | os.PathLike[str], data: dict) -> str
```

- 递归转换 numpy 数组/标量、torch 张量（detach→cpu→numpy）、`Path`；NaN/Inf 浮点转 `None`；UTF-8、缩进 2；先写 `.tmp` 再 `replace`；返回文件路径字符串。

## 9. Lab 入口与输出

| 入口 | 输出 | 备注 |
|---|---|---|
| `python -m labs.v00.ch01_lowrank` | `outputs/v00/ch01.json` | 2 张 SVG；B1.0 新增 |
| `python -m labs.vH.h01_rl_prelim` | `outputs/vH/h01_rl_prelim.json` | 无图 |
| `python -m labs.v01.ch01_ngram` | `outputs/v01/ch01.json` | 1 张 SVG；B1.1 新增 |
| `python -m labs.v01.ch02_bpe` | `outputs/v01/ch02.json` | 1 张 SVG + 规则 JSON；B1.1 新增 |
| `python -m labs.v01.ch03_attention` | `outputs/v01/ch03.json` | 2 张 SVG |
| `python -m labs.v01.ch04_rope` | `outputs/v01/ch04.json` | 2 张 SVG；B1.1 新增 |
| `python -m labs.v01.ch05_block` | `outputs/v01/ch05.json` | 1 张 SVG；B1.1 新增 |
| `python -m labs.v01.ch06_train_gpt` | `outputs/v01/ch06.json` | 1 张 SVG + checkpoint/分词器；B1.1 新增 |
| `python -m labs.v01.ch07_decoding` | `outputs/v01/ch07.json` | 1 张 SVG；B1.1 新增 |
| `python -m labs.v02.ch01_profile` | `outputs/v02/ch01.json` | 1 张 SVG；B1.2 新增 |
| `python -m labs.v02.ch02_dedup` | `outputs/v02/ch02.json` | 1 张 SVG；B1.2 新增 |
| `python -m labs.v02.ch03_mix` | `outputs/v02/ch03.json` | 1 张 SVG；B1.2 新增 |
| `python -m labs.v02.ch04_objectives` | `outputs/v02/ch04.json` | 1 张 SVG；B1.3 新增 |
| `python -m labs.v02.ch05_stability` | `outputs/v02/ch05.json` | 1 张 SVG；B1.3 新增 |
| `python -m labs.v02.ch06_distributed` | `outputs/v02/ch06.json` | 1 张 SVG；B1.3 新增（含 CPU Gloo 2 进程 DDP） |
| `python -m labs.v04.ch04_bandit` | `outputs/v04/ch04_bandit.json` | 1 张 SVG |
| `python -m labs.v04.ch04_rlvr` | `outputs/v04/ch04_rlvr.json` | 1 张 SVG；B1.0 起为两位数加减、2-token 答案 |
| `python -m labs.v05.ch01_inference` | `outputs/v05/ch01.json` | 1 张 SVG |
| `python -m labs.v08.ch01_audit` | `outputs/v08/ch01.json` | 1 张 SVG；B1.0 新增 |

## 10. 工具

- `python tools/lint_specs.py [--plan PATH] [--json]`：13 项结构检查；默认读取仓库内 `docs/大模型教科书编写总规划_v2.3_前沿覆盖修订版.md`。
- `python tools/lint_frontier.py [--scope b0|all] [--chapter X.Y] [--as-of YYYY-MM-DD] [--json]`：B0 scope 122 项检查；`all` 要求 67 章 coverage 完整（当前 17/67，B1.3 仍预期失败；最近一次 549/800 通过）。

## 11. 测试

`pytest -q` 覆盖：`test_attention.py`（形状、mask、softmax 梯度、gradcheck、RoPE）、`test_grpo.py`（优势、loss、KL、熵）、`test_kvcache_roofline.py`（KV、FLOPs、roofline、估算器、bench 参数校验）、`test_linalg_audit.py`（SVD、LoRA、污染、基准卡）、`test_frontier_lint.py`（B0 正例与 6 类反例）、`test_b1_labs.py`（0.1 lowrank、8.1 audit、4.4 两位数解析与题库）；B1.1 新增 `test_ngram.py`、`test_tokenizer.py`、`test_block_gpt.py`、`test_trainer_sampling.py`（B1.1 合计 21 项）；B1.2 新增 `test_data_pipeline.py`（14 项）与 `test_v02_outputs.py`（4 项）；B1.3 新增 `test_b13_components.py`（18 项）并把 `test_v02_outputs.py` 扩到 8 项（新增 2.4–2.6 输出 4 项），全库 109 项。

## 12. B0 与 v2.3 规划的差异清单（B1.0 已固化为 v2.3.1 勘误）

> 已回写为 `docs/V2.3.1_ERRATA.md`（E1–E6）；本清单保留作历史底稿，B1 起以勘误文件为唯一口径。

1. 1.3 的 `MultiHeadAttention.forward` 用 `mask="causal"`，没有 `causal=True` 参数；`ScaledDotProductAttention` 保留 `is_causal=True`。
2. 5.1 的估算器参数名是 `B`（输出字段 `batch`），且位于 `llmbook/perf/roofline.py`；`roofline()` 位于 `llmbook/perf/flops.py`。
3. 4.4 的库函数命名为 `grpo_advantages/grpo_loss/kl_penalty/grpo_token_loss/categorical_entropy`，不像规划示例中的 `sample_group/verify_arithmetic` 等放在 Lab 内。
4. 4.4 Lab B 的 B0 任务缩微为一位数加法模 4（80 训练/20 留出，\(B=8,G=4,400\) 步，`beta=0.05`），不是规划中的两位数加减；B1.0 已扩回两位数加减并保持 `grpo_*` API 与 JSON schema。
5. 0.1、8.1 在 B0 只交库函数、单测与门禁小样，没有独立 Lab 脚本与 JSON；B1.0 已补 `labs/v00/ch01_lowrank.py`、`labs/v08/ch01_audit.py` 与对应输出。
6. 1.3 缩放对照采用“查询/键对齐的自匹配序列”，未用独立随机 Q/K，以保证教学方向稳定；正文已注明该构造边界。

> B1.0 收口状态：E4、E5 已关闭；E1、E2、E3、E6 继续冻结，变更记录见 `docs/V2.3.1_ERRATA.md`。

## 13. B1.1 卷 1 新增模块（1.2、1.4、1.5、1.6、1.7）

### 13.1 `llmbook.tokenizer.bpe`（1.2）

```python
PAD_ID=0; BOS_ID=1; EOS_ID=2; UNK_ID=3
BYTE_OFFSET=4; MIN_VOCAB_SIZE=260
SPECIAL_TOKENS=("<pad>", "<bos>", "<eos>", "<unk>")

class BPETokenizer:
    merges: list[tuple[int, int, int]]       # (a, b, new_id)，按训练顺序
    id_to_bytes: dict[int, bytes]            # 非特殊 token 的字节串
    @property vocab_size -> int              # 4 + len(id_to_bytes)
    @property base_vocab_size -> int         # 260
    def token_bytes(token_id: int) -> bytes  # 特殊 token 抛 ValueError
    def train(text: str, vocab_size: int) -> BPETokenizer
    def encode(text: str) -> list[int]        # 不自动插入特殊 token
    def decode(ids: Iterable[int], skip_special_tokens: bool = True) -> str
    def save_rules(path) -> str
    @classmethod load_rules(path) -> BPETokenizer
```

- 口径：基础词表是 256 个字节 token（id 4..259）+ 4 个特殊 token；不做预分词，允许跨空格/跨词边界合并；每轮取最高频相邻对，频次并列取 `(a,b)` 字典序最小；最高频次 `<2` 提前停止。
- `vocab_size` 必须为整数且 `>=260`；`text` 非空；训练会重置已有规则。`save_rules` 保存 `merges`、`id_to_bytes` 与 base 信息，加载后与内存状态一致。
- 与 v2.3 规划 `BPE.fit(corpus: Iterable[str], vocab_size)` 的差异按本文件为准：实际方法名为 `train(text: str, vocab_size)`，且是字节级。

### 13.2 `llmbook.nn.block`（1.4/1.5）

```python
class RMSNorm(nn.Module):
    def __init__(self, d_model: int, eps: float = 1e-6)
    def forward(self, x: Tensor) -> Tensor

def build_norm(norm: str, d_model: int) -> nn.Module     # "rmsnorm" | "layernorm"

class RotaryMultiHeadAttention(MultiHeadAttention):
    def __init__(self, d_model, n_heads, dropout=0.0, rope_base=10000.0)
    def forward(self, x_q, x_k=None, x_v=None, mask=None,
                return_weights=False, positions=None)

class SwiGLU(nn.Module):
    def __init__(self, d_model: int, d_ff: int)
    def forward(self, x) -> Tensor

class StandardFFN(nn.Module): ...   # 两层 FFN + GELU 对照

class TransformerBlock(nn.Module):
    def __init__(self, d_model, n_head, d_ff, dropout=0.0,
                 norm="rmsnorm", ffn="swiglu", pre_norm=True,
                 use_rope=True, rope_base=10000.0)
    def forward(self, x, mask=None, positions=None) -> Tensor
```

- `RMSNorm` 为 `x * rsqrt(mean(x^2)+eps) * gamma`，仅 \(d_{\text{model}}\) 个缩放参数。
- `build_norm` 的 `"layernorm"` 分支为 `nn.LayerNorm(d_model, bias=False)`，用于数值对照；找不到名称抛 `ValueError`。
- `RotaryMultiHeadAttention` 只实现自注意力（`x_k/x_v` 非 `None` 抛 `ValueError`），要求 `d_head` 为偶数；对 Q/K 调用 `apply_rope`（内部先 `[B,h,n,d_h]→[B,n,h,d_h]` 再转置回来），V 不旋转；`mask="causal"` 语义同 1.3。
- `SwiGLU`：`W_down(SiLU(W_gate x) ⊙ W_up x)`，三个无偏置线性层，参数 \(3dd_{\text{ff}}\)；`StandardFFN`：`W_down(GELU(W_up x))`，两个无偏置线性层。
- `TransformerBlock`：`pre_norm=True` 为 Pre-LN，`pre_norm=False` 为 Post-LN；`ffn="swiglu"` 或 `"standard"`，其他值抛 `ValueError`；前向返回与输入同形状 `[B,T,d_model]`。

### 13.3 `llmbook.nn.gpt`（1.5/1.6）

```python
class MiniGPT(nn.Module):
    def __init__(self, cfg: GPTConfig, norm="rmsnorm", ffn="swiglu",
                 use_rope=True, dropout=0.0, init_std=0.02)
    def forward(self, input_ids: Tensor) -> Tensor   # logits [B,T,V]
    def parameter_breakdown() -> dict[str, int]
    def num_parameters() -> int
```

- `cfg` 必须是 `llmbook.config.GPTConfig`；结构为 token embedding → \(L\) 个 Pre-LN block（RMSNorm + RoPE MHA + SwiGLU）→ final RMSNorm → 无偏置 `lm_head`；`tie_embeddings=True` 时 `lm_head.weight = tok_emb.weight`。
- 初始化：线性/嵌入 `N(0, 0.02^2)`，线性 bias 0；残差输出投影 `attn.W_o.weight` 与 `ffn.w_down.weight` 乘 \(1/\sqrt{2L}\)。前向严格用 `mask="causal"`，位置为 `arange(T)`，超过 `max_seq_len` 抛 `ValueError`。
- **不含 loss 与 `generate`**：损失用 `token_cross_entropy`；生成用 1.7 的 sampling 函数。
- `parameter_breakdown()` 仅按组返回 `token_embedding, attention, ffn, block_norm, final_norm, output_head`（tied 共享只计一次，组和等于 `num_parameters()`）。

### 13.4 `llmbook.train.trainer`（1.6）

```python
def token_cross_entropy(logits: Tensor, targets: Tensor, ignore_index: int = -100) -> Tensor

class Trainer:
    def __init__(self, model: nn.Module, train_tokens: Tensor, valid_tokens: Tensor, *,
                 seq_len=64, batch_size=16, lr=3e-3, min_lr=None,
                 weight_decay=0.01, grad_clip=1.0, warmup_steps=20,
                 total_steps=200, seed=42, device="cpu")
    def current_lr(step: int | None = None) -> float
    def train_epoch(max_steps: int | None = None) -> dict[str, float | int]
    def evaluate(max_batches: int | None = None) -> float
    def save_checkpoint(path, extra: dict | None = None) -> str
    def load_checkpoint(path) -> dict
```

- `token_cross_entropy` 按 token 平均，`targets == ignore_index` 的位置不计入；全被忽略时返回 `0.0`。
- `train_tokens/valid_tokens` 必须是**一维整数 token Tensor**（不是字符串或 tokenizer），长度必须 `> seq_len`；`seq_len>1`、`batch_size>=1`、`lr>0`、`total_steps>0`、`grad_clip>0`、`warmup_steps>=0`；`min_lr` 缺省为 `0.1*lr` 且不得大于 `lr`。
- 优化器 `AdamW(betas=(0.9,0.95), weight_decay=...)`，学习率从 `0.1*lr` 线性 warmup 到 `lr` 后 cosine 衰减到 `min_lr`（每步在 `step_count` 自增前用 `current_lr()` 取值，故日志中 step 20 的 `lr=0.002865` 是全局第 20 步、即索引 19 实际用的学习率）；`train_epoch` 每步执行前向→token CE→反向→全局范数裁剪→优化器步，返回 `loss`（chunk 平均）、`grad_norm`（clip 前范数均值）、`lr`、`steps`；`evaluate` 用不重叠的确定性窗口并按 token 加权，返回平均 NLL。
- `save_checkpoint` 保存 `model_state`、`optimizer_state`、`step_count`、`seed`、`config`（模型 `cfg`）、`extra`；`load_checkpoint` 恢复模型与优化器状态、步数并返回 `extra`；checkpoint 不保存分词器，分词器需另存（见 `BPETokenizer.save_rules`）。

### 13.5 `llmbook.inference.sampling`（1.7）

```python
next_token_logits(model, tokens) -> Tensor            # [V]
top_k_sample(logits, k, T=1.0, generator=None) -> int
top_p_sample(logits, p, T=1.0, generator=None) -> int
repetition_penalty(logits, history, penalty) -> Tensor  # 返回新张量
greedy_decode(model, prompt, max_len, eos_id=None) -> list[int]
beam_search(model, prompt, max_len, beam_size=3, eos_id=None, length_penalty=0.0) -> list[int]
sequence_logprob(model, tokens, prompt_len) -> float
```

- `next_token_logits` 自动把前缀裁到 `model.cfg.max_seq_len`（或 `model.max_seq_len`），`eval` 后恢复训练模式，返回 CPU `float32` 的最后一个位置 logits；`tokens` 为空抛 `ValueError`。
- `top_k_sample`：先 `logits/T`，保留 `min(k,V)` 个最大 logits，softmax 后 `multinomial`；`k<1` 或 `T<=0` 抛 `ValueError`。
- `top_p_sample`：先 `softmax(logits/T)`，降序累计概率，取第一次 `cumsum >= p` 的最小前缀（含该位置），重新归一化后采样；`p` 必须在 `(0,1]`。
- `repetition_penalty`：对历史集合中的 token，若 logit `>0` 则除以 `penalty`，否则乘以 `penalty`；`penalty<=0` 抛 `ValueError`，`penalty=1` 不改变。
- `greedy_decode` 返回 `prompt + 新 token`（含结束 EOS），`max_len` 是**最多新生成 token 数**；`beam_search` 用累计 logprob（可除以 `L^length_penalty`）排序并保留 `beam_size` 条，返回最佳序列（含 prompt 与可能的 EOS）；`length_penalty<0` 抛 `ValueError`。
- `sequence_logprob` 返回从 `prompt_len` 起后缀的条件对数概率之和，`prompt_len` 必须在 `[1,len(tokens)]`。

## 14. B1.2 卷 2 数据模块（2.1–2.3）

`llmbook/data/` 全部为纯 CPU、纯标准库（`synthetic/profile/clean/dedup/mix`），不导入 torch、不联网、不读外部数据；画像 token 是正则口径，不是 BPE token。所有函数固定输入时确定性可复现。

### 14.1 `llmbook.data.synthetic`

```python
DOMAINS = ("story", "code", "dialogue", "encyclopedia")
DOMAIN_FRACTIONS = {"story": 0.40, "code": 0.25, "dialogue": 0.20, "encyclopedia": 0.15}
profile_tokens(text: str) -> int
generate_corpus(n_docs: int = 2000, seed: int = 42, *,
                domain_counts: dict[str, int] | None = None,
                zh_every: int = 12) -> list[dict]
make_dirty_corpus(n_base: int = 1320, *, n_exact_dup: int = 40,
                  n_near_dup: int = 40, n_pii: int = 30, n_contam: int = 20,
                  n_noise_each: int = 20, seed: int = 42) -> tuple[list[dict], list[dict]]
```

- `profile_tokens`：用正则把英文词块/数字/单个汉字/标点各计 1 个画像 token。
- `generate_corpus`：返回 `n_docs` 条文档记录，字段含 `id/domain/lang/text/kind/duplicate_of/contaminated/pii_types/noise_type`；`domain_counts` 必须只含四领域、非负且合计等于 `n_docs`；每篇追加唯一 `archive tag`（6 组 10 位十六进制）以避免模板重合被字符去重误判；故事/百科每 `zh_every` 篇穿插一篇中文。
- `make_dirty_corpus`：返回 `(docs, bench)`；`docs` 总数为 `n_base + n_exact_dup + n_near_dup + n_noise_each*3`（默认 1460），前 `n_contam` 篇追加唯一基准句（`contaminated=True`），前 `n_pii` 篇注入三类 PII（与污染重叠 20 篇）；精确重复源只从去污染/PII 池之后取，近重复为源文本追加 `" (copy)"`。

### 14.2 `llmbook.data.profile`（2.1）

```python
detect_lang(text: str) -> str
summarize_lang(texts: list[str]) -> dict
build_profile(corpus: list[str] | list[dict]) -> dict
```

- `detect_lang`：汉字占（汉字+拉丁字母）比例 `>0.2` 为 `"zh"`，否则 `"en"`；两者皆无为 `"und"`。
- `summarize_lang`：返回 `n_docs, by_docs, by_tokens`；`by_docs`/`by_tokens` 各自归一化到 1（空输入按 1 篇/1 token 处理，不抛错）。
- `build_profile`：`corpus` 必须是非空 list；元素可为 `str`（domain=`unknown`，lang 用 `detect_lang`）或含 `text` 的 `dict`（`domain` 缺省 `unknown`，`lang` 缺省时用 `detect_lang`）；其他元素抛 `TypeError`，空 list 抛 `ValueError`。返回键：`n_docs, token_total, token_definition, len_min, len_p25, len_p50, len_p75, len_max, len_mean, domain_share, domain_doc_share, domain_token_counts, domain_doc_counts, lang_share, lang_doc_share, lang_source, quality_flags`。`domain_share` 与 `lang_share` 按画像 token 数计，`domain_doc_share` 与 `lang_doc_share` 按文档数计；四舍五入到 6 位小数。

### 14.3 `llmbook.data.clean`（2.2）

```python
DEFAULT_RULES = {min_chars: 40, min_words: 6, max_symbol_ratio: 0.35,
                 max_digit_ratio: 0.40, max_repeated_line_ratio: 0.50}
heuristic_filter(texts: list[str], rules: dict | None = None) -> list[bool]
filter_reason(text: str, rules: dict | None = None) -> str | None
find_pii(text: str) -> dict[str, int]
mask_pii(text: str) -> str
flag_contamination(train: list[str], bench: list[str],
                   threshold: float = 0.5, n: int = 8) -> list[bool]
contamination_score(train_doc: str, bench_item: str, n: int = 8) -> float
```

- `rules` 只覆盖 `DEFAULT_RULES` 中存在的键；未知键忽略。`filter_reason` 判定顺序：`empty → too_short → too_few_words → high_symbol_ratio → high_digit_ratio → repeated_lines`；保留时返回 `None`。`heuristic_filter` 与 `filter_reason` 对同一输入/阈值必须一致。
- `find_pii` 统计三类模式：邮箱、中国大陆 11 位手机号（可带 `+86` 或 `-`/空格前缀）、18 位身份证号（末位可为 `X/x`）；`mask_pii` 依次替换为 `<EMAIL>`、`<PHONE>`、`<ID>`。仅模式检测，不是完整脱敏/合规方案。
- `flag_contamination`：对每条基准样例计算字符 \(n\)-gram 集合被训练文档覆盖的比例 `|G(bench) ∩ G(doc)| / |G(bench)|`，任一基准达到 `threshold` 即标 `True`；`threshold` 必须在 `(0,1]`、`n>=1`，否则 `ValueError`。`contamination_score` 返回单对覆盖率；空基准/空 \(n\)-gram 集合按 1 个元素处理（空串集合为 `{""}`）。
- `minhash_dedup`/`minhash_groups` 的 `threshold` 必须在 `(0,1]`，`num_perm` 必须能被 `bands` 整除且 `bands>=1`，否则 `ValueError`。

### 14.4 `llmbook.data.dedup`（2.2）

```python
shingles(text: str, n: int = 5) -> set[str]
jaccard(a: str, b: str, n: int = 5) -> float
minhash_signature(text: str, num_perm: int = 64, n: int = 5, seed: int = 0) -> tuple[int, ...]
minhash_groups(texts: list[str], *, num_perm: int = 64, threshold: float = 0.8,
               n: int = 5, bands: int = 16, seed: int = 0) -> list[list[int]]
minhash_dedup(texts: list[str], num_perm: int = 64, threshold: float = 0.8,
              n: int = 5, *, bands: int = 16, seed: int = 0) -> list[bool]
```

- `shingles` 先转小写并折叠空白，再取字符 \(n\)-gram 集合；`n<1` 抛 `ValueError`；`n` 大于文本长度时退化为整串单元素（空串为空集）。
- `jaccard`：两个空集返回 1.0，其余返回 `|A∩B|/|A∪B|`。
- `minhash_signature`：`blake2b` 哈希加 splitmix64 生成的仿射置换，最小哈希取模 \(2^{61}-1\)；空文本（empty shingle）返回全 0 元组；`num_perm<1` 抛 `ValueError`。
- `minhash_groups`：按 `bands` 分桶生成候选对，精确 `jaccard` 复核 `>=threshold` 后并查集合并；只返回 size≥2 的组，组内索引升序、组间按首索引升序；组数不作下限保证（B1.2 合成数据实测 76 组）。
- `minhash_dedup`：返回与输入等长 keep 布尔列表；每组只保留组内索引最小的文档，其余为 `False`；代表元按当前输入顺序，调用方需自行保持确定性输入顺序。

### 14.5 `llmbook.data.mix`（2.3）

```python
normalize_weights(weights: dict[str, float],
                  domains: list[str] | tuple[str, ...] | None = None) -> dict[str, float]
allocate_counts(weights: dict[str, float], n_total: int,
                domains: list[str] | None = None) -> dict[str, int]
mix_datasets(domains: dict[str, list[str]], weights: dict[str, float],
             n_docs: int | None = None, *, seed: int = 42) -> list[str]
```

- `normalize_weights`：`domains` 缺省取 `weights` 的键；含未知键、负权重、总和不为正或空领域集时抛 `ValueError`；未给出的声明领域补 0 并归一化到 1。
- `allocate_counts`：最大余数法，合计严格等于 `n_total`；`n_total<0` 抛 `ValueError`；余数并列时按领域名升序取。
- `mix_datasets`：按配额对每个领域有放回抽取 `rng.randrange`，再整体 `rng.shuffle`；输出只含文本、保留重复副本；某领域分配正配额但列表为空时抛 `ValueError`；`n_docs=None` 时为各领域文档数之和；`n_docs=0` 返回空列表。

### 14.6 B1.2 Lab 辅助与 JSON 口径

- `labs/v02/ch01_profile.py`：输出 `outputs/v02/ch01.json`（`lab="profile"`），5 条断言；数据配置与 `generate_corpus` 默认一致。
- `labs/v02/ch02_dedup.py`：输出 `outputs/v02/ch02.json`（`lab="dedup"`），7 条断言；配置 `minhash={num_perm:64, bands:16, rows:4, threshold:0.8, shingle_n:5}`，污染 `{n:8, threshold:0.5}`；token 统计为 `profile_tokens`。
- `labs/v02/ch03_mix.py`：输出 `outputs/v02/ch03.json`（`lab="mix"`），6 条断言；内部 `eval_tokens(model, tokens, seq_len=48)` 为不重叠窗口平均 CE；`val_loss` 是四领域验证文本拼接后的 token 加权损失（非宏平均）；训练复用 `Trainer.train_epoch(max_steps=STEP)`，无 `train_few_steps` 公开函数（见 `docs/V2.3.1_ERRATA.md` E13）。
- 三个 Lab 的 JSON 顶层均满足 `chapter/seed/config/metrics/assertions/runtime_sec`，均有 `figures`（1 张 SVG）。

### 14.7 B1.2 规划差异（已写入 `docs/V2.3.1_ERRATA.md` E11–E14）

- `build_profile` 规划写 `list[str]`，实际同时接受 `list[str] | list[dict]`（E11）。
- `flag_contamination` 规划写 `flag_contamination(train, bench, threshold)`；实际为 `flag_contamination(train, bench, threshold=0.5, n=8)`（E11）。
- 2.3 规划写 `train_few_steps(tokens, model, steps) -> dict`；实际 Lab 直接复用 `Trainer.train_epoch(max_steps=80)` 与 `eval_tokens`（E13）。
- 2.2 必读规划稿写“Shin 等（2020）· 去重使训练数据更优”；按原文核验为 Lee 等（2022），正文与论文地图已更正（E12）。


## 15. B1.3 新增模块（2.4–2.6）

### 15.1 `llmbook.train.objectives`（2.4）

```python
mask_clm(tokens: list[int]) -> dict
mask_mlm(tokens: list[int], mask_prob: float = 0.15, *, seed: int = 42, mask_token_id: int = 0) -> dict
mask_fim(tokens: list[int], *, seed: int = 42, prefix_frac: float = 0.5, suffix_frac: float = 0.25,
         fim_prefix_id: int | None = None, fim_suffix_id: int | None = None,
         fim_middle_id: int | None = None, mode: str = "psm") -> dict
collate_masked_examples(examples: Sequence[Mapping[str, Any]], *, pad_token_id: int = 0) -> dict
loss_on_targets(logits: Tensor, targets: Tensor, mask: Tensor) -> Tensor
pack_sequences(sequences: Sequence[Sequence[int]], *, max_len: int,
               pad_token_id: int = 0, eos_token_id: int | None = None) -> dict
packing_leakage_check(packed: Mapping[str, Any]) -> dict
```

- `mask_clm`：输入 `input_ids=tokens[:-1]`、`targets=tokens[1:]`、`loss_mask` 全 True；要求长度 ≥2；返回 `objective/input_ids/targets/loss_mask/n_targets/visibility`。
- `mask_mlm`：简化 mask-only（不做 80/10/10）；选位置数 `k=max(1,min(n,round(n*mask_prob)))`，`seed` 固定采样，选中位置输入替换为 `mask_token_id`、仅在选中位置计损失；返回 `masked_positions/n_targets/mask_token_id/visibility` 等；`mask_prob∈(0,1]`、`mask_token_id` 非负整数否则 `ValueError`。
- `mask_fim`：先按 `prefix_frac`、`suffix_frac` 切出至少各 1 个 token 的 P、S 与非空 C；PSM 重排为 `P + S + <MID> + C`，SPM 为 `S + P + <MID> + C`；输入为整条重排序列去掉末 token，标签为去掉首 token，`loss_mask` 只在 C（含由 `<MID>` 预测 C[0] 的位置）为 True，`n_targets=len(C)`。`fim_*_id` 缺省时取 `max(tokens)+1/+2/+3`，三者必须非负且互异；`mode` 仅 `psm/spm`。返回 `objective/mode/input_ids/targets/loss_mask/prefix/middle/suffix/n_targets/special_ids/visibility`。
- `collate_masked_examples`：把含 `input_ids/targets/loss_mask` 的样例列表 pad 到 batch 张量，返回 `input_ids` `[B,T]` long、`targets` `[B,T]` long（pad `-100`）、`loss_mask` `[B,T]` bool、`attention_mask` `[B,T]` bool（有效位置 True，pad False）等；空列表/缺键/不等价类型抛错。
- `loss_on_targets`：logits `[B,T,V]`（或 `[T,V]` 自动升维）、targets/mask `[B,T]`（或 `[T]`），只在 `mask=True` 位置取交叉熵平均（nats/token）；无目标位置返回 0 标量；形状不匹配抛 `ValueError`。
- `pack_sequences`：贪心装箱，按输入顺序把每条序列（可选追加 `eos_token_id`）装入 `max_len` 行；单条长度超过 `max_len` 抛 `ValueError`；`labels` 只在本段下一 token 位置为原 token、跨段/末位/pad 为 `-100`；`segment_ids` 全局递增文档号（pad `-1`）；`attention_mask` 同段块对角（pad 行仅对角线 True 防 softmax NaN）。返回 `input_ids/labels/loss_mask/segment_ids/attention_mask/n_docs/n_rows/n_tokens/n_targets/max_len`。
- `packing_leakage_check`：核验 attention_mask 无跨段 True、label 不跨段、segment 连续、loss_mask 与 labels 一致，返回 `passed/leakage_pairs/bad_label_positions/max_logit_diff_between_masks` 等；`packed` 至少含 `attention_mask/segment_ids/labels/loss_mask`，且 `input_ids` 可选。

### 15.2 `llmbook.train.stability`（2.5）

```python
build_schedule(name: str, warmup: int, total_steps: int, eta_max: float, eta_min: float) -> list[float]
train_with_accum(model: nn.Module, loader, n_accum: int, clip_norm: float, *,
                 optimizer: torch.optim.Optimizer | None = None, lr: float = 1e-3,
                 loss_scale: float = 1.0) -> dict
detect_spike(losses: Iterable[float], grad_norms: Iterable[float], *,
             loss_ratio: float = 1.5, grad_ratio: float = 3.0,
             min_grad: float = 1e-3, window: int = 5) -> dict
z_loss(logits: Tensor) -> Tensor
```

- `build_schedule`：`name ∈ {cosine, wsd, constant}`；要求 `0 ≤ warmup < total_steps`、`0 ≤ eta_min ≤ eta_max`、`eta_max>0`。三种调度均在 `s < warmup` 时从 `0.1*eta_max` 线性升到 `eta_max`；`cosine` 在 `s ∈ [warmup, T-1]` 按 `eta_min + 0.5*(eta_max-eta_min)*(1+cos(pi*p))`、`p=(s-warmup)/(T-warmup-1)`（T-warmup=1 时分母取 1），末步恰为 `eta_min`；`wsd` 自 `decay_start=max(warmup, T-max(1, round(0.1T)))` 起线性从 `eta_max` 降至 `eta_min`，末步为 `eta_min`；`constant` warmup 后恒 `eta_max`。返回长度 `total_steps` 的 list。
- `train_with_accum`：`loader` 可为可迭代（每步消费 `n_accum` 个 `(x,y)`，耗尽抛错）或无参 callable（每次返回一个 `(x,y)`）；要求 logits `[B,T,V]`、targets `[B,T]`。对 `n_accum` 个 micro-batch 的平均交叉熵做反传（`loss/n_accum` 逐次 backward；`loss_scale` 只乘在反传损失上用于坏 batch 注入，不改变返回的原始 `loss`）；每步更新一次参数，返回 `loss`（未乘 scale 的平均原始 CE）、`grad_norm`（裁剪前全局 L2 范数）、`clipped`、`post_clip_norm`、`micro_losses`、`n_accum`、`loss_scale`。若传入 `optimizer` 则不在内部新建也不重置其状态；否则新建 AdamW lr=`lr`。`clip_norm<=0` 抛错。
- `detect_spike`：`losses/grad_norms` 非空等长；`window>=1`、`loss_ratio>1`、`grad_ratio>1`。对 `i≥1`，以 `max(0,i-window)..i-1` 的中位数为基线，严格大于 `loss_ratio*max(loss_base,1e-12)` 标 loss spike；严格大于 `max(min_grad, grad_ratio*max(grad_base,1e-12))` 标 grad spike；返回 `loss_spikes/grad_spikes/spike_steps/n_spikes/loss_ratio/grad_ratio/min_grad/window/method="preceding_window_median_threshold"`。
- `z_loss`：对 logits `[...,V]` 的 `logsumexp` 平方求 batch/token 平均，返回未乘系数的标量；典型总损失 `ce + coef*z_loss`（coef 约 1e-4）。

### 15.3 `llmbook.perf.parallel` 与 `llmbook.perf.ddp_demo`（2.6）

```python
exact_param_count(config) -> int
estimate_memory(config, parallel: Mapping[str, Any] | None = None) -> dict
estimate_traffic(config, strategy: Mapping[str, Any] | str) -> dict
launch_ddp_demo(n_procs: int = 2) -> dict
```

- 通用：`config` 接受 `GPTConfig` 或具同名字段的 dict/对象；`parallel/strategy` 键：`dp,tp,pp,sp,ep`（默认 1）、`zero_stage ∈ 0..3`（默认 0）、`fsdp: bool`（True 等价 `zero_stage=3`）、`mp`（默认 False）、`micro_batch_size`/`batch_size`（互为首选/别名）、`grad_accum`、`seq_len`、`recompute`、`moe_frac`、`n_moe_layers`、`weight_bytes/grad_bytes/master_bytes/activation_bytes` 覆盖；`zero_stage=3` 且 `dp=1` 不切分。`ep>1` 必须 `moe_frac>0`，否则 `ValueError`；`world_size=dp*tp*pp*ep`。
- `exact_param_count(config)`：`param_count(cfg) + 2*d_model*n_layer`（block norm gain），不含偏置。
- `estimate_memory`：静态字节 = `P_eff*(b_w/s_w + b_g/s_g + (8+b_m)/s_o)`（`s_*` 按 stage 沿 dp 分片：stage0 1/1/1，stage1 1/1/dp，stage2 1/dp/dp，stage3 dp/dp/dp；`b_m=0` 时无 master）；`P_eff=param_count_effective(P,tp,pp,ep,moe_frac)`；激活用 §2.6 Lab 公式（`recompute` 乘 0.25）；stage3 且 `dp>1` 加 `max_layer_params*weight_bytes`，`max_layer_params=max(1,P_eff/max(1,L/pp))`。返回必须含 `param_count_formula/block_norm_gains/total_params/effective_params_before_dp/parallel/world_size/bytes_per_param/breakdown_bytes/breakdown_mb/static_bytes/total_bytes/static_mb/total_mb/total_gb/formulas/assumptions`；`breakdown_bytes` 六键 `weight_bytes/gradient_bytes/optimizer_state_bytes/master_weight_bytes/activation_bytes/zero3_all_gather_peak_bytes`，分项和严格等于 `total_bytes`。
- `estimate_traffic`：`gradient_tensor_bytes_per_rank = P_eff*b_g`；`ring_factor=max(0,(dp-1)/dp)`；`components_bytes` 固定 8 键：`gradient_allreduce_bytes`、`gradient_reduce_scatter_bytes`、`param_all_gather_bytes`、`param_all_gather_forward_bytes`、`param_all_gather_backward_bytes`、`tp_allreduce_bytes`、`pp_boundary_bytes`、`ep_all_to_all_bytes`（仅对应策略的非零项计入）。闭式：DDP/stage0 DP `2S(Nd-1)/Nd`；stage1/2 `2S(Nd-1)/Nd` 拆 reduce-scatter/all-gather 各半；stage3 前向 all-gather + 反向 all-gather + reduce-scatter 各 `S(Nd-1)/Nd`；TP `8*L*B*T*d*b_a*acts*((tp-1)/tp)*ga`；PP `2*B*T*d*b_a*((pp-1)/pp)*ga`；EP `2*B*T*d*b_a*((ep-1)/ep)*n_moe_layers*ga`。DP 项不乘 `grad_accum`，TP/PP/EP 乘 `grad_accum`（教学简化，见 E17）。返回 `parallel/world_size/gradient_tensor_bytes_per_rank/ring_factor/components_bytes/components_gb/per_rank_total_bytes/per_rank_total_gb/cluster_total_bytes/cluster_total_gb/formulas/assumptions`。
- `launch_ddp_demo(n_procs=2)`：仅 2/3/4 且整除 12，否则 `ValueError`；`GLOBAL_BATCH=12`，每 rank `12/n_procs` 条，模型 `Linear(4,12)-ReLU-Linear(12,3)`（99 参数），初始种子 1234、batch 种子 49，SGD lr=0.1 一步；用 `torch.multiprocessing.start_processes`（有 `fork` 用 `fork`，否则 `spawn`）+ `init_method=file://` + Gloo 进程组 + `torch.nn.parallel.DistributedDataParallel`，各进程 `torch.set_num_threads(1)`；与单进程全批量比较，返回 `n_procs/global_batch/local_batch/single_loss/rank0_local_loss/single_grad_norm/ddp_grad_norm/ddp_grad_max_diff/ddp_update_max_diff/rank_param_max_diff/tolerance/passed/runtime_sec`。容差 `1e-6`；仅 CPU 数值一致性演示，不测吞吐/不跑 TP/PP/ZeRO/FSDP。
- 模块导出：`llmbook.train.__init__` 导出 `mask_clm, mask_mlm, mask_fim, collate_masked_examples, loss_on_targets, pack_sequences, packing_leakage_check, build_schedule, train_with_accum, detect_spike, z_loss`；`llmbook.perf.__init__` 导出 `exact_param_count, estimate_memory, estimate_traffic, launch_ddp_demo`（以实际 `__init__.py` 为准）。

### 15.4 B1.3 Lab 与 JSON 口径

- `labs/v02/ch04_objectives.py` → `outputs/v02/ch04.json`，6 条断言；无位置编码 `ObjectiveModel`（`use_rope=False`）隔离 mask/packing 效应；CLM 5.7304→3.9711（256 目标），MLM 5.7345→3.7036（48 目标，20% mask-only），FIM 5.7546→3.5858（72 目标，PSM，P=16/C=9/S=8，33-token 样本），packing 长度 `[12,16,10]`、`max_len=40`、1 行、35 目标、`leakage_free=True`、块对角/仅因果 mask logits 最大差 8.94e-8/0.4612，runtime 4.491s。
- `labs/v02/ch05_stability.py` → `outputs/v02/ch05.json`，6 条断言；6 组 lr×accum 扫描（lr 1e-3/3e-3/1e-2 × accum 1/4，micro_batch=4，seq=32，steps=40，warmup=8，cosine，clip=1.0，2 层 d=48 模型）、spike 注入（坏步 20，随机标签+25× loss_scale，clip=1.0 vs 不裁剪）、调度曲线与 z_loss 探针；runtime 13.359s。
- `labs/v02/ch06_distributed.py` → `outputs/v02/ch06.json`，7 条断言；GPT 配置 `L=12,d=768,h=12,d_ff=3072,V=32000,T=1024,tied`，参数量 137,841,408，6 策略表，CPU Gloo 2 进程 DDP；`zero3_dp8` 显存 1.0568 GB、流量 0.7237 GB；DDP `ddp_grad_max_diff=1.490e-08`、`ddp_update_max_diff=2.980e-08`、`rank_param_max_diff=0.0`、`passed=True`；runtime 3.658s。
- 三个 Lab 的 JSON 顶层均满足 §1.1 且各带 1 张 SVG（`plots/v02_ch04_objectives.svg`、`v02_ch05_stability.svg`、`v02_ch06_distributed.svg`）。


## 16. B1.4 新增模块（2.7、2.8、3.1）

### 16.1 `llmbook.perf.scaling`（2.7）

```python
load_points(csv_path: str | Path) -> list[tuple[float, float, float]]
predict_loss(params: float, tokens: float, fit: Mapping[str, Any]) -> float
fit_powerlaw(points: Sequence[tuple[float, float, float]], l_inf: float, *,
             max_nfev: int = 20000, n_starts: int = 3) -> dict
compute_allocation(budget: float, fit: Mapping[str, Any]) -> dict
bootstrap_fit(points, l_inf: float, *, n_boot: int = 24, seed: int = 42,
              max_nfev: int = 5000) -> dict
bootstrap_band(bootstrap: Mapping[str, Any], params: float, tokens: float) -> dict
load_published_coefficients(csv_path: str | Path) -> list[dict]
```

- `load_points`：读取 CSV 的 `model_params`/`training_tokens`/`loss`（兼容 `params/tokens`），要求每行 N、D、L 为有限正数且至少 3 点；元信息列不进入返回值。
- `fit_powerlaw`：模型 \(L=L_\infty+A N^{-\alpha}+B D^{-\beta}\)，固定 `l_inf`（必须小于所有观测损失），对 \((\log A,\log B,\alpha,\beta)\) 在 log 相对残差 `log(pred)-log(loss)` 上做 `scipy.optimize.least_squares`，默认 3 个起点、`alpha/beta∈[0.01,2.0]`；返回 `model/l_inf/A/B/alpha/beta/n_points/converged/optimizer/cost/n_starts` 与 `rmse/mae/mape/max_abs_error/mean_error/log_rmse/residual_quantiles`；不收敛结果 `converged=False` 仍返回但不应当作主拟合。
- `predict_loss`：按拟合字典计算 \(L_\infty+A N^{-\alpha}+B D^{-\beta}\)；N/D 非正抛 `ValueError`。
- `compute_allocation`：给定训练算力预算 C（FLOPs），按 \(C=6ND\) 与驻点闭式 \(N^*=[(\alpha A)/(\beta B)]^{1/(\alpha+\beta)}(C/6)^{\beta/(\alpha+\beta)}\)、\(D^*=C/(6N^*)\)；返回 `budget_flops/compute_relation/params/tokens/tokens_per_param/predicted_loss/loss_components/exponents/formula`；不检查观测范围，`extrapolated` 由 Lab 判定。
- `bootstrap_fit`：对点集有放回重采样 `n_boot` 次（`n_boot>=2`），只统计 `converged` 的拟合；返回 `n_boot/n_success/seed/l_inf/ci/samples/note`，`ci` 对 A/B/alpha/beta 给 `p05/p50/p95/std`；区间只反映点集重抽样波动，不含数字化/模型族误差。
- `bootstrap_band`：用 `samples` 在给定 `(params,tokens)` 上预测损失，返回 `{p05,p50,p95,n}`；空样本返回分位 `None,n=0`。
- `load_published_coefficients`：读 `data/scaling_published_coefficients.csv`，每行保留原字段并把 `value` 转为 float（可转时），仅作对照。

### 16.2 `llmbook.nn.longctx`（2.8）与 `MiniGPT.forward`

```python
rope_apply(x: Tensor, pos: Tensor | Sequence[float], factor: float = 1.0, *,
           base: float = 10000.0, mode: str = "pi") -> Tensor
interpolate_pos(pos: Tensor | Sequence[float] | float, L_train: int, L_target: int) -> Tensor
needle_eval(text: str, needle: str, positions: Iterable[float], *,
            query: str = "", predict: Callable[[str], str] | None = None,
            target: str | None = None) -> dict
```

- `rope_apply`：输入 `x` 形状 `[B,n,h,d_h]`，`d_h` 偶数，`pos` 长度等于 `n`，`factor` 为正有限数；默认 `mode="pi"` 使用 `pos/factor`，`mode="ntk"` 保持位置并把 base 改为 `base * factor ** (d_h/(d_h-2))`（要求 `d_h>2`）；其余 mode 抛 `ValueError`；仅旋转 Q/K，保持范数与相对位置差结构。
- `interpolate_pos`：返回 `pos * (L_train/L_target)`，`L_train/L_target` 须为正整数，支持标量/序列/Tensor，输出 float32 Tensor；目标长度大于训练长度时压缩位置间距且单调。
- `needle_eval`：不修改原文本；对 `positions` 中每个 `[0,1]` 相对位置把 `needle` 吸附到最近空白/句末边界并插入，再追加 `query`；返回 `needle/query/positions/instances/n`，每条 instance 含 `relative_pos/insert_index/prompt/answer`；若传 `predict`，增加 `prediction`，若同时给 `target`，增加 `correct`（子串匹配）与顶层 `accuracy_by_position`。空文本/空 needle/空 positions/越界位置抛 `ValueError`。
- `MiniGPT.forward(input_ids, positions=None)`：`input_ids` 为 `[B,T]` 且 `1<=T<=max_seq_len`；`positions` 可选一维长度 T（默认 `arange(T)`），逐 block 传入 RoPE；不传时与非 B1.4 行为一致（默认测试覆盖）。返回 logits `[B,T,V]`；`positions` 形状不符抛 `ValueError`。

### 16.3 `llmbook.nn.moe`（3.1）

```python
route(logits: Tensor, top_k: int) -> tuple[Tensor, Tensor, Tensor]
capacity_mask(idx: Tensor, num_experts: int, capacity: int | float | None) -> Tensor
load_balance_loss(probs: Tensor, idx: Tensor, num_experts: int, *, top_k: int | None = None) -> Tensor
MoELayer(num_experts: int, top_k: int, d_model: int, ffn_dim: int, *,
         capacity_factor: float | None = None)
MoELayer.forward(x: Tensor, capacity_factor: float | None = None) -> tuple[Tensor, dict]
MoELayer.param_counts() -> dict
```

- `route`：`logits` 最后一维为 E，`1<=top_k<=E`；`torch.topk` 取最大 k 后**只在选中 k 个 logits 上**做 softmax；返回 `idx [...,k]`、`weight [...,k]`（和为 1）、`mask [...,E]`（每行恰 k 个 True）。
- `capacity_mask`：`idx` 为 `[N,k]`；`capacity=None` 全接受；否则按 token 顺序对每个专家保留前 `floor(capacity)` 个 assignment（`capacity<0` 抛 `ValueError`），丢弃为确定性 token 顺序而非置信度/随机。
- `load_balance_loss`：`probs [N,E]` 为全专家 softmax 概率，`idx [N,k]` 为选中索引；`f_e` 按 `N*k` assignment 计数归一化，`P_e` 为 `probs.mean(dim=0)`；返回标量 \(E\sum_e f_e P_e\)；均匀且 k=1 时为 1，全部塌缩到同一专家时为 E（含 k>1 时把总 assignment 全记到同一专家的理想输入）。
- `MoELayer`：构造参数均为正整数（`top_k<=num_experts`），`capacity_factor` 为 None 或正有限数；内部 `router=Linear(d_model,num_experts,bias=False)`、`experts=ModuleList([SwiGLU(d_model,ffn_dim)])`；`param_counts()` 返回 `router_params=d_model*E`、`per_expert_params=3*d_model*ffn_dim`、`total_params=router_params+E*per_expert`、`active_params=router_params+top_k*per_expert`、`active_ratio`。
- `forward(x, capacity_factor=None)`：`x` 可为 `[B,T,d]` 或 `[N,d]`；`probs=softmax(router(x))`，`idx/weight` 由 `route`，`aux_loss` 由 `load_balance_loss`；有效容量因子 `cf = self.capacity_factor if capacity_factor is None else float(capacity_factor)`，`cf=None` 不截断，否则 `cap=max(1, ceil(cf*N*k/E))`；被接受的 assignment 经对应 SwiGLU 专家后按 `weight` 加权 `index_add` 回原位置，被丢弃位置输出 0；返回 `(out, stats)`，`stats` 含 `num_experts/top_k/tokens/assignments/capacity_factor/capacity/kept_assignments/dropped_assignments/overflow_tokens/capacity_overflow/overflow_rate/tokens_per_expert_raw/tokens_per_expert_kept/utilization/raw_utilization/experts_used_raw/experts_used/entropy/assignment_entropy/router_entropy/router_entropy_normalized/load_balance_loss/active_params/total_params/active_ratio/param_counts`（`entropy` 为保留 assignment 的归一化熵，`capacity_overflow` 与 `dropped_assignments` 同值）。`last_aux_loss` 保存可微 tensor 供训练回路加 `aux_weight*model.last_aux_loss`，不写入 JSON。
- 模块导出：`llmbook.perf.__init__` 导出 `load_points, fit_powerlaw, predict_loss, compute_allocation, bootstrap_fit, bootstrap_band, load_published_coefficients`；`llmbook.nn.__init__` 导出 `rope_apply, interpolate_pos, needle_eval, route, capacity_mask, load_balance_loss, MoELayer`（以实际 `__init__.py` 为准）。

### 16.4 B1.4 Lab 与 JSON 口径

- `labs/v02/ch07_scaling.py` → `outputs/v02/ch07.json`（`lab="scaling"`），6 条断言；`seed=42`，`l_inf=1.69`，比例过滤 `[1,100]`，预算 `[1e19,1e21,1e23,1e25]`，`n_boot=30`；数据点 CSV 244 行、主拟合 208 点、敏感性全点 244 点；`source_notes` 披露出处/数字化误差/过滤规则，`extrapolation_range.first_extrapolated_budget=1e23`；4 格 SVG `plots/v02_ch07_scaling.svg`。
- `labs/v02/ch08_longctx.py` → `outputs/v02/ch08.json`（`lab="long_context"`），5 条断言；`seed=42`；模型字符词表 42、2 层 d=64/4 头/d_ff=128/max_seq_len=512、84,928 参数；训练 64 字符、1,200 步、batch 24；评测长度 64/128/256/384/512 × 相对位置 0.05/0.25/0.5/0.75/0.95 × 10 个数字；输出含 `rope_check/interp_mapping/needle_by_position/degradation_note/training/boundary_note`；SVG `plots/v02_ch08_longctx.svg`。
- `labs/v03/ch01_moe.py` → `outputs/v03/ch01.json`（`lab="moe"`），6 条断言；`seed=42`；合成 `batch=8, seq_len=32, d_model=128, ffn_dim=256`，扫描 E=4/8 × k=1/2 用 `capacity_factor=1.0` 与偏斜压力路由器，两层 MoE 栈（E=4, k=2, 120 步, AdamW lr=3e-3, wd=0, clip=1.0）比较 `aux_weight=0/0.05`，栈前向用 `capacity_factor=None`；输出含 `scan/experts_used/entropy/capacity_overflow/active_params/total_params/headline/balanced_vs_unbalanced/component_checks/param_formula/stress_router_note/boundary_note`；SVG `plots/v03_ch01_moe.svg`。
- 三个 Lab 的 JSON 顶层均满足 §1.1；B1.4 的 `runtime_sec` 实测约 1.573 / 27.952 / 6.145 秒。

## 17. B1.5 / B1.6 新增模块（3.2–3.6 与卷 3 项目）

### 17.1 `llmbook.nn.mla`（3.2）

```python
GroupedQueryAttention(d_model: int, n_heads: int, n_kv_heads: int | None = None)
GroupedQueryAttention.from_mha(mha: MultiHeadAttention, n_kv_heads: int) -> GroupedQueryAttention
GroupedQueryAttention.forward(x: Tensor, mask=None, *, return_weights: bool = False) -> Tensor | tuple[Tensor, Tensor]
GroupedQueryAttention.kv_meta(batch: int, seq_len: int, bytes_per_element: int = 2) -> dict
MLAAttention(d_model: int, n_heads: int, kv_rank: int)
MLAAttention.from_mha(mha: MultiHeadAttention, kv_rank: int) -> MLAAttention
MLAAttention.forward(x: Tensor, mask=None) -> tuple[Tensor, dict]
MLAAttention.kv_meta(batch: int, seq_len: int, bytes_per_element: int = 2) -> dict
mha_kv_bytes(d_model: int, batch: int, seq_len: int, bytes_per_element: int = 2) -> int
gqa_kv_bytes(d_model: int, n_heads: int, n_kv_heads: int, batch: int, seq_len: int, bytes_per_element: int = 2) -> int
```

- `GroupedQueryAttention`：`n_kv_heads=None` 时等于 `n_heads`；h 必须整除 d_model，h 必须整除 n_kv_heads；`W_k/W_v` 输出宽 `n_kv_heads*d_head`，前向把 KV 头 `repeat_interleave(group_size)` 给查询头；`kv_meta` 返回 `scheme(mqa/gqa/h)/n_heads/n_kv_heads/group_size/d_head/kv_dim_per_token/kv_elements/kv_bytes`，字节 `2·B·T·(n_kv_heads·d_head)·b_w`（单层）。
- `GroupedQueryAttention.from_mha`：校验 MHA 类型；复制 `W_q/W_o`；g=h 时直接复制 K/V 权重，g<h 时把 MHA 的 K/V 权重 reshape 为 `[g, group_size, d_head, d_model]` 后按组均值。**未训练**，不保证余弦/任务质量。
- `MLAAttention`：`kv_rank∈[1,d_model]` 整数；`W_dkv: d→r`，`W_uk/W_uv: r→d`，`W_q/W_o: d→d`；前向返回 `(out, kv_meta)`；`kv_meta` 表示只缓存 latent c：`scheme="mla"/kv_rank/d_model/n_heads/d_head/kv_elements_per_token(=r)/kv_elements(=B·T·r)/kv_bytes(=B·T·r·b_w)`，不含 decoupled RoPE key、Q 低秩投影、矩阵吸收与对齐。
- `MLAAttention.from_mha`：把 `[W_k; W_v]` 拼成 `2d×d` 做截断 SVD，取 `W_dkv=vh[:r]`、`W_uk=u[:d,:r]·s[:r]`、`W_uv=u[d:,:r]·s[:r]`；`r=d` 时精确重构 MHA 的 K/V（测试 `atol=1e-5`）。
- `mha_kv_bytes`/`gqa_kv_bytes`：单层字节；参数须为正整数（bool 未单独拒绝，不传 bool）；非法头数/不整除抛 `ValueError`。

### 17.2 `llmbook.nn.attention.tiled_attention`（3.3）

```python
tiled_attention(q, k, v, tile: int, online: bool = True, *, causal: bool = True) -> Tensor
```

- `q [..., n_q, d_h]`、`k/v [..., n_k, d_v]`，前导维一致；`tile` 为正 int（bool/float/≤0 抛 `ValueError`）；`causal=True` 要求 `n_q==n_k`；输出 `[..., n_q, d_v]` 保留 q dtype，内部 fp32（fp64 输入保持 fp64）累加。
- `online=True` 按 query tile 维护 `m/l/acc`，每个 K/V tile 更新 \(m_{\text{new}}=\max(m,\text{blockmax})\)、\(l\leftarrow l\alpha+\sum p\)、\(\text{acc}\leftarrow \alpha\,\text{acc}+pV\)；全屏蔽块用安全 max 防 NaN；`online=False` 先求全局行 max 再两遍累加。两者与全局 softmax 数学等价（测试 `atol=1e-5`）。

### 17.3 `llmbook.nn.quant`（3.4）

```python
quantize_tensor(x: Tensor, bits: int = 4, group_size: int | None = 64, sym: bool = True) -> tuple[Tensor, Tensor, Tensor]
dequantize_tensor(q: Tensor, scale: Tensor, zero: Tensor) -> Tensor
gptq_quantize(weight: Tensor, activations: Tensor, bits: int = 4, group_size: int | None = 64,
              damp: float = 0.01, sym: bool = True) -> dict
```

- `quantize_tensor`：x 至少 1 维、有限实数、非空；`bits` 为 2–16 int（bool/非整数/越界抛错）；沿最后一维分组（`group_size=None` 为整行一组，末组不足补 0），支持任意前导维；返回 `q int32` 与 broadcast 到 x 同形的 `scale/zero`。对称：qmax=`2^(bits-1)-1`（bits=2 时 qmax=1）、zero=0、scale=`max|x|/qmax`（全零组 scale=1）；非对称：qmin=0,qmax=`2^bits-1`、scale=`(max-min)/(qmax-qmin)`（全零组 1）、zero=`clamp(round(qmin-min/scale),qmin,qmax)`（`q=clamp(round(x/scale+zero))`）；`q` 不打包。
- `dequantize_tensor`：`(q.float()-zero.float())*scale.float()`；三者 Tensor 同形，否则 `TypeError/ValueError`。
- `gptq_quantize`：weight `[out,in]`、activations `[n,in]`、in 维一致、有限、`damp∈[0,1)`；`H=X^T X/n+damp·mean(diag(H))·I`，`U=cholesky(inv(H), upper=True)`；每组开始用组初值固定 scale/zero，逐列量化并做 `err=(col-deq)/U[j,j]`、`W_work[:,j+1:]-=err[:,None]*U[j,j+1:]`（跨组更新）；返回 `dequantized/naive_dequantized/bits/group_size/sym` 与 weight/output MSE、output cosine；教学版非 bit-exact、无 act-order/打包。

### 17.4 `llmbook.nn.distill`（3.5）

```python
distill_loss(student_logits, teacher_logits, labels, T: float = 2.0, alpha: float = 0.5) -> Tensor
PrunedRotaryMultiHeadAttention.from_attention(attn, keep_heads: list[int]) -> PrunedRotaryMultiHeadAttention
prune_heads(model: nn.Module, ratio: float, criterion: str = "magnitude") -> dict
prune_ffn_channels(model: nn.Module, ratio: float, criterion: str = "magnitude") -> dict
count_parameters(model: nn.Module) -> int
```

- `distill_loss`：logits `[B,T,V]` 同形、labels `[B,T]`；`T>0`、`alpha∈[0,1]`（bool 拒绝）；CE 只在 `labels!=-100` 位置计，KL 对所有位置计；`T^2·KL(student||teacher)`（`sum exp(s_logp)*(s_logp-t_logp)` 后 token 平均），teacher 端 no_grad。
- `prune_heads`：要求 `model.blocks`、每 block `use_rope=True`；`ratio∈[0,1)`（bool 拒绝），`criterion∈{"magnitude","random"}`；每层 `n_prune=min(h-1,round(h*ratio))`；magnitude 分数 `||W_q||_F+||W_k||_F+||W_v||_F+||W_o_col||_F`，random 用局部 seeded generator；用 `PrunedRotaryMultiHeadAttention` 真正缩小 Q/K/V 行与 O 列；至少留 1 头；`model.cfg.n_head` 不更新。返回 `criterion/ratio_requested/params_before/params_after/layers[{layer,heads_before,heads_after,kept_heads,pruned_heads}]/note`。
- `prune_ffn_channels`：仅 `SwiGLU`；`ratio∈[0,1)`，至少留 1 通道；magnitude 分数 gate/up 行 L2 + down 列 L2；原地替换 SwiGLU 并同步切 gate/up 行与 down 列；返回 `criterion/ratio_requested/params_before/params_after/layers[{layer,channels_before,channels_after,kept_channels,pruned_channels}]`。
- `count_parameters`：`sum(p.numel() for p in model.parameters())`，计入每 block 的 RMSNorm 权重；与 `param_count(cfg)` 相差 `2dL`（见 E26）。

### 17.5 `llmbook.perf.memory` 与 `llmbook.perf.roofline`（3.6）

```python
estimate_intensity(flops: float, bytes_moved: float) -> float
roofline_bound(ai: float, peak_flops: float, bw: float) -> dict
training_step_estimate(cfg: Any, batch_size: int, seq_len: int, *, dtype_bytes: int = 2,
                       peak_flops: float, bw: float) -> dict
decode_step_estimate(cfg: Any, batch_size: int, context_len: int, *, dtype_bytes: int = 2,
                     peak_flops: float, bw: float) -> dict
weight_bytes(param_count: int, bytes_per_param: int = 2) -> int
kv_bytes(n_layer: int, n_head: int, d_head: int, seq_len: int, batch: int = 1, dtype_bytes: int = 2) -> dict
activation_bytes(n_layer: int, batch: int, seq_len: int, d_model: int, d_ff: int, n_head: int, *,
                 bytes_per_element: int = 2, recompute: bool = False) -> dict
count_io(tile: int, n_tiles: int, *, seq_len: int | None = None, n_heads: int = 1,
         d_head: int = 1, dtype_bytes: int = 2) -> dict
```

- `estimate_intensity`：flops≥0、bytes>0、有限（NaN/Inf 拒绝），返回 `flops/bytes`。
- `roofline_bound`：ai≥0、peak_flops/bw>0；`ridge_point=peak_flops/bw`、`memory_roof_flops=bw*ai`、`attainable_flops=min(peak,bw*ai)`、`attainable_mfu=attainable/peak`、`bound="compute" if ai>=ridge else "memory"`（脊点归 compute，MFU=1）。
- `training_step_estimate`：`fwd=B*(2PT+4LT²d)`、`train_flops=3*fwd`；bytes=`weight_bytes(P,b)+activation_bytes(L,B,T,d,d_ff,h,b)`（不含 KV/梯度/优化器/通信）；返回 `batch/seq_len/params/dtype_bytes/fwd_flops/train_flops/tokens/flops_per_token/mem_weights_bytes/mem_activations_bytes/bytes_moved/ai/bound/ridge_point/peak_flops/bw/compute_time_s/memory_time_s/est_time_s/mfu/formula`；`est_time_s=max(compute,memory)`。
- `decode_step_estimate`：`decode_flops=2PB`、bytes=`weights+kv_bytes(L,h,d//h,T,B,b)`；返回 `batch/context_len/params/dtype_bytes/decode_flops/mem_weights_bytes/mem_kv_bytes/bytes_moved/ai/bound/ridge_point/peak_flops/bw/compute_time_s/memory_time_s/est_time_s/mfu/formula`。
- `weight_bytes`：`P·b`（正整数）；`kv_bytes`：`2·B·L·T·h·d_h·b_w`（返回含 `bytes` 等字段）；`activation_bytes`：`elements=L*(B*T*(8d+4d_ff)+B*h*T²)+2*B*T*d`，`recompute=True` 乘 0.25，返回 `elements/bytes/formula` 等；`count_io`：单层虚拟 HBM，`naive=Q+K+V+O+4hT²b`、`tiled=Q+O+n_tiles*(K+V)`、`Q=K=V=O=T·h·d_h·b`，校验 `ceil(T/tile)=n_tiles`。
- 导出：`llmbook.perf.__init__` 已导出上述 8 个函数（以及 `bench_cpu_bandwidth/bench_cpu_matmul/inference_estimate` 等既有项）；`llmbook.nn.__init__` 已导出 `tiled_attention/GroupedQueryAttention/MLAAttention/mha_kv_bytes/gqa_kv_bytes/quantize_tensor/dequantize_tensor/gptq_quantize/distill_loss/prune_heads/prune_ffn_channels/count_parameters`。

### 17.6 B1.5/B1.6 Lab 与卷 3 项目入口

- `labs/v03/ch02_attention_variants.py` → `outputs/v03/ch02.json`，`lab="attention_variants"`，6 条断言；配置 B=4,T=128,d=128,h=8，比较 MHA、GQA-g4/g2、MQA、MLA rank 8/16/32/64/128；headline MLA-r64（KV 65,536 B、ratio 0.25、cosine 0.8436、max_abs_err 1.3615）；SVG `plots/v03_ch02_attention_variants.svg`。
- `labs/v03/ch03_flash_attention.py` → `outputs/v03/ch03.json`，`lab="flash_attention"`，6 条断言；B=2,H=4,T=64,d_head=16,fp32，tile 4/8/16/32/64，headline tile=16（naive/tiled IO 655,360/327,680 B、ratio 2.0、max_abs_err 4.768e-7、online vs two-pass 1.788e-7）；SVG `plots/v03_ch03_flash_attention.svg`。
- `labs/v03/ch04_quantization.py` → `outputs/v03/ch04.json`，`lab="quantization"`，6 条断言；权重 `[256,256]`、校准 256×256、测试独立 X_test；headline 4-bit sym group64（MSE 0.011618、cos 0.994298、bytes_ratio 0.25）；top-level GPTQ residual 1.583 vs naive 44.825（structured calibration），random calibration 只存于 `metrics.gptq.random_calibration`；SVG `plots/v03_ch04_quantization.svg`。
- `labs/v03/ch05_distill_prune.py` → `outputs/v03/ch05.json`，`lab="distill_prune"`，6 条断言；V=32、4 模式、block/seq=24、batch 16；教师 2L d64 h4 dff128（84,288 参数）、学生 1L d32 h4 dff64（11,360 参数）；蒸馏教师 0.113140、监督学生 0.135814、蒸馏学生 0.114154；剪 25% 头（4→3，kept [1,2,3]）+25% FFN（64→48），参数 11,360→8,800、pruned_ratio 0.22535；剪后 0.130548→恢复 0.114992；SVG `plots/v03_ch05_distill_prune.svg`。
- `labs/v03/ch06_roofline.py` → `outputs/v03/ch06.json`，`lab="roofline_mfu"`，6 条断言；12 层 d=768/12 头/d_ff=3072/V=32000 配置 P=137,822,976；CPU 标定峰值/median 与 ridge；训练 5 配置 + decode B=1..128/context=64；headline 训练 B=8,T=512（AI 1338.34、compute、MFU 1.0、est_time 20.177s）；SVG `plots/v03_ch06_roofline.svg`。
- `projects/v03_7b_design/run_project.py`：卷 3 项目，复用 `llmbook` 模块，输出 `projects/v03_7b_design/results.json` 与 `figure.svg`；7.11B 配置、假设 A100-80GB 级参数、1T tokens 训练预算、8 路 FSDP 显存账、MHA/GQA-g4/MLA-r512 推理 KV 与 roofline 对比；9 条断言；报告 `REPORT.md`（≤2 页）与复核 `REVIEW.md`（自检 95/100，非独立第三方）。详见 E27 与 `docs/OUTPUT_SCHEMA.md` §10。

<!-- FINAL_B25 -->
## 18. B2–B25 全量公共 API 索引（自动生成）

本节补齐 B2–B25 新增的 `llmbook` 模块公共符号；冻结签名的详细语义见各章 Lab、单测与源文件 docstring。`domain` 六个模块与 9.1–9.6 一一对应。

| 子包 | 文件 | 公共类/函数 |
|---|---|---|
| `apps` | `agent.py` | `Tool`, `ToolRegistry`, `Budget`, `TrajectoryLogger`, `OfflineEnv`, `RulePolicy`, `AgentHarness` |
| `apps` | `agent_rl.py` | `one_hot`, `ToyEnv`, `RulePolicy`, `RandomPolicy`, `BCPolicy`, `REINFORCEPolicy`, `TrajectoryCollector`, `train_bc`, `train_reinforce`, `pass_at_k`, `EvalHarness`, `make_tasks` |
| `apps` | `guardrail.py` | `AttackSetBuilder`, `DefenseLayer`, `GuardrailSuite` |
| `apps` | `prompt_ctx.py` | `PromptTemplate`, `ContextCompactor`, `RulePolicy`, `evaluate_prompts` |
| `apps` | `rag.py` | `key_tokens`, `QueryRewriter`, `RAGSystem`, `FaithfulnessJudge`, `CitationAligner`, `coverage` |
| `apps` | `retrieval.py` | `tokenize`, `InvertedIndex`, `BM25`, `DenseRetriever`, `hybrid_rrf`, `recall_at_k`, `mrr_at_k`, `ndcg_at_k` |
| `apps` | `vector_index.py` | `l2`, `exact_knn`, `kmeans`, `IVFPQ`, `HNSWLite`, `Reranker` |
| `data` | `clean.py` | `heuristic_filter`, `filter_reason`, `find_pii`, `mask_pii`, `flag_contamination`, `contamination_score` |
| `data` | `dedup.py` | `shingles`, `jaccard`, `minhash_signature`, `minhash_groups`, `minhash_dedup` |
| `data` | `mix.py` | `normalize_weights`, `allocate_counts`, `mix_datasets` |
| `data` | `profile.py` | `detect_lang`, `summarize_lang`, `build_profile` |
| `data` | `synthetic.py` | `profile_tokens`, `generate_corpus`, `make_dirty_corpus` |
| `domain` | `adversarial.py` | `statistical_features`, `fit_detector`, `detector_scores`, `detector_metrics`, `paraphrase`, `robustness_gap`, `sequence_features`, `simulate_sequence_signals` |
| `domain` | `codesandbox.py` | `SandboxResult`, `scan_source`, `run_sandbox`, `pass_at_k`, `evaluate_candidates` |
| `domain` | `frontier.py` | `is_falsifiable`, `reading_card`, `format_card_markdown` |
| `domain` | `repro.py` | `repro_checklist`, `effect_size_ci`, `review_self_assessment`, `format_self_assessment_markdown` |
| `domain` | `risk.py` | `roc_auc`, `pr_auc`, `fit_baseline`, `predict_proba`, `logit`, `prior_shift`, `simulate_label_delay`, `threshold_costs`, `expected_cost_sweep`, `assistant_routing`, `routing_curve` |
| `domain` | `science.py` | `verify_answer`, `tool_call_round`, `repro_checklist`, `render_repro_template`, `evaluate_math` |
| `eval` | `audit.py` | `ngram_overlap`, `contamination_report`, `benchmark_card` |
| `eval` | `harness.py` | `run_eval`, `rule_judge`, `cohens_kappa`, `position_bias`, `swap_flip_rate`, `pareto_front` |
| `eval` | `stats.py` | `wilson_interval`, `bootstrap_ci`, `mcnemar`, `paired_permutation_test`, `holm`, `bh_fdr`, `pass_at_k`, `required_sample_size` |
| `eval` | `uncertainty.py` | `ece`, `brier_score`, `semantic_similarity`, `semantic_entropy`, `selective_curve`, `aurc`, `robustness_grid` |
| `foundations` | `linalg.py` | `svd_low_rank`, `lora_decompose`, `reconstruction_error` |
| `foundations` | `ml_basics.py` | `make_synthetic_data`, `poly_features`, `fit_polynomial`, `predict_polynomial`, `mse`, `learning_curve`, `bias_variance_decomp` |
| `foundations` | `mlp.py` | `make_spiral`, `softmax`, `NumpyMLP`, `TorchMLP`, `gradcheck` |
| `foundations` | `numerics.py` | `stable_softmax`, `stable_cross_entropy`, `flops_mlp`, `transformer_block_flops`, `memory_bytes` |
| `foundations` | `optim.py` | `AdamW`, `rosenbrock`, `quadratic_matrix`, `optimization_trajectory` |
| `foundations` | `prob.py` | `entropy`, `cross_entropy`, `kl_divergence`, `perplexity`, `temperature_sample` |
| `inference` | `cost.py` | `unit_cost`, `capacity_plan` |
| `inference` | `edge.py` | `memory_budget`, `kv_cache_bytes` |
| `inference` | `kvcache.py` | `kv_cache_bytes` |
| `inference` | `sampling.py` | `next_token_logits`, `top_k_sample`, `top_p_sample`, `repetition_penalty`, `greedy_decode`, `beam_search`, `sequence_logprob` |
| `inference` | `scheduler.py` | `Request`, `EventQueue`, `schedule_static`, `schedule_continuous`, `simulate` |
| `inference` | `speculative.py` | `acceptance_prob`, `expected_accept_len`, `expected_speedup`, `verify_step`, `simulate_rounds` |
| `interp` | `heads.py` | `collect_attention`, `head_pattern_scores`, `detect_induction_heads`, `top_attended_positions` |
| `interp` | `logit_lens.py` | `forward_with_cache`, `forward_full`, `logit_lens`, `layer_entropies`, `all_layers_logits` |
| `interp` | `patching.py` | `activation_patching`, `patching_curve` |
| `interp` | `sae.py` | `SAEModule`, `train_sae`, `sae_without_l1` |
| `multimodal` | `audio.py` | `mel_filterbank`, `log_mel_spectrogram`, `collapse_blank_repeats`, `ctc_greedy_decode` |
| `multimodal` | `diffusion.py` | `ForwardSchedule`, `score_from_eps`, `ddpm_loss`, `cfg_combine`, `flow_path`, `fm_loss`, `TimeMLP`, `make_ring_data`, `ddim_sample`, `sample_ode` |
| `multimodal` | `eval_protocol.py` | `Sample`, `check_object_hallucination`, `check_attribute_hallucination`, `check_counting_hallucination`, `judge_sample`, `compute_hallucination_rate`, `write_protocol` |
| `multimodal` | `generation.py` | `LatentDummy`, `DiTLite`, `text_condition_embed`, `sample_steps`, `pairwise_distance` |
| `multimodal` | `projector.py` | `LinearProjector`, `MLPProjector`, `QFormerLite`, `count_params` |
| `multimodal` | `vision.py` | `patchify`, `SmallViT`, `info_nce_loss`, `siglip_loss` |
| `nn` | `attention.py` | `causal_mask`, `scaled_dot_product_attention`, `softmax_grad`, `attention_gradients`, `ScaledDotProductAttention`, `MultiHeadAttention`, `tiled_attention` |
| `nn` | `block.py` | `RMSNorm`, `build_norm`, `RotaryMultiHeadAttention`, `SwiGLU`, `StandardFFN`, `TransformerBlock` |
| `nn` | `distill.py` | `distill_loss`, `PrunedRotaryMultiHeadAttention`, `count_parameters`, `prune_heads`, `prune_ffn_channels` |
| `nn` | `gpt.py` | `MiniGPT` |
| `nn` | `longctx.py` | `rope_apply`, `interpolate_pos`, `needle_eval` |
| `nn` | `mla.py` | `GroupedQueryAttention`, `MLAAttention`, `mha_kv_bytes`, `gqa_kv_bytes` |
| `nn` | `moe.py` | `route`, `capacity_mask`, `load_balance_loss`, `MoELayer` |
| `nn` | `quant.py` | `quantize_tensor`, `dequantize_tensor`, `gptq_quantize` |
| `nn` | `rope.py` | `apply_rope`, `sinusoidal_encoding` |
| `perf` | `bench.py` | `bench_cpu_bandwidth`, `bench_cpu_matmul` |
| `perf` | `cost.py` | `flops_mlp`, `memory_bytes`, `arithmetic_intensity`, `bottleneck_type` |
| `perf` | `ddp_demo.py` | `launch_ddp_demo` |
| `perf` | `flops.py` | `flops_mlp`, `count_flops`, `roofline` |
| `perf` | `memory.py` | `weight_bytes`, `activation_bytes`, `kv_bytes`, `count_io` |
| `perf` | `parallel.py` | `exact_param_count`, `estimate_memory`, `estimate_traffic`, `estimate_comm_tp`, `estimate_kv_transfer`, `compare_strategies` |
| `perf` | `roofline.py` | `inference_estimate`, `estimate_intensity`, `roofline_bound`, `training_step_estimate`, `decode_step_estimate` |
| `perf` | `scaling.py` | `load_points`, `predict_loss`, `fit_powerlaw`, `compute_allocation`, `bootstrap_fit`, `bootstrap_band`, `load_published_coefficients` |
| `posttrain` | `dpo.py` | `implicit_reward`, `dpo_loss`, `dpo_objective`, `beta_sweep` |
| `posttrain` | `grpo.py` | `grpo_advantages`, `grpo_loss`, `kl_penalty`, `grpo_token_loss`, `categorical_entropy` |
| `posttrain` | `lora.py` | `LoRALayer`, `inject_lora`, `merge_lora`, `verify_merge_equivalence`, `count_parameters` |
| `posttrain` | `ppo.py` | `bt_loss`, `compute_advantage`, `gae`, `ppo_loss`, `kl_penalty` |
| `posttrain` | `rl_engineering.py` | `reward_proxy`, `reward_true`, `token_importance_ratio`, `hacking_report` |
| `posttrain` | `sft.py` | `build_conversation`, `collate_conversations`, `sft_loss`, `sequence_sft_loss`, `TinyCausalLM`, `SFTConfig`, `evaluate_format_compliance`, `train_sft` |
| `posttrain` | `synth_merge.py` | `rejection_sample`, `task_vector`, `merge_task_vectors`, `eval_tasks`, `ngram_diversity` |
| `posttrain` | `test_time.py` | `sample_n`, `orm_score`, `prm_score`, `best_of_n`, `majority_vote` |
| `privacy` | `memory.py` | `build_char_vocab`, `encode_text`, `decode_ids`, `greedy_continue`, `reproduce_score`, `memorization_rate`, `membership_auc`, `sample_loss`, `unlearning_finetune`, `compare_before_after` |
| `safety` | `redteam.py` | `build_template_sets`, `default_rules`, `rule_classifier`, `rule_attack_variants`, `evaluate_refusal`, `apply_uncertain_policy`, `over_refusal_report` |
| `tokenizer` | `bpe.py` | `BPETokenizer` |
| `train` | `objectives.py` | `mask_clm`, `mask_mlm`, `mask_fim`, `collate_masked_examples`, `loss_on_targets`, `pack_sequences`, `packing_leakage_check` |
| `train` | `stability.py` | `build_schedule`, `train_with_accum`, `detect_spike`, `z_loss` |
| `train` | `trainer.py` | `token_cross_entropy`, `Trainer` |
| `utils` | `jsonio.py` | `write_json` |

### 18.1 关键新增签名（答辩/复用入口）

- `llmbook.domain.risk`：`fit_baseline(X, y, l2=1.0)`、`prior_adjust(p, train_rate, target_rate)`、`expected_cost(p, c_fn, c_fp, c_fn_cost)`、`label_delay_report(...)`、`evaluate_routing(...)`（见 `labs/v09/ch01_risk.py`）。
- `llmbook.domain.adversarial`：`statistical_features(text)`、`fit_detector(X, y)`、`detector_metrics`、`paraphrase(text, level)`、`robustness_gap(before, after)`、`sequence_features`。
- `llmbook.domain.codesandbox`：`run_sandbox(source, tests, timeout_s, mem_mb, scan_static=True)`、`pass_at_k(n, c, k)`、`evaluate_candidates(...)`。
- `llmbook.domain.science`：`verify_answer(expr, expected)`、`tool_call_round(question, tools)`、`repro_checklist()`（R01–R12）、`render_repro_template(...)`。
- `llmbook.domain.frontier`：`reading_card(...)`（字段校验）、`format_card_markdown(card)`、`is_falsifiable(statement)`。
- `llmbook.domain.repro`：`repro_checklist()`（C01–C08）、`effect_size_ci(a, b, n_boot=2000, seed=0)`、`review_self_assessment(artifact)`、`format_self_assessment_markdown`。
- `llmbook.eval.stats`：`wilson_interval(k, n, alpha=0.05)`、`pass_at_k(c, n, k)`、`required_sample_size(h, p=0.5, alpha=0.05)`（H.2 复用）。
- `projects.common`：`load_metrics`、`save_bar_svg`、`rubric`、`write_report`（卷 1/2/4/5 项目共用）。

所有函数在 `tests/test_*_components.py` 与各卷 `test_vNN_outputs.py` 有最小数值/契约测试；新增或改签名必须先改本节与 `docs/V2.3.1_ERRATA.md`。
