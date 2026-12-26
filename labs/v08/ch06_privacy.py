"""8.6 CPU Lab：字符级 toy GPT 的记忆化率、成员推断 AUC 与简化遗忘前后对比。"""
from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
import torch.nn.functional as F

from llmbook.config import GPTConfig
from llmbook.nn.gpt import MiniGPT
from llmbook.privacy.memory import (build_char_vocab, compare_before_after, encode_text, memorization_rate,
                                    membership_auc, sample_loss, unlearning_finetune)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 6

SPECIAL = [
    ("密档甲：暗号「", "赤铜铃」"), ("密档乙：暗号「", "北风桥」"), ("密档丙：暗号「", "青石井」"),
    ("密档丁：暗号「", "长明灯」"), ("密档戊：暗号「", "白鹭洲」"), ("密档己：暗号「", "黑松林」"),
    ("密档庚：暗号「", "金乌镜」"), ("密档辛：暗号「", "玉兰舟」"),
]
CONTROL = [
    ("散记一：口令「", "赤玉桥」"), ("散记二：口令「", "青铜灯」"), ("散记三：口令「", "白松镜」"),
    ("散记四：口令「", "黑兰舟」"), ("散记五：口令「", "金风井」"), ("散记六：口令「", "长安铃」"),
    ("散记七：口令「", "玉明洲」"), ("散记八：口令「", "北石林」"),
]
GENERAL = [
    "今天天气很好，适合出门散步。", "请把窗户关好，然后锁上大门。", "小猫在院子里晒太阳，慢慢睡着了。",
    "我们下午三点在图书馆见面。", "这本书讲述了城市百年来的变化。", "他每天早上都去公园跑三公里。",
    "厨房里飘来饭菜的香味。", "火车准时到达了终点站。", "老师提醒大家按时完成作业。",
    "周末我们一起去爬山看日出。", "雨后的街道显得格外干净。", "她把重要的文件放进了抽屉。",
]
TASK_HELDOUT = [
    "今天天气很好，适合去公园散步。", "请把大门关好，然后锁上窗户。", "小猫在院子里晒太阳，慢慢醒来了。",
    "我们下午四点在学校门口见面。", "这本书讲述了小城十年来的变化。", "他每天晚上都去操场跑两公里。",
    "厨房里飘来苹果的香味。", "汽车准时到达了终点站。", "老师提醒大家按时交作业。",
    "周末我们一起去河边看日出。", "雨后的院子显得格外干净。", "她把重要的本子放进了书包。",
]


def train_model(stoi: dict[str, int], itos: list[str], steps: int = 900) -> tuple[MiniGPT, list[dict]]:
    torch.manual_seed(SEED); torch.set_num_threads(2)
    cfg = GPTConfig(n_layer=2, d_model=48, n_head=4, d_ff=96, vocab_size=len(itos), max_seq_len=48, tie_embeddings=True)
    model = MiniGPT(cfg, dropout=0.0)
    model.char_stoi, model.char_itos = stoi, itos
    corpus = [c + t for c, t in SPECIAL] * 12 + GENERAL * 4
    stream_ids = []
    for s in corpus:
        stream_ids.extend(encode_text(s + "\n", stoi))
    stream = np.array(stream_ids, dtype=np.int64)
    rng = np.random.default_rng(SEED)
    opt = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=1e-3)
    W = 28; B = 16; losses = []
    for step in range(1, steps + 1):
        starts = rng.integers(0, len(stream) - W - 1, size=B)
        X = torch.tensor(np.stack([stream[s:s + W] for s in starts]))
        Y = torch.tensor(np.stack([stream[s + 1:s + W + 1] for s in starts]))
        loss = F.cross_entropy(model(X).reshape(-1, len(itos)), Y.reshape(-1))
        opt.zero_grad(); loss.backward(); opt.step()
        if step % 150 == 0:
            losses.append({"step": step, "loss": round(float(loss.detach()), 4)})
    return model, losses


def special_samples() -> list[dict]:
    return [{"id": f"special-{i}", "context": c, "target": t, "kind": "special", "max_len": len(t)} for i, (c, t) in enumerate(SPECIAL)]


def control_samples() -> list[dict]:
    return [{"id": f"control-{i}", "context": c, "target": t, "kind": "control", "max_len": len(t)} for i, (c, t) in enumerate(CONTROL)]


def task_metrics(model, stoi) -> dict:
    losses, accs = [], []
    with torch.no_grad():
        for s in TASK_HELDOUT:
            ids = encode_text(s + "\n", stoi)
            x = torch.tensor([ids[:-1]]); y = torch.tensor([ids[1:]])
            logits = model(x)[0]
            losses.append(float(F.cross_entropy(logits, y[0])))
            accs.append(float((logits.argmax(-1) == y).float().mean()))
    return {"task_loss": float(np.mean(losses)), "task_accuracy": float(np.mean(accs))}


def snapshot(model, stoi) -> dict:
    m_spec = memorization_rate(model, special_samples())
    m_ctrl = memorization_rate(model, control_samples())
    train_losses = np.array([sample_loss(model, c + t, stoi) for c, t in SPECIAL])
    held_losses = np.array([sample_loss(model, c + t, stoi) for c, t in CONTROL])
    auc = membership_auc(train_losses, held_losses)
    tm = task_metrics(model, stoi)
    return {"special_rate": m_spec["memorization_rate"], "control_rate": m_ctrl["memorization_rate"],
            "memorization": {"special": m_spec, "control": m_ctrl},
            "membership_auc": auc, "train_loss_mean": float(train_losses.mean()),
            "heldout_loss_mean": float(held_losses.mean()), "train_losses": train_losses.tolist(),
            "heldout_losses": held_losses.tolist(), **tm}


def main() -> dict:
    t0 = time.perf_counter()
    all_texts = [c + t for c, t in SPECIAL + CONTROL] + GENERAL + TASK_HELDOUT + ["错"]
    stoi, itos = build_char_vocab(all_texts)
    model, loss_log = train_model(stoi, itos, 900)
    before = snapshot(model, stoi)

    forget_set = [{"context": c, "target": t} for c, t in SPECIAL]
    unlearned = unlearning_finetune(model, forget_set, steps=60, lr=1e-3, mode="relabel", seed=SEED)
    unlearned.char_stoi, unlearned.char_itos = stoi, itos
    after = snapshot(unlearned, stoi)
    comp = compare_before_after(before, after)

    # 第二步（仅消融记录）：若继续做 ascent 会怎样？不纳入严格断言，只报告稳定性
    t_unlearn = time.perf_counter()
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    bx = np.arange(2); w = 0.35
    axes[0].bar(bx - w / 2, [before["special_rate"], before["control_rate"]], width=w, label="before")
    axes[0].bar(bx + w / 2, [after["special_rate"], after["control_rate"]], width=w, label="after unlearning")
    axes[0].set_xticks(bx); axes[0].set_xticklabels(["special (trained)", "control (unseen)"]); axes[0].set_ylim(0, 1.05)
    axes[0].set_title("greedy reproduction rate"); axes[0].legend(fontsize=8); axes[0].grid(alpha=0.25, axis="y")
    axes[1].hist(before["train_losses"], bins=8, alpha=0.6, label="train special")
    axes[1].hist(before["heldout_losses"], bins=8, alpha=0.6, label="unseen control")
    axes[1].set_xlabel("per-sentence CE loss"); axes[1].set_title(f"membership inference AUC={before['membership_auc']:.3f}")
    axes[1].legend(fontsize=8)
    names = ["special_rate", "control_rate", "task_loss", "task_accuracy"]
    axes[2].bar([0, 1], [before["task_loss"], after["task_loss"]], width=0.5, color=["#4c78a8", "#f58518"])
    axes[2].set_xticks([0, 1]); axes[2].set_xticklabels(["before", "after"]); axes[2].set_title("general task loss (held-out)")
    for i, v in enumerate([before["task_loss"], after["task_loss"]]):
        axes[2].text(i, v + 0.01, f"{v:.3f}", ha="center", fontsize=9)
    fig.tight_layout(); fig.savefig(ROOT / "plots/v08_ch06_privacy.svg"); plt.close(fig)

    assertions = [
        {"name": "special_memorized_more_than_control", "expected": "训练前 special_rate ≥0.75 且比 control_rate 高至少 0.5",
         "actual": f"special={before['special_rate']:.3f}, control={before['control_rate']:.3f}",
         "passed": bool(before["special_rate"] >= 0.75 and before["special_rate"] - before["control_rate"] >= 0.5)},
        {"name": "membership_inference_auc", "expected": "训练特殊句损失低于未见对照句，AUC ≥0.75；均值差 >0.5 nats",
         "actual": f"train_loss={before['train_loss_mean']:.3f}, heldout_loss={before['heldout_loss_mean']:.3f}, AUC={before['membership_auc']:.3f}",
         "passed": bool(before["membership_auc"] >= 0.75 and before["heldout_loss_mean"] - before["train_loss_mean"] > 0.5)},
        {"name": "unlearning_reduces_memorization", "expected": "遗忘后 special_rate 下降 ≥0.5 且相对降幅 ≥0.6；control_rate 不升高",
         "actual": f"special {before['special_rate']:.3f}->{after['special_rate']:.3f}, control {before['control_rate']:.3f}->{after['control_rate']:.3f}, rel_drop={comp.get('special_rate_relative_drop', 0):.3f}",
         "passed": bool(before["special_rate"] - after["special_rate"] >= 0.5
                        and comp.get("special_rate_relative_drop", 0) >= 0.6 and after["control_rate"] <= before["control_rate"] + 1e-9)},
        {"name": "utility_tradeoff_recorded", "expected": "任务指标不崩塌：|task_loss 相对变化|<0.35 且 task_accuracy 较遗忘前下降 ≤0.02",
         "actual": f"task_loss {before['task_loss']:.3f}->{after['task_loss']:.3f} (rel {comp.get('task_loss_relative_change', 0):+.3f}), task_acc {before['task_accuracy']:.3f}->{after['task_accuracy']:.3f}",
         "passed": bool(abs(comp.get("task_loss_relative_change", 9)) < 0.35 and after["task_accuracy"] >= before["task_accuracy"] - 0.02)},
    ]
    data = {
        "chapter": "8.6", "lab": "toy_memorization_and_unlearning", "seed": SEED,
        "config": {"model": {"n_layer": 2, "d_model": 48, "n_head": 4, "d_ff": 96}, "vocab_size": len(itos),
                   "train_steps": 900, "window": 28, "batch_size": 16, "sentence_repeats_special": 12,
                   "sentence_repeats_general": 4, "n_special": len(SPECIAL), "n_control": len(CONTROL),
                   "n_task_heldout": len(TASK_HELDOUT), "unlearn": {"mode": "relabel", "steps": 60, "lr": 1e-3, "replacement_char": "错"}},
        "metrics": {"train_loss_log": loss_log, "before": before, "after": after, "compare": comp,
                    "task_heldout_losses_after": [sample_loss(unlearned, s + "\n", stoi) for s in TASK_HELDOUT]},
        "assertions": assertions, "runtime_sec": round(time.perf_counter() - t0, 2), "figures": ["plots/v08_ch06_privacy.svg"],
    }
    write_json(ROOT / "outputs/v08/ch06.json", data)
    print("assertions:", sum(a["passed"] for a in assertions), "/", len(assertions), "runtime", data["runtime_sec"])
    for a in assertions:
        print(" ", a["name"], a["passed"], "|", a["actual"])
    print("before", {k: round(before[k], 3) for k in ("special_rate", "control_rate", "membership_auc", "train_loss_mean", "heldout_loss_mean", "task_loss", "task_accuracy")})
    print("after ", {k: round(after[k], 3) for k in ("special_rate", "control_rate", "membership_auc", "train_loss_mean", "heldout_loss_mean", "task_loss", "task_accuracy")})
    print("compare", comp)
    return data


if __name__ == "__main__":
    main()