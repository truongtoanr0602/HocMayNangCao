"""Dense retrieval (P1) and bounded, ontology-guided search (P2)."""
from time import perf_counter

import numpy as np

from .answer_gate import assess
from .context_builder import fold, pack
from .issue_extractor import extract_issues
from .kg_expansion import DEFAULTS, apply_budget, expand
from .p2_context import mapped_context, prune
from .ontology import ONTOLOGY_VERSION
from .onto_reasoner import DEFAULT_HOPS, SANCTIONS, expand_onto


def _positions(values, limit, trace):
    """Only sort the shortlist, retaining stable tie order at its boundary."""
    if trace or limit >= len(values):
        return np.argsort(-values, kind="stable")
    cutoff = np.partition(values, len(values) - limit)[-limit]
    higher = np.flatnonzero(values > cutoff)
    ties = np.flatnonzero(values == cutoff)[:limit - len(higher)]
    return np.concatenate((higher[np.argsort(-values[higher], kind="stable")], ties))


def retrieve(index, question, query, settings, *, trace=True, issues=None, p2_native=False,
             local_scores=True, hops=DEFAULT_HOPS, graph_enabled=True, pruning=True):
    version = "v1" if settings.variant == "A" else "v2"
    records, matrix = (index.v1, index.x1) if version == "v1" else (index.v2, index.x2)
    return search(question, query, settings, index.ids, records, matrix, index.nb, index.model,
                  trace=trace, issues=issues, local_scores=local_scores, hops=hops,
                  graph_enabled=graph_enabled, pruning=pruning,
                  full_text=index.v1 if version == "v2" and not p2_native else None)


def search(question, query, settings, ids, records, matrix, neighbourhood, model, *,
           trace=True, issues=None, full_text=None, local_scores=True, hops=DEFAULT_HOPS,
           graph_enabled=True, pruning=True, dense_search=None):
    start = perf_counter()
    if (query.shape != (matrix.shape[1],) or not np.isclose(np.linalg.norm(query), 1., atol=1e-4)
            or settings.model != model):
        raise ValueError("Incompatible query or model")
    if dense_search is None:
        values = matrix @ query
        positions = _positions(values, settings.limit, trace)
        dense = [(ids[i], float(values[i])) for i in positions[:settings.limit]]
    else:
        dense = dense_search(query, min(settings.limit, len(ids)))
        if (len(dense) != min(settings.limit, len(ids)) or len({n for n, _ in dense}) != len(dense)
                or any(n not in records or not np.isfinite(score) for n, score in dense)):
            raise ValueError("Invalid external dense ranking")
    top = [n for n, _ in dense]
    seeds = top[:settings.seeds]
    paths, removed = {}, {}
    issues = list(issues) if issues else extract_issues(question)
    mapped = settings.variant == "B" and full_text is not None
    ranked = dense
    guided = mapped and graph_enabled and hops is not None
    if settings.variant == "B" and graph_enabled:
        if guided:
            title_intent = bool(SANCTIONS.search(question))
            expanded, provenance = expand_onto(
                dense, neighbourhood, k=hops, seeds=settings.seeds, candidates=records.keys(),
                primary_slots=settings.max_nodes + len(issues), allow_title_match=title_intent,
            )
            paths = {n: [{k: v for k, v in step.items() if k != "alternatives"}, *step["alternatives"]]
                     for n, step in provenance.items() if step["hop"]}
        else:
            paths = neighbourhood.paths(seeds)
            expanded = expand(dense, neighbourhood, seeds=settings.seeds, decay=DEFAULTS["decay"],
                              candidates=records.keys())
        if mapped and pruning:
            ranked, removed = prune(question, issues, expanded, top, paths, records, settings)
        else:
            ranked = expanded[:settings.limit]
    order = [n for n, _ in ranked]
    kept = apply_budget(ranked, {n: len(records[n]["body_text"]) for n in order},
                        max_nodes=settings.max_nodes, max_chars=settings.max_chars)
    if mapped:
        context = mapped_context(order, records, full_text, max_nodes=settings.max_nodes,
                                 max_chars=settings.max_chars, issues=issues)
        context["reasons"].update(removed)
    else:
        context = pack(order, records, max_nodes=settings.max_nodes, max_chars=settings.max_chars)
        if settings.variant == "A":
            context = fold(context)
    context_ms = (perf_counter() - start) * 1000
    # Generation runs its own verified gate on the prepared issues. Local scores
    # are only useful for offline diagnostics and calibration.
    gate = assess(issues, {p["id"]: p for p in context["items"]}, threshold=settings.answer_threshold,
                  max_pairs=settings.max_pairs) if local_scores else {"issues": issues}
    union = list(dict.fromkeys(top + sorted(paths)))
    result = {"question": question, "settings": settings.to_dict(), "seeds": seeds,
              "pipeline": "p1" if settings.variant == "A" else "p2",
              "dense_version": records[top[0]]["embedding_version"],
              "context_version": "node-text-v1" if mapped else records[top[0]]["embedding_version"],
              "pruned": removed,
              "context_ms": round(context_ms, 3),
              "top1_dense": dense[0][1], "dense_top": top, "union": union, "candidates": order,
              "ranking": order, "graph_only": sorted(set(paths) - set(top)),
              "edges": sum(map(len, paths.values())),
              "top_nodes": [{"node_id": n, "score": s} for n, s in kept], "context": context, "gate": gate}
    if guided:
        result["inference"] = {
            "ontology": ONTOLOGY_VERSION, "max_hops": hops, "fanout": neighbourhood.max_fanout,
            "title_match": {**neighbourhood.review, "intent": title_intent},
            "reached": {str(h): sum(links[0]["hop"] == h for links in paths.values()) for h in range(1, hops+1)},
            "evidence": {n: paths[n][0]["chain"] for item in context["items"]
                         for n in item["covers"] if n in paths},
        }
    if trace:
        scores = dict(ranked)
        result["dense_order"] = top if dense_search is not None else [ids[i] for i in positions]
        evidence = {n: item["id"] for item in context["items"] for n in item["covers"]}
        result["trace"] = {n: {"score": scores.get(n), "paths": paths.get(n, []),
                              "evidence_id": evidence.get(n),
                              "reason": context["reasons"].get(n, "candidate_limit"),
                              "hop": (paths[n][0]["hop"] if guided and n in paths
                                      else int(n not in seeds and n in paths))} for n in union}
    result["latency_ms"] = round((perf_counter() - start) * 1000, 3)
    return result
