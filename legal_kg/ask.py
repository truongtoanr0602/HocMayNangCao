"""Try a free-form question against the KG node index and print the provisions it retrieves.

Exploration only, not evaluation: the question is encoded on this machine (CPU by default)
while node vectors come from the cached benchmark run (Colab T4), so scores can differ from
the benchmark in the third decimal. Defaults follow evaluation/frozen_config.json (model M,
pipeline, abstention threshold).

    python -m legal_kg.ask "Làm việc đủ 12 tháng thì được nghỉ hằng năm bao nhiêu ngày?"
    python -m legal_kg.ask "…" --expect "Điều 113 Bộ luật Lao động 2019" --model e5-base vn-embedding
    python -m legal_kg.ask            # interactive: one question per line, empty line to quit
    python -m legal_kg.ask "…" --html output/kg/ask/query.html --open   # see the query on the KG tree
    python -m legal_kg.ask "…" --cypher                                  # same subgraph for Neo4j Browser
    python -m legal_kg.ask "…" --pipeline khop --hops 2 --expect "Điều 98 BLLĐ 2019" --open   # k-hop provenance
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

from .kg_expansion import (DEFAULTS, KHOP_DEFAULTS, KHopNeighbourhood, Neighbourhood, apply_budget, expand,
                           expand_k, supporting_edges)
from .models import GraphPayload
from .cli import _connect, load_neo4j_env
from .query_view import KGTree, cypher, explain, model_view, render_html
from .reasoning_trace import build_trace, write_trace
from .repository import LoadError
from .retrieval_eval import read_jsonl
from .router import DirectRouter

PIPELINES = ("p1", "p2", "router-p2", "khop", "onto")


def address_of(record: dict) -> tuple[str, str]:
    """(document title, structural address) from the node's embedding text header."""
    fields = dict(line.split(": ", 1) for line in record["embedding_text"].splitlines()[:4] if ": " in line)
    return fields.get("Văn bản", record["document_id"]), fields.get("Địa chỉ", record["node_id"])


def matches(node: str, expected: list[str]) -> bool:
    """A returned node answers an expected address when it is that node or lies inside it."""
    return any(node == e or node.startswith(e + "/") for e in expected)


def rank(dense: list[tuple[str, float]], pipeline: str, *, question: str, neighbourhood: Neighbourhood,
         router: DirectRouter, chars: dict[str, int], max_nodes: int, max_chars: int,
         khop: KHopNeighbourhood | None = None, hops: int = 2,
         provenance: dict | None = None, onto=None) -> list[tuple[str, float, str]]:
    """Ranked (node, score, source) under the same budget as the benchmark pipelines.

    For ``khop`` and ``onto`` the expansion's provenance is copied into ``provenance`` when a dict is given.
    """
    source = {n: "dense" for n, _ in dense}
    items = dense
    if pipeline == "onto":
        from .onto_reasoner import expand_onto
        items, found = expand_onto(dense, onto, k=hops, seeds=DEFAULTS["seeds"], decay=DEFAULTS["decay"],
                                   candidates=set(chars))
        source.update({n: "KG" for n, step in found.items() if step["hop"] > 0})
        if provenance is not None:
            provenance.update(found)
    if pipeline == "khop":
        items, found = expand_k(dense, khop, k=hops, seeds=DEFAULTS["seeds"], decay=DEFAULTS["decay"],
                                candidates=set(chars))
        source.update({n: "KG" for n, step in found.items() if step["hop"] > 0})
        if provenance is not None:
            provenance.update(found)
    if pipeline in ("p2", "router-p2"):
        items = expand(dense, neighbourhood, seeds=DEFAULTS["seeds"], decay=DEFAULTS["decay"], candidates=set(chars))
        # Mirror expand(): a node reached from a seed is a KG addition even if it also ranks lower in dense.
        seen = {n for n, _ in dense[:DEFAULTS["seeds"]]}
        for seed, _ in dense[:DEFAULTS["seeds"]]:
            for node in neighbourhood.expansions(seed):
                if node in chars and node not in seen:
                    seen.add(node)
                    source[node] = "KG"
    if pipeline == "router-p2":
        routed = [n for n in router.route(question) if n in chars]
        source.update({n: "router" for n in routed})
        items = [(n, dense[0][1]) for n in routed] + items
    kept = apply_budget(items, chars, max_nodes=max_nodes, max_chars=max_chars)
    if pipeline == "p1":
        kept = dense[:max_nodes]
    return [(n, s, source[n]) for n, s in kept]


class Retriever:
    def __init__(self, model: str, benchmark: Path, device: str):
        import os
        for key in ("HF_HUB_DISABLE_PROGRESS_BARS", "HF_HUB_DISABLE_SYMLINKS_WARNING"):
            os.environ.setdefault(key, "1")
        import numpy as np
        from transformers.utils import logging as hf_logging
        hf_logging.disable_progress_bar()
        from huggingface_hub import snapshot_download
        from sentence_transformers import SentenceTransformer
        from .embedding_benchmark import MODELS, PICKLE_WEIGHTS_ALLOWED

        manifest = json.loads((benchmark / model / "manifest.json").read_text(encoding="utf-8"))
        config = manifest["config"]
        self.ids = config["candidate_ids"]
        self.vectors = np.load(benchmark / model / "node_vectors.npy", allow_pickle=False)
        if self.vectors.shape[0] != len(self.ids):
            raise ValueError(f"{model}: node vectors and candidate IDs differ in length")
        model_id, _, self.query_prefix = MODELS[model]
        patterns = ["*.json", "*.safetensors", "*.txt", "tokenizer.model", "sentencepiece.bpe.model"]
        if model in PICKLE_WEIGHTS_ALLOWED:
            patterns.append("pytorch_model.bin")
        options = dict(revision=config["revision"], allow_patterns=patterns, ignore_patterns=["onnx/*", "openvino/*", "*.py"])
        try:
            path = snapshot_download(model_id, local_files_only=True, **options)
        except Exception:
            path = snapshot_download(model_id, **options)
        self.model = SentenceTransformer(path, device=device, trust_remote_code=False)
        self.snapshot = (config["snapshot_id"], config["graph_hash"])

    def dense(self, question: str, depth: int = 20) -> list[tuple[str, float]]:
        import numpy as np
        query = self.model.encode([self.query_prefix + question], normalize_embeddings=True, convert_to_numpy=True)[0]
        scores = self.vectors @ query
        order = np.argsort(-scores, kind="stable")[:depth]
        return [(self.ids[i], float(scores[i])) for i in order]


def _onto_context(graph: GraphPayload, args) -> dict:
    """OntologyNeighbourhood for --pipeline onto; rule R6 only when its sample review passed."""
    if args.pipeline != "onto":
        return {"onto": None, "onto_title_rule": False}
    from .onto_reasoner import OntologyNeighbourhood
    from .ontology_derive import DERIVED_PATH, load_derived, title_match_status
    status = title_match_status()
    derived = load_derived(graph, DERIVED_PATH) if DERIVED_PATH.exists() else []
    enabled = bool(derived) and (status["enabled"] or args.allow_unreviewed)
    if not enabled:
        print(f"! Luật R6 (chế tài khớp tên) đang tắt: {status['reason'] if derived else 'chưa chạy legal_kg.ontology_derive'}"
              " (thêm --allow-unreviewed để thử)")
    return {"onto": OntologyNeighbourhood(graph, derived=derived, max_fanout=args.max_fanout,
                                          disabled=() if enabled else ("R6",)), "onto_title_rule": enabled}


def answer(question: str, *, retrievers: dict, records: dict, context: dict, args, thresholds: dict) -> dict:
    expected = [n for n in context["router"].route(args.expect) if n in records] if args.expect else []
    if args.expect and not expected:
        print(f"! Không xác định được địa chỉ trong --expect: {args.expect!r} "
              "(cần dạng 'Điều 113 Bộ luật Lao động 2019', có thể thêm Khoản/Điểm)")
    report = {"question": question, "expected": expected, "models": {}}
    views = []
    for name, retriever in retrievers.items():
        dense = retriever.dense(question)
        provenance = {}
        ranked = rank(dense, args.pipeline, question=question, neighbourhood=context["neighbourhood"],
                      router=context["router"], chars=context["chars"], max_nodes=args.k, max_chars=args.max_chars,
                      khop=context["khop"], hops=args.hops, provenance=provenance, onto=context.get("onto"))
        run_name = {"p1": name, "khop": f"{name}/khop-k{args.hops}"}.get(args.pipeline, f"{name}/{args.pipeline}")
        if args.pipeline == "onto" and not context["onto_title_rule"]:
            run_name += " (chưa bật R6)"
        kept = [n for n, _, _ in ranked]
        supporting = supporting_edges(provenance, [n for n in kept if matches(n, expected)])
        threshold = thresholds.get(run_name, thresholds.get(name))
        refused = threshold is not None and dense[0][1] < threshold
        hit = next((i for i, (n, _, _) in enumerate(ranked, 1) if matches(n, expected)), None)
        views.append(model_view(run_name, ranked, [n for n, _ in dense[:DEFAULTS["seeds"]]], context["tree"],
                                expected=expected, body={n: records[n]["body_text"] for n, _, _ in ranked},
                                top1=dense[0][1], threshold=threshold, refused=refused,
                                provenance=provenance or None, supporting=supporting))
        report["models"][name] = {"top1": dense[0][1], "threshold": threshold, "refused": refused,
                                  "expected_rank": hit, "nodes": kept,
                                  "hops": {n: provenance[n]["hop"] for n in kept if n in provenance},
                                  "supporting_edges": sorted(map(list, supporting))}
        print(f"\n== {run_name}  ·  cosine top-1 {dense[0][1]:.3f}"
              + (f"  ·  ngưỡng {threshold:.3f}" if threshold is not None else ""))
        print("   → TỪ CHỐI: không đủ bằng chứng trong corpus" if refused else "   → Trả lời dựa trên các điều sau")
        if expected:
            print(f"   Đáp án mong đợi: {'hạng ' + str(hit) if hit else 'KHÔNG có trong top ' + str(args.k)}")
        for i, (node, score, source) in enumerate(ranked, 1):
            record = records[node]
            document, address = address_of(record)
            mark = " ✓" if matches(node, expected) else ""
            body = " ".join(record["body_text"].split())
            snippet = body if len(body) <= args.chars else body[:args.chars].rsplit(" ", 1)[0] + " …"
            print(f"{i:>3}. [{score:.3f} {source}] {document} › {address}{mark}")
            if source == "KG" and provenance.get(node, {}).get("rule"):
                from .onto_reasoner import reasoning_chain
                for step in reasoning_chain(node, provenance):
                    print(f"     ↳ [{step['rule']} {step['name']}] {step['conclusion']}")
            elif source == "KG" and provenance:
                print(f"     ↳ {explain(node, source, [], context['tree'], provenance)}")
            print(f"     {snippet}")
        if args.cypher:
            print("\n   Cypher cho Neo4j Browser (dán vào ô lệnh rồi Ctrl+Enter):\n"
                  + cypher(context["snapshot"], [n for n, _, _ in ranked] + expected))
        if context.get("neo4j"):
            driver, database = context["neo4j"]
            trace = build_trace(question, model=name, pipeline=args.pipeline, hops=args.hops,
                                snapshot_id=context["snapshot"], seeds=dense[:DEFAULTS["seeds"]], ranked=ranked,
                                provenance=provenance, expected=expected, supporting=supporting)
            try:
                written = write_trace(driver, trace, database=database)
            except LoadError as exc:
                raise SystemExit(f"Không ghi được trace vào Neo4j: {exc}") from exc
            report["models"][name]["trace_id"] = written["trace_id"]
            counts = written["counts"]
            alternatives = sum(not step["first"] for step in trace["steps"])
            print(f"\n   Neo4j: trace {written['trace_id']}{' (thay bản cũ)' if written['replaced'] else ''} · "
                  f"{counts['seeds']} seed · {counts['steps'] - alternatives} bước suy diễn chính + "
                  f"{alternatives} đường phụ cùng hop · {counts['returned']} node kết quả")
            print("   Dán vào Neo4j Browser (Ctrl+Enter); đặt caption INFERRED = rel/hop, KGNode = title:\n"
                  + "\n".join("   " + line for line in written["cypher"].splitlines()))
    report["views"] = views
    return report


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    frozen_path = Path("evaluation/frozen_config.json")
    frozen = json.loads(frozen_path.read_text(encoding="utf-8")) if frozen_path.exists() else {}
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("question", nargs="?", help="Câu hỏi; bỏ trống để hỏi liên tục")
    parser.add_argument("--model", nargs="+", default=[frozen.get("selected_model", "e5-base")],
                        help="Một hoặc nhiều model: e5-small e5-base vn-embedding bge-m3")
    parser.add_argument("--pipeline", choices=PIPELINES, default=frozen.get("pipeline", "p1"))
    parser.add_argument("--expect", help="Địa chỉ đáp án mong đợi, ví dụ 'Điều 113 Bộ luật Lao động 2019'")
    parser.add_argument("--k", type=int, help="Số node trả về (ngân sách node); mặc định 5 cho p1, "
                        f"{DEFAULTS['max_nodes']} cho p2/router-p2/khop (như benchmark)")
    parser.add_argument("--hops", type=int, default=2, help="Số bước mở rộng KG cho --pipeline khop")
    parser.add_argument("--max-fanout", type=int, default=KHOP_DEFAULTS["max_fanout"])
    parser.add_argument("--max-chars", type=int, default=DEFAULTS["max_chars"])
    parser.add_argument("--chars", type=int, default=300, help="Độ dài trích đoạn in ra cho mỗi node")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--json", type=Path, help="Ghi kết quả ra file JSON")
    parser.add_argument("--html", type=Path, help="Ghi trang HTML hiển thị truy vấn trên cây KG")
    parser.add_argument("--open", action="store_true",
                        help="Mở trang cây KG trong trình duyệt (mặc định ghi vào output/kg/ask/query.html)")
    parser.add_argument("--cypher", action="store_true", help="In câu Cypher để xem subgraph trong Neo4j Browser")
    parser.add_argument("--allow-unreviewed", action="store_true",
                        help="Pipeline onto: dùng luật R6 (khớp tên Điều) khi mẫu chưa được duyệt đủ (chỉ để thử)")
    parser.add_argument("--neo4j", action="store_true",
                        help="Ghi đồ thị suy diễn (ReasoningTrace + INFERRED) vào Neo4j; cần --pipeline khop, "
                             "snapshot đã load và NEO4J_* trong .env")
    parser.add_argument("--benchmark", type=Path, default=Path("output/kg/embedding_benchmark"))
    parser.add_argument("--graph", type=Path, default=Path("output/kg/structural_graph.json"))
    parser.add_argument("--corpus", type=Path, default=Path("output/kg/embedding_text/node_texts.jsonl"))
    args = parser.parse_args(argv)
    if args.k is None:  # with 5 nodes an expanding pipeline would keep only its 5 seeds
        args.k = 5 if args.pipeline == "p1" else DEFAULTS["max_nodes"]
    if args.hops < 0 or args.max_fanout < 1:
        parser.error("--hops must be >= 0 and --max-fanout >= 1")
    if args.neo4j and args.pipeline not in ("khop", "onto"):
        parser.error("--neo4j ghi đồ thị suy diễn; dùng kèm --pipeline khop hoặc --pipeline onto")
    if args.open and args.html is None:
        args.html = Path("output/kg/ask/query.html")
    driver = None
    if args.neo4j:  # connect before loading models, so a wrong password fails fast
        load_neo4j_env()
        target = SimpleNamespace(uri=os.environ.get("NEO4J_URI", "bolt://localhost:7687"),
                                 user=os.environ.get("NEO4J_USER", "neo4j"))
        try:
            driver = _connect(target)
        except Exception as exc:
            raise SystemExit(f"Không kết nối được Neo4j ({type(exc).__name__}: {exc}); "
                             "kiểm tra NEO4J_URI/NEO4J_PASSWORD trong .env và Neo4j đang chạy") from exc
    try:
        return _run(args, frozen, driver)
    finally:
        if driver is not None:
            driver.close()


def _run(args, frozen: dict, driver) -> int:

    graph = GraphPayload.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    records = {r["node_id"]: r for r in read_jsonl(args.corpus)}
    if {(r["snapshot_id"], r["graph_hash"]) for r in records.values()} != {(graph.source_hash, graph.graph_hash)}:
        raise SystemExit("Node texts and graph come from different snapshots")
    print(f"Đang nạp {', '.join(args.model)} …", flush=True)
    retrievers = {m: Retriever(m, args.benchmark, args.device) for m in args.model}
    for name, retriever in retrievers.items():
        if retriever.snapshot != (graph.source_hash, graph.graph_hash):
            raise SystemExit(f"{name}: vectors belong to a different snapshot; re-run the benchmark")
    context = {"neighbourhood": Neighbourhood(graph), "router": DirectRouter(graph),
               "khop": KHopNeighbourhood(graph, dedup=KHOP_DEFAULTS["dedup"], max_fanout=args.max_fanout),
               **_onto_context(graph, args),
               "chars": {n: len(r["body_text"]) for n, r in records.items()},
               "tree": KGTree(graph), "snapshot": graph.source_hash,
               "neo4j": (driver, os.environ.get("NEO4J_DATABASE", "neo4j")) if driver is not None else None}
    thresholds = frozen.get("abstention_thresholds", {})
    questions = [args.question] if args.question else None
    reports = []
    while True:
        if questions is None:
            try:
                question = input("\nCâu hỏi (Enter để thoát): ").strip()
            except EOFError:
                break
            if not question:
                break
        elif questions:
            question = questions.pop()
        else:
            break
        reports.append(answer(question, retrievers=retrievers, records=records, context=context,
                              args=args, thresholds=thresholds))
        if args.html:
            args.html.parent.mkdir(parents=True, exist_ok=True)
            temporary = args.html.with_suffix(".tmp")
            temporary.write_text(render_html(reports, context["tree"], graph.source_hash), encoding="utf-8")
            temporary.replace(args.html)
            print(f"\nCây KG của truy vấn: {args.html.resolve()}")
            if args.open:
                import webbrowser
                webbrowser.open(args.html.resolve().as_uri())
    if args.json:
        plain = [{k: v for k, v in r.items() if k != "views"} for r in reports]
        args.json.write_text(json.dumps(plain, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
