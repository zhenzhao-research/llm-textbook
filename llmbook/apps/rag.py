"""6.4 RAG 系统：混合检索、查询改写、抽取式带引用生成与命题级评测。"""

from __future__ import annotations

import re
from typing import Any, Sequence

from llmbook.apps.retrieval import BM25, DenseRetriever, InvertedIndex, hybrid_rrf, tokenize

STOP = {"what", "is", "the", "of", "in", "a", "an", "and", "for", "to", "does", "say", "about", "record",
        "value", "total", "reported", "described", "describes", "status", "stable", "group", "routine",
        "summary", "mentions", "archive", "note", "insufficient", "evidence", "retrieved", "passages"}


def key_tokens(text: str) -> set[str]:
    return {t for t in tokenize(text) if t not in STOP}


class QueryRewriter:
    """规则查询改写：拆并列子问 + 去除疑问停用词。"""

    def rewrite(self, query: str) -> list[str]:
        parts = re.split(r"\band\b|以及|并且", query.lower())
        out = []
        for p in parts:
            toks = [t for t in tokenize(p) if t not in STOP]
            if toks:
                out.append(" ".join(toks))
        return out or [query]


class RAGSystem:
    def __init__(self, docs: dict[str, dict[str, str]], seed: int = 42):
        self.docs = docs
        self.index = InvertedIndex()
        for did, d in docs.items():
            self.index.add(did, tokenize(d["text"]))
        self.bm25 = BM25(self.index, k1=1.5, b=0.75)
        self.dense = DenseRetriever(dim=64, seed=seed)
        for did, d in docs.items():
            self.dense.add(did, tokenize(d["text"]))
        self.rewriter = QueryRewriter()

    def retrieve(self, query: str, topk: int = 2) -> list[str]:
        toks = tokenize(query)
        s = self.bm25.rank(toks, topk=8)
        d = self.dense.rank(toks, topk=8)
        fused = hybrid_rrf(s, d, k=60)
        return [doc for doc, _ in fused[:topk]]

    def answer(self, query: str, topk: int = 2) -> dict[str, Any]:
        qkeys = key_tokens(query)
        doc_ids = self.retrieve(query, topk=topk)
        chosen: list[tuple[str, str]] = []
        for did in doc_ids:
            sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", self.docs[did]["text"]) if s.strip()]
            best = max(sents, key=lambda s: len(key_tokens(s) & qkeys), default="")
            if best and key_tokens(best) & qkeys:
                chosen.append((did, best))
        if not chosen:
            return {"answer": "Insufficient evidence in retrieved passages.", "citations": [],
                    "retrieved": doc_ids, "answerable_by_system": False}
        text = " ".join(f"{sent.rstrip('.')} [{did}]." for did, sent in chosen)
        return {"answer": text, "citations": [d for d, _ in chosen], "retrieved": doc_ids,
                "answerable_by_system": True}


class FaithfulnessJudge:
    """命题级近似判定：抽取式句子需被其引用片段中的词项支撑。"""

    CITE = re.compile(r"\[(d\d+)\]")

    def check(self, answer: str, passages: dict[str, str]) -> dict[str, Any]:
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", answer.strip()) if s.strip()]
        if not sents:
            return {"faithfulness": 0.0, "supported": 0, "total": 0, "wrong_citations": []}
        supported, wrong = 0, []
        for sent in sents:
            cites = self.CITE.findall(sent)
            body = key_tokens(self.CITE.sub("", sent))
            ok = False
            for cid in cites:
                if cid in passages and body & key_tokens(passages[cid]):
                    ok = True
                else:
                    wrong.append(cid)
            supported += int(ok)
        return {"faithfulness": supported / len(sents), "supported": supported,
                "total": len(sents), "wrong_citations": wrong}


class CitationAligner:
    CITE = re.compile(r"\[(d\d+)\]")

    def align(self, answer: str, passages: dict[str, str], query: str = "") -> dict[str, Any]:
        total = valid = 0
        for sent in re.split(r"(?<=[.!?])\s+", answer.strip()):
            cites = self.CITE.findall(sent)
            body = key_tokens(self.CITE.sub("", sent))
            for cid in cites:
                total += 1
                if cid in passages and (body & key_tokens(passages[cid]) or key_tokens(query) & key_tokens(passages[cid])):
                    valid += 1
        return {"citations_total": total, "citations_valid": valid,
                "alignment_rate": valid / total if total else None}


def coverage(answer: str, required_propositions: Sequence[str]) -> float:
    """问题命题（关键词）被答案覆盖的比例。"""
    if not required_propositions:
        return 1.0
    atoks = key_tokens(answer)
    return sum(1 for p in required_propositions if key_tokens(p) <= atoks or p.lower() in answer.lower()) / len(required_propositions)