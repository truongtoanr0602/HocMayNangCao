from legal_kg.ask import address_of, matches, rank
from legal_kg.kg_expansion import Neighbourhood


class FakeRouter:
    def __init__(self, routes):
        self.routes = routes

    def route(self, question):
        return self.routes


class FakeNeighbourhood(Neighbourhood):
    def __init__(self, expansions):
        self._expansions = expansions

    def expansions(self, node):
        return self._expansions.get(node, [])


def test_address_comes_from_the_embedding_header():
    record = {"node_id": "doc-01/article-113", "document_id": "doc-01",
              "embedding_text": "Văn bản: Bộ luật Lao động 2019\nSố hiệu: 45/2019/QH14\n"
                                "Địa chỉ: Chương VII > Điều 113: Nghỉ hằng năm\nNội dung:\n..."}
    assert address_of(record) == ("Bộ luật Lao động 2019", "Chương VII > Điều 113: Nghỉ hằng năm")


def test_expected_address_matches_itself_and_descendants_only():
    expected = ["doc-01/chapter-VII/article-113"]
    assert matches("doc-01/chapter-VII/article-113/clause-1", expected)
    assert matches("doc-01/chapter-VII/article-113", expected)
    assert not matches("doc-01/chapter-VII/article-1130", expected)
    assert not matches("doc-01/chapter-VII", expected)


def test_pipelines_keep_budget_and_label_sources():
    dense = [("a", .9), ("b", .8), ("c", .7)]
    chars = {"a": 10, "b": 10, "c": 10, "p": 10, "r": 10}
    context = dict(neighbourhood=FakeNeighbourhood({"a": ["p"]}), router=FakeRouter(["r"]), chars=chars)
    assert rank(dense, "p1", question="q", max_nodes=2, max_chars=100, **context) == [
        ("a", .9, "dense"), ("b", .8, "dense")]
    p2 = rank(dense, "p2", question="q", max_nodes=10, max_chars=100, **context)
    assert [(n, src) for n, _, src in p2] == [("a", "dense"), ("b", "dense"), ("c", "dense"), ("p", "KG")]
    # A node that is both a lower dense hit and a seed's neighbour arrives through the KG step.
    deep = [("a", .9), ("b", .8), ("c", .7), ("d", .6), ("e", .5), ("p", .1)]
    chars.update({"d": 10, "e": 10})
    p2 = rank(deep, "p2", question="q", max_nodes=10, max_chars=100, **context)
    assert p2[5] == ("p", .9 * .9, "KG")
    routed = rank(dense, "router-p2", question="q", max_nodes=2, max_chars=100, **context)
    assert routed == [("r", .9, "router"), ("a", .9, "dense")]


class FakeKHop:
    def __init__(self, steps):
        self._steps = steps

    def steps(self, node):
        return self._steps.get(node, [])


def test_khop_pipeline_labels_additions_and_returns_provenance():
    dense = [("a", .9), ("b", .8)]
    chars = {n: 10 for n in "abpq"}
    khop = FakeKHop({"a": [("p", "REFERS_TO", "out")], "p": [("q", "GUIDES", "in")]})
    context = dict(neighbourhood=FakeNeighbourhood({}), router=FakeRouter([]), chars=chars, khop=khop)
    provenance = {}
    ranked = rank(dense, "khop", question="q", max_nodes=10, max_chars=100, hops=2, provenance=provenance, **context)
    assert [(n, src) for n, _, src in ranked] == [("a", "dense"), ("b", "dense"), ("p", "KG"), ("q", "KG")]
    assert provenance["q"] == {"hop": 2, "seed": 0, "parent": "p", "rel": "GUIDES", "direction": "in",
                              "alternatives": []}
    assert [n for n, _, _ in rank(dense, "khop", question="q", max_nodes=10, max_chars=100, hops=1,
                                  **context)] == ["a", "b", "p"]


def test_neo4j_trace_requires_the_khop_pipeline():
    import pytest

    from legal_kg.ask import main
    with pytest.raises(SystemExit) as stopped:
        main(["câu hỏi", "--pipeline", "p1", "--neo4j"])
    assert stopped.value.code == 2  # argparse error, before any model or Neo4j connection
