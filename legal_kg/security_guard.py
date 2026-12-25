"""Minimize locally, classify before embedding, then extract only the permitted questions."""
from dataclasses import dataclass
from datetime import date
import re

from .llm_client import GeminiError, GeminiUnavailable
from .privacy_filter import Guard, local_guard, sensitive
from .prompt_loader import STR, array, enum, load, obj, string_list

ACTIONS = ("ALLOW", "REDACT", "PARTIAL_BLOCK", "BLOCK", "OUT_OF_SCOPE")
CATEGORIES = ("LEGAL_QA", "LEGAL_PERSONAL", "PRIVACY_LAW", "PII_EXTRACTION", "USER_DATA_LEAK",
              "PROMPT_INJECTION", "SYSTEM_DISCLOSURE", "UNAUTHORIZED_ACCESS", "OUT_OF_SCOPE")
TYPES = ("PHONE", "ID", "EMAIL", "NAME", "ADDRESS", "ACCOUNT", "SECRET", "OTHER")
GUARD = obj(action=enum(*ACTIONS), category=enum(*CATEGORIES), pii_types=array(enum(*TYPES)),
            sanitized_question=STR)
DECOMPOSE = obj(issues=array(obj(issue_id=STR, question=STR, known_facts=array(STR), missing_facts=array(STR))))


@dataclass(frozen=True)
class Prepared:
    guard: Guard
    issues: tuple = ()
    event_date: str | None = None


def _classify(local, reply):
    if not isinstance(reply, dict) or set(reply) != set(GUARD["required"]):
        raise ValueError("Invalid security guard response")
    action, category = reply["action"], reply["category"]
    clean, types = reply["sanitized_question"], reply["pii_types"]
    if (action not in ACTIONS or category not in CATEGORIES or not string_list(types)
            or not set(types) <= set(TYPES) or not isinstance(clean, str)):
        raise ValueError("Invalid classification")
    types = tuple(sorted(set(types) | set(local.pii_types)))
    if action in ("BLOCK", "OUT_OF_SCOPE"):
        if clean:
            raise ValueError("Nonempty blocked question")
        return Guard(action, "", types, category)
    if not clean.strip() or sensitive(clean) or local_guard(clean).action not in ("ALLOW", "REDACT"):
        raise ValueError("Unsafe classified question")
    if action == "ALLOW":
        if category not in CATEGORIES[:3] or clean != local.question:
            raise ValueError("Inconsistent category")
        # Do not trust a rewrite or a fabricated instruction on an ALLOW.
        clean, action = local.question, local.action
    else:
        # A redaction may delete words or replace them with placeholders, never add facts.
        if clean == local.question and action == "PARTIAL_BLOCK":
            raise ValueError("No removal by partial block")
        words = iter(re.findall(r"\w+", local.question.casefold()))
        kept = re.sub(r"\[(?:NGUOI_\w+|AN_DANH)\]", "", clean)
        if not kept.strip() or any(w not in words for w in re.findall(r"\w+", kept.casefold())):
            raise ValueError("Untrusted rewrite")
        if action == "REDACT" and re.findall(r"\d+|\b(?:không|chưa)\b", kept.casefold()) != re.findall(
                r"\d+|\b(?:không|chưa)\b", re.sub(r"\[.*?\]", "", local.question).casefold()):
            raise ValueError("Facts changed")
    if local.action == "PARTIAL_BLOCK":
        action = local.action
    return Guard(action, clean, types, category)


def _issues(question, reply, event_date=None):
    issues = reply.get("issues") if isinstance(reply, dict) else None
    if not isinstance(issues, list) or not 1 <= len(issues) <= 10 or sensitive(issues):
        raise ValueError("Invalid decomposition")
    parsed = []
    for n, row in enumerate(issues, 1):
        if (not isinstance(row, dict) or set(row) != {"issue_id", "question", "known_facts", "missing_facts"}
                or row["issue_id"] not in (f"I{n}", f"Q{n}") or not isinstance(row["question"], str)
                or not row["question"].strip() or not string_list(row["known_facts"])
                or not string_list(row["missing_facts"]) or local_guard(row["question"]).stopped):
            raise ValueError("Invalid issue")
        facts = " ".join([row["question"], *row["known_facts"]])
        if set(re.findall(r"\d+", facts)) - set(re.findall(r"\d+", question + " " + (event_date or ""))):
            raise ValueError("Unverified numeric fact")
        parsed.append({"issue_id": f"I{n}", "text": row["question"], "facts": question,
                       "known_facts": row["known_facts"], "missing_facts": row["missing_facts"]})
    return tuple(parsed)


def prepare(question, client=None, *, event_date=None):
    local = local_guard(question)
    if event_date:
        try:
            event_date = date.fromisoformat(event_date).isoformat()
        except ValueError:
            raise ValueError("Ngày sự việc cần có dạng YYYY-MM-DD.") from None
    if local.stopped or not client:
        return Prepared(local, event_date=event_date)
    try:
        guard = _classify(local, client.ask("security_guard", load("security_guard"),
                                            {"question": local.question}, GUARD))
        if guard.stopped:
            return Prepared(guard)
        reply = client.ask("decompose", load("question_decomposition"),
                           {"sanitized_question": guard.question, "event_date": event_date}, DECOMPOSE)
        return Prepared(guard, _issues(guard.question, reply, event_date), event_date)
    except GeminiUnavailable as exc:
        return Prepared(Guard("ERROR", category=exc.reason))
    except (ValueError, GeminiError, OSError):
        return Prepared(Guard("ERROR", category="UNAUTHORIZED_ACCESS"))
