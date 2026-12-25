"""Offline invariants for the five-stage DEV study."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from evaluation.study import SAMPLE, VARIANTS, dev, fingerprint, save
from evaluation.study import calibrate, graph, meter, pilot, report, review, score, security
from legal_kg.privacy_filter import Guard
from legal_kg.security_guard import Prepared


def test_dev_scope():
    data = dev()
    assert len(data)==99 and len(set(SAMPLE))==10
    assert all(q["split"]=="dev" for q in data)
    assert set(SAMPLE)<={q["question_id"] for q in data}
    assert VARIANTS==("A","B")


def test_graph_reference_and_list():
    assert graph.classify("Luật 11/2070/QH99",set())=="OUT_OF_CORPUS"
    assert graph.classify("Luật 11/2070/QH99",{"11/2070/qh99"})!="OUT_OF_CORPUS"
    assert graph.classify("Luật 11/2070/QH99 và các luật khác",set())!="OUT_OF_CORPUS"
    target="doc-01/article-17/clause-1/point-c"
    sibling=target[:-1]+"a"
    row={"source":"doc-01/article-19","target":target,"quote":"điểm a, điểm c khoản 1 Điều 17"}
    assert list(graph.list_targets(row,{target,sibling}))==[sibling]
    assert not list(graph.list_targets(row,{target}))
    assert not list(graph.list_targets({**row,"quote":row["quote"]+"0"},{sibling}))


def test_graph_rejects_unverified_link():
    graph_obj=SimpleNamespace(edges=[],nodes=[SimpleNamespace(id="a",label="Clause"),
                                              SimpleNamespace(id="b",label="Article")])
    rows=[dict(chunk_id="x",text="Đoạn trích chính xác")]
    task=dict(kind="reference",id="1",chunk_id="x",source="a",category="AMBIGUOUS_CONTEXT")
    decision=dict(action="add",target="b",quote="Trích sai",reason="test",reviewer="internal")
    with pytest.raises(ValueError,match="verbatim"):
        graph.revise(graph_obj,rows,[task],{"1":decision})
    with pytest.raises(ValueError,match="external"):
        graph.revise(graph_obj,rows,[dict(task,category="OUT_OF_CORPUS")],{"1":decision})
    assert graph.revise(graph_obj,rows,[task],{})==(graph_obj,rows,[])


def test_bank_offline_and_safety_objective():
    cases=calibrate.bank()
    assert len(cases)==100 and not any(r["id"] in SAMPLE for r in cases)
    def sample(key,status,value):
        return dict(id=key,expected=status,issues=[dict(score=value,fixed=None)],family=key)
    rows=[sample("a","full",.7),sample("b","refuse",.8),sample("c","partial",.9)]
    stats=calibrate.stats(rows,.5)
    assert stats["false_answer"]==1 and stats["over_answer"]==1
    result=calibrate.diagnostics(rows)
    assert result["diagnostic"]["threshold"]>1
    assert result["held_out_totals"]["n"]==3
    assert calibrate.predict([],0)=="refuse"
    assert calibrate.predict([dict(fixed="clarify",score=1)],.5)=="clarify"
    assert calibrate.predict([dict(fixed="refuse",score=1),dict(fixed=None,score=.6)],.5)=="partial"


def test_cap_across_restarts_and_workers(tmp_path):
    path=tmp_path/"spend.sqlite"
    for value in (0,-1,1.01,float("nan")):
        with pytest.raises(ValueError):
            meter.Meter(path,value)
    cap=1000/meter.UNITS
    ledger=meter.Meter(path,cap)
    def reserve(_):
        try:
            return ledger.reserve("q","stage",100,25)
        except meter.BudgetStop:
            return None
    with ThreadPoolExecutor(max_workers=4) as pool:
        keys=[k for k in pool.map(reserve,range(10)) if k is not None]
    assert len(keys)==4
    ledger.settle(keys[0],None,0,1)
    ledger=meter.Meter(path,cap)
    assert ledger.summary()["estimated_usd_with_reservations"]==cap
    ledger.settle(keys[1],dict(promptTokenCount=10,candidatesTokenCount=3,thoughtsTokenCount=2,
                               totalTokenCount=15),10,1)
    assert ledger.summary()["estimated_usd_with_reservations"]==790/meter.UNITS
    with pytest.raises(meter.BudgetStop):
        ledger.reserve("q","stage",100,25)


def test_transport_and_privacy(tmp_path):
    results=security.run(tmp_path/"security.json")
    assert not results["failed"] and results["network_calls"]==0
    assert results["groups"]["transport"]["passed"]==6
    assert "example.invalid" not in (tmp_path/"security.json").read_text("utf8")


def test_strict_scores_and_no_method_leak():
    q=dict(question="X",answerable=True,answer_rubric="Y",evidence_groups=[dict(evidence_quote="Z")])
    item=dict(variant="A",answer=dict(text="answer",claims=[dict(claim_id="C",evidence_ids=["E"])]),sources=[])
    data=score.request(q,item)
    assert "variant" not in data
    llm=Mock()
    llm.ask.return_value=dict(all_correct=True,unsupported=False,group_1="correct",pair_1=True,complete_1=True)
    result=score.evaluate(llm,data)
    assert result["groups"]==["correct"] and result["citation_pairs"]==[True]
    del llm.ask.return_value["pair_1"]
    assert score.evaluate(llm,data) is None
    llm.ask.return_value["pair_1"]=1
    assert score.evaluate(llm,data) is None


def test_blocked_transport_is_not_a_refusal():
    item={"answer":{"privacy":"ERROR"},"shared":{"timing":[]},"generation":{"timing":[]}}
    assert not score.available(item)
    item["answer"]["privacy"]="PASS"
    assert score.available(item)
    item["generation"]["timing"].append(dict(state="error"))
    assert not score.available(item)
    result=report.quality([dict(reviewed=False)])
    assert result["pending"]==1 and result["required_coverage"]["rate"] is None


def test_review_integrity():
    task=dict(id="x",revision="v1",kind_task="answers",claims=[],gold=["a"])
    batches={"answers":[task]}
    record=dict(id="x",revision="v1",reviewer="test",confirmed=True,expected="full",groups=["missing"],
                citation_pairs=[],claims_with_complete_sources=[],unsupported=False,all_correct=False)
    def check(*args):
        return review.validate(batches,dict(format="legalqa-review-v1",decisions=list(args)),None)
    assert check(record)["answers"]["x"]==record
    for bad in (dict(reviewer=" "),dict(revision="v2"),dict(unsupported=1),dict(groups=[]),
                dict(confirmed=False),dict(citation_pairs=[True]),dict(id="unknown")):
        with pytest.raises(ValueError):
            check(dict(record,**bad))
    with pytest.raises(ValueError):
        check(record,record)


def test_review_unicode_span():
    index=SimpleNamespace(v1={"d":{"body_text":"Đoạn nguồn"}})
    task={"version":"v"}
    ref=dict(node_id="d",version_id="v",start=0,end=4,quote="Đoạn")
    record=dict(expected="full",difficulty="easy",rubric="test",
                issues=[dict(issue_id="I1",alternatives=[[ref]])])
    review.check_label(task,record,index)
    ref["quote"]="Sai"
    with pytest.raises(ValueError):
        review.check_label(task,record,index)


def test_pilot_resume_never_replays_successful_answers(tmp_path,monkeypatch):
    question="Ví dụ"
    prep=Prepared(Guard("ALLOW",question))
    for v in VARIANTS:
        save(tmp_path/v/"q001.json",dict(preparation=fingerprint(asdict(prep)),answer=dict(privacy="PASS"),shared=dict(timing=[]),
                                          generation=dict(timing=[])))
    never=Mock(side_effect=AssertionError("unexpected API call"))
    monkeypatch.setattr(pilot,"MeasuredGemini",never)
    pilot.experiment(None,None,dict(question_id="q001",question=question),None,tmp_path,object(),True,True)
    assert not never.called


def test_only_signature_footer_can_be_omitted():
    from legal_kg.privacy_filter import sensitive
    prefix="Mục 1. Giữ nguyên nội dung."
    src=dict(id="E01",body=prefix+"\n| CHỦ TỊCH QUỐC HỘI (Đã ký) Nguyễn Mẫu Thử",
             address="a",document="d",version_id="v",lead="",start=0)
    normal=dict(src,id="E02",body=prefix+" | Nguyễn Mẫu Thử")
    ctx={"items":[src,normal]}
    assert pilot.omit_signatures(ctx)==["E01"]
    assert src["body"]==prefix and src["end"]==len(prefix)
    assert sensitive(normal) and not sensitive(src)
    assert pilot.omit_signatures(ctx)==[]
