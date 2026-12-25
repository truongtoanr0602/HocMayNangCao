"""Temporary Gemini failures are retried, paced and reported as service problems."""
import io
import json
import urllib.error
import urllib.request

import pytest

from evaluation.study import SAMPLE, dev, dev30
from legal_kg import llm_client
from legal_kg.answer_formatter import SERVICE, stopped
from legal_kg.llm_client import Gemini, GeminiError, GeminiUnavailable
from legal_kg.privacy_filter import UNSAFE
from legal_kg.qa_index import Settings
from legal_kg.security_guard import prepare


class Reply(io.BytesIO):
    pass


def http(code, body=b"{}"):
    return urllib.error.HTTPError("https://example.invalid", code, "error", {}, io.BytesIO(body))


DAILY = json.dumps({"error": {"details": [{"violations": [
    {"quotaId": "GenerateRequestsPerDayPerProjectPerModel-FreeTier"}]}]}}).encode()


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "demo-secret")
    llm_client._window.clear()
    result = Gemini(Settings())
    result.sent, result.slept = [], []
    monkeypatch.setattr(llm_client, "sleep", result.slept.append)

    def answers(*items):
        queue = iter(items)

        def urlopen(req, timeout):
            result.sent.append(req.full_url)
            item = next(queue)
            if isinstance(item, Exception):
                raise item
            return Reply(json.dumps(item).encode())
        monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    result.answers = answers
    yield result
    llm_client._window.clear()


@pytest.mark.parametrize("error", [http(503), http(429), TimeoutError(), urllib.error.URLError("down")])
def test_temporary_failures_are_retried(client, error):
    client.answers(error, {"ok": True})
    assert client._post("generateContent", {}) == {"ok": True}
    assert len(client.sent) == 2 and client.slept == [2]


def test_retries_are_bounded(client):
    client.answers(*[http(503) for _ in range(10)])
    with pytest.raises(GeminiUnavailable) as error:
        client._post("generateContent", {})
    assert len(client.sent) == 4 and error.value.reason == "SERVICE_BUSY"
    assert "demo-secret" not in str(error.value)


@pytest.mark.parametrize("error,reason", [(http(400), "SERVICE_CONFIG"), (http(403), "SERVICE_CONFIG"),
                                          (http(404), "SERVICE_CONFIG"), (http(429, DAILY), "SERVICE_QUOTA")])
def test_permanent_failures_are_not_retried(client, error, reason):
    client.answers(error)
    with pytest.raises(GeminiUnavailable) as raised:
        client._post("generateContent", {})
    assert raised.value.reason == reason and len(client.sent) == 1 and not client.slept


def test_only_generations_above_the_minute_limit_wait(client, monkeypatch):
    monkeypatch.setattr(llm_client, "monotonic", lambda: 100.)
    client.answers(*[{} for _ in range(40)])
    for _ in range(llm_client.PER_MINUTE):
        client._post("countTokens", {})
        client._post("generateContent", {})
    assert not client.slept
    client._post("generateContent", {})
    assert client.slept == [60]


def test_service_failure_closes_without_blaming_the_question(client):
    client.answers(*[http(503) for _ in range(10)])
    guard = prepare("Tôi muốn hỏi về nghỉ phép năm", client).guard
    out = stopped(guard.action, guard.category)
    assert guard.stopped and out["status"] == "blocked" and not out["claims"] and out["privacy"] == "ERROR"
    assert out["status_code"] == "SERVICE_UNAVAILABLE" and out["text"] == SERVICE["SERVICE_BUSY"]


def test_sensitive_input_keeps_the_privacy_notice(client):
    with pytest.raises(GeminiError) as error:
        client.ask("test", "", {"text": "Email a@example.invalid"}, {})
    assert not isinstance(error.value, GeminiUnavailable) and not client.sent
    assert stopped("ERROR", "UNAUTHORIZED_ACCESS")["text"] == UNSAFE
    assert stopped("BLOCK", "SERVICE_BUSY")["status_code"] == "SECURITY_BLOCKED"


def test_dev30_sample_is_fixed_and_representative():
    rows = {q["question_id"]: q for q in dev()}
    chosen = dev30.select(list(rows.values()))
    assert chosen == dev30.select(list(rows.values())[::-1])
    assert len(set(chosen)) == 30 and tuple(chosen[:10]) == SAMPLE
    assert sum(not rows[k]["answerable"] for k in chosen) == 4
