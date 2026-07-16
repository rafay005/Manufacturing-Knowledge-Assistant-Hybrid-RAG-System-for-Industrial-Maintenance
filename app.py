"""
app.py
Simple command-line interface for the AI Manufacturing Knowledge Assistant.

Usage:
    PYTHONPATH=. python3 src/app.py
    PYTHONPATH=. python3 src/app.py "Machine VMC-850-07 stopped. Possible causes?"
"""

import sys
from src.rag_pipeline import RAGPipeline


BANNER = """
==================================================================
  AI Manufacturing Knowledge Assistant  -  VMC-850 CNC Machining Center
  Retrieves from: Maintenance Manual | Repair History | Machine Logs
                   | Sensor Alerts | Employee SOPs
  Hybrid Search (FAISS dense + BM25 sparse) with Reciprocal Rank Fusion
==================================================================
"""


def print_result(result: dict):
    print("\n" + "=" * 70)
    print(f"QUESTION: {result['query']}")
    print(f"(generation mode: {result['generation_mode']})")
    print("-" * 70)
    print(result["answer"])
    print("-" * 70)
    print("RETRIEVED SOURCES (hybrid search + reciprocal rank fusion):")
    for s in result["sources"]:
        print(f"  - [{s['doc_type']}] {s['source_file']} :: {s['location']} "
              f"(fusion score {s['fusion_score']})")
    print("=" * 70 + "\n")


def main():
    print(BANNER)
    pipeline = RAGPipeline()

    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        result = pipeline.answer(query)
        print_result(result)
        return

    print("Type a question (e.g. 'Machine VMC-850-07 stopped. Possible causes?')")
    print("Type 'exit' to quit.\n")
    while True:
        try:
            query = input("Engineer > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not query:
            continue
        if query.lower() in ("exit", "quit"):
            break
        result = pipeline.answer(query)
        print_result(result)


if __name__ == "__main__":
    main()
