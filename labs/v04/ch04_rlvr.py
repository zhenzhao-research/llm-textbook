"""4.4 Lab B：两位数加减的 token 级 GRPO 闭环（CPU，seed=42）。

运行：python -m labs.v04.ch04_rlvr
输出：outputs/v04/ch04_rlvr.json，plots/v04_ch04_rlvr_monitor.svg
CPU 预算：≤ 10 分钟（本机实测约 20 秒）。

任务（v2.3 两位数加减，非 B0 模 4 缩微）：
- 两位数加法：a,b∈[10,49] 且 a+b≤99；两位数减法：a∈[10,59]、b∈[10,a]；
- 固定题量 900 道：800 训练 / 100 留出，固定 seed=42；
- 回答为短序列 2 个 token：十位、个位（结果 00..99，前导零补齐）；
- 验证器解析两位数答案，正确 1/错误 0；格式分单列（恒为 1），解析失败记 0；
- 基座是 42 维独热特征 + 单隐层 64 的极小策略（卷 1 mini-GPT 规模的 CPU 替身），
  不是卷 1 mini-GPT 本体；结论限定在本合成任务，不外推真实 LLM 推理能力。
"""

from __future__ import annotations

import copy
import random
import time
from pathlib import Path
from typing import Sequence

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
import torch.nn.functional as F

from llmbook.posttrain.grpo import (
    categorical_entropy,
    grpo_advantages,
    grpo_token_loss,
)
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_TRAIN = 800
N_TEST = 100
D_HIDDEN = 64
B = 16
G = 16
STEPS = 6000
LR = 0.005
CLIP_EPS = 0.2
BETA = 0.05


class TwoDigitArithmeticPolicy(nn.Module):
    """两 token 答案的极小自回归策略。

    输入：两位数 a 的十位/个位、运算符、两位数 b 的十位/个位（42 维独热拼接）；
    编码：42 → 64 → tanh；
    输出：先给十位 logits（10 类），再把采样/贪心十位以 10 维独热拼回隐状态，
    条件预测个位 logits（10 类）。两步都只从 10 个数字 token 中选，回答短序列长度恒为 2。
    """

    def __init__(self, d_hidden: int = D_HIDDEN):
        super().__init__()
        self.register_buffer("eye", torch.eye(10))
        self.enc = nn.Sequential(nn.Linear(42, d_hidden), nn.Tanh())
        self.h = nn.Linear(d_hidden + 10, d_hidden)
        self.head1 = nn.Linear(d_hidden, 10)
        self.head2 = nn.Linear(d_hidden, 10)

    def features(
        self,
        a_tens: torch.Tensor,
        a_ones: torch.Tensor,
        op: torch.Tensor,
        b_tens: torch.Tensor,
        b_ones: torch.Tensor,
    ) -> torch.Tensor:
        oh_op = torch.stack([1 - op, op], dim=-1).float()  # op=0 add, op=1 sub
        return torch.cat(
            [self.eye[a_tens], self.eye[a_ones], oh_op, self.eye[b_tens], self.eye[b_ones]],
            dim=-1,
        )

    def encode(
        self,
        a_tens: torch.Tensor,
        a_ones: torch.Tensor,
        op: torch.Tensor,
        b_tens: torch.Tensor,
        b_ones: torch.Tensor,
    ) -> torch.Tensor:
        return self.enc(self.features(a_tens, a_ones, op, b_tens, b_ones))

    def next_hidden(self, h: torch.Tensor, prev_digit: torch.Tensor) -> torch.Tensor:
        return torch.tanh(self.h(torch.cat([h, self.eye[prev_digit]], dim=-1)))

    def logits_from_hidden(self, h: torch.Tensor, prev_digit: torch.Tensor) -> torch.Tensor:
        return self.head2(self.next_hidden(h, prev_digit))


def parse_answer(answer: str | Sequence[int]) -> tuple[int | None, bool]:
    """解析两位数答案，返回 (数值或 None, 格式是否合法)。

    合法格式：恰为 2 个十进制数字 token 的序列，或恰为 2 位数字的字符串；
    结果 0..9 用前导零补齐（如 "07"）；其他长度/非数字一律解析失败。
    """
    if isinstance(answer, str):
        s = answer.strip()
        if len(s) != 2 or not s.isdigit():
            return None, False
        return int(s), True
    try:
        toks = list(answer)
    except TypeError:
        return None, False
    if len(toks) != 2:
        return None, False
    for t in toks:
        if isinstance(t, bool) or not isinstance(t, (int,)):
            return None, False
        if not (0 <= int(t) <= 9):
            return None, False
    return int(toks[0]) * 10 + int(toks[1]), True


def verify_arithmetic(answer: str | Sequence[int], gold: int) -> tuple[bool, int | None]:
    """可验证奖励：解码答案并与整数 gold 比较；解析失败返回 (False, None)。"""
    parsed, ok = parse_answer(answer)
    if not ok or parsed is None:
        return False, None
    return parsed == int(gold), parsed


def make_problem_bank(
    n_train: int = N_TRAIN,
    n_test: int = N_TEST,
    seed: int = SEED,
) -> tuple[dict[str, torch.Tensor], dict[str, torch.Tensor]]:
    """生成固定范围的两位数加减题库，返回训练/留出两套张量。"""
    rng = random.Random(seed)
    add_pool = [
        (a, b, 0)
        for a in range(10, 50)
        for b in range(10, 50)
        if a + b <= 99
    ]
    sub_pool = [
        (a, b, 1)
        for a in range(10, 60)
        for b in range(10, a + 1)
    ]
    rng.shuffle(add_pool)
    rng.shuffle(sub_pool)
    if n_train % 2 or n_test % 2:
        raise ValueError("题量需为偶数以保持加减法各半")
    half_train, half_test = n_train // 2, n_test // 2
    train = add_pool[:half_train] + sub_pool[:half_train]
    test = add_pool[half_train:half_train + half_test] + sub_pool[half_train:half_train + half_test]
    train_set = set(train)
    test_set = set(test)
    if train_set & test_set:
        raise AssertionError("训练题与留出题必须互不重叠")

    def pack(items: list[tuple[int, int, int]]) -> dict[str, torch.Tensor]:
        nums = [a + b if op == 0 else a - b for a, b, op in items]
        return {
            "a_tens": torch.tensor([a // 10 for a, _, _ in items], dtype=torch.long),
            "a_ones": torch.tensor([a % 10 for a, _, _ in items], dtype=torch.long),
            "op": torch.tensor([op for _, _, op in items], dtype=torch.long),
            "b_tens": torch.tensor([b // 10 for _, b, _ in items], dtype=torch.long),
            "b_ones": torch.tensor([b % 10 for _, b, _ in items], dtype=torch.long),
            "y_tens": torch.tensor([v // 10 for v in nums], dtype=torch.long),
            "y_ones": torch.tensor([v % 10 for v in nums], dtype=torch.long),
            "gold": torch.tensor(nums, dtype=torch.long),
        }

    return pack(train), pack(test)


def _batch(split: dict[str, torch.Tensor], idx: torch.Tensor | None = None) -> dict[str, torch.Tensor]:
    if idx is None:
        return split
    return {k: v[idx] for k, v in split.items()}


def _argmax_digits(
    model: TwoDigitArithmeticPolicy,
    split: dict[str, torch.Tensor],
) -> tuple[torch.Tensor, torch.Tensor]:
    model.eval()
    at, ao, op, bt, bo = split["a_tens"], split["a_ones"], split["op"], split["b_tens"], split["b_ones"]
    with torch.no_grad():
        h = model.encode(at, ao, op, bt, bo)
        d1 = model.head1(h).argmax(dim=-1)
        d2 = model.logits_from_hidden(h, d1).argmax(dim=-1)
    return d1, d2


def _accuracy(model: TwoDigitArithmeticPolicy, split: dict[str, torch.Tensor]) -> float:
    """张量等价的 argmax 准确率（按 2 位答案精确匹配）。"""
    d1, d2 = _argmax_digits(model, split)
    pred = d1 * 10 + d2
    return float((pred == split["gold"]).float().mean().item())


def _parser_accuracy(model: TwoDigitArithmeticPolicy, split: dict[str, torch.Tensor]) -> dict:
    """走解析器与 verify_arithmetic 的独立复核（用于核对张量口径）。"""
    d1, d2 = _argmax_digits(model, split)
    correct = 0
    parsed_ok = 0
    for a_tok, b_tok, gold in zip(d1.tolist(), d2.tolist(), split["gold"].tolist()):
        answer = f"{a_tok}{b_tok}"
        parsed, ok = parse_answer(answer)
        parsed_ok += int(ok)
        ok_correct, _ = verify_arithmetic(answer, gold)
        correct += int(ok_correct)
    n = len(split["gold"])
    return {
        "pass_rate": correct / n,
        "format_rate": parsed_ok / n,
        "parse_fail_rate": 1.0 - parsed_ok / n,
    }


def main() -> dict:
    t0 = time.perf_counter()
    torch.manual_seed(SEED)
    random.seed(SEED)
    torch.set_num_threads(1)

    train, heldout = make_problem_bank()
    policy = TwoDigitArithmeticPolicy()
    ref = copy.deepcopy(policy)
    for p in ref.parameters():
        p.requires_grad_(False)
    opt = torch.optim.Adam(policy.parameters(), lr=LR)

    init_train_acc = _accuracy(policy, train)
    init_test_acc = _accuracy(policy, heldout)

    history: dict[str, list[float]] = {
        "train_acc": [],
        "test_acc": [],
        "kl": [],
        "entropy": [],
        "length": [],
        "parse_fail": [],
    }
    last_kl = 0.0
    last_entropy = 0.0
    batch_parse_fail = 0.0

    n_train = len(train["gold"])
    for step in range(STEPS):
        policy.train()
        idx = torch.randperm(n_train)[:B]
        batch = _batch(train, idx)
        y_tens, y_ones, gold = batch["y_tens"], batch["y_ones"], batch["gold"]

        h = policy.encode(batch["a_tens"], batch["a_ones"], batch["op"], batch["b_tens"], batch["b_ones"])
        logits1 = policy.head1(h)  # [B,10]
        probs1 = torch.softmax(logits1, dim=-1)
        d1 = torch.multinomial(probs1, G, replacement=True)  # [B,G]
        h2 = policy.next_hidden(
            h[:, None, :].expand(B, G, -1),
            d1,
        )
        logits2 = policy.head2(h2)  # [B,G,10]
        probs2 = torch.softmax(logits2, dim=-1)
        d2 = torch.multinomial(probs2.reshape(-1, 10), 1).reshape(B, G)

        rewards = ((d1 == y_tens[:, None]) & (d2 == y_ones[:, None])).float().reshape(-1)
        # 固定两位向量与验证器 parse/verify 等价；这里用向量化形式加速训练
        group_ids = torch.arange(B).repeat_interleave(G)
        adv = grpo_advantages(rewards, group_ids)

        logp1 = (
            F.log_softmax(logits1, dim=-1)[:, None, :]
            .expand(B, G, 10)
            .reshape(-1, 10)
            .gather(1, d1.reshape(-1, 1))
            .squeeze(1)
        )
        logp2 = (
            F.log_softmax(logits2, dim=-1)
            .reshape(-1, 10)
            .gather(1, d2.reshape(-1, 1))
            .squeeze(1)
        )
        logp = torch.stack([logp1, logp2], dim=-1)  # [B*G, 2]
        logp_old = logp.detach()

        with torch.no_grad():
            rh = ref.encode(batch["a_tens"], batch["a_ones"], batch["op"], batch["b_tens"], batch["b_ones"])
            ref_logits1 = ref.head1(rh)
            ref_logits2 = ref.head2(
                ref.next_hidden(rh[:, None, :].expand(B, G, -1), d1)
            )
            ref_logp1 = (
                F.log_softmax(ref_logits1, dim=-1)[:, None, :]
                .expand(B, G, 10)
                .reshape(-1, 10)
                .gather(1, d1.reshape(-1, 1))
                .squeeze(1)
            )
            ref_logp2 = (
                F.log_softmax(ref_logits2, dim=-1)
                .reshape(-1, 10)
                .gather(1, d2.reshape(-1, 1))
                .squeeze(1)
            )
            logp_ref = torch.stack([ref_logp1, ref_logp2], dim=-1)

        loss = grpo_token_loss(
            logp,
            logp_old,
            logp_ref,
            adv[:, None].expand(-1, 2),
            clip_eps=CLIP_EPS,
            beta=BETA,
        )
        opt.zero_grad()
        loss.backward()
        opt.step()

        with torch.no_grad():
            last_kl = float((logp - logp_ref).mean().detach().item())
            ent1 = categorical_entropy(logits1).mean()
            ent2 = categorical_entropy(logits2.reshape(-1, 10)).mean()
            last_entropy = float(((ent1 + ent2) / 2.0).item())
            # 本任务动作空间只含 0..9 两个位置，格式恒合法；解析失败率恒为 0
            batch_parse_fail = 0.0

        if step % 100 == 0 or step == STEPS - 1:
            history["train_acc"].append(_accuracy(policy, train))
            history["test_acc"].append(_accuracy(policy, heldout))
            history["kl"].append(last_kl)
            history["entropy"].append(last_entropy)
            history["length"].append(2.0)
            history["parse_fail"].append(batch_parse_fail)

    final_train_acc = _accuracy(policy, train)
    final_test_acc = _accuracy(policy, heldout)

    # 独立复核：解析器/验证器口径与张量口径必须一致
    train_parser = _parser_accuracy(policy, train)
    test_parser = _parser_accuracy(policy, heldout)
    verifier_diff = abs(train_parser["pass_rate"] - final_train_acc) + abs(test_parser["pass_rate"] - final_test_acc)

    # 单次采样 pass@1（held-out）；走字符串解析/verify 路径
    policy.eval()
    with torch.no_grad():
        h_test = policy.encode(
            heldout["a_tens"], heldout["a_ones"], heldout["op"], heldout["b_tens"], heldout["b_ones"]
        )
        s1 = torch.multinomial(torch.softmax(policy.head1(h_test), dim=-1), 1).squeeze(1)
        s2 = torch.multinomial(
            torch.softmax(policy.logits_from_hidden(h_test, s1), dim=-1), 1
        ).squeeze(1)
    sampled_correct = 0
    sampled_format_ok = 0
    for a_tok, b_tok, gold in zip(s1.tolist(), s2.tolist(), heldout["gold"].tolist()):
        answer = f"{a_tok}{b_tok}"
        _, ok = parse_answer(answer)
        sampled_format_ok += int(ok)
        ok_correct, _ = verify_arithmetic(answer, gold)
        sampled_correct += int(ok_correct)
    sampled_pass_rate = sampled_correct / len(heldout["gold"])
    sampled_format_rate = sampled_format_ok / len(heldout["gold"])
    parse_fail_rate = max(test_parser["parse_fail_rate"], 1.0 - sampled_format_rate)

    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    x = list(range(0, STEPS, 100))
    if len(x) < len(history["test_acc"]):
        x.append(STEPS - 1)

    fig, axes = plt.subplots(1, 2, figsize=(8.4, 3.4))
    axes[0].plot(x[:len(history["train_acc"])], history["train_acc"], label="train argmax acc")
    axes[0].plot(x[:len(history["test_acc"])], history["test_acc"], label="held-out argmax acc")
    axes[0].axhline(0.01, color="gray", linestyle=":", linewidth=0.8, label="chance = 1/100")
    axes[0].set_ylim(0, max(0.5, max(history["train_acc"]) * 1.1))
    axes[0].set_xlabel("Step")
    axes[0].set_ylabel("Accuracy (2-digit exact match)")
    axes[0].set_title("Verifiable 2-digit arithmetic")
    axes[0].legend(fontsize=8)
    axes[0].grid(alpha=0.3)

    axes[1].plot(x[:len(history["kl"])], history["kl"], label="mean KL(pi||ref)")
    axes[1].plot(x[:len(history["entropy"])], history["entropy"], label="mean entropy (nats/token)")
    axes[1].set_xlabel("Step")
    axes[1].set_title("Monitoring")
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.3)
    fig.tight_layout()
    fig_path = plots_dir / "v04_ch04_rlvr_monitor.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {
            "name": "heldout_pass_rate_improves",
            "expected": "final > init",
            "actual": [final_test_acc, init_test_acc],
            "passed": final_test_acc > init_test_acc,
        },
        {
            "name": "train_pass_rate_improves",
            "expected": "final > init",
            "actual": [final_train_acc, init_train_acc],
            "passed": final_train_acc > init_train_acc,
        },
        {
            "name": "parse_fail_rate_is_zero",
            "expected": "==0",
            "actual": parse_fail_rate,
            "passed": parse_fail_rate == 0.0,
        },
        {
            "name": "format_score_is_one",
            "expected": "==1",
            "actual": 1.0 - parse_fail_rate,
            "passed": 1.0 - parse_fail_rate == 1.0 and sampled_format_rate == 1.0,
        },
        {
            "name": "length_is_two",
            "expected": "==2",
            "actual": history["length"][-1],
            "passed": history["length"][-1] == 2.0,
        },
        {
            "name": "kl_is_finite",
            "expected": "|kl|<3",
            "actual": last_kl,
            "passed": abs(last_kl) < 3.0,
        },
        {
            "name": "verifier_matches_tensor_accuracy",
            "expected": "|parser pass rate - tensor pass rate| < 1e-6",
            "actual": verifier_diff,
            "passed": verifier_diff < 1e-6,
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "4.4",
        "lab": "rlvr",
        "seed": SEED,
        "config": {
            "task": "two-digit add/sub; fixed ranges; 2-digit zero-padded answer sequence",
            "ranges": {
                "add": "a,b in [10,49], a+b<=99",
                "sub": "a in [10,59], b in [10,a], result>=0",
            },
            "train_size": len(train["gold"]),
            "heldout_size": len(heldout["gold"]),
            "B": B,
            "G": G,
            "steps": STEPS,
            "lr": LR,
            "clip_eps": CLIP_EPS,
            "beta": BETA,
            "answer_len": 2,
            "num_digit_tokens": 10,
            "policy": "one-hot 42 -> Linear 64 -> tanh; two-step digit head; d_hidden=64",
            "seed": SEED,
        },
        "metrics": {
            "pass_rate": final_test_acc,
            "pass_rate_initial": init_test_acc,
            "sampled_pass_rate": sampled_pass_rate,
            "train_pass_rate": final_train_acc,
            "train_pass_rate_initial": init_train_acc,
            "kl": last_kl,
            "entropy": last_entropy,
            "length_mean": 2.0,
            "parse_fail_rate": parse_fail_rate,
            "format_score_mean": 1.0 - parse_fail_rate,
            "G": G,
            "beta": BETA,
            "history": history,
            "parser_check": {
                "train": train_parser,
                "heldout": test_parser,
                "verifier_diff": verifier_diff,
                "sampled_format_rate": sampled_format_rate,
            },
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v04/ch04_rlvr.json", result)
    print(
        f"[4.4-B] wrote outputs/v04/ch04_rlvr.json in {runtime:.3f}s; "
        f"all_passed={all(a['passed'] for a in assertions)}; "
        f"heldout {init_test_acc:.3f}->{final_test_acc:.3f}; "
        f"train {init_train_acc:.3f}->{final_train_acc:.3f}"
    )
    return result


if __name__ == "__main__":
    main()