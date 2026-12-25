import pytest

from legal_kg.build import build_graph
from legal_kg.onto_reasoner import OntologyNeighbourhood, expand_onto
from test_kg_build import row

LAW = dict(document_id="doc-01", title="Bộ luật Lao động 2019", document_number="45/2019/QH14", short_title="BLLĐ")
DECREE = dict(document_id="doc-02", title="Nghị định 145/2020/NĐ-CP", document_number="145/2020/NĐ-CP",
              short_title="NĐ 145", document_type="nghị định")
SANCTION = dict(document_id="doc-08", title="Nghị định 12/2022/NĐ-CP", document_number="12/2022/NĐ-CP",
                short_title="NĐ 12", document_type="nghị định")
A98, A99 = "doc-01/article-98", "doc-01/article-99"
K1A, K2 = f"{A98}/clause-1/point-a", f"{A98}/clause-2"
D57, D58, D59 = "doc-02/article-57", "doc-02/article-58", "doc-02/article-59"
S17 = "doc-08/article-17/clause-2"


def path(*parts):
    return [dict(zip(("type", "number", "title"), part)) for part in parts]


def ref(kind, document, article, clause=None, evidence=""):
    return [{"type": kind, "target": {"document_id": document, "article": article, "clause": clause},
             "evidence": evidence}]


@pytest.fixture(scope="module")
def graph():
    a98, a99 = ("article", "98", "Tiền lương làm thêm giờ"), ("article", "99", "Tiền lương ngừng việc")
    return build_graph([
        row("k1a", **LAW, text="a) Ngày thường ít nhất 150%",
            structure_path=path(a98, ("clause", "1", "1. Làm thêm"), ("point", "a", "a) Ngày thường"))),
        row("k2", **LAW, chunk_index=2, text="2. Ban đêm thêm 30%", structure_path=path(a98, ("clause", "2", "2. Ban đêm"))),
        row("a99", **LAW, chunk_index=3, text="Ngừng việc được trả lương", structure_path=path(a99)),
        row("d57", **DECREE, text="Hướng dẫn chi tiết tiền lương làm thêm giờ ban đêm",
            references=ref("GUIDES", "doc-01", "98", evidence="Hướng dẫn chi tiết"),
            structure_path=path(("article", "57", "Tiền lương làm thêm giờ vào ban đêm"))),
        row("d58", **DECREE, chunk_index=2, text="Xem khoản ban đêm của Bộ luật",
            references=ref("REFERS_TO", "doc-01", "98", "2", evidence="Xem khoản ban đêm"),
            structure_path=path(("article", "58", "Ban đêm"))),
        row("d59", **DECREE, chunk_index=3, text="Áp dụng như quy định nêu trên",
            references=ref("REFERS_TO", "doc-02", "58", evidence="Áp dụng như quy định nêu trên"),
            structure_path=path(("article", "59", "Áp dụng"))),
        row("s17", **SANCTION, text="2. Phạt tiền khi vi phạm ngừng việc",
            references=ref("REFERS_TO", "doc-01", "99", evidence="vi phạm ngừng việc"),
            structure_path=path(("article", "17", "Vi phạm về tiền lương"), ("clause", "2", "2. Phạt tiền"))),
    ])


TITLE = [{"source": A98, "target": S17, "rule": "R6", "phrase": "tiền lương làm thêm giờ",
          "evidence_quote": "không trả đủ tiền lương làm thêm giờ"}]
UNITS = {A98, A99, K1A, K2, f"{A98}/clause-1", D57, D58, D59, S17, "doc-08/article-17"}


def by_rule(steps):
    return {(s["rule"], s["node"]) for s in steps}


def test_steps_are_licensed_by_rules_with_evidence_and_conclusions(graph):
    nbh = OntologyNeighbourhood(graph, derived=TITLE)
    steps = {s["node"]: s for s in nbh.steps(K2)}
    assert by_rule(steps.values()) == {("R1", A98), ("R4", D58), ("R2c", D57), ("R6", S17)}
    assert steps[D58]["evidence"] == "Xem khoản ban đêm"
    assert steps[D57]["conclusion"] == "NĐ 145 › Điều 57 hướng dẫn BLLĐ › Điều 98. Cần kiểm tra phạm vi đối với BLLĐ › Điều 98 › Khoản 2."
    assert steps[S17]["conclusion"].startswith("Cụm “tiền lương làm thêm giờ” trong NĐ 12 › Điều 17 › Khoản 2 khớp tiêu đề BLLĐ › Điều 98")
    # A law provision cited by the sanction decree: R5, not R4.
    assert by_rule(nbh.steps(A99)) == {("R5", S17)}
    assert nbh.steps(A99)[0]["conclusion"] == "NĐ 12 › Điều 17 › Khoản 2 viện dẫn BLLĐ › Điều 99. Cần kiểm tra hành vi và điều kiện xử phạt."
    assert ("R6", S17) not in by_rule(OntologyNeighbourhood(graph, derived=TITLE, disabled=("R6",)).steps(K2))
    with pytest.raises(ValueError):
        OntologyNeighbourhood(graph, disabled=("R9",))


def test_two_reverse_steps_are_never_chained_and_terminal_nodes_are_not_expanded(graph):
    nbh = OntologyNeighbourhood(graph, derived=TITLE)
    _, prov = expand_onto([(K2, .9)], nbh, k=2, seeds=1, candidates=UNITS)
    assert prov[D58]["rule"] == "R4" and D59 not in prov  # D59 -> D58 would be a second reverse step
    _, prov = expand_onto([(D58, .9)], nbh, k=1, seeds=1, candidates=UNITS)
    assert prov[D59]["rule"] == "R4"                       # a single reverse step is fine
    _, prov = expand_onto([(A98, .9)], nbh, k=2, seeds=1, candidates=UNITS)
    assert prov[S17]["rule"] == "R6" and "doc-08/article-17" not in prov  # nothing expanded after R6


def test_direct_links_precede_inherited_guidance_and_keep_alternative_paths(graph):
    nbh = OntologyNeighbourhood(graph, disabled=("R6",))
    dense = [(K2, .9), (A99, .7)]
    ranked, prov = expand_onto(dense, nbh, k=1, seeds=1, candidates=UNITS)
    assert [n for n, _ in ranked] == [K2, A98, D58, D57, A99]
    assert dict(ranked)[D58] == pytest.approx(.9 * .9 * .7) and dict(ranked)[A98] == pytest.approx(.81)
    _, prov = expand_onto([(K1A, .9), (K2, .8)], nbh, k=1, seeds=2, candidates=UNITS)
    assert prov[A98]["parent"] == K1A and prov[A98]["rule"] == "R1"
    assert [(a["parent"], a["rule"]) for a in prov[A98]["alternatives"]] == [(K2, "R1")]
    assert [s["rule"] for s in prov[A98]["chain"]] == ["R1"]
    assert prov[K1A]["chain"] == []


def test_two_hop_chain_reads_as_a_sequence_of_conclusions(graph):
    # Without R2c the guiding decree is reached in two steps: up to the Article, then its guidance.
    nbh = OntologyNeighbourhood(graph, disabled=("R2c", "R6"))
    _, prov = expand_onto([(K1A, .9)], nbh, k=2, seeds=1, candidates=UNITS)
    chain = prov[D57]["chain"]
    assert [(step["rule"], step["hop"]) for step in chain] == [("R1", 1), ("R2", 2)]
    assert [step["conclusion"] for step in chain] == [
        "BLLĐ › Điều 98 › Khoản 1 › Điểm a thuộc BLLĐ › Điều 98.",
        "NĐ 145 › Điều 57 hướng dẫn BLLĐ › Điều 98."]
    assert chain[1]["evidence"] == "Hướng dẫn chi tiết"
    assert prov[D57]["score"] == pytest.approx(.9 * .9 * .9)
    # With R2c the same decree is one step away.
    _, prov = expand_onto([(K1A, .9)], OntologyNeighbourhood(graph), k=2, seeds=1, candidates=UNITS)
    assert prov[D57]["hop"] == 1 and prov[D57]["rule"] == "R2c"


@pytest.mark.parametrize("hops", [-1, 0, 4, True])
def test_bounded_depth(graph, hops):
    with pytest.raises(ValueError, match="hop limit"):
        expand_onto([(K2, .8)], OntologyNeighbourhood(graph), candidates=UNITS, k=hops)


def test_fanout_and_filtered_title_matches(graph):
    hood = OntologyNeighbourhood(graph, derived=TITLE, max_fanout=1)
    assert by_rule(hood.steps(K2)) == {("R1", A98)}
    full = OntologyNeighbourhood(graph, derived=TITLE)
    _, paths = expand_onto([(A98, .9)], full, candidates=UNITS, allow_title_match=False)
    assert S17 not in paths
    _, paths = expand_onto([(A98, .9)], full, candidates=UNITS, allow_title_match=True)
    assert paths[S17]["rule"] == "R6"


def test_three_hops_and_no_cycles(graph):
    hood = OntologyNeighbourhood(graph, disabled=("R2c", "R6"))
    for limit in (1, 2, 3):
        ranked, paths = expand_onto([(D58, .9)], hood, candidates=UNITS, k=limit)
        assert len(ranked) == len(set(n for n, _ in ranked))
        assert (D57 in paths) == (limit == 3)
        assert max(p["hop"] for p in paths.values()) <= limit
    assert [s["rule"] for s in paths[D57]["chain"]] == ["R3", "R1", "R2"]
