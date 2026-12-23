# Đối chứng P2 một bước tìm trên Text v2 và lấy căn cứ từ Text v1

Báo cáo này ghi lại lần đo trước khi tích hợp ontology. Dùng `--pipeline p2 --p2-one-hop` để tái lập. Xem [P2 hiện tại](P2_Ontology_KHop.md) để đối chiếu với suy diễn nhiều bước.

**Trên 85 câu DEV có căn cứ tham chiếu, P2 mới tìm đủ căn cứ cho 75 câu.** P2 dùng toàn Text v2 đạt 69 câu. Nếu ánh xạ thẳng sang Text v1, kết quả là 72 câu. Sau bước tỉa nhánh và gộp nguồn, lượng văn bản trung bình giảm 18,9% so với ánh xạ thẳng.

## Luồng xử lý

1. Mã hóa câu hỏi một lần, tìm theo cosine trong chỉ mục Text v2. Giữ 30 kết quả xếp hạng trực tiếp và mở rộng từ 5 nút đầu qua Điều cha, viện dẫn, hướng dẫn hoặc quy định chi tiết. Mỗi đường đi chỉ có một bước.
2. Khi số nút xuất phát và nút liên kết vượt giới hạn nguồn, lọc nhánh trên Text v2. Bước này bảo vệ kết quả trực tiếp, Điều cha, nút có nhiều nút xuất phát cùng trỏ tới, số Điều được nêu rõ và nút có cụm từ liên quan đến câu hỏi hoặc từng ý. Với các nhánh yếu còn lại, giữ tối đa một nút theo thứ tự mở rộng của mỗi nút xuất phát. Giới hạn số ứng viên vẫn áp dụng sau khi lọc.
3. Dùng `node_id` để lấy toàn văn từ kho Text v1 của P1. Kiểm tra mã phiên bản, đồ thị, văn bản nguồn và đường dẫn cấu trúc. Chỉ mục vector Text v1 không tham gia xếp hạng.
4. Dành chỗ cho Khoản và Điểm cụ thể trước khi gộp vào Điều. Chỉ gộp khi văn bản cha chứa nguyên văn phần thân và các dòng dẫn của nút con. Nếu Điều quá dài, giữ các đơn vị nhỏ vừa ngân sách. Giới hạn mặc định là 10 nguồn, tổng cộng 12.000 ký tự phần dẫn và nội dung. Các vị trí trích dẫn xác định được duy nhất vẫn trỏ về đơn vị cụ thể.
5. Khi bật `--gemini`, hệ thống kiểm tra mức đủ căn cứ cho từng ý, sinh câu trả lời, đối chiếu các nhận định và trích dẫn, rồi kiểm tra riêng tư trước khi trả lời.

## Hai ví dụ trên dữ liệu thật

**Cắt tỉa khi có nhiều nhánh.** Câu [q073](../output/kg/ask/p2-q073.html) về hợp đồng sáu tháng của người lao động nước ngoài có 95 nút ứng viên sau mở rộng. Bộ lọc loại 24 nút liên kết yếu trước khi lấy 30 ứng viên đầu. Bước đóng gói giữ 4 nguồn, gộp 8 nút thuộc Điều 2 thành một nguồn và vẫn đủ căn cứ tham chiếu. [Kết quả chi tiết](../output/kg/ask/p2-q073.json) ghi lý do `weak_branch` cho mỗi nút đã tỉa.

**Gộp nguồn cho câu có hai ý.** Ở câu [q135](../output/kg/ask/p2-q135.html), Điều 53 bao gồm cả điểm d khoản 2. Hệ thống gộp năm nút thuộc Điều 53 thành nguồn E01 và giữ riêng khoản 2 Điều 59 ở E04. Sáu nguồn sau khi gộp có 7.335 ký tự, đủ hai nhóm căn cứ tham chiếu. Chạy lại bằng mô hình cục bộ với [câu hỏi nhập trực tiếp](../output/kg/ask/p2-full-query.json) cho cùng bộ nguồn và nội dung như khi dùng [vector DEV đã lưu](../output/kg/ask/p2-q135.json).

## Kết quả đo trên DEV

| Cấu hình | Đủ căn cứ | Đủ căn cứ câu nhiều ý | Nguồn trung bình | Ký tự trung bình | Trung vị truy xuất và đóng gói |
|---|---:|---:|---:|---:|---:|
| P1 tìm và lấy nguồn v1 | 76/85 | 15/21 | 9,36 | 9.479 | 1,440 ms |
| P2 tìm và lấy nguồn v2 | 69/85 | 11/21 | 10,00 | 4.331 | 1,392 ms |
| P2 ánh xạ thẳng sang v1 | 72/85 | 12/21 | 9,81 | 8.162 | Chưa đo riêng |
| **P2 tỉa nhánh và gộp nguồn v1** | **75/85** | **14/21** | **5,67** | **6.622** | **1,587 ms** |

- Trên 99 câu, hệ thống loại 102 nút liên kết yếu ở 24 câu và gộp 539 lượt nút con vào nguồn chứa chúng. Bộ lọc dựa vào từ ngữ và cấu trúc nên vẫn có thể giữ nhánh ít liên quan hoặc bỏ qua liên kết diễn đạt bằng từ khác.
- So với P2 dùng toàn v2, sáu câu mới có đủ căn cứ là `q034`, `q046`, `q077`, `q094`, `q128` và `q173`. Không có câu nào từ đủ chuyển thành thiếu trên tập này. P2 mới đưa vào nhiều ký tự hơn P2 dùng toàn v2.
- So với P1, P2 mới có thêm `q135` nhưng còn thiếu căn cứ ở `q139` và `q163`. P1 tiếp tục là lựa chọn mặc định của dự án. Chọn `--pipeline p2 --p2-one-hop` để dùng luồng này.

### Cách đo và giới hạn

Mỗi câu chỉ đạt khi mọi nhóm căn cứ đều có đoạn trích nguyên văn tại đúng phiên bản và đúng nút hoặc nút cha chứa đoạn đó. Các chỉ số số nguồn, ký tự và thời gian tính trên cả 99 câu. Chỉ số đủ căn cứ dùng 85 câu có căn cứ tham chiếu. [Recall nhóm theo thứ hạng](TomTat_P1_P2_TextV1_TextV2.md) đo một bước khác.

Cả hai chỉ mục có 4.534 vector, mỗi vector có 1.024 chiều. Text v2 rút ngắn 538 Điều có Khoản. Các Khoản, Điểm và Điều còn lại giữ nguyên. Khi đã có vector, phép tính cosine trên hai chỉ mục có cùng kích thước. Lần đo này P2 mới tốn thêm khoảng 0,20 ms so với P2 gốc.

Thời gian tính từ vector câu hỏi đã lưu đến lúc đóng gói nguồn. Sau một lượt làm nóng, chương trình xoay thứ tự các phương pháp và lấy trung vị của năm lượt cho từng câu. Số liệu loại trừ nạp mô hình, nạp chỉ mục, mã hóa câu hỏi, chấm điểm từ khóa và gọi Gemini. Số ký tự chưa bao gồm siêu dữ liệu và hướng dẫn cho mô hình. Các phép đo này chưa cho biết thời gian trả lời đầu cuối, chi phí token hay độ đúng của câu trả lời Gemini mới. Hai mươi câu trả lời đã lưu thuộc lần chạy cũ.

## Tái lập ngoại tuyến

Chạy từ thư mục gốc dự án với chỉ mục và vector DEV đã lưu. [Bảng đo gốc](../output/kg/study/p2_one_hop_comparison.json) đã được lưu riêng. Lệnh đầu tạo bảng mới có cả chế độ `p2_one_hop`. Các lệnh sau tạo ví dụ và đối chiếu nguồn mới với P2 gốc.

```powershell
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
python -B -X utf8 -m evaluation.study.p2_compare
python -B -X utf8 -m legal_kg.ask --pipeline p2 --p2-one-hop --dev-id q073 --json output/kg/ask/p2-q073.json --html output/kg/ask/p2-q073.html
python -B -X utf8 -m legal_kg.ask --pipeline p2 --p2-one-hop --dev-id q135 --json output/kg/ask/p2-q135.json --html output/kg/ask/p2-q135.html
python -B -X utf8 -m legal_kg.ask --pipeline p2 --p2-native --dev-id q135
python -B -X utf8 -m legal_kg.ask "Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?" --pipeline p2 --p2-one-hop --json output/kg/ask/p2-full-query.json
```
