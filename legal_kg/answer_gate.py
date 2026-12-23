"""Issue-level answer decisions, separate from ranking and evaluated on packed text."""
from __future__ import annotations

from .support_scorer import support_sets


def assess(issues, sources, *, threshold, max_pairs=5, scorer=support_sets):
    details = []
    for issue in issues:
        options = scorer(issue, sources, max_pairs)
        best = options[0] if options else None
        score = best["score"] if best else 0.
        if issue.get("needs_info"):
            action = "clarify"
        elif issue.get("conflict") or not best:
            action = "refuse"
        elif threshold is None:
            action = "review"
        else:
            action = "allow" if score >= threshold else "refuse"
        details.append({**issue, "score": score, "action": action, "best": best, "options": len(options)})
    actions = {d["action"] for d in details}
    if not details:
        raise ValueError("At least one issue is required")
    if actions == {"allow"}:
        status = "full"
    elif "allow" in actions:
        status = "partial"
    elif "clarify" in actions:
        status = "clarify"
    elif "review" in actions:
        status = "review"
    else:
        status = "refuse"
    return {"status": status, "issues": details, "threshold": threshold,
            "score": min(d["score"] for d in details), "scorer": scorer.__name__,
            "experimental": scorer is support_sets}
