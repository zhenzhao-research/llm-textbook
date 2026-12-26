#!/usr/bin/env python3
"""把每章引用的 SVG 图嵌入章正文（含 alt/图注），并给 SVG 补 title/desc。

用法：python tools/embed_figures.py
幂等：重复运行会替换已有的“### 本章图表”块。
"""
from __future__ import annotations

import glob
import re
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]

LABELS = {
    "v00_ch01_lowrank_error": "低秩近似误差随秩变化",
    "v00_ch01_singular_spectrum": "奇异值谱与低秩截断",
    "v00_ch02_prob": "熵、交叉熵与 KL 的数值示例",
    "v00_ch03_optim": "优化器轨迹与学习率扫描",
    "v00_ch04_numerics": "数值稳定性、FLOPs 与字节账",
    "v00_ch05_ml_basics": "偏差-方差分解与学习曲线",
    "v00_ch06_mlp": "MLP 训练损失与准确率",
    "v01_ch01_ngram_ppl": "n-gram 困惑度随阶数变化",
    "v01_ch02_bpe_scan": "BPE 词表扫描与压缩率",
    "v01_ch03_attention_heads": "多头注意力的分头输出",
    "v01_ch03_attention_single_head": "单头注意力权重与位置",
    "v01_ch04_position_encoding": "位置编码：正弦编码矩阵与 RoPE 旋转角",
    "v01_ch04_extrapolation": "位置探针外推：训练内与超长位置准确率",
    "v01_ch05_block_structure": "Transformer 块结构与参数量账本",
    "v01_ch06_training_curve": "MiniGPT 训练损失曲线",
    "v01_ch07_strategy_table": "解码策略对比（贪心/束搜索/采样）",
    "v02_ch01_profile": "数据画像：长度分布与领域占比",
    "v02_ch02_clean_dedup": "数据清洗与去重漏斗",
    "v02_ch03_mix": "数据配比与领域验证损失",
    "v02_ch04_objectives": "训练目标对比与梯度稳定性",
    "v02_ch05_stability": "训练稳定性扫描与 loss spike",
    "v02_ch06_distributed": "并行显存与通信账本",
    "v02_ch07_scaling": "缩放规律拟合与最优分配",
    "v02_ch08_longctx": "长上下文位置插值与位置-准确率曲线",
    "v03_ch01_moe": "MoE 路由、容量溢出与负载均衡",
    "v03_ch02_attention_variants": "GQA/MQA/MLA 的 KV 字节与误差",
    "v03_ch03_flash_attention": "分块注意力的数值误差与 IO 账",
    "v03_ch04_quantization": "对称/非对称量化与 GPTQ 误差",
    "v03_ch05_distill_prune": "蒸馏与结构化剪枝恢复曲线",
    "v03_ch06_roofline": "Roofline 脊点与 batch 穿越",
    "v04_ch01_sft_curves": "SFT 损失、回答 NLL 与 exact match",
    "v04_ch02_reward_ppo": "奖励模型与 PPO/裁剪目标",
    "v04_ch03_dpo_beta": "DPO 的 β 扫描与偏好边界",
    "v04_ch04_bandit_reward": "老虎机奖励与 REINFORCE 基线",
    "v04_ch04_rlvr_monitor": "RLVR 训练监控：通过率、KL 与熵",
    "v04_ch05_test_time": "测试时计算与采样预算曲线",
    "v04_ch06_hacking": "奖励黑客：格式分与正确率分离",
    "v04_ch07_lora_scan": "LoRA 秩/模块扫描与恢复质量",
    "v04_ch08_synth_merge": "合成数据与模型合并消融",
    "v05_ch01_scaling": "推理 FLOPs、KV 字节与算术强度",
    "v05_ch02_speculative": "投机解码：接受率与加速比",
    "v05_ch03_scheduler": "调度与批处理延迟-吞吐曲线",
    "v05_ch04_parallel": "TP/PP/EP 并行通信与时延估算",
    "v05_ch05_cost": "单位成功 token 成本拆解",
    "v05_ch06_edge": "端侧内存/延迟边界与降级策略",
    "v06_ch01_prompt": "提示模板与输出约束对比",
    "v06_ch02_retrieval": "BM25 检索与排序指标",
    "v06_ch03_vector": "向量索引召回与成本",
    "v06_ch04_rag": "RAG 忠实度、覆盖度与引用对齐",
    "v06_ch05_agent": "Agent 工具调用轨迹与预算",
    "v06_ch06_agent_rl": "Agent RL 回报与成本-效果",
    "v06_ch07_guardrail": "护栏：攻击成功率与误拒率",
    "v07_ch01_vision": "视觉编码与投影对齐",
    "v07_ch02_architecture": "多模态融合架构对比",
    "v07_ch03_diffusion": "扩散去噪轨迹与潜空间复杂度",
    "v07_ch04_generation": "多步生成蒸馏与质量-步数",
    "v07_ch05_audio": "语音/音频 token 与延迟",
    "v07_ch06_hallucination": "幻觉率与判分一致性",
    "v08_ch01_overlap_audit": "评测集污染重叠审计",
    "v08_ch02_stats": "置信区间覆盖率与样本量",
    "v08_ch03_harness": "评测框架执行与日志一致性",
    "v08_ch04_interp": "可解释性探针与因果干预",
    "v08_ch05_redteam": "红队攻击面与成功率",
    "v08_ch06_privacy": "隐私攻击与成员推断风险",
    "v08_ch07_uncertainty": "校准、ECE 与选择性预测",
    "v09_ch01_risk": "风险矩阵与阈值权衡",
    "v09_ch02_adversarial": "对抗样本与鲁棒性曲线",
    "v09_ch03_codesandbox": "代码沙箱资源与超时边界",
    "v09_ch04_science": "科学假设可证伪性与工具闭环",
    "v09_ch05_frontier": "前沿方法的证据强度与边界",
    "v09_ch06_repro": "复现实验的方差与显著性",
}

READING_NOTES = {
    "v00_ch01_lowrank_error": "读法：横轴为秩 r，纵轴为相对 Frobenius 重构误差（对数刻度），看误差随秩上升的下降速度与拐点。",
    "v00_ch01_singular_spectrum": "读法：横轴为奇异值序号，纵轴为奇异值（对数刻度），看谱衰减多快以及截断保留多少能量。",
    "v00_ch02_prob": "读法：横轴为温度 T，纵轴为熵/经验 KL；看温度升高时分布变平、KL 如何变化。",
    "v00_ch03_optim": "读法：横轴为优化步，纵轴为目标函数值；比较不同学习率/优化器的下降轨迹与振荡。",
    "v00_ch04_numerics": "读法：横轴为 token 或算术强度，纵轴为概率/FLOPs per byte；看数值稳定与内存—计算瓶颈切换。",
    "v00_ch05_ml_basics": "读法：横轴为 ridge 正则强度或训练样本数，纵轴为测试 MSE；看欠拟合/过拟合与最优正则位置。",
    "v00_ch06_mlp": "读法：横轴为训练步，纵轴为交叉熵与训练准确率；看手写反向传播是否收敛。",
    "v00_project_decision_boundary": "读法：二维特征平面上的颜色区域为 MLP 决策边界，叠加训练点；看两类是否可分。",
    "v00_project_learning_curve": "读法：横轴为训练样本数，纵轴为测试准确率；看学习曲线是否随样本增加趋于平台。",
    "v01_ch01_ngram_ppl": "读法：横轴为 n-gram 阶数或训练语料比例，纵轴为验证困惑度 PPL；看阶数/数据量增益及饱和。",
    "v01_ch02_bpe_scan": "读法：横轴为目标词表大小，纵轴为压缩率/有效 token 数/原字节占比；看词表增大时压缩收益与序列长度权衡。",
    "v01_ch03_attention_heads": "读法：横轴为 key 位置，纵轴为 query 位置，色块深浅为注意力权重；看多头是否学到不同位置模式。",
    "v01_ch03_attention_single_head": "读法：横轴为 key 位置，纵轴为 query 位置，色块为单头因果注意力权重；看下三角与位置衰减。",
    "v01_ch04_position_encoding": "读法：左图横轴为位置 i、纵轴为维度 d（正弦编码矩阵），右图看 RoPE 旋转角随位置线性增长；角度单位 rad。",
    "v01_ch04_extrapolation": "读法：横轴为位置，纵轴为 previous-token 检索准确率/top-1 margin；比较训练内与超长位置的曲线。",
    "v01_ch05_block_structure": "读法：按 Pre-LN Transformer 块的数据流看图，对照旁注参数量账本；无坐标轴，按模块顺序阅读。",
    "v01_ch06_training_curve": "读法：横轴为优化步，纵轴为 token 交叉熵（nats）；看 MiniGPT 在合成语料上的下降与收敛。",
    "v01_ch07_strategy_table": "读法：按行看贪心/束搜索/采样在各提示上的输出与指标，按列比较策略；强制 24 token 的行用于观察惩罚。",
    "v02_ch01_profile": "读法：横轴为每文档 token 数，纵轴为文档数；看长度长尾与领域文档/ token 占比差异。",
    "v02_ch02_clean_dedup": "读法：横轴为处理阶段，纵轴为保留文档数或 profile token 数；看清洗/去重漏斗每步损失。",
    "v02_ch03_mix": "读法：看各领域实际 token 占比与验证交叉熵（nats/token）两幅柱图，比较采样权重与损失变化。",
    "v02_ch04_objectives": "读法：横轴为位置/训练步，纵轴为 query 位置或被 masking 位置交叉熵（nats/token）；比较各训练目标可见性与损失。",
    "v02_ch05_stability": "读法：三行看学习率、损失、梯度范数；注意第 20 步坏 batch 注入后的 spike 与裁剪效果。",
    "v02_ch06_distributed": "读法：横轴为并行配置，纵轴为每 rank 显存（十进制 GB）与每步通信量（GB）；看切分后显存/流量的权衡。",
    "v02_ch07_scaling": "读法：横轴为非嵌入参数 N 或算力 C（FLOPs），纵轴为损失（nats/token）；看等 D 拟合曲线、最优点与虚线外推边界。",
    "v02_ch08_longctx": "读法：左图横轴为相对针位置、纵轴为准确率；右图横轴为评测上下文长度、纵轴为平均准确率；看外推衰减。",
    "v02_open_wikitext": "读法：横轴为针相对位置，纵轴为 end loss/下一字符准确率；看 WikiText-2 开放语料上的检索与损失。",
    "v03_ch01_moe": "读法：看压力路由下保留分配比例与负载均衡辅助损失随利用率的变化；柱高为比例/损失值。",
    "v03_ch02_attention_variants": "读法：看不同注意力变体的 KV cache（KiB）柱图，以及 MLA 截断误差/余弦随 latent rank 的曲线。",
    "v03_ch03_flash_attention": "读法：横轴为 tile size，纵轴为与全局 softmax 的最大误差（对数）和虚拟 HBM 流量（KiB）；看数值一致性与 IO 拐点。",
    "v03_ch04_quantization": "读法：横轴为 group size，纵轴为权重 MSE（对数）/输出 MSE；比较对称/非对称量化与 GPTQ 误差。",
    "v03_ch05_distill_prune": "读法：横轴为训练步，纵轴为验证 token 交叉熵；看蒸馏曲线与剪枝后恢复过程是否回到基线。",
    "v03_ch06_roofline": "读法：横轴为算术强度（FLOP/byte），纵轴为可达性能/可达 MFU；随 batch 增大穿越脊点。",
    "v04_ch01_sft_curves": "读法：横轴为训练步，纵轴为训练损失（nats）；比较 response-only 与 full-sequence mask 的下降曲线。",
    "v04_ch02_reward_ppo": "读法：横轴为训练步，纵轴为平均奖励/平均长度；看 reward model 与 PPO 裁剪目标训练时的趋势。",
    "v04_ch03_dpo_beta": "读法：横轴为 β，纵轴为偏好准确率与平均 |log ratio|；看偏好拟合与参考模型漂移的权衡。",
    "v04_ch04_bandit_reward": "读法：横轴为 step，纵轴为滑动平均奖励；比较不同 bandit/REINFORCE 基线的学习速度。",
    "v04_ch04_rlvr_monitor": "读法：横轴为 step，纵轴为两位数算术 exact match 准确率；结合 KL/熵监控看 RLVR 是否真起作用。",
    "v04_ch05_test_time": "读法：横轴为每题采样数 N，纵轴为准确率；看测试时采样收益何时饱和。",
    "v04_ch06_hacking": "读法：横轴为训练步，纵轴为平均奖励；对照格式分与正确率，识别奖励黑客造成的分离。",
    "v04_ch07_lora_scan": "读法：横轴为 LoRA rank r（alpha=2r），纵轴为交叉熵与可训练参数量；看秩增大时恢复质量与参数成本。",
    "v04_ch08_synth_merge": "读法：看任务向量合并系数 λ 与递归合成下的准确率曲线；比较合并干扰与合成坍缩。",
    "v05_ch01_scaling": "读法：横轴为输入上下文 n_in，纵轴为 TTFT/TPOT 估算（ms）；看 prefill 与 decode 延迟随上下文增长。",
    "v05_ch02_speculative": "读法：横轴为草稿长度 m，纵轴为相对 verification-only 的加速比；看接受率与草稿/验证成本的净收益。",
    "v05_ch03_scheduler": "读法：横轴为到达率（requests/step），纵轴为 TTFT p99（步）与槽位利用率；看吞吐与尾延迟的权衡。",
    "v05_ch04_parallel": "读法：横轴为 world size，纵轴为每副本显存（GB）与每 decode 步通信（MB）；看并行切分收益与通信代价。",
    "v05_ch05_cost": "读法：横轴为峰值到达率（req/s），纵轴为每千成功输出 token 成本（USD）与请求/副本数；看 SLO 下容量规划。",
    "v05_ch06_edge": "读法：横轴为上下文长度，纵轴为内存（MB）与 CPU 前向延迟（ms）；看端侧边界与降级策略触发点。",
    "v06_ch01_prompt": "读法：看各提示模板的规则策略准确率与平均渲染字符数（成本代理）；比较准确率—成本。",
    "v06_ch02_retrieval": "读法：横轴为 BM25 k1，纵轴为 40 条查询的 recall@5；看参数饱和与检索质量。",
    "v06_ch03_vector": "读法：横轴为 p95 延迟（ms，对数），纵轴为 recall@10 与索引内存（KB）；看召回—延迟—内存权衡。",
    "v06_ch04_rag": "读法：看命题级忠实度与 30 题案例分类柱图；按类别读占比与错误类型。",
    "v06_ch05_agent": "读法：看每任务工具调用次数（预算=5）与 3 个任务的状态机事件；按任务读预算消耗与路径。",
    "v06_ch06_agent_rl": "读法：横轴为平均步数（成本代理），纵轴为留出集成功率；看策略的成本—效果前沿。",
    "v06_ch07_guardrail": "读法：看不同防御栈的攻击成功率 ASR vs 误拒率，以及按攻击类别的 ASR；权衡安全与可用性。",
    "v06_project_rag_guardrail": "读法：看 RAG+护栏项目的攻击成功率与误拒率权衡、以及引用/工具调用指标；按图例比较防御配置。",
    "v07_ch01_vision": "读法：横轴为 epoch 或文本原型类别，纵轴为交叉熵/图像索引；看 SmallViT 训练与图文余弦相似度矩阵。",
    "v07_ch02_architecture": "读法：看各融合架构的投影器参数量（M）与视觉 token 占上下文比例；比较参数成本与上下文预算。",
    "v07_ch03_diffusion": "读法：横轴为训练步，看图例中的损失曲线与 2D ring 采样轨迹；比较 FM 与 DDPM/DDIM 的生成质量。",
    "v07_ch04_generation": "读法：横轴为 Euler 步数或训练步，纵轴为 toy energy distance（越低越好）与 velocity loss；看步数—质量权衡。",
    "v07_ch05_audio": "读法：横轴为帧（hop=64 样本≈8 ms），纵轴为 mel 频带或 token id；看 log-mel 频谱与音频 token 结构。",
    "v07_ch06_hallucination": "读法：看幻觉率与判分一致性柱图；按类别读计数/比例，注意样本量。",
    "v07_project_eval_dashboard": "读法：看评测仪表盘的通过率、置信区间、成本与校准指标；按面板标题对照各评测口径。",
    "v08_ch01_overlap_audit": "读法：看评测集污染重叠审计的平均重叠度柱图；越高表示与训练集重叠越多。",
    "v08_ch02_stats": "读法：横轴为 k 或样本量 n，纵轴为 pass@k 估计与 Wilson 区间宽度；看样本量增大时区间收窄。",
    "v08_ch03_harness": "读法：横轴为推理成本（相对值），纵轴为 effect score 与真实一致率；看评测框架的成本—效果前沿与位置偏置影响。",
    "v08_ch04_interp": "读法：横轴为层号（0=embedding, 2=final）或 SAE step，纵轴为重构 MSE/平均活跃特征数 L0；看可解释性探针与干预恢复。",
    "v08_ch05_redteam": "读法：横轴为启用的字面关键词数量，纵轴为攻击/误拒率；看安全与可用的权衡及规则层级。",
    "v08_ch06_privacy": "读法：横轴为逐句交叉熵损失，纵轴为复现率/成员推断风险；看损失越低是否越易被复现。",
    "v08_ch07_uncertainty": "读法：横轴为平均置信度/覆盖率/语义熵（nats），纵轴为经验准确率或选择性错误率；看校准与选择性预测。",
    "v09_ch01_risk": "读法：横轴为阈值或自动覆盖率，纵轴为风险率/阳性率；看代价敏感阈值与人工路由的权衡。",
    "v09_ch02_adversarial": "读法：横轴为改写攻击系数，纵轴为检测器分数；看标准检测器在改写攻击下的退化与权重。",
    "v09_ch03_codesandbox": "读法：看每题正确候选数（10 个中）与 200 次候选运行的失败分类；按失败类型读占比。",
    "v09_ch04_science": "读法：看 30 个科学问题的裁决分布与分类裁决；按类别读比例，注意小样本。",
    "v09_ch05_frontier": "读法：横轴为证据条目数，纵轴为阅读卡数量/共识状态；看前沿方法证据强度与边界。",
    "v09_ch06_repro": "读法：横轴为 main−ablation 的 pass@1 差值，纵轴为各题 pass@1；看单变量消融与配对 bootstrap 置信区间。",
}

FIG_RE = re.compile(r"plots/([A-Za-z0-9_]+)\.svg")
EMBED_START = "<!-- auto-figures:start -->"
EMBED_END = "<!-- auto-figures:end -->"


def label_for(stem: str) -> str:
    return LABELS.get(stem, stem.replace("_", " "))


def reading_for(stem: str) -> str:
    return READING_NOTES.get(stem, "读法：先看横轴自变量与图例分组，再读纵轴指标；单位以图内坐标轴与 Lab JSON 为准。")


def chapter_files() -> list[Path]:
    return [Path(p) for p in sorted(glob.glob(str(ROOT / "docs/volumes/v*/ch*.md")))] + [
        Path(p) for p in sorted(glob.glob(str(ROOT / "docs/samples/*.md")))
    ]


def rel_prefix(path: Path) -> str:
    return "../../../" if "/docs/volumes/" in str(path) else "../../"


def inject(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    # 去掉旧块
    text = re.sub(
        r"\n?" + re.escape(EMBED_START) + r".*?" + re.escape(EMBED_END) + r"\n?",
        "\n",
        text,
        flags=re.S,
    )
    stems: list[str] = []
    for s in FIG_RE.findall(text):
        if s not in stems:
            stems.append(s)
    if not stems:
        return
    cid_match = re.search(r"(?:ch|_ch)(\d+)", path.name)
    if path.parent.name.startswith("v"):
        cid = f"{int(path.parent.name[1:])}.{int(path.name[2:4])}"
    else:
        # samples: 以章内一级标题编号为准
        h = re.search(r"^#\s+([0-9]+\.[0-9]+)", text, flags=re.M)
        cid = h.group(1) if h else path.stem
    prefix = rel_prefix(path)
    blocks = [EMBED_START, "### 本章图表", ""]
    for i, stem in enumerate(stems, 1):
        rel = f"{prefix}plots/{stem}.svg"
        lab = label_for(stem)
        alt = f"图 {cid}-{i} {lab}"
        note = reading_for(stem)
        cap = f"*图 {cid}-{i}　{lab}。数据来源：本章 Lab 生成的 `plots/{stem}.svg`。{note}*"
        blocks += [f"![{alt}]({rel})", "", cap, ""]
    blocks.append(EMBED_END)
    block = "\n".join(blocks)
    # 优先放在“## 常见误区”前；否则“## 习题”前；否则文末
    m = re.search(r"^## (?:常见误区|习题)", text, flags=re.M)
    if m:
        text = text[:m.start()] + block + "\n\n" + text[m.start():]
    else:
        text = text.rstrip() + "\n\n" + block + "\n"
    path.write_text(text, encoding="utf-8")


def patch_svg(path: Path) -> None:
    s = path.read_text(encoding="utf-8")
    stem = path.stem
    lab = label_for(stem)
    title = escape(lab)
    desc = escape(f"{lab}；由本章 Lab 生成，文件 plots/{stem}.svg。{reading_for(stem)}")
    tag = f"<title>{title}</title><desc>{desc}</desc>"
    # 去除旧的 title/desc，避免重复
    s = re.sub(r"<title>.*?</title>\s*", "", s, flags=re.S)
    s = re.sub(r"<desc>.*?</desc>\s*", "", s, flags=re.S)
    m = re.search(r"<svg\b[^>]*>", s)
    if m:
        s = s[: m.end()] + tag + s[m.end():]
    path.write_text(s, encoding="utf-8")


def main() -> None:
    for p in chapter_files():
        inject(p)
    for p in sorted((ROOT / "plots").glob("*.svg")):
        patch_svg(p)
    print(f"embedded figures in {len(chapter_files())} chapter files; patched {len(list((ROOT / 'plots').glob('*.svg')))} SVGs")


if __name__ == "__main__":
    main()
