"""2.1 Lab：小语料画像器（CPU，seed=42）。

运行：python -m labs.v02.ch01_profile
输出：outputs/v02/ch01.json，plots/v02_ch01_profile.svg
CPU 预算：≤ 5 分钟。

数据：内置四领域合成语料 2,000 篇（故事 40%、代码 25%、对话 20%、百科 15%），
故事/百科每 12 篇穿插 1 篇中文；不下载外部数据。
"""

from __future__ import annotations

import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from llmbook.data.profile import build_profile, summarize_lang
from llmbook.data.synthetic import generate_corpus, profile_tokens
from llmbook.utils.jsonio import write_json

ROOT = Path(__file__).resolve().parents[2]
SEED = 42
N_DOCS = 2000


def main() -> dict:
    t0 = time.perf_counter()
    docs = generate_corpus(N_DOCS, seed=SEED)
    texts = [d["text"] for d in docs]
    profile = build_profile(docs)
    lang_check = summarize_lang(texts)

    doc_domains = [d["domain"] for d in docs]
    token_lens = [profile_tokens(t) for t in texts]
    domain_token_share = profile["domain_share"]
    domain_doc_share = profile["domain_doc_share"]
    share_gap = {
        d: round(domain_token_share[d] - domain_doc_share[d], 6)
        for d in domain_token_share
    }
    data_card = {
        "name": "llmbook synthetic 4-domain corpus v1",
        "created_for": "2.1 profiling lab; teaching-only synthetic text",
        "languages": [k for k, v in profile["lang_share"].items() if v > 0],
        "domains": list(profile["domain_share"]),
        "license_note": "generated in-repo; no third-party text or personal data",
        "snapshot_version": f"seed={SEED},n_docs={N_DOCS}",
        "known_limits": "template-generated; token shares are controlled and not web-like",
    }

    # 图：左为文档长度直方图，右为按文档数 vs 按 token 数的领域占比
    fig, axes = plt.subplots(1, 2, figsize=(9.0, 3.4))
    axes[0].hist(token_lens, bins=24, color="tab:blue", alpha=0.8)
    axes[0].axvline(profile["len_p50"], color="black", linestyle="--", linewidth=1.2,
                    label=f"p50={profile['len_p50']:.1f}")
    axes[0].axvline(profile["len_p75"], color="tab:red", linestyle=":", linewidth=1.2,
                    label=f"p75={profile['len_p75']:.1f}")
    axes[0].set_title("Document length (profile tokens)")
    axes[0].set_xlabel("tokens per document")
    axes[0].set_ylabel("documents")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="y", alpha=0.3)
    domains = list(profile["domain_share"])
    x = np.arange(len(domains))
    width = 0.38
    axes[1].bar(x - width / 2, [domain_doc_share[d] for d in domains], width,
                label="by document count", color="tab:gray")
    axes[1].bar(x + width / 2, [domain_token_share[d] for d in domains], width,
                label="by token count", color="tab:green")
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(domains, rotation=15)
    axes[1].set_ylim(0, 0.55)
    axes[1].set_title("Domain share: documents vs tokens")
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].legend(fontsize=8)
    fig.suptitle("2.1 synthetic corpus profile (seed=42)")
    fig.tight_layout()
    plots_dir = ROOT / "plots"
    plots_dir.mkdir(exist_ok=True)
    fig_path = plots_dir / "v02_ch01_profile.svg"
    fig.savefig(fig_path)
    plt.close(fig)

    assertions = [
        {
            "name": "corpus_size_and_tokens",
            "expected": "n_docs==2000 and token_total>0",
            "actual": [profile["n_docs"], profile["token_total"]],
            "passed": profile["n_docs"] == N_DOCS and profile["token_total"] > 0,
        },
        {
            "name": "shares_sum_to_one",
            "expected": "domain_share and lang_share each sum to 1 within 1e-5",
            "actual": [sum(domain_token_share.values()), sum(profile["lang_share"].values())],
            "passed": abs(sum(domain_token_share.values()) - 1) < 1e-5
            and abs(sum(profile["lang_share"].values()) - 1) < 1e-5,
        },
        {
            "name": "length_quantiles_ordered",
            "expected": "len_p25 < len_p50 < len_p75",
            "actual": [profile["len_p25"], profile["len_p50"], profile["len_p75"]],
            "passed": profile["len_p25"] < profile["len_p50"] < profile["len_p75"],
        },
        {
            "name": "doc_share_differs_from_token_share",
            "expected": "max |token_share - doc_share| > 0.02",
            "actual": max(abs(v) for v in share_gap.values()),
            "passed": max(abs(v) for v in share_gap.values()) > 0.02,
        },
        {
            "name": "language_check_consistent",
            "expected": "explicit lang doc share matches detect_lang within 0.02; zh share in (0.01,0.2)",
            "actual": [profile["lang_doc_share"].get("zh", 0), lang_check["by_docs"].get("zh", 0)],
            "passed": abs(profile["lang_doc_share"].get("zh", 0) - lang_check["by_docs"].get("zh", 0)) < 0.02
            and 0.01 < profile["lang_share"].get("zh", 0) < 0.2,
        },
    ]

    runtime = time.perf_counter() - t0
    result = {
        "chapter": "2.1",
        "lab": "profile",
        "seed": SEED,
        "config": {
            "n_docs": N_DOCS,
            "domain_fractions": {k: v for k, v in zip(
                ["story", "code", "dialogue", "encyclopedia"],
                [0.40, 0.25, 0.20, 0.15],
            )},
            "zh_every": 12,
            "profile_token": "profile_tokens regex",
            "figure_bins": 24,
        },
        "metrics": {
            **profile,
            "domain_token_minus_doc_share": share_gap,
            "lang_check": lang_check,
            "data_card": data_card,
            "boundary_note": "合成模板语料仅用于演示画像口径；token 按词/中文单字/标点计，不是真实 BPE tokenizer；领域与语言占比不可外推到网页语料。",
        },
        "assertions": assertions,
        "runtime_sec": runtime,
        "figures": [str(fig_path.relative_to(ROOT))],
    }
    write_json(ROOT / "outputs/v02/ch01.json", result)
    print(
        f"[2.1] wrote outputs/v02/ch01.json in {runtime:.3f}s; "
        f"all_passed={all(a['passed'] for a in assertions)}; "
        f"n_docs={profile['n_docs']}, tokens={profile['token_total']}"
    )
    return result


if __name__ == "__main__":
    main()