"""Derive rule-R6 edges: a sanction-decree provision that names a Labour Code article's subject.

NĐ 12/2022 often describes the violated duty without citing the article ("không trả hoặc trả không
đủ tiền lương làm thêm giờ"), so no REFERS_TO edge exists. This module matches Labour Code article
titles (the head phrase before the first comma, three or more words) inside the text of NĐ 12
clauses and points. Rules: generic titles are skipped, the longest match wins where matches overlap,
a phrase shared by several articles is used only when it is exactly one article's whole title, and
siblings repeating the same lead-in line are folded into their common unit. Edges are written next
to the graph (never into it), with the snapshot they belong to.

A blind sample is written for review; the reasoner enables R6 only when the reviewed precision is at
least 0.8 (``title_match_status``).

    python -m legal_kg.ontology_derive --sample 50
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import random
import re
import unicodedata

from .kg_expansion import Neighbourhood
from .models import GraphPayload
from .ontology import ONTOLOGY_VERSION
from .query_view import KGTree

LAW_DOCUMENT, SANCTION_DOCUMENT = "doc-01", "doc-08"
MIN_WORDS, MIN_CHARS = 3, 12
GENERIC_TITLES = (
    "giải thích từ ngữ", "phạm vi điều chỉnh", "đối tượng áp dụng", "hiệu lực thi hành", "trách nhiệm thi hành",
    "quyền và nghĩa vụ", "nguyên tắc", "chính sách của nhà nước", "điều khoản chuyển tiếp", "các hành vi bị nghiêm cấm",
)
# Whole phrases that name a definition or a generic activity rather than one specific duty.
GENERIC_PHRASES = {"hợp đồng lao động", "xử lý vi phạm"}
REVIEW_REQUIRED, MIN_PRECISION = 50, 0.8
DERIVED_PATH = Path("output/kg/ontology/derived_edges.jsonl")
REVIEW_PATH = Path("evaluation/ontology_title_match_review.jsonl")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).lower()


def title_phrases(title: str) -> list[str]:
    """The head phrase of an article title (text before the first comma/semicolon), if specific enough.

    Later comma parts are elliptic: in "Tiền lương làm thêm giờ, làm việc vào ban đêm" the second part
    means "tiền lương làm việc vào ban đêm", and on its own it would match unrelated night-work bans.
    """
    title = normalize(" ".join(title.split()))
    if any(generic in title for generic in GENERIC_TITLES):
        return []
    head = re.split(r"[,;]", title)[0].strip(" .:")
    return [head] if len(head.split()) >= MIN_WORDS and len(head) >= MIN_CHARS and head not in GENERIC_PHRASES else []


def phrase_index(graph: GraphPayload) -> dict[str, str]:
    """phrase -> Labour Code article; ambiguous phrases keep only an article whose whole title it is."""
    owners = defaultdict(set)
    whole = {}
    for node in graph.nodes:
        if node.label == "Article" and node.properties["document_id"] == LAW_DOCUMENT:
            phrases = title_phrases(node.properties.get("title", ""))
            for phrase in phrases:
                owners[phrase].add(node.id)
            if len(phrases) == 1 and phrases[0] == normalize(" ".join(node.properties["title"].split())).strip(" .:"):
                whole.setdefault(phrases[0], set()).add(node.id)
    index = {}
    for phrase, articles in owners.items():
        if len(articles) == 1:
            index[phrase] = next(iter(articles))
        elif len(whole.get(phrase, ())) == 1:
            index[phrase] = next(iter(whole[phrase]))
    return index


def find_matches(text: str, index: dict[str, str]) -> list[tuple[int, int, str]]:
    """Non-overlapping (start, end, phrase) matches, longest first; works on the lower-cased text."""
    lowered = normalize(text)
    if len(lowered) != len(text):  # offsets must map back onto the original text
        return []
    found = []
    for phrase in sorted(index, key=len, reverse=True):
        if phrase not in lowered:
            continue
        for match in re.finditer(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", lowered):
            if all(match.end() <= s or match.start() >= e for s, e, _ in found):
                found.append((match.start(), match.end(), phrase))
    return sorted(found)


def derive(graph: GraphPayload, records: dict[str, dict], *, hood=None) -> list[dict]:
    index = phrase_index(graph)
    hood = hood or Neighbourhood(graph)
    labels = {n.id: n.label for n in graph.nodes}
    groups = defaultdict(list)
    for node_id, record in sorted(records.items()):
        if record["document_id"] != SANCTION_DOCUMENT or labels.get(node_id) not in {"Clause", "Point"}:
            continue
        text = unicodedata.normalize("NFC", record["body_text"])
        for start, end, phrase in find_matches(text, index):
            line_start = text.rfind("\n", 0, start) + 1
            line_end = text.find("\n", end)
            quote = text[line_start:line_end if line_end >= 0 else len(text)].strip()
            groups[(index[phrase], text[start:end], quote)].append(node_id)
    titles = {n.id: n.properties.get('title', '') for n in graph.nodes if n.label == 'Article'}
    graph_hash = graph.graph_hash
    edges = []
    for (article, phrase, quote), nodes in sorted(groups.items()):
        target = hood.common_unit(nodes) if len(nodes) > 1 else nodes[0]
        target = target if target is not None and target.startswith(SANCTION_DOCUMENT) else nodes[0]
        edges.append({"source": article, "target": target, "rule": "R6", "phrase": phrase,
                      "evidence_quote": quote, "law_title": titles[article],
                      "snapshot_id": graph.source_hash, "graph_hash": graph_hash,
                      "ontology_version": ONTOLOGY_VERSION})
    unique = {(e["source"], e["target"], e["phrase"]): e for e in edges}
    return [unique[key] for key in sorted(unique)]


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode("utf-8"))
    temporary.replace(path)


def _read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def review_sample(edges: list[dict], graph: GraphPayload, *, size: int, seed: int, existing: list[dict]) -> list[dict]:
    """Blind sample for reviewers; decisions already made for the same edge are kept."""
    tree = KGTree(graph)
    previous = {(r["source"], r["target"], r["phrase"]): r for r in existing}
    sample = random.Random(seed).sample(edges, min(size, len(edges)))
    rows = []
    for edge in sample:
        key = (edge["source"], edge["target"], edge["phrase"])
        old = previous.get(key, {})
        if any(old.get(k) != edge[k] for k in ("evidence_quote", "law_title")):
            old = {}
        rows.append({"source": edge["source"], "target": edge["target"], "phrase": edge["phrase"],
                     "law_address": tree.address(edge["source"]), "law_title": edge["law_title"],
                     "sanction_address": tree.address(edge["target"]), "evidence_quote": edge["evidence_quote"],
                     "decision": old.get("decision"), "note": old.get("note")})
    return rows


def title_match_status(review_path: Path = REVIEW_PATH, *, required: int = REVIEW_REQUIRED,
                       min_precision: float = MIN_PRECISION) -> dict:
    """Whether R6 may be used: enough reviewed sample rows and precision at or above the gate."""
    if not review_path.exists():
        return {"enabled": False, "reason": f"chưa có file duyệt {review_path}"}
    rows = _read_jsonl(review_path)
    if any(r.get("decision") not in (None, "correct", "incorrect") for r in rows):
        raise ValueError("decision must be 'correct', 'incorrect' or null")
    decided = [r for r in rows if r.get("decision")]
    needed = min(required, len(rows))
    if not rows or len(decided) < needed:
        return {"enabled": False, "reviewed": len(decided), "reason": f"mới duyệt {len(decided)}/{needed} mẫu"}
    precision = sum(r["decision"] == "correct" for r in decided) / len(decided)
    enabled = precision >= min_precision
    return {"enabled": enabled, "reviewed": len(decided), "precision": precision,
            "reason": "đạt" if enabled else f"độ chính xác {precision:.2f} < {min_precision}"}


def approved_matches(graph, records, hood, review_path=REVIEW_PATH):
    """Regenerate R6 on this corpus only. Verify distinct, unchanged review items."""
    if not review_path.exists():
        return [], {"enabled": False, "reason": "missing_review"}
    edges = derive(graph, records, hood=hood)
    def key(e):
        return tuple(e[k] for k in ("source", "target", "phrase", "law_title", "evidence_quote"))
    existing = {key(e) for e in edges}
    rows = _read_jsonl(review_path)
    reviewed = {key(r) for r in rows if r.get("decision")}
    if not edges or len(reviewed) < min(REVIEW_REQUIRED, len(edges)) or not reviewed <= existing:
        return [], {"enabled": False, "reason": "review_mismatch"}
    status = title_match_status(review_path)
    if not status["enabled"] or len(reviewed) != status["reviewed"]:
        return [], {**status, "enabled": False}
    excluded = {key(r) for r in rows if r.get("decision") == "incorrect"}
    return [e for e in edges if key(e) not in excluded], status


def load_derived(graph: GraphPayload, path: Path = DERIVED_PATH) -> list[dict]:
    edges = _read_jsonl(path)
    graph_hash = graph.graph_hash
    if any((e["snapshot_id"], e["graph_hash"], e["ontology_version"]) !=
           (graph.source_hash, graph_hash, ONTOLOGY_VERSION) for e in edges):
        raise ValueError(f"{path} belongs to another snapshot or ontology version; rerun legal_kg.ontology_derive")
    return edges


def main(argv=None) -> int:
    import sys
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--graph", type=Path, default=Path("output/kg/structural_graph.json"))
    parser.add_argument("--corpus", type=Path, default=Path("output/kg/embedding_text/node_texts.jsonl"))
    parser.add_argument("--output", type=Path, default=DERIVED_PATH)
    parser.add_argument("--review", type=Path, default=REVIEW_PATH)
    parser.add_argument("--sample", type=int, default=REVIEW_REQUIRED)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args(argv)
    graph = GraphPayload.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    records = {r["node_id"]: r for r in _read_jsonl(args.corpus)}
    if {(r["snapshot_id"], r["graph_hash"]) for r in records.values()} != {(graph.source_hash, graph.graph_hash)}:
        raise SystemExit("Node texts and graph come from different snapshots")
    edges = derive(graph, records)
    _write_jsonl(args.output, edges)
    existing = _read_jsonl(args.review) if args.review.exists() else []
    _write_jsonl(args.review, review_sample(edges, graph, size=args.sample, seed=args.seed, existing=existing))
    print(json.dumps({"edges": len(edges), "articles": len({e["source"] for e in edges}),
                      "review_rows": min(args.sample, len(edges)), **title_match_status(args.review)},
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
