"""Recompute P1/P2 retrieval metrics on the locked DEV split, using cached vectors."""
from collections import Counter
import json
from dataclasses import replace
from math import ceil
from statistics import mean, median

from legal_kg import retrieval_eval as ev
from legal_kg.qa_index import Index, Settings, VARIANTS
from legal_kg.qa_retrieval import retrieve
from legal_kg.models import fingerprint
from .answer_eval import ratio
from .qa_audit import blind_pool
from .study import BASE, dev, save


def graph_counts(result):
    """Count distinct nodes, before the candidate limit, folding or source budget."""
    nodes = set(result["union"])
    removed = set(result["pruned"])
    if not removed <= nodes:
        raise ValueError("Pruning removed a node outside the retrieved set")
    routes = result.get("inference", {}).get("evidence", {})
    return {"retrieved_nodes": len(nodes), "pruned_nodes": len(removed),
            "retained_nodes": len(nodes - removed), "candidate_nodes": len(result["candidates"]),
            "sources": len(result["context"]["items"]),
            "max_evidence_hop": max(map(len, routes.values()), default=0)}


def summarize(questions, results):
    if set(results) != {q["question_id"] for q in questions} or len(results) != len(questions):
        raise ValueError("Expected exactly one run per question")
    counts = {qid: graph_counts(r) for qid, r in results.items()}
    reached = sum(c["retrieved_nodes"] for c in counts.values())
    removed = sum(c["pruned_nodes"] for c in counts.values())
    graph = {"mean_" + k: mean(c[k] for c in counts.values()) for k in next(iter(counts.values()))}
    graph["pruning_ratio"] = ratio(removed, reached)
    graph["average_hop"] = graph.pop("mean_max_evidence_hop") if any(
        "inference" in r for r in results.values()) else None
    answers = [q for q in questions if q["answerable"]]
    ranks = {qid: [n["node_id"] for n in r["top_nodes"]] for qid, r in results.items()}
    per, totals = {}, Counter()
    for q in answers:
        qid = q["question_id"]
        r = results[qid]
        hits = ev.stage_hits(q, r)
        retained = set(r["union"]) - set(r["pruned"])
        hits["after_pruning"] = {i for i, g in enumerate(q["evidence_groups"])
                                 if retained.intersection(g["acceptable_node_ids"])}
        groups = set(range(len(q["evidence_groups"])))
        extra = hits["union"] - hits["dense_top"]
        totals.update(graph_extra=len(extra), kept_graph=len(extra & hits["context"]),
                      lost_semantic=len(hits["dense_top"] - hits["context"]))
        per[qid] = {"type": q["type"], "scores": {k: len(v) / len(groups) for k, v in hits.items()},
                     "missing_initial": sorted(groups - hits["union"]),
                     "lost_pruning": sorted(hits["union"] - hits["after_pruning"]),
                     "lost_limit": sorted(hits["after_pruning"] - hits["candidates"]),
                     "lost_selection": sorted(hits["union"] - hits["candidates"]),
                     "lost_ranking": sorted(hits["candidates"] - hits["before10"]),
                     "lost_budget": sorted(hits["before10"] - hits["budget10"]),
                     "lost_context": sorted(hits["budget10"] - hits["context"]),
                     "context_missing": sorted(groups - hits["context"]),
                     "graph_extra": sorted(extra), "graph_kept": sorted(extra & hits["context"]),
                     "chars": r["context"]["chars"], "edges": r["edges"],
                     "before_limit": len(r["union"]), "graph_only": len(r["graph_only"])}
    stages = {k: mean(d["scores"][k] for d in per.values()) for k in next(iter(per.values()))["scores"]}
    latencies = sorted(r["latency_ms"] for r in results.values())
    multi = [q for q in answers if q["type"] == "multi"]
    graph.update(kg_recall_gain=stages["union"] - stages["dense_top"],
                 pruning_loss=stages["union"] - stages["after_pruning"],
                 evidence_recall=stages["context"])
    return {"metrics": ev.evaluate(questions, ranks), "stages": stages, "graph": graph,
            "node_counts": counts,
            "multi": ev.evaluate(multi, ranks) if multi else None,
            "context_complete": ratio(sum(not d["context_missing"] for d in per.values()), len(per)),
            "multi_context": ratio(sum(not per[q["question_id"]]["context_missing"] for q in multi), len(multi)),
            "graph_retention": ratio(totals["kept_graph"], totals["graph_extra"]),
            "semantic_lost": totals["lost_semantic"], "per_question": per,
            "latency_ms": {"median": median(latencies), "p95": latencies[ceil(.95 * len(latencies))-1]}}


def save_dev(index, questions, runs, folder=BASE):
    report = {"question_set_hash": fingerprint(questions), "signature": {"index": index.identity},
              "runs": runs}
    save(folder/"report.json", report)
    rows = blind_pool(questions, report, folder)
    ev.write_text(folder/"blind_review.template.jsonl", "".join(
        json.dumps(r, ensure_ascii=False) + "\n" for r in rows))


def save_predictions(folder, variant, results):
    rows = [{"question_id": key, "top_nodes": data["top_nodes"],
             "evidence": [s["node_id"] for s in data["context"]["items"]]} for key, data in results.items()]
    save(folder/variant/"predictions.json", rows)


def measure(index, questions, vectors, *, archive=False):
    output, summaries = {}, {}
    for name in VARIANTS:
        cfg = replace(Settings.load(),variant=name)
        results = {q["question_id"]:retrieve(index,q["question"],v,cfg,trace=False)
                   for q,v in zip(questions,vectors,strict=True)}
        s = summarize(questions,results)
        if archive:
            save_predictions(BASE, name, results)
            summaries[name] = dict(s, settings=cfg.to_dict(),
                                   context_version=next(iter(results.values()))["context_version"])
        output[name] = {"recall5":s["metrics"]["by_k"]["5"]["group_recall_macro"],
                        "recall10":s["metrics"]["by_k"]["10"]["group_recall_macro"],
                        "complete":s["context_complete"],"multi":s["multi_context"],
                        "per_question":{k:{"context":[i["node_id"] for i in r["context"]["items"]],
                            "top":[i["node_id"] for i in r["top_nodes"]]} for k,r in results.items()}}
    if archive:
        save_dev(index, questions, summaries)
    return output


def main():
    index = Index.load(Settings.load())
    questions = dev()
    runs = measure(index, questions, index.queries(questions), archive=True)
    for name, result in runs.items():
        print("P1" if name == "A" else "P2", result["recall5"], result["recall10"])


if __name__ == "__main__":
    main()
