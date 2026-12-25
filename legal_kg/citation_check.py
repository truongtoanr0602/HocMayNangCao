"""Validate generated claims locally, then request independent passage-level checks."""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import operator
import re

from .support_scorer import version_ok

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
OPS = {"add": operator.add, "subtract": operator.sub, "multiply": operator.mul, "divide": operator.truediv}


def numbers(text):
    return {n.lstrip("0") or "0" for n in NUMBER.findall(text)}


def _without_document_names(statement, sources):
    """Drop the names and official numbers of cited documents. They identify a source, not a legal figure."""
    for source in sources:
        title, _, number = source["document"].removeprefix("Văn bản: ").partition(" · Số hiệu: ")
        names = [title, number]
        if match := re.fullmatch(r"(.+?) (\d{4})", title):
            names.append(f"{match[1]} năm {match[2]}")
        if match := re.match(r"\d+/\d{4}(?=/)", number):
            names.append(match[0])
        for name in sorted(filter(None, names), key=len, reverse=True):
            statement = re.sub(rf"(?<![\w/]){re.escape(name)}(?![\w/])", " ", statement, flags=re.I)
    return statement


def _repeated_facts(statement, question):
    """Numbers restated from the question with the same following word, such as "2 ngày"."""
    def quantities(text):
        return {((n.lstrip("0") or "0"), word.casefold())
                for n, word in re.findall(rf"({NUMBER.pattern})\s+([^\W\d_]+)", text)}
    stated, asked = quantities(statement), quantities(question)
    # A number that also appears with another unit still needs a citation.
    return {n for n, _ in stated & asked} - {n for n, _ in stated - asked}


def calculation_ok(calc, basis, statement):
    if not isinstance(calc, dict) or not all(isinstance(calc.get(k), str) for k in ("op", "left", "right", "result")):
        return False
    if calc["op"] not in OPS or any(not re.fullmatch(r"-?\d{1,18}(?:\.\d{1,8})?", calc[k])
                                   for k in ("left", "right", "result")):
        return False
    if any(calc[k] not in numbers(basis) for k in ("left", "right")) or calc["result"] not in numbers(statement):
        return False
    try:
        return OPS[calc["op"]](Decimal(calc["left"]), Decimal(calc["right"])) == Decimal(calc["result"])
    except (ArithmeticError, InvalidOperation):
        return False


def quote_sources(ids, quotes, evidence):
    """Match every quote to an explicitly cited source and require coverage of every ID.

    A provision and its own Clause or Point may both contain a quote. The deepest one is
    then the source. Matches in unrelated provisions stay ambiguous and are rejected.
    """
    def text(key):
        return evidence[key]["lead"] + "\n" + evidence[key]["body"]

    def inside(child, parent):
        a, b = evidence[child], evidence[parent]
        return a["version_id"] == b["version_id"] and a["node_id"].startswith(b["node_id"] + "/")

    mapping = []
    for quote in quotes:
        if not isinstance(quote, str) or not quote.strip():
            return None
        matches = [k for k in ids if quote in text(k)]
        if len(matches) > 1:
            matches.sort(key=lambda k: -evidence[k]["node_id"].count("/"))
            if not all(inside(a, b) for a, b in zip(matches, matches[1:])):
                return None
        if not matches:
            return None
        mapping.append(matches[0])
    used = set(mapping)
    # A cited ancestor is covered when it literally contains a quote assigned to its descendant.
    unused = [k for k in ids if k not in used]
    if all(any(inside(m, k) and q in text(k) for q, m in zip(quotes, mapping)) for k in unused):
        return mapping
    return None


def validate_claim(claim, allowed, evidence, question):
    if not isinstance(claim, dict) or not isinstance(claim.get("issue_id"), str) or claim["issue_id"] not in allowed:
        return "invalid_issue"
    statement, ids, quotes = claim.get("text"), claim.get("evidence_ids"), claim.get("quotes")
    if (not isinstance(statement, str) or not statement.strip()
            or re.search(r"\bE\d+\b|https?://|www\.|[\r\n<>]", statement, re.I)):
        return "invalid_statement"
    if not isinstance(ids, list) or not ids or any(not isinstance(k, str) or k not in evidence for k in ids):
        return "unknown_evidence"
    if not isinstance(quotes, list) or len(quotes) < len(ids) or len(set(ids)) != len(ids):
        return "invalid_quotes"
    if any(not version_ok(question, evidence[k]) for k in ids):
        return "wrong_version"
    if quote_sources(ids, quotes, evidence) is None:
        return "quote_absent"
    # A deadline for starting a period is not a deadline for finishing it.
    if (re.search(r"\b(?:trong|khoảng|hạn|kể từ)\b", statement, re.I)
            and not re.search(r"\b(?:bắt đầu|khởi đầu)\b", statement, re.I)):
        for k in ids:
            for line in evidence[k]["body"].splitlines():
                if (re.match(r"^(?:\d+\.\s*)?(?:ngày|thời điểm) bắt đầu\b", line, re.I)
                        and any(q in line for q in quotes) and numbers(statement) & numbers(line)):
                    return "timing_scope"
    basis = "\n".join(quotes + [evidence[k]["address"] for k in ids])
    plain = _without_document_names(statement, [evidence[k] for k in ids])
    extra = numbers(plain) - numbers(basis) - _repeated_facts(plain, question)
    calc = claim.get("calculation")
    if calc is not None:
        if not calculation_ok(calc, question + "\n" + basis, statement):
            return "bad_calculation"
        extra.discard(calc["result"])
    if extra:
        return "unsupported_number"
    return None


