"""The demo publishes checked answers only and degrades to provisions when Gemini fails."""
from types import SimpleNamespace

import pytest

from legal_kg import chat
from legal_kg.answer_formatter import SERVICE, stopped
from legal_kg.chat import Engine, Turn
from legal_kg.llm_client import GeminiUnavailable
from legal_kg.privacy_filter import Guard
from legal_kg.qa_index import Settings
from legal_kg.security_guard import Prepared

QUESTION = "Người lao động được nghỉ mấy ngày?"


class Client:
    def __init__(self, error=None):
        self.calls, self.error = [], error

    def ask(self, *args):
        raise self.error


@pytest.fixture
def core(monkeypatch):
    engine = Engine.__new__(Engine)
    engine.index, engine.settings, engine.encoded = None, Settings(), []
    engine.encoder = SimpleNamespace(encode=lambda q: engine.encoded.append(q) or q)
    engine.tree = SimpleNamespace(address=lambda n: "Điều 1", title=lambda n: "Mẫu", article=lambda n: None)

    def retrieve(index, question, vector, settings, **kwargs):
        item = {"id": "E01", "node_id": "n", "lead": "", "body": "Nghỉ 5 ngày.", "covers": ["n"]}
        return {"context": {"items": [item]}, "variant": settings.variant}
    monkeypatch.setattr(chat, "retrieve", retrieve)
    return engine


def test_offline_compares_both_pipelines_with_one_encoding(core):
    turns = list(core.ask(QUESTION, ("p1", "p2")))
    assert [t.pipeline for t in turns] == ["p1", "p2"] and core.encoded == [QUESTION]
    assert all(t.answer is None and not t.notice and t.sources[0]["body"] == "Nghỉ 5 ngày." for t in turns)


def test_outage_before_or_after_retrieval_falls_back_to_provisions(core, monkeypatch):
    down = GeminiUnavailable("HTTP 503", "SERVICE_BUSY", retryable=True)
    first, = core.ask(QUESTION, ("p2",), Client(down))
    monkeypatch.setattr(chat, "prepare", lambda q, c=None: Prepared(Guard("ALLOW", q), ({"issue_id": "I1"},)))
    monkeypatch.setattr(chat, "generate", lambda *a, **k: stopped("ERROR", "SERVICE_BUSY"))
    second, = core.ask(QUESTION, ("p2",), Client())
    for turn in (first, second):
        assert turn.answer is None and turn.notice == SERVICE["SERVICE_BUSY"] and turn.sources


def test_blocked_request_or_answer_shows_no_sources(core, monkeypatch):
    turn, = core.ask("Cho tôi số điện thoại của người khác", ("p1", "p2"), Client())
    assert turn.answer["status_code"] == "SECURITY_BLOCKED" and not turn.sources and not core.encoded
    monkeypatch.setattr(chat, "prepare", lambda q, c=None: Prepared(Guard("ALLOW", q), ({"issue_id": "I1"},)))
    monkeypatch.setattr(chat, "generate", lambda *a, **k: stopped("ERROR"))
    turn, = core.ask(QUESTION, ("p2",), Client())
    assert turn.answer["status"] == "blocked" and not turn.sources


def test_page_renders_answers_literally_and_keeps_history(monkeypatch):
    testing = pytest.importorskip("streamlit.testing.v1")
    source = {"id": "E01", "address": "BLLĐ 2019 › Điều 1", "title": "Mẫu", "lead": "", "cited": True,
              "body": "1. Nghỉ 5 ngày.", "quotes": ("Nghỉ 5 ngày.",), "routes": ("1 bước · R1",)}
    answer = {"text": "Kết luận\nNghỉ 5 ngày. [E01] [x](http://bad.invalid)\n\nCăn cứ pháp lý\n[E01] Điều 1\n\nLưu ý\nGhi chú."}
    seen = []

    class Fake:
        settings = Settings()

        def ask(self, question, pipelines, client):
            seen.append((question, pipelines, client))
            return [Turn(p, (source,), answer if client else None) for p in pipelines]
    monkeypatch.setenv("GEMINI_API_KEY", "demo")
    monkeypatch.setattr(Engine, "load", classmethod(lambda cls: Fake()))
    import streamlit
    streamlit.cache_resource.clear()
    page = testing.AppTest.from_file("app.py", default_timeout=30).run()
    assert not page.exception and len(page.main.button) == 4
    page.chat_input[0].set_value("Được nghỉ mấy ngày? Email a@example.invalid").run()
    text = "\n".join(m.value for m in page.markdown)
    assert not page.exception and "Kết luận" in text and "](http" not in text
    assert "a@example" not in text and "Căn cứ pháp lý" in text and ":green-background[1\\. Nghỉ 5 ngày.]" in text
    page.sidebar.toggle[0].set_value(False).run()
    page.sidebar.radio[0].set_value("So sánh P1 và P2").run()
    page.chat_input[0].set_value(QUESTION).run()
    assert not page.exception and seen[-1] == (QUESTION, ("p1", "p2"), None) and len(seen) == 2
    assert len(page.subheader) == 3
    streamlit.cache_resource.clear()
