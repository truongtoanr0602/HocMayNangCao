"""Fixed-depth traversal for P2. Rule paths guide retrieval, never legal conclusions."""
from __future__ import annotations

from collections import defaultdict
import re

from .kg_expansion import DEFAULTS, PARENT, OneHopPaths
from .models import GraphPayload
from .ontology import INHERITED, RULES, TITLE_MATCH, VERBS, classify, conclusion
from .query_view import KGTree
from .ontology_derive import approved_matches

DEFAULT_HOPS = 2
MAX_HOPS = 3
MAX_FANOUT = 15
SANCTIONS = re.compile(r"\b(?:phạt|chế tài|xử lý vi phạm|(?:nghị định|nđ)\s+(?:số\s+)?12(?:/2022)?)\b", re.I)


class OntologyNeighbourhood(OneHopPaths):
    """Shared graph topology for baseline P2 and the rule-guided P2 traversal."""

    def __init__(self, graph: GraphPayload, *, records=None, derived=(), tree=None,
                 max_fanout=MAX_FANOUT, disabled=()):
        super().__init__(graph)
        unknown = set(disabled) - set(RULES)
        if unknown:
            raise ValueError(f"Unknown rules: {sorted(unknown)}")
        if max_fanout < 1:
            raise ValueError("Invalid fanout")
        self.tree = tree or KGTree(graph)
        self.max_fanout = max_fanout
        self.disabled = set(disabled)
        self.review = {"enabled": False}
        if records is not None:
            derived, self.review = approved_matches(graph, records, self)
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
        source, target = (other, node) if direction == "in" else (node, other)
        if kind == PARENT:
            source, target = other, node
        elif kind in (INHERITED, TITLE_MATCH):
            # The underlying match concerns the Article, even for a Clause seed.
            source, target = other, extra["article"]
        return {"node": other, "parent": node, "source": source, "target": target,
                "rel": kind, "direction": direction, "rule": rule, "evidence": evidence,
                "conclusion": text, **extra}

    def _compute(self, node: str) -> list[dict]:
        found = []
        article = node if self.labels[node] == "Article" else self.article(node)
        if article and node != article and "R1" not in self.disabled:
            found.append(self._step(node, article, PARENT, "up", "R1", "CONTAINS"))
        for other, link in self.links.get(node, ()):
            kind, direction = link["rel"], link["direction"]
            rule = classify(kind, direction, node, other)
            if not rule or rule in self.disabled or other == node:
                continue
            quotes = [e["quote"] for e in link["evidence"]]
            found.append(self._step(node, other, kind, direction, rule, " | ".join(quotes)))
        seen = {s["node"] for s in found} | {node}
        extra = []
        if "R2c" not in self.disabled and article and node != article:
            for other, link in self.links.get(article, ()):
                kind = link["rel"]
                if kind in VERBS and link["direction"] == "in" and other not in seen:
                    seen.add(other)
                    quotes = [e["quote"] for e in link["evidence"]]
                    extra.append(self._step(node, other, INHERITED, "in", "R2c", " | ".join(quotes),
                                            verb_kind=kind, article=article))
        if "R6" not in self.disabled:
            # Title matches belong to an Article; its Clauses/Points inherit them (as R2c does for guidance).
            by_target = defaultdict(list)  # one step per sanction provision, all matched phrases together
            for edge in self.title_matches.get(article, ()) if article else ():
                by_target[edge["target"]].append(edge)
            for target, edges in sorted(by_target.items()):
                if target not in seen:
                    seen.add(target)
                    phrases = "”, “".join(dict.fromkeys(e["phrase"] for e in edges))
                    quotes = list(dict.fromkeys(e["evidence_quote"] for e in edges))
                    extra.append(self._step(node, target, TITLE_MATCH, "in", "R6", " | ".join(quotes), phrase=phrases,
                                            article=article))
        # Apply a single bound even when many inherited or title matches are available.
        ordered = sorted(found + extra, key=lambda s: (
            s["rule"] != "R1", -RULES[s["rule"]].weight, s["rule"] == "R6", s["node"], s["rel"]))
        return ordered[:self.max_fanout]


def expand_onto(dense, nbh, *, candidates, k=DEFAULT_HOPS, seeds=DEFAULTS["seeds"],
                decay=DEFAULTS["decay"], primary_slots=0, allow_title_match=True):
    """Keep the strongest licensed shortest route per seed and traversal state."""
    if type(k) is not int or not 1 <= k <= MAX_HOPS:
        raise ValueError("Invalid P2 hop limit")
    head = dense[:seeds]
    provenance = {n: {"hop": 0, "seed": i, "seed_id": n, "rule": None, "score": score,
                      "chain": [], "alternatives": []} for i, (n, score) in enumerate(head)}
    frontier = list(provenance.items())
    for hop in range(1, k + 1):
        arrivals = defaultdict(list)
        for current, prev in frontier:
            for edge in nbh.steps(current):
                node, rule = edge["node"], RULES[edge["rule"]]
                if not allow_title_match and rule.id == "R6":
                    continue
                if node not in candidates or node in provenance:
                    continue
                if prev["rule"] and rule.reverse and RULES[prev["rule"]].reverse:
                    continue
                step = {**edge, "hop": hop, "name": rule.name}
                arrivals[node].append({**step, "seed": prev["seed"], "seed_id": prev["seed_id"],
                                       "score": prev["score"] * decay * rule.weight,
                                       "chain": prev["chain"] + [step]})
        frontier = []
        for node, choices in arrivals.items():
            choices.sort(key=lambda step: (-step["score"], step["seed"]))
            provenance[node] = {**choices[0], "alternatives": choices[1:]}
            states = set()
            for choice in choices:
                rule = RULES[choice["rule"]]
                state = (choice["seed"], rule.reverse)
                if rule.terminal or state in states:
                    continue
                states.add(state)
                frontier.append((node, choice))
        if not frontier:
            break

    # Preserve the P2 seed order and explicit one-hop links. Within a seed the
    # parent comes first, then neighbours in ID order, as in the original P2.
    direct = [n for n, step in provenance.items()
              if step["hop"] == 1 and step["rule"] not in {"R2c", "R6"}]
    direct.sort(key=lambda n: (provenance[n]["seed"], provenance[n]["rule"] != "R1", n))
    first = head + [(n, provenance[n]["score"]) for n in direct]
    seen = {n for n, _ in first}

    # Protect a dense candidate for each issue when a folded source frees a slot.
    for node, score in dense:
        if len(first) >= primary_slots:
            break
        if node not in seen:
            first.append((node, score))
            seen.add(node)
    inferred = [(n, step["score"]) for n, step in provenance.items() if n not in seen]
    inferred.sort(key=lambda pair: -pair[1])
    tail = [pair for pair in dense if pair[0] not in seen and pair[0] not in provenance]
    return first + inferred + tail, provenance
