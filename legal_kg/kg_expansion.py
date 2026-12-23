"""Pipeline P2: expand dense node seeds along the KG under a fixed context budget.

Seeds are the top dense nodes. Each seed adds its parent Article and the Article/Clause/
Point nodes one hop away over REFERS_TO/GUIDES/DETAILS in either direction. The offline
benchmark applies the same node and character budget to P1 and P2. For question
answering, qa_retrieval also prunes candidates and maps v2 hits to v1 sources.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
import sys

from .models import SEMANTIC_EDGES, GraphPayload, fingerprint
from .retrieval_eval import read_jsonl, write_json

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

    def common_unit(self, nodes):
        """Most specific shared legal unit, even for repeated leads at sibling Points."""
        def ancestors(node):
            while node in self.labels:
                if self.labels[node] in UNIT_LABELS:
                    yield node
                node = self.parent.get(node)

        first = list(ancestors(nodes[0]))
        shared = set(first)
        for node in nodes[1:]:
            shared.intersection_update(ancestors(node))
        return next((n for n in first if n in shared), None)

    def expansions(self, node: str) -> list[str]:
        """Parent Article first, then semantic neighbours in stable ID order."""
        found = [] if self.labels[node] == "Article" else [a for a in [self.article(node)] if a]
        return found + sorted(self.related[node])


PARENT = "PARENT_ARTICLE"


class OneHopPaths(Neighbourhood):
    """P2 neighbours with every distinct edge, including links between seeds."""

    def __init__(self, graph: GraphPayload):
        super().__init__(graph)
        self.links = defaultdict(list)
        for e in graph.edges:
            if e.type not in SEMANTIC_EDGES or not {self.labels[e.source], self.labels[e.target]} <= UNIT_LABELS:
                continue
            for origin, dest, direction in ((e.source, e.target, "out"), (e.target, e.source, "in")):
                self.links[origin].append((dest, {
                    "seed_id": origin, "rel": e.type, "direction": direction,
                    "source": e.source, "target": e.target,
                    "evidence": json.loads(e.properties["evidence_json"]),
                }))

    def paths(self, seeds):
        found = defaultdict(list)
        for seed in dict.fromkeys(seeds):
            article = self.article(seed)
            if article and self.labels[seed] != "Article":
                found[article].append({"seed_id": seed, "rel": PARENT, "direction": "up",
                                       "source": article, "target": seed})
            for dest, path in self.links[seed]:
                if dest != seed:
                    found[dest].append(path)
        return dict(found)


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
    budget = {"max_nodes": args.max_nodes, "max_chars": args.max_chars}
    meta = {"question_set_hash": base["question_set_hash"], "dense_run": base["model"],
            "snapshot_id": graph.source_hash, "graph_hash": graph.graph_hash,
            "parameters": {"seeds": args.seeds, "decay": args.decay, **budget}}
    outputs = {"p1-budget": [], "p2": []}
    for prediction in dense_predictions:
        dense = [(n["node_id"], n["score"]) for n in prediction["top_nodes"]]
        if len(dense) < args.max_nodes:
            raise ValueError("Dense ranking is shallower than the node budget")
        p2 = expand(dense, neighbourhood, seeds=args.seeds, decay=args.decay, candidates=set(chars))
        for name, items in (("p1-budget", dense), ("p2", p2)):
            kept = apply_budget(items, chars, **budget)
            outputs[name].append({"question_id": prediction["question_id"],
                                  "top_nodes": [{"node_id": n, "score": s} for n, s in kept],
                                  "context_chars": sum(chars[n] for n, _ in kept)})
    for name, predictions in outputs.items():
        _write_run(args.run / name, f"{base['model']}/{name}", predictions, meta)
    write_json(args.run / "expansion_report.json", meta)
    return meta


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
    args = parser.parse_args(argv)
    if args.seeds < 1 or args.max_nodes < 1 or args.max_chars < 1 or not 0 < args.decay <= 1:
        parser.error("Invalid budget or decay")
    print(json.dumps(run(args), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
