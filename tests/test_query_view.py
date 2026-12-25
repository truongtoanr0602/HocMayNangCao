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
