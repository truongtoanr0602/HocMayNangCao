"""Small fixtures for both stages. No API, database or model required."""
import math
from unittest.mock import MagicMock

import pytest

from evaluation.qa_eval import summarize
from evaluation.study import benchmark, report, review, score
from legal_kg import neo4j_search
from legal_kg.retrieval_eval import evaluate, node_scores


def question():
    return dict(question_id="q1", type="natural", answerable=True, snapshot_id="v",
                evidence_groups=[dict(primary_node_id="a", acceptable_node_ids=["a", "b"],
                                      evidence_quote="quote")])


def test_node_metrics_binary_rank_missing_duplicates_and_macro():
    q = question()
    p, dcg = node_scores(q, ["x", "a", "a", "b"], 5)
    assert p == .4
    assert dcg == pytest.approx((1/math.log2(3) + 1/math.log2(5))/(1+1/math.log2(3)))
    assert node_scores(q, [], 5) == (0, 0)
    assert node_scores(q, ["b", "a"], 2) == (1, 1)
    neg = dict(question_id="q2", answerable=False, evidence_groups=[])
    result = evaluate([q, neg], {"q1": ["b"], "q2": ["a"]})
    assert result["by_k"]["5"]["precision_macro"] == .2
    assert result["by_k"]["5"]["group_recall_macro"] == 1
    assert result["by_k"]["5"]["ndcg_macro"] < 1


def test_pruning_not_confused_with_top_limit_and_folding():
    q = question()
    neg = dict(question_id="q2", answerable=False, evidence_groups=[])
    base = dict(union=["a", "b", "x"], dense_top=["x"], graph_only=["a", "b"], edges=2,
                candidates=["x"], ranking=["x"], top_nodes=[dict(node_id="x")], pruned={"a":"weak"},
                inference={"evidence":{"x":[{},{}]}}, latency_ms=2, context={"items":[], "chars":0})
    other = dict(base, pruned={}, union=["x"], inference={"evidence":{}}, latency_ms=8)
    result = summarize([q,neg], {"q1":base,"q2":other})
    g = result["graph"]
    assert g["average_hop"] == 1 and g["pruning_ratio"]["rate"] == .25
    assert g["kg_recall_gain"] == 1 and g["pruning_loss"] == 0 and g["evidence_recall"] == 0
    assert result["per_question"]["q1"]["lost_limit"] == [0]
    assert result["latency_ms"] == {"median":5,"p95":8}
    base["pruned"]["b"]="weak_branch"
    assert summarize([q], {"q1":base})["graph"]["pruning_loss"] == 1
    with pytest.raises(ValueError):
        summarize([q], {"q1":dict(base, pruned={"invalid":"weak"})})


def test_time_and_token_accounting_skips_unknown_and_excludes_judge():
    def trace(stage):
        return {"calls":[{"usage":dict(promptTokenCount=12, totalTokenCount=15)}],
                "timing":[dict(stage=stage, ms=10, state="ok")]}
    case = dict(shared=dict(trace("guard"), encode_ms=15), generation=trace("answer"),
                judge=trace("judge"), elapsed_ms=100)
    case["generation"]["calls"] *= 2
    case["generation"]["timing"] *= 2
    stats = report.efficiency([case])
    assert stats["per_query"]["total_tokens"] == 45
    assert stats["per_query"]["estimated_usd"] == pytest.approx((36+9*6)/4_000_000)
    assert stats["draft_ms"]["median_ms"] == 20
    assert stats["end_to_end_ms"]["p95_ms"] == 100
    case["shared"]["calls"][0]["usage"] = {}
    assert report.efficiency([case])["unknown_usage"] == 1
    del case["shared"]["encode_ms"]
    assert report.efficiency([case])["end_to_end_ms"] is None


def test_cli_performance_includes_preflight_and_does_not_invent_missing_usage():
    from time import perf_counter
    from legal_kg.qa_cli import _performance
    calls = [{"usage": dict(promptTokenCount=5, totalTokenCount=8)} for _ in range(3)]
    start = perf_counter()
    metrics = _performance(start, calls, {"privacy":"PASS"})
    assert metrics["input_tokens"] == 15 and metrics["total_tokens"] == 24
    assert metrics["output_tokens"] == 9 and metrics["end_to_end_ms"] >= 0
    assert _performance(start, calls, {"privacy":"ERROR"})["total_tokens"] is None
    assert _performance(start, calls+[{}], {"privacy":"PASS"})["input_tokens"] is None


def test_external_dense_ranking_is_used_instead_of_a_second_cosine_pass():
    import numpy as np
    from types import SimpleNamespace
    from legal_kg.qa_index import Settings
    from legal_kg.qa_retrieval import search
    def make_record(n):
        return {"body_text":n, "node_id":n, "embedding_version":"node-text-v1", "source_file":"a",
                "snapshot_id":"s", "document_id":"doc", "context_text":"",
                "source_chunk_ids":[], "source_spans":[],
                "embedding_text":"Văn bản: doc\nSố hiệu: 1\nĐịa chỉ: " + n}
    ids = ["a","b"]
    args = ("Câu hỏi", np.array([1., 0.]), Settings(), ids, {n:make_record(n) for n in ids},
            SimpleNamespace(shape=(2,2)), None, "vn-embedding")
    with pytest.raises(ValueError,match="external dense"):
        search(*args,dense_search=lambda *_:[("a",1),("a",.2)])
    run = search(*args,dense_search=lambda *_:[("b",.9),("a",.4)],local_scores=False)
    assert run["dense_top"] == run["dense_order"] == ["b","a"]


def test_claim_and_answer_rates_are_distinct_and_do_not_score_refusals_as_faithful():
    client = MagicMock()
    client.ask.return_value = dict(all_correct=False,unsupported=True,supported_1=True,supported_2=False,
                                   pair_1=True,pair_2=False,complete_1=True,complete_2=False,group_1="wrong")
    record = score.evaluate(client, {"units":{k: "unit" for k in client.ask.return_value
                                             if k not in ("all_correct", "unsupported")}})
    task = dict(claims=[{"evidence_ids":["a"]},{"evidence_ids":["b"]}], gold=["a"], rate_support=True)
    review.check_answer(task, record)
    with pytest.raises(ValueError):
        review.check_answer(task, dict(record, unsupported=False))
    no_answer = dict(record, reviewed=True, status="refuse", expected="full", citation_pairs=[],
                     claims_with_complete_sources=[], groups=["missing"], supported_claims=[])
    result = report.quality([dict(record, reviewed=True, status="full", expected="full"), no_answer])
    assert result["faithful_answers"] == {"count":0,"total":1,"rate":0}
    assert result["faithful_claims"]["rate"] == .5
    assert result["false_refusal"]["rate"] == .5
    assert report.quality([no_answer])["faithful_claims"]["rate"] is None


def test_neo4j_rejects_mismatched_snapshot_or_v1_and_converts_scores(monkeypatch):
    driver = MagicMock()
    session = driver.session.return_value.__enter__.return_value
    found = session.run.return_value.single
    fetch = MagicMock(return_value=[{"id":"n","score":.75}])
    monkeypatch.setattr(neo4j_search,"vector_search",fetch)
    manifest = dict(dimension=3,config=dict(model_id="m",revision="r",embedding_version="node-text-v2",
                                           snapshot_id="snap",graph_hash="graph"))
    lookup = neo4j_search.ranking(driver,"db",manifest,"model")
    for row in [None, {"versions":[None, "m@r;node-text-v1;dim=3"]}]:
        found.return_value = row
        with pytest.raises(ValueError):
            lookup([1,0,0],1)
    assert not fetch.called
    found.return_value = {"versions":["m@r;node-text-v2;dim=3",None]}
    assert lookup([1,0,0],1) == [("n",.5)]
    assert fetch.call_args.args[2] == "model-v2"


def test_test_requires_dev_lock_and_rejects_changed_questions(tmp_path, monkeypatch):
    monkeypatch.setattr(benchmark, "OUT", tmp_path)
    monkeypatch.setattr(benchmark.Index,"load",lambda _: None)
    monkeypatch.setattr(benchmark,"plan",lambda *args: {"plan":1})
    no_scoring = MagicMock(side_effect=AssertionError("should not run TEST"))
    monkeypatch.setattr(benchmark,"measure",no_scoring)
    with pytest.raises(ValueError,match="DEV plan"):
        benchmark.run(True)
    benchmark.save(tmp_path/"plan.json",{"plan":1})
    benchmark.save(tmp_path/"dev.json",{"plan_hash":benchmark.fingerprint({"plan":1})})
    monkeypatch.setattr(benchmark,"read_jsonl",lambda _: [question()])
    with pytest.raises(ValueError,match="Question set"):
        benchmark.run(True)
    assert not no_scoring.called
