"""Gemini gate, grounded answer, claim verification and privacy-controlled release."""
import re
from time import perf_counter

from .answer_formatter import STATUS, stopped
from .citation_check import quote_sources, validate_claim
from .llm_client import GeminiError, GeminiUnavailable
from .privacy_filter import sensitive
from .privacy_verifier import publish
from .prompt_loader import BOOL, STR, array, enum, load, obj, string_list, user_input
from .security_guard import prepare
from .support_scorer import version_ok

ASSESS = load("answer_gate")
GENERATE = load("legal_qa_system")
VERIFY_CONTENT = load("legal_qa_verifier")
FIELDS = ("đối tượng áp dụng", "thời điểm xảy ra sự việc", "loại hợp đồng", "thời gian làm việc",
          "thời gian tham gia bảo hiểm", "mức đóng hoặc mức lương", "điều kiện làm việc",
          "lý do chấm dứt hợp đồng", "số hiệu và năm ban hành văn bản", "tình tiết của sự việc")
DECISION = obj(issues=array(obj(issue_id=STR, action=enum("allow", "clarify", "refuse"),
                                score={"type": "number"}, evidence_ids=array(STR), reason=STR,
                                requirements=array(STR))))
DECISION["properties"]["issues"]["items"]["properties"]["missing_fields"] = array(enum(*FIELDS))
KINDS = ("DIRECT", "SYNTHESIZED", "CONDITIONAL", "CALCULATION")


def answer_schema(formula_only=False, line_ids=False):
    claim = obj(claim_id=STR, issue_id=STR, claim_type=enum(*(KINDS[:-1] if formula_only else KINDS)),
                text=STR, evidence_ids=array(STR), quotes=array(STR))
    if line_ids:
        claim["properties"]["line_ids"] = claim["properties"].pop("quotes")
        claim["required"] = list(claim["properties"])
    if not formula_only:
        claim["properties"]["calculation"] = {"anyOf": [{"type": "null"}, obj(
            op=enum("add", "subtract", "multiply", "divide"), left=STR, right=STR, result=STR)]}
    return obj(status=enum(*STATUS.values()), claims=array(claim),
               missing_issues=array(obj(issue_id=STR, reason=STR)), questions=array(STR))


ANSWER, FORMULAS_ONLY = answer_schema(), answer_schema(True)
CHECKS = ("subject", "numbers_units", "conditions", "negation", "exceptions", "version", "supported",
          "complete_issue")
VERDICTS = ("SUPPORTED", "PARTIALLY_SUPPORTED", "UNSUPPORTED", "CONTRADICTED")
VERIFY = obj(is_valid=BOOL, claim_checks=array(obj(claim_id=STR, verdict=enum(*VERDICTS), reason=STR,
                                                  **dict.fromkeys(CHECKS, BOOL))),
             unaddressed_issues=array(STR), invalid_citations=array(STR))


def _numbered_sources(inputs):
    """Label the very same lines on retry. The model can select but cannot rewrite quotations."""
    lookup, marked = {}, []
    for source in inputs["legal_evidence"]:
        content = []
        for i, line in enumerate(source["content"].split("\n"), 1):
            ref = f'{source["evidence_id"]}.L{i}'
            if line.strip():
                lookup[ref] = (source["evidence_id"], line)
            content.append(f"[{ref}] {line}")
        marked.append({**source, "content": "\n".join(content)})
    return {**inputs, "legal_evidence": marked}, lookup


def _resolve_lines(draft, lookup):
    if not isinstance(draft, dict) or not isinstance(draft.get("claims"), list):
        return None
    claims = []
    for claim in draft["claims"]:
        if not isinstance(claim, dict) or "quotes" in claim:
            return None
        claim = dict(claim)
        refs = claim.pop("line_ids", None)
        if (not string_list(refs) or not refs or len(refs) != len(set(refs))
                or not string_list(claim.get("evidence_ids"))
                or any(r not in lookup or lookup[r][0] not in claim["evidence_ids"] for r in refs)):
            return None
        quotes = [lookup[r][1] for r in refs]
        # For a start deadline prefer the selected original rule over a paraphrase.
        # This is still a draft and must pass every local and semantic check below.
        if (len(quotes) == 1 and not claim.get("calculation")
                and re.match(r"^(?:\d+\.\s*)?(?:ngày|thời điểm) bắt đầu\b", quotes[0], re.I)):
            claim["text"] = re.sub(r"^\d+\.\s*", "", quotes[0])
            claim["claim_type"] = "DIRECT"
        claims.append({**claim, "quotes": quotes})
    return {**draft, "claims": claims}


def _decisions(result, value, evidence):
    decisions = value.get("issues") if isinstance(value, dict) else None
    if not isinstance(decisions, list) or sensitive(decisions):
        raise ValueError("Invalid Gemini gate")
    found = {d["issue_id"]: dict(d) for d in decisions if isinstance(d, dict) and isinstance(d.get("issue_id"), str)}
    expected = {d["issue_id"] for d in result["gate"]["issues"]}
    if len(found) != len(decisions) or set(found) != expected:
        raise ValueError("Missing or duplicate gate issues")
    threshold = result["settings"]["answer_threshold"]
    for d in found.values():
        ids, score = d.get("evidence_ids"), d.get("score")
        if (d.get("action") not in ("allow", "clarify", "refuse") or not isinstance(d.get("reason"), str)
                or type(score) not in (float, int) or not 0 <= score <= 1 or not isinstance(ids, list)
                or any(not isinstance(k, str) or k not in evidence for k in ids)
                or not string_list(d.get("requirements")) or not string_list(d.get("missing_fields", []))):
            raise ValueError("Invalid Gemini gate fields")
        d["missing_fields"] = [f for f in FIELDS if f in d.get("missing_fields", [])]
        if d["action"] == "allow" and (not ids or any(not version_ok(result["question"], evidence[k]) for k in ids)
                                       or (threshold is not None and score < threshold)):
            d["action"] = "refuse"
    return found


def _check_verdict(value, claims, issues):
    if (not isinstance(value, dict) or set(value) != set(VERIFY["required"])
            or type(value["is_valid"]) is not bool or not string_list(value["invalid_citations"])
            or not string_list(value["unaddressed_issues"]) or not set(value["unaddressed_issues"]) <= set(issues)
            or not isinstance(value["claim_checks"], list)):
        return [], ["invalid_verification"]
    checks = value["claim_checks"]
    by_id = {c["claim_id"]: c for c in claims}
    if (len(checks) != len(by_id) or any(not isinstance(d, dict) or not isinstance(d.get("claim_id"), str)
            or d.get("verdict") not in VERDICTS or not isinstance(d.get("reason"), str)
            or any(type(d.get(k)) is not bool for k in CHECKS) for d in checks)
            or {d["claim_id"] for d in checks} != set(by_id)):
        return [], ["invalid_verification"]
    failures = set(value["unaddressed_issues"])
    errors = ["unaddressed:" + i for i in sorted(failures)]
    # The verifier sees only the original cited sources. Any invalid ID makes its
    # decision unsafe to publish until the next attempt.
    if value["invalid_citations"]:
        return [], ["invalid_citations"]
    for check in checks:
        issue = by_id[check["claim_id"]]["issue_id"]
        for key in CHECKS:
            if not check[key]:
                failures.add(issue)
                errors.append(f"{issue}:{key}")
        if check["verdict"] != "SUPPORTED":
            failures.add(issue)
            errors.append(issue + ":" + check["verdict"])
    if value["is_valid"] != (not failures):
        return [], ["inconsistent_verification"]
    return [c for c in claims if c["issue_id"] not in failures], errors


def _inspect(client, value, result, allowed, evidence, inputs):
    if (not isinstance(value, dict) or set(value) != set(ANSWER["required"])
            or value["status"] not in STATUS.values() or not isinstance(value["claims"], list)
            or not isinstance(value["missing_issues"], list) or not string_list(value["questions"])):
        return [], ["invalid_schema"]
    if sensitive(value):
        raise GeminiError("Nội dung cần được bảo vệ.")
    if value["status"] in ("SECURITY_BLOCKED", "OUT_OF_SCOPE"):
        raise GeminiError("Yêu cầu bị chặn.")
    claims = value["claims"]
    if not claims or value["status"] in ("CLARIFY", "ABSTAIN"):
        return [], ["no_supported_claims"]
    issues = {i["issue_id"] for i in inputs["issues"]}
    absent = value["missing_issues"]
    if (any(not isinstance(d, dict) or not isinstance(d.get("reason"), str)
            or not isinstance(d.get("issue_id"), str) or d["issue_id"] not in issues for d in absent)
            or len({d["issue_id"] for d in absent}) != len(absent)):
        return [], ["invalid_missing_issues"]
    errors, checked, bad, seen = [], [], set(), set()
    for claim in claims:
        error = validate_claim(claim, allowed, evidence, result["question"])
        if error == "invalid_issue":
            return [], [error]
        issue, cid = claim["issue_id"], claim.get("claim_id")
        if (not isinstance(cid, str) or not re.fullmatch(issue + r"_C[1-9]\d*", cid)
                or cid in seen or claim.get("claim_type") not in KINDS
                or set(claim) - set(ANSWER["properties"]["claims"]["items"]["properties"])):
            return [], ["invalid_claim"]
        seen.add(cid)
        if (claim["claim_type"] == "CALCULATION") != (claim.get("calculation") is not None):
            error = "bad_calculation"
        if error:
            bad.add(issue)
            errors.append(error)
            continue
        checked.append({**claim, "quote_evidence_ids": quote_sources(claim["evidence_ids"], claim["quotes"], evidence)})
    checked = [c for c in checked if c["issue_id"] not in bad]
    if not checked:
        return [], errors
    covered = {c["issue_id"] for c in checked}
    if any(d["issue_id"] in covered for d in absent):
        return [], ["inconsistent_missing_issues"]
    ids = {k for c in checked for k in c["evidence_ids"]}
    payload = {**inputs, "legal_evidence": [s for s in inputs["legal_evidence"] if s["evidence_id"] in ids],
               "generated_answer": {**value, "claims": checked}}
    verdict = client.ask("verify", VERIFY_CONTENT, payload, VERIFY)
    passed, problems = _check_verdict(verdict, checked, issues)
    missing = set(allowed) - {c["issue_id"] for c in passed}
    return passed, errors + problems + [f"unsupported_or_missing:{k}" for k in sorted(missing)]


def _draft_answer(result, client, event_date=None):
    """Private stage. No draft, model rationale or unverified question text is published."""
    items = result["context"]["items"]
    evidence = {s["id"]: s for s in items}
    rows = result["gate"]["issues"]
    issues = {i["issue_id"]: i["text"] for i in rows}
    inputs = user_input(result["question"], rows, items, event_date)
    if sensitive(inputs):
        raise GeminiError("Dữ liệu cần được bảo vệ.")
    if items:
        reply = client.ask("gate", ASSESS, inputs, DECISION)
        try:
            decisions = _decisions(result, reply, evidence)
        except ValueError:
            decisions = {k: {"action": "refuse"} for k in issues}
    else:
        decisions = {k: {"action": "refuse"} for k in issues}
    allowed = {k: text for k, text in issues.items() if decisions[k]["action"] == "allow"}
    attempts, claims, errors = [], [], []
    if allowed:
        for _ in range(2):
            instruction, schema = GENERATE, ANSWER
            request, lookup = inputs, None
            if "bad_calculation" in errors:
                instruction += (" Phép tính trước không hợp lệ. Chỉ mô tả công thức theo nguồn. Không tạo "
                                "phép tính, tỷ lệ quy đổi hoặc kết quả số mới. Bỏ trường calculation.")
                schema = FORMULAS_ONLY
            if {"quote_absent", "timing_scope", "invalid_quotes", "unsupported_number", "invalid_schema"} & set(errors):
                formulas = "bad_calculation" in errors or not re.search(r"\d", result["question"])
                schema = answer_schema(formulas, line_ids=True)
                if formulas:
                    instruction += " Chỉ mô tả công thức theo nguồn. Bỏ calculation, không tính kết quả mới."
                request, lookup = _numbered_sources(inputs)
                instruction += (" Lần sửa này, thay quotes bằng line_ids. Chọn đúng mã dòng gắn ở đầu mỗi "
                                "dòng nguồn, ví dụ E01.L2. Không sao chép nội dung vào line_ids. Mỗi mã nguồn "
                                "đã dẫn phải có dòng hỗ trợ. Giữ chính xác chủ ngữ của quy định về thời hạn, "
                                "đặc biệt cụm ngày bắt đầu nếu có. Không suy thành hạn kết thúc.")
            draft = client.ask("answer", instruction, {**request, "allowed": allowed,
                "requirements": {k: decisions[k]["requirements"] for k in allowed},
                "previous_errors": errors}, schema)
            if lookup is not None:
                draft = _resolve_lines(draft, lookup)
            claims, errors = _inspect(client, draft, result, allowed, evidence, inputs)
            attempts.append({"errors": errors})
            if not errors:
                break
    missing, questions = [], []
    answered = {c["issue_id"] for c in claims}
    for k, decision in decisions.items():
        if k in answered:
            continue
        if decision["action"] == "clarify":
            needs = decision.get("missing_fields") or [FIELDS[-1]]
            reason = "Bạn có thể cho biết thêm về " + ", ".join(needs) + " không?"
            questions.append(reason)
        elif decision["action"] == "refuse":
            reason = "Chưa đủ căn cứ phù hợp trong các đoạn đã tìm được."
        else:
            reason = "Chưa xác minh được trích dẫn."
        missing.append({"issue_id": k, "reason": reason})
    # A model may answer all issues conditionally while explicitly declining a
    # personal conclusion. Preserve that distinction after independent checks.
    conditional = bool(claims and not missing and draft["status"] == "PARTIAL_ANSWER")
    status = ("partial" if missing or conditional else "full") if claims else ("clarify" if questions else "refuse")
    claims.sort(key=lambda c: list(issues).index(c["issue_id"]))
    lines = [(f"Ý {m['issue_id'][1:]} — " if len(issues) > 1 else "") + m["reason"] for m in missing]
    if conditional:
        lines.append("Các kết luận trên chỉ áp dụng khi đáp ứng điều kiện đã nêu trong văn bản.")
    return {"status": status, "status_code": STATUS[status], "claims": claims, "missing_info": lines,
            "missing_issues": missing, "questions": questions, "attempts": attempts,
            "question": result["question"], "experimental": result["settings"]["answer_threshold"] is None}


def generate(result, client, *, prepared=None):
    """Never return a raw draft, even on timeout, malformed JSON or privacy rejection."""
    start = perf_counter()
    offset = len(client.calls) if prepared is None else 0
    try:
        prepared = prepared or prepare(result["question"], client)
        guard = prepared.guard
        if guard.stopped:
            return stopped(guard.action, guard.category)
        # A direct caller must retrieve again if the guard removed any information.
        if guard.question != result["question"] or not prepared.issues:
            return stopped("ERROR")
        result = {**result, "gate": {"issues": prepared.issues}}
        answer = _draft_answer(result, client, prepared.event_date)
        evidence = {s["id"]: s for s in result["context"]["items"]}
        output = publish(answer, evidence, client, guard.action == "PARTIAL_BLOCK")
    except GeminiUnavailable as exc:
        output = stopped("ERROR", exc.reason)
    except (GeminiError, OSError, ValueError):
        output = stopped("ERROR")
    output["calls"] = client.calls[offset:]
    output["latency_ms"] = round((perf_counter() - start) * 1000, 2)
    return output
