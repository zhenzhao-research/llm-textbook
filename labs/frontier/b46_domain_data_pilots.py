"""B46 前沿锚点 Lab：3 条 needs_domain_data 锚点的公开小数据集 CPU 试点。

运行：python -m labs.frontier.b46_domain_data_pilots
输出：outputs/vApp/b46_domain_data_pilots.json

锚点：
- 9.1 kothandaraman2026paar：UCI Adult + UCI Bank Marketing 的 prevalence shift 校准与自适应重训；
- 8.6 sajith2026dfmu：UCI SMS Spam Collection 的 data-frugal 重训 / 反演遗忘对照；
- 8.1 schaeffer2026contamination：WikiText-2 raw 节选的测试集污染对生成式 NLL 的影响。

边界：全部为 CPU 上的小规模机制切面；使用的是公开真实数据（不是合成欺诈/生成样本），
但每个锚点的论文原数据/模型/任务并不相同，不能声称复现论文全量结果。数据卡与许可见
`data/open/README.md` 及各数据集目录的 README.md。
"""

from __future__ import annotations

import hashlib
import math
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
OUT_PATH = ROOT / "outputs" / "vApp" / "b46_domain_data_pilots.json"
SEED = 46

DATA_FILES = {
    "uci_adult": "data/open/uci_adult/adult-all.csv",
    "uci_bank_marketing": "data/open/uci_bank_marketing/bank-additional-full.csv",
    "uci_sms_spam": "data/open/uci_sms_spam/SMSSpamCollection",
    "wikitext2": "data/open/wikitext2/train_first8000_raw.txt",
}


def _ok(name: str, passed: bool, detail: Any = None) -> dict[str, Any]:
    out: dict[str, Any] = {"name": name, "passed": bool(passed)}
    if detail is not None:
        out["detail"] = detail
    return out


def _ece(y_true: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    y_true = np.asarray(y_true, dtype=float)
    p = np.asarray(p, dtype=float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    out = 0.0
    for i in range(bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (p >= lo) & (p <= hi if i == bins - 1 else p < hi)
        if mask.any():
            out += float(mask.mean()) * abs(float(y_true[mask].mean()) - float(p[mask].mean()))
    return float(out)


def _brier(y_true: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean((np.asarray(p, dtype=float) - np.asarray(y_true, dtype=float)) ** 2))


def _prior_adjust(p: np.ndarray, pi_source: float, pi_target: float) -> np.ndarray:
    p = np.clip(np.asarray(p, dtype=float), 1e-9, 1.0 - 1e-9)
    odds = (p / (1.0 - p)) * (pi_target / (1.0 - pi_target)) / (pi_source / (1.0 - pi_source))
    return odds / (1.0 + odds)


def _em_prevalence(p: np.ndarray, pi_source: float, iters: int = 500, tol: float = 1e-12) -> float:
    """Saerens et al. 的 prior-shift EM 估计（只用无标签目标批的预测概率与源先验）。"""
    p = np.clip(np.asarray(p, dtype=float), 1e-9, 1.0 - 1e-9)
    pi = float(pi_source)
    for _ in range(iters):
        a = pi / pi_source
        b = (1.0 - pi) / (1.0 - pi_source)
        q = (a * p) / (a * p + b * (1.0 - p))
        new = float(q.mean())
        if abs(new - pi) < tol:
            return float(new)
        pi = new
    return float(pi)


def _downshift_idx(y: np.ndarray, target: float, seed: int) -> np.ndarray:
    """保持所有阴性，下采样阳性到目标 prevalence；仅用于构造先验偏移测试批。"""
    rng = np.random.default_rng(seed)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    n_pos = min(len(pos), int(round(len(neg) * target / (1.0 - target))))
    return np.concatenate([rng.choice(pos, size=n_pos, replace=False), neg])


def _load_propensity_dataset(name: str):
    if name == "adult":
        cols = ["age", "workclass", "fnlwgt", "education", "education_num", "marital",
                "occupation", "relationship", "race", "sex", "cap_gain", "cap_loss",
                "hours", "country", "income"]
        df = pd.read_csv(ROOT / DATA_FILES["uci_adult"], header=None, names=cols)
        y = (df["income"].astype(str).str.strip() == ">50K").astype(int).to_numpy()
        X = df.drop(columns=["income"])
        num = ["age", "fnlwgt", "education_num", "cap_gain", "cap_loss", "hours"]
    else:
        df = pd.read_csv(ROOT / DATA_FILES["uci_bank_marketing"], sep=";")
        y = (df["y"].astype(str).str.strip() == "yes").astype(int).to_numpy()
        X = df.drop(columns=["y"])
        num = X.select_dtypes(include=np.number).columns.tolist()
    cat = [c for c in X.columns if c not in num]
    pre = ColumnTransformer([
        ("num", StandardScaler(), num),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
    ])
    return X, y, pre


def _weighted_refit(pre, Xtr, ytr, pi_target: float, pi_train: float, alpha: float = 1.0):
    Ztr = pre.transform(Xtr)
    w = np.where(ytr == 1, pi_target / pi_train, (1.0 - pi_target) / (1.0 - pi_train))
    clf = LogisticRegression(alpha=alpha, max_iter=500, solver="lbfgs")
    clf.fit(Ztr, ytr, sample_weight=w)
    return clf


# ---------------------------------------------------------------- 9.1 kothandaraman2026paar
def probe_kothandaraman2026paar() -> dict[str, Any]:
    """Prevalence-aware calibration & adaptive retraining under prior shift (Adult + Bank)."""
    target_map = {"adult": 0.05, "bank": 0.03}
    per_ds: dict[str, Any] = {}
    for ds_name in ("adult", "bank"):
        X, y, pre = _load_propensity_dataset(ds_name)
        Xtr, Xte, ytr, yte = train_test_split(
            X, y, test_size=0.30, stratify=y, random_state=SEED
        )
        Ztr = pre.fit_transform(Xtr)
        Zte = pre.transform(Xte)
        base = LogisticRegression(alpha=1.0, max_iter=500, solver="lbfgs").fit(Ztr, ytr)
        target = target_map[ds_name]
        idx = _downshift_idx(yte, target, SEED)
        Xs, ys = Xte.iloc[idx], yte[idx]
        Zs = Zte[idx]
        p_naive = base.predict_proba(Zs)[:, 1]
        pi_train = float(ytr.mean())
        pi_hat = _em_prevalence(p_naive, pi_train)
        p_adj = _prior_adjust(p_naive, pi_train, pi_hat)

        # 资源受限自适应重训：4 个 batch（2 个无偏移 + 2 个偏移）；审计样本估计 prevalence 后决定是否重训。
        rng = np.random.default_rng(SEED + (1 if ds_name == "adult" else 2))
        batches = [
            ("natural", Zte, yte), ("natural", Zte, yte),
            ("shifted", Zs, ys), ("shifted", Zs, ys),
        ]
        paar_triggers = 0
        paar_eces: list[float] = []
        naive_eces: list[float] = []
        always_eces: list[float] = []
        paar_shift_eces: list[float] = []
        always_shift_eces: list[float] = []
        delta = 0.05
        audit_n = 1500
        fitted_cache: dict[float, Any] = {}
        for kind, Zb, yb in batches:
            p_b = base.predict_proba(Zb)[:, 1]
            naive_eces.append(_ece(yb, p_b))
            # 延迟监督：只拿 audit_n 条已到标签的审计样本估计 prevalence
            aidx = rng.choice(len(yb), size=min(audit_n, len(yb)), replace=False)
            pi_audit = float(np.mean(yb[aidx]))
            if abs(pi_audit - pi_train) > delta:
                paar_triggers += 1
                key = round(pi_audit, 3)
                if key not in fitted_cache:
                    fitted_cache[key] = _weighted_refit(pre, Xtr, ytr, pi_audit, pi_train)
                p_retrained = fitted_cache[key].predict_proba(Zb)[:, 1]
                paar_eces.append(_ece(yb, p_retrained))
                if kind == "shifted":
                    paar_shift_eces.append(_ece(yb, p_retrained))
                    always_shift_eces.append(_ece(yb, p_retrained))
            else:
                paar_eces.append(_ece(yb, p_b))
                if kind == "shifted":
                    paar_shift_eces.append(_ece(yb, p_b))
                    always_shift_eces.append(_ece(yb, p_b))
            # 始终重训：每个 batch 都按该 batch 审计 prevalence 重新加权拟合
            key = round(pi_audit, 3)
            if key not in fitted_cache:
                fitted_cache[key] = _weighted_refit(pre, Xtr, ytr, pi_audit, pi_train)
            p_always = fitted_cache[key].predict_proba(Zb)[:, 1]
            always_eces.append(_ece(yb, p_always))

        per_ds[ds_name] = {
            "n_rows": int(len(y)),
            "n_train": int(len(ytr)),
            "n_test": int(len(yte)),
            "pi_train": pi_train,
            "target_prevalence": target,
            "shifted_n": int(len(idx)),
            "actual_shifted_prevalence": float(ys.mean()),
            "naive_mean_p": float(p_naive.mean()),
            "em_estimated_prevalence": pi_hat,
            "naive_ece": _ece(ys, p_naive),
            "adjusted_ece": _ece(ys, p_adj),
            "naive_brier": _brier(ys, p_naive),
            "adjusted_brier": _brier(ys, p_adj),
            "naive_auc": float(roc_auc_score(ys, p_naive)),
            "adjusted_auc": float(roc_auc_score(ys, p_adj)),
            "stream_batches": len(batches),
            "paar_triggers": paar_triggers,
            "always_updates": len(batches),
            "naive_avg_ece": float(np.mean(naive_eces)),
            "paar_avg_ece": float(np.mean(paar_eces)),
            "always_avg_ece": float(np.mean(always_eces)),
            "paar_shift_ece": float(np.mean(paar_shift_eces)),
            "always_shift_ece": float(np.mean(always_shift_eces)),
        }

    metrics = {
        "datasets": per_ds,
        "delta_trigger": 0.05,
        "audit_n": 1500,
        "adult_naive_ece": per_ds["adult"]["naive_ece"],
        "adult_adjusted_ece": per_ds["adult"]["adjusted_ece"],
        "bank_naive_ece": per_ds["bank"]["naive_ece"],
        "bank_adjusted_ece": per_ds["bank"]["adjusted_ece"],
        "adult_paar_triggers": per_ds["adult"]["paar_triggers"],
        "bank_paar_triggers": per_ds["bank"]["paar_triggers"],
    }
    assertions = [
        _ok(
            "prior_shift_causes_naive_miscalibration_both_datasets",
            all(per_ds[d]["naive_ece"] > 0.04 and
                per_ds[d]["naive_mean_p"] - per_ds[d]["actual_shifted_prevalence"] > 0.04
                for d in ("adult", "bank")),
            {d: {"naive_ece": per_ds[d]["naive_ece"],
                 "mean_p_minus_prevalence": per_ds[d]["naive_mean_p"] - per_ds[d]["actual_shifted_prevalence"]}
             for d in ("adult", "bank")},
        ),
        _ok(
            "em_prior_adjustment_restores_calibration_and_preserves_auc",
            all(per_ds[d]["adjusted_ece"] <= 0.015 and
                per_ds[d]["adjusted_ece"] < 0.5 * per_ds[d]["naive_ece"] and
                abs(per_ds[d]["adjusted_auc"] - per_ds[d]["naive_auc"]) < 1e-12
                for d in ("adult", "bank")),
            {d: {"naive_ece": per_ds[d]["naive_ece"], "adjusted_ece": per_ds[d]["adjusted_ece"],
                 "auc_delta": per_ds[d]["adjusted_auc"] - per_ds[d]["naive_auc"]}
             for d in ("adult", "bank")},
        ),
        _ok(
            "paar_lite_triggers_only_on_shift_and_stays_close_to_always_retrain",
            all(per_ds[d]["paar_triggers"] == 2 and
                per_ds[d]["always_updates"] == 4 and
                per_ds[d]["paar_avg_ece"] <= 0.02 and
                per_ds[d]["paar_avg_ece"] <= per_ds[d]["naive_avg_ece"] and
                abs(per_ds[d]["paar_avg_ece"] - per_ds[d]["always_avg_ece"]) <= 0.01
                for d in ("adult", "bank")),
            {d: {"paar_triggers": per_ds[d]["paar_triggers"],
                 "always_updates": per_ds[d]["always_updates"],
                 "naive_avg_ece": per_ds[d]["naive_avg_ece"],
                 "paar_avg_ece": per_ds[d]["paar_avg_ece"],
                 "always_avg_ece": per_ds[d]["always_avg_ece"],
                 "paar_shift_ece": per_ds[d]["paar_shift_ece"],
                 "always_shift_ece": per_ds[d]["always_shift_ece"]}
             for d in ("adult", "bank")},
        ),
    ]
    boundary = ("公开真实表格数据：UCI Adult（48,842 行，CC BY 4.0，DOI 10.24432/C5XW20）与 UCI Bank Marketing"
                "（41,188 行，CC BY 4.0，DOI 10.24432/C5K306）的 70/30 分层切分、逻辑回归与 10 桶 ECE；"
                "偏移测试批由保留全部阴性、下采样阳性构造（Adult→0.05、Bank→0.03）；自适应流用 1,500 条审计样本估计"
                "prevalence 后按 |π̂−π_train|>0.05 触发加权重训。只验证 prior-shift 校准/重训触发机制，"
                "不是 PAAR 的 BAF/FDH 合成欺诈数据、延迟监督月度重放或 AP 指标，也不是生产欺诈检测结论；单 seed、未调参。")
    return {"kind": "public-domain-data-pilot", "data": ["uci_adult", "uci_bank_marketing"],
            "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.6 sajith2026dfmu
def _load_sms():
    rows = []
    with open(ROOT / DATA_FILES["uci_sms_spam"], encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line.strip():
                continue
            lab, txt = line.split("\t", 1)
            rows.append((lab, txt))
    texts = [t for _, t in rows]
    y = np.array([1 if lab == "spam" else 0 for lab, _ in rows], dtype=int)
    return texts, y


def probe_sajith2026dfmu() -> dict[str, Any]:
    """Data-frugal retraining vs exact retrain vs gradient-ascent unlearning on SMS Spam."""
    texts, y = _load_sms()
    idx = np.arange(len(y))
    tr, te = train_test_split(idx, test_size=0.20, stratify=y, random_state=SEED)
    vec = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    Xtr = vec.fit_transform([texts[i] for i in tr])
    Xte = vec.transform([texts[i] for i in te])
    ytr, yte = y[tr], y[te]
    alpha = 0.05

    def prob(X, w, b):
        z = np.clip(X @ w + b, -30.0, 30.0)
        return 1.0 / (1.0 + np.exp(-z))

    clf = LogisticRegression(alpha=alpha, max_iter=2000).fit(Xtr, ytr)
    rng = np.random.default_rng(SEED)
    spam_tr = np.where(ytr == 1)[0]
    forget = rng.choice(spam_tr, size=100, replace=False)
    retain_mask = np.ones(len(ytr), dtype=bool)
    retain_mask[forget] = False

    exact = LogisticRegression(alpha=alpha, max_iter=2000).fit(Xtr[retain_mask], ytr[retain_mask])
    # data-frugal 重训：每个子集只用 25% 保留集（不含遗忘样本，也不从原模型热启动）；
    # 用 5 个随机子集估计抽样波动，避免单次抽到偏难子集。
    retain_idx = np.where(retain_mask)[0]
    frugal_models = []
    frugal_sizes = []
    for _ in range(5):
        frugal_idx = rng.choice(retain_idx, size=int(round(0.25 * len(retain_idx))), replace=False)
        frugal_sizes.append(int(len(frugal_idx)))
        frugal_models.append(LogisticRegression(alpha=alpha, max_iter=2000).fit(Xtr[frugal_idx], ytr[frugal_idx]))

    # 反演/梯度上升遗忘：只用遗忘集，不动保留集（负面对照）
    w0 = clf.coef_.ravel().copy()
    b0 = float(clf.intercept_[0])
    w, b = w0.copy(), b0
    XF, yF = Xtr[forget], ytr[forget]
    lr, steps = 1.0, 20
    for _ in range(steps):
        p = prob(XF, w, b)
        gw = XF.T @ (p - yF) / len(yF)
        gb = float(np.mean(p - yF))
        w = w + lr * gw
        b = b + lr * gb

    ctrl = np.where(yte == 1)[0]  # 测试集里的 spam 对照（未参加训练）

    def summarize(model) -> dict[str, float]:
        p_te = model.predict_proba(Xte)[:, 1]
        p_f = model.predict_proba(Xtr[forget])[:, 1]
        p_ctrl = p_te[ctrl]
        return {
            "test_acc": float(accuracy_score(yte, p_te > 0.5)),
            "forget_conf": float(p_f.mean()),
            "control_spam_conf": float(p_ctrl.mean()),
            "membership_gap": float(p_f.mean() - p_ctrl.mean()),
        }

    orig_m = summarize(clf)
    exact_m = summarize(exact)
    frugal_runs = [summarize(m) for m in frugal_models]
    f_acc = np.array([r["test_acc"] for r in frugal_runs])
    f_gap = np.array([r["membership_gap"] for r in frugal_runs])
    f_fc = np.array([r["forget_conf"] for r in frugal_runs])
    frugal_summary = {
        "test_acc_mean": float(f_acc.mean()), "test_acc_sd": float(f_acc.std(ddof=1)),
        "test_acc_min": float(f_acc.min()), "test_acc_max": float(f_acc.max()),
        "forget_conf_mean": float(f_fc.mean()),
        "membership_gap_mean": float(f_gap.mean()), "membership_gap_sd": float(f_gap.std(ddof=1)),
        "membership_gap_max": float(f_gap.max()),
        "runs": frugal_runs,
    }
    ga_p_f = prob(XF, w, b)
    ga_p_te = prob(Xte, w, b)
    ga_m = {
        "test_acc": float(accuracy_score(yte, ga_p_te > 0.5)),
        "forget_conf": float(ga_p_f.mean()),
        "control_spam_conf": float(ga_p_te[ctrl].mean()),
        "membership_gap": float(ga_p_f.mean() - ga_p_te[ctrl].mean()),
    }
    metrics = {
        "n_rows": int(len(y)), "n_train": int(len(tr)), "n_test": int(len(te)),
        "forget_size": int(len(forget)), "frugal_subset_sizes": frugal_sizes,
        "frugal_fraction_of_retain": float(np.mean(frugal_sizes) / len(retain_idx)),
        "alpha": alpha, "gradient_ascent_lr": lr, "gradient_ascent_steps": steps,
        "original": orig_m, "exact_retrain": exact_m,
        "frugal_retrain_25pct_5draws": frugal_summary, "gradient_ascent": ga_m,
        "exact_vs_original_gap_drop": float(orig_m["membership_gap"] - exact_m["membership_gap"]),
        "frugal_acc_delta_vs_exact": float(frugal_summary["test_acc_mean"] - exact_m["test_acc"]),
    }
    assertions = [
        _ok(
            "exact_retrain_removes_forget_membership_gap_at_same_utility",
            orig_m["membership_gap"] > 0.05 and exact_m["membership_gap"] < 0.02 and
            exact_m["test_acc"] >= orig_m["test_acc"] - 0.01,
            {"orig_gap": orig_m["membership_gap"], "exact_gap": exact_m["membership_gap"],
             "orig_acc": orig_m["test_acc"], "exact_acc": exact_m["test_acc"]},
        ),
        _ok(
            "quarter_data_frugal_retrain_keeps_utility_and_removes_gap_5draws",
            frugal_summary["test_acc_mean"] >= exact_m["test_acc"] - 0.025 and
            frugal_summary["membership_gap_mean"] < 0.01 and
            frugal_summary["membership_gap_max"] < 0.025 and
            frugal_summary["forget_conf_mean"] < orig_m["forget_conf"] - 0.15,
            {"frugal_acc_mean": frugal_summary["test_acc_mean"],
             "frugal_acc_sd": frugal_summary["test_acc_sd"],
             "frugal_acc_min": frugal_summary["test_acc_min"],
             "exact_acc": exact_m["test_acc"],
             "frugal_gap_mean": frugal_summary["membership_gap_mean"],
             "frugal_gap_max": frugal_summary["membership_gap_max"],
             "frugal_forget_conf_mean": frugal_summary["forget_conf_mean"],
             "orig_forget_conf": orig_m["forget_conf"], "n_frugal": frugal_sizes[0]},
        ),
        _ok(
            "gradient_ascent_on_forget_set_alone_is_not_selective",
            ga_m["membership_gap"] > 0.5 * orig_m["membership_gap"] and
            ga_m["control_spam_conf"] < orig_m["control_spam_conf"] - 0.15 and
            ga_m["test_acc"] <= orig_m["test_acc"] - 0.01,
            {"ga_gap": ga_m["membership_gap"], "orig_gap": orig_m["membership_gap"],
             "ga_ctrl_conf": ga_m["control_spam_conf"], "orig_ctrl_conf": orig_m["control_spam_conf"],
             "ga_acc": ga_m["test_acc"], "orig_acc": orig_m["test_acc"]},
        ),
    ]
    boundary = ("公开真实短信数据：UCI SMS Spam Collection（5,574 行，747 spam，CC BY 4.0，DOI 10.24432/C5CC84）；"
                "TF-IDF 5,000 维 + L2 逻辑回归，80/20 分层切分；遗忘集为 100 条随机训练 spam 消息，"
                "data-frugal 重训只用 25% 保留集（不含遗忘集），做 5 次随机子集估计均值与波动。只验证“数据节约型重训可接近精确重训、"
                "仅对遗忘集做梯度上升不具选择性”的机制切面；不是 DFMU 的模块重要性/参数编辑算法，"
                "也不评估真实部署隐私风险或认证式遗忘保证；单数据切分，但 data-frugal 子集有 5 次重复。")
    return {"kind": "public-domain-data-pilot", "data": ["uci_sms_spam"],
            "metrics": metrics, "assertions": assertions, "boundary": boundary}


# ---------------------------------------------------------------- 8.1 schaeffer2026contamination
def _wikitext_split():
    lines = [ln.strip() for ln in (ROOT / DATA_FILES["wikitext2"]).read_text(encoding="utf-8").splitlines()
             if len(ln.strip()) >= 40]
    cut = int(len(lines) * 0.80)
    return lines[:cut], lines[cut:]


def _bigram_nll(train_lines: list[str], test_lines: list[str], lam: float = 0.7, alpha: float = 0.1) -> tuple[float, int]:
    uni: Counter[str] = Counter()
    bi: Counter[tuple[str, str]] = Counter()
    prevc: Counter[str] = Counter()
    for s in train_lines:
        prev = "<s>"
        for w in s.split():
            uni[w] += 1
            bi[(prev, w)] += 1
            prevc[prev] += 1
            prev = w
    N = sum(uni.values())
    V = len(uni)

    def p(w: str, prev: str) -> float:
        pu = (uni.get(w, 0) + alpha) / (N + alpha * (V + 1))
        pb = (bi.get((prev, w), 0) + alpha) / (prevc.get(prev, 0) + alpha * (V + 1))
        return lam * pb + (1.0 - lam) * pu

    tot, n = 0.0, 0
    for s in test_lines:
        prev = "<s>"
        for w in s.split():
            tot += -math.log(p(w, prev))
            prev = w
            n += 1
    return tot / max(1, n), n


def _ngrams(line: str, n: int = 8) -> set[tuple[str, ...]]:
    toks = line.split()
    return {tuple(toks[i:i + n]) for i in range(max(0, len(toks) - n + 1))}


def _overlap(line: str, reference: set[tuple[str, ...]], n: int = 8) -> float:
    grams = _ngrams(line, n)
    return len(grams & reference) / max(1, len(grams))


def probe_schaeffer2026contamination() -> dict[str, Any]:
    """Test-set contamination effect on a generative (NLL) evaluation + n-gram detector."""
    train_lines, test_lines = _wikitext_split()
    base, n_tok = _bigram_nll(train_lines, test_lines)
    fractions = [0.10, 0.25, 0.50, 1.00]
    nlls: dict[str, float] = {"0.00": base}
    for frac in fractions:
        k = int(len(test_lines) * frac)
        contam = train_lines + test_lines[:k]
        val, _ = _bigram_nll(contam, test_lines)
        nlls[f"{frac:.2f}"] = round(val, 6)
    k10 = int(len(test_lines) * 0.10)
    contam10 = train_lines + test_lines[:k10]
    ref_clean = set().union(*(_ngrams(s) for s in train_lines)) if train_lines else set()
    ref_contam = set().union(*(_ngrams(s) for s in contam10)) if contam10 else set()
    clean_ov = [_overlap(s, ref_clean) for s in test_lines]
    contam_ov = [_overlap(s, ref_contam) for s in test_lines]
    threshold = 0.5
    flagged = [i for i, v in enumerate(contam_ov) if v >= threshold]
    injected = set(range(k10))
    tp = len(set(flagged) & injected)
    fp = len(set(flagged) - injected)
    fn = len(injected - set(flagged))
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    metrics = {
        "n_train_lines": int(len(train_lines)), "n_test_lines": int(len(test_lines)),
        "n_test_tokens": int(n_tok), "contamination_fractions": [0.0] + fractions,
        "nll": nlls,
        "full_contamination_nll_drop": round(base - nlls["1.00"], 6),
        "ten_pct_contamination_nll_drop": round(base - nlls["0.10"], 6),
        "ten_pct_share_of_full_drop": round((base - nlls["0.10"]) / max(1e-12, base - nlls["1.00"]), 4),
        "clean_overlap_max": round(float(max(clean_ov)), 6),
        "contaminated_overlap_max": round(float(max(contam_ov)), 6),
        "detector_threshold": threshold,
        "injected_docs": int(k10), "flagged_docs": int(len(flagged)),
        "true_positive": int(tp), "false_positive": int(fp), "false_negative": int(fn),
        "precision": float(precision), "recall": float(recall),
    }
    assertions = [
        _ok(
            "contamination_monotonically_lowers_generative_nll",
            nlls["0.10"] < base and nlls["0.25"] < nlls["0.10"] and
            nlls["0.50"] < nlls["0.25"] and nlls["1.00"] < nlls["0.50"] and
            base - nlls["1.00"] > 0.5,
            {"nll": nlls, "full_drop": base - nlls["1.00"]},
        ),
        _ok(
            "ten_percent_contamination_already_inflates_eval",
            base - nlls["0.10"] > 0.05 and (base - nlls["0.10"]) < (base - nlls["1.00"]),
            {"ten_pct_drop": base - nlls["0.10"], "full_drop": base - nlls["1.00"]},
        ),
        _ok(
            "eight_gram_overlap_detector_flags_literal_contamination",
            precision >= 0.99 and recall >= 0.99 and max(clean_ov) < threshold,
            {"precision": precision, "recall": recall, "fp": fp, "fn": fn,
             "clean_max_overlap": max(clean_ov)},
        ),
    ]
    boundary = ("公开真实语料：WikiText-2 raw 节选（parquet 前 8,000 行拼接，2,354,946 字符 / 5,223 非空行，CC BY-SA 3.0）；"
                "按非空且 ≥40 字符的行切分，前 80% 行训练、后 20% 行测试，词级插值 bigram（λ=0.7, α=0.1）"
                "的 NLL 作为生成式评测代理；污染是在训练中直接追加测试行前缀（10%/25%/50%/100%），"
                "8-gram 重合检测阈值 0.5。只验证“字面测试集污染会压低生成 NLL，且 8-gram 可检测字面复制”的机制，"
                "不是真实 LLM 生成评测、不是改写/语义污染检测，也不估计真实 benchmark 的污染率；单语料节选。")
    return {"kind": "public-domain-data-pilot", "data": ["wikitext2"],
            "metrics": metrics, "assertions": assertions, "boundary": boundary}


PROBES: dict[str, tuple[str, str, Callable[[], dict[str, Any]]]] = {
    "kothandaraman2026paar": ("9.1", "PAAR prevalence-aware retraining", probe_kothandaraman2026paar),
    "sajith2026dfmu": ("8.6", "DFMU data-frugal unlearning", probe_sajith2026dfmu),
    "schaeffer2026contamination": ("8.1", "Contamination in generative evals", probe_schaeffer2026contamination),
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
    datasets = {}
    for key, rel in DATA_FILES.items():
        p = ROOT / rel
        datasets[key] = {"path": rel, "bytes": p.stat().st_size,
                         "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    result = {
        "lab": "b46_domain_data_pilots", "seed": SEED, "n_anchors": len(results),
        "chapters": sorted({v["chapter"] for v in results.values()}),
        "probes": results,
        "assertions_total": len(all_assertions),
        "assertions_passed": sum(int(a["passed"]) for a in all_assertions),
        "part_runtime_sec": part_runtime,
        "runtime_sec": round(time.perf_counter() - t0, 4),
        "datasets": datasets,
        "boundary_note": ("B46 首次用公开真实数据（UCI Adult、UCI Bank Marketing、UCI SMS Spam Collection、WikiText-2 节选）"
                          "做 3 条 needs_domain_data 锚点的 CPU 最小机制试点；只验证机制切面，不是论文全量实验复现，"
                          "不含 GPU/集群/通信实测；不能把 Adult/Bank 当欺诈数据、把 SMS 重训探针当 DFMU 模块编辑、"
                          "把 WikiText bigram 当真实 LLM 生成评测。"),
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
