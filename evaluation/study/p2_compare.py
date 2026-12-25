"""DEV only. Compare final evidence, not just node hits. No LLM or external requests."""
from dataclasses import replace
from math import ceil
from statistics import mean, median

from legal_kg.context_builder import pack
from legal_kg.qa_index import Index, Settings
from legal_kg.qa_retrieval import retrieve
from legal_kg.onto_reasoner import DEFAULT_HOPS
from legal_kg.ontology import ONTOLOGY_VERSION
from legal_kg.retrieval_eval import context_groups
from . import ROOT, dev, fingerprint, save


def metrics(rows):
    positive = [r for r in rows if r["required"]]
    multi = [r for r in positive if r["multi"]]
    times = sorted(r["median_ms"] for r in rows if r["median_ms"] is not None)
    return {
        "answerable": len(positive), "multi": len(multi),
        "complete": sum(r["complete"] for r in positive),
        "multi_complete": sum(r["complete"] for r in multi),
        "mean_chars": round(mean(r["chars"] for r in rows), 1),
        "mean_sources": round(mean(r["sources"] for r in rows), 2),
        "median_ms": median(times) if times else None,
        "p95_ms": times[ceil(.95 * len(times)) - 1] if times else None,
        "pruned_links": sum(r["pruned"] for r in rows),
        "affected_questions": sum(bool(r["pruned"]) for r in rows),
        "multi_hop_questions": sum(r["max_evidence_hop"] >= 2 for r in rows),
        "new_multi_hop_questions": sum(r["new_multi_hop"] for r in rows),
        "folded_nodes": sum(r["folded"] for r in rows),
    }


def measure(index, questions, vectors, rounds=5):
    p1 = Settings.load()
    p2 = replace(p1, variant="B")
    options = {"p1": (p1, False, None), "p2_native": (p2, True, None),
               "p2_one_hop": (p2, False, None), "p2_ontology_1": (p2, False, 1),
               "p2": (p2, False, DEFAULT_HOPS), "p2_ontology_3": (p2, False, 3)}
    results = {name: {} for name in (*options, "map_only")}
    for q, vector in zip(questions, vectors, strict=True):
        key = q["question_id"]
        timings = {name: [] for name in options}
        outputs = {}
        for repeat in range(rounds + 1):
            # Warm up once. Rotate the methods to avoid always running the same one first.
            names = list(options)
            start = repeat % len(names)
            for name in names[start:] + names[:start]:
                cfg, native, hops = options[name]
                result = retrieve(index, q["question"], vector, cfg, p2_native=native, hops=hops,
                                  trace=False, local_scores=False)
                outputs[name] = result
                if repeat:
                    timings[name].append(result["context_ms"])
        plain = pack(outputs["p2_native"]["ranking"], index.v1,
                     max_nodes=p2.max_nodes, max_chars=p2.max_chars)
        outputs["map_only"] = {"context": plain, "pruned": {}}
        old = outputs["p2_one_hop"]["context"]["items"]
        for name, result in outputs.items():
            ctx = result["context"]
            hits = context_groups(q, ctx["items"])
            required = len(q["evidence_groups"])
            if ctx["chars"] > p2.max_chars or len(ctx["items"]) > p2.max_nodes:
                raise ValueError("Evidence budget exceeded")
            chains = result.get("inference", {}).get("evidence", {})
            new_multi_hop = any(
                len(route) >= 2 and not any(n == s["node_id"] or n.startswith(s["node_id"] + "/") for s in old)
                for n, route in chains.items())
            results[name][key] = {
                "max_evidence_hop": max(map(len, chains.values()), default=0),
                "new_multi_hop": new_multi_hop,
                "rules": {n: [s["rule"] for s in path] for n, path in chains.items()},
                "required": required, "complete": len(hits) == required if required else None,
                "hits": sorted(hits), "multi": q["type"] == "multi",
                "sources": len(ctx["items"]), "chars": ctx["chars"],
                "folded": sum(len(s["covers"]) - 1 for s in ctx["items"]),
                "pruned": len(result["pruned"]),
                "median_ms": median(timings[name]) if name in timings else None,
                "evidence": [s["node_id"] for s in ctx["items"]],
            }
    return results


def run():
    cfg = Settings.load()
    index = Index.load(cfg)
    questions = dev()
    results = measure(index, questions, index.queries(questions))
    summary = {k: metrics(list(rows.values())) for k, rows in results.items()}
    delta = {}
    for name, baseline in results.items():
        if name == "p2":
            continue
        delta[name] = {direction: [qid for qid, value in baseline.items()
                                   if value["complete"] is previous and results["p2"][qid]["complete"] is not previous]
                       for direction, previous in (("gained", False), ("lost", True))}
    save(ROOT/"p2_comparison.json", {
        "split": "dev", "question_hash": fingerprint(questions), "index": index.identity,
        "config": replace(cfg, variant="B").to_dict(),
        "ontology": ONTOLOGY_VERSION, "default_hops": DEFAULT_HOPS, "title_match": index.nb.review,
        "max_fanout": index.nb.max_fanout,
        "timing": "Median of 5 warm runs from cached query vector through packing; no loading, LLM or local gate.",
        "summary": summary, "changes_vs": delta, "by_question": results,
    })
    print(summary, delta)


if __name__ == "__main__":
    run()
