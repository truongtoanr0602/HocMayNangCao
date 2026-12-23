from legal_kg.ask import address_of, matches, rank
from legal_kg.kg_expansion import Neighbourhood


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
    context = dict(neighbourhood=FakeNeighbourhood({"a": ["p"]}), chars=chars)
    assert rank(dense, "p1", max_nodes=2, max_chars=100, **context) == [
        ("a", .9, "dense"), ("b", .8, "dense")]
    p2 = rank(dense, "p2", max_nodes=10, max_chars=100, **context)
    assert [(n, src) for n, _, src in p2] == [("a", "dense"), ("b", "dense"), ("c", "dense"), ("p", "KG")]
    # A node that is both a lower dense hit and a seed's neighbour arrives through the KG step.
    deep = [("a", .9), ("b", .8), ("c", .7), ("d", .6), ("e", .5), ("p", .1)]
    chars.update({"d": 10, "e": 10})
    p2 = rank(deep, "p2", max_nodes=10, max_chars=100, **context)
    assert p2[5] == ("p", .9 * .9, "KG")


def test_optional_neo4j_retrieval_selects_the_requested_pipeline(monkeypatch):
    import pytest

    from legal_kg import qa_cli
    from legal_kg.ask import main
    calls = []
    monkeypatch.setattr(qa_cli, "run_qa", lambda args, _: calls.append(
        (args.neo4j, args.text_version, args.hops, args.gemini, args.neo4j_key)))
    main(["câu hỏi", "--pipeline", "p1", "--neo4j"])
    main(["câu hỏi", "--pipeline", "p2", "--neo4j", "--neo4j-key", "vn-embedding-v2", "--gemini"])
    assert calls == [(True, "v1", None, False, None), (True, "v2", 2, True, "vn-embedding-v2")]
    with pytest.raises(SystemExit) as stopped:
        main(["câu hỏi", "--neo4j-key", "invalid"])
    assert stopped.value.code == 2  # argparse error, before any model or Neo4j connection
