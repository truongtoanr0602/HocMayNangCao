# P2 tìm căn cứ bằng ontology và k-hop

Khi chọn `--pipeline p2`, hệ thống tìm trên Text v2, đi tối đa hai bước theo các luật của đồ thị, tỉa nhánh rồi lấy toàn văn Text v1. P1 tiếp tục là lựa chọn mặc định khi không chỉ định phương pháp.

## Chạy và đọc đường đi

```powershell
python -m legal_kg.ask "Nghỉ hằng năm được bao nhiêu ngày?" --pipeline p2
python -m legal_kg.ask --pipeline p2 --dev-id q015 --hops 2 --html output/kg/ask/p2-ontology-q015.html --json output/kg/ask/p2-ontology-q015.json
```

Trong [ví dụ q015](../output/kg/ask/p2-ontology-q015.html), nguồn E04 được tìm qua hai bước.

1. R3 đi từ điểm b khoản 3 Điều 3 Thông tư 10/2020 đến khoản 1 Điều 21 Bộ luật Lao động 2019 theo quan hệ viện dẫn.
2. R2 đi từ khoản này đến khoản 1 Điều 1 Thông tư 10/2020 theo chiều ngược của quan hệ hướng dẫn.

[JSON của q015](../output/kg/ask/p2-ontology-q015.json) ghi các bước trong `inference.evidence`, kể cả khi nhiều Khoản và Điểm đã gộp vào một Điều. Trường `trace` cho biết những đường đi khác, lý do lọc và mã nguồn E01, E02… Với câu hỏi nhập tự do, xem `models.<tên mô hình>.inference`. [Câu hỏi nghỉ hằng năm](../output/kg/ask/p2-nghi-hang-nam.html) minh họa trường hợp sau khi lọc, các nguồn hiển thị chỉ cần một bước hoặc tìm được trực tiếp.

| Tùy chọn cùng `--pipeline p2` | Cách hoạt động |
|---|---|
| `--hops 1` | Áp dụng các luật ontology tối đa một bước |
| `--hops 2` | Mặc định, tối đa hai bước |
| `--hops 3` | Mở rộng tối đa ba bước để khảo sát |
| `--p2-one-hop` | P2 một bước trước khi tích hợp ontology, giữ ánh xạ v1 |
| `--p2-native` | P2 gốc tra và lấy nguồn trên v2 |
| `--text-version v1` | Đối chứng một bước trực tiếp trên v1 |

Giới hạn bước được đặt trước cho mỗi lần chạy. Các chế độ đối chứng dùng riêng, không ghép với `--hops`. Với `--gemini`, hệ thống chỉ xuất câu trả lời và thông tin kiểm soát được phép công bố. Các bước suy diễn dùng để chọn văn bản. Mỗi nhận định vẫn cần trích dẫn khớp với nội dung nguồn.

## Quy tắc truy xuất

[Ontology](../legal_kg/ontology.py) mô tả vai trò của tám văn bản, các cấp đơn vị pháp luật, quan hệ và luật. [Bộ suy diễn Python](../legal_kg/onto_reasoner.py) duyệt đồ thị theo chiều rộng. [Bản xuất OWL/Turtle](../output/kg/ontology/legal_kg.ttl) dùng để xem cấu trúc và siêu dữ liệu luật. Các luật được thực thi trong Python.

| Luật | Ý nghĩa khi tra cứu | Trọng số |
|---|---|---:|
| R1 | Từ Khoản hoặc Điểm lên Điều cha | 1,0 |
| R2, R2b | Tìm văn bản hướng dẫn hoặc đi đến quy định được hướng dẫn | 1,0 |
| R2c | Từ nút con tìm hướng dẫn của Điều cha để kiểm tra phạm vi | 1,0 |
| R3 | Đi tới quy định được viện dẫn | 0,9 |
| R4 | Tìm quy định viện dẫn ngược lại nút đang xét | 0,7 |
| R5 | Tìm căn cứ xử phạt có viện dẫn trực tiếp đến luật | 0,9 |
| R6 | Tìm ứng viên chế tài có cụm từ trùng tiêu đề Điều | 0,7 |

R6 chỉ được xét khi câu hỏi có dấu hiệu hỏi về chế tài và mẫu duyệt khớp dữ liệu. Trên bộ hiện tại, [50 quyết định cũ](../evaluation/ontology_title_match_review.jsonl) khớp cả tiêu đề, đích và trích đoạn. Cả 50 mẫu được đánh dấu đúng. Đây là kiểm tra mẫu trên [171 liên kết suy ra](../output/kg/ontology/derived_edges.jsonl). Trùng từ với tiêu đề chưa đủ để kết luận một chế tài áp dụng. Hệ thống tái tạo các liên kết từ dữ liệu hiện tại lúc khởi tạo và bỏ qua R6 nếu mẫu không còn khớp.

- Năm nút cosine đầu tiên được giữ làm điểm xuất phát. Mỗi bước nhân điểm đang có với 0,9 và trọng số luật. Một nút xét tối đa 15 liên kết, tránh quay lại nút đã gặp, cấm hai bước R4 liên tiếp và dừng nhánh tại R6.
- Hệ thống ưu tiên các nút trực tiếp và liên kết một bước theo thứ tự nút xuất phát. Sau đó hệ thống giữ chỗ cho ứng viên theo số ý trước khi xét các nhánh suy diễn bổ sung theo điểm. Vì còn bước gộp nguồn, thứ tự hiển thị có thể khác thứ tự giảm dần của điểm. Điểm KG không phải xác suất đúng của câu trả lời.
- Với nhánh chỉ có viện dẫn ngược từ bước hai trở đi, bộ lọc yêu cầu hai cụm hai từ khớp nếu câu hỏi có đủ cụm. Các kết quả vector trực tiếp hoặc Điều được nêu rõ vẫn được bảo vệ ở bước tỉa. Một liên kết hợp lệ vẫn có thể ít liên quan đến tình huống người hỏi.
- Trước khi gửi cho Gemini, hệ thống [ánh xạ và gộp](../legal_kg/p2_context.py) theo cùng mã nút, kiểm tra phiên bản, giữ tối đa 10 nguồn và 12.000 ký tự cả phần dẫn. Không chạy thêm lượt tìm bằng vector v1.

## Kết quả kiểm tra trên DEV

| Phương pháp | Đủ căn cứ | Đủ căn cứ câu nhiều ý | Có nguồn từ bước 2 trở đi | Ký tự trung bình | Trung vị truy xuất và đóng gói |
|---|---:|---:|---:|---:|---:|
| P1 | 76/85 | 15/21 | 0/99 | 9.479 | 2,14 ms |
| P2 một bước có ánh xạ, tắt ontology | 75/85 | 14/21 | 0/99 | 6.622 | 2,30 ms |
| P2 ontology 1 bước | 75/85 | 14/21 | 0/99 | 6.701 | 2,44 ms |
| **P2 ontology 2 bước** | **75/85** | **14/21** | **29/99** | **6.705** | **2,72 ms** |
| P2 ontology 3 bước | 75/85 | 14/21 | 37/99 | 6.776 | 3,06 ms |

P2 hai bước giữ nguyên tập câu đủ căn cứ của P2 một bước. Trong 29 câu có đường đi hai bước, 28 câu có ít nhất một nút ở bước hai mà trước đây không có chính nút đó hoặc tổ tiên của nó trong ngữ cảnh. Điều này cho thấy phạm vi truy xuất thay đổi. Độ phủ căn cứ chưa tăng. Mức hai bước cho phép nối luật với chi phí thấp hơn ba bước trong lần đo trên máy này.

Độ đủ căn cứ đòi hỏi mỗi nhóm tham chiếu đều có trích đoạn trong nguồn cuối cùng. Tập DEV có 99 câu, 85 câu cần căn cứ và 21 câu nhiều ý. Thời gian tính từ vector có sẵn đến lúc đóng gói, lấy trung vị năm lượt sau khi làm nóng, loại trừ nạp mô hình và chỉ mục, mã hóa câu hỏi, chấm từ khóa và gọi Gemini. Các quyết định lọc đã được kiểm tra trên chính tập DEV. Kết quả chưa đo độ đúng của câu trả lời sinh ra hoặc khả năng khái quát trên TEST.

Chạy `python -B -X utf8 -m evaluation.study.p2_compare` để tạo [bảng theo từng câu](../output/kg/study/p2_comparison.json). Chạy `python -B -X utf8 -m legal_kg.ontology` để xuất lại ontology. Hai lệnh đều chạy ngoại tuyến.
