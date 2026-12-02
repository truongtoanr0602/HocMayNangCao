import pytest

from legal_kg.build import build_graph
from legal_kg.kg_expansion import (PARENT, KHopNeighbourhood, Neighbourhood, apply_budget, expand, expand_k,
                                 inference_edges, provenance_path, supporting_edges)
from legal_kg.router import DirectRouter
from test_kg_build import row

POINT = "doc-01/article-10/clause-1/point-%C4%91"
CLAUSE_10 = "doc-01/article-10/clause-1"
ARTICLE_10 = "doc-01/article-10"
CLAUSE_11 = "doc-01/article-11/clause-2"
ARTICLE_11 = "doc-01/article-11"
OTHER = "doc-02/article-10"


def path(*parts):
    return [dict(zip(("type", "number", "title"), part)) for part in parts]


@pytest.fixture(scope="module")
def graph():
    article_10, article_11 = ("article", "10", "Điều mười"), ("article", "11", "Điều mười một")
    return build_graph([
        row("c1", text="đ) Điểm đ", structure_path=path(article_10, ("clause", "1", "1. Khoản một"),
                                                        ("point", "đ", "đ) Điểm đ"))),
        row("c2", chunk_index=2, text="Khoản hai theo quy định tại Điều 10 của Văn bản này.",
            structure_path=path(article_11, ("clause", "2", "2. Khoản hai")),
            references=[{"type": "REFERS_TO", "target": {"document_id": "doc-01", "article": "10"},
                         "evidence": "quy định tại Điều 10"}]),
        row("d2", document_id="doc-02", title="Nghị định khác 2026", document_number="02/2026/NĐ-CP",
            short_title="NĐ 02/2026", text="x", structure_path=path(("article", "10", "Điều mười"))),
    ])


def test_expansions_add_parent_article_then_semantic_neighbours_in_both_directions(graph):
    hood = Neighbourhood(graph)
    assert hood.article(POINT) == ARTICLE_10
    assert hood.expansions(CLAUSE_11) == [ARTICLE_11, ARTICLE_10]  # outgoing REFERS_TO
    assert hood.expansions(ARTICLE_10) == [CLAUSE_11]  # incoming edge, no parent for an Article


def test_expand_puts_expansions_after_seeds_and_deduplicates(graph):
    hood = Neighbourhood(graph)
    candidates = {POINT, CLAUSE_10, ARTICLE_10, CLAUSE_11, ARTICLE_11, OTHER}
    dense = [(CLAUSE_11, .9), (POINT, .8), (OTHER, .7), (ARTICLE_10, .6)]
    ranked = expand(dense, hood, seeds=2, decay=.5, candidates=candidates)
    # Seeds, then ARTICLE_11/ARTICLE_10 (.45, seed 0) before nothing new from POINT, then dense tail.
    assert [n for n, _ in ranked] == [CLAUSE_11, POINT, ARTICLE_11, ARTICLE_10, OTHER]
    assert dict(ranked)[ARTICLE_11] == pytest.approx(.45)
    assert expand(dense, hood, seeds=2, decay=.5, candidates={CLAUSE_11, POINT, OTHER}) == [
        (CLAUSE_11, .9), (POINT, .8), (OTHER, .7), (ARTICLE_10, .6)]


def test_budget_limits_nodes_and_characters_and_skips_oversized_nodes():
    ranked = [("a", 1.), ("big", .9), ("b", .8), ("a", .7), ("c", .6), ("d", .5)]
    chars = {"a": 4, "big": 100, "b": 4, "c": 4, "d": 1}
    assert [n for n, _ in apply_budget(ranked, chars, max_nodes=3, max_chars=10)] == ["a", "b", "d"]
    assert [n for n, _ in apply_budget(ranked, chars, max_nodes=2, max_chars=1000)] == ["a", "big"]


@pytest.mark.parametrize("question,expected", [
    ("Điểm đ khoản 1 Điều 10 Văn bản quy định gì?", [POINT]),
    ("điem đ khoan 1 dieu 10 van ban", [POINT]),
    ("Khoản 1 Điều 10 01/2026 nói gì?", [CLAUSE_10]),
    ("Điều 10 NĐ 02/2026 quy định gì?", [OTHER]),
    ("Điều 10 Nghị định khác quy định gì?", [OTHER]),
    ("Khoản 9 Điều 10 Văn bản", [ARTICLE_10]),
    ("Điều 10 và Điều 11 Văn bản", [ARTICLE_10, ARTICLE_11]),
])
def test_router_resolves_explicit_addresses(graph, question, expected):
    assert DirectRouter(graph).route(question) == expected


@pytest.mark.parametrize("question", [
    "Điều 10 quy định gì?",                       # no document named
    "Điều 99 Văn bản",                            # article missing
    "Điều 10 Văn bản và NĐ 02/2026",              # two documents
    "Người lao động được nghỉ mấy ngày?",         # no address
])
def test_router_returns_nothing_when_unsure(graph, question):
    assert DirectRouter(graph).route(question) == []


# --- k-hop expansion -------------------------------------------------------------------------

A20, A30, A40, A50 = (f"doc-01/article-{n}" for n in (20, 30, 40, 50))
K20 = f"{A20}/clause-1"
PA, PB = f"{K20}/point-a", f"{K20}/point-b"


def ref(article, quote):
    return [{"type": "REFERS_TO", "target": {"document_id": "doc-01", "article": article}, "evidence": quote}]


@pytest.fixture(scope="module")
def chain():
    """Points a/b of Điều 20 both cite Điều 30 (inherited lead-in); Điều 30 cites Điều 40; Điều 50 is alone."""
    a20, clause = ("article", "20", "Điều hai mươi"), ("clause", "1", "1. Khoản một")
    lead_in = "1. Trường hợp theo Điều 30 của Văn bản này:"
    return build_graph([
        row("p1", text=f"{lead_in}\na) Điểm a", structure_path=path(a20, clause, ("point", "a", "a) Điểm a"))),
        row("p2", chunk_index=2, text=f"{lead_in}\nb) Điểm b",
            structure_path=path(a20, clause, ("point", "b", "b) Điểm b"))),
        row("a30", chunk_index=3, text="Điều 30 áp dụng Điều 40 của Văn bản này", references=ref("40", "áp dụng Điều 40"),
            structure_path=path(("article", "30", "Điều ba mươi"))),
        row("a40", chunk_index=4, text="Điều bốn mươi", structure_path=path(("article", "40", "Điều bốn mươi"))),
        row("a50", chunk_index=5, text="Điều năm mươi", structure_path=path(("article", "50", "Điều năm mươi"))),
    ])


ALL = {A20, K20, PA, PB, A30, A40, A50}


def test_khop_k0_is_dense_and_k1_without_dedup_equals_p2(graph, chain):
    for g, dense in ((graph, [(CLAUSE_11, .9), (POINT, .8), (OTHER, .7), (ARTICLE_10, .6)]),
                     (chain, [(A30, .9), (PA, .8), (A50, .5)])):
        candidates = {n.id for n in g.nodes if n.label in {"Article", "Clause", "Point"}}
        hood = KHopNeighbourhood(g, dedup=False)
        assert expand_k(dense, hood, k=0, seeds=2, decay=.5, candidates=candidates)[0] == dense
        assert expand_k(dense, hood, k=1, seeds=2, decay=.5, candidates=candidates)[0] == expand(
            dense, Neighbourhood(g), seeds=2, decay=.5, candidates=candidates)


def test_dedup_folds_points_sharing_an_inherited_citation_into_their_clause(chain):
    assert KHopNeighbourhood(chain, dedup=False).steps(A30) == [
        (PA, "REFERS_TO", "in"), (PB, "REFERS_TO", "in"), (A40, "REFERS_TO", "out")]
    hood = KHopNeighbourhood(chain)
    assert hood.steps(A30) == [(K20, "REFERS_TO", "in"), (A40, "REFERS_TO", "out")]
    assert hood.merged == 1
    assert hood.steps(PA) == [(A20, PARENT, "up"), (A30, "REFERS_TO", "out")]  # single edge: nothing to fold


def test_hops_scores_and_provenance_paths(chain):
    hood = KHopNeighbourhood(chain)
    ranked, prov = expand_k([(A30, 1.), (A50, .5)], hood, k=2, seeds=2, decay=.5, candidates=ALL,
                            rel_weights={"REFERS_TO": .8})
    assert [n for n, _ in ranked] == [A30, A50, K20, A40, A20]  # equal scores: discovery order
    assert dict(ranked)[A40] == pytest.approx(.4) and dict(ranked)[A20] == pytest.approx(.2)
    assert {n: prov[n]["hop"] for n in prov} == {A30: 0, A50: 0, A40: 1, K20: 1, A20: 2}
    assert provenance_path(A20, prov) == [(A30, None, None), (K20, "REFERS_TO", "in"), (A20, PARENT, "up")]
    assert supporting_edges(prov, [A20, A50]) == {(A30, K20, "REFERS_TO", "in"), (K20, A20, PARENT, "up")}
    # k=3 terminates on the cycle A30 → K20 → A20 and adds nothing new.
    assert expand_k([(A30, 1.)], hood, k=3, seeds=1, decay=.5, candidates=ALL)[1].keys() == {A30, A40, K20, A20}


def test_first_reaching_seed_owns_a_node_and_fanout_and_order_are_respected(chain):
    capped = KHopNeighbourhood(chain, dedup=False, max_fanout=1)
    assert capped.steps(PA) == [(A20, PARENT, "up")]  # parent first, A30 cut by the cap
    ranked, prov = expand_k([(PA, .9), (A40, .8)], capped, k=1, seeds=2, decay=1., candidates=ALL)
    assert [n for n, _ in ranked] == [PA, A40, A20, A30]
    hood = KHopNeighbourhood(chain)
    _, prov = expand_k([(PA, .9), (A40, .8)], hood, k=2, seeds=2, decay=1., candidates=ALL)
    assert prov[A30] == {"hop": 1, "seed": 0, "parent": PA, "rel": "REFERS_TO", "direction": "out",
                         # seed #2 (A40) reaches A30 at the same hop: kept as a second shortest path
                         "alternatives": [{"parent": A40, "rel": "REFERS_TO", "direction": "in", "seed": 1}]}
    seeds = [(A40, .5), (PA, 1.)]
    by_score = expand_k(seeds, hood, k=1, seeds=2, decay=.9, candidates=ALL)[0]
    by_bfs = expand_k(seeds, hood, k=1, seeds=2, decay=.9, candidates=ALL, order="bfs")[0]
    assert [n for n, _ in by_score] == [A40, PA, A20, A30]  # .9 before .45
    assert [n for n, _ in by_bfs] == [A40, PA, A30, A20]    # seed 0's discovery first
    with pytest.raises(ValueError):
        expand_k([(A30, 1.)], hood, k=-1, seeds=1, decay=.5, candidates=ALL)



def test_every_shortest_path_is_kept_and_supports_the_target(chain):
    hood = KHopNeighbourhood(chain, dedup=False)
    # PA and PB both reach their Article at hop 1 and A30 (a seed) is never re-entered.
    ranked, prov = expand_k([(PA, .9), (PB, .8), (A30, .7)], hood, k=1, seeds=3, decay=.9, candidates=ALL)
    assert [n for n, _ in ranked] == [PA, PB, A30, A20, A40]  # ranking and scores follow the first path only
    assert prov[A20]["parent"] == PA and prov[A20]["alternatives"] == [
        {"parent": PB, "rel": PARENT, "direction": "up", "seed": 1}]
    assert prov[A30]["alternatives"] == []  # PA/PB -> A30 goes back to hop 0: not a shortest path
    edges = inference_edges(prov)
    assert {(e["parent"], e["node"], e["first"]) for e in edges} == {
        (PA, A20, True), (PB, A20, False), (A30, A40, True)}
    assert supporting_edges(prov, [A20]) == {(PA, A20, PARENT, "up"), (PB, A20, PARENT, "up")}
    assert provenance_path(A20, prov) == [(PA, None, None), (A20, PARENT, "up")]  # explain keeps the first path
    # Two hops: the alternative at hop 1 is walked back as well.
    _, prov = expand_k([(PA, .9), (PB, .8)], hood, k=2, seeds=2, decay=.9, candidates=ALL)
    assert prov[A30]["alternatives"] == [{"parent": PB, "rel": "REFERS_TO", "direction": "out", "seed": 1}]
    assert prov[A40]["hop"] == 2 and prov[A40]["parent"] == A30
    assert {(a, b) for a, b, *_ in supporting_edges(prov, [A40])} == {(PA, A30), (PB, A30), (A30, A40)}

def test_khop_k1_reproduces_the_saved_p2_run_on_the_real_graph():
    import json
    from pathlib import Path

    from legal_kg.models import GraphPayload
    root = Path(__file__).resolve().parents[1] / "output" / "kg"
    run = root / "embedding_benchmark" / "e5-base"
    if not (run / "predictions.json").exists():
        pytest.skip("e5-base dev run not available")
    graph = GraphPayload.from_dict(json.loads((root / "structural_graph.json").read_text(encoding="utf-8")))
    texts = (root / "embedding_text" / "node_texts.jsonl").read_text(encoding="utf-8").splitlines()
    chars = {r["node_id"]: len(r["body_text"]) for r in map(json.loads, filter(None, texts))}
    saved = {p["question_id"]: [n["node_id"] for n in p["top_nodes"]]
             for p in json.loads((run / "p2" / "predictions.json").read_text(encoding="utf-8"))}
    hood = KHopNeighbourhood(graph, dedup=False)
    for prediction in json.loads((run / "predictions.json").read_text(encoding="utf-8")):
        dense = [(n["node_id"], n["score"]) for n in prediction["top_nodes"]]
        ranked, _ = expand_k(dense, hood, k=1, seeds=5, decay=.9, candidates=set(chars))
        kept = apply_budget(ranked, chars, max_nodes=10, max_chars=12_000)
        assert [n for n, _ in kept] == saved[prediction["question_id"]]
