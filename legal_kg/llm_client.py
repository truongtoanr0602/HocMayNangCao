"""Gemini REST transport. Never persist credentials or put keys in URLs."""
from __future__ import annotations

from collections import deque
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
from threading import Lock
from time import monotonic, sleep
import urllib.error
import urllib.request

from .privacy_filter import sensitive

DEFAULT_MODEL = "gemini-3.1-flash-lite"
# The free tier allows 15 generations per minute. A sliding window keeps short bursts fast.
PER_MINUTE = 14
RETRY_WAITS = (2, 8, 20)
RETRY_SECONDS = 60  # no new attempt once this much time has passed
_window: deque = deque()
_window_lock = Lock()


class GeminiError(RuntimeError):
    pass


class GeminiUnavailable(GeminiError):
    """The service failed, not the question. `reason` selects the notice shown to the user."""
    def __init__(self, message, reason, *, code=None, retryable=False):
        super().__init__(message)
        self.reason, self.code, self.retryable = reason, code, retryable


def daily_quota(body):
    """True when a 429 body names a per-day limit, which waiting a few seconds cannot fix."""
    try:
        details = json.loads(body)["error"]["details"]
        return any("perday" in str(v.get("quotaId", "")).lower()
                   for item in details for v in item.get("violations", []))
    except (ValueError, KeyError, TypeError, AttributeError):
        return False


def pace():
    with _window_lock:
        now = monotonic()
        while _window and now - _window[0] >= 60:
            _window.popleft()
        if len(_window) >= PER_MINUTE:
            sleep(60 - (now - _window[0]))
            _window.popleft()
        _window.append(monotonic())


def config(path=Path(".env")):
    keys = ("GEMINI_API_KEY", "LEGALQA_API_KEY", "GOOGLE_API_KEY", "GEMINI_MODEL")
    values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, sep, value = line.partition("=")
            if sep and name.strip() in keys:
                values[name.strip()] = value.strip().strip("'\"")
    key = next((src[k] for src in (os.environ, values) for k in keys[:3] if src.get(k)), "")
    model = os.getenv("GEMINI_MODEL") or values.get("GEMINI_MODEL") or DEFAULT_MODEL
    return key, model


class Gemini:
    def __init__(self, settings, *, model=None, timeout=45):
        self._key, default = config()
        self.model = model or default
        if not self._key:
            raise GeminiError("Thiếu GEMINI_API_KEY trong .env hoặc môi trường.")
        if not re.fullmatch(r"gemini-[a-zA-Z0-9._-]+", self.model):
            raise GeminiError("Invalid GEMINI_MODEL")
        self.settings, self.timeout = settings, timeout
        self.calls = []

    def _post(self, method, body):
        """Retry temporary failures a few times. Other errors surface immediately."""
        start = monotonic()
        for wait in (*RETRY_WAITS, None):
            if method == "generateContent":
                pace()
            try:
                return self._send(method, body)
            except GeminiUnavailable as exc:
                if not exc.retryable or wait is None or monotonic() - start > RETRY_SECONDS:
                    raise
            sleep(wait)

    def _send(self, method, body):
        """Exactly one HTTP request."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:{method}"
        req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode(),
                                    headers={"Content-Type": "application/json"})
        req.add_unredirected_header("x-goog-api-key", self._key)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            message = f"Gemini {method} HTTP {exc.code}. Kiểm tra model, API key và hạn mức."
            if exc.code == 429:
                try:
                    daily = daily_quota(exc.read())
                except (OSError, ValueError, AttributeError, KeyError):
                    daily = False
                raise GeminiUnavailable(message, "SERVICE_QUOTA" if daily else "SERVICE_BUSY",
                                        code=429, retryable=not daily) from None
            if exc.code >= 500:
                raise GeminiUnavailable(message, "SERVICE_BUSY", code=exc.code, retryable=True) from None
            raise GeminiUnavailable(message, "SERVICE_CONFIG", code=exc.code) from None
        except (OSError, ValueError, HTTPException) as exc:
            raise GeminiUnavailable(f"Gemini {method} failed ({type(exc).__name__})", "SERVICE_BUSY",
                                    retryable=True) from None

    def ask(self, stage, instruction, payload, schema):
        serialized = json.dumps(payload, ensure_ascii=False)
        if sensitive(payload) or self._key in serialized or self._key in instruction:
            raise GeminiError("Đã chặn dữ liệu nhạy cảm trước khi gửi.")
        request = {
            "systemInstruction": {"parts": [{"text": instruction}]},
            "contents": [{"role": "user", "parts": [{"text": serialized}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema,
                                 "maxOutputTokens": self.settings.output_tokens, "temperature": 0.0},
        }
        count = self._post("countTokens", {"generateContentRequest": {"model": "models/" + self.model, **request}})
        if (not isinstance(count, dict) or type(count.get("totalTokens")) is not int
                or not 0 <= count["totalTokens"] <= self.settings.input_tokens):
            raise GeminiError("Vượt ngân sách token. Giảm --max-chars và kiểm tra lại context.")
        response = self._post("generateContent", request)
        if not isinstance(response, dict):
            raise GeminiError("Phản hồi Gemini không hợp lệ.")
        usage = response.get("usageMetadata")
        keys = ("promptTokenCount", "candidatesTokenCount", "totalTokenCount", "thoughtsTokenCount")
        self.calls.append({"stage": stage, "model": self.model, "input_tokens": count["totalTokens"],
                           "usage": {k: usage[k] for k in keys if isinstance(usage, dict)
                                     and type(usage.get(k)) is int}})
        try:
            candidate = response["candidates"][0]
            if candidate["finishReason"] != "STOP":
                return None
            raw = "".join(p["text"] for p in candidate["content"]["parts"] if not p.get("thought"))
            if self._key in raw:
                raise GeminiError("Phản hồi có dữ liệu cần bảo vệ.")
            return json.loads(raw)
        except (KeyError, ValueError, IndexError, TypeError, AttributeError):
            return None
