"""
embeddings.py
Free, local embedding backend. No paid API is ever called.

Primary backend: sentence-transformers "all-MiniLM-L6-v2" (open-source,
runs entirely on your own CPU/GPU, only needs internet the first time to
download the ~80MB weights from HuggingFace's free model hub - after that
it is cached locally and works fully offline).

Fallback backend: a deterministic, dependency-light TF-IDF -> fixed-width
dense vector projection. This requires ZERO internet access at all, so the
pipeline still runs end-to-end even on a fully air-gapped machine (this is
what activates automatically inside network-restricted sandboxes). Retrieval
quality is lower than a real sentence embedder, so prefer the ST backend
whenever the machine has normal internet access.
"""

import os
import pickle
import numpy as np
from typing import List

from src import config


class EmbeddingBackend:
    def embed(self, texts: List[str]) -> np.ndarray:
        raise NotImplementedError

    @property
    def dim(self) -> int:
        raise NotImplementedError


class SentenceTransformerBackend(EmbeddingBackend):
    def __init__(self, model_name: str = config.EMBEDDING_MODEL_NAME):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)
        self._dim = self.model.get_sentence_embedding_dimension()

    def embed(self, texts: List[str]) -> np.ndarray:
        vecs = self.model.encode(
            texts, batch_size=32, show_progress_bar=False,
            normalize_embeddings=True, convert_to_numpy=True
        )
        return vecs.astype("float32")

    @property
    def dim(self) -> int:
        return self._dim


class TfidfFallbackBackend(EmbeddingBackend):
    """Fully offline dense embedding: TF-IDF followed by a fixed random
    Gaussian projection (a Johnson-Lindenstrauss style random projection) to
    a constant dimensionality, then L2-normalized. Deterministic given a
    fixed random seed, requires no downloads, no internet, no paid services.
    """
    def __init__(self, out_dim: int = config.TFIDF_FALLBACK_DIM, seed: int = 42):
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizer = TfidfVectorizer(max_features=20000, ngram_range=(1, 2))
        self._out_dim = out_dim
        self._seed = seed
        self._fitted = False
        self._projection = None

    def fit(self, texts: List[str]):
        self.vectorizer.fit(texts)
        vocab_size = len(self.vectorizer.vocabulary_)
        rng = np.random.default_rng(self._seed)
        self._projection = rng.normal(
            loc=0.0, scale=1.0 / np.sqrt(self._out_dim), size=(vocab_size, self._out_dim)
        ).astype("float32")
        self._fitted = True

    def embed(self, texts: List[str]) -> np.ndarray:
        if not self._fitted:
            self.fit(texts)
        sparse = self.vectorizer.transform(texts)
        dense = sparse @ self._projection
        dense = np.asarray(dense, dtype="float32")
        norms = np.linalg.norm(dense, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return dense / norms

    @property
    def dim(self) -> int:
        return self._out_dim

    def save(self, path: str):
        with open(path, "wb") as f:
            pickle.dump({
                "vectorizer": self.vectorizer,
                "projection": self._projection,
                "fitted": self._fitted,
                "out_dim": self._out_dim,
            }, f)

    @classmethod
    def load(cls, path: str) -> "TfidfFallbackBackend":
        with open(path, "rb") as f:
            state = pickle.load(f)
        obj = cls(out_dim=state["out_dim"])
        obj.vectorizer = state["vectorizer"]
        obj._projection = state["projection"]
        obj._fitted = state["fitted"]
        return obj


def get_embedding_backend() -> EmbeddingBackend:
    """Tries the real sentence-transformers model first; if that fails for
    ANY reason (no internet, model not cached, etc.) it transparently falls
    back to the fully offline TF-IDF backend, printing a warning so the user
    knows which mode is active."""
    try:
        backend = SentenceTransformerBackend()
        print(f"[embeddings] Using SentenceTransformer backend "
              f"({config.EMBEDDING_MODEL_NAME}, dim={backend.dim})")
        return backend
    except Exception as e:
        print(f"[embeddings] WARNING: could not load sentence-transformers model "
              f"({e}). Falling back to fully offline TF-IDF embedding backend. "
              f"For best retrieval quality, run this on a machine with internet "
              f"access at least once so the free HuggingFace model can be cached.")
        return TfidfFallbackBackend()


if __name__ == "__main__":
    backend = get_embedding_backend()
    v = backend.embed(["spindle overtemp alarm", "bearing preload fault"])
    print(v.shape)
