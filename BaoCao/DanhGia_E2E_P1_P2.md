# Đánh giá P1 và P2 với Gemini

Đợt DEV gồm 10 câu mẫu chạy qua cả hai phương pháp với `gemini-3.1-flash-lite`. Có 10 cặp hợp lệ có cùng bước chuẩn bị câu hỏi.
P1 dùng Text v1. P2 tìm trên Text v2, suy diễn tối đa hai bước, tỉa rồi lấy toàn văn v1. Cả hai sử dụng vector truy vấn được tính trên CPU và tìm kiếm cosine cục bộ.

## Kết quả chấm sơ bộ

Gemini chấm theo tiêu chí và nguồn tham chiếu, không thấy tên phương pháp. Số liệu này chưa có xác nhận độc lập của người duyệt. Mẫu số đi kèm từng tỷ lệ. Các chỉ số chất lượng loại lỗi dịch vụ và các phiếu chưa chấm.

| Chỉ số | P1 | P2 |
|---|---:|---:|
| Số phản hồi hợp lệ | 10 | 10 |
| Lỗi kiểm soát hoặc dịch vụ | 0 | 0 |
| Số phiếu AI đã chấm | 10 | 10 |
| Trả lời đầy đủ | 0 | 4 |
| Trả lời một phần | 0 | 1 |
| Hỏi thêm | 4 | 1 |
| Từ chối | 6 | 4 |
| Answer Accuracy | 20.0% (2/10) | 70.0% (7/10) |
| Trạng thái khớp với nhãn kỳ vọng | 0.0% (0/10) | 50.0% (5/10) |
| Đúng và đủ khi cần trả lời đầy đủ | 0.0% (0/8) | 50.0% (4/8) |
| Answer Completeness | 0.0% (0/11) | 54.5% (6/11) |
| Faithfulness theo nhận định | — | 100.0% (14/14) |
| Faithfulness theo câu đã trả lời | — | 100.0% (5/5) |
| Citation Accuracy | — | 100.0% (17/17) |
| Citation Completeness | — | 100.0% (14/14) |
| False Refusal Rate | 75.0% (6/8) | 37.5% (3/8) |
| False Answer Rate | 0.0% (0/2) | 0.0% (0/2) |
| Số đoạn trích đã khớp nguyên văn | 0 | 22 |

Answer Accuracy dùng đánh giá tổng thể của AI, gồm cả việc hỏi thêm hay từ chối hợp lý. Chỉ số đúng và đủ yêu cầu trạng thái trả lời đầy đủ cùng kết luận đúng cho các câu có đáp án. Chỉ chấm Faithfulness khi có nhận định. Citation Accuracy tính theo từng cặp nhận định và nguồn. Dấu gạch ngang biểu thị thiếu mẫu số. Khớp nguyên văn chỉ xác nhận đoạn trích tồn tại trong nguồn.

## Các trường hợp hỏi thêm hoặc từ chối

Mỗi câu được tính một lần theo lỗi ở bản nháp cuối. Trường hợp thiếu trích dẫn gồm cả khi đoạn trích khớp nhiều nguồn đã dẫn nên không thể xác định duy nhất nguồn của nhận định.

| Bước dừng hoặc lý do chính | P1 | P2 |
|---|---:|---:|
| Dừng trước khi sinh bản nháp | 3 | 2 |
| Không khớp được trích dẫn với một nguồn duy nhất | 6 | 0 |
| Số liệu chưa được căn cứ hỗ trợ | 1 | 2 |
| Kiểm chứng nội dung hoặc lỗi khác | 0 | 1 |

## Hiệu suất cho một câu hỏi

| Chỉ số | P1 | P2 |
|---|---:|---:|
| Số lượt có đủ số liệu token | 10 | 10 |
| Token đầu vào TB | 14977.7 | 14530.5 |
| Token đầu ra TB gồm suy luận | 1236.4 | 1551.0 |
| Token Consumption TB | 16214.1 | 16081.5 |
| Chi phí ước tính TB (USD) | 0.005599 | 0.005959 |
| Embedding P50 (ms) | 276.5 | 275.4 |
| Embedding P95 (ms) | 590.2 | 590.2 |
| Sinh bản nháp P50 (ms) | 9144.0 | 9039.0 |
| Sinh bản nháp P95 (ms) | 33336.0 | 19921.0 |
| End-to-end P50 (ms) | 26483.5 | 31116.5 |
| End-to-end P95 (ms) | 63786.0 | 65523.0 |

Thời gian gồm chuẩn bị, embedding, truy xuất, gọi Gemini, chờ giới hạn tốc độ và kiểm chứng. Loại thời gian nạp mô hình và chấm điểm. Thời gian sinh nháp chỉ tính các lượt có sinh nháp. Khi ước tính từng phương pháp chạy riêng, mỗi bên được tính cả phần chuẩn bị dùng chung.

Sổ chi phí tăng 0.138602 USD kể từ khi bắt đầu đợt mới. Tổng cộng 0.568715 USD trên mức 1 USD, gồm chấm điểm, lịch sử và các khoản dự phòng khi thiếu phản hồi. Ước tính theo [bảng giá Gemini cho văn bản](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite).

## Phạm vi

Chỉ đánh giá Gemini trên mẫu DEV. Báo cáo truy xuất DEV và TEST dùng các vector lưu sẵn. Không suy rộng kết quả của 10 câu sang toàn bộ tập TEST.

# Đánh giá truy xuất trên DEV

Cả hai phương pháp dùng cùng encoder và cùng ngân sách nguồn. P2 lấy toàn văn v1 sau khi tìm trên v2.
Các cấu hình P2 trên DEV đều ánh xạ về v1. P2 mặc định dùng ontology tối đa hai bước và có tỉa.
P2 KG dùng mở rộng một bước không có luật ontology. P2 Dense chỉ tìm vector.

## Toàn tập

Có 85 câu có căn cứ và 14 câu thiếu căn cứ. Chỉ các câu có căn cứ được chấm xếp hạng. MRR chỉ áp dụng cho câu có một nhóm căn cứ.

| Cấu hình | P@5 | Group R@5 | Group R@10 | MRR@10 | nDCG@10 | Evidence Recall | Đủ căn cứ |
|---|---:|---:|---:|---:|---:|---:|---:|
| P1 | 48.00% | 88.43% | 92.35% | 0.8275 | 0.7622 | 92.35% | 89.41% |
| P2 Dense | 33.41% | 80.98% | 88.63% | 0.7682 | 0.5655 | 88.63% | 84.71% |
| P2 KG | 33.41% | 80.98% | 90.78% | 0.7746 | 0.7012 | 91.37% | 88.24% |
| P2 Ontology 1-hop | 33.41% | 80.98% | 90.78% | 0.7746 | 0.7029 | 91.37% | 88.24% |
| P2 Ontology 2-hop (không tỉa) | 33.41% | 80.98% | 90.78% | 0.7746 | 0.7012 | 91.37% | 88.24% |
| P2 | 33.41% | 80.98% | 90.78% | 0.7746 | 0.7021 | 91.37% | 88.24% |
| P2 Ontology 3-hop | 33.41% | 80.98% | 90.78% | 0.7746 | 0.7021 | 91.37% | 88.24% |

| Cấu hình | Hop TB | Node truy xuất TB | Node sau tỉa TB | Tỷ lệ tỉa | Recall tăng nhờ KG | Recall mất do tỉa | Nguồn TB | P50 (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 | — | 30.00 | 30.00 | 0.00% | 0.00% | 0.00% | 9.36 | 3.069 | 3.647 |
| P2 Dense | — | 30.00 | 30.00 | 0.00% | 0.00% | 0.00% | 7.02 | 3.164 | 4.281 |
| P2 KG | — | 38.03 | 38.03 | 0.00% | 2.75% | 0.00% | 5.70 | 3.152 | 4.284 |
| P2 Ontology 1-hop | 0.99 | 37.18 | 36.47 | 1.90% | 2.75% | 0.00% | 5.68 | 3.995 | 7.033 |
| P2 Ontology 2-hop (không tỉa) | 1.31 | 49.94 | 49.94 | 0.00% | 4.51% | 0.00% | 5.68 | 4.244 | 6.936 |
| P2 | 1.28 | 49.94 | 44.25 | 11.39% | 4.51% | 0.00% | 5.67 | 3.997 | 6.667 |
| P2 Ontology 3-hop | 1.47 | 69.88 | 58.97 | 15.61% | 4.51% | 0.00% | 5.67 | 3.655 | 9.206 |

- Group Recall@5 của P2 trừ P1 là -7.45 điểm phần trăm. Khoảng tin cậy 95% theo bootstrap ghép cặp từ -14.12 đến -1.18.
- Evidence Recall của P2 trừ P1 là -0.98 điểm phần trăm. Khoảng tin cậy 95% theo bootstrap ghép cặp từ -3.14 đến +1.18.

## Cách đọc

- Precision chia số node đúng khác nhau cho K. nDCG dùng nhãn nhị phân trên tập node được chấp nhận. Nhãn v2 có thể thiếu node liên quan ngoài các kết quả đã duyệt.
- Group Recall tính theo nhóm căn cứ. Evidence Recall yêu cầu đoạn trích khớp với nguồn và phiên bản sau ánh xạ.
- Hop là độ sâu lớn nhất của các đường ontology có nguồn được giữ lại, lấy trung bình trên mọi câu, kể cả 0.
- Tỷ lệ tỉa lấy tổng node bị tỉa chia tổng node duy nhất từng câu trước giới hạn ứng viên. Các cột tăng và mất đo chênh lệch Recall ngay tại bước mở rộng và tỉa.
- Thời gian từ vector lưu sẵn đến khi gộp nguồn, không gồm embedding hoặc Gemini.

# Đánh giá truy xuất trên TEST

Cả hai phương pháp dùng cùng encoder và cùng ngân sách nguồn. P2 lấy toàn văn v1 sau khi tìm trên v2.
Các cấu hình P2 trên DEV đều ánh xạ về v1. P2 mặc định dùng ontology tối đa hai bước và có tỉa.
P2 KG dùng mở rộng một bước không có luật ontology. P2 Dense chỉ tìm vector.

## Toàn tập

Có 84 câu có căn cứ và 14 câu thiếu căn cứ. Chỉ các câu có căn cứ được chấm xếp hạng. MRR chỉ áp dụng cho câu có một nhóm căn cứ.

| Cấu hình | P@5 | Group R@5 | Group R@10 | MRR@10 | nDCG@10 | Evidence Recall | Đủ căn cứ |
|---|---:|---:|---:|---:|---:|---:|---:|
| P1 | 51.67% | 93.45% | 95.83% | 0.9233 | 0.8261 | 95.83% | 91.67% |
| P2 | 36.43% | 85.32% | 95.83% | 0.8189 | 0.7314 | 96.43% | 94.05% |

| Cấu hình | Hop TB | Node truy xuất TB | Node sau tỉa TB | Tỷ lệ tỉa | Recall tăng nhờ KG | Recall mất do tỉa | Nguồn TB | P50 (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 | — | 30.00 | 30.00 | 0.00% | 0.00% | 0.00% | 9.51 | 1.683 | 2.580 |
| P2 | 1.30 | 45.40 | 41.76 | 8.02% | 3.57% | 0.00% | 5.44 | 3.238 | 7.409 |

- Group Recall@5 của P2 trừ P1 là -8.13 điểm phần trăm. Khoảng tin cậy 95% theo bootstrap ghép cặp từ -14.48 đến -2.38.
- Evidence Recall của P2 trừ P1 là +0.60 điểm phần trăm. Khoảng tin cậy 95% theo bootstrap ghép cặp từ -2.98 đến +4.17.

## Các câu bổ sung sau 40 câu đầu

Có 66 câu có căn cứ và 12 câu thiếu căn cứ. Chỉ các câu có căn cứ được chấm xếp hạng. MRR chỉ áp dụng cho câu có một nhóm căn cứ.

| Cấu hình | P@5 | Group R@5 | Group R@10 | MRR@10 | nDCG@10 | Evidence Recall | Đủ căn cứ |
|---|---:|---:|---:|---:|---:|---:|---:|
| P1 | 53.03% | 91.67% | 94.70% | 0.9220 | 0.8120 | 94.70% | 89.39% |
| P2 | 37.58% | 85.86% | 94.70% | 0.8528 | 0.7340 | 95.45% | 92.42% |

| Cấu hình | Hop TB | Node truy xuất TB | Node sau tỉa TB | Tỷ lệ tỉa | Recall tăng nhờ KG | Recall mất do tỉa | Nguồn TB | P50 (ms) | P95 (ms) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| P1 | — | 30.00 | 30.00 | 0.00% | 0.00% | 0.00% | 9.41 | 1.671 | 2.883 |
| P2 | 1.31 | 46.51 | 42.68 | 8.24% | 3.03% | 0.00% | 5.37 | 3.292 | 7.409 |

- Group Recall@5 của P2 trừ P1 là -5.81 điểm phần trăm. Khoảng tin cậy 95% theo bootstrap ghép cặp từ -12.12 đến +0.00.
- Evidence Recall của P2 trừ P1 là +0.76 điểm phần trăm. Khoảng tin cậy 95% theo bootstrap ghép cặp từ -3.79 đến +5.30.

## Cách đọc

- Precision chia số node đúng khác nhau cho K. nDCG dùng nhãn nhị phân trên tập node được chấp nhận. Nhãn v2 có thể thiếu node liên quan ngoài các kết quả đã duyệt.
- Group Recall tính theo nhóm căn cứ. Evidence Recall yêu cầu đoạn trích khớp với nguồn và phiên bản sau ánh xạ.
- Hop là độ sâu lớn nhất của các đường ontology có nguồn được giữ lại, lấy trung bình trên mọi câu, kể cả 0.
- Tỷ lệ tỉa lấy tổng node bị tỉa chia tổng node duy nhất từng câu trước giới hạn ứng viên. Các cột tăng và mất đo chênh lệch Recall ngay tại bước mở rộng và tỉa.
- Thời gian từ vector lưu sẵn đến khi gộp nguồn, không gồm embedding hoặc Gemini.
