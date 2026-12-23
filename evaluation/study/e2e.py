"""Audit the current cohort and publish aggregate metrics locally. Never calls Gemini."""
from collections import Counter
from pathlib import Path

from legal_kg.privacy_filter import sensitive
from legal_kg.qa_index import Index, Settings
from legal_kg.retrieval_eval import write_text
from . import CURRENT, SAMPLE, VARIANTS, dev, fingerprint, read, save
from . import benchmark, pilot, report, review, score
from .verify import check_sources


def audit(index, manifest):
    expected = pilot.current_manifest(index, Settings.load(), dev(), manifest["judge"], manifest["ledger_start"])
    if fingerprint(manifest) != fingerprint(expected):
        raise ValueError("The saved pilot and current P1/P2 settings differ")
    records, quotes, errors = {}, Counter(), Counter()
    reasons = {v: Counter() for v in VARIANTS}
    for q, item in score.cases(CURRENT):
        v, key = item["variant"], item["question_id"]
        if sensitive(item):
            raise ValueError("Unsafe pilot artifact")
        records[f"{v}/{key}"] = fingerprint(item)
        if not score.available(item):
            errors[v] += 1
            continue
        if item.get("nodes"):
            if item["context_version"] != "node-text-v1" or item["dense_version"] != (
                    "node-text-v2" if v == "B" else "node-text-v1"):
                raise ValueError("Stale evidence version")
            if v == "B" and (item["inference"]["ontology"] != manifest["ontology"]
                             or item["inference"]["max_hops"] != manifest["hops"]):
                raise ValueError("Stale P2 inference settings")
        quotes[v] += check_sources(item, index)
        attempts = item["answer"]["attempts"]
        if item["answer"]["status"] in ("refuse", "clarify"):
            if not attempts:
                reason = "before_draft"
            elif "quote_absent" in attempts[-1]["errors"]:
                reason = "quote_absent"
            elif "unsupported_number" in attempts[-1]["errors"]:
                reason = "unsupported_number"
            else:
                reason = "other"
            reasons[v][reason] += 1
        label = score.suggestion(q, item, CURRENT)
        if label:
            # Abstaining has no claims to assess. Do not count it as verified.
            if not item["answer"]["claims"]:
                label = dict(label, unsupported=False, supported_claims=[])
            review.check_answer(dict(claims=item["answer"]["claims"], gold=q["evidence_groups"],
                                     rate_support=True), label)
    if len(records) != len(SAMPLE)*len(VARIANTS):
        raise ValueError("Incomplete pilot. Use evaluation.study.report --current for partial results")
    return {"records": records, "verified_quotes": dict(quotes), "service_errors": dict(errors),
            "abstention_diagnostics": reasons}


def rate(row):
    if not row["total"]:
        return "—"
    return f"{row['rate']:.1%} ({row['count']}/{row['total']})"


def render(data, audit_result, manifest):
    lines = ["# Đánh giá P1 và P2 với Gemini", "",
             f"Đợt DEV gồm {len(SAMPLE)} câu mẫu chạy qua cả hai phương pháp với `{manifest['model']}`. "
             f"Có {len(data['paired_questions'])} cặp hợp lệ có cùng bước chuẩn bị câu hỏi.",
             "P1 dùng Text v1. P2 tìm trên Text v2, suy diễn tối đa hai bước, tỉa rồi lấy toàn văn v1. "
             "Cả hai sử dụng vector truy vấn được tính trên CPU và tìm kiếm cosine cục bộ.",
             "", "## Kết quả chấm sơ bộ", "",
             "Gemini chấm theo tiêu chí và nguồn tham chiếu, không thấy tên phương pháp. "
             "Số liệu này chưa có xác nhận độc lập của người duyệt. Mẫu số đi kèm từng tỷ lệ. "
             "Các chỉ số chất lượng loại lỗi dịch vụ và các phiếu chưa chấm.", "",
             "| Chỉ số | P1 | P2 |", "|---|---:|---:|"]
    groups = [data["variants"][v] for v in VARIANTS]

    def row(label, cells):
        lines.append("| " + label + " | " + " | ".join(map(str, cells)) + " |")

    row("Số phản hồi hợp lệ", [g["available"] for g in groups])
    row("Lỗi kiểm soát hoặc dịch vụ", [g["guard_or_transport_errors"] for g in groups])
    row("Số phiếu AI đã chấm", [g["ai_provisional"]["reviewed"] for g in groups])
    for status, label in (("full", "Trả lời đầy đủ"), ("partial", "Trả lời một phần"),
                          ("clarify", "Hỏi thêm"), ("refuse", "Từ chối")):
        row(label, [g["statuses"].get(status, 0) for g in groups])
    for key, label in (("correct_all", "Answer Accuracy"), ("status_match", "Trạng thái khớp với nhãn kỳ vọng"),
                       ("correct_complete", "Đúng và đủ khi cần trả lời đầy đủ"),
                       ("required_coverage", "Answer Completeness"), ("faithful_claims", "Faithfulness theo nhận định"),
                       ("faithful_answers", "Faithfulness theo câu đã trả lời"), ("citation_pairs", "Citation Accuracy"),
                       ("claims_with_complete_sources", "Citation Completeness"), ("false_refusal", "False Refusal Rate"),
                       ("false_answer", "False Answer Rate")):
        row(label, [rate(g["ai_provisional"][key]) for g in groups])
    row("Số đoạn trích đã khớp nguyên văn", [audit_result["verified_quotes"].get(v, 0) for v in VARIANTS])
    lines += ["", "Answer Accuracy dùng đánh giá tổng thể của AI, gồm cả việc hỏi thêm hay từ chối hợp lý. "
              "Chỉ số đúng và đủ yêu cầu trạng thái trả lời đầy đủ cùng kết luận đúng cho các câu có đáp án. "
              "Chỉ chấm Faithfulness khi có nhận định. Citation Accuracy tính theo từng cặp nhận định và nguồn. "
              "Dấu gạch ngang biểu thị thiếu mẫu số. Khớp nguyên văn chỉ xác nhận đoạn trích tồn tại trong nguồn.",
              "", "## Các trường hợp hỏi thêm hoặc từ chối", "",
              "Mỗi câu được tính một lần theo lỗi ở bản nháp cuối. Trường hợp thiếu trích dẫn gồm cả khi "
              "đoạn trích khớp nhiều nguồn đã dẫn nên không thể xác định duy nhất nguồn của nhận định.",
              "", "| Bước dừng hoặc lý do chính | P1 | P2 |", "|---|---:|---:|"]
    for key, label in (("before_draft", "Dừng trước khi sinh bản nháp"),
                       ("quote_absent", "Không khớp được trích dẫn với một nguồn duy nhất"),
                       ("unsupported_number", "Số liệu chưa được căn cứ hỗ trợ"),
                       ("other", "Kiểm chứng nội dung hoặc lỗi khác")):
        row(label, [audit_result["abstention_diagnostics"][v].get(key, 0) for v in VARIANTS])
    lines += [
              "", "## Hiệu suất cho một câu hỏi", "", "| Chỉ số | P1 | P2 |", "|---|---:|---:|"]
    def fmt(n, digits=1):
        return "—" if n is None else f"{n:.{digits}f}"
    perf = [g["efficiency"] for g in groups]
    row("Số lượt có đủ số liệu token", [p["metered"] for p in perf])
    for key, label in (("input_tokens", "Token đầu vào TB"), ("output_tokens", "Token đầu ra TB gồm suy luận"),
                       ("total_tokens", "Token Consumption TB"), ("estimated_usd", "Chi phí ước tính TB (USD)")):
        row(label, [fmt(p["per_query"].get(key), 6 if key == "estimated_usd" else 1) for p in perf])
    for field, label in (("embedding_ms", "Embedding"), ("draft_ms", "Sinh bản nháp"),
                         ("end_to_end_ms", "End-to-end")):
        for stat, name in (("median_ms", "P50"), ("p95_ms", "P95")):
            row(f"{label} {name} (ms)", [fmt((p[field] or {}).get(stat)) for p in perf])
    budget = data["usage"]
    lines += ["", "Thời gian gồm chuẩn bị, embedding, truy xuất, gọi Gemini, chờ giới hạn tốc độ và kiểm chứng. "
              "Loại thời gian nạp mô hình và chấm điểm. Thời gian sinh nháp chỉ tính các lượt có sinh nháp. "
              "Khi ước tính từng phương pháp chạy riêng, mỗi bên được tính cả phần chuẩn bị dùng chung.",
              "", f"Sổ chi phí tăng {budget['since_start_usd']:.6f} USD kể từ khi bắt đầu đợt mới. "
              f"Tổng cộng {budget['estimated_usd_with_reservations']:.6f} USD trên mức 1 USD, "
              "gồm chấm điểm, lịch sử và các khoản dự phòng khi thiếu phản hồi. "
              "Ước tính theo [bảng giá Gemini cho văn bản](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite).",
              "", "## Phạm vi", "",
              "Chỉ đánh giá Gemini trên mẫu DEV. Báo cáo truy xuất DEV và TEST dùng các vector lưu sẵn. "
              "Không suy rộng kết quả của 10 câu sang toàn bộ tập TEST."]
    return "\n".join(lines) + "\n"


def run():
    index = Index.load(Settings.load())
    manifest = read(CURRENT/"pilot/manifest.json")
    verified = audit(index, manifest)
    data = report.run(root=CURRENT, out=CURRENT)
    if not data["usage"] or not 0 <= data["usage"]["since_start_usd"] <= data["usage"]["estimated_usd_with_reservations"] <= 1:
        raise ValueError("Missing or inconsistent cost ledger")
    save(CURRENT/"verified.json", verified)
    review.build(index, review.tasks(index, CURRENT), CURRENT)
    summary = render(data, verified, manifest)
    write_text(CURRENT/"answers.md", summary)
    sections = [summary]
    for split in ("dev", "test"):
        source = benchmark.OUT / f"{split}.json"
        if source.exists():
            res = read(source)
            if res["plan_hash"] != fingerprint(read(benchmark.OUT/"plan.json")):
                raise ValueError("Mismatched retrieval plan")
            sections.append(benchmark.render(res))
    write_text(Path("BaoCao/DanhGia_E2E_P1_P2.md"), "\n".join(sections))
    print("Verified", verified["verified_quotes"], "quotes. Results in", CURRENT)


if __name__ == "__main__":
    run()
