"""
webapp.py
Local web front-end for the AI Manufacturing Knowledge Assistant.

Runs entirely on your machine - Flask serves the UI on localhost, and every
query goes through the exact same RAGPipeline used by src/app.py (CLI).
No paid API calls anywhere; no data leaves your machine.

Run:
    PYTHONPATH=. python3 src/webapp.py
Then open:
    http://localhost:5000
"""

import os
import json
import traceback
from flask import Flask, request, jsonify, render_template

from src import config
from src.rag_pipeline import RAGPipeline

app = Flask(
    __name__,
    template_folder=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates"),
    static_folder=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static"),
)

# Load the pipeline once at startup (loading FAISS/BM25 indices per-request
# would be slow and pointless - they're static until you re-run ingest.py).
PIPELINE = None
PIPELINE_ERROR = None
try:
    PIPELINE = RAGPipeline()
except Exception as e:
    PIPELINE_ERROR = str(e)
    print(f"[webapp] WARNING: could not load RAG pipeline: {e}")
    print("[webapp] Did you run `PYTHONPATH=. python3 src/ingest.py` first?")


def _doc_type_counts():
    """Read chunks.jsonl (written by ingest.py) to report how many chunks of
    each document category are currently indexed, for the dashboard header."""
    counts = {}
    if os.path.exists(config.CHUNKS_JSONL):
        with open(config.CHUNKS_JSONL, encoding="utf-8") as f:
            for line in f:
                try:
                    rec = json.loads(line)
                    counts[rec["doc_type"]] = counts.get(rec["doc_type"], 0) + 1
                except Exception:
                    continue
    return counts


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    return jsonify({
        "pipeline_ready": PIPELINE is not None,
        "pipeline_error": PIPELINE_ERROR,
        "doc_type_counts": _doc_type_counts(),
        "embedding_backend": type(PIPELINE.embedder).__name__ if PIPELINE else None,
    })


@app.route("/api/ask", methods=["POST"])
def api_ask():
    if PIPELINE is None:
        return jsonify({
            "error": "The knowledge base isn't built yet. Run "
                     "'PYTHONPATH=. python3 src/ingest.py' in your terminal, "
                     "then restart this server."
        }), 503

    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()
    if not query:
        return jsonify({"error": "Type a question first."}), 400

    try:
        result = PIPELINE.answer(query)
        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"Something went wrong answering that: {e}"}), 500


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("  AI Manufacturing Knowledge Assistant - local web UI")
    print("  Open http://localhost:5000 in your browser")
    print("=" * 60 + "\n")
    app.run(host="127.0.0.1", port=5000, debug=False)
