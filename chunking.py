"""
chunking.py
Content-aware chunking:
  - "table" and "image_caption" elements are kept as ONE chunk each, never
    split — splitting a table mid-row or a formula mid-line destroys meaning.
  - "row" elements (already one CSV record = one atomic fact) are kept whole,
    lightly batched only if extremely short.
  - "text" elements (manual prose, SOP sections) are split with a recursive,
    overlap-aware splitter so long sections don't blow past the embedder's
    effective context, while still preserving sentence boundaries.

Every chunk carries full provenance (doc_type, source_file, location) so the
final answer can cite exactly where each fact came from.
"""

import re
import uuid
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any

from src.document_loader import RawElement
from src import config


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    doc_type: str
    source_file: str
    location: str
    element_type: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


def _approx_token_count(s: str) -> int:
    # cheap approximation (whitespace split); avoids pulling in a tokenizer dep
    return max(1, len(s.split()))


def _split_into_sentences(text: str) -> List[str]:
    # simple sentence splitter tuned for manual/SOP prose (handles bullet
    # lines and numbered steps as their own "sentences" too)
    text = text.strip()
    if not text:
        return []
    parts = re.split(r'(?<=[.!?])\s+(?=[A-Z0-9])|\n+', text)
    return [p.strip() for p in parts if p.strip()]


def _recursive_text_chunk(text: str, max_tokens: int, overlap_tokens: int) -> List[str]:
    sentences = _split_into_sentences(text)
    if not sentences:
        return []

    chunks, current, current_len = [], [], 0
    for sent in sentences:
        sent_len = _approx_token_count(sent)
        if current and current_len + sent_len > max_tokens:
            chunks.append(" ".join(current))
            # build overlap: keep trailing sentences worth ~overlap_tokens
            overlap_sents, overlap_len = [], 0
            for s in reversed(current):
                overlap_sents.insert(0, s)
                overlap_len += _approx_token_count(s)
                if overlap_len >= overlap_tokens:
                    break
            current, current_len = list(overlap_sents), overlap_len
        current.append(sent)
        current_len += sent_len
    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_elements(elements: List[RawElement]) -> List[Chunk]:
    chunks: List[Chunk] = []

    for el in elements:
        if el.element_type in ("table", "image_caption"):
            # keep tables/figures/formulas atomic - never split
            if len(el.content.strip()) < config.MIN_CHUNK_CHARS:
                continue
            chunks.append(Chunk(
                chunk_id=str(uuid.uuid4()), doc_id=el.doc_id, doc_type=el.doc_type,
                source_file=el.source_file, location=el.location,
                element_type=el.element_type, text=el.content, metadata=el.metadata
            ))

        elif el.element_type == "row":
            if len(el.content.strip()) < config.MIN_CHUNK_CHARS:
                continue
            chunks.append(Chunk(
                chunk_id=str(uuid.uuid4()), doc_id=el.doc_id, doc_type=el.doc_type,
                source_file=el.source_file, location=el.location,
                element_type=el.element_type, text=el.content, metadata=el.metadata
            ))

        elif el.element_type == "text":
            pieces = _recursive_text_chunk(
                el.content, config.CHUNK_SIZE_TOKENS, config.CHUNK_OVERLAP_TOKENS
            )
            for i, piece in enumerate(pieces):
                if len(piece.strip()) < config.MIN_CHUNK_CHARS:
                    continue
                chunks.append(Chunk(
                    chunk_id=str(uuid.uuid4()), doc_id=el.doc_id, doc_type=el.doc_type,
                    source_file=el.source_file,
                    location=f"{el.location} (part {i+1}/{len(pieces)})" if len(pieces) > 1 else el.location,
                    element_type="text", text=piece,
                    metadata=el.metadata
                ))
        else:
            # unknown type - keep as-is defensively
            chunks.append(Chunk(
                chunk_id=str(uuid.uuid4()), doc_id=el.doc_id, doc_type=el.doc_type,
                source_file=el.source_file, location=el.location,
                element_type=el.element_type, text=el.content, metadata=el.metadata
            ))

    return chunks


if __name__ == "__main__":
    from src.document_loader import load_all_documents
    els = load_all_documents(config.SAMPLE_DOCS_DIR)
    chs = chunk_elements(els)
    print(f"{len(els)} raw elements -> {len(chs)} chunks")
    for c in chs[:5]:
        print("---")
        print(c.doc_type, c.location, c.element_type)
        print(c.text[:150])
