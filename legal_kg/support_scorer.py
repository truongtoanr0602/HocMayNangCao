"""Offline relevance screening. These scores are not probabilities of entailment."""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations
import math
import re

STOP = set("có được không là thì và hay của cho khi nào bao nhiêu mấy ra sao như thế nào trong với về tôi các này những một gì nếu từ phải theo việc thể sẽ".split())
WORDS = re.compile(r"[^\W_]+", re.UNICODE)
SYNONYMS = (("phải mổ", "phẫu thuật"), ("mổ", "phẫu thuật"), ("chồng", "lao động nam"),
            ("bhxh", "bảo hiểm xã hội"), ("hđlđ", "hợp đồng lao động"), ("nlđ", "người lao động"),
            ("tiền mỗi ngày", "trợ cấp một ngày"), ("hàng năm", "hằng năm"))
VERSION = re.compile(r"(?:luật|bllđ|nghị định|thông tư|nđ\b|bhxh|bộ luật)[^.,;?\n]{0,48}?\b((?:19|20)\d{2})\b", re.I)
UNIT = re.compile(r"\b(\d+)\s*(ngày|tháng|tuần|giờ|năm|phút)\b", re.I)


@lru_cache(maxsize=8192)
def features(text):
    lowered = text.lower()
    for old, new in SYNONYMS:
        lowered = lowered.replace(old, new)
    words = WORDS.findall(lowered)
    return frozenset([w for w in words if w not in STOP] +
                     [a + " " + b for a, b in zip(words, words[1:]) if a not in STOP or b not in STOP])


def version_ok(question, source):
    years = set(VERSION.findall(question))
    return not years or bool(years & set(re.findall(r"\b(?:19|20)\d{2}\b", source["document"])))


def relevance(issue, text):
    """Length-normalized similarity with a separate signal for the requested unit."""
    body = features(text)
    if not body:
        return 0.0
    def overlap(words):
        return len(words & body) / math.sqrt(max(1, len(words)) * max(len(words), len(body) ** .62))
    local, global_ = features(issue["text"]), features(issue["facts"])
    if not local & body:
        return 0.0
    score = .65 * overlap(local) + .35 * overlap(global_)
    part = issue["text"].lower()
    asked = re.search(r"(?:bao nhiêu|mấy)\s+(ngày|tháng|tuần|giờ|năm|phút)", part)
    if asked:
        score *= 1.15 if any(u.lower() == asked[1] for _, u in UNIT.findall(text)) else .3
    if re.search(r"mỗi ngày|một ngày", part) and re.search(r"tiền|tính|mức", part):
        score *= 1.4 if re.search(r"(một|mỗi) ngày.{0,200}(tính|chia|bằng)", text, re.I) else .25
    return min(1., score)


@lru_cache(maxsize=8192)
def passages(text):
    return tuple(s.strip() for s in re.split(r"\n+|(?<=[.!?])\s+(?=[A-ZÀ-Ỹ])", text)
                 if len(s.strip()) > 8 and not re.match(r"^Điều \d+[a-z]?\.", s))


def best_passage(issue, text):
    return max(((relevance(issue, p), p) for p in passages(text)), default=(0., ""))


def support_sets(issue, sources, max_pairs=5):
    """Score all singleton sources, then a bounded number of complementary pairs."""
    singles = []
    for key, source in sources.items():
        if not version_ok(issue["facts"], source) or source.get("conflict"):
            continue
        score, quote = best_passage(issue, source["body"])
        if score > 0:
            singles.append({"ids": [key], "score": score, "quotes": [quote]})
    singles.sort(key=lambda x: -x["score"])
    pairs = []
    if max_pairs:
        words = features(issue["text"])
        for a, b in combinations(singles, 2):
            # Only combine provisions within the same article. Shared vocabulary
            # alone is too weak to connect separate legal contexts.
            node_a, node_b = (sources[s["ids"][0]]["node_id"] for s in (a, b))
            if (node_a.split("/clause-")[0] != node_b.split("/clause-")[0]
                    or b["score"] < .5 * a["score"]):
                continue
            left, right = a["quotes"][0], b["quotes"][0]
            x, y = words & features(left), words & features(right)
            if x <= y or y <= x:
                continue
            quotes = [left, right]
            score = relevance(issue, "\n".join(quotes))
            if score > a["score"]:
                pairs.append({"ids": a["ids"] + b["ids"], "score": score, "quotes": quotes})
            if len(pairs) == max_pairs:
                break
    return sorted(singles + pairs, key=lambda x: -x["score"])
