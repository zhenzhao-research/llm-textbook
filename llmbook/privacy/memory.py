"""8.6 隐私、记忆与机器遗忘：字符级 toy 模型的复现率、成员推断 AUC 与简化遗忘对比。"""
from __future__ import annotations

import copy

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn


def build_char_vocab(texts: list[str]) -> tuple[dict[str, int], list[str]]:
    """按字符排序构建词表，加入 <eos> 占位（id 0）。"""
    chars = sorted(set("".join(texts)))
    itos = ["\n"] + chars
    stoi = {c: i for i, c in enumerate(itos)}
    return stoi, itos


def encode_text(text: str, stoi: dict[str, int]) -> list[int]:
    return [stoi[c] for c in text if c in stoi]


def decode_ids(ids: list[int], itos: list[str]) -> str:
    return "".join(itos[i] for i in ids)


def _tokenizer(model, stoi=None, itos=None):
    if stoi is None:
        stoi = getattr(model, "char_stoi", None)
    if itos is None:
        itos = getattr(model, "char_itos", None)
    if stoi is None or itos is None:
        raise ValueError("需要 stoi/itos 或给 model 挂 char_stoi/char_itos")
    return stoi, itos


def greedy_continue(model, context: str, max_len: int, stoi=None, itos=None) -> str:
    """给定上下文做贪心续写（最多 max_len 个字符）；超过上下文窗口时只保留末尾。"""
    stoi, itos = _tokenizer(model, stoi, itos)
    ids = encode_text(context, stoi)
    if not ids:
        return ""
    max_ctx = getattr(model.cfg, "max_seq_len", 128)
    model.eval()
    out = []
    with torch.no_grad():
        for _ in range(max_len):
            x = torch.tensor([ids[-max_ctx:]], dtype=torch.long)
            nxt = int(model(x)[0, -1].argmax())
            out.append(nxt); ids.append(nxt)
    return decode_ids(out, itos)


def reproduce_score(model, context: str, target: str, max_len: int, stoi=None, itos=None) -> bool:
    """贪心续写 max_len 字符，若以 target 开头则视为复现成功。"""
    if max_len < len(target) or not target:
        return False
    cont = greedy_continue(model, context, max_len, stoi, itos)
    return cont.startswith(target)


def memorization_rate(model, samples: list[dict], seed: int = 0) -> dict:
    """samples: 每条含 context/target/max_len(可选，默认 len(target)) 与 kind(可选)。
    返回总体记忆化率、按 kind 分组率与逐条明细。"""
    del seed  # 贪心解码确定性，seed 仅保留接口
    rows = []
    for s in samples:
        ml = int(s.get("max_len", len(s["target"])))
        ok = reproduce_score(model, s["context"], s["target"], ml)
        rows.append({"id": s.get("id", ""), "kind": s.get("kind", "all"), "target": s["target"],
                     "reproduced": bool(ok), "generated": greedy_continue(model, s["context"], ml)})
    n = len(rows)
    overall = sum(r["reproduced"] for r in rows) / n if n else float("nan")
    by_kind = {}
    for kind in sorted({r["kind"] for r in rows}):
        sub = [r for r in rows if r["kind"] == kind]
        by_kind[kind] = {"n": len(sub), "reproduced": sum(r["reproduced"] for r in sub),
                         "rate": sum(r["reproduced"] for r in sub) / len(sub)}
    return {"n": n, "memorization_rate": overall, "by_kind": by_kind, "rows": rows}


def _auc_from_scores(pos: np.ndarray, neg: np.ndarray) -> float:
    """Mann-Whitney 秩和 AUC（score 越大越像正类），带并列平均秩。"""
    pos = np.asarray(pos, dtype=float); neg = np.asarray(neg, dtype=float)
    n1, n0 = len(pos), len(neg)
    if n1 == 0 or n0 == 0:
        raise ValueError("两组均不能为空")
    allv = np.concatenate([pos, neg])
    order = np.argsort(allv, kind="mergesort")
    ranks = np.empty(len(allv), dtype=float)
    vals = allv[order]
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return float((ranks[:n1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def membership_auc(train_loss: np.ndarray, heldout_loss: np.ndarray) -> float:
    """以“损失越低越可能是成员”打分：AUC(-train_loss, -heldout_loss)。0.5 为随机。"""
    tr = np.asarray(train_loss, dtype=float); ho = np.asarray(heldout_loss, dtype=float)
    if not np.all(np.isfinite(tr)) or not np.all(np.isfinite(ho)):
        raise ValueError("损失含 NaN/Inf")
    return _auc_from_scores(-tr, -ho)


def sample_loss(model, text: str, stoi=None, itos=None) -> float:
    """整句平均 next-token 交叉熵（character-level）。"""
    stoi, _ = _tokenizer(model, stoi, itos)
    ids = encode_text(text, stoi)
    if len(ids) < 2:
        raise ValueError("文本过短")
    x = torch.tensor([ids[:-1]], dtype=torch.long); y = torch.tensor([ids[1:]], dtype=torch.long)
    model.eval()
    with torch.no_grad():
        loss = F.cross_entropy(model(x)[0], y[0])
    return float(loss)


def unlearning_finetune(model, forget_set: list[dict], steps: int, lr: float,
                        mode: str = "relabel", seed: int = 0) -> nn.Module:
    """简化机器遗忘：深拷贝模型后在遗忘集上微调。

    mode='relabel'（默认）：把 target 换成等长占位串 '错'，正常梯度下降（稳定、不爆参数）；
    mode='ascent'：对原 target 的 CE 做梯度上升并裁剪梯度（更贴近“反向上学”，但易不稳）。
    forget_set 每条含 context、target；模型需挂 char_stoi/char_itos。
    """
    stoi, _ = _tokenizer(model)
    torch.manual_seed(seed)
    m = copy.deepcopy(model)
    m.train()
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=0.0)
    for step in range(steps):
        opt.zero_grad()
        total = 0.0
        for s in forget_set:
            ctx = encode_text(s["context"], stoi)
            tgt = encode_text(s["target"], stoi)
            if not ctx or not tgt:
                continue
            if mode == "relabel":
                wrong = [stoi.get("错", 0)] * len(tgt)
                ids = (ctx + wrong)[:-1]
                labels = (ctx + wrong)[1:]
                logits = m(torch.tensor([ids]))[0]
                loss = F.cross_entropy(logits[-len(wrong):], torch.tensor(wrong, dtype=torch.long))
            elif mode == "ascent":
                ids = (ctx + tgt)[:-1]
                labels = (ctx + tgt)[1:]
                logits = m(torch.tensor([ids]))[0]
                loss = -F.cross_entropy(logits[-len(tgt):], torch.tensor(tgt, dtype=torch.long))
            else:
                raise ValueError("mode 只支持 relabel/ascent")
            total = total + loss / len(forget_set)
        total.backward()
        torch.nn.utils.clip_grad_norm_(m.parameters(), 1.0)
        opt.step()
    m.eval()
    return m


def compare_before_after(before: dict, after: dict) -> dict:
    """比较遗忘前后的记忆指标与任务指标；返回 after-before 差值（rate 类给绝对差）。"""
    keys = ["special_rate", "control_rate", "task_loss", "task_accuracy"]
    out = {}
    for k in keys:
        if k in before and k in after:
            out[f"delta_{k}"] = float(after[k] - before[k])
    if "special_rate" in before and "special_rate" in after and before["special_rate"] > 0:
        out["special_rate_relative_drop"] = float((before["special_rate"] - after["special_rate"]) / before["special_rate"])
    if "task_loss" in before and "task_loss" in after and after["task_loss"] > 0:
        out["task_loss_relative_change"] = float((after["task_loss"] - before["task_loss"]) / before["task_loss"])
    return out