"""Paired retrieval study. Freeze P1 and P2 on DEV before explicitly scoring TEST."""
import argparse
from dataclasses import replace
from pathlib import Path

from evaluation.qa_eval import summarize
from legal_kg.ontology import ONTOLOGY_VERSION
from legal_kg.onto_reasoner import DEFAULT_HOPS
from legal_kg.qa_index import Index, Settings
from legal_kg.qa_retrieval import retrieve
from legal_kg.retrieval_eval import paired_bootstrap, write_text
from . import CURRENT, dev, fingerprint, read, read_jsonl, save


METHODS = {
    "P1": {},
    "P2 Dense": {"graph_enabled": False, "pruning": False},
    "P2 KG": {"hops": None, "pruning": False},
    "P2 Ontology 1-hop": {"hops": 1},
    "P2 Ontology 2-hop (không tỉa)": {"hops": 2, "pruning": False},
    "P2": {"hops": DEFAULT_HOPS},
    "P2 Ontology 3-hop": {"hops": 3},
}
PRIMARY = ("P1", "P2")
OUT = CURRENT / "retrieval"


def plan(index, cfg, frozen):
    if (frozen["selected_model"] != cfg.model
            or frozen["revisions"][cfg.model]["revision"] != index.identity["revision"]):
        raise ValueError("Encoder differs from frozen configuration")
    files = [Path("legal_kg") / f"{name}.py" for name in (
        "qa_index", "qa_retrieval", "p2_context", "kg_expansion", "ontology", "onto_reasoner",
        "retrieval_eval", "context_builder", "issue_extractor", "support_scorer")]
    files += [Path("evaluation/qa_eval.py"), Path(__file__)]
    return {"frozen": fingerprint(frozen), "index": index.identity, "settings": cfg.to_dict(),
            "ontology": ONTOLOGY_VERSION, "title_matches": fingerprint(dict(index.nb.title_matches)),
            "max_fanout": index.nb.max_fanout, "dev_methods": METHODS, "test_methods": list(PRIMARY),
            "primary_metric": "group_recall@5", "code": fingerprint([p.read_text("utf8") for p in files])}


def contrast(runs):
    def scores(name, stage):
        return {k: row["scores"][stage] for k, row in runs[name]["per_question"].items()}
    return {stage: paired_bootstrap(scores("P2", stage), scores("P1", stage))
            for stage in ("budget5", "context")}


def measure(index, cfg, questions, split):
    if {q["split"] for q in questions} != {split}:
        raise ValueError("Unexpected question split")
    vectors = index.queries(questions)
    runs, predictions, recent = {}, {}, {}
    for method in PRIMARY if split == "test" else METHODS:
        settings = replace(cfg, variant="A" if method == "P1" else "B")
        results = {q["question_id"]: retrieve(index, q["question"], vec, settings,
                    trace=False, local_scores=False, **METHODS[method])
                   for q, vec in zip(questions, vectors, strict=True)}
        runs[method] = summarize(questions, results)
        predictions[method] = {qid: {"ranking": [n["node_id"] for n in r["top_nodes"]],
                                     "sources": [s["node_id"] for s in r["context"]["items"]],
                                     "pruned": r["pruned"]} for qid, r in results.items()}
        if split == "test":
            newer = [q for q in questions if int(q["question_id"][1:]) > 40]
            recent[method] = summarize(newer, {q["question_id"]: results[q["question_id"]] for q in newer})
    data = {"split": split, "questions": len(questions), "question_hash": fingerprint(questions),
            "runs": runs, "p2_minus_p1": contrast(runs), "predictions": predictions}
    if recent:
        data["after_first_40"] = {"runs": recent, "p2_minus_p1": contrast(recent)}
    return data


def pct(x):
    return "—" if x is None else f"{100*x:.2f}%"


def render(data):
    lines = [f"# Đánh giá truy xuất trên {data['split'].upper()}", "",
             "Cả hai phương pháp dùng cùng encoder và cùng ngân sách nguồn. P2 lấy toàn văn v1 sau khi tìm trên v2.",
             "Các cấu hình P2 trên DEV đều ánh xạ về v1. P2 mặc định dùng ontology tối đa hai bước và có tỉa.",
             "P2 KG dùng mở rộng một bước không có luật ontology. P2 Dense chỉ tìm vector.", ""]
    for title, section in [("Toàn tập", data), ("Các câu bổ sung sau 40 câu đầu", data.get("after_first_40"))]:
        if not section:
            continue
        m = section["runs"]["P1"]["metrics"]
        lines.extend([f"## {title}", "",
            f"Có {m['answerable_questions']} câu có căn cứ và {m['unanswerable_questions']} câu thiếu căn cứ. "
            "Chỉ các câu có căn cứ được chấm xếp hạng. MRR chỉ áp dụng cho câu có một nhóm căn cứ.", "",
            "| Cấu hình | P@5 | Group R@5 | Group R@10 | MRR@10 | nDCG@10 | Evidence Recall | Đủ căn cứ |",
            "|---|---:|---:|---:|---:|---:|---:|---:|"])
        for name, result in section["runs"].items():
            s, g = result["metrics"], result["graph"]
            k5, k10 = s["by_k"]["5"], s["by_k"]["10"]
            lines.append(f"| {name} | {pct(k5['precision_macro'])} | {pct(k5['group_recall_macro'])} "
                         f"| {pct(k10['group_recall_macro'])} | {s['single_group_mrr_at_max_k']:.4f} "
                         f"| {k10['ndcg_macro']:.4f} | {pct(g['evidence_recall'])} | {pct(result['context_complete']['rate'])} |")
        lines.extend(["", "| Cấu hình | Hop TB | Node truy xuất TB | Node sau tỉa TB | Tỷ lệ tỉa | Recall tăng nhờ KG | Recall mất do tỉa | Nguồn TB | P50 (ms) | P95 (ms) |",
                      "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
        for name, result in section["runs"].items():
            g, t = result["graph"], result["latency_ms"]
            hop = "—" if g["average_hop"] is None else f"{g['average_hop']:.2f}"
            lines.append(f"| {name} | {hop} | {g['mean_retrieved_nodes']:.2f} | {g['mean_retained_nodes']:.2f} "
                         f"| {pct(g['pruning_ratio']['rate'])} | {pct(g['kg_recall_gain'])} | {pct(g['pruning_loss'])} "
                         f"| {g['mean_sources']:.2f} | {t['median']:.3f} | {t['p95']:.3f} |")
        lines.append("")
        for stage, label in (("budget5", "Group Recall@5"), ("context", "Evidence Recall")):
            ci = section["p2_minus_p1"][stage]
            lines.append(f"- {label} của P2 trừ P1 là {100*ci['mean_difference']:+.2f} điểm phần trăm. "
                         f"Khoảng tin cậy 95% theo bootstrap ghép cặp từ {100*ci['ci_low']:+.2f} đến {100*ci['ci_high']:+.2f}.")
        lines.append("")
    lines.extend(["## Cách đọc", "",
        "- Precision chia số node đúng khác nhau cho K. nDCG dùng nhãn nhị phân trên tập node được chấp nhận. "
        "Nhãn v2 có thể thiếu node liên quan ngoài các kết quả đã duyệt.",
        "- Group Recall tính theo nhóm căn cứ. Evidence Recall yêu cầu đoạn trích khớp với nguồn và phiên bản sau ánh xạ.",
        "- Hop là độ sâu lớn nhất của các đường ontology có nguồn được giữ lại, lấy trung bình trên mọi câu, kể cả 0.",
        "- Tỷ lệ tỉa lấy tổng node bị tỉa chia tổng node duy nhất từng câu trước giới hạn ứng viên. "
        "Các cột tăng và mất đo chênh lệch Recall ngay tại bước mở rộng và tỉa.",
        "- Thời gian từ vector lưu sẵn đến khi gộp nguồn, không gồm embedding hoặc Gemini."])
    return "\n".join(lines) + "\n"


def run(test=False):
    cfg = Settings.load()
    frozen = read("evaluation/frozen_config.json")
    index = Index.load(cfg)
    signature = plan(index, cfg, frozen)
    lock = OUT / "plan.json"
    split = "test" if test else "dev"
    target = OUT / (split + ".json")
    if test:
        if not lock.exists() or read(lock) != signature:
            raise ValueError("Run the exact DEV plan before TEST")
        if read(OUT / "dev.json")["plan_hash"] != fingerprint(signature):
            raise ValueError("Stale DEV benchmark")
        questions = read_jsonl(Path("evaluation/test.jsonl"))
    else:
        questions = dev()
    if fingerprint(questions) != frozen[split + "_question_hash"]:
        raise ValueError("Question set differs from frozen configuration")
    if (OUT / "test.json").exists():
        data = read(target)
        if data["plan_hash"] != fingerprint(signature) or data["question_hash"] != fingerprint(questions):
            raise ValueError("Refusing to replace a completed TEST cohort")
    else:
        data = measure(index, cfg, questions, split)
        data["plan_hash"] = fingerprint(signature)
        save(target, data)
        if not test:
            save(lock, signature)
    write_text(target.with_suffix(".md"), render(data))
    print(split, data["questions"], target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Score the frozen primary pair once, using local vectors")
    run(parser.parse_args().test)
