"""Regression tests for the text-only second stage of P2, without network access."""
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pytest

from legal_kg.answer_formatter import citation_address
from legal_kg.citation_check import quote_sources
from legal_kg.context_builder import fold, pack, source
from legal_kg.kg_expansion import PARENT
from legal_kg.p2_context import mapped_context, prune
from legal_kg.qa_answer import CHECKS, generate
from legal_kg.qa_index import Settings
from legal_kg.qa_retrieval import _positions, retrieve
from legal_kg.security_guard import Prepared
from legal_kg.support_scorer import version_ok
from legal_kg.privacy_filter import Guard

A = "doc-01/article-1"
C = A + "/clause-1"
P = C + "/point-a"
B = "doc-02/article-2"
QUOTE = "a) Nội dung riêng của điểm."
QUESTION = "Quy định về thời gian nghỉ phép?"
ISSUE = {"issue_id": "I1", "text": QUESTION, "facts": QUESTION,
         "known_facts": [], "missing_facts": []}


def row(node, body, address, lead=""):
    return {"node_id": node, "document_id": node.split("/")[0], "graph_hash": "g",
            "snapshot_id": "s", "embedding_version": "node-text-v1", "path_node_ids": [node],
            "source_file": node.split("/")[0] + ".docx", "context_text": lead, "body_text": body,
            "embedding_text": f"Văn bản: Mẫu\nSố hiệu: 1/2024\nĐịa chỉ: {address}\nNội dung:\n{body}",
            "source_spans": [], "source_chunk_ids": ["chunk"]}


def corpus():
    lead = "1. Thời gian nghỉ phép"
    text = lead + "\n" + QUOTE
    full = {A: row(A, "Điều 1. Nghỉ phép\n" + text + "\n2. Ngoại lệ khác.", "Điều 1"),
            C: row(C, text, "Điều 1 > Khoản 1"),
            P: row(P, QUOTE, "Điều 1 > Khoản 1 > Điểm a", lead),
            B: row(B, "Điều 2. Nội dung thứ hai.", "Điều 2")}
    short = {n: dict(r, embedding_version="node-text-v2") for n, r in full.items()}
    short[A]["body_text"] = "Điều 1. Nghỉ phép"
    return short, full


@pytest.mark.parametrize("order", [[A, C, P, B], [P, B, C, A], [C, P, A, B]])
def test_fold_exact_descendants_preserves_order_and_quote_location(order):
    short, full = corpus()
    packed = mapped_context(order, short, full, max_nodes=4, max_chars=200)
    parent, second = packed["items"]
    assert parent["node_id"] == A and second["node_id"] == B
    assert set(parent["covers"]) == {A, C, P}
    assert parent["body"] == full[A]["body_text"]
    assert packed["chars"] == len(parent["body"]) + len(second["body"])
    claims = [{"quote_evidence_ids":["E01"],"quotes":[QUOTE]}]
    assert citation_address(parent, claims) == "Điều 1 > Khoản 1 > Điểm a"
    assert citation_address(dict(parent,body=parent["body"] + QUOTE), claims) == "Điều 1"
    assert citation_address(parent, [{"quote_evidence_ids":["E01","E01"],
                                     "quotes":[QUOTE,"Ngoại lệ khác."]}]) == "Điều 1"


def test_long_parent_and_unaligned_evidence_do_not_evict_precise_hits():
    short, full = corpus()
    full[A]["body_text"] += "x"*150
    ctx = mapped_context([A, P, B], short, full, max_nodes=3, max_chars=90)
    assert [s["node_id"] for s in ctx["items"]] == [P,B]
    assert ctx["reasons"][A] == "char_budget" and ctx["chars"] <= 90
    full[P]["context_text"] = "Phần dẫn khác."
    ctx = mapped_context([A,P],short,full,max_nodes=2,max_chars=500)
    assert len(ctx["items"]) == 2
    assert not mapped_context([A],short,full,max_nodes=1,max_chars=5)["items"]


@pytest.mark.parametrize("field", ["node_id","snapshot_id","graph_hash","source_file","embedding_version"])
def test_fail_closed_on_wrong_version_or_identity(field):
    short, full = corpus()
    full[A][field] = "wrong"
    with pytest.raises(ValueError, match="mapping mismatch"):
        mapped_context([A],short,full,max_nodes=1,max_chars=100)
    with pytest.raises(ValueError, match="mapping mismatch"):
        mapped_context([A],short,{},max_nodes=1,max_chars=100)


def test_pruning_keeps_seed_parent_repeated_explicit_and_relevant_nodes_in_p2_order():
    cfg = Settings(variant="B", seeds=2, max_nodes=3)
    ids = [f"doc/article-{n}" for n in range(1,10)]
    seed, second, parent, bridge, weak, shared, relevant, explicit, direct = ids
    paths = {n:[{"rel":"REFERS_TO","seed_id":seed}] for n in ids[2:]}
    paths[parent][0]["rel"] = PARENT
    paths[shared].append({"rel":"GUIDES","seed_id":second})
    rows = {n:{"body_text":"Hồ sơ giao dịch"} for n in ids}
    rows[relevant]["body_text"] = "Thời gian nghỉ phép"
    ranked = [(n, 1.) for n in ids]
    kept, removed = prune("Điều 8", [ISSUE], ranked, [seed,second,direct], paths, rows, cfg)
    assert removed == {weak:"weak_branch"}
    assert kept == [x for x in ranked if x[0]!=weak]
    assert prune(QUESTION,[ISSUE],ranked,[seed,second],paths,rows,replace(cfg,max_nodes=10))[1] == {}


def test_shortlist_ties_are_stable():
    values = np.array([.2,.4,.2,.8,.4,.4,.4,.1])
    for limit in range(1, len(values)+1):
        assert list(_positions(values,limit,False)) == list(np.argsort(-values,kind="stable")[:limit])


def test_v2_only_vector_search_and_mock_gemini_receive_v1_context():
    short, full = corpus()
    nb = SimpleNamespace(max_fanout=15, review={"enabled": False},
                         steps=lambda node: [{"node": A, "parent": P, "rel": PARENT,
                                              "rule": "R1", "direction": "up"}] if node == P else [],
                         expansions=lambda node:[A],
                         paths=lambda seeds:{A:[{"seed_id":P,"rel":PARENT}]})
    # No x1 matrix on purpose. P1 similarity must never participate.
    index = SimpleNamespace(v1=full, v2=short, ids=[P,A,C,B], nb=nb, model="vn-embedding",
                            x2=np.array([[1.,0.],[.3,.95],[.1,.99],[0.,1.]]))
    cfg = Settings(variant="B",seeds=1,max_nodes=2)
    query = np.array([1.,0.])
    result = retrieve(index,QUESTION,query,cfg,issues=[ISSUE],local_scores=False)
    assert result["dense_version"] == "node-text-v2" and result["context_version"] == "node-text-v1"
    assert result["trace"][P]["evidence_id"] == result["trace"][A]["evidence_id"] == "E01"
    baseline = retrieve(index,QUESTION,query,cfg,p2_native=True)
    assert baseline["context_version"] == "node-text-v2"
    assert len(baseline["context"]["items"]) == 2
    gate = {"issues":[{"issue_id":"I1","action":"allow","score":1,"reason":"",
                       "evidence_ids":["E01"],"requirements":[]}]}
    claim = {"claim_id":"I1_C1","issue_id":"I1","claim_type":"DIRECT","text":QUOTE,
             "quotes":[QUOTE],"evidence_ids":["E01"]}
    responses = iter([gate, {"status":"ANSWER","claims":[claim],"questions":[],"missing_issues":[]},
                      {"is_valid":True,"unaddressed_issues":[],"invalid_citations":[],
                       "claim_checks":[dict(claim_id="I1_C1",verdict="SUPPORTED",reason="",
                                            **dict.fromkeys(CHECKS,True))]},
                      {"action":"PASS","reason_codes":[],"affected_fields":[]}])
    calls = []
    def ask(stage, instruction, payload, schema):
        calls.append(stage)
        if stage in ("gate","answer","verify"):
            assert "inference" not in payload and "trace" not in payload
            assert "CONTAINS" not in str(payload["legal_evidence"])
            assert len(payload["legal_evidence"]) == 1
            assert payload["legal_evidence"][0]["content"] == full[A]["body_text"]
        return next(responses)
    output = generate(result, SimpleNamespace(calls=calls,ask=ask),
                      prepared=Prepared(Guard("ALLOW",QUESTION),(ISSUE,)))
    assert calls == ["gate","answer","verify","privacy"]
    assert output["status"] == "full"
    assert output["sources"][0]["address"] == "Điều 1 > Khoản 1 > Điểm a"
    assert "Điểm a Khoản 1 Điều 1" in output["text"]


def test_distant_reverse_citations_need_more_than_a_generic_phrase():
    cfg = Settings(variant="B", seeds=1, max_nodes=1)
    seed, unrelated, related = "d/article-1", "d/article-2", "d/article-3"
    links = {n: [dict(seed_id=seed, rel="REFERS_TO", rule="R4", hop=2)] for n in (unrelated, related)}
    records = {unrelated: {"body_text": "nghỉ hằng tuần"}, related: {"body_text": "nghỉ hằng năm"}}
    ranked = [(seed, 1.), (unrelated, .5), (related, .4)]
    kept, reasons = prune("nghỉ hằng năm", [], ranked, [seed], links, records, cfg)
    assert reasons == {unrelated: "weak_reverse_citation"}
    assert kept == [ranked[0], ranked[2]]
    assert prune("nghỉ hằng năm Điều 2", [], ranked, [seed], links, records, cfg)[1] == {}


def p1_result(order=(A, C, P, B)):
    """P1 over a fake index whose cosine order is exactly `order`."""
    _, full = corpus()
    ids = list(order)
    matrix = np.eye(len(ids))
    query = np.arange(len(ids), 0, -1, dtype=float)
    query /= np.linalg.norm(query)
    index = SimpleNamespace(ids=ids, v1=full, x1=matrix, nb=None, model=Settings().model)
    return retrieve(index, QUESTION, query, Settings(), issues=[ISSUE]), full


@pytest.mark.parametrize("order", [(A, C, P, B), (P, B, C, A)])
def test_p1_folds_repeated_sources_without_losing_text_or_changing_rank(order):
    result, full = p1_result(order)
    items = result["context"]["items"]
    assert result["ranking"] == list(order) == [n["node_id"] for n in result["top_nodes"]]
    assert [s["node_id"] for s in items] == [A, B] and [s["id"] for s in items] == ["E01", "E02"]
    assert set(items[0]["covers"]) == {A, C, P}
    assert all(any(full[n]["body_text"] in s["body"] for s in items) for n in order)
    assert result["trace"][P]["evidence_id"] == "E01" and result["context"]["reasons"][P] == "covered"
    claims = [{"quote_evidence_ids": ["E01"], "quotes": [QUOTE]}]
    assert citation_address(items[0], claims) == "Điều 1 > Khoản 1 > Điểm a"


def test_fold_keeps_child_whose_text_is_missing_from_parent():
    _, full = corpus()
    full[P]["body_text"] = "a) Nội dung chỉ có ở điểm."
    packed = pack([A, P], full, max_nodes=2, max_chars=500)
    assert [s["node_id"] for s in fold(packed)["items"]] == [A, P]


def test_quotes_shared_by_nested_sources_use_the_deepest_one():
    _, full = corpus()
    evidence = {k: source(full[n]) for k, n in (("E01", A), ("E02", P), ("E03", B))}
    assert quote_sources(["E01", "E02"], [QUOTE, "2. Ngoại lệ khác."], evidence) == ["E02", "E01"]
    assert quote_sources(["E01", "E02"], [QUOTE, QUOTE], evidence) == ["E02", "E02"]
    assert quote_sources(["E01", "E02"], ["2. Ngoại lệ khác."] * 2, evidence) is None  # E02 unsupported
    assert quote_sources(["E01", "E03"], [QUOTE, QUOTE], evidence) is None  # E03 unsupported
    evidence["E03"]["body"] += QUOTE
    assert quote_sources(["E01", "E03"], [QUOTE, QUOTE], evidence) is None  # unrelated provisions


def test_other_law_version_is_not_accepted_as_evidence():
    law = {"document": "Văn bản: Bộ luật Lao động 2019 · Số hiệu: 45/2019/QH14"}
    assert not version_ok("Điều 113 Bộ luật Lao động 2012 quy định gì?", law)
    assert version_ok("Điều 113 Bộ luật Lao động 2019 quy định gì?", law)
