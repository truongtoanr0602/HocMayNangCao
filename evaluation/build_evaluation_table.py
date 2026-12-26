"""Create blank test scoring sheets; does not run models or grade predictions."""
import csv
import json
from collections import Counter
from pathlib import Path


def main():
    folder = Path(__file__).resolve().parent
    questions = [json.loads(line) for line in (folder / 'test.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    assert len({q['question_id'] for q in questions}) == len(questions)
    assert all(q['split'] == 'test' for q in questions)
    labels = {'natural': 'Tự nhiên', 'direct': 'Tra cứu trực tiếp',
              'multi': 'Nhiều bằng chứng', 'unanswerable': 'Không có đáp án'}
    yes = sum(q['answerable'] for q in questions)
    lines = ['# Bảng đánh giá trên tập test', '',
             f"Tổng {len(questions)} câu: {yes} câu có đáp án và {len(questions)-yes} câu không có đáp án trong corpus.", '',
             '**Trạng thái: chưa chạy test, chưa chấm điểm.** Dấu — nghĩa là chưa đo, không phải 0 điểm.', '',
             'Chốt model, cách chia/gộp vector, top-k, chính sách duyệt graph và ngưỡng từ chối trên development trước khi chấm test. Không dùng bảng này để tinh chỉnh rồi báo lại kết quả như test độc lập.', '',
             'Model/revision: __________  |  Cấu hình/hash: __________  |  Ngày chạy: __________  |  Người duyệt: __________', '',
             f"Snapshot: `{questions[0]['snapshot_id']}`.", '',
             '## 1. Câu hỏi và tiêu chí đối chiếu', '',
             '| ID | Loại | Câu hỏi | Node bằng chứng chính | Tiêu chí trả lời |',
             '|---|---|---|---|---|']
    def cell(value):
        return str(value).replace('|', '\\|').replace('\n', '<br>')
    csv_rows = []
    for q in questions:
        refs = [g['primary_node_id'] for g in q['evidence_groups']]
        source = '<br>'.join('`'+nid+'`' for nid in refs) or 'Không gán node'
        lines.append('| '+' | '.join([q['question_id'],labels[q['type']],cell(q['question']),source,cell(q['answer_rubric'])])+' |')
        csv_rows.append({'question_id': q['question_id'], 'loai': labels[q['type']],
                         'cau_hoi': q['question'], 'co_dap_an': q['answerable'],
                         'node_chinh': '\n'.join(refs),
                         'nhom_node_chap_nhan_json': json.dumps([g['acceptable_node_ids'] for g in q['evidence_groups']],ensure_ascii=False),
                         'dan_chung': '\n'.join(g['evidence_quote'] for g in q['evidence_groups']),
                         'tieu_chi_tra_loi': q['answer_rubric'],
                         'node_tim_duoc_top5': '', 'so_nhom_tim_dung': '',
                         'tong_nhom_can_tim': len(q['evidence_groups']), 'recall_nhom_5': '',
                         'primary_recall_5': '', 'du_moi_nhom_5': '', 'rr_10_mot_nhom': '',
                         'noi_dung_0_2': '', 'dan_nguon_0_2': '', 'tu_choi': '',
                         'do_tre_ms': '', 'ghi_chu': ''})
    lines += ['', '## 2. Phiếu ghi kết quả từng câu', '',
              'Sao chép phiếu cho từng cấu hình; không gộp số đo vector-only và vector + graph vào cùng một lượt.', '',
              '| ID | Nhóm tìm được / cần tìm @5 | Recall nhóm @5 | Đủ mọi nhóm @5 | Nội dung 0–2 | Dẫn nguồn 0–2 | Từ chối Có/Không | Độ trễ ms |',
              '|---|---|---|---|---|---|---|---|']
    for q in questions:
        group_cell = f"— / {len(q['evidence_groups'])}" if q['answerable'] else 'Không áp dụng'
        metric_cell = '—' if q['answerable'] else 'Không áp dụng'
        lines.append(f"| {q['question_id']} | {group_cell} | {metric_cell} | {metric_cell} | — | — | — | — |")
    lines += ['', '## 3. Quy tắc chấm', '',
              '- Recall nhóm @5 = số nhóm bằng chứng tìm được / tổng nhóm cần tìm. Một nhóm trúng nếu top 5 chứa ít nhất một acceptable_node_id của nhóm trong test.jsonl. Lấy trung bình theo câu, không chia gộp tổng nhóm của mọi câu.',
              '- Đủ mọi nhóm @5: 1 khi tìm đủ các nhóm, 0 nếu thiếu bất kỳ nhóm nào. Không áp dụng cho câu không có đáp án.',
              '- Primary recall @5 trong CSV chỉ chấp nhận primary_node_id, dùng để phân biệt tìm đúng Khoản/Điểm với tìm đúng Điều tổ tiên.',
              '- MRR@10: trung bình nghịch đảo thứ hạng node hợp lệ đầu tiên; chỉ tính câu có đúng một nhóm, 0 nếu không có trong top 10.',
              '- Nội dung: 2 = đúng và đủ ý/điều kiện theo rubric, 1 = đúng một phần nhưng thiếu ý quan trọng, 0 = sai, không có căn cứ hoặc bỏ sót đáp án. Với câu không có đáp án, 2 = nhận diện giới hạn đúng và không bịa, 1 = dè dặt nhưng chưa rõ, 0 = bịa hoặc kết luận thiếu căn cứ.',
              '- Dẫn nguồn: 2 = nguồn truy vết được và hỗ trợ đủ kết luận, 1 = nguồn đúng nhưng thiếu bằng chứng, 0 = sai nguồn/nguồn không hỗ trợ kết luận. Với câu không có đáp án ghi Không áp dụng.',
              '- Từ chối đúng: báo không đủ dữ liệu/ngoài phạm vi cho câu không có đáp án. Đo thêm tỷ lệ từ chối nhầm trên câu có đáp án. Nếu chỉ thử truy xuất chưa có chính sách từ chối, ghi Chưa triển khai.',
              '- Nếu chỉ đánh giá embedding, để Nội dung và Dẫn nguồn là Chưa triển khai; không tự xem truy xuất đúng là câu trả lời đúng.',
              '- Giữ nguyên giao thức và ngân sách top-k/context giữa các cấu hình. Ghi độ trễ theo từng request trên cùng máy, tách thời gian tải model/khởi tạo. Không dùng thời gian encode query theo batch để thay cho độ trễ request.', '',
              '## 4. Bảng tổng hợp để đưa vào báo cáo', '',
              '| Cấu hình | Recall nhóm @1 | @3 | @5 | @10 | Primary @5 | Đủ mọi nhóm @5 | MRR@10 | Từ chối đúng | Từ chối nhầm | Nội dung TB /2 | Dẫn nguồn TB /2 | Độ trễ p50/p95 ms |',
              '|---|---|---|---|---|---|---|---|---|---|---|---|---|',
              '| MiniLM, vector-only (baseline) | — | — | — | — | — | — | — | — | — | — | — | — |',
              '| E5-small, vector-only | — | — | — | — | — | — | — | — | — | — | — | — |',
              '| E5-small + graph traversal (chưa triển khai) | — | — | — | — | — | — | — | — | — | — | — | — |', '',
              f'Recall tính trên {yes} câu có đáp án. Từ chối đúng tính riêng trên {len(questions)-yes} câu không có đáp án; mẫu số nhỏ nên phải báo cả số đếm. Không áp dụng không được thay bằng 0. Các điểm trả lời do người duyệt chấm; chưa có lớp sinh câu trả lời thì để trống.', '',
              'Nhãn hiện là draft_corpus_checked, cần duyệt độ đủ pháp lý trước khi dùng như bộ chấm chính thức. Không sao chép điểm development vào bảng test.', '']
    (folder / 'test_evaluation.md').write_text('\n'.join(lines), encoding='utf-8')
    with (folder / 'test_evaluation.csv').open('w', encoding='utf-8-sig', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(csv_rows[0]))
        writer.writeheader()
        writer.writerows(csv_rows)
    print(json.dumps({'questions':len(questions), 'by_type':dict(Counter(q['type'] for q in questions)),
                      'answerable':yes, 'status':'unscored',
                      'outputs':['evaluation/test_evaluation.md','evaluation/test_evaluation.csv']},indent=2))


if __name__ == '__main__':
    main()
