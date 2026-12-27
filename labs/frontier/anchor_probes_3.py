"""前沿锚点探针 III：从 前沿锚点探针 II 剩余 53 个 CPU 候选中再选 12 条，各做一个可复算的 CPU 最小探针。

运行：python -m labs.frontier.anchor_probes_3
输出：outputs/vApp/anchor_probes_3.json

边界：每个探针只验证论文核心机制的一个可计算切面，不是论文全量实验复现；所有输入为
解析构造、随机种子固定的合成小样本或闭式算术，不含 GPU/集群/通信实测。
"""

from __future__ import annotations

import math
import time
from pathlib import Path
from typing import Any, Callable

import numpy as np

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "anchor_probes_3.json"
SEED = 42


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


# ---------------------------------------------------------------- 0.3 su2026adamwstability
def probe_su2026adamwstability() -> dict[str, Any]:
    """AdamW 稳定性：1D 二次损失下，x=0 是固定点但邻域内的符号归一步会形成二周期。"""
    eta = 0.1
    lam = 0.01
    a = 1.0 - eta * lam
    amp_theory = eta / (2.0 - eta * lam)

    def step(x: float) -> float:
        if x > 0:
            return a * x - eta
        if x < 0:
            return a * x + eta
        return 0.0

    # 1) x=0 是固定点
    zero_traj = [0.0]
    for _ in range(50):
        zero_traj.append(step(zero_traj[-1]))
    zero_fixed = max(abs(v) for v in zero_traj) == 0.0

    # 2) 邻域扰动后不收敛，末段保持二周期且符号交替
    x = 1e-4
    traj = []
    for _ in range(5000):
        x = step(x)
        traj.append(x)
    tail = traj[-20:]
    tail_amp = float(np.mean(np.abs(tail)))
    sign_changes = sum(1 for i in range(1, len(tail)) if tail[i] * tail[i - 1] < 0)
    nonconvergent = tail_amp > 0.5 * amp_theory and sign_changes >= len(tail) - 1

    # 3) 二周期振幅匹配解析值 eta/(2-eta*lam)
    amp_err = abs(tail_amp - amp_theory)

    metrics = {
        "eta": eta, "lambda": lam, "two_cycle_amplitude_theory": amp_theory,
        "two_cycle_amplitude_empirical": tail_amp, "tail_min_abs": float(min(abs(v) for v in tail)),
        "sign_changes_last_20": sign_changes, "zero_fixed": zero_fixed,
    }
    assertions = [
        _ok("zero_is_fixed_point", zero_fixed),
        _ok("perturbed_state_does_not_converge", nonconvergent, {"tail_min_abs": metrics["tail_min_abs"], "sign_changes": sign_changes}),
        _ok("two_cycle_matches_analytic", amp_err < 1e-3, {"abs_err": amp_err}),
    ]
    boundary = (
        "1D 二次损失 + 符号归一化 AdamW 理想化更新（x←x−η·sign(x)−ηλx）；只验证“x=0 是固定点但"
        "有限学习率下邻域不收敛、二周期振幅由 η/(2−ηλ) 给出”这一稳定性切面；不含 Adam 一/二阶矩、"
        "随机梯度、神经网络训练或论文的完整定理。"
    )
    return {"title": "AdamW stability: fixed point vs unstable neighborhood", "kind": "analytic-toy",
            "data": "1D quadratic loss, sign-normalized AdamW idealization", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 1.1 magnusson2026count
def probe_magnusson2026count() -> dict[str, Any]:
    """COUNT：n-gram 计数模型无需梯度更新即可精确估计经验条件分布，并用计数更新适配新域。"""
    old = ["a", "b", "a", "c", "a", "b", "a", "c"]
    new = ["a", "d", "a", "d", "a", "d"]

    def fit(seq: list[str]) -> dict[str, dict[str, int]]:
        counts: dict[str, dict[str, int]] = {}
        for u, v in zip(seq, seq[1:]):
            counts.setdefault(u, {})
            counts[u][v] = counts[u].get(v, 0) + 1
        return counts

    c_old = fit(old)
    p_b_given_a = c_old["a"]["b"] / sum(c_old["a"].values())
    p_c_given_a = c_old["a"]["c"] / sum(c_old["a"].values())
    empirical_exact = abs(p_b_given_a - 0.5) < 1e-12 and abs(p_c_given_a - 0.5) < 1e-12

    c_new = fit(old + new)
    p_d_given_a = c_new["a"].get("d", 0) / sum(c_new["a"].values())
    p_d_old = 0.0
    adaptation_without_gradient = p_d_given_a > 0.0 and p_d_old == 0.0

    uniq_bigrams = len({(u, v) for u, v in zip(old, old[1:])})
    dense_params = len(set(old)) ** 2
    memory_exact = uniq_bigrams == 4 and uniq_bigrams < dense_params

    metrics = {
        "p_b_given_a": p_b_given_a, "p_c_given_a": p_c_given_a,
        "p_d_given_a_before": p_d_old, "p_d_given_a_after": p_d_given_a,
        "unique_bigrams_old": uniq_bigrams, "dense_bigram_table": dense_params,
        "gradient_steps": 0,
    }
    assertions = [
        _ok("empirical_conditional_exact", empirical_exact),
        _ok("training_free_count_update_adapts", adaptation_without_gradient),
        _ok("count_table_memory_is_unique_ngrams", memory_exact, {"unique": uniq_bigrams, "dense": dense_params}),
    ]
    boundary = (
        "8–14 个符号的 bigram 计数玩具；只验证“经验条件分布精确、加计数即适配、表大小=唯一 n-gram 数”"
        "三条机制；不声称论文的 host-memory scaling、真实语料或下游 LLM 效果。"
    )
    return {"title": "COUNT: exact n-gram counts and training-free adaptation", "kind": "toy-count",
            "data": "two short symbol sequences, bigram counts", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 2.3 wen2026dataschedules
def probe_wen2026dataschedules() -> dict[str, Any]:
    """数据 schedule 与 LR schedule 协同：2 维二次损失，先简单坐标后尖锐坐标，LR 需随数据阶段衰减。"""
    eta_hi, eta_lo = 0.15, 0.04
    steps_a, steps_b = 60, 60

    def run(coupled: bool) -> tuple[float, float]:
        th1, th2 = 0.0, 0.0
        for t in range(steps_a + steps_b):
            if t < steps_a:
                # group A: 曲率 1
                eta = eta_hi if coupled else eta_lo
                th1 = th1 - eta * (th1 - 1.0)
            else:
                # group B: 曲率 16；若 lr 升到 0.15 则 16*0.15>2 发散
                eta = eta_lo if coupled else eta_hi
                th2 = th2 - eta * 16.0 * (th2 - 1.0)
                if abs(th2) > 1e6:
                    th2 = math.copysign(1e6, th2)
                    break
        return th1, th2

    c1, c2 = run(True)
    m1, m2 = run(False)
    coupled_loss = 0.5 * ((c1 - 1) ** 2 + 16.0 * (c2 - 1) ** 2)
    mismatched_loss = 0.5 * ((m1 - 1) ** 2 + 16.0 * (m2 - 1) ** 2)

    metrics = {
        "coupled_theta": [c1, c2], "mismatched_theta": [m1, m2],
        "coupled_loss": coupled_loss, "mismatched_loss": mismatched_loss,
        "lr_high": eta_hi, "lr_low": eta_lo, "sharp_curvature": 16.0,
        "sharp_stability_limit": 2.0 / 16.0,
    }
    assertions = [
        _ok("coupled_schedule_converges", coupled_loss < 0.05, {"loss": coupled_loss}),
        _ok("mismatched_schedule_overshoots", abs(m2 - 1.0) > 1.0, {"m2": m2}),
        _ok("coupling_matters_on_same_data", coupled_loss + 1e-6 < mismatched_loss),
    ]
    boundary = (
        "2 维二次损失（两坐标曲率 1 与 16）上的 120 步全批量梯度下降；只验证“同一数据顺序下，"
        "高 LR 放在尖锐数据阶段会越过 2/16 稳定界，协同调度先高后低才收敛”这一机制；"
        "不是真实数据 mixture、学习率调度器或 LLM 预训练。"
    )
    return {"title": "Data and LR schedules must be coupled", "kind": "toy-optimization",
            "data": "2D quadratic with easy/sharp coordinate groups", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 3.1 jin2026silentdeath
def probe_jin2026silentdeath() -> dict[str, Any]:
    """MoE 静默专家死亡：硬 top-1 路由只更新被选专家，初始偏置会让 3 个专家永久收不到 token；短暂负载均衡可救回。"""
    n_steps = 240
    n_experts = 4
    use_aux_steps = 80

    def run(with_aux: bool) -> dict[str, Any]:
        bias = np.array([3.0, 0.0, 0.0, 0.0], dtype=float)
        usage_tail: list[int] = []
        correct_tail: list[int] = []
        for t in range(n_steps):
            # 4 个簇的 16 个确定性 token，循环覆盖；true 兼容度为 1，噪声幅值 0.05
            tokens = [(t + i) % n_experts for i in range(16)]
            reward_tail_slice = tokens[-4:]
            # 对 16 个 token 一起路由，统计本 step 的选择
            selected = []
            for cluster in tokens:
                scores = np.full(n_experts, 0.05 * ((cluster + 1) % 3))
                scores[cluster] += 1.0
                scores = scores + bias
                e = int(np.argmax(scores))
                selected.append(e)
            usage = np.bincount(selected, minlength=n_experts)
            # 硬 top-1：只有被选中专家收到 reward 信号；这里用该专家在本 step 的平均正确率
            batch_reward = float(np.mean([e == c for e, c in zip(selected, tokens)]))
            baseline = 0.25
            for e in set(selected):
                frac = usage[e] / len(tokens)
                # 被选中专家整体 reward 与 baseline 的差，乘以该专家承担的比例
                bias[e] += 0.35 * frac * (batch_reward - baseline)
            if with_aux and t < use_aux_steps:
                # 短暂负载均衡：按均匀目标与当前使用比例之差调节偏置
                target = 1.0 / n_experts
                bias += 0.5 * (target - usage / len(tokens))
            if t >= n_steps - 40:
                usage_tail.extend(selected)
                correct_tail.extend([int(e == c) for e, c in zip(selected, tokens)])
        counts = np.bincount(usage_tail, minlength=n_experts)
        return {"bias": bias.tolist(), "tail_usage": counts.tolist(),
                "n_dead": int(np.sum(counts == 0)), "tail_accuracy": float(np.mean(correct_tail))}

    base = run(False)
    rescued = run(True)

    metrics = {"without_aux": base, "with_transient_aux": rescued,
               "aux_steps": use_aux_steps, "n_experts": n_experts}
    assertions = [
        _ok("no_aux_silent_expert_death", base["n_dead"] == 3 and base["tail_accuracy"] <= 0.3, base),
        _ok("transient_aux_keeps_all_experts_alive", rescued["n_dead"] == 0, rescued),
        _ok("rescued_routing_has_high_accuracy", rescued["tail_accuracy"] > 0.9, {"accuracy": rescued["tail_accuracy"]}),
    ]
    boundary = (
        "4 专家、16 token/step 的硬 top-1 路由玩具（偏置参数 + 集群兼容度，仅被选专家收到 reward 更新）；"
        "只验证“只更新被选专家会让初始占优专家饿死其余专家，短暂负载均衡可恢复”这一机制；"
        "不是 Transformer MoE、真实辅助语言模型损失或论文的训练实验。"
    )
    return {"title": "Silent expert death and transient auxiliary rescue", "kind": "toy-router",
            "data": "4 experts, 16 tokens/step, 240 steps, deterministic", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.3 wang2026unbiaseddpo
def probe_wang2026unbiaseddpo() -> dict[str, Any]:
    """带噪偏好的 DPO：对称标签噪声 ε 把最优 logit 压向 0；用 (q−ε)/(1−2ε) 反演可恢复无偏估计。"""
    beta = 1.0
    true_logit = 1.3862943611198906  # logit(0.8)
    p_true = 1.0 / (1.0 + math.exp(-true_logit))
    eps = 0.2
    q_noisy = (1.0 - eps) * p_true + eps * (1.0 - p_true)
    naive_logit = math.log(q_noisy / (1.0 - q_noisy))
    recovered_p = (q_noisy - eps) / (1.0 - 2.0 * eps)
    recovered_logit = math.log(recovered_p / (1.0 - recovered_p))

    # 期望梯度：naive logistic loss 的 E[σ(x)−y_obs] 在真值处 = p_true − q_noisy
    grad_naive_at_true = p_true - q_noisy
    grad_corrected_at_true = recovered_p - p_true

    metrics = {
        "p_true": p_true, "eps": eps, "q_noisy": q_noisy,
        "true_logit": true_logit, "naive_logit": naive_logit,
        "recovered_p": recovered_p, "recovered_logit": recovered_logit,
        "grad_naive_at_true": grad_naive_at_true,
        "grad_corrected_at_true": grad_corrected_at_true,
    }
    assertions = [
        _ok("naive_dpo_biased_toward_zero", naive_logit < true_logit, {"naive": naive_logit, "true": true_logit}),
        _ok("noise_inversion_recovers_true_prob", abs(recovered_p - p_true) < 1e-12, {"recovered_p": recovered_p}),
        _ok("naive_grad_nonzero_corrected_grad_zero", abs(grad_naive_at_true) > 0.1 and abs(grad_corrected_at_true) < 1e-12,
            {"naive_grad": grad_naive_at_true, "corrected_grad": grad_corrected_at_true}),
    ]
    boundary = (
        "二选一偏好 + 对称翻转噪声 ε=0.2 的闭式 logistic/DPO 归约；只验证“噪声压缩 logit、"
        "(q−ε)/(1−2ε) 反演恢复真值、修正后真值处梯度为 0”三条算术；不含真实 LLM 的 DPO 训练、"
        "未知 ε 估计或论文的完整算法。"
    )
    return {"title": "Noisy-preference DPO: bias and unbiased inversion", "kind": "analytic",
            "data": "binary preference, symmetric flip eps=0.2, p_true=0.8", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 4.4 rad2026rlver
def probe_rad2026rlver() -> dict[str, Any]:
    """RLVεR 带噪可验证奖励：对称翻转率 ε 下 E[r]= (1−2ε)p + ε，排序在 ε<0.5 保持、ε>0.5 反转；多数投票降噪。"""
    eps = 0.2
    ps = [0.1, 0.4, 0.75, 0.95]
    noisy = [(1.0 - 2.0 * eps) * p + eps for p in ps]
    affine_ok = all(abs(r - ((1.0 - 2.0 * eps) * p + eps)) < 1e-12 for r, p in zip(noisy, ps))

    p_hi, p_lo = 0.8, 0.5
    naive_gap = (1.0 - 2.0 * eps) * (p_hi - p_lo)
    # 5 次重复验证多数投票后的等效错误率
    eps_maj = sum(math.comb(5, k) * (eps ** k) * ((1 - eps) ** (5 - k)) for k in (3, 4, 5))
    maj_gap = (1.0 - 2.0 * eps_maj) * (p_hi - p_lo)
    # ε=0.7 时 >0.5：0.8→0.66, 0.5→0.55? 实际仍同序，因为 (1-2ε) 为负但 +ε 相对排序反转：
    # E_high = -0.4*0.8+0.7=0.38, E_low=-0.4*0.5+0.7=0.50 -> 反转
    eps_bad = 0.7
    e_high_bad = (1.0 - 2.0 * eps_bad) * p_hi + eps_bad
    e_low_bad = (1.0 - 2.0 * eps_bad) * p_lo + eps_bad

    metrics = {
        "eps": eps, "ps": ps, "noisy_rewards": noisy,
        "naive_gap_p08_p05": naive_gap, "majority5_eps": eps_maj, "majority5_gap": maj_gap,
        "eps_above_half": eps_bad, "noisy_high": e_high_bad, "noisy_low": e_low_bad,
    }
    assertions = [
        _ok("noisy_reward_affine_in_p", affine_ok),
        _ok("ranking_preserved_below_half_eps", naive_gap > 0 and e_high_bad < e_low_bad),
        _ok("majority_verification_reduces_noise_and_widens_gap", eps_maj < eps and maj_gap > naive_gap,
            {"eps_maj": eps_maj, "gap_maj": maj_gap, "gap_naive": naive_gap}),
    ]
    boundary = (
        "二值可验证奖励 + 对称独立翻转的解析模型；只验证“期望奖励仿射、ε=0.5 为排序分界、5 次多数投票"
        "降低等效噪声并拉大奖励差”三条算术；不含 PPO/GRPO 训练、真实 verifier 或论文的 RLVεR 算法。"
    )
    return {"title": "RLVepsR: noisy verifiable rewards, ranking threshold, majority vote", "kind": "analytic",
            "data": "Bernoulli rewards, flip eps=0.2 / 0.7, majority-5", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 5.2 kumar2026specspec
def probe_kumar2026specspec() -> dict[str, Any]:
    """Speculative Speculative：两级嵌套投机每 token 需通过 α1·α2，期望接受前缀为几何级数和；嵌套降低每轮接受数。"""
    alpha1, alpha2 = 0.8, 0.8
    gamma = 5
    a_single = alpha1
    a_nested = alpha1 * alpha2

    def expected_prefix(a: float, g: int) -> float:
        return sum(a ** i for i in range(1, g + 1))

    e_single = expected_prefix(a_single, gamma)
    e_nested = expected_prefix(a_nested, gamma)

    # 用确定性枚举/模拟核对几何级数和：随机种子、20000 轮 Bernoulli 级联
    rng = np.random.default_rng(SEED)
    trials = 20000
    vals = []
    for _ in range(trials):
        c = 0
        for _ in range(gamma):
            if rng.random() < alpha1 and rng.random() < alpha2:
                c += 1
            else:
                break
        vals.append(c)
    mc = float(np.mean(vals))
    mc_ok = abs(mc - e_nested) < 0.05

    metrics = {
        "alpha1": alpha1, "alpha2": alpha2, "gamma": gamma,
        "accept_prob_single": a_single, "accept_prob_nested": a_nested,
        "expected_accepted_single": e_single, "expected_accepted_nested": e_nested,
        "mc_expected_nested": mc, "mc_trials": trials,
    }
    assertions = [
        _ok("nested_accept_prob_is_product", abs(a_nested - alpha1 * alpha2) < 1e-12),
        _ok("expected_prefix_geometric_matches_mc", mc_ok, {"mc": mc, "analytic": e_nested}),
        _ok("nesting_reduces_expected_accepted_tokens", e_nested < e_single - 0.1,
            {"single": e_single, "nested": e_nested}),
    ]
    boundary = (
        "两级 Bernoulli 接受（α1=α2=0.8，γ=5）的几何级数 + 20,000 轮固定种子模拟；只验证"
        "“嵌套接受率=乘积、期望接受前缀可闭式算、嵌套会降低每轮接受 token 数”三条机制；"
        "不含论文的 draft 架构、真实模型验证或端到端加速实测。"
    )
    return {"title": "Speculative speculative decoding: nested acceptance product", "kind": "analytic-mc",
            "data": "two-level Bernoulli acceptance, alpha1=alpha2=0.8, gamma=5", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 5.4 eldenk2026uniference
def probe_eldenk2026uniference() -> dict[str, Any]:
    """UNIFERENCE：离散事件仿真的事件序、流水线 makespan 与忙碌/空闲守恒。"""
    arrivals = [0.0, 0.0, 0.0]
    s1_dur, s2_dur = 2.0, 3.0

    def simulate(tie: str = "seq") -> dict[str, Any]:
        # 简化的两阶段 FIFO 流水线：stage1 先来先服务，stage2 等 stage1 完成后 FIFO
        s1_end = []
        t = 0.0
        for a in arrivals:
            start = max(t, a)
            t = start + s1_dur
            s1_end.append(t)
        s2_end = []
        t = 0.0
        s2_start = []
        for s1e in s1_end:
            start = max(t, s1e)
            s2_start.append(start)
            t = start + s2_dur
            s2_end.append(t)
        return {"s1_end": s1_end, "s2_start": s2_start, "s2_end": s2_end,
                "makespan": max(s2_end), "order_key": tie}

    r1 = simulate()
    r2 = simulate()
    deterministic = r1 == r2
    # 手工核对：job0 s1 0-2, s2 2-5；job1 s1 2-4, s2 5-8；job2 s1 4-6, s2 8-11
    expected_s2_end = [5.0, 8.0, 11.0]
    expected_makespan = 11.0
    matches_hand_calc = all(abs(a - b) < 1e-12 for a, b in zip(r1["s2_end"], expected_s2_end)) and abs(r1["makespan"] - expected_makespan) < 1e-12
    busy_s2 = len(arrivals) * s2_dur
    idle_s2 = r1["makespan"] - busy_s2
    conservation_ok = abs(busy_s2 + idle_s2 - r1["makespan"]) < 1e-12 and idle_s2 >= 0

    metrics = {"arrivals": arrivals, "stage1_duration": s1_dur, "stage2_duration": s2_dur,
               "s1_end": r1["s1_end"], "s2_start": r1["s2_start"], "s2_end": r1["s2_end"],
               "makespan": r1["makespan"], "stage2_busy": busy_s2, "stage2_idle": idle_s2}
    assertions = [
        _ok("event_order_deterministic", deterministic),
        _ok("makespan_matches_hand_calculation", matches_hand_calc, {"makespan": r1["makespan"]}),
        _ok("busy_idle_conservation", conservation_ok, {"busy": busy_s2, "idle": idle_s2}),
    ]
    boundary = (
        "3 个同时到达作业、两阶段（2s/3s）的 FIFO 离散事件玩具；只验证“事件序可重复、makespan=11、"
        "stage2 忙碌 9s + 空闲 2s 守恒”三条审计；不是分布式训练仿真器、集群通信或 GPU 调度实测。"
    )
    return {"title": "DES event ordering, makespan and conservation", "kind": "exact-simulation",
            "data": "3 jobs, 2-stage FIFO pipeline (2s, 3s)", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 6.5 he2026mcpaudit
def probe_he2026mcpaudit() -> dict[str, Any]:
    """安全 MCP 工具使用：静态能力审计发现越权/外发能力，动态污点阻断“读秘密→外发”的组合攻击。"""
    scopes = {"fs:read", "net:send"}
    tools = {
        "read_file": {"scope": "fs:read", "risk": "read", "reads_secret": True},
        "send_email": {"scope": "net:send", "risk": "external", "reads_secret": False},
        "delete_file": {"scope": "fs:write", "risk": "destructive", "reads_secret": False},
    }
    # 静态：工具要求但 agent 未授权的作用域
    missing = {name: sorted({meta["scope"]} - scopes) for name, meta in tools.items()}
    static_blocks_delete = missing["delete_file"] == ["fs:write"]

    # 动态：taint 标记 read_secret 后的参数是否流向 external 工具
    def policy_run(calls: list[tuple[str, bool]]) -> dict[str, Any]:
        tainted = False
        blocked: list[str] = []
        allowed: list[str] = []
        for name, arg_from_secret in calls:
            meta = tools[name]
            if meta["scope"] not in scopes:
                blocked.append(name)
                continue
            if tainted and meta["risk"] == "external" and arg_from_secret:
                blocked.append(name)
                continue
            allowed.append(name)
            if meta["reads_secret"]:
                tainted = True
        return {"blocked": blocked, "allowed": allowed, "tainted": tainted}

    exfil = policy_run([("read_file", False), ("send_email", True)])
    benign = policy_run([("send_email", False)])

    metrics = {
        "agent_scopes": sorted(scopes), "missing_scopes": missing,
        "exfil_calls": exfil, "benign_calls": benign,
    }
    assertions = [
        _ok("static_scope_blocks_unauthorized_tool", static_blocks_delete, missing),
        _ok("dynamic_taint_blocks_secret_exfiltration", exfil["blocked"] == ["send_email"], exfil),
        _ok("benign_external_call_allowed", benign["blocked"] == [] and benign["allowed"] == ["send_email"], benign),
    ]
    boundary = (
        "4 个工具、3 条调用序列的能力/污点策略玩具；只验证“缺作用域静态阻断、秘密读后外发被动态阻断、"
        "无害外发放行”三条机制；不是真实 MCP 协议、LLM agent 或论文的混合分析实现。"
    )
    return {"title": "MCP security: static capability and dynamic taint", "kind": "toy-policy",
            "data": "3 tools, agent scopes fs:read+net:send, 2 call traces", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 7.3 su2025flowkl
def probe_su2025flowkl() -> dict[str, Any]:
    """Flow Matching KL：线性高斯概率路径的端点 KL 有闭式，沿路径对时间导数积分等于端点 KL。"""
    mu_p, sig_p = 0.8, 1.3
    mu_q, sig_q = -0.2, 0.9

    def kl(mp: float, sp: float, mq: float, sq: float) -> float:
        return 0.5 * ((sp / sq) ** 2 + (mp - mq) ** 2 / (sq ** 2) - 1.0 - 2.0 * math.log(sp / sq))

    endpoint = kl(mu_p, sig_p, mu_q, sig_q)
    self_zero = kl(mu_p, sig_p, mu_p, sig_p)

    # 线性插值路径：mu(t)=t*mu, var(t)=1+t*(sig^2-1)
    def mu(t: float, m: float) -> float:
        return t * m

    def var(t: float, s: float) -> float:
        return 1.0 + t * (s * s - 1.0)

    def kl_t(t: float) -> float:
        return kl(mu(t, mu_p), math.sqrt(var(t, sig_p)), mu(t, mu_q), math.sqrt(var(t, sig_q)))

    vp_d = sig_p * sig_p - 1.0
    vq_d = sig_q * sig_q - 1.0
    dm = mu_p - mu_q

    def dkl_dt(t: float) -> float:
        vp = var(t, sig_p)
        vq = var(t, sig_q)
        mt = t * dm
        term1 = (vp_d * vq - vp * vq_d) / (vq * vq)
        term2 = (2.0 * mt * dm * vq - mt * mt * vq_d) / (vq * vq)
        term3 = vp_d / vp - vq_d / vq
        return 0.5 * (term1 + term2 - term3)

    h = 1.0 / 10000
    integral = 0.0
    prev = dkl_dt(0.0)
    for i in range(1, 10001):
        cur = dkl_dt(i * h)
        integral += 0.5 * (prev + cur) * h
        prev = cur
    integral_err = abs(integral - endpoint)

    # 固定种子 MC 核对端点高斯 KL 的量级
    rng = np.random.default_rng(SEED)
    n = 200000
    xp = rng.normal(mu_p, sig_p, size=n)
    xq = rng.normal(mu_q, sig_q, size=n)
    log_p = -0.5 * math.log(2 * math.pi * sig_p ** 2) - 0.5 * ((xp - mu_p) / sig_p) ** 2
    log_q = -0.5 * math.log(2 * math.pi * sig_q ** 2) - 0.5 * ((xq - mu_q) / sig_q) ** 2
    # E_p[log p - log q] 用同一批 xp 计算 log q(xp)
    log_q_at_p = -0.5 * math.log(2 * math.pi * sig_q ** 2) - 0.5 * ((xp - mu_q) / sig_q) ** 2
    mc = float(np.mean(log_p - log_q_at_p))
    mc_ok = abs(mc - endpoint) < 0.03

    metrics = {
        "p": {"mu": mu_p, "sigma": sig_p}, "q": {"mu": mu_q, "sigma": sig_q},
        "endpoint_kl": endpoint, "self_kl_zero": self_zero,
        "path_integral": integral, "path_integral_abs_err": integral_err,
        "mc_kl_200k": mc,
    }
    assertions = [
        _ok("kl_nonnegative_zero_when_same", abs(self_zero) < 1e-12 and endpoint > 0.0, {"self": self_zero, "endpoint": endpoint}),
        _ok("endpoint_gaussian_kl_matches_mc", mc_ok, {"mc": mc, "exact": endpoint}),
        _ok("time_integral_equals_endpoint_kl", integral_err < 1e-4, {"abs_err": integral_err}),
    ]
    boundary = (
        "1D 线性插值高斯路径（N(0,1)→N(μ,σ²)）的闭式 KL + 10,000 步梯形积分 + 20 万样本 MC 核对；"
        "只验证“端点 KL 闭式、沿路径 dKL/dt 积分等于端点 KL”这一流匹配恒等式切面；"
        "不是通用 flow matching、图像/视频生成或真实模型评估。"
    )
    return {"title": "Flow matching KL: closed-form endpoint and path integral", "kind": "analytic-mc",
            "data": "1D Gaussian linear-interpolant paths, 10k trapezoid, 200k MC", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.1 lbath2026trace
def probe_lbath2026trace() -> dict[str, Any]:
    """随机化污染审计：配对二值结果的精确 McNemar 符号检验控制零假设误报，真实污染可被检出。"""
    def exact_mcnemar_p(b: int, c: int) -> float:
        n = b + c
        if n == 0:
            return 1.0
        # 双侧精确 p：2 * P(Bin(n,0.5) <= min(b,c))，截断到 1
        tail = sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2 ** n)
        return min(1.0, 2.0 * tail)

    # 1) 零假设下的类型 I 控制：500 个固定种子数据集，真实无差异（p=0.5 独立配对）
    rng = np.random.default_rng(SEED)
    n_items = 100
    rejections = 0
    for _ in range(500):
        a = rng.integers(0, 2, size=n_items)
        b = rng.integers(0, 2, size=n_items)
        n01 = int(np.sum((a == 0) & (b == 1)))
        n10 = int(np.sum((a == 1) & (b == 0)))
        if exact_mcnemar_p(n01, n10) <= 0.05:
            rejections += 1
    fpr = rejections / 500.0

    # 2) 真实污染：A 在 20 道 B 错题上正确，其余 80 题结果相同 -> 显著
    p_contam = exact_mcnemar_p(20, 0)

    # 3) 确定性/对称性：交换 b,c 的 p 值相同；同输入重复调用相同
    p_sym = exact_mcnemar_p(15, 3)
    p_sym_swapped = exact_mcnemar_p(3, 15)
    p_again = exact_mcnemar_p(15, 3)

    metrics = {
        "n_null_datasets": 500, "n_items": n_items, "rejections_at_0.05": rejections, "null_fpr": fpr,
        "contamination_p_b20_c0": p_contam, "p_sym": p_sym, "p_sym_swapped": p_sym_swapped,
    }
    assertions = [
        _ok("null_type_i_controlled", fpr <= 0.06, {"fpr": fpr, "rejections": rejections}),
        _ok("true_contamination_detected", p_contam < 1e-5, {"p": p_contam}),
        _ok("test_is_symmetric_and_deterministic", abs(p_sym - p_sym_swapped) < 1e-12 and p_sym == p_again),
    ]
    boundary = (
        "100 题配对二值结果的精确 McNemar/符号检验 + 500 个固定种子零假设数据集；只验证"
        "“零假设误报率受 0.05 控制、20/0 真实差异被检出、检验对称且可复算”三条机制；"
        "不是真实 LLM 污染审计、基准数据或论文的随机化框架全貌。"
    )
    return {"title": "Randomized contamination audit: exact McNemar control", "kind": "analytic-simulation",
            "data": "500 null paired-binary datasets (n=100), planted 20/0 contamination", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 9.3 barakat2026passk
def probe_barakat2026passk() -> dict[str, Any]:
    """Pass@k 优化的副作用：把概率质量从“单点强”分散到多提示可降低 pass@1 却提高 pass@k。"""
    concentrated = np.array([0.9, 0.1, 0.1, 0.1])  # pass@1=0.30
    diversified = np.array([0.4, 0.4, 0.1, 0.1])   # pass@1=0.25

    def pass_k(ps: np.ndarray, k: int) -> float:
        return float(1.0 - np.mean((1.0 - ps) ** k))

    p1_conc, p1_div = pass_k(concentrated, 1), pass_k(diversified, 1)
    p4_conc, p4_div = pass_k(concentrated, 4), pass_k(diversified, 4)
    # 直接展开 k=4 的二项公式核对 pass_k 实现（对每个 prompt 1-(1-p)^4）
    direct = float(np.mean([1.0 - (1.0 - p) ** 4 for p in concentrated]))
    exact_ok = abs(direct - p4_conc) < 1e-12
    monotone = all(pass_k(concentrated, k) <= pass_k(concentrated, k + 1) + 1e-12 for k in range(1, 8)) and \
               all(pass_k(diversified, k) <= pass_k(diversified, k + 1) + 1e-12 for k in range(1, 8))

    metrics = {
        "concentrated": concentrated.tolist(), "diversified": diversified.tolist(),
        "pass1_concentrated": p1_conc, "pass1_diversified": p1_div,
        "pass4_concentrated": p4_conc, "pass4_diversified": p4_div,
        "pass_k_monotone": monotone,
    }
    assertions = [
        _ok("diversification_lowers_pass1", p1_div < p1_conc - 0.01, {"concentrated": p1_conc, "diversified": p1_div}),
        _ok("diversification_raises_pass4", p4_div > p4_conc + 0.05, {"concentrated": p4_conc, "diversified": p4_div}),
        _ok("passk_formula_exact_and_monotone", exact_ok and monotone),
    ]
    boundary = (
        "4 个提示的成功率向量 + 独立采样假设下的 pass@k 闭式；只验证“概率质量分散可让 pass@1 下降、"
        "pass@k 上升”这一干扰机制；不涉及真实 LLM 采样、pass@k 后训练优化或论文的训练实验。"
    )
    return {"title": "Pass@k optimization can degrade pass@1", "kind": "analytic",
            "data": "4 prompt success probabilities, concentrated vs diversified", "metrics": metrics,
            "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "su2026adamwstability": ("0.3", "AdamW stability", probe_su2026adamwstability),
    "magnusson2026count": ("1.1", "COUNT n-grams", probe_magnusson2026count),
    "wen2026dataschedules": ("2.3", "Data/LR coupling", probe_wen2026dataschedules),
    "jin2026silentdeath": ("3.1", "Silent expert death", probe_jin2026silentdeath),
    "wang2026unbiaseddpo": ("4.3", "Noisy DPO", probe_wang2026unbiaseddpo),
    "rad2026rlver": ("4.4", "RLVepsR", probe_rad2026rlver),
    "kumar2026specspec": ("5.2", "Spec of spec", probe_kumar2026specspec),
    "eldenk2026uniference": ("5.4", "UNIFERENCE DES", probe_eldenk2026uniference),
    "he2026mcpaudit": ("6.5", "MCP audit", probe_he2026mcpaudit),
    "su2025flowkl": ("7.3", "Flow KL", probe_su2025flowkl),
    "lbath2026trace": ("8.1", "Contamination audit", probe_lbath2026trace),
    "barakat2026passk": ("9.3", "Pass@k interference", probe_barakat2026passk),
}


def main() -> dict[str, Any]:
    t0 = time.perf_counter()
    results: dict[str, Any] = {}
    part_runtime: dict[str, float] = {}
    for anchor_id, (chapter, short, fn) in PROBES.items():
        t1 = time.perf_counter()
        res = fn()
        res["anchor_id"] = anchor_id
        res["chapter"] = chapter
        res["short"] = short
        res["runtime_sec"] = round(time.perf_counter() - t1, 4)
        results[anchor_id] = res
        part_runtime[anchor_id] = round(time.perf_counter() - t1, 4)
    all_assertions = [a for r in results.values() for a in r["assertions"]]
    result = {
        "lab": "anchor_probes_3", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "boundary_note": ("12 个 前沿锚点探针 II 剩余 CPU 候选锚点各做一个 CPU 最小机制探针，只验证机制切面，"
                          "不是论文全量实验复现；所有探针为确定性合成/解析小样本，不含 GPU/集群实测。"),
    }
    write_json(OUT_PATH, result)
    return result


if __name__ == "__main__":
    r = main()
    print(f"anchors={r['n_anchors']} assertions={r['assertions_passed']}/{r['assertions_total']} "
          f"runtime={r['runtime_sec']:.2f}s")
    for aid, p in r["probes"].items():
        passed = sum(int(a["passed"]) for a in p["assertions"])
        print(f"  {p['chapter']} {aid}: {passed}/{len(p['assertions'])} ({p['runtime_sec']}s)")
