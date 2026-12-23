"""Aggregate the matched pilot. Never treat unavailable answers as abstentions."""
from collections import Counter, defaultdict
from contextlib import closing
import csv
import math
from statistics import mean, median
from evaluation.answer_eval import answer_metrics, ratio
from . import CURRENT, ROOT, VARIANTS, SAMPLE, save, fingerprint, read
from .meter import Meter, UNITS
from .score import cases, available, suggestion


def identity(q,item):
    return fingerprint([q["question_id"],item["variant"],item["answer"]])[:20]


def latency(values):
    return {"n":len(values),"median_ms":median(values) if values else None,
            "p95_ms":sorted(values)[math.ceil(.95*len(values))-1] if values else None}


def quality(rows):
    result = answer_metrics(rows)
    done = [r for r in rows if r["reviewed"]]
    groups = [g for r in done for g in r["groups"]]
    result["required_coverage"] = ratio(groups.count("correct"),len(groups))
    result["wrong_groups"] = ratio(groups.count("wrong"),len(groups))
    result["correct_all"] = ratio(sum(r["all_correct"] for r in done),len(done))
    result["status_match"] = ratio(sum(r["expected"]==r["status"] for r in done),len(done))
    answered = [r for r in done if r["status"] in ("full","partial")]
    result["faithful_answers"] = ratio(sum(not r["unsupported"] for r in answered),len(answered))
    claims = [flag for r in answered for flag in r.get("supported_claims", [])]
    if any(type(flag) is not bool for flag in claims):
        raise ValueError("Invalid claim-level support")
    result["faithful_claims"] = ratio(sum(claims), len(claims))
    result["correct_refusal"] = ratio(sum(r["expected"]==r["status"]=="refuse" for r in done),
                                      sum(r["expected"]=="refuse" for r in done))
    return result


def serving_usage(item):
    """One standalone request, including shared preflight and retries but excluding grading."""
    traces = (item["shared"], item["generation"])
    calls = [c for trace in traces for c in trace["calls"]]
    counts = [c.get("usage", {}) for c in calls]
    if (any(t["state"] == "error" for trace in traces for t in trace["timing"])
            or any(type(c.get("promptTokenCount")) is not int or type(c.get("totalTokenCount")) is not int
                   or not 0 <= c["promptTokenCount"] <= c["totalTokenCount"] for c in counts)):
        return None
    inputs = sum(c["promptTokenCount"] for c in counts)
    total = sum(c["totalTokenCount"] for c in counts)
    return dict(input_tokens=inputs, output_tokens=total-inputs, total_tokens=total,
                estimated_usd=(inputs + 6*(total-inputs))/UNITS)


def efficiency(items):
    usage = [row for item in items if (row := serving_usage(item)) is not None]
    generation = [[t["ms"] for t in item["generation"]["timing"] if t["stage"] == "answer"]
                  for item in items]
    encoded = [i["shared"]["encode_ms"] for i in items if i["shared"].get("encode_ms") is not None]
    return {"metered": len(usage), "unknown_usage": len(items)-len(usage),
            "per_query": {key: mean(row[key] for row in usage) for key in usage[0]} if usage else {},
            "embedding_ms": latency(encoded), "draft_ms": latency([sum(x) for x in generation if x]),
            "end_to_end_ms": latency([i["elapsed_ms"] for i in items]) if len(encoded) == len(items) else None}


def budget(path):
    meter = Meter(path,1)
    result = meter.summary()
    with closing(meter.connect()) as db:
        calls = db.execute("SELECT stage,state,input,output,units,ms FROM calls").fetchall()
    stages = {}
    for stage in sorted(result["by_stage"]):
        rows = [r for r in calls if r[0]==stage]
        stages[stage] = {"requests":len(rows),"input":sum(r[2] for r in rows),"output":sum(r[3] for r in rows),
                         "usd_with_reservations":sum(r[4] for r in rows)/UNITS,
                         "request_latency":latency([r[5] for r in rows if r[1]=="ok"])}
    result["successful_usage_usd"] = sum(r[4] for r in calls if r[1]=="ok")/UNITS
    result["detail"] = stages
    return result


def run(reviews=None,out=ROOT,root=ROOT):
    decisions = reviews or {}
    rows = defaultdict(list)
    details, shared = [], {}
    preparations = defaultdict(set)
    for q,item in cases(root):
        v = item["variant"]
        ok = available(item)
        a = item["answer"]
        key = identity(q,item)
        human = decisions.get(key)
        expected = "full" if q["answerable"] else "refuse"
        label = decisions.get(q["question_id"],{}).get("expected",expected)
        ai = suggestion(q,item,root) if ok else None
        status = a["status"] if ok else "error"
        details.append(dict(question_id=q["question_id"],variant=v,status=status,expected=label,
                            privacy=a["privacy"],claims=len(a["claims"]),context_groups=len(item["hits"]),
                            required_groups=len(q["evidence_groups"]),attempts=len(a["attempts"]),
                            elapsed_ms=item["elapsed_ms"],retrieval_ms=item["retrieval_ms"],
                            human=bool(human),suggestion=bool(ai),**(serving_usage(item) or {})))
        preparations[q["question_id"]].add(item["preparation"])
        shared[q["question_id"],item["preparation"]] = item["shared"]
        rows[v].append((item,details[-1],ai,human))
    groups = {}
    for v in VARIANTS:
        batch = rows[v]
        valid = [r for r in batch if r[1]["status"]!="error"]
        def scored(pos):
            return [dict(r[pos] or {},reviewed=bool(r[pos]),status=r[1]["status"],
                         expected=(r[pos] or {}).get("expected",r[1]["expected"])) for r in valid]
        calls = [call for r in valid for call in r[0]["generation"]["calls"]]
        groups[v] = {"planned":len(SAMPLE),"observed":len(batch),"available":len(valid),
                     "statuses":dict(Counter(r[1]["status"] for r in batch)),
                     "guard_or_transport_errors":len(batch)-len(valid),
                     "latency_with_shared":latency([r[1]["elapsed_ms"] for r in valid]),
                     "retrieval":latency([r[1]["retrieval_ms"] for r in valid]),
                     "efficiency":efficiency([r[0] for r in valid]),
                     "generation_input":sum(c["input_tokens"] for c in calls),
                     "generation_output":sum(c["usage"].get("totalTokenCount",0)-c["usage"].get("promptTokenCount",0)
                                             for c in calls),
                     "extra_drafts":sum(max(0,r[1]["attempts"]-1) for r in valid),
                     "ai_provisional":quality(scored(2)),"human":quality(scored(3))}
    common = set.intersection(*[{r[1]["question_id"] for r in rows[v] if r[1]["status"]!="error"}
                                for v in VARIANTS])
    changed = {k for k,digests in preparations.items() if len(digests)>1}
    ledger = (ROOT if root == CURRENT else root) / "budget.sqlite"
    usage = budget(ledger) if ledger.is_file() else None
    if root == CURRENT and usage:
        manifest = read(root/"pilot/manifest.json")
        usage["since_start_usd"] = usage["estimated_usd_with_reservations"] - manifest["ledger_start"]
    data = {"variants":groups, "complete_questions":sorted(common),
            "answer_cohort":"imported_original" if (root/"pilot/import.json").exists() else "current",
            "methods":{"A":"P1", "B":"P2"},
            "usage_scope":"shared_ledger" if root == CURRENT else (
                "historical_full_ledger" if (root/"pilot/import.json").exists() else "current_ledger"),
            "paired_questions":sorted(common-changed),"preparation_mismatch":sorted(changed),
            "shared_preprocessing":latency([s["pre_ms"] for s in shared.values()]),
            "usage":usage}
    save(out/"results.json",data)
    if details:
        with (out/"pilot.csv").open("w",encoding="utf8",newline="") as stream:
            writer = csv.DictWriter(stream,fieldnames=list(dict.fromkeys(k for d in details for k in d)))
            writer.writeheader()
            writer.writerows(details)
    print({v:r["statuses"] for v,r in groups.items()})
    return data


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true")
    root = CURRENT if parser.parse_args().current else ROOT
    run(root=root, out=root)
