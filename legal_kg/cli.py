from __future__ import annotations

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys
import tempfile

from .build import build_graph, inspect_chunk
from .models import GraphPayload
from .reasoning_trace import delete_traces, list_traces
from .repository import LoadError, fetch_by_title, fetch_context, load_embeddings, load_graph, vector_search
from .titles import TitleIndex


def _write_atomic(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n",
                                         dir=path.parent, suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
            handle.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _read_graph(path: Path) -> GraphPayload:
    return GraphPayload.from_dict(json.loads(path.read_text(encoding="utf-8-sig")))


def load_neo4j_env(path: Path = Path(".env")) -> None:
    """Fill missing NEO4J_* settings from a dotenv file; values already in the process env win.

    Only NEO4J_* keys are read, so other secrets in the file never enter this process.
    """
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (part.strip() for part in line.split("=", 1))
        if key.startswith("export "):
            key = key[len("export "):].strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        if key.startswith("NEO4J_") and value:
            os.environ.setdefault(key, value)


def _connect(args):
    password = os.environ.get("NEO4J_PASSWORD", "")
    if not password:
        raise ValueError("Set NEO4J_PASSWORD in .env (repo root) or in the process environment")
    try:
        from neo4j import GraphDatabase
    except ImportError as exc:
        raise ValueError("Install the Neo4j driver: python -m pip install -r requirements.txt") from exc
    driver = GraphDatabase.driver(args.uri, auth=(args.user, password), connection_timeout=10,
                                 max_transaction_retry_time=10)
    try:
        driver.verify_connectivity()
    except Exception:
        driver.close()
        raise
    return driver


def _run_vectors(run: Path) -> dict:
    """Read a benchmark run's node vectors and provenance (numpy is needed only here)."""
    try:
        import numpy as np
    except ImportError as exc:
        raise ValueError("Install numpy: python -m pip install -r requirements-embedding.txt") from exc
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    results = json.loads((run / "results.json").read_text(encoding="utf-8"))
    config = manifest["config"]
    vectors = np.load(run / "node_vectors.npy", allow_pickle=False)
    if vectors.shape != (len(config["candidate_ids"]), manifest["dimension"]):
        raise ValueError("node_vectors.npy does not match the run manifest")
    return {"np": np, "model_key": results["model"], "model_id": config["model_id"],
            "revision": config["revision"], "snapshot_id": config["snapshot_id"],
            "text_version": results.get("embedding_version") or "node-text-v1",
            "ids": config["candidate_ids"], "vectors": vectors}


def check_ann(driver, run: Path, *, database: str, k: int = 10, overfetch: int = 10) -> dict:
    """Overlap@k between Neo4j ANN and the run's exact offline cosine ranking, per question."""
    info = _run_vectors(run)
    query_ids = json.loads((run / "query_ids.json").read_text(encoding="utf-8"))
    queries = info["np"].load(run / "query_vectors.npy", allow_pickle=False)
    offline = {p["question_id"]: [n["node_id"] for n in p["top_nodes"][:k]]
               for p in json.loads((run / "predictions.json").read_text(encoding="utf-8"))}
    overlaps = {}
    for question_id, vector in zip(query_ids, queries):
        ann = [hit["id"] for hit in vector_search(driver, info["snapshot_id"], info["model_key"], vector, k,
                                                  database=database, overfetch=overfetch)]
        overlaps[question_id] = len(set(ann) & set(offline[question_id])) / k
    mean = sum(overlaps.values()) / len(overlaps)
    return {"model_key": info["model_key"], "snapshot_id": info["snapshot_id"], "k": k, "overfetch": overfetch,
            "mean_overlap": mean, "exact_match_questions": sum(v == 1 for v in overlaps.values()),
            "questions": len(overlaps), "per_question": overlaps}


def main(argv: list[str] | None = None) -> int:
    # Windows redirected streams can default to cp1252, which cannot encode legal Vietnamese.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    load_neo4j_env()  # before argparse, whose --uri/--user/--database defaults read the environment
    parser = argparse.ArgumentParser(description="Build/inspect/load structural legal KG without an LLM")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="Build graph JSON without Neo4j")
    build.add_argument("--input", type=Path, default=Path("output/preprocessed/legal_chunks.jsonl"))
    build.add_argument("--output", type=Path, default=Path("output/kg/structural_graph.json"))
    inspect = commands.add_parser("inspect", help="Inspect ancestry and sibling chunks offline")
    inspect.add_argument("--input", type=Path, default=Path("output/kg/structural_graph.json"))
    inspect.add_argument("--chunk-id", required=True)
    search = commands.add_parser("search", help="Look up original title, short title or document number offline")
    search.add_argument("--input", type=Path, default=Path("output/kg/structural_graph.json"))
    search.add_argument("--title", required=True)
    load = commands.add_parser("load", help="Load one graph snapshot atomically into Neo4j")
    load.add_argument("--input", type=Path, default=Path("output/kg/structural_graph.json"))
    load.add_argument("--batch-size", type=int, default=500)
    load.add_argument("--allow-legacy-metadata", action="store_true")
    lookup = commands.add_parser("lookup", help="Fetch context from a ready Neo4j snapshot")
    lookup.add_argument("--snapshot", required=True)
    lookup.add_argument("--chunk-id", required=True)
    search_db = commands.add_parser("search-db", help="Use Neo4j title indexes in a ready snapshot")
    search_db.add_argument("--snapshot", required=True)
    search_db.add_argument("--title", required=True)
    load_embeddings_cmd = commands.add_parser("load-embeddings",
                                              help="Write a benchmark run's node vectors and a vector index to Neo4j")
    load_embeddings_cmd.add_argument("--run", type=Path, required=True)
    load_embeddings_cmd.add_argument("--batch-size", type=int, default=500)
    ann = commands.add_parser("check-ann", help="Compare Neo4j vector-index top-k with the offline ranking")
    ann.add_argument("--run", type=Path, required=True)
    ann.add_argument("--k", type=int, default=10)
    ann.add_argument("--overfetch", type=int, default=10)
    ann.add_argument("--output", type=Path, help="Optional JSON report path")
    traces = commands.add_parser("traces", help="List k-hop reasoning traces stored by `ask --neo4j`")
    traces.add_argument("--snapshot", required=True)
    clear_traces = commands.add_parser("clear-traces", help="Delete reasoning traces; the KG itself is untouched")
    clear_traces.add_argument("--snapshot", required=True)
    clear_traces.add_argument("--trace-id", help="Delete only this trace (default: every trace of the snapshot)")
    for command in (load, lookup, search_db, load_embeddings_cmd, ann, traces, clear_traces):
        command.add_argument("--uri", default=os.environ.get("NEO4J_URI", "bolt://localhost:7687"))
        command.add_argument("--user", default=os.environ.get("NEO4J_USER", "neo4j"))
        command.add_argument("--database", default=os.environ.get("NEO4J_DATABASE", "neo4j"))
    args = parser.parse_args(argv)
    try:
        if args.command == "build":
            if args.input.resolve() == args.output.resolve():
                raise ValueError("Input and output must be different files")
            rows = []
            with args.input.open(encoding="utf-8-sig") as handle:
                for number, line in enumerate(handle, 1):
                    if not line.strip():
                        continue
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError as exc:
                        raise ValueError(f"Invalid JSON at {args.input}:{number}") from exc
            graph = build_graph(rows)
            _write_atomic(args.output, graph.to_dict())
            result = {"output": str(args.output), "source_hash": graph.source_hash,
                      "node_count": len(graph.nodes), "edge_count": len(graph.edges),
                      "chunk_count": sum(n.label == "Chunk" for n in graph.nodes), "warnings": list(graph.warnings)}
        elif args.command == "inspect":
            result = inspect_chunk(_read_graph(args.input), args.chunk_id)
        elif args.command == "search":
            result = TitleIndex(_read_graph(args.input)).lookup(args.title)
        elif args.command == "search-db":
            with _connect(args) as driver:
                result = fetch_by_title(driver, args.snapshot, args.title, database=args.database)
        elif args.command == "load":
            graph = _read_graph(args.input)
            # Fail before connecting if input has not been reviewed.
            if not args.allow_legacy_metadata and any(n.properties.get("metadata_mode") == "legacy" for n in graph.nodes):
                raise ValueError("Source uses legacy metadata; inspect graph warnings before using --allow-legacy-metadata")
            with _connect(args) as driver:
                result = asdict(load_graph(graph, driver, database=args.database, batch_size=args.batch_size,
                                           allow_legacy_metadata=args.allow_legacy_metadata))
        elif args.command == "load-embeddings":
            info = _run_vectors(args.run)
            with _connect(args) as driver:
                result = load_embeddings(driver, info["snapshot_id"], info["ids"], info["vectors"].tolist(),
                                         model_key=info["model_key"], model_id=info["model_id"],
                                         revision=info["revision"], text_version=info["text_version"],
                                         database=args.database, batch_size=args.batch_size)
        elif args.command == "traces":
            with _connect(args) as driver:
                result = list_traces(driver, args.snapshot, database=args.database)
        elif args.command == "clear-traces":
            with _connect(args) as driver:
                result = {"deleted": delete_traces(driver, args.snapshot, args.trace_id, database=args.database)}
        elif args.command == "check-ann":
            with _connect(args) as driver:
                result = check_ann(driver, args.run, database=args.database, k=args.k, overfetch=args.overfetch)
            if args.output:
                _write_atomic(args.output, result)
            result = {k: v for k, v in result.items() if k != "per_question"}
        else:
            with _connect(args) as driver:
                result = fetch_context(driver, args.snapshot, args.chunk_id, database=args.database)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ValueError, OSError, LoadError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Neo4j operation failed ({type(exc).__name__}); check URI, credentials and database availability", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
