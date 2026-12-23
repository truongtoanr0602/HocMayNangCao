"""Build exact excerpts and reversible source mappings without using gold labels."""
from __future__ import annotations

import json

from .privacy_filter import redact


def source(row):
    header = row["embedding_text"].split("\n", 3)
    return {"node_id": row["node_id"], "version_id": row["snapshot_id"],
            "text_version": row["embedding_version"], "document": " · ".join(header[:2]),
            "address": header[2].removeprefix("Địa chỉ: "), "file": row["source_file"],
            "lead": row["context_text"], "body": row["body_text"],
            "start": 0, "end": len(row["body_text"]), "source_chunk_ids": row["source_chunk_ids"],
            "source_spans": row["source_spans"], "covers": [row["node_id"]]}


def size(item):
    return len(item["body"]) + len(item["lead"])


def prompt_sources(items):
    return [{k: item[k] for k in ("id", "document", "address", "version_id", "lead", "body")}
            for item in items]


def serialize(items):
    return json.dumps(prompt_sources(items), ensure_ascii=False, separators=(",", ":"))


def pack(order, records, *, max_nodes, max_chars):
    """Keep unique nodes in retrieval order. Count both the body and the lead."""
    packed, reasons = [], {}
    for n in order:
        if n not in records:
            reasons[n] = "missing_text"
            continue
        item = source(records[n])
        if any(p["node_id"] == n for p in packed):
            reasons[n] = "included"
            continue
        if len(packed) >= max_nodes:
            reasons[n] = "node_budget"
            continue
        if size(item) > max_chars - sum(map(size, packed)):
            reasons[n] = "char_budget"
            continue
        packed.append(item)
        reasons[n] = "included"
    return finish(packed, reasons)


def finish(packed, reasons):
    for i, item in enumerate(packed, 1):
        item["id"] = f"E{i:02d}"
    chars = sum(map(size, packed))
    return {"items": packed, "chars": chars, "metadata_chars": len(serialize(packed)) - chars,
            "body_chars": sum(len(p["body"]) for p in packed), "reasons": reasons}


def omit_signatures(context):
    """Remove only two known trailing signature forms. Keep a literal source prefix."""
    changed = []
    for source in context["items"]:
        prefix, sep, footer = source["body"].rpartition("|")
        if not sep or not prefix.strip() or "\n" in footer:
            continue
        masked, kinds = redact(footer.strip())
        if kinds != ("NAME",) or masked not in (
                "CHỦ TỊCH QUỐC HỘI (Đã ký) [NGUOI_1]",
                "TM. CHÍNH PHỦ KT. THỦ TƯỚNG PHÓ THỦ TƯỚNG [NGUOI_1]"):
            continue
        source["body"] = prefix.rstrip()
        source["end"] = source["start"] + len(source["body"])
        changed.append(source["id"])
    if changed:
        context["chars"] = sum(map(size,context["items"]))
        context["body_chars"] = sum(len(s["body"]) for s in context["items"])
        context["metadata_chars"] = len(serialize(context["items"])) - context["chars"]
    return changed
