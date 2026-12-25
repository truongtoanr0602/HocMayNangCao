import importlib.util
import json
from pathlib import Path
import zipfile

import pytest

from legal_kg.models import fingerprint

SCRIPT = Path(__file__).resolve().parents[1] / "evaluation" / "build_encode_bundle.py"
spec = importlib.util.spec_from_file_location("build_encode_bundle", SCRIPT)
bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


@pytest.fixture
def root(tmp_path):
    (tmp_path / "legal_kg").mkdir()
    for name in ("a.py", "b.py"):
        (tmp_path / "legal_kg" / name).write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "output/kg").mkdir(parents=True)
    (tmp_path / bundle.GRAPH).write_text(json.dumps({"source_hash": "s", "graph_hash": "g"}), encoding="utf-8")
    for corpus in bundle.CORPORA:
        write_jsonl(tmp_path / corpus, [{"node_id": "n", "snapshot_id": "s", "graph_hash": "g"}])
    questions = {"dev": [{"question_id": "q1"}], "test": [{"question_id": "q2"}, {"question_id": "q3"}]}
    for split, path in bundle.QUESTIONS.items():
        write_jsonl(tmp_path / path, questions[split])
    (tmp_path / bundle.SUMMARY).write_text(json.dumps(
        {f"{s}_question_hash": fingerprint(q) for s, q in questions.items()}), encoding="utf-8")
    return tmp_path


def test_bundle_holds_package_questions_and_both_corpora(root, tmp_path, monkeypatch):
    assert bundle.check_inputs(root) == {"dev": {"questions": 1, "hash": fingerprint([{"question_id": "q1"}])},
                                         "test": {"questions": 2, "hash": fingerprint([{"question_id": "q2"},
                                                                                       {"question_id": "q3"}])}}
    monkeypatch.setattr(bundle, "ROOT", root)
    output = tmp_path / "bundle.zip"
    bundle.main(["--output", str(output)])
    assert sorted(zipfile.ZipFile(output).namelist()) == sorted([
        "legal_kg/a.py", "legal_kg/b.py", "evaluation/dev.jsonl", "evaluation/test.jsonl",
        "output/kg/embedding_text/node_texts.jsonl", "output/kg/embedding_text_v2/node_texts.jsonl"])


def test_questions_not_rebuilt_into_summary_are_refused(root):
    write_jsonl(root / bundle.QUESTIONS["dev"], [{"question_id": "changed"}])
    with pytest.raises(SystemExit, match="build_questions"):
        bundle.check_inputs(root)


def test_node_texts_from_another_snapshot_are_refused(root):
    write_jsonl(root / bundle.CORPORA[1], [{"node_id": "n", "snapshot_id": "other", "graph_hash": "g"}])
    with pytest.raises(SystemExit, match="embedding_text_v2"):
        bundle.check_inputs(root)
