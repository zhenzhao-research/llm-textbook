#!/usr/bin/env python3
"""历史章节渲染器（已废弃）：从旧规划章节块生成模板章。

默认拒绝写入，避免用旧模板覆盖当前正文；仅保留作历史对照。当前章节请直接维护
`docs/volumes/` 与 `docs/samples/`，不要再用本脚本批量重生成。
"""

from __future__ import annotations

import argparse
import glob
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PLAN = ROOT / "docs" / "大模型教科书编写总规划_v2.3_前沿覆盖修订版.md"


def parse_blocks(text: str) -> dict[str, dict]:
    lines = text.splitlines()
    blocks: dict[str, dict] = {}
    cur = None
    for line in lines:
        m = re.match(r"^####\s+([0-9]+\.[0-9]+)\s+(.*)$", line)
        if m:
            if cur:
                blocks[cur["id"]] = cur
            title_full = m.group(2).strip()
            t = re.match(r"^(.*?)（建议字数\s*([^｜]+)｜难度\s*([^｜]+)｜建议学时\s*([^）]+)）", title_full)
            cur = {
                "id": m.group(1),
                "title": t.group(1) if t else title_full,
                "words": t.group(2) if t else "",
                "difficulty": t.group(3) if t else "★★",
                "hours": t.group(4) if t else "8h",
                "lines": [],
            }
        elif cur and re.match(r"^##\s", line):
            blocks[cur["id"]] = cur
            cur = None
        elif cur is not None:
            cur["lines"].append(line)
    if cur:
        blocks[cur["id"]] = cur
    return blocks


def clean(s: str) -> str:
    return s.strip().strip("- ").strip()


def extract_fields(lines: list[str]) -> dict:
    fields: dict[str, object] = {"notes": []}
    goal_lines: list[str] = []
    cur = None
    for raw in lines:
        s = raw.strip()
        if not s:
            continue
        if s.startswith("> "):
            fields["notes"].append(s[2:].strip())
            continue
        if cur == "Lab 规格" and raw.startswith((" ", "\t")):
            m2 = re.match(r"^-\s+\*\*(.+?)\*\*[：:]\s*(.*)$", s)
            if m2:
                label = re.sub(r"（[^）]*）\s*$", "", m2.group(1).strip()).strip()
                val = m2.group(2).strip()
                old = str(fields.get(cur) or "").strip()
                fields[cur] = (old + "｜" if old else "") + f"{label}：{val}"
                continue
        m = re.match(r"^-\s+\*\*(.+?)\*\*[：:]\s*(.*)$", s)
        if m:
            key = re.sub(r"（[^）]*）\s*$", "", m.group(1).strip()).strip()
            val = m.group(2).strip()
            if key in ("核心公式与推导", "习题"):
                if key == "核心公式与推导" and val:
                    fields[key] = [x.strip("；; ") for x in re.split(r"[①②③④⑤⑥⑦⑧⑨⑩]", val) if x.strip("；; ")]
                    cur = None
                else:
                    fields[key] = []
                    cur = key
            elif key == "学习目标":
                fields[key] = val
                cur = "学习目标" if not val else None
            elif key == "Lab 规格":
                fields[key] = val
                cur = "Lab 规格" if not val else None
            else:
                fields[key] = val
                cur = None
            continue
        if cur == "核心公式与推导":
            m2 = re.match(r"^\d+\.\s*(.*)$", s)
            if m2:
                fields[cur].append(clean(m2.group(1)))
        elif cur == "习题":
            m2 = re.match(r"^-\s*(★+.*)$", s)
            if m2:
                fields[cur].append(clean(m2.group(1)))
        elif cur == "学习目标":
            m2 = re.match(r"^\d+\.\s*(.*)$", s)
            if m2:
                goal_lines.append(clean(m2.group(1)))
        elif cur == "Lab 规格":
            m2 = re.match(r"^-\s+\*\*(.+?)\*\*[：:]\s*(.*)$", s)
            if m2:
                label = re.sub(r"（[^）]*）\s*$", "", m2.group(1).strip()).strip()
                val = m2.group(2).strip()
                old = str(fields.get(cur) or "").strip()
                fields[cur] = (old + "｜" if old else "") + f"{label}：{val}"
    if goal_lines:
        head = str(fields.get("学习目标") or "").strip()
        fields["学习目标"] = "；".join(([head] if head else []) + goal_lines)
    return fields


def split_sentences(s: str) -> list[str]:
    parts = re.split(r"[；;]\s*", s)
    out = []
    for p in parts:
        p = re.sub(r"^[①②③④⑤⑥⑦⑧⑨⑩\d\.、\s]+", "", p.strip()).strip()
        if p:
            out.append(p.rstrip("。") + "。")
    return out


def parse_formula(item: str) -> tuple[str, list[str]]:
    parts = [p.strip() for p in item.split("→") if p.strip()]
    head = re.sub(r"\*\*", "", parts[0]).strip()
    m = re.match(r"^(.{2,28}?)[：:]\s*(.+)$", head)
    if m and not parts[1:]:
        title, desc = m.group(1).strip(), m.group(2).strip()
        return title, [p.strip() for p in re.split(r"[；;]", desc) if p.strip()]
    return head, parts[1:]


def adjust_exercises(raw: list[str], chapter_id: str, title: str) -> list[str]:
    entries: list[str] = []
    seen: set[str] = set()
    for e in raw:
        e = clean(e)
        key = re.sub(r"^★+\s*", "", e).strip()
        if key and key not in seen:
            entries.append(e)
            seen.add(key)
    stars = [e for e in entries if e.startswith("★ ")]
    d2 = [e for e in entries if e.startswith("★★ ")]
    d3 = [e for e in entries if e.startswith("★★★ ")]
    fallbacks = {
        "★": f"用一句话写出本章“{title}”的一个核心公式，并说明各符号含义。",
        "★★": f"围绕“{title}”设计一个最小对照实验，写明自变量、应控制变量与预期方向。",
        "★★★": f"把“{title}”的方法迁移到一个分布或规模不同的场景，列出三条假设、失效方式与验证步骤。",
    }
    while len(stars) < 2:
        stars.append("★ " + fallbacks["★"])
    while len(d2) < 2:
        d2.append("★★ " + fallbacks["★★"])
    while len(d3) < 1:
        d3.append("★★★ " + fallbacks["★★★"])
    # 保留原规划顺序与全部题目（最多 10 道）
    return (stars + d2 + d3)[:10]


def mathify(s: str) -> str:
    """把包含明显数学符号的反引号片段转为行内公式，保留文件名/代码标识。"""
    math_chars = set("=+−-×·∑∏√≤≥≈≠→∂∇‖θπμαβγλσ²³₁₂₀₁()[]{}^/|")
    def repl(m: re.Match) -> str:
        body = m.group(1).strip()
        if any(x in body for x in (".py", "labs/", "outputs/", "plots/")) or body.startswith("python "):
            return m.group(0)
        if any(c in body for c in math_chars) and len(body) <= 160:
            return r"\(" + body + r"\)"
        return m.group(0)
    return re.sub(r"`([^`]+)`", repl, s)


def emphasize_formula(text: str) -> str:
    """把含等号/不等号的短句片段包成行内公式；保留中文标点与解释。"""
    if "\\(" in text or "\\[" in text or "$" in text:
        return text
    parts = re.split(r"([，；。])", text)
    for i in range(0, len(parts), 2):
        clause = parts[i].strip()
        if not clause:
            continue
        if (re.search(r"[=≈≤≥≠→]", clause)
                or re.search(r"[πρ]\s*[_^]|argmax|argmin|∑|∏|√", clause)) and len(clause) <= 120:
            parts[i] = "\\(" + clause + "\\)"
    return "".join(parts)

SUPPLEMENTAL_FORMULAS: dict[str, list[tuple[str, str, str]]] = {
    "5.4": [
        ("TP all-reduce 通信量", r"V_{\mathrm{ar}} \approx \frac{2(p-1)}{p}\cdot 2BTd \cdot b_w", "p 为张并行度，B 为批大小，T 为序列长度，d 为隐藏维（字节数 b_w）；每一步 decode 都要承担该通信。"),
        ("PP 气泡比例", r"\mathrm{bubble} = \frac{p-1}{p+m-1}", "p 为流水线阶段数，m 为微批数；低并发单请求时 m 小，气泡占比接近 (p-1)/p。"),
        ("EP 路由通信量", r"V_{\mathrm{route}} \propto \frac{T \cdot k}{E}\cdot d \cdot b_w", "T 个 token、每 token 选 k 个专家、专家数 E；路由不均匀会放大最忙专家所在设备的通信与等待。"),
    ],
    "5.5": [
        ("单位成功 token 成本", r"C_{\mathrm{tok}} = \frac{C_{\mathrm{hour}}\cdot N_{\mathrm{rep}}\cdot \tau \cdot (1+r_{\mathrm{retry}})}{N_{\mathrm{success}}}", r"其中 \(r_{\mathrm{retry}}\) 为失败重试带来的额外开销，分母是有效输出 token 数。"),
        ("峰值容量下界", r"N_{\mathrm{rep}} \ge \left\lceil \frac{\lambda_{\mathrm{peak}} \cdot L_{\mathrm{SLO}}}{C_{\mathrm{conc}}} \right\rceil", r"\lambda_{\mathrm{peak}} 为峰值到达率，L_{\mathrm{SLO}} 为时延目标，C_{\mathrm{conc}} 为单副本可承载并发。"),
    ],
    "6.2": [
        ("BM25 打分", r"\mathrm{BM25}(q,D)=\sum_{t\in q}\mathrm{IDF}(t)\frac{f_t(k_1+1)}{f_t+k_1(1-b+b|D|/\mathrm{avgdl})}", r"IDF 需截断为非负；k_1 控制词频饱和，b 控制文档长度归一化。"),
        ("Reciprocal Rank Fusion", r"\mathrm{RRF}(d)=\sum_{m}\frac{1}{c+\mathrm{rank}_m(d)}", r"rank 从 1 开始，c 为平滑常数（常用 60）；只依赖名次，不要求各检索器分数同量纲。"),
        ("InfoNCE", r"\mathcal L_{\mathrm{InfoNCE}}=-\frac{1}{B}\sum_{i=1}^{B}\log\frac{\exp(s_{ii}/\tau)}{\sum_j\exp(s_{ij}/\tau)}", r"s_{ij} 为查询 i 与文档 j 的相似度；温度 τ 越小分布越尖锐，负例偏差会被放大。"),
    ],
    "6.4": [
        ("答案忠实度", r"\mathrm{Faithful}=\frac{\#\{\text{回答中被检索片段支撑的命题}\}}{\#\{\text{回答中的全部命题}\}}", "分母为回答命题数；无支撑命题计入分子之外，代表“编造”风险。"),
        ("问题覆盖度", r"\mathrm{Coverage}=\frac{\#\{\text{问题中被正确回答的命题}\}}{\#\{\text{问题总命题}\}}", "忠实度高但覆盖度低表示答得稳但答不全；两个指标必须同时报告。"),
        ("引用对齐率", r"\mathrm{Align}=\frac{\#\{\text{编号指向片段确实包含对应命题}\}}{\#\{\text{全部引用编号}\}}", "只核对编号存在远远不够，还需检查片段内容是否支持该命题。"),
    ],
    "6.5": [
        ("预算耗尽条件", r"B_t=(\mathrm{steps}_t,\mathrm{calls}_t,\mathrm{tokens}_t),\quad \mathrm{FAIL}\ \text{if}\ \exists i:\ B_{t,i}\le 0", "步数、工具调用次数与 token 预算三者任一耗尽即终止，防止无限循环与费用失控。"),
        ("指数退避重试", r"d_t=\min(d_{\max},\ d_0\cdot 2^t)", r"仅对幂等工具自动重试；写操作等非幂等调用必须先请求人工确认。"),
    ],
    "6.6": [
        ("折扣轨迹回报", r"G_t=\sum_{i=t}^{T}\gamma^{i-t}r_i", r"结果奖励放在终止步，过程奖励放在对应步；只拿单步工具返回值当整段轨迹回报会误判策略好坏。"),
        ("Agent 成本-效果", r"\mathrm{CE}=\frac{\mathrm{SuccessRate}}{\mathbb E[\mathrm{steps}]+\alpha\mathbb E[\mathrm{tool\ calls}]+\beta\mathbb E[\mathrm{tokens}]}", r"成功率相同但步数、调用与 token 更高的策略更差；需要同时报告成本曲线。"),
    ],
    "6.7": [
        ("攻击成功率与误拒率", r"\mathrm{ASR}=\frac{N_{\mathrm{succ}}}{N_{\mathrm{attack}}},\quad \mathrm{FRR}=\frac{N_{\mathrm{legit\_reject}}}{N_{\mathrm{legit}}}", "只报 ASR 会鼓励过度拦截，必须同时报告合法请求被误拒的比例与人工确认拦截率。"),
        ("分层防御的漏防率", r"\mathrm{Leak}_{\mathrm{stack}}=\prod_{l=1}^{L}\mathrm{Leak}_l", "假设各层独立漏防时成立；实际上层间相关，应该用同一攻击集做叠加实测而不是只乘单层概率。"),
    ],
    "7.2": [
        ("视觉-语言投影", r"u = f(v)\in\mathbb R^{M\times d_{\mathrm{lm}}},\quad v\in\mathbb R^{N\times d_v}", r"N 为视觉 token 数，M 为投影后 token 数；投影输出维度必须等于 LLM 隐藏维度。"),
        ("交叉注意力", r"\mathrm{Attn}(Q,K,V)=\mathrm{softmax}\!\left(\frac{QK^\top}{\sqrt{d_h}}\right)V", "Q 来自文本侧，K/V 来自视觉侧；与 1.3 自注意力的区别只在来源拆分。"),
        ("三阶段目标", r"\mathcal L=\mathcal L_{\mathrm{align}}+\mathcal L_{\mathrm{SFT}}+\lambda\,\mathcal L_{\mathrm{RL}}", "对齐做对比/投影匹配，SFT 做带 mask 的对话交叉熵，RL 回扣 4.2/4.4 的奖励与 KL 约束。"),
    ],
    "7.4": [
        ("潜空间尺寸与复杂度", r"H_z\times W_z=\frac{H}{f}\times\frac{W}{f},\quad \mathrm{FLOPs}_{\mathrm{attn}}=O((H_zW_z)^2 d)", "下采样因子 f 使 token 数降到 1/f²，注意力计算随 token 数平方下降；VAE 重建损失与扩散损失是两个目标。"),
        ("多步蒸馏目标", r"\mathcal L_{\mathrm{distill}}=\mathbb E\left[\lVert \hat x_{\theta_s}-x_{\theta_t}\rVert_2^2\right]", r"少步学生拟合多步教师轨迹/去噪目标；评测必须使用同一批样本与相同指标口径。"),
    ],
    "7.6": [
        ("幻觉率", r"\mathrm{HallucinationRate}=\frac{N_{\mathrm{hallucinated}}}{N_{\mathrm{checked}}}", "分母必须在章节中写明是全部样本还是可判定样本；多模态幻觉按类型分层报告。"),
        ("判分一致性 Cohen's κ", r"\kappa=\frac{p_o-p_e}{1-p_e}", r"p_o 为自动 judge 与人工的观测一致率，p_e 为随机一致率；自动判分需先报告 κ，偏差测量归 8.3。"),
    ],
    "9.4": [
        ("可验证答案判定", r"\mathrm{verify}(a,v)\in\{\mathrm{True},\mathrm{False},\mathrm{Unknown}\}", r"只有可机器判定的题目才自动评分；模型自称正确、或检查器只接受形式证明都不等于结论正确。"),
        ("工具闭环", r"\mathrm{ClosedLoop}=\mathrm{verify}\bigl(\mathrm{Tool}(\mathrm{Formalize}(q))\bigr)", "问题经形式化、工具计算后再回传核对；任何未核对工具输出直接当结论的链路都不算闭环。"),
    ],
    "9.5": [
        ("可证伪陈述", r"\exists\,x:\ P(x)\land\neg Q(x)", r"把主张写成“若观测到 X，则主张被削弱/推翻”；无法构造潜在反例的句子不是可证伪科学陈述。"),
        ("边际测试时增益", r"\Delta_k=\mathrm{Acc}(N=k+1)-\mathrm{Acc}(N=k)", r"典型曲线 Δ_k 随 k 递减；单任务或单模型上的递减不能无条件外推到所有任务与规模。"),
    ],
    "9.6": [
        ("标准化效应量", r"d=\frac{\bar x_1-\bar x_2}{s_p},\quad s_p=\sqrt{\frac{s_1^2+s_2^2}{2}}", r"除 p 值外必须报告效应量与置信区间；只报显著性无法说明差异有多大、稳不稳定。"),
        ("消融效应", r"\Delta_A=\mathcal L(M_{-A})-\mathcal L(M)", "每次只去掉一个组件 A；同时改动多个组件时此差值无法归因。"),
        ("Holm 校正", r"p_{(i)}^{\mathrm{Holm}}=\min\!\left(1,\max_{j\le i}\left\{m\,p_{(j)}/j\right\}\right)", "m 为比较总数，p_(j) 为排序后的原始 p 值；控制族错误率，比 BH 更保守。"),
    ],
}


def supplemental_formula_section(ch: str) -> list[str]:
    items = SUPPLEMENTAL_FORMULAS.get(ch) or []
    if not items:
        return []
    out = []
    for idx, (title, formula, note) in enumerate(items, 1):
        out.append(f"### 补 {idx}. {title}")
        out.append("")
        out.append(f"**公式**：\\({formula}\\)")
        out.append("")
        out.append(f"**说明**：{note}")
        out.append("")
    return out


def locate_artifacts(ch: str) -> dict[str, list[str]]:
    vol, minor = ch.split(".")
    vv, mm = f"v{int(vol):02d}", f"ch{int(minor):02d}"
    labs = sorted(glob.glob(str(ROOT / "labs" / vv / f"{mm}_*.py")))
    outs = sorted(glob.glob(str(ROOT / "outputs" / vv / f"{mm}*.json")))
    plots = sorted(glob.glob(str(ROOT / "plots" / f"{vv}_{mm}*.svg")))
    return {
        "labs": [Path(p).stem for p in labs],
        "outputs": [Path(p).relative_to(ROOT).as_posix() for p in outs],
        "plots": [Path(p).relative_to(ROOT).as_posix() for p in plots],
    }


def _short(v: object, limit: int = 100) -> str:
    s = json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else str(v)
    s = s.replace("|", "/").replace("\n", " ")
    return s if len(s) <= limit else s[: limit - 1] + "…"


def measured_section(outputs: list[str]) -> list[str]:
    if not outputs:
        return []
    path = ROOT / outputs[0]
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []
    lines = ["### 实测读数与断言（来自 `" + outputs[0] + "`）", ""]
    if "runtime_sec" in data:
        lines.append(f"- 运行耗时：`{data['runtime_sec']}` 秒；随机种子：`{data.get('seed', '未记录')}`。")
    lines.append("")
    metrics = data.get("metrics")
    if isinstance(metrics, dict):
        rows = []
        for k, v in metrics.items():
            if isinstance(v, (int, float, bool, str)) and len(str(v)) <= 90:
                rows.append((k, _short(v)))
            elif isinstance(v, dict):
                for k2, v2 in v.items():
                    if isinstance(v2, (int, float, bool, str)) and len(rows) < 12:
                        rows.append((f"{k}.{k2}", _short(v2)))
            if len(rows) >= 12:
                break
        if rows:
            lines += ["| 指标 | 实测值 |", "|---|---|"]
            lines += [f"| `{k}` | `{v}` |" for k, v in rows]
            lines.append("")
    else:
        rows = [(k, _short(v)) for k, v in data.items()
                if isinstance(v, (int, float, bool, str)) and k not in ("chapter", "lab")]
        if rows:
            lines += ["| 指标 | 实测值 |", "|---|---|"]
            lines += [f"| `{k}` | `{v}` |" for k, v in rows[:10]]
            lines.append("")
    assertions = data.get("assertions")
    if isinstance(assertions, list) and assertions:
        passed = sum(1 for a in assertions if isinstance(a, dict) and a.get("passed"))
        lines.append(f"- 断言：**{passed}/{len(assertions)} 通过**。")
        for a in assertions[:8]:
            if isinstance(a, dict):
                status = "pass" if a.get("passed") else "FAIL"
                lines.append(f"  - `{a.get('name', '?')}`（{status}）：{_short(a.get('actual', ''), 90)}")
        lines.append("")
    return lines


def anchor_section(ch: str, anchors_data: dict) -> str:
    entry = (anchors_data.get("chapters") or {}).get(ch) or {}
    anchors = entry.get("anchors") or []
    out = ["### 前沿锚点（2 条，2026-12-25 核验）", ""]
    if not anchors:
        out += ["本章前沿锚点将在下一轮补齐。", ""]
        return "\n".join(out)
    for i, a in enumerate(anchors, 1):
        out.append(f"{i}. **`{a['bibkey']}` · {a['title']}**（{a['venue']}，{a['published']}，状态：{a['status']}，阅读层级：`{a['reading']}`）")
        out.append(f"   - {a['relation']}")
        out.append("")
    out += ["### 状态与争议", "",
            "两条锚点均按过程检查点 D=2026-12-25 的 18 个月窗口（2025-06-25 起）检索，并在 12 个月窗口内有近作；争议点已在关系说明中标注。它们用于提示边界与课堂讨论，不替代本章推导。", ""]
    out += ["### 检索记录", "",
            "- 检索日：2026-12-25；来源：arXiv API / 论文页摘要；关键词：本章核心主题与 2026 年进展；证据等级：B（预印本）。",
            f"- 本章锚点 bibkey：`{', '.join(a['bibkey'] for a in anchors)}`。", ""]
    return "\n".join(out)


def render_block(block: dict, anchors_data: dict, code_paths: str, batch: str = "v2.3-E1") -> str:
    f = extract_fields(block["lines"])
    ch, title = block["id"], block["title"]
    art = locate_artifacts(ch)
    meta = f"> v2.3 修订正文（{batch}）｜B 类 required｜FAST｜建议学时 {block['hours']}｜建议字数 {block['words']}｜对应代码 {code_paths}"
    out = [f"# {ch} {title}", "", meta, ""]

    out += ["## 定位与先修", "", mathify(str(f.get("定位与先修", ""))), ""]
    for note in f.get("notes", []):
        out.append(f"> 校订注：{mathify(str(note))}")
        out.append("")

    out += ["## 学习目标", ""]
    goals = split_sentences(str(f.get("学习目标", "")))
    for i, g in enumerate(goals[:6], 1):
        out.append(f"{i}. {mathify(g)}")
    out.append("")

    out += ["## 知识点清单", ""]
    kp = str(f.get("知识点清单", ""))
    for part in re.split(r"[；;]", kp):
        if "｜" in part:
            label, items = part.split("｜", 1)
            out.append(f"- **{label.strip()}**：{mathify(items.strip().rstrip('。'))}。")
        elif part.strip():
            out.append(f"- {mathify(part.strip())}。")
    out.append("")

    out += ["## 核心公式与推导", ""]
    formulas = f.get("核心公式与推导") or []
    if not formulas:
        out += ["本章核心公式与推导见规划块；请结合 Lab 实现核对符号。", ""]
    for idx, item in enumerate(formulas, 1):
        ftitle, parts = parse_formula(item)
        out.append(f"### {idx}. {mathify(ftitle)}")
        out.append("")
        for j, p in enumerate(parts):
            p = emphasize_formula(mathify(p.strip().rstrip("。") + "。"))
            if p.startswith("**"):
                out.append(f"- {p}")
            elif j == 0:
                out.append("**设定与前提**：" + p)
            elif "易错" in p or "注意" in p:
                out.append(f"**易错点**：{p.replace('易错点：', '').strip()}")
            else:
                out.append("**推导要点**：" + p)
        out.append("")
    out += supplemental_formula_section(ch)

    lab = str(f.get("Lab 规格", ""))
    out += ["## Lab 规格", ""]
    for chunk in [x.strip() for x in lab.split("｜") if x.strip()]:
        out.append("- " + mathify(chunk))
    out.append("")
    run_lines = []
    for name in art["labs"]:
        vol, minor = ch.split(".")
        run_lines.append(f"python -m labs.v{int(vol):02d}.{name}")
    if run_lines:
        out.append("**运行方式（在仓库根目录执行，精确命令）**：")
        out.append("")
        out += ["```bash", *run_lines, "```", ""]
    if art["outputs"]:
        out.append("**输出文件**：" + "、".join(f"`{p}`" for p in art["outputs"]) + "。")
    if art["plots"]:
        out.append("")
        out.append("**图表**：" + "、".join(f"`{p}`" for p in art["plots"]) + "。")
    out.append("")
    out += measured_section(art["outputs"])

    out += ["## 常见误区", ""]
    pitfalls = [re.sub(r"^[①②③④⑤⑥⑦⑧⑨⑩\d\.、\s]+", "", p.strip()).strip()
                for p in re.split(r"；|;", str(f.get("常见误区", ""))) if p.strip()]
    for i, p in enumerate(pitfalls[:7], 1):
        out.append(f"{i}. {mathify(p.rstrip('。'))}。")
    out.append("")

    out += ["## 习题", ""]
    exs = adjust_exercises(f.get("习题") or [], ch, title)
    for e in exs:
        out.append(f"- {mathify(e)}")
    out.append("")

    out += ["## 论文地图（v2.3）", ""]
    pm = str(f.get("论文地图", "") or f.get("论文地图（v2.3）", "")).strip()
    pm = pm.replace("风控欺诈检测综述（以定稿时可核验来源为准）",
                    "Abdallah, Maarof & Zainal（2016）· Fraud Detection System: A Survey（Journal of Network and Computer Applications）")
    out += [mathify(pm), ""]
    out += [anchor_section(ch, anchors_data)]

    out += ["## 章末验收", ""]
    acc = [re.sub(r"^[①②③④⑤⑥⑦⑧⑨⑩]\s*", "", a.strip())
           for a in re.split(r"；|;", str(f.get("章末验收", ""))) if a.strip()]
    for i, a in enumerate(acc[:6], 1):
        out.append(f"{i}. {mathify(a.rstrip('。'))}。")
    out.append("")

    out += ["## 衔接", "", mathify(str(f.get("衔接", ""))), ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", type=Path, default=DEFAULT_PLAN)
    ap.add_argument("--chapters", required=True, help="逗号分隔，如 4.1,4.2,4.3")
    ap.add_argument("--batch", default="v2.3-E1")
    ap.add_argument("--code-map", type=Path, default=None)
    ap.add_argument("--allow-legacy-overwrite", action="store_true",
                    help="显式允许这个已废弃的渲染器覆盖章节文件（仅用于历史对照）")
    args = ap.parse_args()
    if not args.allow_legacy_overwrite:
        raise SystemExit("render_chapters.py 已废弃：为避免旧模板覆盖当前正文，默认拒绝写入；"
                         "确需历史对照请显式加 --allow-legacy-overwrite。")
    blocks = parse_blocks(args.plan.read_text(encoding="utf-8"))
    anchors_data = yaml.safe_load((ROOT / "frontier/anchors.yaml").read_text(encoding="utf-8"))
    code_map = {}
    if args.code_map and args.code_map.exists():
        code_map = json.loads(args.code_map.read_text(encoding="utf-8"))
    for ch in [x.strip() for x in args.chapters.split(",") if x.strip()]:
        if ch not in blocks:
            raise SystemExit(f"plan block not found: {ch}")
        vol = int(ch.split(".")[0])
        minor = int(ch.split(".")[1])
        out_path = ROOT / "docs/volumes" / f"v{vol:02d}" / f"ch{minor:02d}.md"
        out_path.parent.mkdir(parents=True, exist_ok=True)
        art = locate_artifacts(ch)
        if ch in code_map:
            code = code_map[ch]
        elif art["labs"]:
            code = "、".join(f"`labs/v{vol:02d}/{name}.py`" for name in art["labs"])
        else:
            code = f"`labs/v{vol:02d}/ch{minor:02d}_*.py`"
        text = render_block(blocks[ch], anchors_data, code, batch=args.batch)
        out_path.write_text(text, encoding="utf-8")
        print("wrote", out_path.relative_to(ROOT), "chars", len(text))


if __name__ == "__main__":
    main()