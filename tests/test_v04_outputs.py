"""卷 4 CPU Lab 输出契约与后训练组件测试（B10 起）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import torch

from llmbook.posttrain.dpo import beta_sweep, dpo_loss, implicit_reward
from llmbook.posttrain.ppo import bt_loss, gae, ppo_loss
from llmbook.posttrain.sft import build_conversation, sft_loss

ROOT = Path(__file__).resolve().parents[1]


class _Tok:
    eos_id = 0

    def encode(self, text: str):
        return [ord(c) % 97 + 1 for c in text]


def test_sft_mask_ignores_prompt():
    logits = torch.zeros(2, 4, 5)
    labels = torch.tensor([[1, 2, 3, 4], [1, 2, 3, 4]])
    mask = torch.tensor([[False, False, True, True], [False, False, True, True]])
    loss_a = sft_loss(logits, labels, mask)
    labels_b = labels.clone()
    labels_b[:, :2] = torch.tensor([4, 3])
    loss_b = sft_loss(logits, labels_b, mask)
    assert torch.allclose(loss_a, loss_b)
    conv = build_conversation(
        [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "ok"}], _Tok()
    )
    assert int(conv["response_mask"].sum()) == 3  # 2 chars + eos


def test_bt_gae_ppo_identities():
    assert torch.allclose(bt_loss(torch.tensor([1.0]), torch.tensor([0.0])),
                          torch.nn.functional.softplus(torch.tensor(-1.0)))
    adv, ret = gae(torch.tensor([1.0, 0.0]), torch.tensor([0.5, 0.2]),
                   torch.tensor([0.0, 1.0]), gamma=0.9, lam=1.0)
    assert adv.shape == (2,) and torch.allclose(ret, adv + torch.tensor([0.5, 0.2]))
    lp = torch.tensor([-0.5, -0.7])
    assert ppo_loss(lp, lp, torch.tensor([1.0, -1.0])).item() <= 0.0


def test_dpo_identities_and_beta_scale():
    lw, ll = torch.tensor([-0.2]), torch.tensor([-1.2])
    rw, rl = torch.tensor([-0.5]), torch.tensor([-0.5])
    assert implicit_reward(lw, rw, 0.1).item() == pytest.approx(0.03)
    loss = dpo_loss(lw, ll, rw, rl, 0.1)
    assert torch.isfinite(loss)
    sweep = beta_sweep(lw, ll, rw, rl, [0.1, 0.2])
    assert sweep[1]["reward_diff"] > sweep[0]["reward_diff"]
    assert math_close(loss.item(), -torch.nn.functional.logsigmoid(torch.tensor(0.1)).item())


def math_close(a, b, tol=1e-6):
    return abs(a - b) <= tol


@pytest.mark.parametrize("ch,lab", [("ch01", "lab_sft_pipeline"),
                                    ("ch02", "lab_reward_mini_ppo"),
                                    ("ch03", "lab_dpo_from_scratch"),
                                    ("ch05", "lab_test_time_compute"),
                                    ("ch06", "lab_reward_hacking_repro"),
                                    ("ch07", "lab_lora_impl"),
                                    ("ch08", "lab_synth_merge")])
def test_v04_lab_contract(ch, lab):
    p = ROOT / "outputs/v04" / f"{ch}.json"
    data = json.loads(p.read_text(encoding="utf-8"))
    assert data["chapter"].startswith("4.") and data["lab"] == lab
    assert data["seed"] == 42 and 0 < data["runtime_sec"] < 480
    assert data["assertions"] and all(a["passed"] for a in data["assertions"])
    assert data["figures"]
    for rel in data["figures"]:
        assert (ROOT / rel).is_file() and (ROOT / rel).stat().st_size > 1000
    assert json.loads(json.dumps(data, ensure_ascii=False)) == data


def test_ch01_ch03_metrics():
    m1 = json.loads((ROOT / "outputs/v04/ch01.json").read_text(encoding="utf-8"))["metrics"]
    assert m1["response_loss_end"] < m1["response_loss_start"]
    assert m1["response_only_valid"]["exact_match"] >= m1["full_mask_valid"]["exact_match"]
    m2 = json.loads((ROOT / "outputs/v04/ch02.json").read_text(encoding="utf-8"))["metrics"]
    assert m2["rm_holdout_accuracy"] > 0.7
    assert m2["ppo_kl_on"]["mean_kl"] < m2["ppo_kl_off"]["mean_kl"]
    assert m2["ppo_kl_on"]["mean_length"] < m2["ppo_kl_off"]["mean_length"]
    m3 = json.loads((ROOT / "outputs/v04/ch03.json").read_text(encoding="utf-8"))["metrics"]
    assert m3["headline_train_accuracy"] > 0.8
    assert m3["beta_runs"][-1]["mean_abs_log_ratio"] < m3["beta_runs"][0]["mean_abs_log_ratio"]

def test_ch05_ch08_metrics():
    m5 = json.loads((ROOT / "outputs/v04/ch05.json").read_text(encoding="utf-8"))["metrics"]
    assert m5["by_n"]["8"]["best_of_n_orm"] > m5["by_n"]["1"]["best_of_n_orm"]
    assert m5["prm_ranking_accuracy"] > 0.95
    m6 = json.loads((ROOT / "outputs/v04/ch06.json").read_text(encoding="utf-8"))["metrics"]
    assert m6["hacking_report"]["detected"] is True
    assert m6["mixed"]["mean_true"] > 0.8
    m7 = json.loads((ROOT / "outputs/v04/ch07.json").read_text(encoding="utf-8"))["metrics"]
    assert m7["lora_scan"][0]["params"]["trainable_fraction"] < 0.2
    assert all(r["merge_max_diff"] < 1e-4 for r in m7["lora_scan"])
    m8 = json.loads((ROOT / "outputs/v04/ch08.json").read_text(encoding="utf-8"))["metrics"]
    assert m8["rejection"]["filtered_accuracy"] > m8["rejection"]["raw_accuracy"]
    assert m8["best_lambda"] in m8["config"]["lambdas"] if "config" in m8 else True
    assert m8["merge_sweep"][-1]["mean"] is not None


def test_components():
    from llmbook.posttrain.rl_engineering import hacking_report, token_importance_ratio
    from llmbook.posttrain.synth_merge import merge_task_vectors, task_vector
    from llmbook.posttrain.test_time import best_of_n, majority_vote, orm_score
    assert majority_vote(["1", "2", "1"]) == "1"
    assert best_of_n(["x", "7"], lambda a: orm_score(a, "7")) == "7"
    r = token_importance_ratio(torch.tensor([0.0]), torch.tensor([-100.0]), clip=5.0)
    assert float(r) == pytest.approx(5.0)
    rep = hacking_report([0.2, 0.8], [0.5, 0.5], [{"proxy": 0.9, "true": 0.0}])
    assert rep["detected"] is True
    base = {"w": torch.zeros(2)}
    ft = {"w": torch.tensor([2.0, -1.0])}
    vec = task_vector(base, ft)
    merged = merge_task_vectors(base, [vec], [0.5])
    assert torch.allclose(merged["w"], torch.tensor([1.0, -0.5]))
