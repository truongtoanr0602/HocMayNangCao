import json

import pytest

from legal_kg.build import build_graph
from legal_kg.ontology_derive import (derive, find_matches, load_derived, phrase_index, review_sample,
                                      title_match_status, title_phrases)
from test_kg_build import row

LAW = dict(document_id="doc-01", title="Bộ luật Lao động 2019", document_number="45/2019/QH14", short_title="BLLĐ")
SANCTION = dict(document_id="doc-08", title="Nghị định 12/2022/NĐ-CP", document_number="12/2022/NĐ-CP",
                short_title="NĐ 12", document_type="nghị định")
TEXT = "2. Phạt tiền khi không trả đủ tiền lương làm thêm giờ; buộc làm thêm giờ quá mức cho phép"
S2 = "doc-08/article-17/clause-2"


def path(*parts):
    return [dict(zip(("type", "number", "title"), part)) for part in parts]


@pytest.fixture(scope="module")
def graph():
    rows = [row(f"l{n}", **LAW, chunk_index=i, text="Nội dung", structure_path=path(("article", n, title)))
            for i, (n, title) in enumerate([("98", "Tiền lương làm thêm giờ, làm việc vào ban đêm"),
                                            ("107", "Làm thêm giờ"), ("13", "Hợp đồng lao động"),
                                            ("3", "Giải thích từ ngữ"), ("90", "Tiền lương")], 1)]
    rows.append(row("s", **SANCTION, text=TEXT,
                    structure_path=path(("article", "17", "Vi phạm về tiền lương"), ("clause", "2", TEXT))))
    return build_graph(rows)


def test_only_specific_head_phrases_of_titles_are_used():
    assert title_phrases("Tiền lương làm thêm giờ, làm việc vào ban đêm") == ["tiền lương làm thêm giờ"]
    assert title_phrases("Hợp đồng lao động") == []          # names a definition, not a duty
    assert title_phrases("Giải thích từ ngữ") == []          # generic title
    assert title_phrases("Tiền lương") == []                 # too short


def test_longest_match_wins_and_each_phrase_points_to_its_article(graph):
    index = phrase_index(graph)
    assert index == {"tiền lương làm thêm giờ": "doc-01/article-98", "làm thêm giờ": "doc-01/article-107"}
    matches = find_matches(TEXT, index)
    assert [(TEXT[s:e], phrase) for s, e, phrase in matches] == [
        ("tiền lương làm thêm giờ", "tiền lương làm thêm giờ"), ("làm thêm giờ", "làm thêm giờ")]


def test_derived_edges_quote_the_sanction_text_and_record_the_snapshot(graph):
    records = {S2: {"node_id": S2, "document_id": "doc-08", "body_text": TEXT}}
    edges = derive(graph, records)
    assert [(e["source"], e["target"], e["phrase"]) for e in edges] == [
        ("doc-01/article-107", S2, "làm thêm giờ"), ("doc-01/article-98", S2, "tiền lương làm thêm giờ")]
    assert all(e["evidence_quote"] == TEXT and e["snapshot_id"] == graph.source_hash for e in edges)
    sample = review_sample(edges, graph, size=50, seed=0,
                           existing=[{**edges[0], "decision": "correct", "note": "ok"}])
    assert len(sample) == 2 and {r["decision"] for r in sample} == {"correct", None}
    assert all(r["law_address"].startswith("BLLĐ › Điều") for r in sample)


def write(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def test_rule_r6_is_enabled_only_after_enough_reviewed_samples_reach_the_precision_gate(tmp_path, graph):
    review = tmp_path / "review.jsonl"
    assert title_match_status(review)["enabled"] is False
    write(review, [{"decision": "correct"}] * 40 + [{"decision": None}] * 10)
    assert title_match_status(review) == {"enabled": False, "reviewed": 40, "reason": "mới duyệt 40/50 mẫu"}
    write(review, [{"decision": "correct"}] * 39 + [{"decision": "incorrect"}] * 11)
    status = title_match_status(review)
    assert status["enabled"] is False and status["precision"] == pytest.approx(.78)
    write(review, [{"decision": "correct"}] * 40 + [{"decision": "incorrect"}] * 10)
    assert title_match_status(review)["enabled"] is True
    write(review, [{"decision": "correct"}] * 3)  # fewer edges than the sample size: all must be reviewed
    assert title_match_status(review)["enabled"] is True
    write(review, [{"decision": "maybe"}])
    with pytest.raises(ValueError):
        title_match_status(review)
    derived = tmp_path / "derived.jsonl"
    write(derived, [{"snapshot_id": "other", "graph_hash": graph.graph_hash, "ontology_version": "legal-onto-v1"}])
    with pytest.raises(ValueError, match="another snapshot"):
        load_derived(graph, derived)


def test_active_title_rules_need_distinct_current_reviews(tmp_path, graph):
    from legal_kg.kg_expansion import Neighbourhood
    from legal_kg.ontology_derive import approved_matches

    hood = Neighbourhood(graph)
    records = {S2: {"node_id": S2, "document_id": "doc-08", "body_text": TEXT}}
    path = tmp_path / "sample.jsonl"
    rows = [dict(e, decision="correct") for e in derive(graph, records)]
    assert len(rows) == 2
    write(path, rows)
    assert len(approved_matches(graph, records, hood, path)[0]) == 2
    write(path, [rows[0], rows[0]])
    assert not approved_matches(graph, records, hood, path)[0]
    write(path, [rows[0], dict(rows[1], evidence_quote="different")])
    assert not approved_matches(graph, records, hood, path)[0]
