"""Show a retrieval query on the KG tree: which nodes were returned, where they sit, and why.

Used by ``legal_kg.ask --html`` (self-contained HTML, no Neo4j needed) and ``--cypher``
(a query to paste into Neo4j Browser, which draws the same subgraph from the loaded snapshot).
"""
from __future__ import annotations

from collections import defaultdict
import html
import json

from .models import GraphPayload

SEMANTIC = ("REFERS_TO", "GUIDES", "DETAILS")
LABEL_NAMES = {"LegalDocument": "Văn bản", "Part": "Phần", "Chapter": "Chương", "Section": "Mục",
               "Article": "Điều", "Clause": "Khoản", "Point": "Điểm", "Appendix": "Phụ lục", "Table": "Bảng"}
EDGE_NAMES = {"REFERS_TO": "dẫn chiếu", "GUIDES": "hướng dẫn", "DETAILS": "quy định chi tiết"}
STEP_NAMES = {**EDGE_NAMES, "PARENT_ARTICLE": "Điều cha"}
SOURCE_NAMES = {"dense": "vector", "KG": "mở rộng KG", "router": "router"}


class KGTree:
    """Structural parents/children and semantic edges (with their first evidence quote)."""

    def __init__(self, graph: GraphPayload):
        self.nodes = {n.id: n for n in graph.nodes if n.label != "Chunk"}
        self.parent, self.children = {}, defaultdict(list)
        self.semantic = defaultdict(list)
        for e in graph.edges:
            if e.type == "CONTAINS" and e.source in self.nodes and e.target in self.nodes:
                self.parent[e.target] = e.source
                self.children[e.source].append(e.target)
            elif e.type in SEMANTIC:
                quotes = json.loads(e.properties.get("evidence_json") or "[]")
                quote = quotes[0]["quote"] if quotes else ""
                self.semantic[e.source].append((e.type, "out", e.target, quote))
                self.semantic[e.target].append((e.type, "in", e.source, quote))

    def path(self, node: str) -> list[str]:
        chain = [node]
        while chain[-1] in self.parent:
            chain.append(self.parent[chain[-1]])
        return chain[::-1]

    def name(self, node: str) -> str:
        n = self.nodes[node]
        if n.label == "LegalDocument":
            return n.properties.get("short_title") or n.properties.get("title", node)
        return f"{LABEL_NAMES.get(n.label, n.label)} {n.properties.get('number', '')}".strip()

    def title(self, node: str) -> str:
        n = self.nodes[node]
        if n.label == "LegalDocument":
            return n.properties.get("title", "")
        text = " ".join(str(n.properties.get("title", "")).split())
        return text if n.label in ("Chapter", "Section", "Article", "Part", "Appendix") else ""

    def address(self, node: str) -> str:
        return " › ".join(self.name(p) for p in self.path(node) if self.nodes[p].label not in ("Chapter", "Section", "Part"))

    def article(self, node: str) -> str | None:
        return next((p for p in reversed(self.path(node)[:-1]) if self.nodes[p].label == "Article"), None)


def explain(node: str, source: str, seeds: list[str], tree: KGTree, provenance: dict | None = None) -> str:
    """Why a node is in the result: its dense rank, the KG step that added it, or the router.

    With k-hop ``provenance`` the whole chain is shown, e.g.
    "hạt #2 → dẫn chiếu BLLĐ 2019 › Điều 98 ← hướng dẫn · hop 2" (← : the other node points here).
    """
    if source == "router":
        return "router: địa chỉ Điều/Khoản/Điểm ghi rõ trong câu hỏi"
    if source != "KG":
        return ""
    if provenance and node in provenance and provenance[node].get("rule"):
        from .ontology import RULES
        rules, current = [], node
        while provenance[current]["parent"] is not None:
            rules.append(f"{provenance[current]['rule']} {RULES[provenance[current]['rule']].name}")
            current = provenance[current]["parent"]
        return (f"hạt #{provenance[node]['seed'] + 1} → " + " → ".join(reversed(rules))
                + f" · hop {provenance[node]['hop']}: {provenance[node]['conclusion']}")
    if provenance and node in provenance:
        chain, current = [], node
        while provenance[current]["parent"] is not None:
            chain.append(current)
            current = provenance[current]["parent"]
        text = f"hạt #{provenance[node]['seed'] + 1}"
        for i, step_node in enumerate(reversed(chain)):
            step = provenance[step_node]
            arrow = "←" if step["direction"] == "in" else "→"
            text += f" {arrow} {STEP_NAMES.get(step['rel'], step['rel'])}"
            if i < len(chain) - 1:
                text += f" {tree.address(step_node)}"
        return f"{text} · hop {provenance[node]['hop']}"
    for i, seed in enumerate(seeds, 1):
        if tree.article(seed) == node:
            return f"Điều cha của hạt #{i}"
        for kind, direction, other, _ in tree.semantic[seed]:
            if other == node:
                arrow = "→" if direction == "out" else "←"
                return f"hạt #{i} {arrow} {EDGE_NAMES[kind]}"
    return "mở rộng KG"


def model_view(name: str, ranked: list[tuple[str, float, str]], seeds: list[str], tree: KGTree, *,
               expected: list[str], body: dict[str, str], top1: float, threshold: float | None,
               refused: bool, provenance: dict | None = None, supporting=()) -> dict:
    """``supporting``: (parent, node, relation, direction) edges on provenance paths to expected answers."""
    hits = {n: {"rank": i, "score": s, "source": src, "why": explain(n, src, seeds, tree, provenance),
                "hop": (provenance or {}).get(n, {}).get("hop")}
            for i, (n, s, src) in enumerate(ranked, 1)}
    support = {node for edge in supporting for node in edge[:2]}
    shown = set(support)
    for node in support:
        shown.update(tree.path(node))
    for node in list(hits) + list(expected):
        shown.update(tree.path(node))
    edges = {}
    for node in hits:
        edges[node] = [{"type": kind, "direction": d, "other": other, "address": tree.address(other),
                        "in_result": hits.get(other, {}).get("rank"), "quote": quote}
                       for kind, d, other, quote in tree.semantic[node][:8] if other in tree.nodes]
    return {"name": name, "top1": top1, "threshold": threshold, "refused": refused, "hits": hits,
            "expected": expected, "edges": edges, "shown": shown, "body": body, "support": support}


def _node_html(node: str, view: dict, tree: KGTree) -> str:
    hit = view["hits"].get(node)
    expected = node in view["expected"]
    n = tree.nodes[node]
    classes = ["node", n.label.lower()] + (["hit", hit["source"].lower()] if hit else []) + (["expected"] if expected else [])
    if hit and hit.get("hop"):
        classes.append(f"hop{min(hit['hop'], 3)}")
    if node in view.get("support", ()):
        classes.append("support")
    head = f'<span class="tag">{html.escape(tree.name(node))}</span>'
    if tree.title(node):
        head += f' <span class="title">{html.escape(tree.title(node))}</span>'
    if hit:
        head += (f' <span class="badge">#{hit["rank"]} · {hit["score"]:.3f} · {SOURCE_NAMES[hit["source"]]}</span>')
        if hit["why"]:
            head += f' <span class="why">{html.escape(hit["why"])}</span>'
    if expected:
        head += ' <span class="exp">' + ("✓ đáp án mong đợi" if any(
            h == node or h.startswith(node + "/") for h in view["hits"]) else "✗ đáp án mong đợi, không được lấy") + "</span>"
    inner = ""
    if hit:
        text = html.escape(view["body"].get(node, ""))
        inner += f'<details class="text"><summary>Nội dung</summary><p>{text}</p></details>'
        if view["edges"].get(node):
            rows = []
            for e in view["edges"][node]:
                arrow = "→" if e["direction"] == "out" else "←"
                mark = f' <span class="badge small">trong kết quả #{e["in_result"]}</span>' if e["in_result"] else ""
                rows.append(f'<li title="{html.escape(e["quote"])}"><span class="edge">{arrow} {EDGE_NAMES[e["type"]]}</span> '
                            f'{html.escape(e["address"])}{mark}</li>')
            inner += f'<ul class="edges">{"".join(rows)}</ul>'
    kids = [c for c in tree.children[node] if c in view["shown"]]
    hidden = len(tree.children[node]) - len(kids)
    child_html = "".join(_node_html(c, view, tree) for c in kids)
    if hidden and (hit or kids):
        child_html += f'<li class="more">+ {hidden} mục con khác không được lấy</li>'
    children = f"<ul>{child_html}</ul>" if child_html else ""
    return f'<li class="{" ".join(classes)}"><div class="row">{head}</div>{inner}{children}</li>'


def render_html(queries: list[dict], tree: KGTree, snapshot: str) -> str:
    sections = []
    for q in reversed(queries):
        cards = []
        for view in q["views"]:
            roots = [p for p in tree.nodes if tree.nodes[p].label == "LegalDocument" and p in view["shown"]]
            verdict = ("TỪ CHỐI: không đủ bằng chứng" if view["refused"] else "Trả lời dựa trên các node được lấy")
            limit = f" · ngưỡng {view['threshold']:.3f}" if view["threshold"] is not None else ""
            cards.append(
                f'<section class="card"><header><h3>{html.escape(view["name"])}</h3>'
                f'<p class="verdict {"refused" if view["refused"] else "ok"}">{verdict}</p>'
                f'<p class="meta">cosine top-1 {view["top1"]:.3f}{limit}</p></header>'
                f'<ul class="tree">{"".join(_node_html(r, view, tree) for r in roots)}</ul></section>')
        sections.append(f'<article><h2>{html.escape(q["question"])}</h2><div class="cards">{"".join(cards)}</div></article>')
    return PAGE.replace("__SNAPSHOT__", html.escape(snapshot[:12])).replace("__BODY__", "".join(sections))


def cypher(snapshot: str, nodes: list[str]) -> str:
    ids = json.dumps(nodes, ensure_ascii=False)
    return (f'MATCH p = (d:LegalDocument {{snapshot_id: "{snapshot}"}})-[:CONTAINS*]->(n:KGNode {{snapshot_id: "{snapshot}"}})\n'
            f"WHERE n.id IN {ids}\n"
            f'OPTIONAL MATCH r = (n)-[:REFERS_TO|GUIDES|DETAILS]-(m:KGNode {{snapshot_id: "{snapshot}"}})\n'
            "RETURN p, r")


PAGE = """<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Truy vấn trên cây KG</title>
<style>
:root { --bg:#f6f7f9; --surface:#fff; --fg:#18212c; --muted:#5b6675; --line:#d9dee5; --accent:#1d5f8a; --accent-soft:#e3eef6;
  --kg:#7a4fa8; --kg-soft:#f0e8f8; --router:#9a5b13; --router-soft:#f6ecdf; --ok:#2f7d4f; --ok-soft:#e4f2ea; --bad:#b3261e; --bad-soft:#f9e3e1; }
@media (prefers-color-scheme: dark) { :root { --bg:#11161c; --surface:#18202a; --fg:#e3e8ee; --muted:#9aa6b4; --line:#2b3542;
  --accent:#79b3dc; --accent-soft:#1b2e3d; --kg:#c29ae8; --kg-soft:#2c2138; --router:#e0a65c; --router-soft:#332616;
  --ok:#74c597; --ok-soft:#183024; --bad:#f08b83; --bad-soft:#3a1d1b; color-scheme: dark; } }
body { margin:0; background:var(--bg); color:var(--fg); font:15px/1.5 "Segoe UI", system-ui, sans-serif; }
main { max-width:1400px; margin:0 auto; padding:24px max(16px, env(safe-area-inset-left)); display:grid; gap:28px; }
h1 { margin:0; font-size:1.5rem; } h2 { margin:0 0 12px; font-size:1.2rem; } h3 { margin:0; font-size:1rem; }
.legend { display:flex; flex-wrap:wrap; gap:8px 16px; color:var(--muted); font-size:.85rem; }
.cards { display:grid; grid-template-columns:repeat(auto-fit, minmax(440px, 1fr)); gap:16px; }
.card { background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:14px 16px; min-width:0; overflow-x:auto; }
.card header { display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 14px; margin-bottom:8px; }
.verdict { margin:0; font-weight:600; font-size:.85rem; padding:1px 8px; border-radius:99px; }
.verdict.ok { background:var(--ok-soft); color:var(--ok); } .verdict.refused { background:var(--bad-soft); color:var(--bad); }
.meta { margin:0; color:var(--muted); font-size:.85rem; font-variant-numeric:tabular-nums; }
ul { list-style:none; margin:0; padding-left:18px; border-left:1px dashed var(--line); }
ul.tree { padding-left:0; border:0; }
li { margin:3px 0; }
.row { display:flex; flex-wrap:wrap; align-items:baseline; gap:4px 8px; }
.tag { font-weight:600; white-space:nowrap; }
.title { color:var(--muted); }
.legaldocument > .row .tag { color:var(--accent); }
.hit > .row { background:var(--accent-soft); border-radius:6px; padding:2px 6px; margin-left:-6px; }
.hit.kg > .row { background:var(--kg-soft); } .hit.router > .row { background:var(--router-soft); }
.badge { font:12px/1.6 ui-monospace, Consolas, monospace; background:var(--accent); color:var(--surface); padding:0 6px; border-radius:4px; white-space:nowrap; }
.kg > .row .badge { background:var(--kg); } .router > .row .badge { background:var(--router); }
.badge.small { background:var(--muted); }
.why { font-size:.8rem; color:var(--kg); }
.hit.kg.hop2 > .row { box-shadow:inset 3px 0 0 var(--kg); } .hit.kg.hop3 > .row { box-shadow:inset 6px 0 0 var(--kg); }
.support > .row { outline:2px solid var(--ok); border-radius:6px; }
.exp { font-size:.8rem; font-weight:600; color:var(--ok); }
.expected:not(.hit) > .row .exp { color:var(--bad); }
.expected:not(.hit) > .row { outline:1px dashed var(--bad); border-radius:6px; padding:2px 6px; margin-left:-6px; }
.more { color:var(--muted); font-size:.8rem; font-style:italic; }
details.text { margin:2px 0 2px 6px; font-size:.85rem; } details.text summary { cursor:pointer; color:var(--accent); }
details.text p { margin:4px 0; white-space:pre-wrap; max-width:80ch; }
.edges { border-left:2px solid var(--kg-soft); font-size:.82rem; margin:2px 0 4px 6px; }
.edge { color:var(--kg); font-weight:600; white-space:nowrap; }
.edges li { cursor:help; }
@media (max-width:520px) { .cards { grid-template-columns:1fr; } }
</style></head><body><main>
<header><h1>Truy vấn trên cây KG</h1>
<p class="legend"><span>Snapshot __SNAPSHOT__…</span><span>Nền xanh: node do tìm kiếm vector lấy</span><span>Nền tím: node do mở rộng KG thêm vào (lý do ghi bên cạnh)</span><span>Vạch trái tím: node ở hop 2 / hop 3</span><span>Viền xanh lá: nằm trên đường suy diễn tới đáp án mong đợi</span><span>Nền cam: router</span><span>Viền đỏ: đáp án mong đợi nhưng không được lấy</span><span>Di chuột lên cạnh dẫn chiếu để xem câu trích làm bằng chứng</span></p></header>
__BODY__
</main></body></html>
"""
