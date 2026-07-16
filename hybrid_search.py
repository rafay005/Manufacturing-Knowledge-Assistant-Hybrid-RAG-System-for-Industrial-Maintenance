"""
hybrid_search.py
Combines dense (FAISS/embedding) search and sparse (BM25) search using
Reciprocal Rank Fusion (RRF) — the standard, parameter-light way to merge
two ranked lists without needing their raw scores to be on the same scale
(cosine similarity and BM25 scores are NOT directly comparable, which is
why naive score-averaging is the wrong approach here).

RRF formula for a document d:
    RRF_score(d) = sum over each ranker r of  1 / (k + rank_r(d))
where rank_r(d) is the 1-indexed rank of d in ranker r's result list, and k
is a small constant (commonly 60) that dampens the influence of very top
ranks so one ranker can't completely dominate.
"""

from typing import List, Dict, Tuple
from src import config
from src.vector_store import VectorStore
from src.bm25_index import BM25Index
from src.embeddings import EmbeddingBackend


def _chunk_key(chunk: dict) -> str:
    return chunk["chunk_id"]


def reciprocal_rank_fusion(
    ranked_lists: List[List[dict]], k: int = config.RRF_K
) -> List[Tuple[dict, float]]:
    scores: Dict[str, float] = {}
    chunk_lookup: Dict[str, dict] = {}

    for ranked_list in ranked_lists:
        for rank, chunk in enumerate(ranked_list, start=1):
            key = _chunk_key(chunk)
            chunk_lookup[key] = chunk
            scores[key] = scores.get(key, 0.0) + 1.0 / (k + rank)

    fused = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    return [(chunk_lookup[key], score) for key, score in fused]


class HybridSearcher:
    def __init__(self, vector_store: VectorStore, bm25_index: BM25Index, embedder: EmbeddingBackend):
        self.vector_store = vector_store
        self.bm25_index = bm25_index
        self.embedder = embedder

    def search(self, query: str, top_k_dense: int = config.TOP_K_DENSE,
               top_k_sparse: int = config.TOP_K_SPARSE,
               top_k_final: int = config.TOP_K_FINAL) -> List[Tuple[dict, float]]:

        # ---- Dense (semantic) retrieval ----
        q_vec = self.embedder.embed([query])[0]
        dense_hits = self.vector_store.search(q_vec, top_k_dense)
        dense_ranked = [chunk for chunk, _score in dense_hits]

        # ---- Sparse (lexical / exact-match) retrieval ----
        sparse_hits = self.bm25_index.search(query, top_k_sparse)
        sparse_ranked = [chunk for chunk, _score in sparse_hits]

        # ---- Reciprocal Rank Fusion ----
        fused = reciprocal_rank_fusion([dense_ranked, sparse_ranked])

        return fused[:top_k_final]
