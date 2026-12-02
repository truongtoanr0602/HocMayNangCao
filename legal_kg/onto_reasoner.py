"""Ontology reasoner: expand dense seeds only along steps licensed by a named rule (pipeline ``onto``).

Every step carries the rule that licensed it (``legal_kg.ontology.RULES``), the verbatim evidence and
a Vietnamese conclusion. The traversal is breadth-first by hop like ``expand_k``; when several steps
reach a node at the same hop, the highest-scoring one is the primary path and the others are kept as
``alternatives`` (all shortest paths). Rule chaining constraints: two reverse steps (R4) are never
chained, and nothing is expanded from a node reached only by a terminal rule (R6).

Score of an inferred node = seed score × Π(rule weight × decay) along the path. With ``merge`` the
inferred and dense nodes are ranked together by score (a node keeps the larger of its cosine and its
inferred score); without it the order is that of k-hop: seeds, inferred nodes, remaining dense nodes.
"""
from __future__ import annotations

from collections import defaultdict
import math

from .kg_expansion import PARENT, KHopNeighbourhood
from .models import GraphPayload
from .ontology import INHERITED, RULES, TITLE_MATCH, VERBS, classify, conclusion
from .query_view import KGTree

ONTO_DEFAULTS = {"k": 2, "seeds": 5, "decay": 0.9, "max_fanout": 15}
EVIDENCE_LIMIT = 400


def _evidence(quotes) -> str:
    text = " | ".join(" ".join(q.split()) for q in quotes)
    return text if len(text) <= EVIDENCE_LIMIT else text[:EVIDENCE_LIMIT - 1] + "…"


class OntologyNeighbourhood:
    """Rule-licensed steps out of a node; reuses KHopNeighbourhood for edges, quotes and folding."""

    def __init__(self, graph: GraphPayload, *, derived=(), dedup: bool = True,
                 max_fanout: int | None = ONTO_DEFAULTS["max_fanout"], disabled=()):
        unknown = set(disabled) - set(RULES)
        if unknown:
            raise ValueError(f"Unknown rules: {sorted(unknown)}")
        self.hood = KHopNeighbourhood(graph, dedup=dedup, max_fanout=max_fanout)
        self.tree = KGTree(graph)
        self.labels = self.hood.labels
        self.max_fanout = max_fanout
        self.disabled = set(disabled)
        self.title_matches = defaultdict(list)
        for edge in derived:
            self.title_matches[edge["source"]].append(edge)
        self._steps = {}

    def address(self, node: str) -> str:
        return self.tree.address(node) if node in self.tree.nodes else node

    def steps(self, node: str) -> list[dict]:
        if node not in self._steps:
            self._steps[node] = self._compute(node)
        return self._steps[node]

    def _step(self, node: str, other: str, kind: str, direction: str, rule: str, evidence: str, **extra) -> dict:
        text = conclusion(rule, cur=self.address(node), new=self.address(other), kind=extra.get("verb_kind", kind),
                          article=self.address(extra["article"]) if extra.get("article") else "",
                          phrase=extra.get("phrase", ""))
        return {"node": other, "rel": kind, "direction": direction, "rule": rule, "evidence": evidence,
                "conclusion": text}

    def _compute(self, node: str) -> list[dict]:
        found = []
        for other, kind, direction in self.hood.steps(node):
            rule = classify(kind, direction, node, other)
            if rule is None or rule in self.disabled:
                continue
            evidence = (f"{self.address(node)} thuộc {self.address(other)} (cấu trúc văn bản)" if kind == PARENT
                        else _evidence(self.hood.quotes.get((node, other), ())))
            found.append(self._step(node, other, kind, direction, rule, evidence))
        seen = {s["node"] for s in found} | {node}
        extra = []
        if "R2c" not in self.disabled and self.labels.get(node) in {"Clause", "Point"}:
            article = self.hood.article(node)
            for other, kind, direction in (self.hood.steps(article) if article else ()):
                if kind in VERBS and direction == "in" and other not in seen:
                    seen.add(other)
                    extra.append(self._step(node, other, INHERITED, "in", "R2c",
                                            _evidence(self.hood.quotes.get((article, other), ())),
                                            verb_kind=kind, article=article))
        if "R6" not in self.disabled:
            # Title matches belong to an Article; its Clauses/Points inherit them (as R2c does for guidance).
            article = node if self.labels.get(node) == "Article" else self.hood.article(node)
            by_target = defaultdict(list)  # one step per sanction provision, all matched phrases together
            for edge in self.title_matches.get(article, ()) if article else ():
                by_target[edge["target"]].append(edge)
            for target, edges in sorted(by_target.items()):
                if target not in seen:
                    seen.add(target)
                    phrases = "”, “".join(dict.fromkeys(e["phrase"] for e in edges))
                    quotes = list(dict.fromkeys(e["evidence_quote"] for e in edges))
                    extra.append(self._step(node, target, TITLE_MATCH, "in", "R6", _evidence(quotes), phrase=phrases,
                                            article=article))
        extra = extra[:self.max_fanout] if self.max_fanout else extra
        return found + extra


def _allowed(previous: str | None, rule: str) -> bool:
    return not (previous and RULES[previous].reverse and RULES[rule].reverse)


def expand_onto(dense: list[tuple[str, float]], nbh: OntologyNeighbourhood, *, k: int = ONTO_DEFAULTS["k"],
                seeds: int = ONTO_DEFAULTS["seeds"], decay: float = ONTO_DEFAULTS["decay"], candidates: set[str],
                weights: dict[str, float] | None = None, merge: bool = True
                ) -> tuple[list[tuple[str, float]], dict[str, dict]]:
    """(ranked nodes, provenance). Provenance keeps the k-hop keys (hop, seed, parent, rel, direction,
    alternatives) and adds rule, evidence, conclusion and score."""
    if k < 0:
        raise ValueError("Invalid k")
    weight = {rid: rule.weight for rid, rule in RULES.items()}
    weight.update(weights or {})
    head = dense[:seeds]
    provenance = {node: {"hop": 0, "seed": i, "parent": None, "rel": None, "direction": None, "rule": None,
                         "evidence": None, "conclusion": None, "score": score, "alternatives": []}
                  for i, (node, score) in enumerate(head)}
    added = []
    frontier = [(node, score, i, None) for i, (node, score) in enumerate(head)]
    for hop in range(1, k + 1):
        arrivals = defaultdict(list)
        order = 0
        for current, current_score, seed, previous in frontier:
            for step in nbh.steps(current):
                node = step["node"]
                if node in provenance or not _allowed(previous, step["rule"]):
                    continue
                arrivals[node].append((current_score * decay * weight[step["rule"]], order,
                                       {"parent": current, "rel": step["rel"], "direction": step["direction"],
                                        "rule": step["rule"], "evidence": step["evidence"],
                                        "conclusion": step["conclusion"], "seed": seed}))
                order += 1
        following = []
        for node, options in sorted(arrivals.items(), key=lambda item: item[1][0][1]):
            best = max(options, key=lambda option: (option[0], -option[1]))
            provenance[node] = {"hop": hop, **best[2], "score": best[0],
                                "alternatives": [option[2] for option in options if option is not best]}
            open_ = [option for option in options if not RULES[option[2]["rule"]].terminal]
            if open_:
                basis = max(open_, key=lambda option: (option[0], -option[1]))
                following.append((node, basis[0], basis[2]["seed"], basis[2]["rule"]))
            if node in candidates:
                added.append((best[0], best[2]["seed"], hop, best[1], node))
        frontier = following
    if merge:
        position = {node: i for i, (node, _) in enumerate(dense)}
        scores = dict(dense)
        for score, *_, node in added:
            scores[node] = max(scores.get(node, -math.inf), score)
        discovered = {node: len(dense) + i for i, (*_, node) in enumerate(added)}
        ranked = sorted(scores.items(), key=lambda item: (-item[1], position.get(item[0], discovered.get(item[0]))))
        return ranked, provenance
    added.sort(key=lambda item: (-item[0], item[1], item[2], item[3]))
    seen = {node for node, _ in head} | {node for *_, node in added}
    tail = [(node, score) for node, score in dense[seeds:] if node not in seen]
    return head + [(node, score) for score, *_, node in added] + tail, provenance


def reasoning_chain(node: str, provenance: dict[str, dict]) -> list[dict]:
    """Primary path from the seed to ``node``: [{rule, name, conclusion, evidence, hop}]."""
    chain = []
    while node is not None and provenance[node]["parent"] is not None:
        step = provenance[node]
        chain.append({"rule": step["rule"], "name": RULES[step["rule"]].name, "conclusion": step["conclusion"],
                      "evidence": step["evidence"], "hop": step["hop"]})
        node = step["parent"]
    return chain[::-1]
