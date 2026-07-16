"""
config.py
Central configuration for the Manufacturing Knowledge Assistant RAG pipeline.
No paid APIs are used anywhere in this project:
  - Embeddings: local sentence-transformers model (falls back to a fully
    offline TF-IDF embedder if no internet is available to fetch the model).
  - Generation: local LLM via Ollama (free, runs on your machine) with an
    extractive fallback if Ollama is not installed/running.
  - Vector search: FAISS (local, free).
  - Sparse search: BM25 via rank_bm25 (local, free).
"""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_DOCS_DIR = os.path.join(os.path.dirname(BASE_DIR), "sample_docs")
DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
VECTOR_DB_DIR = os.path.join(DATA_DIR, "vector_db")
BM25_DIR = os.path.join(DATA_DIR, "bm25_index")
CHUNKS_JSONL = os.path.join(DATA_DIR, "chunks.jsonl")

os.makedirs(VECTOR_DB_DIR, exist_ok=True)
os.makedirs(BM25_DIR, exist_ok=True)

# ---------------- Chunking ----------------
CHUNK_SIZE_TOKENS = 220        # approx tokens per text chunk
CHUNK_OVERLAP_TOKENS = 40      # overlap between consecutive chunks
MIN_CHUNK_CHARS = 30           # discard near-empty chunks

# ---------------- Embeddings ----------------
# Free, local, open-source sentence embedding model (~80MB, downloaded once
# from HuggingFace the first time you run this on a machine with internet).
EMBEDDING_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIM_ST = 384  # dimension of the above model

# If the ST model can't be loaded (no internet / offline sandbox), fall back
# to a deterministic local TF-IDF-based dense embedding so the system still
# runs end-to-end with zero external calls.
TFIDF_FALLBACK_DIM = 384

# ---------------- Retrieval ----------------
TOP_K_DENSE = 8
TOP_K_SPARSE = 8
TOP_K_FINAL = 6            # final number of chunks passed to the LLM
RRF_K = 60                 # reciprocal rank fusion constant (standard default)

# hybrid weighting (used only for the optional weighted-score fusion variant;
# RRF itself is rank-based and does not need these, kept here for experimentation)
DENSE_WEIGHT = 0.5
SPARSE_WEIGHT = 0.5

# ---------------- Generation (local LLM) ----------------
# Uses Ollama (https://ollama.com) if installed & running locally - 100% free,
# no API key, no data leaves the machine. Example free models: "llama3.2",
# "phi3", "qwen2.5". If Ollama isn't available, the pipeline automatically
# falls back to a structured extractive answer built directly from retrieved
# chunks (still fully functional, just without free-form LLM prose).
OLLAMA_MODEL = "llama3.2"
OLLAMA_HOST = "http://localhost:11434"
GENERATION_TIMEOUT_SECONDS = 60
