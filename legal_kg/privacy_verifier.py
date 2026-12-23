"""Release a rendered answer only after local and external privacy checks."""
from .answer_formatter import citation_address, render, stopped
from .privacy_filter import sensitive
from .prompt_loader import STR, array, enum, load, obj, string_list

CODES = ("PII", "SECRET", "ACCOUNT", "SESSION", "INTERNAL", "OTHER")
PRIVACY = obj(action=enum("PASS", "REDACT", "BLOCK"), reason_codes=array(enum(*CODES)),
              affected_fields=array(STR))


def publish(answer, evidence, client, partial_block=False):
    # Only optional document titles may be stripped. Altering a claim, condition,
    # reference address or legal question would require a new legal verification.
    ids = {k for c in answer["claims"] for k in c["evidence_ids"]}
    titles = {"title_" + key: key for key in ids}
    fields = sorted(titles) + [c["claim_id"] for c in answer["claims"]] + ["missing_info"]
    hidden = set()
    for attempt in range(2):
        text = render(answer, evidence, partial_block=partial_block, hide_titles=hidden)
        if sensitive(text):
            return stopped("ERROR")
        payload = {"rendered_answer": text, "field_ids": fields,
                   "public_source_fields": ["document", "location", "evidence_id"]}
        verdict = client.ask("privacy", load("privacy_verifier"), payload, PRIVACY)
        if not isinstance(verdict, dict) or set(verdict) != set(PRIVACY["required"]):
            break
        codes, affected = verdict["reason_codes"], verdict["affected_fields"]
        if not string_list(codes) or not set(codes) <= set(CODES) or not string_list(affected):
            break
        if verdict["action"] == "PASS" and not codes and not affected and not sensitive(text):
            sources = [{"id": k, "document": "" if k in hidden else evidence[k]["document"],
                        "address": citation_address(evidence[k], answer["claims"]),
                        "version_id": evidence[k]["version_id"]}
                       for k in sorted(ids)]
            return {**answer, "text": text, "sources": sources, "privacy": "REDACT" if hidden else "PASS"}
        if (verdict["action"] != "REDACT" or attempt or not affected or not codes
                or not set(affected) <= set(titles)):
            break
        hidden = {titles[k] for k in affected}
    return stopped("ERROR")
