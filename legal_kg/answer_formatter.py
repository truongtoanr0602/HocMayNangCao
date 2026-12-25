"""Deterministic Vietnamese presentation of verified claims only."""
import re

from .privacy_filter import BLOCKED, OUTSIDE, PARTIAL, UNSAFE

STATUS = {"full": "ANSWER", "partial": "PARTIAL_ANSWER", "clarify": "CLARIFY",
          "refuse": "ABSTAIN", "blocked": "SECURITY_BLOCKED", "out_of_scope": "OUT_OF_SCOPE"}
HEADINGS = {"full": "Kết luận", "partial": "Kết luận cho phần đủ căn cứ",
            "clarify": "Cần thêm thông tin", "refuse": "Chưa đủ căn cứ"}
NOTE = "Kết quả dựa trên bộ văn bản đã nạp. Cần đối chiếu hiệu lực tại thời điểm xảy ra sự việc."


# Service failures still release nothing, but must not blame the user's question.
SERVICE = {
    "SERVICE_BUSY": "Gemini đang quá tải hoặc chưa kết nối được. Bạn hãy thử lại sau ít phút.",
    "SERVICE_QUOTA": "Đã hết lượt gọi Gemini trong ngày. Bạn hãy thử lại vào ngày mai.",
    "SERVICE_CONFIG": "Gemini từ chối yêu cầu. Bạn hãy kiểm tra API key và tên model trong .env."}


def stopped(action, reason=""):
    outside = action == "OUT_OF_SCOPE"
    status = "out_of_scope" if outside else "blocked"
    message = OUTSIDE if outside else BLOCKED if action == "BLOCK" else UNSAFE
    code = STATUS[status]
    if action == "ERROR" and reason in SERVICE:
        code, message = "SERVICE_UNAVAILABLE", SERVICE[reason]
    return {"status": status, "status_code": code, "claims": [], "missing_info": [],
            "missing_issues": [], "questions": [], "text": message, "question": "", "sources": [],
            "attempts": [], "calls": [], "latency_ms": 0., "privacy": action}


def citation_address(source, claims):
    """Use a covered child's address only when every quote points into that child."""
    spans = source.get("covered_spans")
    if not spans:
        return source["address"]
    body = source["body"]
    quotes = [q for c in claims for k, q in zip(c.get("quote_evidence_ids", []), c.get("quotes", []))
              if k == source["id"]]
    if not quotes or any(not q or body.count(q) != 1 for q in quotes):
        return source["address"]
    candidates = [s for s in spans if 0 <= s["start"] < s["end"] <= len(body)
                  and all(q in body[s["start"]:s["end"]] for q in quotes)]
    if not candidates:
        return source["address"]
    deepest = max(candidates, key=lambda s: s["node_id"].count("/"))
    if not all((deepest["node_id"] + "/").startswith(s["node_id"] + "/") for s in candidates):
        return source["address"]
    return deepest["address"]


def location(source, claims):
    """Only narrow a whole article when every quote maps to an unambiguous numbered line."""
    address = citation_address(source, claims)
    path = [part.split(":", 1)[0] for part in address.split(" > ")
            if part.startswith(("Điều ", "Khoản ", "Điểm "))]
    if not path:
        return address
    if len(path) > 1:
        return " ".join(reversed(path))
    body = source.get("body", "")
    quotes = [q for c in claims for k, q in zip(c.get("quote_evidence_ids", []), c.get("quotes", []))
              if k == source["id"]]
    matches = {}
    for quote in quotes:
        if not quote or "\n" in quote or body.count(quote) != 1:
            return path[0]
        line = body[:body.index(quote)].count("\n")
        lines = body.split("\n")[:line+1]
        clauses = [m[1] for s in lines if (m := re.match(r"^(\d+[a-zđ]?)\.\s", s))]
        if not clauses:
            return path[0]
        point = re.match(r"^([a-zđ])\)\s", lines[-1])
        points = matches.setdefault(clauses[-1], [])
        if point and point[1] not in points:
            points.append(point[1])
    labels = [("điểm " + ", ".join(points) + " " if points else "") + "khoản " + num
              for num, points in matches.items()]
    return (", ".join(labels) + " " + path[0]).strip()


def render(answer, evidence, *, partial_block=False, hide_titles=()):
    """Titles and evidence codes come from the backend, never from generated markup."""
    lines = [HEADINGS[answer["status"]]]
    groups, used = {}, {}
    for claim in answer["claims"]:
        refs = " ".join(f"[{k}]" for k in claim["evidence_ids"])
        text = " ".join(claim["text"].split())
        groups.setdefault(claim["issue_id"], []).append(f"{text} {refs}")
        for key in claim["evidence_ids"]:
            item = evidence[key]
            address = location(item, answer["claims"])
            document = item["document"].removeprefix("Văn bản: ").replace(" · Số hiệu: ", " số ")
            used[key] = address if key in hide_titles else f"{address} · {document}"
    for issue, sentences in groups.items():
        prefix = f"{issue[1:]}. " if len(groups) > 1 or answer["missing_info"] else ""
        lines.append(prefix + sentences[0])
    details = [(issue, sentences[1:]) for issue, sentences in groups.items() if len(sentences) > 1]
    if details:
        lines.extend(["", "Giải thích và điều kiện áp dụng"])
        for issue, sentences in details:
            if len(groups) > 1:
                lines.append(f"Ý {issue[1:]}")
            lines.extend(f"• {text}" for text in sentences)
    if answer["missing_info"]:
        if groups:
            lines.extend(["", "Phần cần làm rõ"])
        lines.extend(answer["missing_info"])
    if used:
        lines.extend(["", "Căn cứ pháp lý"])
        lines.extend(f"[{k}] {used[k]}" for k in sorted(used))
        lines.extend(["", "Lưu ý", NOTE])
    if partial_block:
        lines.extend(["", PARTIAL])
    return "\n".join(lines)
