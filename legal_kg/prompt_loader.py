"""Versioned, package-local instructions. Only the data object contains user input."""
from datetime import date
from functools import lru_cache
import json
from pathlib import Path

DIRECTORY = Path(__file__).with_name("prompts")
NAMES = ("security_guard", "question_decomposition", "answer_gate", "legal_qa_system",
         "legal_qa_user", "legal_qa_verifier", "privacy_verifier")


@lru_cache(maxsize=len(NAMES))
def load(name):
    if name not in NAMES:
        raise ValueError("Unknown LegalQA prompt")
    return (DIRECTORY / (name + ".txt")).read_text(encoding="utf-8").strip()


def user_input(question, issues, items, event_date=None):
    payload = json.loads(load("legal_qa_user"))
    payload.update(sanitized_question=question, current_date=date.today().isoformat(), event_date=event_date,
                   issues=[{"issue_id": i["issue_id"], "question": i["text"],
                            "known_facts": i.get("known_facts", []), "missing_facts": i.get("missing_facts", [])}
                           for i in issues],
                   legal_evidence=[{"evidence_id": s["id"], "document": s["document"], "location": s["address"],
                                    "version_id": s["version_id"], "effective_from": None, "effective_to": None,
                                    "content": "\n".join(p for p in (s["lead"], s["body"]) if p)}
                                   for s in items])
    return payload


STR = {"type": "string"}
BOOL = {"type": "boolean"}


def array(item):
    return {"type": "array", "items": item}


def enum(*items):
    return {"type": "string", "enum": list(items)}


def obj(**fields):
    return {"type": "object", "properties": fields, "required": list(fields)}


def string_list(value):
    return isinstance(value, list) and all(isinstance(v, str) and v.strip() for v in value)
