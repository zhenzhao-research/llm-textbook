"""字节级 BPE（Byte-Pair Encoding）分词器。

设计口径（与 1.2 正文一致）：
- 固定 4 个特殊 token：`<pad>=0, <bos>=1, <eos>=2, <unk>=3`；
- 基础词表是 256 个字节 token（id 4..259），因此任意 UTF-8 字符串都可编码，OOV=0；
- 合并规则按训练时的加入顺序编码；不做预分词，允许跨空格/跨词边界合并；
- 解码时把 token 的字节串拼接后按 UTF-8 解码，非法字节用替代符处理。

这一定义把“字节回退”放在编码侧：未参与训练合并的字符由多个字节 token 表示，
而不是映射到 `<unk>`。特殊 token 由调用方显式插入，`encode` 不会自动添加。
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Iterable, Sequence

PAD_ID = 0
BOS_ID = 1
EOS_ID = 2
UNK_ID = 3
SPECIAL_TOKENS = ("<pad>", "<bos>", "<eos>", "<unk>")
BYTE_OFFSET = len(SPECIAL_TOKENS)          # 4
MIN_VOCAB_SIZE = BYTE_OFFSET + 256         # 260


class BPETokenizer:
    """纯 Python 字节级 BPE。

    属性：
        merges: list[tuple[int, int, int]]，按训练顺序保存的合并规则 (a, b, new_id)。
        id_to_bytes: dict[int, bytes]，非特殊 token 的字节内容。
    """

    def __init__(self) -> None:
        self.merges: list[tuple[int, int, int]] = []
        self.id_to_bytes: dict[int, bytes] = {}
        self._reset_base()

    def _reset_base(self) -> None:
        self.merges = []
        self.id_to_bytes = {BYTE_OFFSET + b: bytes([b]) for b in range(256)}
        self._rank: dict[tuple[int, int], int] = {}

    @property
    def vocab_size(self) -> int:
        return len(SPECIAL_TOKENS) + len(self.id_to_bytes)

    @property
    def base_vocab_size(self) -> int:
        return MIN_VOCAB_SIZE

    def token_bytes(self, token_id: int) -> bytes:
        """返回非特殊 token 的字节串；特殊 token 抛 ValueError。"""
        if token_id in (PAD_ID, BOS_ID, EOS_ID, UNK_ID):
            raise ValueError(f"token {token_id} 是特殊 token，没有字节串")
        try:
            return self.id_to_bytes[token_id]
        except KeyError as exc:
            raise ValueError(f"未知 token id: {token_id}") from exc

    def train(self, text: str, vocab_size: int) -> "BPETokenizer":
        """在 `text` 的 UTF-8 字节序列上训练，直到词表达到 `vocab_size` 或无可合并对。

        合并目标是相邻字节/token 对。每轮按频率最高选对；频率相同按 (a,b) 字典序
        最小选对，保证确定性。若最高频次 < 2，提前停止（不把只出现一次的串硬记进词表）。
        """
        if not isinstance(text, str) or text == "":
            raise ValueError("text 必须是非空字符串")
        if not isinstance(vocab_size, int) or vocab_size < MIN_VOCAB_SIZE:
            raise ValueError(f"vocab_size 必须是 >= {MIN_VOCAB_SIZE} 的整数（含 256 字节与 4 特殊 token）")

        self._reset_base()
        seq: list[int] = [BYTE_OFFSET + b for b in text.encode("utf-8")]
        next_id = MIN_VOCAB_SIZE

        while self.vocab_size < vocab_size:
            counts = Counter(zip(seq, seq[1:]))
            if not counts:
                break
            best_count = max(counts.values())
            if best_count < 2:
                break
            # 频率优先，其次字典序最小，保证跨平台可复现。
            best_pair = min(pair for pair, c in counts.items() if c == best_count)
            a, b = best_pair
            new_id = next_id
            next_id += 1
            self.merges.append((a, b, new_id))
            self._rank[(a, b)] = len(self.merges) - 1
            self.id_to_bytes[new_id] = self.id_to_bytes[a] + self.id_to_bytes[b]
            seq = self._merge_once(seq, a, b, new_id)

        return self

    @staticmethod
    def _merge_once(seq: Sequence[int], a: int, b: int, new_id: int) -> list[int]:
        out: list[int] = []
        i = 0
        n = len(seq)
        while i < n:
            if i + 1 < n and seq[i] == a and seq[i + 1] == b:
                out.append(new_id)
                i += 2
            else:
                out.append(seq[i])
                i += 1
        return out

    def encode(self, text: str) -> list[int]:
        """把字符串编码为 token id 列表；任意字符串可编码，不产生 `<unk>`。"""
        if not isinstance(text, str):
            raise TypeError("text 必须是字符串")
        ids = [BYTE_OFFSET + b for b in text.encode("utf-8")]
        # 规则按加入顺序生效；新 token 的 id 不会出现在更早规则的左部，因此单轮顺序扫描等价于逐规则归并。
        for a, b, new_id in self.merges:
            if len(ids) < 2:
                break
            ids = self._merge_once(ids, a, b, new_id)
        return ids

    def decode(self, ids: Iterable[int], skip_special_tokens: bool = True) -> str:
        """把 token id 解码为字符串；默认跳过四个特殊 token。"""
        chunks: list[bytes] = []
        for token_id in ids:
            token_id = int(token_id)
            if token_id in (PAD_ID, BOS_ID, EOS_ID, UNK_ID):
                if skip_special_tokens:
                    continue
                chunks.append(SPECIAL_TOKENS[token_id].encode("utf-8"))
                continue
            if token_id not in self.id_to_bytes:
                raise ValueError(f"未知 token id: {token_id}")
            chunks.append(self.id_to_bytes[token_id])
        return b"".join(chunks).decode("utf-8", errors="replace")

    def save_rules(self, path: str | Path) -> str:
        """保存合并规则；加载时由基础字节表重放出所有 token 字节串。"""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "version": 1,
            "type": "byte_level_bpe",
            "special_tokens": list(SPECIAL_TOKENS),
            "merges": [list(m) for m in self.merges],
            "vocab_size": self.vocab_size,
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return str(path)

    @classmethod
    def load_rules(cls, path: str | Path) -> "BPETokenizer":
        """从 JSON 规则文件恢复分词器。"""
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("type") != "byte_level_bpe":
            raise ValueError("不是 byte_level_bpe 规则文件")
        if tuple(payload.get("special_tokens", [])) != SPECIAL_TOKENS:
            raise ValueError("特殊 token 定义不匹配")
        tokenizer = cls()
        next_id = MIN_VOCAB_SIZE
        for item in payload.get("merges", []):
            if len(item) != 3:
                raise ValueError(f"非法合并规则: {item}")
            a, b, new_id = (int(x) for x in item)
            if new_id != next_id:
                raise ValueError(f"合并规则 id 不连续：期望 {next_id}，得到 {new_id}")
            if a not in tokenizer.id_to_bytes or b not in tokenizer.id_to_bytes:
                raise ValueError(f"合并规则引用了不存在的 token: {(a, b)}")
            tokenizer.merges.append((a, b, new_id))
            tokenizer._rank[(a, b)] = len(tokenizer.merges) - 1
            tokenizer.id_to_bytes[new_id] = tokenizer.id_to_bytes[a] + tokenizer.id_to_bytes[b]
            next_id += 1
        expected = payload.get("vocab_size")
        if expected is not None and int(expected) != tokenizer.vocab_size:
            raise ValueError(f"词表大小不一致：文件 {expected}，重放 {tokenizer.vocab_size}")
        return tokenizer