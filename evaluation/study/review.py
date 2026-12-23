"""Generate a self-contained blind review desk and validate signed-off subsets offline."""
import argparse
import json
from pathlib import Path

from evaluation.qa_audit import adjudicate
from legal_kg.qa_index import Index, Settings
from . import ROOT, CURRENT, BASE, VARIANTS, dev, read, read_jsonl, fingerprint, save
from . import calibrate, graph, report, score

DIFFICULTY = ("easy","medium","hard")
STATUSES = calibrate.STATUSES
KINDS = ("labels","calibration","graph","answers")


def labels(q, index, candidates):
    if (q["snapshot_id"],q["graph_hash"])!=index.snapshot:
        raise ValueError("Question version mismatch")
    issues, extras = [], set(candidates)
    for i,g in enumerate(q["evidence_groups"],1):
        primary = g["primary_node_id"]
        extras.update(g["acceptable_node_ids"])
        quotes = {p["node_id"]:p["evidence_quote"] for p in g.get("pooled_additions",[])}
        options = []
        for n in dict.fromkeys([primary,*g["acceptable_node_ids"]]):
            text = index.v1[n]["body_text"]
            quote = g["evidence_quote"] if n==primary else quotes.get(n,g["evidence_quote"])
            start = g["body_start"] if n==primary else text.find(quote)
            if start<0 or not quote or text[start:start+len(quote)]!=quote:
                if n==primary:
                    raise ValueError("Gold quote not found")
                continue
            options.append([dict(node_id=n,version_id=index.snapshot[0],start=start,end=start+len(quote),quote=quote)])
        issues.append({"issue_id":f"I{i}","alternatives":options})
    level = "hard" if len(issues)>1 or not issues else "easy" if q["type"]=="direct" else "medium"
    key = q["question_id"]
    return {"id":key, "question":q["question"],"split":q["split"],"version":index.snapshot[0],
            "category":"priority" if candidates else "other","rubric":q["answer_rubric"],
            "expected":"full" if q["answerable"] else "refuse","difficulty":level,"issues":issues,
            "candidates":sorted(extras,key=lambda n:fingerprint([key,n])),"review_status":"draft"}


def tasks(index, root=ROOT):
    if root == CURRENT:
        return answer_tasks(index, root, [], [])
    questions = dev()
    blind = {r["question_id"]:r["candidates"] for r in read_jsonl(BASE/"blind_review.template.jsonl")}
    original = read_jsonl(Path("evaluation/questions.jsonl"))
    if len(original)!=197 or [q for q in original if q["split"]=="dev"]!=questions:
        raise ValueError("Unexpected combined question file")
    dataset = [labels(q,index,blind.get(q["question_id"],[])) for q in original]
    save(ROOT/"labels.draft.json",dataset)
    ready = [r for r in dataset if r["split"]=="dev"]
    ready.sort(key=lambda r:(r["category"]!="priority",r["id"]))
    edges = read(ROOT/"graph/queue.json")
    summary = read(ROOT/"graph/preview/summary.json")
    if summary["base"]!=index.snapshot[1] or summary["queue_hash"]!=fingerprint(edges):
        raise ValueError("Stale graph preview")
    return answer_tasks(index, root, ready, edges)


def answer_tasks(index, root, ready, edges):
    answers = []
    for q,item in score.cases(root):
        if not score.available(item):
            continue
        a = item["answer"]
        answers.append({"id":report.identity(q,item),"category":a["status"],
                        "question":q["question"],"rubric":q["answer_rubric"],
                        "expected":"full" if q["answerable"] else "refuse",
                        "gold":[g["evidence_quote"] for g in q["evidence_groups"]],
                        "claims":a["claims"],"text":a["text"],"sources":item["sources"],
                        "suggestion":score.suggestion(q,item,root)})
        if root == CURRENT:
            answers[-1]["rate_support"] = True
    answers.sort(key=lambda r:r["id"])
    batches = dict(labels=ready,graph=edges,calibration=[] if root == CURRENT else calibrate.bank(),answers=answers)
    for name,items in batches.items():
        for row in items:
            row["kind_task"] = name
            row["revision"] = fingerprint([row,index.snapshot])
    return batches


def check_label(task,d,index):
    rubric = d.get("rubric")
    if d.get("difficulty") not in DIFFICULTY or not isinstance(rubric,str) or not rubric.strip():
        raise ValueError("Missing difficulty or rubric")
    issues = d.get("issues")
    if not isinstance(issues,list) or bool(issues)!=(d["expected"] in ("full","partial")):
        raise ValueError("Evidence requirements do not match status")
    for i,issue in enumerate(issues,1):
        if (issue["issue_id"]!=f"I{i}" or not isinstance(issue["alternatives"],list)
                or not issue["alternatives"]):
            raise ValueError("Invalid issue")
        for bundle in issue["alternatives"]:
            if not isinstance(bundle,list) or not bundle:
                raise ValueError("Empty evidence bundle")
            for ref in bundle:
                text = index.v1[ref["node_id"]]["body_text"]
                a,b = ref["start"],ref["end"]
                if (ref["version_id"]!=task["version"] or type(a)!=int or type(b)!=int
                        or not 0<=a<b<=len(text) or text[a:b]!=ref["quote"] or not ref["quote"].strip()):
                    raise ValueError("Evidence text or snapshot mismatch")


def check_answer(task,d):
    n = len(task["claims"])
    m = sum(len(c["evidence_ids"]) for c in task["claims"])
    if any(type(d.get(k))!=bool for k in ("all_correct","unsupported")):
        raise ValueError("Missing verdict")
    if task.get("rate_support"):
        flags = d.get("supported_claims")
        if (not isinstance(flags, list) or len(flags) != n or any(type(x) is not bool for x in flags)
                or d["unsupported"] != (not all(flags))):
            raise ValueError("Inconsistent claim-level support")
    for k,size in (("groups",len(task["gold"])),("claims_with_complete_sources",n),("citation_pairs",m)):
        if (not isinstance(d.get(k),list) or len(d[k])!=size
                or any((v not in ("correct","missing","wrong") if k=="groups" else type(v)!=bool) for v in d[k])):
            raise ValueError("Missing or invalid assessment")
    if d["all_correct"] and (d["unsupported"] or "wrong" in d["groups"]):
        raise ValueError("Contradictory verdict")


def validate(batches, incoming,index):
    tasks_by_id = {t["id"]:t for batch in batches.values() for t in batch}
    if incoming.get("format")!="legalqa-review-v1" or not incoming.get("decisions"):
        raise ValueError("Missing decisions")
    approved = {k:{} for k in KINDS}
    for d in incoming["decisions"]:
        key = d["id"]
        task = tasks_by_id.get(key)
        if not task or d.get("revision")!=task["revision"] or d.get("confirmed") is not True:
            raise ValueError("Stale or unconfirmed task")
        name = task["kind_task"]
        if key in approved[name] or not isinstance(d.get("reviewer"),str) or not d["reviewer"].strip():
            raise ValueError("Duplicate or anonymous decision")
        if name!="graph" and d.get("expected") not in STATUSES:
            raise ValueError("Invalid expected status")
        if name=="labels":
            check_label(task,d,index)
        elif name=="answers":
            check_answer(task,d)
        elif name=="graph":
            actions = {"point":{"keep","isolate"},"edge":{"keep","add","replace","drop"},
                       "reference":{"keep","add"}}[task["kind"]]
            if d.get("action") not in actions or not (d.get("reason") or "").strip():
                raise ValueError("Missing reason or unsupported operation")
            if task["category"]=="OUT_OF_CORPUS" and d["action"]!="keep":
                raise ValueError("Outside fixed corpus")
        approved[name][key] = d
    return approved


def apply(index,batches,incoming,root=ROOT):
    approved = validate(batches,incoming,index)
    folder = root/"reviews"/fingerprint(approved)[:16]
    if approved["graph"]:
        graph.run(approved["graph"])
    labels_done = approved["labels"]
    if labels_done:
        reviewed = []
        for t in batches["labels"]:
            d = labels_done.get(t["id"])
            if d and d["issues"]:
                reviewed.append({"question_id":t["id"],"question":t["question"],"snapshot_id":t["version"],
                                 "issues":d["issues"],"reviewers":[d["reviewer"]],"status":"approved"})
        baseline = read(BASE/"report.json")
        if baseline["question_set_hash"]!=fingerprint(dev()) or baseline["signature"]["index"]!=index.identity:
            raise ValueError("Archived DEV results do not match index")
        if reviewed:
            save(folder/"adjudicated.json",adjudicate(dev(),reviewed,index,baseline,BASE))
        dataset = read(ROOT/"labels.draft.json")
        for row in dataset:
            if d:=labels_done.get(row["id"]):
                row.update({k:d[k] for k in ("expected","difficulty","issues","rubric","reviewer")})
                row["review_status"]="approved"
        save(folder/"labels.json",dataset)
    confirmed = approved["calibration"]
    if confirmed:
        cache = read(calibrate.OUT/"scores.json")
        if cache["bank"]!=fingerprint(calibrate.bank()) or cache["index"]!=index.identity:
            raise ValueError("Stale calibration run")
        subset = {v:[dict(r,expected=confirmed[r["id"]]["expected"]) for r in cache["runs"][v]
                     if r["id"] in confirmed] for v in VARIANTS}
        calibrate.export(folder/"calibration",subset,"reviewed_subset")
    report.run({**labels_done,**approved["answers"]},folder,root)
    save(folder/"decisions.json",incoming)
    print(folder,{k:len(v) for k,v in approved.items()})


def build(index,batches,root=ROOT):
    template = Path(__file__).with_name("review.html").read_text(encoding="utf8")
    data = {"batches":batches,"imported":(root/"pilot/import.json").exists(),
            "corpus":{} if root == CURRENT else {k:v["body_text"] for k,v in index.v1.items()},
            "version":index.snapshot[0] + ("-current" if root == CURRENT else "")}
    payload = json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<",r"\u003c").replace(">",r"\u003e")
    (root/"review.html").write_text(template.replace("/*DATA*/",payload),encoding="utf8")
    print(root/"review.html",{k:len(v) for k,v in batches.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--import-file",type=Path)
    parser.add_argument("--current", action="store_true")
    args = parser.parse_args()
    root = CURRENT if args.current else ROOT
    index = Index.load(Settings.load())
    batches = tasks(index, root)
    if args.import_file:
        apply(index,batches,read(args.import_file),root)
    else:
        build(index,batches,root)


if __name__=="__main__":
    main()
