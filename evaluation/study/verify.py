"""Check local artifacts and independently reconstruct all pilot citations. No API calls."""
from collections import Counter
from pathlib import Path

from legal_kg.citation_check import quote_sources
from legal_kg.context_builder import source
from legal_kg.models import GraphPayload
from legal_kg.qa_index import Index, Settings
from legal_kg.privacy_filter import sensitive
from . import ROOT, VARIANTS, SAMPLE, read, save, dev, fingerprint
from .calibrate import bank
from .pilot import dry_directory, experiment_manifest
from .score import cases, available, suggestion
from .report import run


def check_sources(item, index):
    evidence = {}
    version = item.get("context_version") or ("node-text-v2" if item["variant"]=="B" else "node-text-v1")
    table = index.v2 if version=="node-text-v2" else index.v1
    citations = {s["id"]:s for s in item["answer"]["sources"]}
    for ref in item["sources"]:
        key = ref["id"]
        position = int(key[1:])-1
        if key!=f"E{position+1:02d}" or not 0<=position<len(item["nodes"]):
            raise ValueError("Unknown evidence ID")
        original = source(table[item["nodes"][position]])
        if (any(original[k]!=ref[k] for k in ("document","address","lead"))
                or original["version_id"]!=citations[key]["version_id"]
                or not original["body"].startswith(ref["body"])
                or (original["body"]!=ref["body"] and key not in item.get("signature_footers_removed",[]))):
            raise ValueError("Stored evidence differs from indexed passage")
        evidence[key] = original
    if set(evidence)!=set(citations):
        raise ValueError("Missing source")
    count = 0
    for c in item["answer"]["claims"]:
        mapping = quote_sources(c["evidence_ids"],c["quotes"],evidence)
        if not mapping or mapping!=c["quote_evidence_ids"]:
            raise ValueError("Quote does not match original source")
        count += len(mapping)
    return count


def verify():
    index = Index.load(Settings.load())
    preview = ROOT/"graph/preview"
    graph = GraphPayload.from_dict(read(preview/"graph.json"))
    graph.validate()
    info = read(preview/"summary.json")
    if (graph.graph_hash!=info["candidate"] or info["base"]!=index.snapshot[1]
            or graph.source_hash!=index.snapshot[0] or info["queue_hash"]!=fingerprint(read(ROOT/"graph/queue.json"))):
        raise ValueError("Graph snapshot mismatch")
    nodes = {n.id:n for n in graph.nodes}
    for row in read(preview/"source_rows.json"):
        properties = nodes[row["chunk_id"]].properties
        if any(row[k]!=properties[k] for k in ("text","clause_ids","point_ids")):
            raise ValueError("Chunk content or ownership metadata differs")
    calibration = read(ROOT/"calibration/scores.json")
    corpus = bank()
    for v in VARIANTS:
        if [{k:r[k] for k in corpus[0]} for r in calibration["runs"][v]]!=corpus:
            raise ValueError("Stale calibration inputs")
    if calibration["index"]!=index.identity or calibration["bank"]!=fingerprint(corpus):
        raise ValueError("Calibration artifacts mismatch")
    draft = read(ROOT/"labels.draft.json")
    if Counter(r["split"] for r in draft)!={"dev":99,"test":98}:
        raise ValueError("Labels missing")
    summary = {"candidate_edges":len(graph.edges),"drafts":len(draft),"calibration":len(corpus)*len(VARIANTS)}
    expected = experiment_manifest(index, Settings.load(), dev())
    folder = dry_directory(expected)
    if fingerprint(read(folder/"manifest.json")) != fingerprint(expected):
        raise ValueError("Dry run manifest mismatch")
    dry = [read(folder/v/(key+".json")) for v in VARIANTS for key in SAMPLE]
    if any(item["answer"] is not None or not item.get("nodes") or item.get("context_version")!="node-text-v1"
           for item in dry):
        raise ValueError("Unexpected dry run")
    summary["offline_experiment"] = folder.name
    summary["offline_pilot"] = len(dry)
    if read(ROOT/"security.json")["failed"]:
        raise ValueError("Failed security probes")
    imported = ROOT/"pilot/import.json"
    path = imported if imported.exists() else ROOT/"pilot/manifest.json"
    if path.exists():
        manifest = read(path)
        if manifest["variants"] != list(VARIANTS):
            raise ValueError("Unexpected methods")
        if path == imported:
            for v in VARIANTS:
                for key in SAMPLE:
                    item = read(ROOT/"pilot"/v/(key+".json"))
                    if fingerprint(item) != manifest["records"][v][key]:
                        raise ValueError("Imported answer was modified")
        if (manifest["index"]!=index.identity or manifest["dev"]!=fingerprint(dev())
                or manifest["config"]!=Settings.load().to_dict() or manifest["sample"]!=list(SAMPLE)):
            raise ValueError("Unexpected pilot configuration")
        quotes, claims, suggestions = 0,0,0
        errors = Counter()
        for q,item in cases():
            if sensitive(item):
                raise ValueError("Pilot metadata or text should not be published")
            if available(item):
                quotes += check_sources(item,index)
                claims += len(item["answer"]["claims"])
                suggestions += int(bool(suggestion(q,item)))
                for attempt in item["answer"]["attempts"]:
                    errors.update(e.split(":")[0] for e in attempt["errors"])
        results = run()
        usage = results["usage"]
        if not usage or usage["estimated_usd_with_reservations"]>1:
            raise ValueError("Missing ledger or exceeded cap")
        summary.update(questions_with_matched_preparation=len(results["paired_questions"]),
                       verified_quotes=quotes,claims=claims,ai_assessments=suggestions,
                       draft_errors=dict(errors))
    summary["study_source"] = fingerprint({p.name:p.read_text(encoding="utf8")
        for p in Path(__file__).parent.iterdir() if p.suffix in {".py",".html",".jsonl"}})
    save(ROOT/"verified.json",summary)
    print(summary)


if __name__=="__main__":
    verify()
