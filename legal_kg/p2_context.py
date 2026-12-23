"""P2 keeps its v2 order. Only surviving IDs are expanded into full, source-backed text."""
from collections import defaultdict
import re

from .context_builder import finish, size, source
from .kg_expansion import PARENT
from .support_scorer import features

ARTICLE = re.compile(r"\bđiều\s+(\d+[a-zđ]?)\b", re.I)


def prune(question, issues, ranked, dense, paths, records, settings):
    """Narrow crowded branches using only v2 search signals, never the reference labels."""
    seeds = set(dense[:settings.seeds])
    direct = set(dense)
    anchor = seeds | set(paths)
    if len(anchor) <= settings.max_nodes:
        return ranked[:settings.limit], {}
    mentioned = set(ARTICLE.findall(question.casefold()))
    terms = features(question).union(*(features(i["text"]) for i in issues))
    phrases = {term for term in terms if " " in term}
    weak = defaultdict(list)
    removed = {}
    for n, _ in ranked:
        if n in direct or n not in paths:
            continue
        links = paths[n]
        origins = {link["seed_id"] for link in links}
        article = n.split("/article-")[-1].split("/")[0]
        if article.casefold() in mentioned:
            continue
        row = records[n]
        shared = phrases & features(row["body_text"])
        # Reverse citations two or more hops away frequently share one generic
        # phrase. Require a second phrase unless a different rule path supports it.
        if all(link.get("hop", 1) > 1 and link.get("rule") == "R4" for link in links):
            if len(shared) < min(2, max(1, len(phrases))):
                removed[n] = "weak_reverse_citation"
                continue
        if shared or len(origins) > 1 or any(link["rel"] == PARENT for link in links):
            continue
        weak[links[0]["seed_id"]].append(n)

    # Keep the first weak link per seed as a bridge even when terminology changes.
    # Strong links, direct dense hits and repeated evidence never compete for this slot.
    removed.update({n: "weak_branch" for branch in weak.values() for n in branch[1:]})
    kept = [pair for pair in ranked if pair[0] not in removed]
    return kept[:settings.limit], removed


def _covers(parent, child):
    """Hierarchy alone cannot prove coverage, particularly in amending provisions."""
    return (child["node_id"].startswith(parent["node_id"] + "/")
            and child["version_id"] == parent["version_id"]
            and child["file"] == parent["file"]
            and child["body"] in parent["body"]
            and all(line in parent["lead"] + "\n" + parent["body"]
                    for line in child["lead"].splitlines()))


def mapped_context(order, records, full_text, *, max_nodes, max_chars, issues=()):
    """Reserve room for exact units before folding them into their containing Articles."""
    units, reasons = {}, {}
    positions = {n: i for i, n in enumerate(order)}

    def lookup(node):
        if node not in units:
            base = records[node]
            row = full_text.get(node)
            if (not row or row["node_id"] != node or base["node_id"] != node
                    or row["embedding_version"] != "node-text-v1"
                    or base["embedding_version"] != "node-text-v2"
                    or any(base[key] != row[key] for key in
                           ("snapshot_id", "graph_hash", "document_id", "source_file", "path_node_ids"))):
                raise ValueError(f"P2 source mapping mismatch for {node}")
            units[node] = source(row)
        return units[node]

    kept = []
    used = 0

    def include(node):
        nonlocal used
        item = lookup(node)
        parent = next((other for other in kept if _covers(other, item)), None)
        if parent:
            parent["covers"].append(node)
            reasons[node] = "covered"
            return
        children = [other for other in kept if _covers(item, other)]
        cost = size(item) - sum(size(other) for other in children)
        if used + cost > max_chars:
            reasons[node] = "char_budget"
            return
        if len(kept) - len(children) >= max_nodes:
            reasons[node] = "node_budget"
            return
        for other in children:
            kept.remove(other)
            item["covers"].extend(other["covers"])
            reasons[other["node_id"]] = "covered"
        kept.append(item)
        reasons[node] = "included"
        used += cost

    # Work on the first P2 window. A long redundant parent must not push out a
    # specific provision in another branch. The final order follows the earliest hit.
    window = order[:max_nodes]
    parents = {n for n in window if any(m.startswith(n + "/") for m in window)}
    for n in window:
        if n not in parents:
            include(n)
    for n in window:
        if n in parents:
            include(n)
    # A free slot may admit another branch when v2 contains a phrase from an
    # issue. Match before reading v1. Never evict an already selected provision.
    missing = sum(reasons[n] == "char_budget" for n in window)
    branches = {n.split("/clause-")[0] for n in window if reasons[n] != "char_budget"}
    pending = [{t for t in features(issue["text"]) if " " in t} for issue in issues]
    for n in order[max_nodes:]:
        if len(kept) >= max_nodes or (not missing and not pending):
            break
        branch = n.split("/clause-")[0]
        match = None
        if not missing:
            if branch in branches:
                continue
            terms = features(records[n]["body_text"])
            match = next((t for t in pending if t & terms), None)
            if not match:
                continue
        include(n)
        if reasons[n] == "included":
            branches.add(branch)
            if missing:
                missing -= 1
            elif match:
                pending.remove(match)

    for item in kept:
        item["covers"].sort(key=positions.get)
        spans = []
        for n in item["covers"]:
            if n == item["node_id"]:
                continue
            child = units[n]
            if item["body"].count(child["body"]) == 1:
                start = item["body"].index(child["body"])
                spans.append({"node_id": n, "address": child["address"],
                              "start": start, "end": start + len(child["body"])})
        if spans:
            item["covered_spans"] = spans
    kept.sort(key=lambda item: positions[item["covers"][0]])
    for n in order:
        reasons.setdefault(n, "node_budget")
    return finish(kept, reasons)
