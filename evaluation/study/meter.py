"""Persistent, pessimistic cost reservations. No user or model text in the ledger."""
from collections import Counter
from contextlib import closing
import sqlite3
import json
import urllib.error
from threading import Event, Lock
from time import monotonic
from time import perf_counter, sleep

from legal_kg.llm_client import Gemini, GeminiError
from legal_kg.models import fingerprint

MODEL = "gemini-3.1-flash-lite"
# Standard text, $0.25 input and $1.50 output per million tokens.
UNITS = 4_000_000


class BudgetStop(GeminiError):
    pass


class QuotaStop(RuntimeError):
    pass


_quota_stop = Event()
_rate_lock = Lock()
_next_allowed = 0.


def _pace(delay=4.5):
    global _next_allowed
    with _rate_lock:
        if _quota_stop.is_set():
            raise QuotaStop("Quota exhausted. Resume later.")
        sleep(max(0,_next_allowed-monotonic()))
        _next_allowed = monotonic()+delay


class Meter:
    def __init__(self, path, usd):
        if not 0 < usd <= 1:
            raise ValueError("Expected 0 < USD cap <= 1")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.limit = int(usd * UNITS)
        with closing(self.connect()) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS calls (
                id INTEGER PRIMARY KEY, task TEXT, stage TEXT, units INTEGER, state TEXT,
                input INTEGER DEFAULT 0, output INTEGER DEFAULT 0, ms INTEGER DEFAULT 0)""")

    def connect(self):
        return sqlite3.connect(self.path, isolation_level=None, timeout=15)

    def reserve(self, task, stage, max_input, max_output):
        if any(type(value) is not int or value<1 for value in (max_input,max_output)):
            raise ValueError("Invalid token cap")
        units = max_input + 6 * max_output
        with closing(self.connect()) as db:
            db.execute("BEGIN IMMEDIATE")
            spent = db.execute("SELECT coalesce(sum(units),0) FROM calls").fetchone()[0]
            if spent + units > self.limit:
                raise BudgetStop("Estimated budget would be exceeded")
            row = db.execute("INSERT INTO calls(task,stage,units,state) VALUES(?,?,?,'reserved')",
                             (task, stage, units))
            db.commit()
            return row.lastrowid

    def settle(self, row, meta, counted, elapsed):
        # On transport failure or unknown usage, keep the entire reservation charged.
        valid = isinstance(meta, dict) and type(meta.get("totalTokenCount")) is int
        if valid:
            inp = max(counted, meta.get("promptTokenCount", 0))
            out = max(0, meta["totalTokenCount"] - meta.get("promptTokenCount", counted),
                      meta.get("candidatesTokenCount", 0) + meta.get("thoughtsTokenCount", 0))
        with closing(self.connect()) as db:
            if valid:
                db.execute("UPDATE calls SET state='ok', units=?,input=?,output=?,ms=? WHERE id=?",
                           (inp+6*out, inp, out, elapsed, row))
            else:
                db.execute("UPDATE calls SET state='unknown',ms=? WHERE id=?", (elapsed, row))

    def summary(self):
        with closing(self.connect()) as db:
            rows = db.execute("SELECT task,stage,units,state,input,output,ms FROM calls").fetchall()
        return {"limit_usd": self.limit/UNITS, "estimated_usd_with_reservations": sum(r[2] for r in rows)/UNITS,
                "requests": len(rows), "by_stage": dict(Counter(r[1] for r in rows)),
                "states": dict(Counter(r[3] for r in rows)), "input": sum(r[4] for r in rows),
                "output_including_thinking": sum(r[5] for r in rows)}


class MeasuredGemini(Gemini):
    """Bounded retries on rate limiting. No replay of an ambiguous billed timeout."""
    def __init__(self, cfg, meter):
        super().__init__(cfg, model=MODEL, timeout=45)
        self.meter, self.task = meter, ""
        self.timings = []
        self.count_cache = {}

    def ask(self, stage, instruction, payload, schema):
        self.stage = stage
        self.counted = 0
        t = perf_counter()
        state = "error"
        try:
            reply = super().ask(stage, instruction, payload, schema)
            state = "ok" if reply is not None else "invalid"
            return reply
        finally:
            self.timings.append({"stage": stage, "ms": round((perf_counter()-t)*1000), "state":state})

    def _post(self, method, body):
        for attempt in range(3):
            if method=="generateContent":
                _pace()
            try:
                return self._once(method,body)
            except BudgetStop:
                _quota_stop.set()
                raise QuotaStop("Cost limit reached")
            except GeminiError as exc:
                cause = exc.__context__
                code = cause.code if isinstance(cause,urllib.error.HTTPError) else None
                print(self.task,method,code or type(cause).__name__,flush=True)
                if code != 429:
                    if code in (401,403):
                        _quota_stop.set()
                        raise QuotaStop("Check API credentials or access") from None
                    raise
                try:
                    details = json.loads(cause.read()).get("error",{}).get("details",[])
                except (ValueError,OSError):
                    details = []
                daily = any("perday" in str(v.get("quotaId","")).lower()
                            for item in details for v in item.get("violations",[]))
                if daily or attempt==2:
                    _quota_stop.set()
                    raise QuotaStop("Daily quota reached" if daily else "Rate limited after backoff") from None
                sleep(35*(attempt+1))

    def _once(self, method, body):
        if method == "countTokens":
            key = fingerprint(body)
            if key not in self.count_cache:
                try:
                    answer = super()._post(method, body)
                except GeminiError as error:
                    if not any(t in str(error) for t in ("URLError", "TimeoutError", "HTTP 5",
                                                         "RemoteDisconnected","ConnectionResetError")):
                        raise
                    sleep(1)
                    answer = super()._post(method, body)
                self.count_cache[key] = answer
            answer = self.count_cache[key]
            self.counted = answer.get("totalTokens", 0) if isinstance(answer, dict) else 0
            return answer
        row = self.meter.reserve(self.task, self.stage, self.settings.input_tokens, self.settings.output_tokens)
        response = None
        t = perf_counter()
        try:
            response = super()._post(method, body)
            return response
        finally:
            usage = response.get("usageMetadata") if isinstance(response, dict) else None
            self.meter.settle(row, usage, self.counted, round((perf_counter()-t)*1000))
