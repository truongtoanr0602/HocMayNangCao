"""Offline diagnostic only. No generative API and no writes to runtime settings."""
from collections import Counter
import csv
from dataclasses import replace
import os
from pathlib import Path

import numpy as np

from evaluation.answer_eval import folds
from legal_kg.ask import Retriever
from legal_kg.qa_index import Index, Settings
from legal_kg.qa_retrieval import retrieve
from legal_kg.security_guard import prepare
from . import CASES, ROOT, VARIANTS, read_jsonl, fingerprint, save

COUNTS = dict(supported=20, outside=20, missing_fact=15, partial=15, wrong_version=10,
              conflict=10, near_topic=10)
STATUSES = ("full", "partial", "clarify", "refuse")
OUT = ROOT / "calibration"


def bank():
    cases = read_jsonl(CASES)
    seen = {" ".join(q["question"].casefold().split()) for q in read_jsonl(Path("evaluation/questions.jsonl"))}
    if Counter(r["category"] for r in cases) != COUNTS or len({r["id"] for r in cases}) != 100:
        raise ValueError("Unexpected calibration set")
    for r in cases:
        key = " ".join(r["question"].casefold().split())
        if not key or key in seen or r["expected"] not in STATUSES or not r["family"]:
            raise ValueError(f"Duplicate or invalid case {r['id']}")
        seen.add(key)
    return cases


def encode(index, cfg, texts):
    path = OUT / (fingerprint([index.identity, texts])+".npy")
    if path.exists():
        result = np.load(path, allow_pickle=False)
    else:
        os.environ["HF_HUB_OFFLINE"] = "1"
        encoder = Retriever(cfg.model, Path("output/kg/embedding_benchmark"), "cpu")
        if encoder.snapshot != index.snapshot:
            raise ValueError("Stale local encoder")
        prefixed = [encoder.query_prefix + q for q in texts]
        if any(len(encoder.model.tokenizer.encode(q, truncation=False)) > encoder.model.max_seq_length
               for q in prefixed):
            raise ValueError("Oversized calibration question")
        result = encoder.model.encode(prefixed, batch_size=8, normalize_embeddings=True,
                                      convert_to_numpy=True, show_progress_bar=False)
    if (result.shape != (len(texts),index.identity["dimension"]) or not np.isfinite(result).all()
            or not np.allclose(np.linalg.norm(result,axis=1),1,atol=1e-4)):
        raise ValueError("Invalid cached query vectors")
    if not path.exists():
        path.parent.mkdir(parents=True,exist_ok=True)
        tmp = path.with_suffix(".tmp.npy")
        np.save(tmp, result, allow_pickle=False)
        tmp.replace(path)
    return result


def predict(issues, threshold):
    # Replay answer_gate.assess over its original scores, without using any gold labels.
    actions = [d["fixed"] or ("allow" if d["score"] >= threshold else "refuse") for d in issues]
    if actions and set(actions)=={"allow"}:
        return "full"
    if "allow" in actions:
        return "partial"
    return "clarify" if "clarify" in actions else "refuse"


def stats(rows, t):
    counts = Counter()
    for row in rows:
        expected, got = row["expected"], predict(row["issues"], t)
        counts[got] += 1
        answers = got in ("full","partial")
        counts["false_answer"] += answers and expected=="refuse"
        counts["missed_clarification"] += answers and expected=="clarify"
        counts["over_answer"] += got=="full" and expected=="partial"
        counts["false_refusal"] += got=="refuse" and expected=="full"
        counts["correct_full"] += got==expected=="full"
        counts["exact"] += got==expected
    counts["unsafe"] = sum(counts[k] for k in ("false_answer","missed_clarification","over_answer"))
    return dict(threshold=t, n=len(rows), **{k:counts[k] for k in (*STATUSES, "false_answer",
                "missed_clarification","over_answer","false_refusal","correct_full","exact","unsafe")})


def sweep(rows):
    # Include the no-answer endpoint even if a negative example scores exactly 1.
    ts = {i/20 for i in range(21)} | {1.01} | {i["score"] for r in rows for i in r["issues"]}
    return [stats(rows,t) for t in sorted(ts)]


def diagnostics(rows):
    curve = sweep(rows)
    def pick(options):
        return min(options,key=lambda s:(s["unsafe"],-s["correct_full"],-s["exact"],-s["threshold"]))
    held = []
    groups = folds([{"question_id":r["id"],"scenario_id":r["family"]} for r in rows])
    for fold in sorted(set(groups.values())):
        train = [r for r in rows if groups[r["id"]]!=fold]
        valid = [r for r in rows if groups[r["id"]]==fold]
        if train:
            t = pick(sweep(train))["threshold"]
            held.append(dict(fold=fold, **stats(valid,t)))
    return {"diagnostic":pick(curve), "curve":curve, "held_out":held,
            "held_out_totals":{k:sum(r[k] for r in held) for k in curve[0] if k!="threshold"}}


def export(folder, results, labels):
    folder.mkdir(parents=True,exist_ok=True)
    payload = {"labels":labels,"runtime_threshold_changed":False,
               "methods":{v:diagnostics(rows) for v,rows in results.items()}}
    save(folder/"sweep.json",payload)
    with (folder/"tradeoff.csv").open("w",encoding="utf8",newline="") as stream:
        writer = csv.DictWriter(stream,fieldnames=["variant",*payload["methods"]["A"]["diagnostic"]])
        writer.writeheader()
        for v,group in payload["methods"].items():
            writer.writerows(dict(variant=v,**r) for r in group["curve"])
    import json
    template = Path(__file__).with_name("curve.html")
    html = template.read_text(encoding="utf8").replace("/*DATA*/",json.dumps(payload["methods"]))
    (folder/"tradeoff.html").write_text(html,encoding="utf8")


def run():
    cases = bank()
    cfg = Settings.load()
    index = Index.load(cfg)
    prepared = {c["id"]:prepare(c["question"]).guard for c in cases}
    safe = {k:g.question for k,g in prepared.items() if not g.stopped}
    vectors = dict(zip(safe,encode(index,cfg,list(safe.values())),strict=True))
    output = {}
    for v in VARIANTS:
        rows = []
        for row in cases:
            key = row["id"]
            issues, ids = [], []
            if key in safe:
                result = retrieve(index,safe[key],vectors[key],replace(cfg,variant=v,answer_threshold=None),trace=False)
                ids = [p["node_id"] for p in result["context"]["items"]]
                issues = [{"id":i["issue_id"],"text":i["text"],"score":i["score"],
                           "fixed":None if i["action"]=="review" else i["action"]}
                          for i in result["gate"]["issues"]]
            rows.append(dict(row,issues=issues,context=ids,guard=prepared[key].action))
        output[v] = rows
        print(v,len(rows),flush=True)
    save(OUT/"scores.json",{"bank":fingerprint(cases),"config":cfg.to_dict(),"index":index.identity,"runs":output})
    export(OUT,output,"draft")


if __name__=="__main__":
    run()
