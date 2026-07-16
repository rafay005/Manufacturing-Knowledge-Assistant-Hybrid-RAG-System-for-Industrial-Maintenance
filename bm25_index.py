"""
bm25_index.py
Local, free sparse (lexical) search using BM25 via the rank_bm25 package.
This is critical for manufacturing text: exact alarm codes ("SP-118"), part
numbers ("SPB-4471"), and work order IDs ("WO-4588") are things dense
embedders often blur together, while BM25 matches them exactly. Combining
both (hybrid search) is why this pipeline fuses BM25 with FAISS results.
"""

import os
import re
import pickle
from typing import List
from rank_bm25 import BM25Okapi


_TOKEN_RE = re.compile(r"[A-Za-z0-9\-\.]+")


def tokenize(text: str) -> List[str]:
    # lowercase but keep hyphens/dots so codes like "SP-118" and "4.2" survive
    # as single tokens instead of being shattered.
    return [t.lower() for t in _TOKEN_RE.findall(text)]


class BM25Index:
    def __init__(self):
        self.bm25 = None
        self.chunk_meta = []

    def build(self, chunk_dicts: list):
        self.chunk_meta = chunk_dicts
        corpus_tokens = [tokenize(c["text"]) for c in chunk_dicts]
        self.bm25 = BM25Okapi(corpus_tokens)

    def search(self, query: str, top_k: int):
        if self.bm25 is None:
            return []
        scores = self.bm25.get_scores(tokenize(query))
        ranked_idx = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:top_k]
        return [(self.chunk_meta[i], float(scores[i])) for i in ranked_idx if scores[i] > 0]

    def save(self, dir_path: str):
        os.makedirs(dir_path, exist_ok=True)
        with open(os.path.join(dir_path, "bm25.pkl"), "wb") as f:
            pickle.dump({"bm25": self.bm25, "chunk_meta": self.chunk_meta}, f)

    @classmethod
    def load(cls, dir_path: str) -> "BM25Index":
        with open(os.path.join(dir_path, "bm25.pkl"), "rb") as f:
            state = pickle.load(f)
        obj = cls()
        obj.bm25 = state["bm25"]
        obj.chunk_meta = state["chunk_meta"]
        return obj
