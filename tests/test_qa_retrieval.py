from dataclasses import replace
from pathlib import Path

import pytest

from legal_kg.context_builder import pack
from legal_kg.kg_expansion import OneHopPaths
from legal_kg.models import Edge, Node
from legal_kg.qa_index import Index, Settings
from legal_kg.qa_retrieval import retrieve
from legal_kg.retrieval_eval import issue_coverage, read_jsonl, stage_hits


class Graph:
    def validate(self):
        pass

    nodes = [Node(k, "Article" if len(k) == 1 else "Clause", {}) for k in ("a", "b", "a1", "b1", "c")]
    edges = [Edge("a", "a1", "CONTAINS"), Edge("b", "b1", "CONTAINS"),
             *[Edge(s, t, r, {"evidence_json": '[{"quote":"text"}]'}) for s, t, r in (
                 ("a1", "c", "REFERS_TO"), ("c", "a1", "GUIDES"), ("c", "b1", "DETAILS"),
                 ("b1", "a1", "REFERS_TO"))]]


def test_one_hop_all_edges_distinct_seeds_and_directions():
    paths = OneHopPaths(Graph()).paths(["a1", "b1"])
    assert paths["a"][0]["direction"] == "up"
    assert paths["a1"][0]["seed_id"] == "b1"
    assert [(e["direction"], e["rel"]) for e in paths["c"]] == [
        ("out", "REFERS_TO"), ("in", "GUIDES"), ("in", "DETAILS")]


@pytest.mark.parametrize("extra", [["--pipeline", "p3"], ["--variant", "A"], ["--graph-weight", "0.5"],
                                    ["--pipeline","p1","--p2-native"],
                                    ["--pipeline", "p1", "--hops", "2"],
                                    ["--pipeline", "p2", "--p2-native", "--hops", "1"],
                                    ["--pipeline", "p2", "--p2-one-hop", "--hops", "2"],
                                    ["--pipeline", "p2", "--hops", "0"],
                                    ["--pipeline", "p2", "--hops", "4"],
                                    ["--pipeline","p2","--text-version","v1","--p2-native"],
                                    ["--pipeline", "khop"], ["--pipeline", "onto"], ["--pipeline", "router-p2"]])
def test_query_accepts_only_current_pipelines(extra):
    from legal_kg.ask import main
    with pytest.raises(SystemExit) as exc:
        main(["test", *extra])
    assert exc.value.code == 2


def row(n, body, lead="", version="s"):
    return {"node_id": n, "snapshot_id": version, "embedding_version": "node-text-v1",
            "source_file": "x", "context_text": lead, "body_text": body,
            "embedding_text": f"Văn bản: Luật mẫu 2024\nSố hiệu: 1/2024\nĐịa chỉ: {n}\nNội dung:\n{body}",
            "source_spans": [], "source_chunk_ids": ["chunk"]}


def test_budget_and_actual_span_matching():
    records = {"a": row("a", "intro\nlong content\ntext"), "a/b": row("a/b", "text", "intro")}
    result = pack(["a","a/b"], records, max_chars=9, max_nodes=1)
    assert result["chars"] == 9 and result["items"][0]["node_id"] == "a/b"
    assert result["reasons"]["a"] == "char_budget"
    assert not pack(["a/b"], records, max_chars=8, max_nodes=1)["items"]
    assert pack(["z"], records, max_chars=8, max_nodes=1)["reasons"]["z"] == "missing_text"
    a = {"node_id": "a/b", "quote": "text"}
    b = {"node_id": "a/b", "quote": "metadata only"}
    issues = [{"issue_id": "i", "alternatives": [[a,b]]}]
    assert not issue_coverage(issues, result["items"])["i"]
    issues[0]["alternatives"].append([a])
    assert issue_coverage(issues, result["items"])["i"]


@pytest.fixture(scope="module")
def real():
    if not Path("output/kg/embedding_benchmark/text-v2/vn-embedding/node_vectors.npy").is_file():
        pytest.skip("requires local v1/v2 arrays")
    settings = Settings.load()
    index = Index.load(settings)
    dev = read_jsonl(Path("evaluation/dev.jsonl"))
    q = next(q for q in dev if q["question_id"] == "q135")
    return index, q, index.queries(dev)[dev.index(q)], settings


def test_real_reverse_trace_q135_and_budget(real):
    index, q, v, config = real
    node = q["evidence_groups"][1]["primary_node_id"]
    b = retrieve(index, q["question"], v, replace(config, variant="B"))
    assert b["top_nodes"][8]["node_id"] == node
    step = b["trace"][node]["paths"][0]
    assert step["direction"] == "in" and step["rel"] == "REFERS_TO" and step["source"] == node
    assert step["target"].endswith("/article-53/clause-2")
    assert stage_hits(q, b)["context"] == {0, 1}
    assert b["context"]["chars"] <= 12000
    a = retrieve(index, q["question"], v, config)
    assert a["ranking"] == a["dense_order"][:config.limit]
    assert not a["graph_only"] and a["edges"] == 0
    assert "inference" not in a
    assert b["inference"]["max_hops"] == 2
    assert step["rule"] == "R4" and step["hop"] == 1
    assert b["inference"]["evidence"][node] == step["chain"]
    assert all(step["rule"] != "R6" for links in b["trace"].values() for step in links["paths"])
    assert a["context"]["chars"] <= 12000
    with pytest.raises(ValueError):
        retrieve(index, q["question"], v * 0, config)
    with pytest.raises(ValueError):
        replace(config, variant="unknown")


def test_cli_uses_only_the_selected_version(real, tmp_path, capsys):
    import json
    from legal_kg.ask import main
    index, q, v, cfg = real
    for pipeline, variant in (("p1", "A"), ("p2", "B")):
        path = tmp_path / (pipeline + ".json")
        assert main(["--pipeline", pipeline, "--dev-id", q["question_id"], "--json", str(path)]) == 0
        actual = json.loads(path.read_text(encoding="utf8"))[0]
        expected = retrieve(index, q["question"], v, replace(cfg, variant=variant))
        assert actual["ranking"] == expected["ranking"]
        assert actual["context"] == expected["context"]


def test_free_question_matches_p2_dev_without_opening_v1_vectors(real, tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace
    from legal_kg import ask

    index, q, v, cfg = real
    calls = []
    def fake_retriever(name, directory, device):
        assert directory == index.dirs[1].parent and name == cfg.model
        return SimpleNamespace(ids=index.ids, vectors=index.x2, snapshot=index.snapshot,
                               encode=lambda question: calls.append(question) or v)

    monkeypatch.setattr(ask, "Retriever", fake_retriever)
    path = tmp_path / "answer.json"
    assert ask.main([q["question"], "--pipeline", "p2", "--json", str(path)]) == 0
    actual = json.loads(path.read_text(encoding="utf8"))[0]["models"][cfg.model]
    expected = retrieve(index, q["question"], v, replace(cfg, variant="B"))
    assert calls == [q["question"]]
    assert actual["inference"] == expected["inference"]
    assert actual["hops"] == {n: len(c) for n, c in actual["inference"]["evidence"].items()}
    assert actual["ranking"] == expected["ranking"]
    assert actual["context"] == expected["context"]
    assert actual["nodes"] == [s["node_id"] for s in expected["context"]["items"]]


def test_wrong_manifest_and_missing_text_refused(tmp_path):
    from legal_kg.qa_index import aligned_index
    from legal_kg.models import fingerprint
    from legal_kg.embedding_benchmark import POLICY
    from legal_kg.retrieval_eval import write_json
    c = {"snapshot_id": "s", "graph_hash": "h", "candidate_ids": ["a"],
         "embedding_version": "v1", "policy": POLICY}
    write_json(tmp_path/"manifest.json", {"config": c, "cache_key": fingerprint(c)})
    text = tmp_path/"t"
    text.write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="Missing.*a"):
        aligned_index(tmp_path, text, ["a"], ("s", "h"), "v1")
    with pytest.raises(ValueError, match="manifest"):
        aligned_index(tmp_path, text, ["a"], ("s", "h"), "v2")


def test_blind_review_bundles_require_exact_source(tmp_path):
    from evaluation.qa_audit import adjudicate
    from types import SimpleNamespace
    from legal_kg.retrieval_eval import write_json
    index = SimpleNamespace(snapshot=("s","g"), v1={"n":row("n","long text")})
    write_json(tmp_path/"A"/"predictions.json", [{"question_id":"q1","evidence":["n"]}])
    report = {"runs":{"A":{"settings":{"variant":"A"}}}}
    q = {"question_id":"q1", "question":"question", "snapshot_id":"s"}
    req = {"node_id":"n", "version_id":"s", "start":5, "end":9, "quote":"text"}
    r = {**q, "reviewers":["reviewer"], "status":"approved",
         "issues":[{"issue_id":"I1","alternatives":[[req]]}]}
    assert adjudicate([q],[r],index,report,tmp_path)["runs"]["A"]["q1"]["I1"]
    req["end"] = 7
    with pytest.raises(ValueError, match="Source mismatch"):
        adjudicate([q],[r],index,report,tmp_path)


def test_p2_dev_shows_two_step_evidence_and_preserves_legacy_controls(real, tmp_path):
    import json
    from legal_kg.ask import main

    out, html = tmp_path / "results.json", tmp_path / "routes.html"
    args = ["--pipeline", "p2", "--dev-id", "q015", "--json", str(out)]
    assert main([*args, "--hops", "2", "--html", str(html)]) == 0
    result = json.loads(out.read_text("utf8"))[0]
    chains = result["inference"]["evidence"]
    assert any([step["rule"] for step in path] == ["R3", "R2"] for path in chains.values())
    assert "2 bước" in html.read_text("utf8")
    assert all(s["text_version"] == "node-text-v1" for s in result["context"]["items"])
    for node, path in chains.items():
        assert path[0]["parent"] in result["seeds"]
        assert path[-1]["node"] == node and result["trace"][node]["evidence_id"]
        assert all(a["node"] == b["parent"] for a, b in zip(path, path[1:]))
    assert main([*args, "--p2-one-hop"]) == 0
    baseline = json.loads(out.read_text("utf8"))[0]
    assert "inference" not in baseline and baseline["context_version"] == "node-text-v1"
    assert main([*args, "--p2-native"]) == 0
    native = json.loads(out.read_text("utf8"))[0]
    assert "inference" not in native and native["context_version"] == "node-text-v2"
