"""Gemini REST transport. Never persist credentials or put keys in URLs."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import urllib.error
import urllib.request

from .privacy_filter import sensitive

DEFAULT_MODEL = "gemini-3.1-flash-lite"


class GeminiError(RuntimeError):
    pass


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
    def __init__(self, settings, *, model=None, timeout=90):
        self._key, default = config()
        self.model = model or default
        if not self._key:
            raise GeminiError("Thiếu GEMINI_API_KEY trong .env hoặc môi trường.")
        if not re.fullmatch(r"gemini-[a-zA-Z0-9._-]+", self.model):
            raise GeminiError("Invalid GEMINI_MODEL")
        self.settings, self.timeout = settings, timeout
        self.calls = []

    def _post(self, method, body):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:{method}"
        req = urllib.request.Request(url, data=json.dumps(body, ensure_ascii=False).encode(),
                                    headers={"Content-Type": "application/json"})
        req.add_unredirected_header("x-goog-api-key", self._key)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            raise GeminiError(f"Gemini {method} HTTP {exc.code}. Kiểm tra model, API key và hạn mức.") from None
        except (OSError, ValueError) as exc:
            raise GeminiError(f"Gemini {method} failed ({type(exc).__name__})") from None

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
