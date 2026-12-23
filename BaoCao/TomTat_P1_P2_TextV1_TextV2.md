# Tóm tắt P1, P2, Text v1 và Text v2 trong dự án tra cứu pháp luật

**Text v1 và Text v2 quyết định nội dung được chuyển thành vector. P1 và P2 quyết định cách tìm căn cứ cho câu hỏi.** Bốn cấu hình bên dưới dùng cùng phiên bản Text từ lúc tìm đến lúc lấy nguồn. Lệnh `--pipeline p2` hiện [tìm trên Text v2, suy diễn tối đa hai bước, tỉa nhánh rồi lấy nguồn Text v1](P2_Ontology_KHop.md).

## 1. Text v1 và Text v2 lưu nội dung gì?

Cả hai phiên bản đều tạo văn bản cho **4.534 nút Điều, Khoản, Điểm** trên cùng đồ thị tri thức (KG). Mỗi nút có tên văn bản, số hiệu, địa chỉ trong văn bản, phần dẫn nếu có và nội dung chính. Mô hình `vn-embedding` chuyển văn bản này thành vector để tìm kiếm theo nghĩa.

| Phiên bản | Nội dung của nút Điều | Lợi ích và hạn chế |
|---|---|---|
| **Text v1** | Giữ toàn bộ Điều, gồm cả các Khoản và Điểm bên trong. | Tìm được Điều có thể cung cấp đủ ngữ cảnh cho nhiều ý. Một phần nội dung lặp lại ở các nút con. |
| **Text v2** | Nếu Điều có Khoản, chỉ giữ tiêu đề và phần dẫn trước Khoản đầu tiên. Các nút Khoản, Điểm và Điều không có Khoản giữ nguyên. | Giảm trùng lặp và giảm khoảng 23,1% tổng số ký tự đưa vào mô hình. Muốn lấy quy định chi tiết, hệ thống cần tìm đúng nút con. |

Ví dụ, phần nội dung chính của **Điều 113 Bộ luật Lao động 2019** dài 1.560 ký tự với v1. Với v2, phần này chỉ còn 23 ký tự, “Điều 113. Nghỉ hằng năm”. Các Khoản vẫn có nút riêng. Khi P2 bổ sung Điều cha, lượng thông tin nhận được vì thế phụ thuộc vào phiên bản Text.

## 2. P1 và P2 tìm căn cứ như thế nào?

| Cách truy xuất | Cách hoạt động | Khi nào hữu ích? |
|---|---|---|
| **P1 – Tìm theo độ tương đồng** | Chuyển câu hỏi thành vector, so sánh với các vector nút bằng độ tương đồng cosine rồi lấy các nút có điểm cao nhất. | Phù hợp khi câu hỏi mô tả sát nội dung cần tìm. Có thể bỏ sót căn cứ liên quan nếu cách diễn đạt khác xa câu hỏi. |
| **P2 – Mở rộng qua đồ thị** | Lấy 5 nút có điểm cosine cao nhất trên phiên bản Text đã chọn. Bổ sung Điều cha và các nút liên kết trực tiếp qua quan hệ viện dẫn, hướng dẫn hoặc quy định chi tiết theo cả hai chiều. | Hữu ích khi câu hỏi cần nhiều căn cứ có liên kết. Nút bổ sung có thể đẩy một kết quả phù hợp khỏi danh sách. |

Trong phép so sánh lịch sử này, P2 mở rộng **một bước**. Dùng `--p2-one-hop` để tái lập chế độ một bước có ánh xạ sang v1. Hệ thống ưu tiên 5 nút ban đầu, đến các nút bổ sung, rồi mới đến phần còn lại của bảng xếp hạng cosine. Phép đo truy xuất bên dưới giới hạn kết quả ở 10 nút, tối đa 12.000 ký tự nội dung chính. Bước đóng gói nguồn cho Gemini còn tính cả phần dẫn.

## 3. Cùng dùng Text v2, P1 và P2 khác nhau ra sao?

> “Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?” — câu `q135` trong [tập DEV](../evaluation/dev.jsonl)

- **P1 + Text v2** tìm được điểm d khoản 2 Điều 53 Luật Bảo hiểm xã hội 2024 về thời gian nghỉ. Trong 10 kết quả đầu, còn thiếu căn cứ tính tiền mỗi ngày.
- **P2 + Text v2** đi ngược liên kết viện dẫn từ khoản 2 Điều 53 đến khoản 2 Điều 59 và đưa căn cứ tính tiền vào vị trí thứ 9. Nhờ đó, 10 kết quả đầu bao phủ cả hai ý của câu hỏi.

## 4. Kết quả so sánh và cấu hình được chọn

Bảng dưới dùng cùng mô hình `vn-embedding` và cùng giới hạn 10 nút, 12.000 ký tự cho cả hai cách truy xuất (`p1-budget` và `p2`). **Recall nhóm @k** là tỷ lệ nhóm căn cứ tìm được trong k kết quả đầu, tính trung bình trên 85 câu có đáp án của tập DEV. Chỉ số này đo độ bao phủ căn cứ. Độ chính xác của câu trả lời cuối cùng cần được đánh giá riêng.

| Cấu hình | Recall nhóm @5 | Recall nhóm @10 |
|---|---:|---:|
| P1 + Text v1 | 88,4% | 92,4% |
| P2 + Text v1 | 88,4% | 90,2% |
| P1 + Text v2 | 81,0% | 88,6% |
| P2 + Text v2 | 81,0% | 90,8% |

**Dự án chọn P1 + Text v1** vì Text v1 đạt Recall nhóm @5 cao hơn và P2 không cải thiện chỉ số chính này. Với Text v2, P2 giúp tăng độ bao phủ ở 10 kết quả đầu từ 88,6% lên 90,8%. Câu `q135` minh họa lợi ích đó.

Các số liệu DEV được tính lại từ bảng xếp hạng đã lưu. P2 + Text v2 là phép đo bổ sung trên DEV. Dự án chưa lưu kết quả TEST cho tổ hợp này.

**Tài liệu đối chiếu** · [Cấu hình đã chốt](../evaluation/frozen_config.json) · [Tạo Text v1/v2](../legal_kg/embedding_text.py) · [Truy xuất P1](../legal_kg/ask.py) · [Mở rộng P2](../legal_kg/kg_expansion.py) · [Đánh giá truy xuất](../legal_kg/retrieval_eval.py)
