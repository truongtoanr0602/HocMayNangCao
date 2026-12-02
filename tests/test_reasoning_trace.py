import copy

import pytest

from legal_kg.reasoning_trace import (build_trace, delete_traces, list_traces, trace_id, view_cypher,
                                      write_trace)
from legal_kg.repository import LoadError

SNAP = "s" * 64
QUESTION = 'Làm thêm "ban đêm"} được trả lương thế nào?'
PROVENANCE = {
    "seed": {"hop": 0, "seed": 0, "parent": None, "rel": None, "direction": None},
    "art": {"hop": 1, "seed": 0, "parent": "seed", "rel": "PARENT_ARTICLE", "direction": "up"},
    "other": {"hop": 1, "seed": 0, "parent": "seed", "rel": "REFERS_TO", "direction": "out"},
    "far": {"hop": 2, "seed": 0, "parent": "art", "rel": "GUIDES", "direction": "in"},
}


def make_trace(**changes):
    values = dict(model="e5-base", pipeline="khop", hops=2, snapshot_id=SNAP, seeds=[("seed", .9)],
                  ranked=[("seed", .9, "dense"), ("art", .81, "KG"), ("far", .73, "KG")], provenance=PROVENANCE,
                  expected=["far"], supporting={("seed", "art", "PARENT_ARTICLE", "up"), ("art", "far", "GUIDES", "in")})
    values.update(changes)
    return build_trace(QUESTION, **values)


def test_trace_keeps_every_provenance_step_and_marks_the_supporting_path():
    trace = make_trace()
    assert trace["id"] == trace_id(SNAP, "e5-base", "khop", 2, QUESTION) == make_trace()["id"]
    assert trace["id"] != make_trace(hops=3)["id"]
    assert [(s["parent"], s["node"], s["hop"], s["rel"], s["supporting"]) for s in trace["steps"]] == [
        ("seed", "art", 1, "PARENT_ARTICLE", True), ("seed", "other", 1, "REFERS_TO", False),
        ("art", "far", 2, "GUIDES", True)]
    assert trace["steps"][2]["direction"] == "in" and trace["steps"][0]["seed"] == 1
    assert [(r["id"], r["rank"], r["hop"]) for r in trace["returned"]] == [("seed", 1, 0), ("art", 2, 1), ("far", 3, 2)]
    assert trace["seeds"] == [{"id": "seed", "rank": 1, "score": .9}] and trace["expected"] == [{"id": "far"}]


def test_view_cypher_draws_trace_links_and_steps_and_rejects_foreign_ids():
    query = view_cypher("0123456789abcdef")
    assert 'ReasoningTrace {id: "0123456789abcdef"}' in query and 'INFERRED {trace_id: "0123456789abcdef"}' in query
    with pytest.raises(ValueError):
        view_cypher('x"}) DETACH DELETE n //')


class Result:
    def __init__(self, records=()):
        self.records = list(records)

    def single(self):
        return self.records[0] if self.records else None

    def consume(self):
        return None

    def __iter__(self):
        return iter(self.records)


class Driver:
    def __init__(self, nodes, ready=True):
        self.nodes = set(nodes)
        self.ready = ready
        self.traces, self.links, self.inferred = {}, [], []
        self.queries = []

    def session(self, **kwargs):
        return Session(self)


class Session:
    def __init__(self, driver):
        self.driver = driver

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def run(self, query, **params):
        assert query.startswith("CREATE CONSTRAINT reasoning_trace_id")
        return Result()

    def _transaction(self, callback, *args):
        staged = copy.deepcopy(self.driver)
        value = callback(Transaction(staged), *args)
        self.driver.__dict__.update(staged.__dict__)  # commit only when the callback succeeded
        return value

    execute_write = execute_read = _transaction


class Transaction:
    def __init__(self, driver):
        self.driver = driver

    def run(self, query, **params):
        d = self.driver
        d.queries.append(query)
        assert QUESTION not in query  # text only travels as parameters
        if query.startswith("MATCH (s:KGSnapshot"):
            return Result([{"id": params["id"]}] if d.ready else [])
        if "DETACH DELETE t" in query:
            ids = [t for t, v in d.traces.items() if v["snapshot_id"] == params["snapshot_id"]
                   and (params["ids"] is None or t in params["ids"])]
            for t in ids:
                del d.traces[t]
            d.links = [l for l in d.links if l[0] not in ids]
            d.inferred = [r for r in d.inferred if r["trace_id"] not in ids]
            return Result([{"deleted": len(ids)}])
        if query.startswith("CREATE (t:ReasoningTrace)"):
            d.traces[params["props"]["id"]] = params["props"]
            return Result()
        if "INFERRED {trace_id: $trace" in query:
            rows = [r for r in params["rows"] if {(SNAP, r["parent"]), (SNAP, r["node"])} <= d.nodes]
            d.inferred += [{"trace_id": params["trace"], **r} for r in rows]
            return Result([{"written": len(rows)}])
        if query.startswith("MATCH (t:ReasoningTrace {id: $trace}) UNWIND"):
            kind = query.split("[r:")[1].split(" ")[0].split("]")[0]
            rows = [r for r in params["rows"] if (params["snapshot_id"], r["id"]) in d.nodes]
            d.links += [(params["trace"], kind, r["id"]) for r in rows]
            return Result([{"written": len(rows)}])
        if query.startswith("MATCH (t:ReasoningTrace {snapshot_id"):
            return Result([{"id": t, "question": v["question"]} for t, v in d.traces.items()])
        raise AssertionError(query)


NODES = {(SNAP, n) for n in PROVENANCE}


def test_write_replaces_the_same_trace_and_delete_leaves_the_kg_alone():
    driver = Driver(NODES)
    first = write_trace(driver, make_trace())
    assert first["counts"] == {"seeds": 1, "returned": 3, "expected": 1, "steps": 3} and not first["replaced"]
    assert write_trace(driver, make_trace())["replaced"]
    assert len(driver.traces) == 1 and len(driver.inferred) == 3 and len(driver.links) == 5
    assert ("%s" % first["trace_id"], "EXPECTED", "far") in driver.links
    assert not any("EXPECTED {" in q for q in driver.queries)
    other = write_trace(driver, make_trace(hops=3))
    assert len(list_traces(driver, SNAP)) == 2
    assert delete_traces(driver, SNAP, first["trace_id"]) == 1
    assert set(driver.traces) == {other["trace_id"]} and all(r["trace_id"] == other["trace_id"] for r in driver.inferred)
    assert delete_traces(driver, SNAP) == 1 and not driver.traces and not driver.inferred and driver.nodes == NODES


def test_missing_snapshot_or_node_writes_nothing():
    with pytest.raises(LoadError, match="cli load"):
        write_trace(Driver(NODES, ready=False), make_trace())
    driver = Driver(NODES - {(SNAP, "far")})
    with pytest.raises(LoadError, match="missing"):
        write_trace(driver, make_trace())
    assert not driver.traces and not driver.links and not driver.inferred
    with pytest.raises(ValueError):
        delete_traces(driver, SNAP, "not-a-trace")


def test_alternative_paths_and_parts_of_the_expected_article_are_marked():
    article, clause2, clause3, point = "a98", "a98/clause-2", "a98/clause-3", "a98/clause-1/point-a"
    provenance = {
        clause3: {"hop": 0, "seed": 0, "parent": None, "rel": None, "direction": None, "alternatives": []},
        clause2: {"hop": 0, "seed": 1, "parent": None, "rel": None, "direction": None, "alternatives": []},
        point: {"hop": 0, "seed": 2, "parent": None, "rel": None, "direction": None, "alternatives": []},
        article: {"hop": 1, "seed": 0, "parent": clause3, "rel": "PARENT_ARTICLE", "direction": "up",
                  "alternatives": [{"parent": clause2, "rel": "PARENT_ARTICLE", "direction": "up", "seed": 1},
                                   {"parent": point, "rel": "PARENT_ARTICLE", "direction": "up", "seed": 2}]},
    }
    from legal_kg.kg_expansion import supporting_edges
    trace = build_trace("q", model="m", pipeline="khop", hops=1, snapshot_id=SNAP,
                        seeds=[(clause3, .9), (clause2, .8), (point, .7)],
                        ranked=[("other", .95, "dense"), (clause3, .9, "dense"), (clause2, .8, "dense"),
                                (point, .7, "dense"), (article, .8, "KG")],
                        provenance=provenance, expected=[article],
                        supporting=supporting_edges(provenance, [article]))
    assert [(s["parent"], s["first"], s["seed"], s["supporting"]) for s in trace["steps"]] == [
        (clause3, True, 1, True), (clause2, False, 2, True), (point, False, 3, True)]
    assert [r["matches_expected"] for r in trace["returned"]] == [False, True, True, True, True]
    assert trace["expected_rank"] == 2
    query = view_cypher(trace["id"])
    assert "(:Article)-[:CONTAINS*1..3]->(m)" in query and query.endswith("AS structure")
    driver = Driver({(SNAP, n) for n in [*provenance, "other"]})
    assert write_trace(driver, trace)["counts"]["steps"] == 3
    assert driver.traces[trace["id"]]["expected_rank"] == 2


def test_ontology_rule_evidence_and_conclusion_reach_the_inferred_edges():
    provenance = {
        "seed": {"hop": 0, "seed": 0, "parent": None, "rel": None, "direction": None, "rule": None,
                 "evidence": None, "conclusion": None, "alternatives": []},
        "far": {"hop": 1, "seed": 0, "parent": "seed", "rel": "REFERS_TO", "direction": "in", "rule": "R5",
                "evidence": "vi phạm ngừng việc", "conclusion": "Vi phạm seed bị xử phạt theo far.",
                "alternatives": []},
    }
    trace = build_trace("q", model="m", pipeline="onto", hops=1, snapshot_id=SNAP, seeds=[("seed", .9)],
                        ranked=[("seed", .9, "dense"), ("far", .7, "KG")], provenance=provenance,
                        expected=[], supporting=set())
    assert [(s["rule"], s["evidence"], s["conclusion"]) for s in trace["steps"]] == [
        ("R5", "vi phạm ngừng việc", "Vi phạm seed bị xử phạt theo far.")]
    driver = Driver({(SNAP, "seed"), (SNAP, "far")})
    write_trace(driver, trace)
    assert driver.inferred[0]["rule"] == "R5" and any("rule: row.rule" in q for q in driver.queries)
