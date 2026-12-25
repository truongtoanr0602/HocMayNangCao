import json
from types import SimpleNamespace

import pytest

from evaluation.answer_eval import answer_metrics, calibrate, folds
from legal_kg.answer_gate import assess
from legal_kg.citation_check import validate_claim
from legal_kg.issue_extractor import extract_issues
from legal_kg.llm_client import Gemini, GeminiError
from legal_kg.qa_answer import CHECKS, generate as generate_public
from legal_kg.privacy_filter import Guard
from legal_kg.security_guard import Prepared
from legal_kg.qa_index import Settings

TEXT = "Người lao động được nghỉ 14 ngày làm việc."
SOURCE = {"id": "E01", "document": "Luật mẫu 2024", "node_id": "d/article-1",
          "version_id": "s", "address": "Điều 1", "lead": "", "body": TEXT}
QUESTION = "Được nghỉ bao nhiêu ngày?"
CLAIM = {"issue_id": "I1", "claim_id": "I1_C1", "claim_type": "DIRECT", "text": TEXT,
         "evidence_ids": ["E01"], "quotes": [TEXT]}
DRAFT = {"status": "ANSWER", "claims": [CLAIM], "missing_issues": [], "questions": []}
DECISION = {"issues": [{"issue_id": "I1", "action": "allow", "score": .8,
                        "evidence_ids": ["E01"], "reason": "", "requirements": []}]}
CHECKED = {"is_valid": True, "invalid_citations": [], "unaddressed_issues": [],
           "claim_checks": [{"claim_id":"I1_C1", "verdict":"SUPPORTED", "reason":"", **dict.fromkeys(CHECKS, True)}]}
FAILED = {**CHECKED,"is_valid":False, "claim_checks": [{**CHECKED["claim_checks"][0], "negation": False}]}


def generate(data, client):
    prepared = Prepared(Guard("ALLOW", data["question"]), tuple(data["gate"]["issues"]))
    return generate_public(data, client, prepared=prepared)


def fixture():
    return {"settings": Settings().to_dict(), "question": QUESTION, "context": {"items": [SOURCE]},
            "gate": {"issues": extract_issues(QUESTION)}}


def fake_client(*items):
    replies = iter(items)
    calls = []
    def ask(stage, instruction, payload, schema):
        calls.append({"stage": stage, "payload": payload})
        if stage == "privacy":
            return {"action": "PASS", "reason_codes": [], "affected_fields": []}
        return next(replies)
    return SimpleNamespace(ask=ask, calls=calls)


@pytest.mark.parametrize("change,error", [
    ({"evidence_ids":["E99"]}, "unknown_evidence"),
    ({"quotes":["Không có trong nguồn"]}, "quote_absent"),
    ({"text":"Được nghỉ 15 ngày"}, "unsupported_number"),
    ({"issue_id":"I2"}, "invalid_issue"),
    ({"text":"Xem [E03]"}, "invalid_statement"),
])
def test_citation_failures(change, error):
    assert validate_claim({**CLAIM, **change}, ["I1"], {"E01": SOURCE}, QUESTION) == error


def test_recompute_amount_and_reject_mismatch():
    calc = dict(op="multiply", left="14", right="2", result="28")
    c = {**CLAIM, "calculation": calc, "text": "Kết quả 28"}
    assert not validate_claim(c, ["I1"], {"E01": SOURCE}, "nhân 2")
    calc["op"] = "add"
    assert validate_claim(c, ["I1"], {"E01": SOURCE}, "nhân 2") == "bad_calculation"


def test_retry_selects_exact_original_lines_and_rejects_shifted_start_deadline():
    data = fixture()
    quote = "Ngày bắt đầu phải trong khoảng 20 ngày kể từ ngày nộp đơn."
    data["context"]["items"] = [{**SOURCE, "body": "Mẫu.\n" + quote}]
    wrong = {**CLAIM, "text":"Phải hoàn thành trong 20 ngày.", "quotes":[quote]}
    corrected = {k:v for k,v in CLAIM.items() if k != "quotes"}
    corrected.update(text=wrong["text"], line_ids=["E01.L2"])
    result = generate(data, fake_client(DECISION, {**DRAFT,"claims":[wrong]},
                                       {**DRAFT,"claims":[corrected]}, CHECKED))
    assert result["attempts"][0]["errors"] == ["timing_scope"]
    assert result["claims"][0]["quotes"] == [quote]
    assert result["claims"][0]["text"] == quote
    assert result["calls"][3]["payload"]["generated_answer"]["claims"][0]["text"] == quote
    assert "line_ids" not in result["claims"][0]
    corrected["line_ids"] = ["E99.L2"]
    result = generate(data, fake_client(DECISION, {**DRAFT,"claims":[wrong]}, {**DRAFT,"claims":[corrected]}))
    assert result["status"] == "refuse"


def test_gate_partial_conflicting_unverified_version():
    issues = extract_issues("Được nghỉ bao nhiêu ngày và mức lương tính thế nào?")
    assert len(issues) == 2
    issues[1]["needs_info"] = True
    assert assess(issues, {"E01":SOURCE}, threshold=.1)["status"] == "partial"
    assert assess(issues, {}, threshold=.1)["status"] == "clarify"
    assert assess(issues[:1], {"E01":{**SOURCE, "conflict":True}}, threshold=.1)["status"] == "refuse"
    other = extract_issues("Luật mẫu 2014 quy định nghỉ bao nhiêu ngày?")
    assert assess(other, {"E01":SOURCE}, threshold=.1)["status"] == "refuse"


def test_one_retry_and_render_verified_sources_only():
    result = generate(fixture(), fake_client(DECISION, DRAFT, FAILED, DRAFT, CHECKED))
    assert result["status"] == "full"
    assert len(result["attempts"]) == 2
    assert result["calls"][1]["payload"]["legal_evidence"] == result["calls"][3]["payload"]["legal_evidence"]
    assert "[E01]" in result["text"] and "Điều 1" in result["text"]
    assert not any("answer_rubric" in str(c) for c in result["calls"])


def test_conditional_answer_stays_partial_and_requires_independent_verification():
    conditional = {**DRAFT, "status":"PARTIAL_ANSWER", "questions":["Do not display this."]}
    result = generate(fixture(), fake_client(DECISION, conditional, CHECKED))
    assert result["status"] == "partial" and result["claims"] and result["missing_info"]
    assert "Do not display" not in result["text"]
    result = generate(fixture(), fake_client(DECISION, conditional, FAILED, conditional, FAILED))
    assert result["status"] == "refuse" and not result["claims"]


def test_match_reversed_and_multiple_quotes_only_within_cited_sources():
    data = fixture()
    second = {**SOURCE, "id": "E02", "body": "Có điều kiện riêng. Cần đối chiếu thời gian."}
    data["context"]["items"].append(second)
    claim = {**CLAIM, "evidence_ids": ["E01", "E02"],
             "quotes": ["Có điều kiện riêng.", TEXT, "Cần đối chiếu thời gian."]}
    draft = {**DRAFT, "claims": [claim]}
    decision = {"issues": [{**DECISION["issues"][0], "evidence_ids": ["E01", "E02"]}]}
    result = generate(data, fake_client(decision, draft, CHECKED))
    assert result["claims"][0]["quote_evidence_ids"] == ["E02", "E01", "E02"]
    assert "quote_evidence_ids" not in draft["claims"][0]
    second["body"] += " " + TEXT
    result = generate(data, fake_client(decision, draft, draft))
    assert result["status"] == "refuse"
    assert "quote_absent" in result["attempts"][0]["errors"]


def test_rejected_calculation_retry_has_no_calculation_and_still_verifies():
    bad = {**CLAIM, "calculation": {"op":"divide", "left":"1", "right":"14", "result":"0.0714"}}
    first = {**DRAFT, "claims": [bad]}
    client = fake_client(DECISION, first, DRAFT, CHECKED)
    schemas = []
    def request(stage, instruction, payload, schema):
        if stage == "answer":
            schemas.append(schema["properties"]["claims"]["items"]["properties"])
        return client.ask(stage, instruction, payload, schema)
    result = generate(fixture(), SimpleNamespace(calls=client.calls, ask=request))
    assert "calculation" in schemas[0] and "calculation" not in schemas[1]
    assert result["status"] == "full" and [c["stage"] for c in result["calls"][-2:]] == ["verify", "privacy"]
    assert "bad_calculation" in result["attempts"][0]["errors"]


def test_incomplete_issue_and_unverified_reasons_never_pass_through():
    incomplete = {**CHECKED, "is_valid": False, "claim_checks": [{**CHECKED["claim_checks"][0], "complete_issue": False}]}
    result = generate(fixture(), fake_client(DECISION, DRAFT, incomplete, DRAFT, incomplete))
    assert result["status"] == "refuse" and "I1:complete_issue" in result["attempts"][0]["errors"]
    for action in ("refuse", "clarify"):
        decision = {**DECISION["issues"][0], "action": action, "reason": "unverified [E99]",
                    "missing_fields": ["loại hợp đồng", "unverified"]}
        result = generate(fixture(), fake_client({"issues": [decision]}))
        assert result["status"] == action and "unverified" not in result["text"]
        if action == "clarify":
            assert "loại hợp đồng" in result["text"]


def test_claim_rejected_twice_no_unverified_text():
    result = generate(fixture(), fake_client(DECISION, DRAFT, FAILED, DRAFT, FAILED))
    assert result["status"] == "refuse" and not result["claims"]
    assert TEXT not in result["text"]
    result = generate(fixture(), fake_client(DECISION, None, {}))
    assert result["status"] == "refuse"


def test_no_call_without_context_and_recheck_threshold():
    data = fixture()
    data["settings"]["answer_threshold"] = .95
    assert generate(data, fake_client(DECISION))["status"] == "refuse"
    data["context"]["items"] = []
    assert [c["stage"] for c in generate(data, fake_client())["calls"]] == ["privacy"]


def test_malformed_gate_refuses_and_partial_claims_are_isolated():
    assert generate(fixture(), fake_client(None))["status"] == "refuse"
    data = fixture()
    data["gate"]["issues"].append({"issue_id":"I2", "text":"Mức tiền?"})
    gate = {"issues": DECISION["issues"] + [{**DECISION["issues"][0], "issue_id":"I2"}]}
    bad = {**DRAFT, "claims": [CLAIM, {**CLAIM, "issue_id":"I2", "claim_id":"I2_C1", "evidence_ids":["E99"]}]}
    result = generate(data, fake_client(gate, bad, CHECKED, bad, CHECKED))
    assert result["status"] == "partial"
    assert result["claims"] == [{**CLAIM, "quote_evidence_ids": ["E01"]}]
    assert "E99" not in result["text"]


def test_env_file_and_shell_override(tmp_path, monkeypatch):
    from legal_kg.llm_client import config
    for k in ("GEMINI_API_KEY","GEMINI_MODEL","LEGALQA_API_KEY","GOOGLE_API_KEY"):
        monkeypatch.delenv(k, raising=False)
    dotenv = tmp_path / ".env"
    dotenv.write_text("NEO4J_PASSWORD=unrelated\nGEMINI_API_KEY='demo'\nGEMINI_MODEL=gemini-test\n")
    assert config(dotenv) == ("demo","gemini-test")
    monkeypatch.setenv("GEMINI_API_KEY", "env")
    assert config(dotenv)[0] == "env"


def test_transport_uses_header_and_does_not_leak_credentials(monkeypatch):
    import urllib.request
    import urllib.error
    monkeypatch.setenv("GEMINI_API_KEY", "demo-secret")
    def reject(req, timeout):
        assert req.get_header("X-goog-api-key") == "demo-secret"
        assert "demo-secret" not in req.full_url and b"demo-secret" not in req.data
        raise urllib.error.HTTPError(req.full_url, 403, "demo-secret", {}, None)
    monkeypatch.setattr(urllib.request, "urlopen", reject)
    with pytest.raises(GeminiError) as error:
        Gemini(Settings())._post("countTokens", {})
    assert "demo-secret" not in str(error.value) and "403" in str(error.value)


def test_gemini_protocol_count_limits_and_no_key_in_logs(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "private-demo-key")
    client = Gemini(Settings())
    outgoing = []
    def post(method, data):
        outgoing.append((method, data))
        if method == "countTokens":
            return {"totalTokens": 42}
        return {"candidates": [{"finishReason": "STOP",
                                "content": {"parts": [{"text": json.dumps(DRAFT)}]}}]}
    monkeypatch.setattr(client, "_post", post)
    assert client.ask("answer", "instructions", {}, {}) == DRAFT
    assert [m for m,_ in outgoing] == ["countTokens", "generateContent"]
    assert "private-demo-key" not in json.dumps(client.calls)
    monkeypatch.setattr(client, "_post", lambda *args: {"totalTokens": 12001})
    with pytest.raises(GeminiError):
        client.ask("answer", "instructions", {}, {})


def test_grouped_calibration_only_dev_and_review_denominators():
    questions = [{"question_id": str(i), "split":"dev", "article_family_ids": [str(i//2)],
                  "answerable": bool(i%2)} for i in range(20)]
    assigned = folds(questions)
    assert assigned["0"] == assigned["1"]
    scores = {str(i): [.8 if i%2 else .2] for i in range(20)}
    assert calibrate(questions, scores)["out_of_fold"]["false_answer"]["count"] == 0
    with pytest.raises(ValueError):
        calibrate([{**questions[0], "split":"test"}], scores)
    assert answer_metrics([{}])["correct_complete"]["rate"] is None
    row = {"status":"partial", "expected":"full", "reviewed":True, "all_correct":False,
           "unsupported":True, "citation_pairs":[True, False], "claims_with_complete_sources":[False]}
    result = answer_metrics([row])
    assert result["citation_pairs"]["rate"] == .5 and result["partial_error"]["rate"] == 1


def test_calibration_sweep_requires_reviews_and_counts_partial_errors():
    from scripts.qa_calibration import sweep
    decisions = {"I1": {"action": "allow", "score": .4}, "I2": {"action": "refuse", "score": .9}}
    data = {"c1": {"decisions": decisions}, "c2": {"decisions": decisions}}
    review = {"question_id": "c1", "expected": {"I1": "refuse", "I2": "refuse"}}
    with pytest.raises(ValueError):
        sweep(data, [review])
    review.update(reviewed=True, reviewer="reviewer")
    result = sweep(data, [review])
    assert result["pending"] == 1
    first, last = result["curve"][0], result["curve"][-1]
    assert first["false_answer"]["count"] == first["wrong_partial"]["count"] == 1
    assert first["false_refusal"]["rate"] is None
    assert last["refuse"] == 1 and last["exact_actions"]["count"] == 1
    with pytest.raises(ValueError):
        sweep(data, [review, review])


DECREE = {**SOURCE, "document": "Văn bản: Nghị định 293/2025/NĐ-CP · Số hiệu: 293/2025/NĐ-CP",
          "address": "Điều 5: Hiệu lực > Khoản 1", "body": "Có hiệu lực từ ngày 01 tháng 01 năm 2026."}


@pytest.mark.parametrize("text,question,error", [
    ("Nghị định 293/2025/NĐ-CP có hiệu lực từ ngày 01 tháng 01 năm 2026.", "Khi nào có hiệu lực?", None),
    ("Nghị định 293/2025 có hiệu lực từ ngày 01 tháng 01 năm 2026.", "Khi nào có hiệu lực?", None),
    ("Thông báo trước 2 ngày là chưa đủ.", "Báo trước 02 ngày có đúng không?", None),
    # Other documents, bare parts of the official number and changed units still need a citation.
    ("Nghị định 145/2020/NĐ-CP có hiệu lực từ năm 2026.", "Khi nào có hiệu lực?", "unsupported_number"),
    ("Được nghỉ 293 ngày.", "Được nghỉ mấy ngày?", "unsupported_number"),
    ("Có hiệu lực từ năm 2025.", "Khi nào có hiệu lực?", "unsupported_number"),
    ("Phải báo trước 2 tháng.", "Báo trước 2 ngày có đúng không?", "unsupported_number"),
    ("Báo trước 2 ngày, chậm nhất 2 tháng.", "Báo trước 2 ngày có đúng không?", "unsupported_number"),
])
def test_number_check_accepts_document_names_and_restated_facts(text, question, error):
    claim = {**CLAIM, "text": text, "quotes": [DECREE["body"]]}
    assert validate_claim(claim, ["I1"], {"E01": DECREE}, question) == error


def test_number_check_accepts_law_title_with_or_without_nam():
    source = {**DECREE, "document": "Văn bản: Bộ luật Lao động 2019 · Số hiệu: 45/2019/QH14"}
    for name in ("Bộ luật Lao động 2019", "Bộ luật Lao động năm 2019", "Bộ luật số 45/2019/QH14"):
        claim = {**CLAIM, "text": name + " quy định nội dung này.", "quotes": [source["body"]]}
        assert validate_claim(claim, ["I1"], {"E01": source}, "Quy định thế nào?") is None
