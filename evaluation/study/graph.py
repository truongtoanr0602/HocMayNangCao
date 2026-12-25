"""Versioned graph proposals and DEV-only measurements on an unchanged text index."""
from collections import Counter, defaultdict
from dataclasses import replace
from copy import copy
import json
from pathlib import Path
import re
from urllib.parse import quote

from evaluation.qa_audit import graph_review
from evaluation.qa_eval import measure
from legal_kg.embedding_text import prepare_records
from legal_kg.onto_reasoner import OntologyNeighbourhood
from legal_kg.models import Edge, SEMANTIC_EDGES, fingerprint
from legal_kg.qa_index import Index, Settings
from legal_kg.retrieval_eval import read_jsonl
from . import ROOT, dev, read, save

SOURCE = Path("output/preprocessed")
NUMBER = re.compile(r"\b\d+/\d{4}/[\wĐđ-]+", re.I)
POINTS = re.compile(r"điểm\s+([a-zđ])\s*,\s*điểm\s+([a-zđ])\s+khoản\s+(\d+)\s+Điều\s+(\d+|này)\b", re.I)


def classify(message, numbers):
    # A paragraph mentioning several instruments cannot be classified from its first number.
    m = NUMBER.search(message)
    if m and m.end() == len(message) and m[0].casefold() not in numbers:
        return "OUT_OF_CORPUS"
    if message.startswith("doc-"):
        return "UNRESOLVED_ADDRESS"
    if message.startswith("Luật Bảo hiểm xã hội"):
        return "VERSION_UNCERTAIN"
    return "AMBIGUOUS_CONTEXT"


def list_targets(flag, ids):
    """Only use an existing, unique last point as anchor for an explicit two-point list."""
    target = flag["target"]
    for a,b,clause,article in POINTS.findall(flag["quote"]):
        suffix = "/clause-" + clause + "/point-" + quote(b.lower(), safe="")
        if not target.endswith(suffix):
            continue
        parent = target[:-len(suffix)]
        if article == "này":
            if not flag["source"].startswith(parent + "/"):
                continue
        elif not parent.endswith("/article-" + article):
            continue
        other = target.rsplit("-",1)[0] + "-" + quote(a.lower(),safe="")
        if other in ids and other not in (flag["source"],target):
            yield other


def inputs():
    rows = read_jsonl(SOURCE/"legal_chunks.jsonl")
    blocks = {p.name.split(".")[0]: {b["block_number"]:b["text"] for b in read(p)["clean_blocks"]}
              for p in (SOURCE/"intermediate").glob("*.blocks.json")}
    return rows, blocks


def queue(index, rows):
    graph = index.graph
    graph.validate()
    audit = graph_review(index, rows)
    chunks = {r["chunk_id"]:r for r in rows}
    owner = {e.target:e.source for e in graph.edges if e.type=="HAS_CHUNK"}
    numbers = {n.properties["document_number"].casefold() for n in graph.nodes if n.label=="LegalDocument"}
    ids = set(index.ids)
    records = []
    for warning in audit["unresolved"]:
        prefix, detail = warning.split(": ",1)
        cid = prefix.split()[-1]
        records.append({"kind":"reference","category":classify(detail,numbers),"source":owner[cid],
                        "quote":detail,"chunk_id":cid,"warning":warning,"proposal":"review"})
    for flag in audit["flagged_evidence"]:
        matches = sorted(set(list_targets(flag,ids)))
        records.append({**flag,"kind":"edge","category":",".join(flag["flags"]),
                        "proposal":"add" if len(matches)==1 else "review",
                        "suggested_target":matches[0] if len(matches)==1 else ""})
    for point in audit["point_collisions"]:
        n = point["node_id"]
        linked = sorted([cid for cid,parent in owner.items() if parent==n],key=lambda k:chunks[k]["chunk_index"])
        # Repeated point letters in quoted amendments are not proof of the same legal unit.
        ambiguous = [cid for cid in linked if index.v1[n]["body_text"] not in chunks[cid]["text"]]
        if not ambiguous or len(ambiguous)==len(linked):
            raise ValueError("No unique source-backed point body")
        records.append({"kind":"point","source":n,"category":"REPEATED_POINT",
                        "chunk_id":linked[0],"linked":linked,"ambiguous":ambiguous,
                        "suggested_target":n.rsplit("/point-",1)[0],"proposal":"isolate"})
    graph_id = graph.graph_hash
    for row in records:
        row["id"] = fingerprint([graph_id,row])[:20]
        row["context"] = [dict(chunk_id=cid, text=chunks[cid]["text"],spans=chunks[cid]["source_spans"])
                          for cid in row.get("linked",[row["chunk_id"]])]
    if len(records)!=len({r["id"] for r in records}):
        raise ValueError("Duplicate graph review")
    return records


def revise(graph, rows, queue, decisions=None):
    """With no decisions create a sandbox preview. An empty reviewed set means no changes."""
    nodes = {n.id:n for n in graph.nodes}
    chunks = {r["chunk_id"]:r for r in rows}
    structure, evidence = {}, defaultdict(dict)
    log, resolved = [], set()
    for e in graph.edges:
        if e.type in SEMANTIC_EDGES:
            for ev in json.loads(e.properties["evidence_json"]):
                evidence[(e.source,e.target,e.type)][fingerprint(ev)] = ev
        else:
            structure[(e.source,e.target,e.type)] = e
    move = {}
    for entry in queue:
        if decisions is not None and entry["id"] not in decisions:
            continue
        d = decisions[entry["id"]] if decisions is not None else {}
        op = d["action"] if decisions is not None else entry["proposal"]
        if op in ("review","keep"):
            continue
        if decisions is not None and (not d.get("reviewer") or not d.get("reason")):
            raise ValueError("Reviewer and reason required")
        src, cid = entry["source"], entry["chunk_id"]
        target = d.get("target") or entry.get("suggested_target")
        if op == "isolate" and entry["kind"]=="point":
            if target != entry["suggested_target"] or nodes[target].label!="Clause":
                raise ValueError("Wrong parent for disputed source")
            for k in entry["ambiguous"]:
                del structure[(src,k,"HAS_CHUNK")]
                structure[(target,k,"HAS_CHUNK")] = Edge(target,k,"HAS_CHUNK")
                path = chunks[k]["structure_path"]
                last = next(i for i,p in enumerate(path) if p["type"]=="clause")
                chunks[k] = {**chunks[k],"structure_path":path[:last+1],"point_ids":[]}
                nodes[k] = replace(nodes[k],properties={**nodes[k].properties,"point_ids":[]})
                move[(src,k)] = target
        elif op in ("add","replace","drop") and entry["kind"] in ("reference","edge"):
            rel = entry.get("relation","REFERS_TO")
            if op in ("replace","drop"):
                if entry["kind"]!="edge":
                    raise ValueError("No edge to remove")
                key = src,entry["target"],rel
                matches = [h for h,v in evidence[key].items() if v["chunk_id"]==cid and v["quote"]==entry["quote"]]
                if not matches:
                    raise ValueError("Evidence no longer matches")
                for h in matches:
                    del evidence[key][h]
            if op!="drop":
                if (target not in nodes or target==src or entry["category"]=="OUT_OF_CORPUS"
                        or nodes[target].label not in {"LegalDocument","Article","Clause","Point"}):
                    raise ValueError("Target missing, unsupported or external")
                if entry["kind"]=="reference":
                    snippet = d.get("quote","").strip()
                    if not snippet or snippet not in chunks[cid]["text"]:
                        raise ValueError("A verbatim supporting excerpt is required")
                    resolved.add(entry["warning"])
                else:
                    snippet = entry["quote"]
                ev = {"chunk_id":cid,"quote":snippet,"method":"explicit" if decisions is not None else "rule"}
                group = evidence[src,target,rel]
                if not any(v["chunk_id"]==cid and v["quote"]==snippet for v in group.values()):
                    group[fingerprint(ev)] = ev
        else:
            raise ValueError("Unsupported graph operation")
        log.append({"id":entry["id"],"operation":op,"source":src,"target":target,"chunk":cid,
                    "reviewer":d.get("reviewer"),"reason":d.get("reason") or entry["category"]})
    if not log:
        return graph, rows, []
    merged = defaultdict(dict)
    for (src,dst,rel),group in evidence.items():
        for h,item in group.items():
            origin = move.get((src,item["chunk_id"]),src)
            if origin!=dst:
                merged[origin,dst,rel][h] = item
    edges = list(structure.values())
    for key,v in sorted(merged.items()):
        edges.append(Edge(*key,{"evidence_json":json.dumps(list(v.values()),ensure_ascii=False,sort_keys=True)}))
    graph = replace(graph,nodes=tuple(nodes.values()),edges=tuple(edges),
                    warnings=tuple(w for w in graph.warnings if w not in resolved))
    graph.validate()
    return graph,list(chunks.values()),log


def project(index, graph, rows, blocks):
    """Vector reuse requires identical IDs and byte-equivalent encoding inputs, including leads."""
    alternative = copy(index)
    alternative.graph = graph
    for mode in ("v1","v2"):
        records = {r["node_id"]:r for r in prepare_records(graph, rows, blocks,mode)}
        original = getattr(index,mode)
        if set(records)!=set(original) or any(r["embedding_text"]!=original[n]["embedding_text"] for n,r in records.items()):
            raise ValueError("This repair requires a new embedding index")
        setattr(alternative,mode,records)
    alternative.nb = OntologyNeighbourhood(graph, records=alternative.v2)
    alternative.snapshot = (graph.source_hash,graph.graph_hash)
    alternative.identity = {**index.identity,"graph_hash":graph.graph_hash,"reused_vectors_from":index.graph.graph_hash}
    return alternative


def run(decisions=None):
    index = Index.load(Settings.load())
    rows,blocks = inputs()
    tasks = queue(index,rows)
    if decisions is not None and set(decisions)-{row["id"] for row in tasks}:
        raise ValueError("Unknown graph decision")
    folder = ROOT/"graph"
    save(folder/"queue.json",tasks)
    after,updated,log = revise(index.graph,rows,tasks,decisions)
    variant = project(index,after,updated,blocks)
    out = folder/("preview" if decisions is None else "reviewed-"+fingerprint(decisions)[:12])
    save(out/"graph.json",after.to_dict())
    save(out/"source_rows.json",updated)
    save(out/"changes.json",log)
    questions = dev()
    vectors = index.queries(questions)
    before = measure(index,questions,vectors,archive=decisions is None)
    current = measure(variant,questions,vectors)
    changed = {k:[qid for qid,v in row["per_question"].items() if current[k]["per_question"][qid]!=v]
               for k,row in before.items()}
    save(out/"by_question.json",{"before":before,"after":current})
    for data in (before,current):
        for row in data.values():
            row.pop("per_question")
    summary = {"status":"preview_only" if decisions is None else "reviewed_subset",
               "queue_hash":fingerprint(tasks),
               "base":index.graph.graph_hash, "candidate":after.graph_hash, "snapshot":after.source_hash,
               "edges_before":len(index.graph.edges),"edges_after":len(after.edges),
               "relations":dict(Counter(e.type for e in index.graph.edges)),
               "warnings":dict(Counter(r["category"] for r in tasks if r["kind"]=="reference")),
               "tasks":dict(Counter(r["kind"] for r in tasks)),
               "operations":dict(Counter(r["operation"] for r in log)),
               "isolated_chunks":sum(len(r["ambiguous"]) for r in tasks if r["kind"]=="point"
                                     and any(x["id"]==r["id"] for x in log)),
               "before":before,"after":current,"changed":changed}
    save(out/"summary.json",summary)
    print(out,summary["operations"],summary["warnings"],{k:len(v) for k,v in changed.items()})


if __name__=="__main__":
    run()
