"""
document_loader.py
Loads heterogeneous factory documents (PDF manuals with text/tables/images/
formulas, CSV machine logs / repair history / sensor alerts, Markdown SOPs)
into a common intermediate representation:

    RawElement(doc_id, doc_type, page_or_row, element_type, content, metadata)

element_type is one of: "text", "table", "image_caption", "row"

This keeps tables and formulas as distinct, clearly-marked elements so the
chunker downstream can treat them specially instead of shredding them into
meaningless fragments.
"""

import os
import csv
import json
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any

import fitz          # PyMuPDF -> text + images per page
import pdfplumber     # -> table extraction


@dataclass
class RawElement:
    doc_id: str
    doc_type: str            # "manual" | "log" | "repair_history" | "sensor_alert" | "sop"
    source_file: str
    location: str             # e.g. "page 2" or "row 14"
    element_type: str         # "text" | "table" | "image_caption" | "row"
    content: str
    metadata: Dict[str, Any] = field(default_factory=dict)


def _table_to_markdown(table_rows: List[List[str]]) -> str:
    """Serialize an extracted table into Markdown so its structure survives
    chunking and embedding (dense embedders handle markdown tables far better
    than raw whitespace-mangled text)."""
    if not table_rows:
        return ""
    clean_rows = [[(c or "").strip() for c in row] for row in table_rows]
    header, body = clean_rows[0], clean_rows[1:]
    md = "| " + " | ".join(header) + " |\n"
    md += "|" + "|".join(["---"] * len(header)) + "|\n"
    for row in body:
        row = row + [""] * (len(header) - len(row))
        md += "| " + " | ".join(row) + " |\n"
    return md


def load_pdf_manual(path: str, doc_id: str) -> List[RawElement]:
    """Extract text, tables, and image regions from a PDF maintenance manual.
    - Body text -> "text" elements (kept per-page to preserve section context)
    - Tables (alarm codes, PM schedules, torque specs) -> "table" elements,
      serialized to Markdown so structure is preserved for the embedder/LLM.
    - Embedded figures/diagrams -> "image_caption" elements (we extract any
      nearby caption text; in a production system this is where you'd run a
      vision-captioning model or OCR over the raster image itself).
    """
    elements: List[RawElement] = []
    fitz_doc = fitz.open(path)

    with pdfplumber.open(path) as pdf:
        for page_num, (fpage, ppage) in enumerate(zip(fitz_doc, pdf.pages), start=1):
            page_text = fpage.get_text("text").strip()
            if page_text:
                elements.append(RawElement(
                    doc_id=doc_id, doc_type="manual", source_file=os.path.basename(path),
                    location=f"page {page_num}", element_type="text",
                    content=page_text,
                    metadata={"page": page_num}
                ))

            tables = ppage.extract_tables()
            for t_idx, table in enumerate(tables):
                md_table = _table_to_markdown(table)
                if md_table.strip():
                    elements.append(RawElement(
                        doc_id=doc_id, doc_type="manual", source_file=os.path.basename(path),
                        location=f"page {page_num}, table {t_idx+1}", element_type="table",
                        content=md_table,
                        metadata={"page": page_num, "table_index": t_idx}
                    ))

            # image / figure regions -> captured as structured placeholders.
            # We look for lines mentioning "Fig" in the page text as a caption
            # proxy (simple heuristic; swap for a real vision captioner in prod).
            for line in page_text.splitlines():
                if line.strip().lower().startswith("fig"):
                    elements.append(RawElement(
                        doc_id=doc_id, doc_type="manual", source_file=os.path.basename(path),
                        location=f"page {page_num}, figure", element_type="image_caption",
                        content=f"[FIGURE] {line.strip()}",
                        metadata={"page": page_num}
                    ))
    fitz_doc.close()
    return elements


def load_csv_records(path: str, doc_id: str, doc_type: str, template: str) -> List[RawElement]:
    """Turn each CSV row into one RawElement whose content is a natural-language
    sentence built from a template (so BM25 and dense embedding both see
    readable text rather than raw comma-separated values)."""
    elements: List[RawElement] = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            try:
                sentence = template.format(**row)
            except KeyError:
                sentence = " | ".join(f"{k}: {v}" for k, v in row.items())
            elements.append(RawElement(
                doc_id=doc_id, doc_type=doc_type, source_file=os.path.basename(path),
                location=f"row {i+1}", element_type="row",
                content=sentence,
                metadata=dict(row)
            ))
    return elements


def load_markdown_sop(path: str, doc_id: str) -> List[RawElement]:
    """Load an SOP markdown file, splitting on ## section headers so each
    section becomes its own element with the header retained for context."""
    elements: List[RawElement] = []
    with open(path, encoding="utf-8") as f:
        text = f.read()

    sections, current_header, current_lines = [], "Preamble", []
    for line in text.splitlines():
        if line.strip().startswith("## "):
            if current_lines:
                sections.append((current_header, "\n".join(current_lines).strip()))
            current_header = line.strip("# ").strip()
            current_lines = [line]
        else:
            current_lines.append(line)
    if current_lines:
        sections.append((current_header, "\n".join(current_lines).strip()))

    for idx, (header, body) in enumerate(sections):
        if body.strip():
            elements.append(RawElement(
                doc_id=doc_id, doc_type="sop", source_file=os.path.basename(path),
                location=f"section: {header}", element_type="text",
                content=body,
                metadata={"section": header}
            ))
    return elements


def load_all_documents(sample_docs_dir: str) -> List[RawElement]:
    """Discovers and loads every known document in sample_docs_dir into a
    single flat list of RawElement, tagged with the source category so
    retrieval results can cite exactly which document type they came from
    (manual / repair history / sensor alerts / logs / SOP)."""
    all_elements: List[RawElement] = []

    manual_path = os.path.join(sample_docs_dir, "maintenance_manual.pdf")
    if os.path.exists(manual_path):
        all_elements += load_pdf_manual(manual_path, doc_id="manual_vmc850")

    logs_path = os.path.join(sample_docs_dir, "machine_logs.csv")
    if os.path.exists(logs_path):
        all_elements += load_csv_records(
            logs_path, doc_id="machine_logs", doc_type="log",
            template=("On {timestamp}, machine {machine_id} logged event type '{event_type}'"
                       " (code: {code}): {message}")
        )

    repair_path = os.path.join(sample_docs_dir, "repair_history.csv")
    if os.path.exists(repair_path):
        all_elements += load_csv_records(
            repair_path, doc_id="repair_history", doc_type="repair_history",
            template=("Work order {work_order} for machine {machine_id}, opened {date_opened} "
                      "closed {date_closed}. Reported symptom: {reported_symptom} (alarm code "
                      "{alarm_code}). Root cause: {root_cause}. Resolution: {resolution}. "
                      "Parts used: {parts_used}. Technician: {technician}. "
                      "Downtime: {downtime_hours} hours.")
        )

    sensor_path = os.path.join(sample_docs_dir, "sensor_alerts.csv")
    if os.path.exists(sensor_path):
        all_elements += load_csv_records(
            sensor_path, doc_id="sensor_alerts", doc_type="sensor_alert",
            template=("Sensor alert on {timestamp} for machine {machine_id}: sensor "
                      "'{sensor}' read {reading_value} {unit} (threshold {threshold}), "
                      "severity {severity}. Notes: {notes}")
        )

    for fname in sorted(os.listdir(sample_docs_dir)):
        if fname.startswith("sop_") and fname.endswith(".md"):
            all_elements += load_markdown_sop(
                os.path.join(sample_docs_dir, fname), doc_id=fname.replace(".md", "")
            )

    return all_elements


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from src import config
    els = load_all_documents(config.SAMPLE_DOCS_DIR)
    print(f"Loaded {len(els)} raw elements")
    by_type = {}
    for e in els:
        by_type[e.doc_type] = by_type.get(e.doc_type, 0) + 1
    print(by_type)
