"""Verified answers and offline DEV queries using only the selected node index."""
from contextlib import ExitStack
from html import escape
from pathlib import Path
from time import perf_counter
import webbrowser

from .answer_formatter import stopped
from .context_builder import omit_signatures
from .llm_client import Gemini
from .models import GraphPayload, fingerprint
from .qa_answer import generate
from .qa_index import Settings, PIPELINES, aligned_index, p2_sources, read, vectors
from .kg_expansion import OneHopPaths, UNIT_LABELS
from .qa_retrieval import search
from .onto_reasoner import OntologyNeighbourhood
from .privacy_filter import PARTIAL, redact
from .query_view import KGTree, cypher, model_view, render_html, rule_explanations
from .retrieval_eval import read_jsonl, write_json, write_text
from .router import DirectRouter
from .security_guard import prepare


def _answer_html(reports):
    entries = []
    for result in reports:
        entries.append("<article>")
        for line in result["answer"]["text"].splitlines():
            tag = "h2" if line in ("Kết luận", "Kết luận cho phần đủ căn cứ", "Cần thêm thông tin",
                                     "Chưa đủ căn cứ", "Giải thích và điều kiện áp dụng", "Phần cần làm rõ",
                                     "Căn cứ pháp lý", "Lưu ý") else "p"
            entries.append(f"<{tag}>{escape(line)}</{tag}>")
        entries.append("</article>")
    return ('<!doctype html><html lang="vi"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'none\';style-src \'unsafe-inline\'">'
            '<title>LegalQA · Trả lời</title><style>body{margin:3rem auto;max-width:48rem;padding:0 5%;'
            'color:#19303a;font:17px/1.6 system-ui;background:#f6f7f4}h2{color:#13574c;font-size:1.2em}'
            'article{padding:2em;margin-bottom:1rem;background:white;border-top:4px solid #13574c}'
            'p{overflow-wrap:anywhere}</style><body>' + "".join(entries) + "</body></html>")


def _performance(start, calls, answer):
    usage = [call.get("usage", {}) for call in calls]
    complete = answer["privacy"] != "ERROR" and all(
        type(c.get("totalTokenCount")) is int and type(c.get("promptTokenCount")) is int
        and 0 <= c["promptTokenCount"] <= c["totalTokenCount"] for c in usage)
    total = sum(c["totalTokenCount"] for c in usage) if complete else None
    inputs = sum(c["promptTokenCount"] for c in usage) if complete else None
    return {"end_to_end_ms": round((perf_counter()-start)*1000, 2),
            "input_tokens": inputs, "output_tokens": total-inputs if complete else None,
            "total_tokens": total}


def run_qa(args, retriever):
    with ExitStack() as stack:
        return _run_qa(args, retriever, stack)


def _run_qa(args, retriever, stack):
    if len(args.model) != 1:
        raise ValueError("Chỉ chọn một model khi dùng Gemini hoặc vector DEV")
    cfg = Settings(model=args.model[0], variant=PIPELINES[args.pipeline],
                   max_nodes=args.k or 10, max_chars=args.max_chars)
    client = Gemini(cfg, model=args.gemini_model) if args.gemini else None
    encoder = tree = dense_search = None
    question = args.question
    if args.dev_id:
        questions = read_jsonl(Path("evaluation/dev.jsonl"))
        positions = {q["question_id"]: i for i, q in enumerate(questions)}
        if args.dev_id not in positions:
            raise ValueError("Mã câu DEV không hợp lệ.")
        i = positions[args.dev_id]
        question = questions[i]["question"]
    reports, views = [], []
    while True:
        if question is None:
            try:
                question = input("Câu hỏi (Enter để thoát) ").strip()
            except EOFError:
                break
            if not question:
                break
        start = perf_counter()
        if client:
            client.calls.clear()
        prepared = prepare(question, client, event_date=args.event_date)
        guard = prepared.guard
        result = None
        if guard.stopped:
            answer = stopped(guard.action, guard.category)
        else:
            if tree is None:
                graph = GraphPayload.from_dict(read(args.graph))
                snapshot = graph.source_hash, graph.graph_hash
                directory = args.benchmark / cfg.model
                ids = sorted(n.id for n in graph.nodes if n.label in UNIT_LABELS)
                records, matrix, manifest = aligned_index(directory, args.corpus, ids, snapshot,
                                                           "node-text-" + args.text_version)
                full_text = p2_sources(args, cfg.model, ids, snapshot)
                if args.neo4j:
                    from .neo4j_search import connect, ranking
                    dense_search = ranking(*connect(stack), manifest, cfg.model, args.neo4j_key)
                tree = KGTree(graph)
                if args.hops:
                    neighbourhood = OntologyNeighbourhood(graph, records=records, tree=tree)
                else:
                    neighbourhood = OneHopPaths(graph) if args.pipeline == "p2" else None
                expected = DirectRouter(graph).route(args.expect) if args.expect else []
            if args.dev_id and guard.question == question:
                metadata = read(directory / "results.json")
                order = read(directory / "query_ids.json")
                if (metadata["split"] != "dev" or metadata["question_set_hash"] != fingerprint(questions)
                        or metadata["cache_key"] != manifest["cache_key"]
                        or len(order) != len(questions) or set(order) != set(positions)
                        or (questions[i]["snapshot_id"], questions[i]["graph_hash"]) != snapshot):
                    raise ValueError("Dữ liệu DEV và chỉ mục không cùng phiên bản")
                vector = vectors(directory / "query_vectors.npy", len(order), matrix.shape[1])[order.index(args.dev_id)]
            else:
                if encoder is None:
                    encoder = retriever(cfg.model, args.benchmark, args.device)
                vector = encoder.encode(guard.question)
            result = search(guard.question, vector, cfg, ids, records, matrix, neighbourhood, cfg.model,
                            issues=prepared.issues, trace=not client, full_text=full_text,
                            local_scores=client is None, hops=args.hops, dense_search=dense_search)
            if client:
                omit_signatures(result["context"])
                answer = generate(result, client, prepared=prepared)
        if guard.stopped or client:
            # Publication mode never exports the retrieval debug tree, drafts or other issues.
            print(answer["text"])
            reports.append({"security": guard.public(), "answer": answer})
            if client:
                reports[-1]["performance"] = _performance(start, client.calls, answer)
        else:
            if guard.action == "PARTIAL_BLOCK":
                print(PARTIAL)
            result["security"] = guard.public()
            result["backend"] = "neo4j" if dense_search else "local"
            print(f"\n{args.pipeline.upper()} {args.text_version} · {len(result['union'])} → {len(result['candidates'])} ứng viên"
                  f" · {result['context']['chars']} ký tự nguồn · {guard.question}")
            routes = rule_explanations(result, tree)
            if "inference" in result:
                print(f'Ontology {result["inference"]["ontology"]} · tối đa {args.hops} bước')
            if full_text is not None:
                print(f"Đã lọc {len(result['pruned'])} liên kết yếu · Căn cứ Text v1 theo mã nút")
            print("Tra cứu ngoại tuyến. Dùng --gemini để sinh câu trả lời có trích dẫn.")
            for item in result["context"]["items"]:
                print(f"[{item['id']}] {tree.address(item['node_id'])}")
                for route in routes.get(item["node_id"], ()):
                    print("  " + route)
                print("  " + " ".join(redact(item["body"])[0].split())[:args.chars])
            nodes = ([s["node_id"] for s in result["context"]["items"]] if full_text is not None
                     else [r["node_id"] for r in result["top_nodes"]])
            if expected:
                result["expected"] = expected
                # P1 ranks individual nodes, P2 ranks the merged sources.
                covered = ({s["node_id"]: s["covers"] for s in result["context"]["items"]}
                           if full_text is not None else {})
                result["expected_rank"] = next((i for i, n in enumerate(nodes, 1)
                                                if any(k == e or k.startswith(e + "/")
                                                       for k in covered.get(n, [n]) for e in expected)), None)
                print("Thứ hạng địa chỉ kỳ vọng", result["expected_rank"])
            if args.cypher:
                print(cypher(graph.source_hash, nodes))
            reports.append(result)
            if args.html or args.open:
                ranked = [(n, result["trace"][n]["score"], "KG" if result["trace"][n]["hop"] else "dense")
                          for n in nodes]
                view = model_view(f"{args.pipeline.upper()} {args.text_version}", ranked, result["seeds"], tree, expected=expected,
                                  body={n: (full_text or records)[n]["body_text"] for n in nodes}, top1=result["top1_dense"],
                                  threshold=None, refused=False, routes=routes)
                views.append({"question": guard.question, "expected": expected, "views": [view]})
        if args.html or args.open:
            path = args.html or Path("output/kg/ask/query.html")
            html = (_answer_html(reports) if client else _answer_html(reports[-1:]) if guard.stopped
                    else render_html(views, tree, graph.source_hash))
            write_text(path, html)
            if args.open:
                webbrowser.open(path.resolve().as_uri())
        if args.json:
            write_json(args.json, reports)
        if args.question or args.dev_id:
            break
        question = None
    return 0
