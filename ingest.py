"""
ingest.py
End-to-end offline ingestion pipeline:
  sample_docs/  -->  document_loader  -->  chunking  -->  embeddings
                -->  FAISS vector index + BM25 sparse index (both saved to disk)

Run this once (and again any time source documents change):
    PYTHONPATH=. python3 src/ingest.py
"""

import json
import dataclasses
from src import config
from src.document_loader import load_all_documents
from src.chunking import chunk_elements
from src.embeddings import get_embedding_backend, TfidfFallbackBackend
from src.vector_store import VectorStore
from src.bm25_index import BM25Index


def run_ingestion():
    print("== Step 1/4: Loading source documents ==")
    elements = load_all_documents(config.SAMPLE_DOCS_DIR)
    print(f"Loaded {len(elements)} raw elements from sample_docs/")

    print("== Step 2/4: Chunking (content-aware: tables/formulas kept atomic) ==")
    chunks = chunk_elements(elements)
    print(f"Produced {len(chunks)} chunks")

    chunk_dicts = [dataclasses.asdict(c) for c in chunks]
    with open(config.CHUNKS_JSONL, "w", encoding="utf-8") as f:
        for c in chunk_dicts:
            f.write(json.dumps(c) + "\n")

    print("== Step 3/4: Embedding chunks (dense vectors) ==")
    embedder = get_embedding_backend()
    texts = [c["text"] for c in chunk_dicts]
    vectors = embedder.embed(texts)

    vector_store = VectorStore(dim=embedder.dim)
    vector_store.add(vectors, chunk_dicts)
    vector_store.save(config.VECTOR_DB_DIR)
    if isinstance(embedder, TfidfFallbackBackend):
        embedder.save(config.VECTOR_DB_DIR + "/tfidf_backend.pkl")
    print(f"Saved FAISS index -> {config.VECTOR_DB_DIR}")

    print("== Step 4/4: Building BM25 sparse index ==")
    bm25 = BM25Index()
    bm25.build(chunk_dicts)
    bm25.save(config.BM25_DIR)
    print(f"Saved BM25 index -> {config.BM25_DIR}")

    print("\nIngestion complete. You can now run: PYTHONPATH=. python3 src/app.py")


if __name__ == "__main__":
    run_ingestion()
