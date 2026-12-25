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
    python -m legal_kg.ask --pipeline p2 --dev-id q135
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .kg_expansion import DEFAULTS, Neighbourhood, apply_budget, expand
from .models import GraphPayload
from .query_view import KGTree, cypher, model_view, render_html, rule_explanations
from .onto_reasoner import DEFAULT_HOPS, MAX_HOPS, OntologyNeighbourhood
from .retrieval_eval import read_jsonl
from .router import DirectRouter

PIPELINES = ("p1", "p2")


def address_of(record: dict) -> tuple[str, str]:
    """(document title, structural address) from the node's embedding text header."""
    fields = dict(line.split(": ", 1) for line in record["embedding_text"].splitlines()[:4] if ": " in line)
    return fields.get("Văn bản", record["document_id"]), fields.get("Địa chỉ", record["node_id"])


def matches(node: str, expected: list[str]) -> bool:
    """A returned node answers an expected address when it is that node or lies inside it."""
    return any(node == e or node.startswith(e + "/") for e in expected)


def rank(dense: list[tuple[str, float]], pipeline: str, *, neighbourhood: Neighbourhood,
         chars: dict[str, int], max_nodes: int, max_chars: int) -> list[tuple[str, float, str]]:
    """Rank a single text version for P1 or the one-hop P2 baseline."""
    if pipeline == "p1":
        return [(n, score, "dense") for n, score in dense[:max_nodes]]
    if pipeline != "p2":
        raise ValueError("Unknown retrieval method")
    seeds = dense[:DEFAULTS["seeds"]]
    ranked = expand(dense, neighbourhood, seeds=len(seeds), decay=DEFAULTS["decay"], candidates=chars.keys())
    added = {node for seed, _ in seeds for node in neighbourhood.expansions(seed)}
    added.difference_update(n for n, _ in seeds)
    kept = apply_budget(ranked, chars, max_nodes=max_nodes, max_chars=max_chars)
    return [(n, score, "KG" if n in added else "dense") for n, score in kept]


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
        # In verified QA the validated search matrix already exists. Only the
        # encoder is used there, so avoid eagerly loading a second copy.
        self.vectors = np.load(benchmark / model / "node_vectors.npy", allow_pickle=False, mmap_mode="r")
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

    def encode(self, question: str):
        text = self.query_prefix + question
        if len(self.model.tokenizer.encode(text, truncation=False)) > self.model.max_seq_length:
            raise ValueError("Question exceeds the embedding model's token limit")
        return self.model.encode([text], normalize_embeddings=True, convert_to_numpy=True)[0]

    def dense(self, question: str, depth: int = 20) -> list[tuple[str, float]]:
        import numpy as np
        query = self.encode(question)
        scores = self.vectors @ query
        order = np.argsort(-scores, kind="stable")[:depth]
        return [(self.ids[i], float(scores[i])) for i in order]


def answer(question: str, *, retrievers: dict, records: dict, context: dict, args, thresholds: dict) -> dict:
    from .privacy_filter import PARTIAL, local_guard
    from .answer_formatter import stopped
    guard = local_guard(question)
    if guard.stopped:
        notice = stopped(guard.action)
        print(notice["text"])
        return {"question": "", "models": {}, "views": [], "answer": notice, "security": guard.public()}
    if guard.action == "PARTIAL_BLOCK":
        print(PARTIAL)
    question = guard.question
    expected = [n for n in context["router"].route(args.expect) if n in records] if args.expect else []
    if args.expect and not expected:
        print(f"! Không xác định được địa chỉ trong --expect: {args.expect!r} "
              "(cần dạng 'Điều 113 Bộ luật Lao động 2019', có thể thêm Khoản/Điểm)")
    report = {"question": question, "expected": expected, "models": {}}
    views = []
    for name, retriever in retrievers.items():
        mapped = context.get("full_text")
        result = None
        if mapped:
            from .qa_index import Settings
            from .qa_retrieval import search
            cfg = Settings(model=name, variant="B", max_nodes=args.k, max_chars=args.max_chars,
                           limit=max(30, args.k))
            result = search(question, retriever.encode(question), cfg, retriever.ids, records,
                            retriever.vectors, context["neighbourhood"], name, full_text=mapped,
                            local_scores=False, hops=args.hops)
            seeds, top1 = result["seeds"], result["top1_dense"]
            ranked = [(n, result["trace"][n]["score"], "KG" if result["trace"][n]["hop"] else "dense")
                      for n in (p["node_id"] for p in result["context"]["items"])]
        else:
            dense = retriever.dense(question)
            ranked = rank(dense, args.pipeline, neighbourhood=context["neighbourhood"],
                          chars=context["chars"], max_nodes=args.k, max_chars=args.max_chars)
            seeds, top1 = [n for n, _ in dense[:DEFAULTS["seeds"]]], dense[0][1]
        run_name = name if args.pipeline == "p1" else f"{name}/p2"
        kept = [n for n, _, _ in ranked]
        threshold = thresholds.get(run_name, thresholds.get(name))
        refused = threshold is not None and top1 < threshold
        covers = {s["node_id"]: s["covers"] for s in result["context"]["items"]} if result else {}
        hit = next((i for i, (n, _, _) in enumerate(ranked, 1)
                    if any(matches(k, expected) for k in covers.get(n, [n]))), None)
        view_records = mapped or records
        routes = rule_explanations(result, context["tree"])
        views.append(model_view(run_name, ranked, seeds, context["tree"],
                                expected=expected, body={n: view_records[n]["body_text"] for n, _, _ in ranked},
                                top1=top1, threshold=threshold, refused=refused, routes=routes))
        report["models"][name] = {"top1": top1, "threshold": threshold, "refused": refused,
                                  "expected_rank": hit, "nodes": kept,
                                  "hops": {}, "supporting_edges": []}
        if result:
            report["models"][name].update({k: result[k] for k in
                ("dense_version", "context_version", "pruned", "ranking", "context")})
            if "inference" in result:
                info = result["inference"]
                chains = info["evidence"]
                report["models"][name].update(inference=info, hops={n: len(c) for n, c in chains.items()},
                                               supporting_edges=[s for c in chains.values() for s in c])
                print(f'Ontology {info["ontology"]} · tối đa {args.hops} bước')
            print(f"P2 · Text v2 → Text v1 · {len(result['pruned'])} liên kết yếu đã lọc")
        print(f"\n== {run_name}  ·  cosine top-1 {top1:.3f}"
              + (f"  ·  ngưỡng {threshold:.3f}" if threshold is not None else ""))
        print("   → TỪ CHỐI: không đủ bằng chứng trong corpus" if refused else "   → Trả lời dựa trên các điều sau")
        if expected:
            print(f"   Đáp án mong đợi: {'hạng ' + str(hit) if hit else 'KHÔNG có trong top ' + str(args.k)}")
        for i, (node, score, source) in enumerate(ranked, 1):
            record = view_records[node]
            document, address = address_of(record)
            mark = " ✓" if any(matches(k, expected) for k in covers.get(node, [node])) else ""
            body = " ".join(record["body_text"].split())
            snippet = body if len(body) <= args.chars else body[:args.chars].rsplit(" ", 1)[0] + " …"
            print(f"{i:>3}. [{score:.3f} {source}] {document} › {address}{mark}")
            for route in routes.get(node, ()):
                print(f"     {route}")
            print(f"     {snippet}")
        if args.cypher:
            print("\n   Cypher cho Neo4j Browser (dán vào ô lệnh rồi Ctrl+Enter):\n"
                  + cypher(context["snapshot"], [n for n, _, _ in ranked] + expected))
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
                        f"{DEFAULTS['max_nodes']} cho p2 và hỏi đáp Gemini")
    parser.add_argument("--max-chars", type=int, default=DEFAULTS["max_chars"])
    parser.add_argument("--text-version", choices=("v1", "v2"), help="Mặc định P1 dùng v1, P2 dùng v2")
    parser.add_argument("--chars", type=int, default=300, help="Độ dài trích đoạn in ra cho mỗi node")
    parser.add_argument("--device", default="cpu", choices=["cpu", "cuda"])
    parser.add_argument("--json", type=Path, help="Ghi kết quả ra file JSON")
    parser.add_argument("--html", type=Path, help="Ghi trang HTML hiển thị truy vấn trên cây KG")
    parser.add_argument("--open", action="store_true",
                        help="Mở trang cây KG trong trình duyệt (mặc định ghi vào output/kg/ask/query.html)")
    parser.add_argument("--cypher", action="store_true", help="In câu Cypher để xem subgraph trong Neo4j Browser")
    parser.add_argument("--benchmark", type=Path, default=Path("output/kg/embedding_benchmark"))
    parser.add_argument("--graph", type=Path, default=Path("output/kg/structural_graph.json"))
    parser.add_argument("--corpus", type=Path, help="Đường dẫn văn bản nút tương ứng phiên bản Text")
    parser.add_argument("--corpus-v1", type=Path, default=Path("output/kg/embedding_text/node_texts.jsonl"),
                        help="Nội dung đầy đủ để ánh xạ kết quả P2 từ v2 sang v1")
    traversal = parser.add_mutually_exclusive_group()
    traversal.add_argument("--hops", type=int, choices=range(1, MAX_HOPS + 1),
                           help=f"Giới hạn bước suy diễn ontology cho P2 v2 → v1 (mặc định {DEFAULT_HOPS})")
    traversal.add_argument("--p2-one-hop", action="store_true",
                           help="Đối chứng P2 ánh xạ v1 với một bước đồ thị, tắt luật ontology")
    traversal.add_argument("--p2-native", action="store_true", help="Đối chứng P2 với nội dung v2 gốc, bỏ qua lọc và ánh xạ")
    parser.add_argument("--dev-id", help="Tra cứu câu DEV bằng vector đã lưu")
    parser.add_argument("--gemini", action="store_true", help="Sinh câu trả lời có kiểm chứng từ P1 hoặc P2")
    parser.add_argument("--neo4j", action="store_true", help="Tìm vector bằng Neo4j rồi suy diễn trên đồ thị cục bộ")
    parser.add_argument("--neo4j-key", help="Tên chỉ mục theo model_key của Neo4j, mặc định lấy theo model")
    parser.add_argument("--event-date", help="Ngày xảy ra sự việc, YYYY-MM-DD, khi dùng --gemini")
    parser.add_argument("--gemini-model", help="Tên model Gemini, mặc định lấy từ GEMINI_MODEL")
    args = parser.parse_args(argv)
    if args.expect:
        from .privacy_filter import redact
        args.expect = redact(args.expect)[0]
    if args.pipeline not in PIPELINES:
        parser.error("Chỉ hỗ trợ P1 và P2")
    if (args.event_date or args.gemini_model) and not args.gemini:
        parser.error("--event-date và --gemini-model chỉ dùng cùng --gemini")
    if args.dev_id and args.question:
        parser.error("Chọn câu hỏi hoặc --dev-id")
    if args.gemini and (args.cypher or args.expect):
        parser.error("Tắt --gemini khi cần chẩn đoán KG hoặc so sánh địa chỉ")
    if (args.k is not None and args.k < 1) or args.max_chars < 1:
        parser.error("Ngân sách phải lớn hơn 0")
    args.text_version = args.text_version or ("v1" if args.pipeline == "p1" else "v2")
    if args.p2_native and (args.pipeline != "p2" or args.text_version != "v2"):
        parser.error("--p2-native chỉ dùng với P2 và Text v2")
    guided = args.pipeline == "p2" and args.text_version == "v2" and not args.p2_native
    if (args.p2_one_hop or args.hops is not None) and not guided:
        parser.error("--hops và --p2-one-hop chỉ dùng với P2 tìm trên Text v2 và lấy toàn văn v1")
    args.hops = (args.hops or DEFAULT_HOPS) if guided and not args.p2_one_hop else None
    if args.text_version == "v2" and args.benchmark.name != "text-v2":
        args.benchmark = args.benchmark / "text-v2"
    if args.corpus is None:
        folder = "embedding_text_v2" if args.text_version == "v2" else "embedding_text"
        args.corpus = Path("output/kg") / folder / "node_texts.jsonl"
    if args.open and args.html is None:
        args.html = Path("output/kg/ask/query.html")
    if args.neo4j_key and not args.neo4j:
        parser.error("--neo4j-key cần --neo4j")
    if args.gemini or args.dev_id or args.neo4j:
        from .qa_cli import run_qa
        from .llm_client import GeminiError
        try:
            return run_qa(args, Retriever)
        except (OSError, ValueError, GeminiError) as exc:
            raise SystemExit(str(exc)) from exc
    if args.k is None:
        args.k = 5 if args.pipeline == "p1" else DEFAULTS["max_nodes"]
    return _run(args, frozen)


def _run(args, frozen: dict) -> int:
    from .qa_index import aligned_records, p2_sources
    from .kg_expansion import OneHopPaths, UNIT_LABELS
    graph = GraphPayload.from_dict(json.loads(args.graph.read_text(encoding="utf-8")))
    snapshot = graph.source_hash, graph.graph_hash
    ids = sorted(n.id for n in graph.nodes if n.label in UNIT_LABELS)
    try:
        full_text = p2_sources(args, args.model[0], ids, snapshot)
        if full_text is not None:
            records, _ = aligned_records(args.benchmark / args.model[0], args.corpus, ids, snapshot, "node-text-v2")
        else:
            records = {r["node_id"]: r for r in read_jsonl(args.corpus)}
            if {(r["snapshot_id"], r["graph_hash"]) for r in records.values()} != {snapshot}:
                raise ValueError("Node texts and graph come from different snapshots")
            if any(r["embedding_version"] != "node-text-" + args.text_version for r in records.values()):
                raise ValueError("Node text version mismatch")
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
    print(f"Đang nạp {', '.join(args.model)} …", flush=True)
    retrievers = {m: Retriever(m, args.benchmark, args.device) for m in args.model}
    for name, retriever in retrievers.items():
        if retriever.snapshot != snapshot:
            raise SystemExit(f"{name}: vectors belong to a different snapshot; re-run the benchmark")
        if full_text is not None and sorted(retriever.ids) != ids:
            raise SystemExit(f"{name}: vector IDs do not match the graph")
    tree = KGTree(graph)
    if args.hops:
        neighbourhood = OntologyNeighbourhood(graph, records=records, tree=tree)
    else:
        neighbourhood = OneHopPaths(graph) if full_text else Neighbourhood(graph)
    context = {"neighbourhood": neighbourhood,
               "full_text": full_text, "router": DirectRouter(graph),
               "chars": {n: len(r["body_text"]) for n, r in records.items()},
               "tree": tree, "snapshot": graph.source_hash}
    thresholds = frozen.get("abstention_thresholds", {}) if args.text_version == "v1" else {}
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
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(plain, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
