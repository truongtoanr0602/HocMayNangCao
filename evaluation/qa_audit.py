"""Validate the frozen source and prepare blind review queues. Never rewrite labels or graph."""
from collections import defaultdict
import json
import re

from legal_kg.models import SEMANTIC_EDGES, fingerprint
from legal_kg.qa_index import read
from legal_kg.context_builder import source
from legal_kg.retrieval_eval import issue_coverage


def graph_review(index, rows):
    chunks = {r["chunk_id"]: r for r in rows}
    docs = {n.id: n.properties for n in index.graph.nodes if n.label == "LegalDocument"}
    by_unit = defaultdict(list)
    for edge in index.graph.edges:
        if edge.type == "HAS_CHUNK":
            by_unit[edge.source].append(edge.target)
    points = []
    for n, ids in by_unit.items():
        if index.nb.labels[n] == "Point" and len(ids) > 1:
            missing = [i for i in ids if chunks[i]["text"].splitlines()[-1] not in index.v1[n]["body_text"]]
            if missing:
                points.append({"node_id": n, "missing_chunks": missing, "status": "pending"})
    flagged = []
    for edge in index.graph.edges:
        if edge.type not in SEMANTIC_EDGES:
            continue
        src, dst = edge.source.split("/")[0], edge.target.split("/")[0]
        for item in json.loads(edge.properties["evidence_json"]):
            row = chunks[item["chunk_id"]]
            quote = item["quote"]
            issues = []
            if row["document_id"] != src:
                issues.append("check_origin_or_passive_direction")
            if src == dst and ";" in row["text"] and "của Bộ luật Lao động" in row["text"] and (
                    "Bộ luật Lao động" not in docs[dst]["title"] and "Điều" in quote):
                issues.append("check_document_scope_in_list")
            if re.search(r"điểm\s+[a-zđ]\s*,\s*điểm\s+", quote, re.I):
                issues.append("check_point_list")
            for number in re.findall(r"\b\d+/\d{4}/[\wĐđ-]+", quote, re.I):
                if number.lower() != docs[dst]["document_number"].lower():
                    issues.append("check_document_number")
            if issues:
                flagged.append({"edge_id": fingerprint([edge.source, edge.type, edge.target]),
                                "source": edge.source, "target": edge.target, "relation": edge.type,
                                "chunk_id": item["chunk_id"], "quote": quote, "flags": sorted(set(issues)),
                                "reviewer": None, "decision": "pending", "reason": None})
    return {"flagged_evidence": flagged, "point_collisions": points, "unresolved": list(index.graph.warnings)}


def blind_pool(questions, report, folder):
    by_q = defaultdict(set)
    for name in report["runs"]:
        for row in read(folder / name / "predictions.json"):
            by_q[row["question_id"]].update(p["node_id"] for p in row["top_nodes"])
            by_q[row["question_id"]].update(row["evidence"])
    rows = []
    for q in questions:
        qid = q["question_id"]
        results = [r["per_question"].get(qid) for r in report["runs"].values()]
        disagreement = len({(r["scores"]["budget5"], tuple(r["context_missing"])) for r in results if r}) > 1
        if (q["type"] in ("multi", "unanswerable") or disagreement
                or int(fingerprint(qid)[:4], 16) % 10 == 0):
            rows.append({"question_id": qid, "question": q["question"], "snapshot_id": q["snapshot_id"],
                         "candidates": sorted(by_q[qid], key=lambda n: fingerprint([qid, n])),
                         "issues": [], "status": "pending", "reviewers": []})
    return rows


def adjudicate(questions, reviews, index, report, folder):
    """Rescore archived passages without injecting reviews into retrieval."""
    originals = {q["question_id"]: q for q in questions}
    approved, seen = {}, set()
    for r in reviews:
        qid = r["question_id"]
        if (qid in seen or qid not in originals or r["snapshot_id"] != index.snapshot[0]
                or r["question"] != originals[qid]["question"]):
            raise ValueError(f"Stale or duplicate review: {qid}")
        seen.add(qid)
        if r["status"] != "approved":
            continue
        if not r["reviewers"] or not r["issues"] or len({d["issue_id"] for d in r["issues"]}) != len(r["issues"]):
            raise ValueError(f"Missing reviewer or invalid issues: {qid}")
        for issue in r["issues"]:
            if not issue["alternatives"] or not all(issue["alternatives"]):
                raise ValueError(f"Empty alternative for {qid}")
            for bundle in issue["alternatives"]:
                for req in bundle:
                    text = index.v1[req["node_id"]]["body_text"]
                    if (req["version_id"] != index.snapshot[0] or not 0 <= req["start"] < req["end"] <= len(text)
                            or text[req["start"]:req["end"]] != req["quote"]):
                        raise ValueError(f"Source mismatch for {qid}")
        approved[qid] = r["issues"]
    output = {"review_hash": fingerprint(reviews), "approved": len(approved), "pending": len(seen)-len(approved),
              "runs": {}}
    for name, run in report["runs"].items():
        version = run.get("context_version") or ("node-text-v2" if run["settings"]["variant"] == "B" else "node-text-v1")
        records = index.v2 if version == "node-text-v2" else index.v1
        predictions = read(folder / name / "predictions.json")
        output["runs"][name] = {
            p["question_id"]: issue_coverage(approved[p["question_id"]], [source(records[n]) for n in p["evidence"]])
            for p in predictions if p["question_id"] in approved}
    return output
