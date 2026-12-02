import json
from pathlib import Path

import pytest

from legal_kg.models import GraphPayload
from legal_kg.query_view import KGTree, cypher, explain, model_view, render_html

GRAPH = Path(__file__).resolve().parents[1] / "output" / "kg" / "structural_graph.json"
A113 = "doc-01/chapter-VII/section-2/article-113"


@pytest.fixture(scope="module")
def tree():
    if not GRAPH.exists():
        pytest.skip("structural graph not built")
    return KGTree(GraphPayload.from_dict(json.loads(GRAPH.read_text(encoding="utf-8"))))


def test_paths_names_and_addresses_follow_the_legal_hierarchy(tree):
    point = f"{A113}/clause-1/point-a"
    assert tree.path(point) == ["doc-01", "doc-01/chapter-VII", "doc-01/chapter-VII/section-2", A113,
                                f"{A113}/clause-1", point]
    assert tree.address(point) == "BLLĐ 2019 › Điều 113 › Khoản 1 › Điểm a"
    assert tree.article(point) == A113


def test_kg_additions_are_explained_by_their_seed(tree):
    seeds = [f"{A113}/clause-1/point-a"]
    assert explain(A113, "KG", seeds, tree) == "Điều cha của hạt #1"
    assert explain(A113, "dense", seeds, tree) == ""
    assert explain("x", "router", seeds, tree).startswith("router")


def test_view_shows_paths_of_hits_and_missed_expected_nodes(tree):
    hit = f"{A113}/clause-1/point-a"
    missed = "doc-01/chapter-VII/section-2/article-114"
    view = model_view("m", [(hit, .9, "dense")], [hit], tree, expected=[missed],
                      body={hit: "a) 12 ngày <b>"}, top1=.9, threshold=.5, refused=False)
    assert {hit, A113, "doc-01", missed} <= view["shown"]
    page = render_html([{"question": "Nghỉ <năm>?", "views": [view]}], tree, "abc")
    assert "#1 · 0.900 · vector" in page and "không được lấy" in page
    assert "<b>" not in page and "Nghỉ &lt;năm&gt;?" in page
    assert 'n.id IN ["' + hit + '"]' in cypher("s1", [hit])


def test_khop_provenance_is_explained_as_a_chain_and_marks_the_supporting_path(tree):
    seed, middle, target = f"{A113}/clause-1/point-a", A113, "doc-01/chapter-VII/section-2/article-114"
    provenance = {seed: {"hop": 0, "seed": 0, "parent": None, "rel": None, "direction": None},
                  middle: {"hop": 1, "seed": 0, "parent": seed, "rel": "PARENT_ARTICLE", "direction": "up"},
                  target: {"hop": 2, "seed": 0, "parent": middle, "rel": "REFERS_TO", "direction": "in"}}
    assert explain(target, "KG", [seed], tree, provenance) == (
        "hạt #1 → Điều cha BLLĐ 2019 › Điều 113 ← dẫn chiếu · hop 2")
    assert explain(middle, "KG", [seed], tree, provenance) == "hạt #1 → Điều cha · hop 1"
    support = {(seed, middle, "PARENT_ARTICLE", "up"), (middle, target, "REFERS_TO", "in")}
    view = model_view("m", [(seed, .9, "dense"), (target, .7, "KG")], [seed], tree, expected=[target],
                      body={}, top1=.9, threshold=None, refused=False, provenance=provenance, supporting=support)
    assert view["hits"][target]["hop"] == 2 and view["support"] == {seed, middle, target}
    page = render_html([{"question": "q", "views": [view]}], tree, "abc")
    assert 'class="node article hit kg expected hop2 support"' in page
    assert "· hop 2" in page


def test_ontology_steps_are_explained_by_rule_names_and_conclusion(tree):
    seed, article, decree = f"{A113}/clause-1/point-a", A113, "doc-02/x"
    provenance = {
        seed: {"hop": 0, "seed": 0, "parent": None, "rule": None},
        article: {"hop": 1, "seed": 0, "parent": seed, "rule": "R1", "conclusion": "a là một phần của Điều 113."},
        decree: {"hop": 2, "seed": 0, "parent": article, "rule": "R2", "conclusion": "NĐ hướng dẫn Điều 113."},
    }
    assert explain(decree, "KG", [seed], tree, provenance) == (
        "hạt #1 → R1 Thuộc về → R2 Được hướng dẫn · hop 2: NĐ hướng dẫn Điều 113.")
