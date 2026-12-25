"""Reproducible, offline-first experiments for the fixed LegalQA corpus."""
import json
from pathlib import Path

from legal_kg.models import fingerprint
from legal_kg.qa_index import VARIANTS
from legal_kg.retrieval_eval import read_jsonl

ROOT = Path("output/kg/study")
CURRENT = ROOT / "current"
DEV = Path("evaluation/dev.jsonl")
BASE = ROOT / "dev"
SAMPLE = ("q001", "q006", "q044", "q026", "q120", "q034", "q132", "q135", "q141", "q155")
CASES = Path("evaluation/study/calibration.jsonl")


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, allow_nan=False, indent=2) + "\n", encoding="utf8")
    tmp.replace(path)


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def dev():
    rows = read_jsonl(DEV)
    if fingerprint(rows) != read("evaluation/frozen_config.json")["dev_question_hash"]:
        raise ValueError("Only the locked DEV corpus is permitted for this experiment")
    return rows
