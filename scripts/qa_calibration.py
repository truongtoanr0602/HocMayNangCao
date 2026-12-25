"""Prepare a separate P1/P2 challenge set and sweep reviewed gate decisions. No test access."""
import argparse
from collections import Counter
from dataclasses import replace
from pathlib import Path

from evaluation.answer_eval import ratio
from legal_kg.ask import Retriever
from legal_kg.prompt_loader import user_input
from legal_kg.security_guard import prepare as prepare_question
from legal_kg.llm_client import Gemini
from legal_kg.models import fingerprint
from legal_kg.qa_answer import ASSESS, DECISION, _decisions
from legal_kg.qa_index import Index, Settings, read
from legal_kg.qa_retrieval import retrieve
from legal_kg.retrieval_eval import read_jsonl, write_json

CASES = Path("evaluation/qa_calibration.jsonl")
ACTIONS = ("allow", "clarify", "refuse")


def prepare(cfg, out, gemini=False):
    if out.exists() or cfg.answer_threshold is not None:
        raise ValueError("Use a new output directory and an uncalibrated configuration")
    index = Index.load(cfg)
    client = Gemini(cfg) if gemini else None
    encoder = Retriever(cfg.model, Path("output/kg/embedding_benchmark"), "cpu")
    if encoder.snapshot != index.snapshot:
        raise ValueError("Snapshot mismatch")
    cases = read_jsonl(CASES)
    records, reviews = {}, []
    for case in cases:
        qid, question = case["question_id"], case["question"]
        prepared = prepare_question(question, client)
        if prepared.guard.stopped:
            raise ValueError(f"{qid}: security guard stopped calibration")
        question = prepared.guard.question
        r = retrieve(index, question, encoder.encode(question), cfg, trace=False, issues=prepared.issues)
        items = r["context"]["items"]
        issues = {i["issue_id"]: i["text"] for i in r["gate"]["issues"]}
        decisions = None
        if client and items:
            payload = user_input(question, r["gate"]["issues"], items)
            reply = client.ask("gate", ASSESS, payload, DECISION)
            decisions = _decisions(r, reply, {i["id"]: i for i in items})
        elif client:
            decisions = {k: {"action": "refuse", "score": 0.} for k in issues}
        records[qid] = {"issues": issues, "decisions": decisions, "sources": items}
        reviews.append({"question_id": qid, "question": question, "issues": issues, "sources": items,
                        "expected": dict.fromkeys(issues), "reviewer": "", "reviewed": False})
    run = {"cases_hash": fingerprint(cases), "index": index.identity, "settings": cfg.to_dict(),
           "model": client.model if client else None, "calls": client.calls if client else [], "records": records}
    write_json(out / "run.json", run)
    write_json(out / "review.template.json", {"run_hash": fingerprint(run), "reviews": reviews})


def status(actions):
    if set(actions) == {"allow"}:
        return "full"
    if "allow" in actions:
        return "partial"
    return "clarify" if "clarify" in actions else "refuse"


def sweep(records, reviews):
    reviewed, seen = [], set()
    for row in reviews:
        qid = row["question_id"]
        if qid in seen or qid not in records:
            raise ValueError("Unknown or duplicate review")
        seen.add(qid)
        if row.get("reviewed") is not True:
            continue
        expected, data = row["expected"], records[qid]
        if (not str(row.get("reviewer") or "").strip() or not expected
                or not data["decisions"] or set(expected) != set(data["decisions"])
                or any(v not in ACTIONS for v in expected.values())):
            raise ValueError("Missing label, reviewer or Gemini decision")
        reviewed.append((expected, data["decisions"]))
    if not reviewed:
        raise ValueError("No reviewed cases")
    points = {0., 1.} | {v["score"] for _, decisions in reviewed for v in decisions.values()}
    curve = []
    for t in sorted(points):
        counts = Counter()
        for labels, decisions in reviewed:
            actions = {k: "refuse" if d["action"] == "allow" and d["score"] < t else d["action"]
                       for k, d in decisions.items()}
            actual, expected = status(actions.values()), status(labels.values())
            counts[actual] += 1
            counts["exact"] += actions == labels
            counts["positive"] += expected == "full"
            counts["negative"] += expected == "refuse"
            counts["false_refusal"] += expected == "full" and actual == "refuse"
            counts["false_answer"] += expected == "refuse" and actual in ("full", "partial")
            counts["wrong_partial"] += actual == "partial" and actions != labels
            counts["unsupported"] += any(v == "allow" and labels[k] != v for k, v in actions.items())
        curve.append({"threshold": t, **{k: counts[k] for k in ("full", "partial", "clarify", "refuse")},
                      "exact_actions": ratio(counts["exact"], len(reviewed)),
                      "false_answer": ratio(counts["false_answer"], counts["negative"]),
                      "false_refusal": ratio(counts["false_refusal"], counts["positive"]),
                      "wrong_partial": ratio(counts["wrong_partial"], counts["partial"]),
                      "unsupported": ratio(counts["unsupported"], counts["full"] + counts["partial"])})
    return {"reviewed": len(reviewed), "pending": len(records)-len(reviewed), "curve": curve}


def score(path):
    run, review, cases = read(path.parent / "run.json"), read(path), read_jsonl(CASES)
    if not run["model"] or review["run_hash"] != fingerprint(run) or run["cases_hash"] != fingerprint(cases):
        raise ValueError("Gemini run required with matching cases and reviews")
    for row in review["reviews"]:
        record = run["records"][row["question_id"]]
        if any(row[k] != record[k] for k in ("issues", "sources")):
            raise ValueError("The reviewed sources or issues do not match the run")
        if not any(row["question_id"] == c["question_id"] and row["question"] == c["question"] for c in cases):
            raise ValueError("Question mismatch")
    write_json(path.parent / "curve.json", {"run_hash": review["run_hash"], "review_hash": fingerprint(review),
               "selected_threshold": None, **sweep(run["records"], review["reviews"])})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pipeline", choices=["p1", "p2"], default="p1")
    parser.add_argument("--output", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--gemini", action="store_true", help="Classify, decompose and assess each case")
    mode.add_argument("--review", type=Path)
    args = parser.parse_args()
    if args.review:
        score(args.review)
    else:
        variant = {"p1": "A", "p2": "B"}[args.pipeline]
        directory = args.output or Path("output/kg/ask/calibration") / variant / ("gemini" if args.gemini else "offline")
        prepare(replace(Settings.load(), variant=variant), directory, args.gemini)
