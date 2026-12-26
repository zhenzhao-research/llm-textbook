"""1.2 字节级 BPE 分词器测试。"""

from __future__ import annotations

import pytest

from llmbook.tokenizer.bpe import BOS_ID, EOS_ID, MIN_VOCAB_SIZE, PAD_ID, UNK_ID, BPETokenizer

pytestmark = pytest.mark.fast


def test_train_encode_decode_roundtrip_and_byte_fallback(tmp_path):
    text = ("小狐狸看见月亮。fox sees the moon. " * 20) + ("星星闪闪。star light, star bright. " * 20)
    tok = BPETokenizer().train(text, vocab_size=300)
    assert tok.vocab_size >= 260
    assert tok.vocab_size <= 300
    for sample in [text[:80], "未登录字符：龘🦊∑", "space  and\ntab\t", ""]:
        ids = tok.encode(sample)
        assert all(0 <= i < tok.vocab_size for i in ids)
        assert UNK_ID not in ids
        assert tok.decode(ids) == sample

    # 规则保存/加载后必须完全一致
    path = tmp_path / "rules.json"
    tok.save_rules(path)
    loaded = BPETokenizer.load_rules(path)
    assert loaded.merges == tok.merges
    assert loaded.vocab_size == tok.vocab_size
    assert loaded.encode("fox 🦊 月亮") == tok.encode("fox 🦊 月亮")
    assert loaded.decode(loaded.encode("fox 🦊 月亮")) == "fox 🦊 月亮"


def test_special_tokens_and_validation():
    tok = BPETokenizer()
    assert tok.vocab_size == MIN_VOCAB_SIZE
    ids = [BOS_ID] + tok.encode("A") + [EOS_ID, PAD_ID]
    assert tok.decode(ids) == "A"
    assert tok.decode(ids, skip_special_tokens=False) == "<bos>A<eos><pad>"
    with pytest.raises(ValueError):
        BPETokenizer().train("abc", vocab_size=200)
    with pytest.raises(ValueError):
        tok.token_bytes(BOS_ID)
    with pytest.raises(ValueError):
        tok.decode([99999])


def test_training_is_deterministic_and_merges_adjacent_pairs():
    text = "ababababab ababababab cdcdcdcdcd"
    a = BPETokenizer().train(text, 265)
    b = BPETokenizer().train(text, 265)
    assert a.merges == b.merges
    assert a.vocab_size == b.vocab_size == 265
    # 第一条合并应来自最高频相邻字节对；ab 与 ab 出现频率最高
    assert len(a.merges) == 5
    first_a, first_b, first_id = a.merges[0]
    assert first_id == 260
    assert a.token_bytes(first_id) in (b"ab", b"cd")
    # 合并后编码长度应严格小于纯字节编码长度
    ids = a.encode("ababababab")
    assert len(ids) < len("ababababab".encode("utf-8"))