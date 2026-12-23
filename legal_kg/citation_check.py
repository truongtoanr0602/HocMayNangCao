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
    """Match every quote to an explicitly cited source and require coverage of every ID."""
    mapping = []
    for quote in quotes:
        if not isinstance(quote, str) or not quote.strip():
            return None
        matches = [k for k in ids if quote in evidence[k]["lead"] + "\n" + evidence[k]["body"]]
        if len(matches) != 1:
            return None
        mapping.append(matches[0])
    return mapping if set(mapping) == set(ids) else None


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
    extra = numbers(statement) - numbers(basis)
    calc = claim.get("calculation")
    if calc is not None:
        if not calculation_ok(calc, question + "\n" + basis, statement):
            return "bad_calculation"
        extra.discard(calc["result"])
    if extra:
        return "unsupported_number"
    return None


