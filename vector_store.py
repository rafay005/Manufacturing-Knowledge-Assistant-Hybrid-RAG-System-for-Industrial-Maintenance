"""
vector_store.py
Local, free dense vector index using FAISS (Facebook AI Similarity Search -
open-source, runs fully on-device, no external calls). Uses inner-product
search over L2-normalized vectors, which is mathematically equivalent to
cosine similarity search.
"""

import os
import json
import pickle
import numpy as np
import faiss

from src import config


class VectorStore:
    def __init__(self, dim: int):
        self.dim = dim
        self.index = faiss.IndexFlatIP(dim)   # exact cosine search via inner product
        self.chunk_meta = []                   # parallel list of Chunk dicts

    def add(self, vectors: np.ndarray, chunk_dicts: list):
        assert vectors.shape[0] == len(chunk_dicts)
        self.index.add(vectors)
        self.chunk_meta.extend(chunk_dicts)

    def search(self, query_vector: np.ndarray, top_k: int):
        query_vector = query_vector.reshape(1, -1).astype("float32")
        scores, idxs = self.index.search(query_vector, top_k)
        results = []
        for score, idx in zip(scores[0], idxs[0]):
            if idx == -1:
                continue
            results.append((self.chunk_meta[idx], float(score)))
        return results

    def save(self, dir_path: str):
        os.makedirs(dir_path, exist_ok=True)
        faiss.write_index(self.index, os.path.join(dir_path, "index.faiss"))
        with open(os.path.join(dir_path, "meta.pkl"), "wb") as f:
            pickle.dump({"dim": self.dim, "chunk_meta": self.chunk_meta}, f)

    @classmethod
    def load(cls, dir_path: str) -> "VectorStore":
        with open(os.path.join(dir_path, "meta.pkl"), "rb") as f:
            state = pickle.load(f)
        store = cls(dim=state["dim"])
        store.index = faiss.read_index(os.path.join(dir_path, "index.faiss"))
        store.chunk_meta = state["chunk_meta"]
        return store
