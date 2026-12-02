"""Store one k-hop reasoning trace in Neo4j so Neo4j Browser can draw it next to the KG.

A trace is a separate layer on top of a loaded snapshot; KG nodes and edges are never changed:

    (t:ReasoningTrace {id, snapshot_id, question, name, model, pipeline, hops, created_at})
    (t)-[:SEED {rank, score}]->(:KGNode)                       top dense nodes the expansion started from
    (t)-[:RETURNED {rank, score, source, hop, matches_expected}]->(:KGNode)   nodes kept in the context budget
    (t)-[:EXPECTED]->(:KGNode)                                 the --expect address, when given
    (a:KGNode)-[:INFERRED {trace_id, hop, rel, direction, seed, first, supporting,
                           rule, evidence, conclusion}]->(b:KGNode)   rule/evidence/conclusion: pipeline onto

INFERRED always points along the inference (provenance parent → node). ``rel`` is the KG relation
(REFERS_TO / GUIDES / DETAILS) or PARENT_ARTICLE, and ``direction`` is how the real edge runs
(``out``, ``in`` or ``up``). Every shortest path is stored: ``first`` marks the path that set the
node's score, the others reach the same node at the same hop. A step that folded duplicated Point
citations into their Clause has no single real KG edge, which is why the trace stores its own edge
instead of pointing at KG edges. ``matches_expected`` is true for a returned node that is the
expected node or lies inside it (any Clause/Point of an expected Article).
"""
from __future__ import annotations

from datetime import datetime, timezone
import re

from .kg_expansion import inference_edges
from .models import fingerprint
from .repository import LoadError

TRACE_ID = re.compile(r"^[0-9a-f]{16}$")
NAME_LENGTH = 60


def trace_id(snapshot_id: str, model: str, pipeline: str, hops: int, question: str) -> str:
    """Stable per (snapshot, model, pipeline, hops, question): asking again replaces the trace."""
    return fingerprint([snapshot_id, model, pipeline, hops, question])[:16]


def inside(node: str, expected) -> bool:
    """Same rule as ask.matches: the node is an expected node or one of its descendants."""
    return any(node == e or node.startswith(e + "/") for e in expected)


def build_trace(question: str, *, model: str, pipeline: str, hops: int, snapshot_id: str,
                seeds: list[tuple[str, float]], ranked: list[tuple[str, float, str]], provenance: dict[str, dict],
                expected: list[str], supporting) -> dict:
    """Plain dict for write_trace; ``ranked`` is ask.rank output, ``supporting`` holds supporting_edges tuples."""
    support = {(parent, node) for parent, node, *_ in supporting}
    name = " ".join(question.split())
    returned = [{"id": n, "rank": i, "score": float(s), "source": src, "hop": provenance.get(n, {}).get("hop"),
                 "matches_expected": inside(n, expected)} for i, (n, s, src) in enumerate(ranked, 1)]
    return {
        "id": trace_id(snapshot_id, model, pipeline, hops, question),
        "snapshot_id": snapshot_id, "question": question,
        "name": name if len(name) <= NAME_LENGTH else name[:NAME_LENGTH - 1] + "…",
        "model": model, "pipeline": pipeline, "hops": hops,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "expected_rank": next((r["rank"] for r in returned if r["matches_expected"]), None),
        "seeds": [{"id": n, "rank": i, "score": float(s)} for i, (n, s) in enumerate(seeds, 1)],
        "returned": returned,
        "expected": [{"id": n} for n in expected],
        "steps": sorted(({**edge, "seed": edge["seed"] + 1, "supporting": (edge["parent"], edge["node"]) in support}
                         for edge in inference_edges(provenance)),
                        key=lambda s: (s["hop"], not s["first"], s["seed"], s["node"], s["parent"])),
    }


def view_cypher(trace: str) -> str:
    """Query for Neo4j Browser: trace links, every INFERRED step and the CONTAINS paths that place each
    node inside its Article (e.g. Điều 98 → Khoản 1 → Điểm a), so parts of an expected Article show up."""
    if not TRACE_ID.match(trace):
        raise ValueError(f"Invalid trace id: {trace!r}")
    lines = [
        f'MATCH p = (t:ReasoningTrace {{id: "{trace}"}})-[:SEED|RETURNED|EXPECTED]->(:KGNode)',
        "WITH collect(p) AS links",
        f'OPTIONAL MATCH q = (:KGNode)-[:INFERRED {{trace_id: "{trace}"}}]->(:KGNode)',
        "WITH links, collect(q) AS steps",
        "WITH links, steps, [x IN links | last(nodes(x))] + reduce(acc = [], s IN steps | acc + nodes(s)) AS members",
        "UNWIND members AS m",
        "OPTIONAL MATCH c = (:Article)-[:CONTAINS*1..3]->(m)",
        "RETURN links, steps, collect(DISTINCT c) AS structure",
    ]
    return "\n".join(lines)


def _delete(tx, snapshot_id: str, ids: list[str] | None) -> int:
    """Delete INFERRED edges and trace nodes of one snapshot (all of them when ids is None)."""
    record = tx.run(
        "MATCH (t:ReasoningTrace {snapshot_id: $snapshot_id}) WHERE $ids IS NULL OR t.id IN $ids "
        "OPTIONAL MATCH ()-[r:INFERRED {trace_id: t.id}]->() DELETE r "
        "WITH DISTINCT t DETACH DELETE t RETURN count(t) AS deleted",
        snapshot_id=snapshot_id, ids=ids).single()
    return record["deleted"] if record else 0


def _write(tx, trace: dict) -> dict:
    ready = tx.run("MATCH (s:KGSnapshot {id: $id, state: 'ready'}) RETURN s.id AS id", id=trace["snapshot_id"]).single()
    if ready is None:
        raise LoadError(f"Snapshot {trace['snapshot_id']} is not loaded and ready in Neo4j; "
                        "run: python -m legal_kg.cli load")
    replaced = _delete(tx, trace["snapshot_id"], [trace["id"]])
    props = {k: trace[k] for k in ("id", "snapshot_id", "question", "name", "model", "pipeline", "hops", "created_at",
                                   "expected_rank") if trace.get(k) is not None}
    tx.run("CREATE (t:ReasoningTrace) SET t = $props", props=props).consume()
    counts = {}
    for key, rel, fields in (("seeds", "SEED", "rank: row.rank, score: row.score"),
                             ("returned", "RETURNED", "rank: row.rank, score: row.score, source: row.source, hop: row.hop, "
                              "matches_expected: row.matches_expected"),
                             ("expected", "EXPECTED", "")):
        record = tx.run(
            "MATCH (t:ReasoningTrace {id: $trace}) UNWIND $rows AS row "
            "MATCH (n:KGNode {snapshot_id: $snapshot_id, id: row.id}) "
            f"CREATE (t)-[r:{rel}{' {' + fields + '}' if fields else ''}]->(n) RETURN count(r) AS written",
            trace=trace["id"], rows=trace[key], snapshot_id=trace["snapshot_id"]).single()
        counts[key] = _checked(record, trace[key], key)
    record = tx.run(
        "UNWIND $rows AS row "
        "MATCH (a:KGNode {snapshot_id: $snapshot_id, id: row.parent}) "
        "MATCH (b:KGNode {snapshot_id: $snapshot_id, id: row.node}) "
        "CREATE (a)-[r:INFERRED {trace_id: $trace, hop: row.hop, rel: row.rel, direction: row.direction, "
        "seed: row.seed, first: row.first, supporting: row.supporting, rule: row.rule, evidence: row.evidence, "
        "conclusion: row.conclusion}]->(b) RETURN count(r) AS written",
        rows=trace["steps"], snapshot_id=trace["snapshot_id"], trace=trace["id"]).single()
    counts["steps"] = _checked(record, trace["steps"], "steps")
    return {"trace_id": trace["id"], "replaced": bool(replaced), "counts": counts, "cypher": view_cypher(trace["id"])}


def _checked(record, rows: list, what: str) -> int:
    written = record["written"] if record else 0
    if written != len(rows):
        raise LoadError(f"Trace {what}: wrote {written} of {len(rows)}; some nodes are missing from the snapshot")
    return written


def write_trace(driver, trace: dict, *, database: str = "neo4j") -> dict:
    """Replace the trace with the same id in one transaction; nothing is written if any node is missing."""
    if not TRACE_ID.match(trace["id"]):
        raise ValueError(f"Invalid trace id: {trace['id']!r}")
    with driver.session(database=database) as session:
        session.run("CREATE CONSTRAINT reasoning_trace_id IF NOT EXISTS "
                    "FOR (t:ReasoningTrace) REQUIRE t.id IS UNIQUE").consume()
        return session.execute_write(_write, trace)


def list_traces(driver, snapshot_id: str, *, database: str = "neo4j") -> list[dict]:
    query = ("MATCH (t:ReasoningTrace {snapshot_id: $snapshot_id}) "
             "OPTIONAL MATCH ()-[r:INFERRED {trace_id: t.id}]->() "
             "RETURN t.id AS id, t.question AS question, t.model AS model, t.pipeline AS pipeline, "
             "t.hops AS hops, t.created_at AS created_at, count(r) AS steps ORDER BY created_at DESC, id")
    with driver.session(database=database) as session:
        return session.execute_read(lambda tx: [dict(r) for r in tx.run(query, snapshot_id=snapshot_id)])


def delete_traces(driver, snapshot_id: str, trace: str | None = None, *, database: str = "neo4j") -> int:
    """Delete one trace or every trace of a snapshot; KG nodes and edges are untouched."""
    if trace is not None and not TRACE_ID.match(trace):
        raise ValueError(f"Invalid trace id: {trace!r}")
    with driver.session(database=database) as session:
        return session.execute_write(_delete, snapshot_id, None if trace is None else [trace])
