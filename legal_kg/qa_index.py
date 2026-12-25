"""Read-only paired node indexes, aligned by stable ID. No model loading here."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from .embedding_benchmark import MODELS, POLICY
from .kg_expansion import UNIT_LABELS
from .onto_reasoner import OntologyNeighbourhood
from .models import GraphPayload, fingerprint
from .retrieval_eval import read_jsonl

VARIANTS = ("A", "B")
PIPELINES = {"p1": "A", "p2": "B"}


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass(frozen=True)
class Settings:
    model: str = "vn-embedding"
    variant: str = "A"
    seeds: int = 5
    limit: int = 30
    max_nodes: int = 10
    max_chars: int = 12000
    answer_threshold: float | None = None
    max_pairs: int = 5
    input_tokens: int = 12000
    output_tokens: int = 1024

    def __post_init__(self):
        if self.variant not in VARIANTS or self.model not in MODELS:
            raise ValueError("Expected a supported encoder and P1 or P2")
        if not (1 <= self.seeds <= self.limit and 1 <= self.max_nodes <= self.limit
                and self.max_pairs >= 0 and min(self.max_chars, self.input_tokens, self.output_tokens) > 0
                and (self.answer_threshold is None or 0 <= self.answer_threshold <= 1)):
            raise ValueError("Invalid retrieval budget or threshold")

    @classmethod
    def load(cls):
        return cls(model=read("evaluation/frozen_config.json")["selected_model"])

    def to_dict(self):
        return asdict(self)


def vectors(path, count, dimension):
    array = np.load(path, allow_pickle=False)
    if (array.shape != (count, dimension) or array.dtype.kind != "f" or not np.isfinite(array).all()
            or not np.allclose(np.linalg.norm(array, axis=1), 1, atol=1e-4)):
        raise ValueError(f"Invalid or unnormalized vectors in {path}")
    return array


def aligned_records(directory, corpus, expected, snapshot, version, *, restore=None):
    manifest = read(directory / "manifest.json")
    c = manifest["config"]
    if (manifest["cache_key"] != fingerprint(c) or (c["snapshot_id"], c["graph_hash"]) != snapshot
            or c["embedding_version"] != version or c["policy"] != POLICY):
        raise ValueError(f"Wrong manifest, snapshot or text version in {directory}")
    ids = c["candidate_ids"]
    rows = read_jsonl(corpus) if corpus.exists() or restore is None else []
    records = {r["node_id"]: r for r in rows}
    if len(ids) != len(set(ids)) or set(ids) != set(expected) or len(rows) != len(records):
        raise ValueError(f"Duplicate or inconsistent node IDs in {directory} or {corpus}")
    missing = set(ids) - set(records)
    if missing and restore is not None:
        records.update(restore(missing))
    if set(records) != set(ids):
        raise ValueError(f"Missing or extra text in {corpus}: {sorted(set(records) ^ set(ids))[:10]}")
    for node, digest in zip(ids, c["content_hashes"], strict=True):
        r = records[node]
        if ((r["snapshot_id"], r["graph_hash"]) != snapshot or r["embedding_version"] != version
                or r["embedding_text_hash"] != digest or fingerprint(r["embedding_text"]) != digest
                or not r["body_text"] or not r["embedding_text"].endswith("Nội dung:\n" + r["body_text"])
                or (r["context_text"] and "Phần dẫn: " + r["context_text"] + "\nNội dung:" not in r["embedding_text"])
                or r["path_node_ids"][-1] != node or node.split("/")[0] != r["document_id"]):
            raise ValueError(f"Text integrity error in {corpus} at {node}")
    return records, manifest


def aligned_index(directory, corpus, expected, snapshot, version, *, restore=None):
    records, manifest = aligned_records(directory, corpus, expected, snapshot, version, restore=restore)
    ids = manifest["config"]["candidate_ids"]
    data = vectors(directory / "node_vectors.npy", len(ids), manifest["dimension"])
    position = {node: i for i, node in enumerate(ids)}
    return records, data[[position[n] for n in expected]], manifest


def p2_sources(args, model, ids, snapshot):
    """Load the v1 text once. No v1 embedding weights or vectors are needed."""
    if args.pipeline != "p2" or args.text_version != "v2" or args.p2_native:
        return None
    directory = args.benchmark.parent / model
    rows, _ = aligned_records(directory, args.corpus_v1, ids, snapshot, "node-text-v1")
    return rows


class Index:
    def __init__(self, graph, model="vn-embedding", benchmark=Path("output/kg/embedding_benchmark"),
                 v1=Path("output/kg/embedding_text/node_texts.jsonl"),
                 v2=Path("output/kg/embedding_text_v2/node_texts.jsonl")):
        self.graph, self.model = graph, model
        self.snapshot = (graph.source_hash, graph.graph_hash)
        self.ids = sorted(n.id for n in graph.nodes if n.label in UNIT_LABELS)
        self.pos = {n: i for i, n in enumerate(self.ids)}
        self.dirs = (benchmark / model, benchmark / "text-v2" / model)
        self.restored = []
        self.v1, self.x1, m1 = aligned_index(self.dirs[0], v1, self.ids, self.snapshot, "node-text-v1",
                                            restore=self._restore)
        self.v2, self.x2, m2 = aligned_index(self.dirs[1], v2, self.ids, self.snapshot, "node-text-v2")
        self.nb = OntologyNeighbourhood(graph, records=self.v2)
        c1, c2 = m1["config"], m2["config"]
        if (any(c1[k] != c2[k] for k in ("model_id", "revision", "query_prefix", "doc_prefix",
                                           "policy", "max_seq_length", "payload_budget", "overlap"))
                or (c1["model_id"], c1["doc_prefix"], c1["query_prefix"]) != MODELS[model]
                or self.x1.shape != self.x2.shape):
            raise ValueError("Incompatible v1 and v2 encoders")
        self.changed = {n for n in self.ids if self.v1[n]["embedding_text_hash"] != self.v2[n]["embedding_text_hash"]}
        if self.changed != {self.nb.parent[n] for n in self.ids if self.nb.labels[n] == "Clause"}:
            raise ValueError("Unexpected v1/v2 content differences")
        self.identity = dict(snapshot_id=self.snapshot[0], graph_hash=self.snapshot[1],
                             node_count=len(self.ids), dimension=self.x1.shape[1],
                             model=model, revision=c1["revision"], changed_articles=len(self.changed),
                             versions=[m["config"]["embedding_version"] for m in (m1, m2)],
                             manifests=[m["cache_key"] for m in (m1, m2)],
                             vector_hashes=[sha256(x.tobytes()).hexdigest() for x in (self.x1, self.x2)])

    def _restore(self, missing):
        """Rebuild missing bodies only from the original verified spans, then check manifest digests."""
        import warnings
        from .embedding_text import prepare_records
        self.restored = sorted(missing)
        warnings.warn(f"Missing v1 records, verifying against snapshot: {self.restored[:10]}", stacklevel=2)
        root = Path("output/preprocessed")
        rows = read_jsonl(root / "legal_chunks.jsonl")
        blocks = {p.name.split(".")[0]: {b["block_number"]: b["text"] for b in read(p)["clean_blocks"]}
                  for p in (root / "intermediate").glob("*.blocks.json")}
        return {r["node_id"]: r for r in prepare_records(self.graph, rows, blocks, "v1")
                if r["node_id"] in missing}

    @classmethod
    def load(cls, config):
        return cls(GraphPayload.from_dict(read("output/kg/structural_graph.json")), config.model)

    def queries(self, questions):
        ids = [q["question_id"] for q in questions]
        split = {q["split"] for q in questions}
        if (len(ids) != len(set(ids)) or split not in ({"dev"}, {"test"})
                or any((q["snapshot_id"], q["graph_hash"]) != self.snapshot for q in questions)):
            raise ValueError("Mixed or incompatible question set")
        arrays = []
        for i, folder in enumerate(self.dirs):
            if split == {"test"}:
                folder = folder.parent / "test" / self.model
            meta = read(folder / "results.json")
            order = read(folder / "query_ids.json")
            if (meta["question_set_hash"] != fingerprint(questions) or meta["split"] not in split
                    or meta["cache_key"] != self.identity["manifests"][i]
                    or len(order) != len(ids) or set(ids) != set(order)):
                raise ValueError(f"Stale question cache in {folder}")
            a = vectors(folder / "query_vectors.npy", len(ids), self.x1.shape[1])
            by_id = dict(zip(order, a))
            arrays.append(np.stack([by_id[n] for n in ids]))
        if not np.allclose(*arrays, atol=1e-5):
            raise ValueError("Query vectors disagree")
        return arrays[0]
