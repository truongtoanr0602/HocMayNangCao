"""Pipeline P2: expand dense node seeds along the KG under a fixed context budget.

Seeds are the top dense nodes. Each seed adds its parent Article and the Article/Clause/
Point nodes one hop away over REFERS_TO/GUIDES/DETAILS in either direction. P1 (dense
only) and P2 are cut by the same budget (node count and body_text characters), so P2
cannot win just by returning more context. Optionally a DirectRouter result is put first.

K-hop (``--k``): the same step repeated breadth-first up to k times (KHopNeighbourhood/expand_k),
with provenance per node (hop, parent, relation, direction) and duplicated reference edges merged.
k=1 without dedup or fanout cap equals P2; every k is cut by the same budget.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys
import time

from .models import SEMANTIC_EDGES, GraphPayload, fingerprint
from .retrieval_eval import read_jsonl, write_json
from .router import DirectRouter

UNIT_LABELS = {"Article", "Clause", "Point"}
DEFAULTS = {"seeds": 5, "decay": 0.9, "max_nodes": 10, "max_chars": 12_000}


class Neighbourhood:
    """Parent-Article and one-hop semantic neighbours among Article/Clause/Point nodes."""

    def __init__(self, graph: GraphPayload):
        graph.validate()
        self.labels = {n.id: n.label for n in graph.nodes}
        self.parent = {}
        self.related = defaultdict(set)
        for edge in graph.edges:
            if edge.type == "CONTAINS":
                self.parent[edge.target] = edge.source
            elif edge.type in SEMANTIC_EDGES and {self.labels[edge.source], self.labels[edge.target]} <= UNIT_LABELS:
                self.related[edge.source].add(edge.target)
                self.related[edge.target].add(edge.source)

    def article(self, node: str) -> str | None:
        current = self.parent.get(node)
        while current is not None and self.labels[current] != "Article":
            current = self.parent.get(current)
        return current

    def expansions(self, node: str) -> list[str]:
        """Parent Article first, then semantic neighbours in stable ID order."""
        found = [] if self.labels[node] == "Article" else [a for a in [self.article(node)] if a]
        return found + sorted(self.related[node])


PARENT = "PARENT_ARTICLE"
KHOP_DEFAULTS = {"max_fanout": 15, "dedup": True}


class KHopNeighbourhood(Neighbourhood):
    """Neighbourhood whose steps carry (relation, direction) and can merge duplicated reference edges.

    One expansion step is the parent Article (relation ``PARENT_ARTICLE``, direction ``up``) or one
    REFERS_TO/GUIDES/DETAILS edge. Points inherit their Article's lead-in text, so one citation is
    often repeated on every sibling Point; with ``dedup`` such a group (same relation, direction and
    evidence quotes) is replaced by its lowest common Article/Clause/Point ancestor.
    """

    def __init__(self, graph: GraphPayload, *, dedup: bool = True, max_fanout: int | None = None):
        super().__init__(graph)
        if max_fanout is not None and max_fanout < 1:
            raise ValueError("max_fanout must be positive")
        self.dedup, self.max_fanout = dedup, max_fanout
        self.ancestor = {}
        self.edges = defaultdict(list)
        for edge in graph.edges:
            if edge.type == "CONTAINS":
                self.ancestor[edge.target] = edge.source
            elif edge.type in SEMANTIC_EDGES and {self.labels[edge.source], self.labels[edge.target]} <= UNIT_LABELS:
                quotes = frozenset(item["quote"] for item in json.loads(edge.properties["evidence_json"]))
                self.edges[edge.source].append((edge.target, edge.type, "out", quotes))
                self.edges[edge.target].append((edge.source, edge.type, "in", quotes))
        self.merged = 0  # duplicated neighbours folded into an ancestor, over distinct expanded nodes
        self._steps = {}
        self.quotes = {}  # (node, neighbour) -> verbatim evidence quotes of the semantic step

    def _chain(self, node: str) -> list[str]:
        chain = [node]
        while chain[-1] in self.ancestor:
            chain.append(self.ancestor[chain[-1]])
        return chain

    def common_unit(self, nodes: list[str]) -> str | None:
        shared = set(self._chain(nodes[0]))
        for node in nodes[1:]:
            shared &= set(self._chain(node))
        return next((n for n in self._chain(nodes[0]) if n in shared and self.labels[n] in UNIT_LABELS), None)

    def steps(self, node: str) -> list[tuple[str, str, str]]:
        """(neighbour, relation, direction): parent Article first, then edges in stable ID order."""
        if node not in self._steps:
            self._steps[node] = self._compute_steps(node)
        return self._steps[node]

    def _compute_steps(self, node: str) -> list[tuple[str, str, str]]:
        found = [] if self.labels[node] == "Article" else [(a, PARENT, "up") for a in [self.article(node)] if a]
        groups = defaultdict(list)
        for other, kind, direction, quotes in self.edges[node]:
            groups[(kind, direction, quotes)].append(other)
        semantic = {}
        for (kind, direction, quotes), others in groups.items():
            ancestor = self.common_unit(others) if self.dedup and len(others) > 1 else None
            if ancestor is not None and ancestor != node:
                self.merged += len(others) - 1
                others = [ancestor]
            for other in others:
                if other not in semantic:
                    semantic[other] = (other, kind, direction)
                    self.quotes[(node, other)] = sorted(quotes)
        found += [semantic[other] for other in sorted(semantic) if other not in {a for a, _, _ in found}]
        return found[:self.max_fanout] if self.max_fanout else found


def expand_k(dense: list[tuple[str, float]], neighbourhood: KHopNeighbourhood, *, k: int, seeds: int,
             decay: float, candidates: set[str], rel_weights: dict[str, float] | None = None,
             order: str = "score") -> tuple[list[tuple[str, float]], dict[str, dict]]:
    """Breadth-first k-step expansion from the top seeds, with provenance for every added node.

    Score of an added node: seed score × decay^hop × weight of the relation that reached it.
    ``order="score"`` sorts additions by that score (ties: seed order, hop, discovery order);
    ``order="bfs"`` keeps discovery order. With k=1, no dedup and no fanout cap this equals expand().

    Provenance keeps the first path (it decides the score) and, under ``alternatives``, every other
    step that reaches the node at the same hop, so all shortest paths are known. Steps back to an
    earlier hop are not recorded, which keeps the result acyclic.
    """
    if k < 0 or order not in {"score", "bfs"}:
        raise ValueError("Invalid k or order")
    weights = rel_weights or {}
    head = dense[:seeds]
    provenance = {node: {"hop": 0, "seed": i, "parent": None, "rel": None, "direction": None, "alternatives": []}
                  for i, (node, _) in enumerate(head)}
    added = []
    # Level by level over all seeds, so a node gets the smallest hop at which any seed reaches it.
    frontier = [(node, score, index) for index, (node, score) in enumerate(head)]
    for hop in range(1, k + 1):
        following = []
        for current, current_score, index in frontier:
            for node, kind, direction in neighbourhood.steps(current):
                if node in provenance:
                    if provenance[node]["hop"] == hop:  # another shortest path; score stays with the first
                        provenance[node]["alternatives"].append(
                            {"parent": current, "rel": kind, "direction": direction, "seed": index})
                    continue
                node_score = current_score * decay * weights.get(kind, 1.0)
                provenance[node] = {"hop": hop, "seed": index, "parent": current, "rel": kind,
                                    "direction": direction, "alternatives": []}
                following.append((node, node_score, index))
                if node in candidates:
                    added.append((node_score, index, hop, len(added), node))
        frontier = following
    if order == "score":
        added.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))
    else:
        added.sort(key=lambda item: (item[2], item[1], item[3]))
    seen = {node for node, _ in head} | {node for *_, node in added}
    tail = [(node, score) for node, score in dense[seeds:] if node not in seen]
    return head + [(node, score) for score, *_, node in added] + tail, provenance


def provenance_path(node: str, provenance: dict[str, dict]) -> list[tuple[str, str | None, str | None]]:
    """[(node, relation, direction)] from the seed to ``node``; the seed has no relation."""
    path = []
    while node is not None:
        step = provenance[node]
        path.append((node, step["rel"], step["direction"]))
        node = step["parent"]
    return path[::-1]


ONTO_KEYS = ("rule", "evidence", "conclusion")  # extra step fields written by onto_reasoner


def inference_edges(provenance: dict[str, dict]) -> list[dict]:
    """Every step as {parent, node, hop, seed, rel, direction, first} (plus rule/evidence/conclusion when the
    ontology reasoner produced it); ``first`` marks the scoring path."""
    edges = []
    for node, step in provenance.items():
        if step["parent"] is None:
            continue
        edges.append({"parent": step["parent"], "node": node, "hop": step["hop"], "seed": step["seed"],
                      "rel": step["rel"], "direction": step["direction"], "first": True,
                      **{key: step[key] for key in ONTO_KEYS if key in step}})
        edges += [{"parent": alt["parent"], "node": node, "hop": step["hop"], "seed": alt["seed"],
                   "rel": alt["rel"], "direction": alt["direction"], "first": False,
                   **{key: alt[key] for key in ONTO_KEYS if key in alt}}
                  for alt in step.get("alternatives", [])]
    return edges


def supporting_edges(provenance: dict[str, dict], targets) -> set[tuple[str, str, str, str]]:
    """Edges (parent, node, relation, direction) on every shortest provenance path to the targets."""
    edges, seen = set(), set()
    pending = [t for t in targets if t in provenance]
    while pending:
        node = pending.pop()
        if node in seen:
            continue
        seen.add(node)
        step = provenance[node]
        if step["parent"] is None:
            continue
        for parent in [step] + list(step.get("alternatives", [])):
            edges.add((parent["parent"], node, parent["rel"], parent["direction"]))
            pending.append(parent["parent"])
    return edges


def apply_budget(ranked: list[tuple[str, float]], chars: dict[str, int], *,
                 max_nodes: int, max_chars: int) -> list[tuple[str, float]]:
    """Keep ranked nodes in order while both limits hold; a node that does not fit is skipped."""
    kept, used, seen = [], 0, set()
    for node, score in ranked:
        if node in seen:
            continue
        seen.add(node)
        if used + chars[node] > max_chars:
            continue
        kept.append((node, score))
        used += chars[node]
        if len(kept) == max_nodes:
            break
    return kept


def expand(dense: list[tuple[str, float]], neighbourhood: Neighbourhood, *, seeds: int, decay: float,
           candidates: set[str]) -> list[tuple[str, float]]:
    """Seeds, then their expansions (seed score × decay, seed order on ties), then remaining dense."""
    head = dense[:seeds]
    seen = {node for node, _ in head}
    added = []
    for order, (seed, score) in enumerate(head):
        for node in neighbourhood.expansions(seed):
            if node in candidates and node not in seen:
                seen.add(node)
                added.append((score * decay, order, node))
    added.sort(key=lambda item: (-item[0], item[1]))
    tail = [(node, score) for node, score in dense[seeds:] if node not in seen]
    return head + [(node, score) for score, _, node in added] + tail


def _write_run(path: Path, name: str, predictions: list[dict], meta: dict) -> None:
    write_json(path / "predictions.json", predictions)
    write_json(path / "run.json", {"name": name, **meta})


def run(args) -> dict:
    graph = GraphPayload.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    records = read_jsonl(args.corpus)
    chars = {r["node_id"]: len(r["body_text"]) for r in records}
    if {(r["snapshot_id"], r["graph_hash"]) for r in records} != {(graph.source_hash, graph.graph_hash)}:
        raise ValueError("Node texts and graph come from different snapshots")
    base = json.loads((args.run / "results.json").read_text(encoding="utf-8"))
    questions = {q["question_id"]: q for q in read_jsonl(args.questions)}
    if fingerprint(list(questions.values())) != base["question_set_hash"]:
        raise ValueError("Dense run was produced for a different question set")
    dense_predictions = json.loads((args.run / "predictions.json").read_text(encoding="utf-8"))
    neighbourhood = Neighbourhood(graph)
    router = DirectRouter(graph)
    budget = {"max_nodes": args.max_nodes, "max_chars": args.max_chars}
    meta = {"question_set_hash": base["question_set_hash"], "dense_run": base["model"],
            "snapshot_id": graph.source_hash, "graph_hash": graph.graph_hash,
            "parameters": {"seeds": args.seeds, "decay": args.decay, **budget}}
    outputs = {"p1-budget": [], "p2": [], "router-p2": []}
    routed = {}
    for prediction in dense_predictions:
        dense = [(n["node_id"], n["score"]) for n in prediction["top_nodes"]]
        if len(dense) < args.max_nodes:
            raise ValueError("Dense ranking is shallower than the node budget")
        p2 = expand(dense, neighbourhood, seeds=args.seeds, decay=args.decay, candidates=set(chars))
        direct = [n for n in router.route(questions[prediction["question_id"]]["question"]) if n in chars]
        routed[prediction["question_id"]] = direct
        # Routed nodes lead with the top dense score so abstention still uses the dense signal.
        top = dense[0][1]
        ranked = {"p1-budget": dense, "p2": p2, "router-p2": [(n, top) for n in direct] + p2}
        for name, items in ranked.items():
            kept = apply_budget(items, chars, **budget)
            outputs[name].append({"question_id": prediction["question_id"],
                                  "top_nodes": [{"node_id": n, "score": s} for n, s in kept],
                                  "context_chars": sum(chars[n] for n, _ in kept)})
    for name, predictions in outputs.items():
        if not args.khop_only:  # rewriting would drop metadata such as relabelled_from
            _write_run(args.run / name, f"{base['model']}/{name}", predictions, meta)
    direct = [q for q in questions.values() if q["type"] == "direct"]
    exact = sum(routed[q["question_id"]] == [g["primary_node_id"] for g in q["evidence_groups"]] for q in direct)
    false_routes = sum(bool(routed[q["question_id"]]) for q in questions.values() if q["type"] != "direct")
    report = {"router": {"direct_questions": len(direct), "exact_primary_routes": exact,
                         "routed_non_direct": false_routes, "routes": routed}, **meta}
    if args.k:
        report["khop"] = run_khop(args, graph, dense_predictions, questions, chars, budget, base, meta)
    if args.onto:
        report["onto"] = run_onto(args, graph, dense_predictions, questions, chars, budget, base, meta)
    write_json(args.run / "expansion_report.json", report)
    return report


def _percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(fraction * len(ordered)))]


def khop_configs(ks: list[int]) -> dict[str, dict]:
    """khop-k{n} for every requested k, plus no-dedup and BFS-order ablations at k=2 when it is requested."""
    configs = {f"khop-k{k}": {"k": k, "dedup": True, "order": "score"} for k in ks}
    if 2 in ks:
        configs["khop-k2-nodedup"] = {"k": 2, "dedup": False, "order": "score"}
        configs["khop-k2-bfs"] = {"k": 2, "dedup": True, "order": "bfs"}
    return configs


def _step_label(provenance: dict, parent: str, node: str, kind: str, direction: str) -> str:
    """Rule id for an ontology step (primary or alternative), else ``relation:direction``."""
    step = provenance.get(node, {})
    for option in [step] + list(step.get("alternatives", [])):
        if option.get("parent") == parent and option.get("rule"):
            return option["rule"]
    return f"{kind}:{direction}"


def _score_config(args, name: str, expand, *, dense_predictions: list[dict], questions: dict, chars: dict,
                  budget: dict, base: dict, meta: dict, parameters: dict) -> dict:
    """Run ``expand(dense) -> (ranked, provenance)`` for every question, write the run (+ pool.json) and
    summarise reachability, hops and the relations/rules on supporting paths of kept evidence."""
    splits = {q.get("split") for q in questions.values()}
    predictions, reach, hops, relations, timings, sizes = [], [], defaultdict(int), defaultdict(int), [], []
    used = defaultdict(int)
    for prediction in dense_predictions:
        dense = [(n["node_id"], n["score"]) for n in prediction["top_nodes"]]
        started = time.perf_counter()
        ranked, provenance = expand(dense)
        timings.append((time.perf_counter() - started) * 1000)
        kept = apply_budget(ranked, chars, **budget)
        predictions.append({"question_id": prediction["question_id"],
                            "top_nodes": [{"node_id": n, "score": s, "hop": provenance.get(n, {}).get("hop")}
                                          for n, s in kept],
                            "context_chars": sum(chars[n] for n, _ in kept)})
        sizes.append(len(provenance))
        for node, _ in kept:
            if provenance.get(node, {}).get("rule"):
                used[provenance[node]["rule"]] += 1
        question = questions[prediction["question_id"]]
        if not question["answerable"]:
            continue
        for group in question["evidence_groups"]:
            acceptable = set(group["acceptable_node_ids"])
            reach.append(bool(acceptable & set(provenance)))
            for node, _ in kept:
                if node in acceptable:
                    hops[str(provenance[node]["hop"]) if node in provenance else "dense"] += 1
        targets = {n for n, _ in kept} & {a for g in question["evidence_groups"] for a in g["acceptable_node_ids"]}
        for parent, node, kind, direction in supporting_edges(provenance, targets):
            relations[_step_label(provenance, parent, node, kind, direction)] += 1
    _write_run(args.run / name, f"{base['model']}/{name}", predictions,
               {**meta, "parameters": {**meta["parameters"], **parameters}})
    if len(splits) == 1:  # same format as embedding_benchmark --pool-only, for evaluation/pool_candidates.py
        write_json(args.run / name / "pool.json", {
            "question_set_hash": meta["question_set_hash"], "split": next(iter(splits)),
            "nodes": {p["question_id"]: sorted(n["node_id"] for n in p["top_nodes"][:10]) for p in predictions}})
    summary = {"config": parameters, "reachability": sum(reach) / len(reach) if reach else None,
               "evidence_groups": len(reach), "kept_evidence_by_hop": dict(sorted(hops.items())),
               "supporting_relations": dict(sorted(relations.items())),
               "graph_nodes_mean": sum(sizes) / len(sizes),
               "latency_ms": {"p50": _percentile(timings, .5), "p95": _percentile(timings, .95)}}
    if used:
        summary["kept_nodes_by_rule"] = dict(sorted(used.items()))
    return summary


def run_khop(args, graph: GraphPayload, dense_predictions: list[dict], questions: dict, chars: dict,
             budget: dict, base: dict, meta: dict) -> dict:
    """Write one run per k-hop configuration; report reachability, hops and relations of kept evidence."""
    weights = json.loads(args.rel_weights) if args.rel_weights else {}
    hoods = {dedup: KHopNeighbourhood(graph, dedup=dedup, max_fanout=args.max_fanout) for dedup in (True, False)}
    common = dict(dense_predictions=dense_predictions, questions=questions, chars=chars, budget=budget,
                  base=base, meta=meta)
    summary = {}
    for name, config in khop_configs(args.k).items():
        hood = hoods[config["dedup"]]

        def expand(dense, hood=hood, config=config):
            return expand_k(dense, hood, k=config["k"], seeds=args.seeds, decay=args.decay,
                            candidates=set(chars), rel_weights=weights, order=config["order"])
        summary[name] = _score_config(args, name, expand, parameters={**config, "max_fanout": args.max_fanout,
                                                                        "rel_weights": weights}, **common)
    summary["merged_duplicate_neighbours"] = hoods[True].merged
    return summary


def run_onto(args, graph: GraphPayload, dense_predictions: list[dict], questions: dict, chars: dict,
             budget: dict, base: dict, meta: dict) -> dict:
    """Ontology pipeline ``onto`` and its ablations: no score merge, uniform rule weights, no R6."""
    from .onto_reasoner import OntologyNeighbourhood, expand_onto
    from .ontology import ONTOLOGY_VERSION, RULES
    from .ontology_derive import load_derived, title_match_status

    status = title_match_status(args.title_review)
    derived = load_derived(graph, args.derived) if args.derived.exists() else []
    title_rule = bool(derived) and (status["enabled"] or args.allow_unreviewed)
    hoods = {True: OntologyNeighbourhood(graph, derived=derived, max_fanout=args.max_fanout,
                                         disabled=() if title_rule else ("R6",)),
             False: OntologyNeighbourhood(graph, max_fanout=args.max_fanout, disabled=("R6",))}
    configs = {"onto": {"merge": True, "uniform": False, "title_rule": title_rule},
               "onto-nomerge": {"merge": False, "uniform": False, "title_rule": title_rule},
               "onto-uniform": {"merge": True, "uniform": True, "title_rule": title_rule}}
    if title_rule:
        configs["onto-notitle"] = {"merge": True, "uniform": False, "title_rule": False}
    common = dict(dense_predictions=dense_predictions, questions=questions, chars=chars, budget=budget,
                  base=base, meta=meta)
    summary = {"ontology_version": ONTOLOGY_VERSION, "title_match_review": status,
               "title_rule_enabled": title_rule, "derived_edges": len(derived)}
    for name, config in configs.items():
        nbh = hoods[config["title_rule"]]
        weights = {rid: 1.0 for rid in RULES} if config["uniform"] else {}

        def expand(dense, nbh=nbh, config=config, weights=weights):
            return expand_onto(dense, nbh, k=args.onto_k, seeds=args.seeds, decay=args.decay,
                               candidates=set(chars), weights=weights, merge=config["merge"])
        summary[name] = _score_config(args, name, expand, parameters={
            **config, "k": args.onto_k, "max_fanout": args.max_fanout, "ontology_version": ONTOLOGY_VERSION,
            "rule_weights": {rid: weights.get(rid, rule.weight) for rid, rule in RULES.items()}}, **common)
    return summary


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run", type=Path, required=True, help="Dense run directory with results/predictions.json")
    parser.add_argument("--graph", type=Path, default=Path("output/kg/structural_graph.json"))
    parser.add_argument("--corpus", type=Path, default=Path("output/kg/embedding_text/node_texts.jsonl"))
    parser.add_argument("--questions", type=Path, default=Path("evaluation/dev.jsonl"))
    parser.add_argument("--seeds", type=int, default=DEFAULTS["seeds"])
    parser.add_argument("--decay", type=float, default=DEFAULTS["decay"])
    parser.add_argument("--max-nodes", type=int, default=DEFAULTS["max_nodes"])
    parser.add_argument("--max-chars", type=int, default=DEFAULTS["max_chars"])
    parser.add_argument("--k", type=int, nargs="*", default=[],
                        help="Also write k-hop runs khop-k{n} (and k=2 ablations when 2 is given)")
    parser.add_argument("--khop-only", action="store_true",
                        help="Write only the k-hop/onto runs; leave p1-budget/p2/router-p2 untouched")
    parser.add_argument("--onto", action="store_true", help="Also write the ontology runs onto, onto-nomerge, "
                        "onto-uniform (and onto-notitle when rule R6 is enabled)")
    parser.add_argument("--onto-k", type=int, default=2)
    parser.add_argument("--derived", type=Path, default=Path("output/kg/ontology/derived_edges.jsonl"))
    parser.add_argument("--title-review", type=Path, default=Path("evaluation/ontology_title_match_review.jsonl"))
    parser.add_argument("--allow-unreviewed", action="store_true",
                        help="Use rule R6 before its title-match sample is reviewed (exploration only)")
    parser.add_argument("--max-fanout", type=int, default=KHOP_DEFAULTS["max_fanout"])
    parser.add_argument("--rel-weights", help='JSON, e.g. {"GUIDES": 1.0, "REFERS_TO": 0.9, "PARENT_ARTICLE": 0.6}')
    args = parser.parse_args(argv)
    if args.seeds < 1 or args.max_nodes < 1 or args.max_chars < 1 or not 0 < args.decay <= 1:
        parser.error("Invalid budget or decay")
    if any(k < 0 for k in args.k) or args.max_fanout < 1 or args.onto_k < 0 or (
            args.khop_only and not (args.k or args.onto)):
        parser.error("Invalid k or max fanout (--khop-only needs --k or --onto)")
    report = run(args)
    print(json.dumps({k: v for k, v in report["router"].items() if k != "routes"}, indent=2))
    for name, item in [*report.get("khop", {}).items(), *report.get("onto", {}).items()]:
        if isinstance(item, dict) and "reachability" in item:
            print(f"{name}: reachability={item['reachability']:.3f} hops={item['kept_evidence_by_hop']} "
                  f"p95={item['latency_ms']['p95']:.2f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
