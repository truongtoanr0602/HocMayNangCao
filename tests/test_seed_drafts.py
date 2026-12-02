import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "evaluation"))
import build_questions  # noqa: E402

spec = importlib.util.spec_from_file_location("seeds_draft", ROOT / "evaluation" / "seeds_draft.py")
seeds_draft = importlib.util.module_from_spec(spec)
spec.loader.exec_module(seeds_draft)


def test_only_confirmed_drafts_join_after_every_team_seed():
    team = len(build_questions.SEEDS)
    draft = ("draft", *seeds_draft.DRAFTS[0][1:])
    rows = build_questions.seed_rows([draft, ("confirmed", *draft[1:]), ("rejected", *draft[1:])])
    assert len(rows) == team + 1
    assert {row[-1] for row in rows[:team]} == {"team"} and rows[-1][-1] == "llm_draft_confirmed"
    assert rows[-1][:5] == draft[1:]
    with pytest.raises(ValueError):
        build_questions.seed_rows([("approved", *draft[1:])])


def test_drafts_are_well_formed():
    assert len(seeds_draft.DRAFTS) >= 35
    for status, split, kind, question, refs, rubric in seeds_draft.DRAFTS:
        assert status in {"draft", "confirmed", "rejected"} and split in {"dev", "test"}
        assert kind in {"natural", "direct", "multi", "unanswerable"} and question.strip() and rubric.strip()
        assert (kind == "unanswerable") == (refs == []) and (kind != "multi" or len(refs) >= 2)
        assert all(len(ref) == 5 and ref[4].strip() for ref in refs)
