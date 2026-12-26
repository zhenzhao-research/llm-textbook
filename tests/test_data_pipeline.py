"""B1.2 数据模块测试：2.1 画像、2.2 清洗去重、2.3 配比。"""

from __future__ import annotations

import math

import pytest

from llmbook.data import (
    DEFAULT_RULES,
    DOMAINS,
    allocate_counts,
    build_profile,
    contamination_score,
    detect_lang,
    filter_reason,
    find_pii,
    flag_contamination,
    generate_corpus,
    heuristic_filter,
    jaccard,
    make_dirty_corpus,
    mask_pii,
    minhash_dedup,
    minhash_groups,
    minhash_signature,
    mix_datasets,
    normalize_weights,
    profile_tokens,
    shingles,
    summarize_lang,
)

pytestmark = pytest.mark.fast


def test_detect_lang_three_ways_and_summary_shares():
    assert detect_lang("这是一个关于数据清洗的中文句子。") == "zh"
    assert detect_lang("This is a plain English sentence.") == "en"
    assert detect_lang("12345 --- !!!") == "und"
    texts = ["这是一个中文句子。", "This is English.", "这是中文里夹一点 English 的句子。"]
    s = summarize_lang(texts)
    assert s["n_docs"] == 3
    assert abs(sum(s["by_docs"].values()) - 1.0) < 1e-9
    assert abs(sum(s["by_tokens"].values()) - 1.0) < 1e-9
    assert s["by_docs"]["zh"] == pytest.approx(2 / 3)


def test_build_profile_quantiles_and_two_denominators():
    corpus = [
        {"text": "a short english sentence for testing.", "domain": "story", "lang": "en"},
        {"text": "A much longer encyclopedia document about plate tectonics and geology. " * 3, "domain": "encyclopedia", "lang": "en"},
        {"text": "这是一个中文故事，用来测试语言占比。", "domain": "story", "lang": "zh"},
    ]
    p = build_profile(corpus)
    assert p["len_p25"] <= p["len_p50"] <= p["len_p75"]
    assert p["len_min"] == min(profile_tokens(d["text"]) for d in corpus)
    assert sum(p["domain_share"].values()) == pytest.approx(1.0, abs=1e-5)
    assert sum(p["lang_share"].values()) == pytest.approx(1.0, abs=1e-5)
    # 百科更长：token 份额应高于文档份额
    assert p["domain_share"]["encyclopedia"] > p["domain_doc_share"]["encyclopedia"]
    assert p["domain_doc_counts"]["story"] == 2
    with pytest.raises(ValueError):
        build_profile([])
    with pytest.raises(TypeError):
        build_profile([{"domain": "story"}])


def test_profile_accepts_plain_strings_and_flags_short_docs():
    p = build_profile(["tiny", "a normal short document with enough tokens for this test"])
    assert p["domain_token_counts"] == {"unknown": p["token_total"]}
    assert p["quality_flags"]["too_short_lt5_tokens"] == 1
    assert p["n_docs"] == 2 and p["len_max"] >= p["len_min"]


def test_heuristic_filter_rules_and_reason_order():
    assert filter_reason("") == "empty"
    assert filter_reason("too short") == "too_short"
    assert filter_reason("tiny text") == "too_short"
    long_garbage = "a b c d e f !!!!! @@@@@ ##### $$$$$ %%%%% &&&&&&"
    assert filter_reason(long_garbage) == "high_symbol_ratio"
    digits = ("1234567890 " * 6)
    assert filter_reason(digits) == "high_digit_ratio"
    repeated = "This is one repeated line with enough words in it.\n" * 4
    assert filter_reason(repeated) == "repeated_lines"
    keep_text = "A calm harbor story with enough ordinary words to pass all default filters cleanly."
    assert filter_reason(keep_text) is None
    assert heuristic_filter([keep_text, "", repeated]) == [True, False, False]
    assert heuristic_filter([keep_text], {"min_chars": 500}) == [False]
    assert DEFAULT_RULES["min_chars"] == 40


def test_pii_detection_masking_and_no_false_positive_shape():
    text = "Mail user12@example.org, phone 13800001234, id 310101199001011234."
    counts = find_pii(text)
    assert counts == {"email": 1, "phone": 1, "id": 1}
    masked = mask_pii(text)
    assert find_pii(masked) == {"email": 0, "phone": 0, "id": 0}
    assert "<EMAIL>" in masked and "<PHONE>" in masked and "<ID>" in masked
    assert find_pii("version 1.2.3 and number 2024") == {"email": 0, "phone": 0, "id": 0}


def test_contamination_flag_exact_shared_and_validation():
    bench = ["Which unique calibration case number 9001 explains the benchmark?"]
    related = "intro text " + bench[0] + " outro"
    unrelated = "A story about a harbor, a lantern, and a quiet afternoon walk."
    flags = flag_contamination([related, unrelated, "prefix " + bench[0]], bench, threshold=0.9, n=8)
    assert flags == [True, False, True]
    score = contamination_score(related, bench[0], n=8)
    assert 0.5 < score <= 1.0
    assert contamination_score(unrelated, bench[0], n=8) < 0.2
    with pytest.raises(ValueError):
        flag_contamination([related], bench, threshold=0.0)
    with pytest.raises(ValueError):
        flag_contamination([related], bench, n=0)


def test_shingles_jaccard_and_normalization():
    assert shingles("A   B\nC", n=3) == {"a b", " b ", "b c"}
    assert jaccard("same text here", "same text here") == 1.0
    assert jaccard("same text here", "totally different words") < 0.2
    assert jaccard("", "") == 1.0
    assert jaccard("abc", "abcdef", n=5) < 1.0
    with pytest.raises(ValueError):
        shingles("abc", n=0)


def test_minhash_signature_properties_and_validation():
    a = "The harbor was quiet and the old lantern stood by the wooden bridge."
    b = a + " (copy)"
    c = "A compiler translates source code into machine instructions for execution."
    sa1 = minhash_signature(a, num_perm=32, n=5, seed=7)
    sa2 = minhash_signature(a, num_perm=32, n=5, seed=7)
    assert sa1 == sa2 and len(sa1) == 32
    sb = minhash_signature(b, num_perm=32, n=5, seed=7)
    sc = minhash_signature(c, num_perm=32, n=5, seed=7)
    same_rate = sum(x == y for x, y in zip(sa1, sb)) / 32
    diff_rate = sum(x == y for x, y in zip(sa1, sc)) / 32
    assert same_rate > diff_rate
    assert minhash_signature("", num_perm=8) == tuple([0] * 8)
    with pytest.raises(ValueError):
        minhash_signature(a, num_perm=0)


def test_minhash_dedup_exact_near_and_unrelated():
    src = "The quiet harbor market opened at sunset while a small neighbor carried a bright lantern."
    docs = [src, src, src + " (copy)", "A compiler translates source code into machine instructions with a parser and a linker."]
    groups = minhash_groups(docs, num_perm=64, threshold=0.8, n=5, bands=16)
    assert groups == [[0, 1, 2]]
    assert minhash_dedup(docs, num_perm=64, threshold=0.8, n=5, bands=16) == [True, False, False, True]
    with pytest.raises(ValueError):
        minhash_groups(docs, num_perm=64, bands=7)


def test_minhash_groups_multiple_and_short_text_boundary():
    a = "A short harbor story about a lantern and a map near the old stone bridge."
    b = "Another completely different essay on plate tectonics, mantle convection, and continental drift."
    groups = minhash_groups([a, b, a + " extra", b + " more"], threshold=0.6, bands=8)
    assert groups == [[0, 2], [1, 3]]
    # 短文本共享整串 shingle 时，阈值判断会退化成 0/1；边界写进正文
    assert jaccard("abc", "abc ", n=5) == 1.0


def test_normalize_weights_contract():
    w = normalize_weights({"story": 2, "code": 2}, ["story", "code", "dialogue"])
    assert w == {"story": 0.5, "code": 0.5, "dialogue": 0.0}
    assert sum(w.values()) == pytest.approx(1.0)
    with pytest.raises(ValueError):
        normalize_weights({"unknown": 1}, ["story"])
    with pytest.raises(ValueError):
        normalize_weights({"story": -1, "code": 2})
    with pytest.raises(ValueError):
        normalize_weights({"story": 0})
    with pytest.raises(ValueError):
        normalize_weights({}, [])


def test_allocate_counts_largest_remainder_exact_total():
    weights = {"a": 0.4, "b": 0.3, "c": 0.3}
    counts = allocate_counts(weights, 10, ["a", "b", "c"])
    assert sum(counts.values()) == 10
    assert counts == {"a": 4, "b": 3, "c": 3}
    counts7 = allocate_counts({"a": 1, "b": 1, "c": 1}, 7, ["a", "b", "c"])
    assert sum(counts7.values()) == 7 and sorted(counts7.values()) == [2, 2, 3]
    assert allocate_counts({"a": 1}, 0, ["a"]) == {"a": 0}
    with pytest.raises(ValueError):
        allocate_counts({"a": 1}, -1, ["a"])


def test_mix_datasets_determinism_and_counts():
    domains = {d: [f"{d}-{i}" for i in range(10)] for d in DOMAINS}
    weights = {"story": 0.5, "code": 0.25, "dialogue": 0.25, "encyclopedia": 0.0}
    out1 = mix_datasets(domains, weights, n_docs=20, seed=7)
    out2 = mix_datasets(domains, weights, n_docs=20, seed=7)
    assert out1 == out2 and len(out1) == 20
    counts = {d: sum(1 for x in out1 if x.startswith(d + "-")) for d in DOMAINS}
    assert counts == {"story": 10, "code": 5, "dialogue": 5, "encyclopedia": 0}
    assert mix_datasets(domains, weights, n_docs=0, seed=1) == []
    with pytest.raises(ValueError):
        mix_datasets({"a": [], "b": ["x"]}, {"a": 1.0, "b": 1.0}, n_docs=2)
    with pytest.raises(ValueError):
        mix_datasets({}, {})


def test_synthetic_corpus_profile_consistency_and_dirty_injection_counts():
    docs = generate_corpus(120, seed=42)
    assert len(docs) == 120 and set(d["domain"] for d in docs) == set(DOMAINS)
    assert len({d["id"] for d in docs}) == 120
    for d in docs:
        # 每篇文档的唯一 archive tag 保证这里不存在整篇文本碰撞
        assert "archive tag" in d["text"]
    dirty, bench = make_dirty_corpus(seed=42)
    assert len(bench) == 20
    kinds = {}
    for d in dirty:
        kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
    assert kinds["exact_dup"] == 40 and kinds["near_dup"] == 40
    assert sum(1 for d in dirty if d["pii_types"]) >= 30
    assert sum(1 for d in dirty if d["contaminated"]) == 20
    assert sum(1 for d in dirty if d["noise_type"] is not None) == 60
    # 随机抽两篇干净文档字符 5-gram 相似度远低于 0.8 去重阈值
    clean = [d["text"] for d in dirty if d["kind"] == "clean"]
    assert jaccard(clean[0], clean[1]) < 0.8