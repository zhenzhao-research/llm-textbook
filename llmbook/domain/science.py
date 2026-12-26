"""9.4 科学与数学：sympy 可验证答案核对（对/错/不确定）、工具调用一轮闭环与复现清单。"""
from __future__ import annotations

import re

import sympy as sp

_LOCALS = {"x": sp.Symbol("x"), "y": sp.Symbol("y"), "n": sp.Symbol("n", integer=True, positive=True),
           "sin": sp.sin, "cos": sp.cos, "exp": sp.exp, "log": sp.log, "sqrt": sp.sqrt,
           "diff": sp.diff, "integrate": sp.integrate, "Rational": sp.Rational}
_VERDICTS = ("对", "错", "不确定")


def _to_expr(text):
    s = str(text).strip()
    if s.startswith("Rational(") and s.endswith(")"):
        return sp.Rational(*[int(v) for v in s[9:-1].split(",")])
    return sp.sympify(s, locals=_LOCALS, evaluate=True)


def _parse_expected(expected):
    """把标准答案解析为 sympy 表达式列表；支持 '[a, b]' 列表或单个表达式。解析失败抛异常。"""
    s = str(expected).strip()
    if s.startswith("[") and s.endswith("]"):
        inner = s[1:-1].strip()
        if not inner:
            return []
        return [_to_expr(part) for part in inner.split(",")]
    return [_to_expr(s)]


def _same(a, b) -> bool:
    try:
        if sp.simplify(a - b) == 0:
            return True
    except Exception:
        pass
    try:
        if sp.Abs(sp.N(a - b)) < 1e-9:
            return True
    except Exception:
        return False
    return False


def verify_answer(expr: str, expected: str) -> dict:
    """机器核对答案。返回 {'verdict': '对'|'错'|'不确定', 'reason': ..., 'parsed': ...}。
    - 方程（含 '='）：sympy 求全部解；与标准答案集合比较。多解只答一部分→不确定；完全不对→错。
    - 表达式（化简/求导/积分）：sympy 求值后与标准答案做符号差化简（必要时数值容差）。
    - 无法解析、标准答案为自然语言、空答案→不确定（不把“不确定”当成对）。"""
    out = {"verdict": "不确定", "reason": "", "parsed": None}
    if expected is None or str(expected).strip() == "":
        out["reason"] = "empty_expected"; return out
    if re.search(r"[^\x00-\x7f]", str(expected)):
        out["reason"] = "natural_language_expected"; return out
    try:
        text = str(expr).strip()
        if "=" in text:
            lhs, rhs = text.split("=", 1)
            lhs_e, rhs_e = _to_expr(lhs), _to_expr(rhs)
            free = sorted((lhs_e - rhs_e).free_symbols, key=lambda s: s.name)
            if len(free) != 1:
                out["reason"] = f"expected_one_unknown_got_{len(free)}"; return out
            sym = free[0]
            sols = sp.solve(sp.Eq(lhs_e, rhs_e), sym)
            exp_list = _parse_expected(expected)
            out["parsed"] = {"solutions": [str(s) for s in sols], "expected": [str(e) for e in exp_list]}
            if not sols:
                out["verdict"] = "对" if not exp_list else "错"; out["reason"] = "no_solution"; return out
            if not exp_list:
                out["reason"] = "empty_expected_list"; return out
            matched_exp = [e for e in exp_list if any(_same(e, s) for s in sols)]
            if len(matched_exp) == len(exp_list) and len(exp_list) == len(sols):
                out["verdict"] = "对"; out["reason"] = "solution_set_equal"
            elif len(matched_exp) == len(exp_list) and len(exp_list) < len(sols):
                out["verdict"] = "不确定"; out["reason"] = "partial_solution_set"
            elif len(matched_exp) == len(exp_list) and len(exp_list) > len(sols):
                out["verdict"] = "错"; out["reason"] = "extra_solutions_in_expected"
            else:
                out["verdict"] = "错"; out["reason"] = "solution_mismatch"
            return out
        val = sp.simplify(_to_expr(text))
        exp_list = _parse_expected(expected)
        if len(exp_list) != 1:
            out["verdict"] = "不确定"; out["reason"] = "expected_is_list_for_expression"; return out
        target = exp_list[0]
        out["parsed"] = {"value": str(val), "expected": str(target)}
        if _same(val, target):
            out["verdict"] = "对"; out["reason"] = "symbolic_equal"
        else:
            out["verdict"] = "错"; out["reason"] = f"simplified_diff={sp.simplify(val - target)}"
        return out
    except Exception as e:  # 解析失败、含自然语言答案、sympy 不支持的写法
        out["verdict"] = "不确定"; out["reason"] = f"unparsable::{type(e).__name__}"
        return out


def tool_call_round(question: dict, tools: list[dict]) -> dict:
    """模拟一轮“问题→选工具→计算→回传核对”的工具调用。
    question: {'text': 题面, ...工具参数}；tools: [{'name','keywords','run': callable(question)->{'output','verdict'|'verified'}}]。
    未经核对的工具输出不算闭环：只有 run 返回 verdict=='对' 才 closed_loop=True。"""
    text = str(question.get("text", ""))
    steps = [{"stage": "question", "content": text}]
    chosen = None
    for t in tools:
        if any(k in text for k in t.get("keywords", [])):
            chosen = t; break
    if chosen is None:
        steps.append({"stage": "select_tool", "content": "no tool matched"})
        steps.append({"stage": "verify", "content": "不确定"})
        return {"question": text, "tool": None, "output": None, "verdict": "不确定", "closed_loop": False, "steps": steps}
    steps.append({"stage": "select_tool", "content": chosen["name"]})
    try:
        res = chosen["run"](question)
    except Exception as e:
        steps.append({"stage": "compute", "content": f"error::{type(e).__name__}"})
        steps.append({"stage": "verify", "content": "不确定"})
        return {"question": text, "tool": chosen["name"], "output": None, "verdict": "不确定", "closed_loop": False, "steps": steps}
    output = res.get("output")
    verdict = res.get("verdict", "不确定")
    verified = res.get("verified")
    if verified is None:
        verified = verdict == "对"
    steps.append({"stage": "compute", "content": str(output)})
    steps.append({"stage": "verify", "content": verdict})
    return {"question": text, "tool": chosen["name"], "output": output, "verdict": verdict,
            "closed_loop": bool(verdict == "对" and verified), "steps": steps}


def repro_checklist() -> list[dict]:
    """论文复现清单：每条含编号、检查项、需要的证据指针、是否必需。"""
    items = [
        ("R01", "data_source", "数据集名称、版本、下载地址与校验和（SHA256）", True),
        ("R02", "data_license", "数据许可条款与使用边界（能否再分发/商用）", True),
        ("R03", "code_commit", "代码仓库地址与精确 commit / 打包含 hash", True),
        ("R04", "environment", "语言、依赖库版本、硬件与操作系统", True),
        ("R05", "random_seeds", "全部随机种子与重复次数；结果是否跨种子稳定", True),
        ("R06", "hyperparameters", "超参搜索空间、最终取值与选择依据", True),
        ("R07", "metrics_definition", "指标定义、口径、聚合方式与置信区间", True),
        ("R08", "baseline_comparison", "对照基线及同预算对比（不是只跑自己的方法）", True),
        ("R09", "ablation_or_control", "消融/负对照，用于排除混淆因素", True),
        ("R10", "compute_budget_boundary", "算力预算与不能复现的环节（如大模型训练）声明", True),
        ("R11", "artifacts_and_verification", "原始输出、日志与可机器核对的判定脚本/哈希", True),
        ("R12", "statistical_evidence", "样本量、效应量与显著性检验（区分 demo 与统计结论）", False),
    ]
    return [{"id": i, "item": name, "evidence_required": ev, "required": req} for i, name, ev, req in items]


def render_repro_template(title: str, seeds: str, env: str, metrics: str, command: str) -> str:
    """把 9.4 Lab 的复现信息填入模板骨架，生成 Markdown 复现模板（对应 R01–R12）。"""
    lines = [f"# 复现模板：{title}", "", "## 基本信息", "",
             f"- 随机种子：{seeds}", f"- 环境：{env}", f"- 指标与核对口径：{metrics}", f"- 运行命令：`{command}`", "",
             "## 清单", "", "| 编号 | 检查项 | 需要的证据指针 | 必需 | 已填 |", "|---|---|---|---|---|"]
    for it in repro_checklist():
        lines.append(f"| {it['id']} | {it['item']} | {it['evidence_required']} | {'是' if it['required'] else '否'} | 待填 |")
    lines += ["", "## 边界声明", "",
              "- CPU 环境仅完成任务：符号求核对、模板化工具调用与清单校验；未训练或下载任何大模型。",
              "- 30 道小题的通过率不代表通用数学能力，只验证本 Lab 的核对器与工具闭环可运行、可复现。",
              "- 若换用不同 sympy 版本，符号化简结果可能变化；须记录版本并重跑。", ""]
    return "\n".join(lines)

def evaluate_math(expr: str) -> str:
    """sympy 求值：方程返回解列表字符串，表达式返回化简结果字符串（供工具调用层使用）。"""
    text = str(expr).strip()
    if "=" in text:
        lhs, rhs = text.split("=", 1)
        lhs_e, rhs_e = _to_expr(lhs), _to_expr(rhs)
        free = sorted((lhs_e - rhs_e).free_symbols, key=lambda s: s.name)
        if len(free) != 1:
            raise ValueError("equation must have exactly one unknown")
        return str(sp.solve(sp.Eq(lhs_e, rhs_e), free[0]))
    return str(sp.simplify(_to_expr(text)))
