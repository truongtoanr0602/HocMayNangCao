# Báo cáo đánh giá embedding node KG (issue #11)

Phạm vi: chỉ đánh giá **truy xuất**. Hệ thống dùng KG và embedding node Điều/Khoản/Điểm (4534 node,
snapshot `1d10ded4…`), không dùng BM25 và không embed chunk. Câu trả lời do LLM sinh theo `answer_rubric`
sẽ được chấm ở giai đoạn sau.

## Tóm tắt

- Bộ câu hỏi được mở rộng từ 40 lên **197 câu** (dev 99, test 98). Toàn bộ 4359 dòng pooling đã được duyệt
  (nhãn v2). Cấu hình được **chốt lại** trên dev mới trước khi chạy test (`evaluation/frozen_config.json`,
  2026-12-01): model **vn-embedding**, text Điều v1, pipeline P1, ngưỡng từ chối 0.470.
- Trên test, vn-embedding đạt group Recall@5 **0.935** (Recall@1 0.754, node chính @5 0.748, MRR 0.923).
  Trên **78 câu test mới** (chưa từng chạy), con số này là **0.917**.
- vn-embedding tốt hơn e5-base và e5-small có ý nghĩa thống kê trên test. Chênh với bge-m3 (+0.042) chưa có
  ý nghĩa: CI 95% [−0.008, +0.097]. Trên dev, vn-embedding hơn cả ba model có ý nghĩa, nên lựa chọn trên dev
  được giữ, còn khoảng cách với bge-m3 trên test hẹp hơn.
- Text Điều v2 kém v1 có ý nghĩa với vn-embedding (−0.081) và e5-base (−0.060). Mở rộng KG (P2, router+P2,
  k-hop, ontology) không làm tăng Recall@5 của vn-embedding.
- Điểm yếu còn lại là câu **multi** và câu cần bằng chứng từ ≥ 2 văn bản: Recall@5 của vn-embedding chỉ đạt 0.738
  và 0.737. Tỷ lệ "đủ mọi nhóm @5" của hai nhóm câu này là 0.476 và 0.474.

## Lịch sử chốt và lần chạy test

| Lần | Ngày | Bộ câu | Model chốt | Ghi chú |
|---|---|---|---|---|
| 1 | 2026-11-10 | dev 20, test 20 | e5-base | Trên test, vn-embedding tốt hơn e5-base có ý nghĩa, nhưng dev 18 câu có đáp án không đủ lực thống kê để phân biệt |
| 2 | 2026-12-01 | dev 99, test 98 | vn-embedding | Chốt lại vì bộ câu hỏi mở rộng và nhãn v2 đầy đủ; quy tắc chọn giữ nguyên |

Lần 2 là **lần chạy test thứ hai** của dự án. `test/test_runs.json` ghi 1 vì môi trường Colab bắt đầu đếm lại từ
đầu. 20 câu test cũ (q001–q040) đã được xem ở lần 1, và lần 1 đã cho thấy vn-embedding mạnh hơn, nên với 20 câu
này con số không còn là ước lượng không thiên lệch. Vì vậy bảng dưới tách riêng 78 câu test mới.

| Model | Test 98 câu (84 có đáp án) | 78 câu mới (66 có đáp án) | 20 câu cũ (18 có đáp án) |
|---|---:|---:|---:|
| e5-small | 0.732 | 0.735 | 0.722 |
| e5-base | 0.831 | 0.831 | 0.833 |
| **vn-embedding (M)** | 0.935 | **0.917** | 1.000 |
| bge-m3 | 0.893 | 0.871 | 0.972 |

## Thiết lập

| Mục | Giá trị |
|---|---|
| Câu hỏi | 197 câu: dev 99 (56 natural, 8 direct, 21 multi, 14 không trả lời được), test 98 (57 natural, 6 direct, 21 multi, 14 không trả lời được). Câu cùng Điều nằm cùng split. 158 câu do nhóm viết, 39 câu do Claude soạn nháp và người duyệt xác nhận (`llm_draft_confirmed`) |
| Nhãn | v2: nhãn gốc cộng pooling mù top-10 của 4 model chung môi trường (cùng run k-hop/onto trên dev); 4359 dòng duyệt, 123 node đúng được thêm |
| Chỉ số chính | group Recall@5 (một nhóm bằng chứng được tính là trúng khi có ID nằm trong `acceptable_node_ids`) |
| Thống kê | CI 95% paired bootstrap, 10.000 mẫu, seed 0 |
| Từ chối | Từ chối khi cosine top-1 < ngưỡng. Ngưỡng chọn trên dev sao cho từ chối nhầm ≤ 10% |
| Môi trường | Colab Tesla T4, float32, tắt TF32; vector node dùng lại đúng bản đã chấm trên dev (cùng revision model) |

## Kết quả test (P1, text v1)

| Model | Recall@1 | @3 | @5 | @10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| e5-small | 0.466 | 0.687 | 0.732 | 0.885 | 0.468 | 0.667 | 0.645 |
| e5-base | 0.492 | 0.730 | 0.831 | 0.905 | 0.583 | 0.762 | 0.690 |
| **vn-embedding (M)** | 0.754 | 0.919 | 0.935 | 0.958 | 0.748 | 0.869 | 0.923 |
| bge-m3 | 0.583 | 0.812 | 0.893 | 0.952 | 0.744 | 0.845 | 0.800 |

Chênh lệch Recall@5 theo cặp (A − B, CI 95%):

| A − B | Chênh | CI | Có ý nghĩa |
|---|---:|---|---|
| vn-embedding − bge-m3 | +0.042 | [−0.008, +0.097] | không |
| vn-embedding − e5-base | +0.103 | [+0.038, +0.173] | có |
| vn-embedding − e5-small | +0.202 | [+0.115, +0.292] | có |
| bge-m3 − e5-base | +0.062 | [−0.012, +0.137] | không |
| bge-m3 − e5-small | +0.161 | [+0.069, +0.252] | có |
| e5-base − e5-small | +0.099 | [+0.026, +0.175] | có |

So với dev (99 câu), Recall@5 là: e5-small 0.684, e5-base 0.725, vn-embedding 0.884, bge-m3 0.767. Trên test, cả
4 model đều cao hơn trên dev; thứ tự giữ nguyên.

Recall@5 theo nhóm câu của vn-embedding: natural 1.000 (57 câu), direct 1.000 (6), multi 0.738 (21), câu bảng/Phụ lục
0.917 (6), câu cần ≥ 2 văn bản 0.737 (19). Theo nguồn câu: câu của nhóm 0.977 (66), câu nháp LLM đã duyệt 0.778 (18).
Câu nháp LLM tập trung vào multi và viện dẫn nên khó hơn. Vì vậy so sánh pipeline chính nên đọc trên tập `team`.

## Text Điều v2 và mở rộng KG trên test

| Model | Recall@5 v1 | Recall@5 v2 | v1 − v2 (CI) |
|---|---:|---:|---|
| e5-small | 0.732 | 0.762 | −0.030 [−0.097, +0.036] |
| e5-base | 0.831 | 0.772 | +0.060 [+0.004, +0.121] |
| vn-embedding | 0.935 | 0.853 | +0.081 [+0.024, +0.145] |
| bge-m3 | 0.893 | 0.871 | +0.022 [−0.024, +0.067] |

P2 (mở rộng một bước trên KG) và router+P2 dùng cùng ngân sách 10 node / 12.000 ký tự. Với vn-embedding, P1, P2
và router+P2 đều đạt Recall@5 0.935; P2 chỉ tăng @10 (0.958 → 0.970). Router định tuyến đúng node chính ở 4/6 câu
direct và không định tuyến nhầm câu nào khác. Bge-m3 và e5-small tăng nhẹ với router+P2 (+0.012), nhưng không có
ý nghĩa. Trên dev, k-hop (k = 0…3) và ontology chỉ tăng @10, không tăng @5. Chi tiết: `test/pipelines.md`,
`test/text_versions.md`, `khop_onto_dev.md`.

## Từ chối trả lời (ngưỡng chốt trên dev)

| Model | Ngưỡng | Từ chối đúng (14 câu) | Từ chối nhầm (84 câu) |
|---|---:|---:|---:|
| e5-small | 0.883 | 5/14 | 7/84 |
| e5-base | 0.852 | 3/14 | 4/84 |
| vn-embedding (M) | 0.470 | 5/14 | 5/84 |
| bge-m3 | 0.610 | 4/14 | 1/84 |

Cosine top-1 chỉ từ chối được khoảng 1/3 số câu không trả lời được, nên cần một bước kiểm tra khác ở tầng trả lời.

## Chi phí

| Model | Chiều | Số window | Node nhiều cửa sổ | Encode node trên T4 | RAM đỉnh | GPU đỉnh |
|---|---:|---:|---:|---:|---:|---:|
| e5-small | 384 | 4829 | 219 | 19 s | 2.0 GB | 0.5 GB |
| e5-base | 768 | 4829 | 219 | 63 s | 2.6 GB | 1.1 GB |
| vn-embedding | 1024 | 4534 | 0 | 214 s | 3.7 GB | 2.2 GB |
| bge-m3 | 1024 | 4534 | 0 | 206 s | 3.7 GB | 2.2 GB |

e5 có cửa sổ 512 token nên 219 node phải cắt thành nhiều cửa sổ. vn-embedding và bge-m3 có cửa sổ 8192 token nên
mỗi node nằm gọn trong một cửa sổ. Encode node chỉ cần làm một lần cho mỗi snapshot.

## Neo4j

Vector của cả 4 model đã được nạp vào snapshot `1d10ded4…`, mỗi model một thuộc tính `embedding_<model>` và một
index cosine. Vector của vn-embedding (M) được nạp lại từ run dev hiện tại. Với vn-embedding, độ khớp top-10 giữa
vector index (HNSW, overfetch 10) và cosine chính xác là **0.979** trên 99 câu dev; 81/99 câu khớp hoàn toàn
(`vn-embedding/ann_check.json`). Các model khác mới được đo trên 20 câu dev cũ: e5-small 0.99, e5-base 0.965, bge-m3 0.945.

## Giới hạn

- Nhãn do nhóm biên soạn và duyệt, **không** phải thẩm định của chuyên gia pháp lý. Ở bước pooling, Claude soạn nháp
  gợi ý: 4213/4359 dòng là nháp được người xác nhận, 146 dòng do người tự quyết, và người quyết khác nháp 3/4233 lần.
  Tỷ lệ đồng ý cao như vậy cho thấy phần lớn dòng được xác nhận theo nháp, nên chất lượng nhãn phụ thuộc nhiều vào nháp.
  Nháp chưa xác nhận không bao giờ thành nhãn. Bằng chứng đúng nằm ngoài mọi top-10 vẫn có thể bị bỏ sót.
- 39 câu do LLM soạn (đã người duyệt) được chọn từ các cạnh có sẵn trong KG, nên có lợi cho pipeline đồ thị.
- Câu hỏi được viết sau khi đọc văn bản, nên chưa đại diện cho phân bố câu hỏi thật của người dùng.
- Test đã chạy hai lần. 20 câu test cũ có thiên lệch chọn; ước lượng sạch là 78 câu mới (66 có đáp án).
- Thứ hạng có thể đảo khi cosine của hai node chỉ chênh khoảng 0.001.

## Bước tiếp theo đề xuất

1. Cải thiện câu multi và câu cần nhiều văn bản. Đây là nơi Recall@5 còn thấp và "đủ mọi nhóm" chưa tới 0.5.
   Hướng thử là truy xuất theo từng ý của câu hỏi, rồi gộp kết quả.
2. Từ chối trả lời cần tín hiệu khác cosine top-1, ví dụ chấm ở tầng trả lời theo `answer_rubric`.

Số liệu đầy đủ: `test/comparison.md`, `test/pipelines.md`, `test/text_versions.md` (test) và `comparison.md`,
`pipelines.md`, `text_versions.md`, `khop_onto_dev.md` (dev).
