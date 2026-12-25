"""Thirty fixed DEV questions x P1 and P2 on the free Gemini tier. Resumable. No AI grading."""
import argparse
import hashlib

from legal_kg.qa_index import Index, Settings
from . import ROOT, SAMPLE, VARIANTS, dev, fingerprint, read, save
from .meter import Meter, QuotaStop
from .pilot import experiment, experiment_manifest

OUT = ROOT / "dev30"
SIZE = 30
# Two pipelines with one repaired draft each, plus a few retries.
WORST_PAIR = 20


def select(questions):
    """Keep the earlier ten, then fill by hash order while matching DEV's unanswerable share."""
    rows = {q["question_id"]: q for q in questions}
    chosen = list(SAMPLE)
    refuse = round(SIZE * sum(not q["answerable"] for q in questions) / len(questions))
    quota = {False: refuse, True: SIZE - refuse}
    for key in chosen:
        quota[rows[key]["answerable"]] -= 1
    for key in sorted(rows, key=lambda k: hashlib.sha256(k.encode()).hexdigest()):
        if key not in chosen and quota[rows[key]["answerable"]] > 0:
            quota[rows[key]["answerable"]] -= 1
            chosen.append(key)
    if len(chosen) != SIZE:
        raise ValueError("Unexpected sample size")
    return chosen


class SavedEncoder:
    """Stored DEV vectors, loading the model only when the guard changed the question."""
    def __init__(self, index, cfg, questions, vectors):
        self.index, self.cfg, self.live = index, cfg, None
        self.saved = {q["question"]: v for q, v in zip(questions, vectors, strict=True)}

    def encode(self, question):
        if question in self.saved:
            return self.saved[question]
        if self.live is None:
            from legal_kg.ask import Retriever
            self.live = Retriever(self.cfg.model, self.index.dirs[0].parent, "cpu")
            if self.live.snapshot != self.index.snapshot:
                raise ValueError("Incompatible live encoder")
        return self.live.encode(question)


def run(limit, only=None, name="dev30"):
    root = ROOT / name
    cfg, questions = Settings.load(), dev()
    index = Index.load(cfg)
    vectors = index.queries(questions)
    chosen = select(questions)
    manifest = dict(experiment_manifest(index, cfg, questions, real=True), sample=chosen)
    path = root / "manifest.json"
    if path.exists() and fingerprint(read(path)) != fingerprint(manifest):
        raise ValueError("Cannot mix different experiments")
    save(path, manifest)
    meter = Meter(root / "budget.sqlite", 1)
    start = meter.summary()["requests"]
    encoder = SavedEncoder(index, cfg, questions, vectors)
    rows = {q["question_id"]: (q, v) for q, v in zip(questions, vectors, strict=True)}
    try:
        for n, key in enumerate(chosen[:only], 1):
            used = meter.summary()["requests"] - start
            if used + WORST_PAIR > limit:
                print("Request limit reached. Resume later.", flush=True)
                break
            print(f"[{n}/{SIZE}] {key} · {used} requests", flush=True)
            try:
                experiment(index, cfg, *rows[key], root, meter, False, True, encoder=encoder)
            except QuotaStop as exc:
                print(exc, flush=True)
                break
            except ValueError as exc:
                print(key, "skipped:", exc, flush=True)
    finally:
        save(root / "usage.json", meter.summary())
        done = sum((root / v / (k + ".json")).exists() for v in VARIANTS for k in chosen)
        print("answers", done, meter.summary(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--real", action="store_true", required=True)
    parser.add_argument("--max-requests", type=int, required=True)
    parser.add_argument("--only", type=int, help="Stop after the first N questions")
    parser.add_argument("--name", default="dev30", choices=("dev30", "dev30_number_check"),
                        help="Result folder. Each code version keeps its own answers")
    args = parser.parse_args()
    run(args.max_requests, args.only, args.name)
