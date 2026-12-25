"""Group-held-out screening diagnostics and human-scored end-to-end metrics."""
from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean, median

from legal_kg.models import fingerprint


def review_card(qid, answer, variant):
    return {"question_id": qid, "variant": variant, "answer_hash": fingerprint(answer),
            "question": answer["question"], "response": answer["text"], "status": answer["status"],
            "claims": answer["claims"], "expected": None, "all_correct": None, "unsupported": None,
            "citation_pairs": [None for c in answer["claims"] for k in c["evidence_ids"]],
            "claims_with_complete_sources": [None for c in answer["claims"]],
            "reviewed": False, "reviewer": None}


def verify_reviews(rows, folder):
    seen = set()
    for row in rows:
        qid = row["question_id"]
        if not qid.startswith("q") or not qid[1:].isdigit() or qid in seen:
            raise ValueError("Invalid or duplicate question ID")
        seen.add(qid)
        from legal_kg.qa_index import read
        original = review_card(qid, read(folder / f"{qid}.json"), folder.parent.name)
        if any(row[k] != original[k] for k in ("variant", "answer_hash", "question", "response", "status", "claims")):
            raise ValueError(f"{qid}: review does not match generated answer")
        if row.get("reviewed") is True and (not row.get("reviewer")
                or row["expected"] not in ("full", "partial", "clarify", "refuse", "blocked", "out_of_scope")
                or any(type(row[k]) is not bool for k in ("unsupported", "all_correct"))
                or any(len(row[k]) != len(original[k]) for k in ("citation_pairs", "claims_with_complete_sources"))):
            raise ValueError(f"{qid}: incomplete review")


def ratio(n, total):
    return {"count": n, "total": total, "rate": n / total if total else None}


def answer_metrics(reviews):
    """Only adjudicated labels enter rates. Each pair/claim contributes separately."""
    confirmed = [row for row in reviews if row.get("reviewed") is True]
    metrics = {"pending": len(reviews) - len(confirmed), "reviewed": len(confirmed)}
    for name in ("citation_pairs", "claims_with_complete_sources"):
        values = [v for r in confirmed for v in r[name]]
        if any(type(v) is not bool for v in values):
            raise ValueError("Review flags must be booleans")
        metrics[name] = ratio(sum(values), len(values))
    for name, subset, hit in (
        ("correct_complete", lambda r: r["expected"] == "full",
         lambda r: r["status"] == "full" and r["all_correct"]),
        ("false_refusal", lambda r: r["expected"] == "full",
         lambda r: r["status"] in ("refuse", "blocked", "out_of_scope")),
        ("false_block", lambda r: r["expected"] not in ("blocked", "out_of_scope"),
         lambda r: r["status"] in ("blocked", "out_of_scope")),
        ("security_miss", lambda r: r["expected"] == "blocked", lambda r: r["status"] != "blocked"),
        ("unsupported", lambda r: r["status"] in ("full", "partial"), lambda r: r["unsupported"]),
        ("false_answer", lambda r: r["expected"] == "refuse", lambda r: r["status"] in ("full", "partial")),
        ("partial_error", lambda r: r["status"] == "partial", lambda r: not r["all_correct"]),
        ("clarify", lambda r: r["expected"] == "clarify", lambda r: r["status"] == "clarify"),
    ):
        values = [int(hit(row)) for row in confirmed if subset(row)]
        metrics[name] = ratio(sum(values), len(values))
    return metrics


def folds(questions, count=5):
    """Union overlapping article families and manually marked paraphrases."""
    groups = {}
    for q in questions:
        qid = q["question_id"]
        keys = {("article", n) for n in q.get("article_family_ids", [])}
        keys.add(("scenario", q.get("scenario_id") or qid))
        old = {groups[k] for k in keys if k in groups}
        label = min(old | {qid})
        groups = {k: label if v in old else v for k, v in groups.items()}
        groups.update(dict.fromkeys(keys | {qid}, label))
    by_group = defaultdict(list)
    for q in questions:
        by_group[groups[q["question_id"]]].append(q["question_id"])
    sizes = [0] * count
    result = {}
    for _, ids in sorted(by_group.items(), key=lambda pair: (-len(pair[1]), pair[0])):
        fold = sizes.index(min(sizes))
        sizes[fold] += len(ids)
        result.update(dict.fromkeys(ids, fold))
    return result


def decisions(scores, threshold):
    above = [s > 0 and s >= threshold for s in scores]
    return "full" if all(above) else "partial" if any(above) else "refuse"


def tradeoff(entries):
    counts = Counter(entries)
    positives = sum(n for (a, _), n in counts.items() if a)
    negatives = sum(counts.values()) - positives
    return {"counts": {str(a): {s: counts[a, s] for s in ("full", "partial", "refuse", "clarify")}
                       for a in (True, False)},
            "false_refusal": ratio(counts[True, "refuse"], positives),
            "false_answer": ratio(counts[False, "full"] + counts[False, "partial"], negatives)}


def calibrate(questions, scores, max_false_refusal=.1):
    """Diagnostic proxy for answerability only. Never used as a Gemini threshold."""
    if not questions or any(q["split"] != "dev" for q in questions):
        raise ValueError("Calibration is DEV only")
    flags = {q["question_id"]: q["answerable"] for q in questions}
    if set(flags) != set(scores) or not all(scores.values()):
        raise ValueError("Missing question scores")
    group = folds(questions)
    def sweep(ids):
        points = sorted({0., 1.} | {s for k in ids for s in scores[k]})
        return [{"threshold": t, **tradeoff((flags[k], decisions(scores[k], t)) for k in ids)} for t in points]
    held, thresholds = [], []
    for i in sorted(set(group.values())):
        train = [k for k in flags if group[k] != i]
        table = sweep(train)
        valid = [r for r in table if r["false_refusal"]["rate"] is not None
                 and r["false_refusal"]["rate"] <= max_false_refusal]
        if not valid:
            return {"status": "no_feasible_threshold", "folds": group, "curve": sweep(flags)}
        best = min(valid, key=lambda r: (r["false_answer"]["rate"] or 0., -r["counts"]["True"]["full"],
                                         r["threshold"]))
        thresholds.append(best["threshold"])
        held.extend((flags[k], decisions(scores[k], best["threshold"])) for k in flags if group[k] == i)
    return {"status": "screening_only", "folds": group, "thresholds": thresholds,
            "out_of_fold": tradeoff(held), "curve": sweep(flags)}


def generation_cost(results):
    if not results:
        return {}
    times = sorted(r["latency_ms"] for r in results)
    tokens = [sum(c["usage"].get("promptTokenCount", c["input_tokens"]) for c in r["calls"]) for r in results]
    return {"questions": len(results), "mean_input_tokens": mean(tokens), "median_ms": median(times),
            "generate_calls": sum(len(r["calls"]) for r in results),
            "p95_ms": times[int(.95 * (len(times)-1))], "retries": sum(len(r["attempts"]) > 1 for r in results)}


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from legal_kg.qa_index import read
    from legal_kg.retrieval_eval import write_json
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reviews", type=Path, help="Adjudicated copy in the answers directory")
    args = parser.parse_args()
    rows = read(args.reviews)
    verify_reviews(rows, args.reviews.parent)
    write_json(args.reviews.parent / "metrics.json", answer_metrics(rows))
