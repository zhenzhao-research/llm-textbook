"""卷 6 综合项目：可溯源 RAG 问答入口（复用 labs.v06.ch04_rag 的合成语料）。"""
from __future__ import annotations

from llmbook.apps.rag import RAGSystem
from labs.v06.ch04_rag import build_docs, build_questions


class KnowledgeAssistant:
    def __init__(self, seed: int = 42):
        self.system = RAGSystem(build_docs(), seed=seed)
        self.questions = build_questions()

    def ask(self, question: str, topk: int = 2) -> dict:
        return self.system.answer(question, topk=topk)

    def smoke(self) -> dict:
        q = self.questions[0]
        ans = self.ask(q["question"])
        return {"qid": q["qid"], "answer": ans["answer"], "citations": ans["citations"]}


if __name__ == "__main__":
    print(KnowledgeAssistant().smoke())
