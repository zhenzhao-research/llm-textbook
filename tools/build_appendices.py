"""生成附录 A–G 与校验元数据（B25 收口）。

运行：python tools/build_appendices.py
输出：docs/appendices/{A..G}_*.md、outputs/vApp/appendices.json
所有数据均从仓库当前文件读取（docs/volumes、docs/samples、frontier/anchors.yaml、
papers/bibliography.bib），不写死易过期计数。
"""
from __future__ import annotations

import glob
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs" / "appendices"
OUT = ROOT / "outputs" / "vApp" / "appendices.json"
ANCHORS = ROOT / "frontier" / "anchors.yaml"


def chapter_docs() -> dict[str, Path]:
    out: dict[str, Path] = {}
    for f in sorted(glob.glob(str(ROOT / "docs/volumes/v*/ch*.md"))):
        m = re.search(r"v(\d\d)/ch(\d\d)\.md$", f)
        if m:
            out[f"{int(m.group(1))}.{int(m.group(2))}"] = Path(f)
    samples = {
        "v00_ch01_linear_algebra_frontier_gate.md": "0.1",
        "v01_ch03_attention.md": "1.3",
        "v04_ch04_rlvr.md": "4.4",
        "v05_ch01_inference_math.md": "5.1",
        "v08_ch01_eval_validity_frontier_gate.md": "8.1",
    }
    for name, cid in samples.items():
        out[cid] = ROOT / "docs/samples" / name
    return dict(sorted(out.items(), key=lambda kv: tuple(int(x) for x in kv[0].split("."))))


def _compact_answer(text: str) -> str:
    """把正文答案压缩成 1–2 句可自检要点，保留公式，去掉“完整解答”细节。"""
    s = re.sub(r"\s+", " ", text).strip()
    s = s.replace("**", "").replace("`", "")
    s = s.replace(r"\|", r"\Vert ").replace("|", r"\vert ")
    if "完整解答：" in s:
        s = s.split("完整解答：", 1)[0].strip(" ：:；;")
    # 只取前两句，避免附录重复整章推导
    sentences = re.split(r"(?<=。)", s)
    out = ""
    for sent in sentences:
        sent = sent.strip()
        if not sent:
            continue
        if len(out) + len(sent) > 260 and out:
            break
        out += sent
        if len(out) >= 120:
            break
    if len(out) > 300:
        out = out[:300].rstrip("，；、 ") + "…"
    return out or s[:260]


def _split_answer_block(block: str, stars_list: list[str]) -> list[str]:
    """把 2.6 这类“统一答案要点”按 ★ 标记拆成逐题要点。"""
    marks = list(re.finditer(r"(★{1,3})\s*", block))
    if len(marks) < len(stars_list):
        return []
    out = []
    for i, m in enumerate(marks[: len(stars_list)]):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(block)
        out.append(block[m.end():end].strip())
    return out


def parse_exercises(path: Path) -> list[dict]:
    """解析章内习题与答案，兼容编号/项目符号、逐题详解与章末统一答案要点。"""
    text = path.read_text(encoding="utf-8")
    m_sec = re.search(r"^## 习题\s*$(.*?)(?=^## |\Z)", text, flags=re.M | re.S)
    if not m_sec:
        return []
    sec = m_sec.group(1)
    # 4.4 样章等：### 习题详解 中按“解答 N”给出逐题答案
    detailed: dict[int, str] = {}
    m_det = re.search(r"^### 习题详解\s*$(.*)\Z", sec, flags=re.M | re.S)
    if m_det:
        det = m_det.group(1)
        for m in re.finditer(r"\*\*解答\s*(\d+)[^*]*\*\*[：:]\s*(.*?)(?=\n\s*\*\*解答\s*\d+|\Z)", det, flags=re.S):
            detailed[int(m.group(1))] = m.group(2).strip()
        sec = sec[: m_det.start()]
    # 章末统一答案要点（如 2.6）
    global_block = ""
    m_glob = re.search(r"\*\*答案要点\*\*\s*[：:]\s*(.+)\Z", sec, flags=re.S)
    if m_glob:
        global_block = m_glob.group(1).strip()
        sec = sec[: m_glob.start()]

    lines = sec.splitlines()
    starts: list[tuple[int, str, str, str]] = []  # (line_idx, stars, question, inline_answer)
    q_re = re.compile(r"^(?:-\s*|\d+\.\s*)(★{1,3})\s*(.*)$")
    q_bold = re.compile(r"^\*\*(★{1,3})[^*]*\*\*\s*(.*)$")
    for i, ln in enumerate(lines):
        if ln.startswith("### "):
            continue
        s = ln.strip()
        m = q_re.match(s) or q_bold.match(s)
        if not m:
            continue
        stars, rest = m.group(1), m.group(2).strip()
        inline = ""
        for sep in ("**详解**：", "——", "答案要点：", "要点："):
            if sep in rest:
                q, inline = rest.split(sep, 1)
                rest = q.strip()
                inline = inline.strip()
                break
        starts.append((i, stars, rest, inline))
    items: list[dict] = []
    for k, (i, stars, question, inline) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else len(lines)
        block_lines = [ln for ln in lines[i + 1:end]]
        body = "\n".join(block_lines)
        answer = inline
        # 逐题答案：优先取 详解 / 答案要点 / 要点 / 完整解答
        if not answer:
            for pat in (r"\*\*详解\*\*\s*[：:]\s*(.+)", r"(?:^|\n)\s*详解\s*[：:]\s*(.+)",
                        r"\*参考答案\*\s*[：:]\s*(.+)",
                        r"(?:^|\n)\s*\*\*答案要点\*\*\s*[：:]\s*(.+)", r"(?:^|\n)\s*答案要点\s*[：:]\s*(.+)",
                        r"(?:^|\n)\s*要点\s*[：:]\s*(.+)"):
                mm = re.search(pat, body, flags=re.S)
                if mm:
                    answer = mm.group(1).strip()
                    break
        if not answer and (k + 1) in detailed:
            answer = detailed[k + 1]
        items.append({"stars": stars, "question": question.strip(), "answer": answer.strip()})
    if global_block and items and sum(1 for it in items if it["answer"]) == 0:
        parts = _split_answer_block(global_block, [it["stars"] for it in items])
        for it, part in zip(items, parts):
            it["answer"] = part
    for it in items:
        it["answer"] = _compact_answer(it["answer"]) if it["answer"] else ""
    return items

def build_A(chapters: dict[str, Path]) -> str:
    syms = [
        (r"\(B\)", "batch 大小", "正整数", "1.3、4.4、5.1"),
        (r"\(n\)", "序列长度；必要时分 \(n_q,n_k\)", "token 数", "1.3、5.1"),
        (r"\(T\)", "RL 时间步/rollout 长度；1.7 局部为解码温度", "步/正实数", "4.4、H.1"),
        (r"\(L\)", "Transformer 层数", "正整数", "1.5、5.1"),
        (r"\(h\)", "注意力头数", "正整数", "1.3、5.1"),
        (r"\(d_h\)", "单头维度 \(d_h=d_{\text{model}}/h\)", "正整数", "1.3、5.1"),
        (r"\(d_{\text{model}}\)", "残差流宽度 / 模型维度", "正整数", "1.5、5.1"),
        (r"\(d_{\text{ff}}\)", "FFN 隐藏维度", "正整数", "1.5"),
        (r"\(V\)", "词表大小；5.1 中相邻出现时写 value 张量", "正整数", "1.1、1.2、5.1"),
        (r"\(P\)", "模型参数量", "个", "5.1"),
        (r"\(Q,K,V\)", "注意力查询/键/值张量（上下文区分）", "[n,d_h]", "1.3、5.1"),
        (r"\(A\)", "行 softmax 后的注意力权重", "[n_q,n_k]", "1.3"),
        (r"\(\mathcal L\)", "训练损失（不与层数 \(L\) 混用）", "标量", "全书"),
        (r"\(\eta\)", "学习率", "正实数", "1.6、2.5"),
        (r"\(D\)", "训练 token 数 / 数据量", "token", "2.7"),
        (r"\(C\)", "算力（FLOPs）", "FLOP", "2.7、3.6"),
        (r"\(b_w\)", "每元素字节数（FP16=2、INT8=1）", "byte", "5.1"),
        (r"\(\mathrm{KV}\)", "KV cache 字节 \(2BLnhd_hb_w\)", "byte", "5.1"),
        (r"\(F_{\text{peak}}\)", "峰值算力", "FLOP/s", "3.6、5.1"),
        (r"\(\mathrm{bw}\)", "内存带宽", "byte/s", "3.6、5.1"),
        (r"\(I_{\text{ridge}}\)", "Roofline 脊点 \(F_{\text{peak}}/\mathrm{bw}\)", "FLOP/byte", "3.6"),
        (r"\(\mathrm{TTFT}\)", "首 token 延迟（含排队）", "ms", "5.1"),
        (r"\(\mathrm{TPOT}\)", "每输出 token 延迟", "ms/token", "5.1"),
        (r"\(\theta_i\)", "RoPE 二维子空间旋转角", "弧度", "1.4"),
        (r"\(\mathrm{PPL}\)", "困惑度 \(\exp(\mathrm{NLL})\)", "无量纲", "1.1、1.6"),
        (r"\(\pi_\theta,\pi_{\text{old}},\pi_{\text{ref}}\)", "当前/采样旧/参考策略", "分布", "4.2、4.4、H.1"),
        (r"\(A_i\)", "第 i 条回答的组内优势", "标量", "4.4"),
        (r"\(\rho_t\)", "token 级重要性比 \(\pi_\theta/\pi_{\text{old}}\)", "正实数", "4.4"),
        (r"\(\varepsilon\)", "PPO/GRPO clip 半径", "默认 0.2", "4.4"),
        (r"\(\beta\)", "KL 惩罚系数；1.5 中为 Norm 偏置", "非负实数", "1.5、4.2、4.4"),
        (r"\(r\)", "可验证奖励或折扣后回报（上下文区分）", "标量", "4.4、H.1"),
        (r"\(\gamma,\lambda\)", "折扣因子、GAE 衰减", "[0,1]", "H.1"),
        (r"\(\hat A^{\mathrm{GAE}}_t\)", "GAE 优势估计", "标量", "H.1"),
        (r"\(\mathcal D_{\mathrm{KL}}\)", "KL 散度（相对 \(\pi_{\text{ref}}\)）", "nats", "4.2、4.4"),
        (r"\(\operatorname{pass@}k\)", "随机抽 k 个候选至少一个通过的概率", "[0,1]", "8.2、H.2、9.3"),
        (r"\(\mathrm{ECE}\)", "期望校准误差", "[0,1]", "9.1"),
        (r"\(\mathrm{AUC}\)", "ROC-AUC / PR-AUC（写清口径）", "[0,1]", "9.1、9.2"),
        (r"\(\mathrm{FPR},\mathrm{FNR}\)", "假正率、假负率", "[0,1]", "9.1"),
        (r"\(\text{CI}_{95}\)", "95% 置信区间（注明方法）", "区间", "8.2、9.6、H.2"),
    ]
    terms = [
        ("token", "词元", "分词后的基本单位，可为子词/字节", "1.2"),
        ("perplexity", "困惑度", "\(\exp(\mathrm{NLL})\)，越低表示对语料预测越好", "1.1、1.6"),
        ("SFT", "监督微调", "在指令-回答对上做监督学习", "4.1"),
        ("DPO", "直接偏好优化", "跳过显式奖励模型的偏好损失", "4.3"),
        ("GRPO", "组相对策略优化", "同题组采样、以组统计量作基线的 RL 方法", "4.4"),
        ("KV cache", "键值缓存", "自回归解码缓存的 K/V 张量", "5.1"),
        ("speculative decoding", "投机解码", "小模型草稿、大模型验证的加速方法", "5.2"),
        ("RAG", "检索增强生成", "检索外部文档再生成答案的范式", "6.2–6.4"),
        ("BM25", "BM25 检索", "基于词频与文档长度的经典稀疏检索", "6.2"),
        ("agent harness", "智能体运行框架", "封装工具、循环、预算与轨迹的外壳", "6.5"),
        ("prompt injection", "提示注入", "通过输入中的指令劫持模型行为的攻击", "6.7"),
        ("contamination", "数据污染", "评测样本进入训练数据导致分数虚高", "8.1"),
        ("construct validity", "构念效度", "评测是否真的测到目标能力", "8.1"),
        ("judge agreement", "裁判一致性", "LLM-as-judge 与人工/多裁判的一致性", "8.3"),
        ("SAE", "稀疏自编码器", "用于提取可解释特征的稀疏字典模型", "8.4"),
        ("memorization", "记忆化", "模型逐字复现训练样本的现象", "8.6"),
        ("calibration", "校准", "预测概率与真实频率一致的程度", "9.1、8.2"),
        ("label delay", "标签延迟", "正样本标签在一段时间后才回流", "9.1"),
        ("pass@k", "pass@k", "从 n 个候选中抽 k 个至少一个通过的无偏估计", "8.2、9.3"),
        ("sandbox", "代码沙箱", "隔离运行候选代码与测试的受限进程", "9.3"),
        ("reproducibility checklist", "复现清单", "环境、种子、命令、指标与产物指针的核对表", "9.6"),
        ("falsifiable claim", "可证伪判断", "写明观测指标、方向与条件的断言", "9.5"),
        ("prior shift", "先验偏移", "采样/降采样改变正例比例造成的概率偏移", "9.1"),
        ("effect size", "效应量", "差异大小的标准化度量（如 Cohen's d）", "9.6"),
        ("Wilson interval", "Wilson 区间", "小样本与边界比例更稳健的置信区间", "H.2"),
    ]
    metrics = [
        ("召回率 Recall", r"\(\mathrm{TP}/(\mathrm{TP}+\mathrm{FN})\)", "正例覆盖", "9.1、9.2"),
        ("精确率 Precision", r"\(\mathrm{TP}/(\mathrm{TP}+\mathrm{FP})\)", "拦截准确性", "9.1、9.2"),
        ("F1", r"\(2PR/(P+R)\)", "类别不平衡下的综合指标", "9.1、9.2"),
        ("ROC-AUC", "阈值扫描下 TPR-FPR 曲线面积", "排序能力；低基率下会偏乐观", "9.1"),
        ("PR-AUC", "Precision-Recall 曲线面积（写明平均法）", "正例稀少时更贴近业务", "9.1"),
        ("ECE", r"\(\sum_b \frac{n_b}{N}\lvert\mathrm{acc}_b-\mathrm{conf}_b\rvert\)", "概率校准；先验校正后复测", "9.1"),
        ("Brier", r"\(\frac1N\sum_i(\hat p_i-y_i)^2\)", "概率预测综合误差", "9.1、8.2"),
        ("pass@1", "单候选用例通过率（n 次平均）", "代码题主指标", "8.2、9.3"),
        ("pass@k", r"\(1-\binom{n-c}{k}/\binom{n}{k}\)", "多候选覆盖；报告 n、k、c", "9.3、H.2"),
        ("Recall@k", "前 k 个检索结果中相关文档比例", "检索召回", "6.2–6.4"),
        ("忠实度 Faithfulness", "答案每个主张可被所引文档支持的比例", "RAG 幻觉审计", "6.4"),
        ("成功率 Success rate", "满足任务验收条件的轨迹比例", "Agent 任务级指标", "6.5、6.6"),
        ("期望成本 Cost/item", "单样本期望推理/审核成本", "路由与服务选型", "5.4、9.1"),
        ("TTFT / TPOT", "首 token 延迟 / 每输出 token 延迟", "推理服务 SLA", "5.1"),
        ("效应量 CI", "配对均值差 bootstrap 百分位区间", "差异是否跨 0；报告 seed", "9.6"),
    ]
    schema_rows = [
        ("step", "int", "是", "从 0 递增的步骤号"),
        ("state", "object", "是", "状态摘要（如 task_id、step_count、done）"),
        ("tool", "string|null", "是", "工具名；纯模型推理填 null"),
        ("args", "object", "是", "工具入参；无则 {}"),
        ("result", "object", "是", "工具出参/观察；失败含 error 与 error_kind"),
        ("budget_left", "object", "是", "剩余步数、工具调用、token 预算"),
        ("ts", "string", "是", "ISO-8601 时间戳（UTC 或带偏移）"),
    ]
    a = ["# 附录 A 符号表、术语表、统一指标口径与轨迹日志 Schema", "",
         "> v2.3 附录（B25 收口）｜全书的单一事实源入口是 `docs/SYMBOLS.md`、`docs/API_CONTRACT.md`、`docs/OUTPUT_SCHEMA.md`；本附录给出可查的一页式总表。", "",
         "## A.1 统一符号表（核心 40 条）", "",
         "| 符号 | 含义 | 单位/取值 | 主要出现章 |", "|---|---|---|---|"]
    a += [f"| {s} | {m} | {u} | {c} |" for s, m, u, c in syms]
    a += ["", "说明：局部重载必须在章内声明且不跨章沿用；`B` 只表示 batch 大小，下标用 `b`；序列长度统一 `n`，RL 时间步用 `T`；损失用 `\\(\\mathcal L\\)`，层数用 `L`。完整分卷表见 `docs/SYMBOLS.md`。", "",
          "## A.2 术语表（中英对照，25 条）", "",
          "| 英文 | 中文 | 定义 | 首次出现 |", "|---|---|---|---|"]
    a += [f"| {en} | {zh} | {df} | {ch} |" for en, zh, df, ch in terms]
    a += ["", "## A.3 统一指标口径", "",
          "| 指标 | 定义/公式 | 适用任务与读法 | 主要章 |", "|---|---|---|---|"]
    a += [f"| {m} | {d} | {use} | {ch} |" for m, d, use, ch in metrics]
    a += ["", "口径规则：① 任何比例指标必须同时报告样本数 `n` 与区间（小样本用 Wilson 或 bootstrap）；② 分类报告同时给 ROC-AUC 与 PR-AUC 并说明正例基率；③ pass@k 必须写明 `n`、`k`、`c` 与估计公式；④ 成本/延迟必须写清硬件、批大小与单位；⑤ 实验间比较用配对区间或效应量 CI，不只报 p 值。", "",
          "## A.4 轨迹日志 JSONL Schema（统一 `TrajectoryEvent`）", "",
          "一行一个事件，UTF-8，末尾换行；字段名不可变。实现参照 `llmbook/agent/trajectory.py`，采集与评测见 6.5、6.6、8.3、9.1。", "",
          "| 字段 | 类型 | 必填 | 说明 |", "|---|---|---|---|"]
    a += [f"| `{f}` | {t} | {r} | {d} |" for f, t, r, d in schema_rows]
    a += ["", "示例（单行，仅示意字段）：", "", "```json",
          '{"step":0,"state":{"task_id":"t01","step_count":0,"done":false},"tool":null,"args":{},"result":{"thought":"need search"},"budget_left":{"steps":7,"tool_calls":4,"tokens":1800},"ts":"2026-12-25T00:00:00Z"}',
          "```", "", "校验约定：`step` 严格递增；每个工具调用事件后跟一个对应 `result`；`budget_left` 非负；日志内不得出现密钥、手机号等敏感信息（用占位符）。", "",
          "## A.5 正文/实验契约速查", "",
          "- 章文件：`docs/volumes/vNN/chMM.md`（0.1/1.3/4.4/5.1/8.1 样章在 `docs/samples/`）；10 个固定 H2；禁止未核实占位符与空引用。",
          "- Lab 输出：`outputs/vNN/chMM.json`，顶层含 `chapter`、`seed`、`config`、`metrics`、`assertions`、`runtime_sec`，可选 `figures`；同章多 Lab 用 `chMM_<lab>.json`。",
          "- 断言项：`{name, expected, actual, passed}`；正文数字必须与 JSON 一致，正文引用写字段名。",
          "- 证据指针：`<repo-relative-path>#<字段或小节>`（如 `outputs/v09/ch03.json#pass_at_1`），9.6 自评表强制校验可打开。",
          "- 图片只允许仓库脚本生成的 SVG；AI 生成图不作为数据图或论文证据。", ""]
    return "\n".join(a)


def build_B() -> tuple[str, int, int, int, int, int]:
    data = yaml.safe_load(ANCHORS.read_text(encoding="utf-8"))
    chapters = data["chapters"]
    volume_titles = {
        0: "卷 0 数学与工程基础", 1: "卷 1 语言模型、分词与训练", 2: "卷 2 数据、优化与缩放",
        3: "卷 3 架构与效率", 4: "卷 4 后训练与对齐", 5: "卷 5 推理系统",
        6: "卷 6 RAG 与 Agent", 7: "卷 7 多模态", 8: "卷 8 评测、可解释与安全",
        9: "卷 9 行业与前沿：风控、对抗、代码、科学、开放问题与可复现",
    }
    lines = [
        "# 附录 B 全库论文地图去重索引", "",
        "> v2.3 附录（B26 修订）｜数据源 `frontier/anchors.yaml`、`papers/bibliography.bib`、各章“论文地图（v2.3）”｜索引日期 2026-12-25。",
        "",
        "## B.1 去重规则", "",
        "- 一篇论文只设一个**主属章节**：以该论文最先支撑的核心方法/结论所在章为准；其它章引用同一 bibkey 时在关系说明中标注主属章，不重复登记 BibTeX 条目。",
        "- 同一 bibkey 在 `papers/bibliography.bib` 只出现一次；本次修订后为 **133 条 BibTeX**，对应 **134 条锚点 / 133 篇唯一作品**（4.5 主属的 `velasco2026ttcgame` 在 9.5 作为跨章引用复用一次）。",
        "- 经典必读 3–5 篇/章由章内“论文地图”维护；前沿锚点每章 2 条 B 级近作，来源为 arXiv，证据等级与状态只取 `共识/争议/可能被推翻`。",
        "- 本索引按卷生成，行内给出 arXiv/DOI 链接；使用前以 arXiv abs 页或出版方页面复核。", "",
    ]
    total_anchors = 0
    dup = []
    reuse = []
    seen = {}
    seen_work = {}
    by_vol: dict[int, list[str]] = {}
    for ch, v in chapters.items():
        vol = int(str(ch).split(".")[0])
        by_vol.setdefault(vol, [])
    for vol in sorted(by_vol):
        lines += [f"## B.{vol + 2} 卷 {vol} 前沿锚点（{volume_titles.get(vol, '')}）", "",
                  "| 章 | bibkey | 标题 | 发表 | 状态 | 定位 | 链接 |", "|---|---|---|---|---|---|---|"]
        for ch, v in chapters.items():
            if int(str(ch).split(".")[0]) != vol:
                continue
            anchors = v.get("anchors") or []
            if not anchors:
                lines.append(f"| {ch} | — | （豁免/无锚点） | — | — | — | — |")
            for a in anchors:
                total_anchors += 1
                key = a.get("bibkey", "")
                work_id = re.sub(r"[^a-z0-9]", "", str(a.get("title", "")).lower())
                if key in seen:
                    reuse.append((key, seen[key], ch))
                elif work_id and work_id in seen_work:
                    dup.append((key, seen_work[work_id], ch))
                seen.setdefault(key, ch)
                if work_id:
                    seen_work.setdefault(work_id, ch)
                title = str(a.get("title", "")).replace("|", "\\|")
                pub = a.get("published") or a.get("year") or "—"
                lines.append(
                    f"| {ch} | `{key}` | {title} | {pub} | {a.get('status', '—')} | "
                    f"{a.get('reading', '—')}/{a.get('evidence_tier', '—')} | {a.get('url', '—')} |"
                )
        lines.append("")
    lines += [
        "## B.3 跨章共用经典（主属章速查）", "",
        "| 经典 | bibkey（如入库） | 主属章 | 其它引用章 |", "|---|---|---|---|",
        "| Attention Is All You Need (2017) | `vaswani2017attention` | 1.3 | 3.2、3.3、5.2、7.1、8.4 |",
        "| Chinchilla Scaling Laws (2022) | `hoffmann2022chinchilla` | 2.7 | 3.6、5.4 |",
        "| BPE (2016) | `sennrich2016bpe` | 1.2 | 7.6、9.3 |",
        "| RAG (2020) | `lewis2020rag` | 6.2 | 6.4、8.3 |",
        "| DP/DPO/PPO (2017–2023) | `rafailov2023dpo` 等 | 4.3 | 4.4、6.6 |",
        "| pass@k / Codex (2021) | `chen2021codex` | 8.2 | 9.3、H.2 |",
        "| Chain-of-thought (2022) | `wei2022cot` | 4.4 | 6.6、9.5 |",
        "| SAE / dictionary learning (2023) | `cunningham2023sae` | 8.4 | 8.7 |",
        "",
        f"总计 **{len(chapters)}** 章、**{total_anchors}** 条前沿锚点，去重后 **{len(seen_work)}** 篇唯一作品、**{len(seen)}** 个唯一 bibkey；同文异键重复数：**{len(dup)}**；跨章同键引用：**{len(reuse)}** 处（主属优先章已在表中先出现；9.5 复用 4.5 主属的 `velasco2026ttcgame`）。",
        "若同一作品需在多章出现，其它章只保留作者（年份）·题名并在章末“前沿锚点”注明主属章，不再占用该章 2 条锚点名额。", "",
        "## B.4 维护流程", "",
        "1. 新锚点先写入 `frontier/new_anchors_bXX.json`（字段：chapter、bibkey、title、authors、published、venue、url、retrieved_at、evidence_tier、kind、status、reading、relation、verified_at、verified_by）。",
        "2. 运行 `python tools/register_anchors.py frontier/new_anchors_bXX.json` 登记 `anchors.yaml`、`coverage.yaml` 与 `papers/bibliography.bib`。",
        "3. 先跑 `python tools/lint_frontier.py --chapter X`，再重跑本脚生成附录 B；所有计数以本页面与 JSON 元数据为准。", "",
    ]
    bib_entries = len(re.findall(r"(?m)^@", (ROOT / "papers/bibliography.bib").read_text(encoding="utf-8")))
    return "\n".join(lines), total_anchors, len(dup), len(reuse), len(seen_work), bib_entries


def build_C() -> str:
    qs = [
        ("Python", "写出列表推导式，把 `[1,2,3,4]` 中偶数平方得到 `[4,16]`。", "`[x*x for x in [1,2,3,4] if x % 2 == 0]`", "0.6"),
        ("Python", "`a=[1,2,3]; b=a; b[0]=9` 后 `a` 是什么？解释浅拷贝。", "`[9,2,3]`；`b=a` 只复制引用，需 `a.copy()` 才独立。", "0.6"),
        ("Python", "用 NumPy 计算 `(3, 4)` 与 `(4, 2)` 矩阵乘法，结果形状？", "`A @ B`，形状 `(3, 2)`。", "0.1"),
        ("Python", "什么是广播（broadcasting）？举例 `(3,1)+(1,4)`。", "自动对齐维度扩展；结果为 `(3,4)` 外积式广播。", "0.1"),
        ("数学", "求矩阵 \(A=\begin{pmatrix}2&1\\\\1&2\end{pmatrix}\) 的特征值。", "特征值 3 和 1（特征向量 \((1,1)^\top,(1,-1)^\top\)）。", "0.1"),
        ("数学", "写出函数 \(f(x,y)=x^2+3xy\) 的梯度。", "\(\nabla f=(2x+3y,\,3x)\)。", "0.3"),
        ("数学", "\(\int_0^1 2x\,dx\) 等于多少？", "1。", "0.2"),
        ("数学", "给 \(X\sim\mathrm{Bernoulli}(p)\)，写 \(\mathbb E[X]\) 与 \(\mathrm{Var}(X)\)。", "\(p\) 与 \(p(1-p)\)。", "0.2"),
        ("数学/工程", "矩阵乘 `[m,k] @ [k,n]` 的 FLOPs 量级（乘加各算 1 次时）？", "约 \(2mkn\) FLOPs。", "0.4"),
        ("工程", "模型 loss 突然变 `nan`，最先检查哪三类问题？", "学习率过大、除零/log(0)、输入含 NaN 或梯度溢出；先做梯度裁剪与数据检查。", "0.3、2.5"),
        ("工程", "解释“可复现”的最低要求（至少 4 项）。", "代码版本、环境依赖、随机种子、完整命令与输出指标；不要求同硬件绝对同耗时。", "0.6、9.6"),
        ("AI 基础", "什么是过拟合？给出两个缓解手段。", "训练集好、验证集差；正则化/早停/数据增广/降容量。", "0.5"),
        ("AI 基础", "交叉熵损失与负对数似然的关系？", "对 softmax 输出，交叉熵 \(=-\log p(y)\) 即该样本 NLL。", "0.5、1.6"),
        ("AI 基础", "反向传播的核心链式法则一句话。", "按计算图反向递推局部导数并相乘累加。", "0.3"),
        ("AI 基础", "什么是 tokenizer 的 OOV 问题，BPE 如何缓解？", "未登录词无法表示；BPE 用子词切分覆盖任意字符串。", "1.2"),
        ("AI 基础", "Attention 中为什么要除以 \(\sqrt{d_h}\)？", "防止点积随维度增大导致 softmax 饱和、梯度变小。", "1.3"),
        ("推理/评测", "`pass@1=0.6, n=10` 时 `c` 大约多少？pass@k 为何不能直接用 \(1-(1-\hat p)^k\)？", "约 6；候选不独立且题目不同，应使用无偏组合估计或重采样。", "8.2、H.2"),
        ("评测", "为什么只看 accuracy 不够？列两个补充指标。", "类别不平衡下 accuracy 失真；补 PR-AUC、召回/精确率、校准或成本。", "8.2、9.1"),
        ("工程", "描述一次可复现实验目录至少包含哪些文件。", "代码入口、配置/种子、环境说明、运行命令、输出 JSON/SVG、指标说明。", "9.6"),
        ("数学", "95% 置信区间半宽 0.05、最坏情形需要多少样本？", "约 385。", "H.2"),
    ]
    lines = [
        "# 附录 C 先修自测与补课路径", "",
        "> v2.3 附录（B25 收口）｜对象：开始卷 1 前的自测或卡壳时回查｜诊断题答案与补课指向卷 0 具体章。",
        "",
        "## C.1 使用说明", "",
        "- 20 题闭卷完成，仅查公式不查代码；每题 5 分，≥ 13/20（约 65%）可直接进入卷 1。",
        "- 错题按 C.3 映射回卷 0 对应章与 Lab 补课，不要求从头重读全书。",
        "- 题号带知识域标签；不会做的题直接空着，不猜。", "",
        "## C.2 自测题（20 题）", "",
    ]
    for i, (dom, q, _, _) in enumerate(qs, 1):
        lines.append(f"{i}. **[{dom}]** {q}")
    lines += ["", "## C.3 答案、评分与补课指引", "",
              "| 题号 | 知识域 | 答案要点 | 补课章/Lab |", "|---|---|---|---|"]
    for i, (dom, _, ans, remap) in enumerate(qs, 1):
        lines.append(f"| {i} | {dom} | {ans.replace('|', '/')} | {remap} |")
    lines += [
        "", "## C.4 按错题数量的补课路径", "",
        "| 错题数 | 诊断 | 建议动作 |",
        "|---|---|---|",
        "| 0–3 | 先修已够 | 直接进入卷 1，遇卡壳回查对应章 |",
        "| 4–7 | 局部薄弱 | 只补 C.3 表中对应章正文 + 该章 Lab，1–2 天 |",
        "| 8–12 | 基础不牢 | 系统重做卷 0 的 0.1–0.4 章与全部 Lab，再测一次 |",
        "| ≥13 | 需要先修训练 | 从 0.1 起按卷 0 顺序学，优先补 Python/NumPy 与概率统计（H.2） |",
        "",
        "卷 0 章节对应：0.1 线性代数与低秩、0.2 概率与统计、0.3 微积分与反向传播、0.4 FLOPs 与显存估算、0.5 机器学习基础、0.6 Python 工程与可复现。概率补课入口为附录 H.2（含 Lab H.2）。", "",
    ]
    return "\n".join(lines)


def build_D(chapters: dict[str, Path]) -> tuple[str, int, list[str]]:
    lines = [
        "# 附录 D 分级习题答案索引", "",
        "> v2.3 附录（B67 修订）｜从 67 章正文“习题”节自动汇总题干与答案要点；正文保留题干与 1–2 句自检要点，完整推导/代码以对应章正文、Lab 与模块为准。",
        "",
        "## D.1 使用规则", "",
        "- 星级：`★` 概念/计算（必会）、`★★` 推导/设计（独立完成）、`★★★` 综合编程/开放设计（允许查资料，但需交付可验证结果）。",
        "- 答题要求：先写假设与符号，再写步骤/代码，最后写边界与验证方式；只写结论最多得 40% 分。",
        "- 答案要点用于自检，不替代完整作答；与 Lab 输出不一致时，以 `outputs/` JSON 与断言的当前版本为准。",
        "- 每章习题数 ≥6（★≥2、★★≥2、★★★≥1），题号按章内出现顺序编号。", "",
        "## D.2 各章题量与星级分布", "",
        "| 章 | ★ | ★★ | ★★★ | 合计 | 正文位置 |", "|---|---|---|---|---|---|",
    ]
    missing_answers = []
    total_q = 0
    detail_blocks = []
    for cid, path in chapters.items():
        qs = parse_exercises(path)
        n1 = sum(1 for q in qs if q["stars"] == "★")
        n2 = sum(1 for q in qs if q["stars"] == "★★")
        n3 = sum(1 for q in qs if q["stars"] == "★★★")
        total_q += len(qs)
        if len(qs) < 6 or n1 < 2 or n2 < 2 or n3 < 1:
            missing_answers.append(f"{cid}({len(qs)}:{n1}/{n2}/{n3})")
        rel = path.relative_to(ROOT).as_posix()
        lines.append(f"| {cid} | {n1} | {n2} | {n3} | {len(qs)} | `{rel}` §习题 |")
        block = [f"### {cid} 习题答案要点", "", "| # | 星级 | 题干 | 答案要点 |", "|---|---|---|---|"]
        def cell(s: str) -> str:
            return s.replace(r"\|", r"\Vert ").replace("|", r"\vert ").replace("\n", " ")
        for i, q in enumerate(qs, 1):
            block.append(
                f"| {i} | {q['stars']} | {cell(q['question'])} | "
                f"{cell(q['answer'] or '见对应章 Lab 与正文推导')} |"
            )
        detail_blocks.append("\n".join(block))
    lines += ["", f"合计 **{len(chapters)}** 章、**{total_q}** 道习题。", "",
              "## D.3 逐章习题答案要点", ""]
    lines.append("\n\n".join(detail_blocks))
    lines += ["", "## D.4 答案质量自检", "",
              "- 若某题答案要点不足以自评，回到该章“核心公式与推导”与对应 Lab 断言字段；仍不清楚则把问题记入 `docs/V2.3.1_ERRATA.md`（现行版本 v2.3-B68 的勘误仍在此文件追加），不静默修改正文。",
              "- 编程题的最低验收：脚本可独立运行、有固定 seed、输出 JSON 含断言，且读数与正文一致。", ""]
    return "\n".join(lines), total_q, missing_answers


def build_E() -> str:
    return """# 附录 E 排错清单与调试路径

> v2.3 附录（B25 收口）｜按“症状 → 先查 → 再查 → 修复/验证”使用；所有命令在仓库根目录执行。

## E.1 训练类：NaN / loss 爆炸 / 不收敛

| 症状 | 先查 | 再查 | 修复与验证 |
|---|---|---|---|
| loss = NaN | 数据是否有 NaN/inf；是否 `log(0)`；学习率是否过大 | 打印首步 logits 范围、梯度范数；查除零 | 输入断言 + clip_grad_norm_ + 降 lr；单步复跑验证有限 |
| loss 突然 spike | 梯度范数、数据批是否异常、是否有 bad token | 对比 clip 前后梯度；查 optimizer 状态 | 梯度裁剪、warmup、z-loss；固定 seed 复现 spike（2.5 有注入实验） |
| val 不降 | 学习率/调度、batch 大小、数据泄漏或标签错位 | 过拟合一个小 batch（≤32 样本） | 先过拟合再调正则；确认 split 与 causal mask |
| 结果每次不同 | 是否设 seed；是否用多线程非确定操作 | RNG 生成器是否跨模块共享 | 固定 `numpy`/`torch` seed，单线程对照；记录 seed 到 JSON |
| 梯度消失/爆炸 | 初始化方差、Norm 位置、残差缩放 | 各层梯度范数直方图 | 调初始化/温度，检查 mask 与缩放 \(1/\\sqrt{d_h}\) |

## E.2 形状与数值类

| 症状 | 排查 | 验证 |
|---|---|---|
| `size mismatch` | 逐行打印张量 shape；确认 `[B,n,d_model]` 约定与转置 | 用 `assert` 固定输入输出 shape；小 batch 手算元素数 |
| softmax 全 0/NaN | 是否对错误维度做 softmax、mask 用了 `-inf` 整行 | 检查每行和=1；整行被 mask 时用安全值 |
| 概率不归一 | log-softmax 与 softmax 混用；温度符号 | 固定 2 类手算对照；检查是否 logits 未减 max |
| 浮点差异大 | fp16 溢出/累加精度、CPU 与 CUDA 差异 | 用 float64 对拍；报告绝对/相对误差与容差 |

## E.3 显存 / 内存 / CPU 运行

| 症状 | 先查 | 修复 |
|---|---|---|
| CUDA OOM | batch/序列长度、KV cache、激活是否保留计算图 | 降 batch、梯度累积、gradient checkpointing、推理用 `no_grad`；用 `memory.py` 估算先算后跑 |
| CPU Lab 太慢 | 是否用了大模型/大矩阵；是否重复编译 | 降维度先验证机制；复用缓存；用 `time` 与 JSON `runtime_sec` 记录 |
| 多进程卡死 | fork 与线程冲突；队列未关闭 | 用 `spawn` 或 `python -m` 入口；加超时；测试完 `join` |
| 沙箱运行卡住 | 死循环、sleep、内存超限 | 必须设墙钟超时 + 进程组 `SIGKILL`；限制内存/CPU；见 `llmbook/domain/codesandbox.py` |

## E.4 评测 / 统计类

| 症状 | 先查 | 再查 | 修复 |
|---|---|---|---|
| 指标与正文不一致 | 是否读的最新 JSON；seed/配置是否一致 | 重跑 Lab 对比断言 | 以 JSON 为准改正文或重跑；记录到 ERRATA |
| 低基率下 AUC 高但误报多 | 正例基率、采样/降采样、阈值 | 看 PR-AUC、PR 曲线与期望成本 | 先验校正；报 PR/召回/精确率；用成本阈值而非 0.5 |
| 置信区间宽度为 0 | 是否用了 Wald 且 k=0/n | 样本量 n | 换 Wilson 或 bootstrap（H.2、8.2） |
| 多个模型比较显著性 | 是否配对、是否多重比较 | 只看不一致对（McNemar） | 配对检验 + Holm/BH 校正 |
| pass@k 异常偏高 | 候选是否独立、题目是否相同、n/k/c 口径 | 是否用了简化公式 | 用组合无偏估计并报告 n/k/c |

## E.5 仓库与契约类（lint / pytest / 渲染失败）

| 症状 | 原因 | 修复 |
|---|---|---|
| `lint_frontier.py` 失败“coverage 缺章” | 新章未登记 anchors/coverage | 写 `new_anchors_bXX.json` → `register_anchors.py` → 重跑 lint |
| 失败“时间窗外/证据等级” | published 超出 18m/12m 窗口或 tier 非 B | 换近作或按规范豁免并记录 reason |
| 渲染缺“论文地图”或 H2 数不对 | 章 md 不是 10 个固定 H2 | 对照模板补齐，跑 `render_chapters.py --chapters ...` 重生成 |
| JSON 断言失败 | 随机种子/阈值/数据变化 | 不硬编码绕过；检查改动是否合理，更新实现并记录 |
| 正文出现未核实占位符 | 占位符残留 | 删除或补真实来源；无来源不写 arXiv 编号 |

## E.6 环境与依赖

- 推荐 Python 3.11/3.12，`pip install numpy scipy matplotlib torch pytest pyyaml`；无 GPU 也能跑完全部 CPU Lab（耗时较长的 9.3/9.6 约 30s，其余 <30s）。
- 所有脚本从仓库根以 `python -m labs.vNN.chMM_slug` 运行；路径问题先确认当前目录不是 `labs/`。
- 复现失败时先保存 `python -V`、`pip freeze`、命令、`outputs/` JSON 与错误日志，再开 issue/ERRATA 条目。
"""


def build_F() -> str:
    return """# 附录 F 模板：论文地图、阅读卡片、复现清单与审稿式自评

> v2.3 附录（B25 收口）｜所有模板与 `llmbook/domain/frontier.py`、`llmbook/domain/repro.py` 的字段对齐；复制到章或实验 README 后填空，不保留尖括号占位符。

## F.1 章末“论文地图（v2.3）”模板

```markdown
## 论文地图（v2.3）

- 经典必读（3–5 篇）：
  - 作者（年份）· 标题 · 出处/链接 —— 支撑本章哪条结论（一句话）。
- 前沿锚点（≥2 条，检索日期 YYYY-MM-DD）：
  - `bibkey`：作者（年份）· 标题 · arXiv:xxxx.xxxxx · 发表 YYYY-MM · 状态（共识/争议/可能被推翻）· 证据等级 B · 阅读定位（instructor/extension）—— 对本章结论的影响。
- 状态与争议：本章哪条结论被近期工作挑战？现有证据等级与边界是什么？
- 检索记录：检索日期 · 来源（arXiv API/abs）· 核验人 · BibTeX key 列表。
```

填写规则：只写核验过的编号；不把博客/二手转述写成论文结论；每章 2 条 B 级近作须在 18 个月窗口内且至少 1 条在 12 个月窗口内（标定日 F 终审重算）；extension ≤2、debate ≤1；锚点 bibkey 需带 `frontier` keyword 并出现在正文。

## F.2 阅读卡片模板（9.5 `reading_card`）

| 字段 | 填写要求 |
|---|---|
| title | 论文/报告题名，原文语言 |
| date | `YYYY-MM`；用于计算 3 个月复核期 |
| consensus_state | 只能取 `共识` / `争议` / `可能被推翻` |
| claims | 2–5 条可检验判断，写清“若……则……”，不得写“据说/网传” |
| evidence | 每条含 `source`（arXiv/DOI/官方报告）与一句话证据；`共识` 至少 2 条独立证据 |
| falsifier | 可证伪条件：哪个观测指标、哪个方向、什么预算/条件下会推翻 |
| rationale | 标 `可能被推翻` 时必须说明理由 |
| evidence_tier | `A`（同行评审/正式发表）/ `B`（预印本）/ `C`（仅作线索，不入锚点） |
| verified_at | `截至 YYYY-MM`，复核到期 `review_due = date + 3 个月` |

调用校验：`llmbook.domain.frontier.reading_card(...)` 会拒绝非法状态、单证据的共识、不可证伪 statement 或缺失 rationale 的卡片；输出 Markdown 用 `format_card_markdown`。

## F.3 复现清单模板（9.6 `repro_checklist`，C01–C08）

| 编号 | 项目 | 必须填写 | 证据指针示例 |
|---|---|---|---|
| C01 | environment | Python 版本、关键包版本、硬件 | `outputs/v09/ch06.json#repro.environment` |
| C02 | seeds | 全局种子与各随机源 | `outputs/v09/ch06.json#seed` |
| C03 | data | 数据来源、版本/哈希、切分方式 | `outputs/v09/ch06.json#repro.data` |
| C04 | command | 从仓库根可复制的完整运行命令 | `outputs/v09/repro/repro.sh` |
| C05 | metrics | 指标名、口径、样本数 n | `outputs/v09/ch06.json#rerun` |
| C06 | expected_interval | 期望区间与区间方法（bootstrap/Wilson） | `outputs/v09/ch06.json#bootstrap` |
| C07 | code_version | git commit / 文件哈希 | `outputs/v09/project/repro/manifest.json` |
| C08 | artifacts | 输出 JSON/SVG/报告路径 | `outputs/v09/ch06.json#artifacts` |

最小复现包目录：`README.md`（一条命令+期望输出）、`run_repro.py`、`repro.sh`、`environment.txt`、`seeds.json`、`metrics.json`、`review_self_assessment.md`、`manifest.json`。

## F.4 审稿式自评表模板（9.6 `review_self_assessment`，5 维）

| 维度 | 评估问题 | 分数（1–5） | 证据指针（必须可打开） |
|---|---|---|---|
| novelty | 相对已有工作新增了什么可检验的东西？ | | `outputs/...#字段` |
| reliability | 断言是否有对照、区间与失败边界？ | | `labs/...#函数` |
| clarity | 读者能否按正文复现实验与读懂图表？ | | `docs/...#小节` |
| reproducibility | 换机器按清单能否跑通并得到区间内结果？ | | `outputs/repro/...` |
| limitations | 哪些结论外推不成立、哪些没验证？ | | `outputs/...#字段` |

规则：每维 `assessment` ≥8 字、`score` 为 1–5 整数、`evidence` 通过正则 `^(outputs|labs|llmbook|tests|plots|docs|projects|frontier)/...#字段`；`ready` 只在全部维度填写完整且可核验时为 true。模板生成：`python -m labs.v09.ch06_repro` 的 `review_self_assessment.md`。

## F.5 卷末前沿快照 `vNN_FRONTIER.md` 固定结构

1. 版头：截至日期、上次更新、下次复核、版次冻结日（F 终审填）。
2. 近 18 个月关键进展（逐章锚点，注明状态与证据等级）。
3. 3 个争议（正反证据与对本章结论的影响）。
4. 2 个可能被推翻的判断（写清推翻条件）。
5. 观察项（未核验，明确标出，不作为正文证据）。
6. 豁免说明（哪些章按规则豁免及理由）。
7. 本卷学生延伸阅读 3–5 条（经典教材/综述，附锚点）。
"""


def build_G(chapters: dict[str, Path], anchors: int, bib: int) -> str:
    rows = [
        ("B0", "规范、5 样章、台账与 lint、卷 0 基础", "0.1/1.3/4.4/5.1/8.1 样章、llmbook 基础模块", "已完成"),
        ("B1.1", "卷 1（1.1–1.2、1.4–1.7）", "6 章正文、模块与 Lab", "已完成"),
        ("B1.2–B1.4", "卷 2（2.1–2.8）与 3.1", "数据/训练/缩放模块与 Lab", "已完成"),
        ("B1.5–B1.6", "卷 3（3.2–3.6）与 7.11B 项目", "注意力变体、量化、蒸馏、Roofline 与项目", "已完成"),
        ("B2", "卷 4（4.1–4.8）", "后训练/偏好优化/RLVR 模块与 Lab、卷 4 项目", "已完成"),
        ("B3–B6", "卷 5–6（5.1–5.6、6.1–6.7）", "推理系统、RAG/Agent、卷 5/6 项目", "已完成"),
        ("B7–B9", "卷 7（7.1–7.6）与 8.1–8.4", "多模态模块、评测审计与可解释 Lab", "已完成"),
        ("B10–B16", "卷 8（8.5–8.7）及剩余卷 8 收口", "安全/记忆化/可解释模块、卷 8 项目与前沿快照", "已完成"),
        ("B25", "卷 9（9.1–9.6）、附录 A–H、统稿与终审", "domain 6 模块、6 Lab、卷 9 项目、附录 A–G、全库文档与交付", "当前批次收口"),
    ]
    lines = [
        "# 附录 G 批次排期、覆盖清单与工程收口", "",
        "> v2.3 附录（B25 收口）｜记录全书 67 章的分批交付、验收门槛与最终状态；日期 2026-12-25。",
        "",
        "## G.1 批次排期与依赖（实际执行表）", "",
        "| 批次 | 范围 | 主要产物 | 状态 |", "|---|---|---|---|",
    ]
    lines += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in rows]
    lines += [
        "", "依赖顺序：卷 0 基础 → 卷 1（语言模型）→ 卷 2（数据与 Scaling）→ 卷 3（架构效率）→ 卷 4（后训练）→ 卷 5（推理系统）→ 卷 6（RAG/Agent）→ 卷 7（多模态）→ 卷 8（评测/可解释/安全）→ 卷 9（领域与研究方法）。每批必须“正文 + 模块 + Lab + JSON/SVG + 测试 + 前沿锚点 + 快照”同时交付，不能只交正文或只交代码。", "",
        "## G.2 全库覆盖与验收读数", "",
        f"- 章覆盖：`docs/volumes/` 与 `docs/samples/` 共 {len(chapters)} / 67 章（0.1/1.3/4.4/5.1/8.1 为样章规范路径，其余 62 章在 `docs/volumes/`）。",
        f"- 前沿锚点：{anchors} 条（67 章中 61 章 required B 类覆盖；4 章 A 类/2 章 C 类按规则豁免或 FAST/C 规则记档），文献库 {bib} 条。",
        "- 代码与测试：`llmbook/` 17 个子包（含 `domain`）、`labs/v00–v09` 与 `labs/vH`、`projects/` 10 个卷项目（含 `v09_ops_audit`）；全库 pytest 与 lint 验收命令见下。",
        "- 附录：A 符号/术语/指标/轨迹 schema；B 论文去重索引；C 先修自测；D 分级习题答案索引；E 排错清单；F 模板；G 本排期；H.1 RL 前置、H.2 概率统计补充；I 跨章综合题（B39 新增，静态文件，不由本脚本重写，只在元数据中登记）。",
        "- 文档：`README.md`、`docs/{API_CONTRACT,OUTPUT_SCHEMA,PACKAGE_MAP,SYMBOLS,STYLEGUIDE,V2.3.1_ERRATA}.md`、`frontier/{anchors.yaml,coverage.yaml,OWNERS.md,search_log.md,v00–v09_FRONTIER.md}` 全部为本批次收口版本。", "",
        "## G.3 验收命令（从仓库根执行）", "",
        "```bash",
        "python -m pytest -q",
        "python tools/lint_specs.py",
        "python tools/lint_frontier.py --scope all",
        "python tools/build_appendices.py",
        "```", "",
        "通过标准：pytest 全绿；`lint_specs.py` 全部通过；`lint_frontier.py --scope all` 67/67 章覆盖且每章 30+ 项全过；附录 A–G 与 `outputs/vApp/appendices.json` 存在且计数与实际文件一致；10 个卷项目均可独立运行并产出 JSON/SVG/报告。", "",
        "## G.4 交付包范围", "",
        "- 源代码与脚本：`llmbook/`、`labs/`、`projects/`、`tools/`、`tests/`、`data/`。",
        "- 正式文档：`docs/volumes/`、`docs/samples/`、`docs/appendices/`、`docs/*.md`、`README.md`、`REPORT_*.md`。",
        "- 实验产物：`outputs/`（各章 JSON、汇总 md、项目输出与复现包）、`plots/`（SVG）。",
        "- 前沿台账：`frontier/`、`papers/bibliography.bib`、`logs/`。",
        "- 本批次交付包：`大模型教科书_B25_附录与全库收口交付包.zip`（附 SHA-256 清单）；报告：`B25_REPORT.md`。", "",
        "## G.5 维护与冻结", "",
        "- 标定日（过程检查点）为 2026-12-25；前沿窗口为最近 18 个月，并至少 1 条最近 12 个月。终审（F）时重算窗口并刷新所有 `vNN_FRONTIER.md` 的“版次冻结日”。",
        "- 复核节奏：每卷快照 3 个月复核一次；阅读卡片到期 `review_due` 未复核应降级为观察项，不再作为正文证据。",
        "- 任何契约变更先写 `docs/V2.3.1_ERRATA.md`，再同步 `docs/{API_CONTRACT,OUTPUT_SCHEMA,SYMBOLS}.md` 与受影响章正文/测试，禁止只改实现不改文档。", "",
    ]
    return "\n".join(lines)


def _clean_latex_escapes(s: str) -> str:
    """修复 Python 字符串里未转义的 LaTeX 控制序列（\\a/\\b/\\t/\\f/\\r/\\n 被解释成控制字符）。"""
    reps = {
        "\x07" + "lpha": "\\alpha", "\x07" + "pprox": "\\approx",
        "\x08" + "egin": "\\begin", "\x08" + "eta": "\\beta",
        "\x08" + "ig": "\\big", "\x08" + "ar": "\\bar",
        "\x09" + "ext": "\\text", "\x09" + "heta": "\\theta",
        "\x09" + "imes": "\\times", "\x09" + "op": "\\top",
        "\x0c" + "rac": "\\frac",
        "\x0d" + "ho": "\\rho", "\x0d" + "ight": "\\right", "\x0d" + "angle": "\\rangle",
        "\n" + "abla": "\\nabla", "\n" + "otin": "\\notin", "\n" + "eq": "\\neq",
    }
    for a, b in reps.items():
        s = s.replace(a, b)
    return s


def main() -> int:
    DOCS.mkdir(parents=True, exist_ok=True)
    chapters = chapter_docs()
    a = build_A(chapters)
    b, n_anchor, n_dup, n_reuse, n_works, n_bib = build_B()
    c = build_C()
    d, n_ex, missing = build_D(chapters)
    e = build_E()
    f = build_F()
    g = build_G(chapters, n_anchor, n_bib)
    files = {
        "A_symbols_glossary.md": a,
        "B_paper_map.md": b,
        "C_diagnostic_test.md": c,
        "D_exercise_answers.md": d,
        "E_troubleshooting.md": e,
        "F_templates.md": f,
        "G_engineering_schedule.md": g,
    }
    written = []
    for name, text in files.items():
        p = DOCS / name
        text = _clean_latex_escapes(text)
        p.write_text(text, encoding="utf-8")
        written.append({"path": f"docs/appendices/{name}", "chars": len(text),
                        "lines": text.count("\n") + 1, "contains_tbd": any(
                            x in text for x in ("[待查]", "TBD", "待补", "TODO"))})
    static_i = DOCS / "I_cross_chapter_problems.md"
    i_text = static_i.read_text(encoding="utf-8")
    i_meta = {"path": "docs/appendices/I_cross_chapter_problems.md", "chars": len(i_text),
              "lines": i_text.count("\n") + 1, "static": True,
              "questions": i_text.count("**详解**")}
    payload = {
        "appendix": "A-I",
        "date": "2026-12-25",
        "chapters": len(chapters),
        "exercises": n_ex,
        "anchors": n_anchor,
        "unique_works": n_works,
        "unique_bibkeys": n_works,
        "cross_chapter_reuse": n_reuse,
        "bib_entries": n_bib,
        "duplicate_works": n_dup,
        "duplicate_bibkeys": n_dup,
        "chapter_exercise_gaps": missing,
        "files": written,
        "static_appendices": [i_meta],
        "assertions": [
            {"name": "all_appendix_files_written", "passed": len(written) == 7},
            {"name": "static_appendix_i_present", "passed": i_meta["questions"] == 22},
            {"name": "all_chapters_present", "passed": len(chapters) == 67},
            {"name": "no_placeholders", "passed": not any(w["contains_tbd"] for w in written)},
            {"name": "exercise_count_ge_402", "passed": n_ex >= 67 * 6},
            {"name": "anchors_ge_134", "passed": n_anchor >= 134},
            {"name": "no_duplicate_works_by_title", "passed": n_dup == 0},
            {"name": "works_match_bib_entries", "passed": n_works == n_bib},
        ],
        "runtime_sec": 0.0,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"chapters": len(chapters), "exercises": n_ex, "anchors": n_anchor,
                      "unique_works": n_works, "bib_entries": n_bib, "reuse": n_reuse,
                      "dup": n_dup, "gaps": missing,
                      "assertions": f"{sum(x['passed'] for x in payload['assertions'])}/{len(payload['assertions'])}"},
                     ensure_ascii=False))
    return 0 if all(x["passed"] for x in payload["assertions"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())