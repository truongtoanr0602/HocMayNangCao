# P1 / P2 / router+P2 trên development (ngân sách 10 node, 12.000 ký tự; nhãn v2 sau pooling)

Bộ câu hỏi: 99 câu, split dev, hash `c9d7c1d32632`. Sinh tự động bởi `python -m legal_kg.retrieval_eval`.

| Cấu hình | Recall nhóm @1 | @3 | @5 | @10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 (1 nhóm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-m3/p1-budget | 0.573 | 0.704 | 0.767 | 0.886 | 0.708 | 0.694 | 0.747 |
| bge-m3/p2 | 0.573 | 0.704 | 0.767 | 0.878 | 0.708 | 0.694 | 0.746 |
| bge-m3/router-p2 | 0.620 | 0.739 | 0.802 | 0.890 | 0.743 | 0.729 | 0.798 |
| e5-base/p1-budget | 0.502 | 0.675 | 0.714 | 0.737 | 0.555 | 0.635 | 0.639 |
| e5-base/p2 | 0.502 | 0.675 | 0.714 | 0.778 | 0.555 | 0.635 | 0.645 |
| e5-base/router-p2 | 0.514 | 0.686 | 0.725 | 0.778 | 0.578 | 0.647 | 0.658 |
| e5-small/p1-budget | 0.457 | 0.655 | 0.702 | 0.755 | 0.461 | 0.635 | 0.586 |
| e5-small/p2 | 0.457 | 0.643 | 0.684 | 0.749 | 0.433 | 0.624 | 0.584 |
| e5-small/router-p2 | 0.492 | 0.667 | 0.684 | 0.749 | 0.445 | 0.624 | 0.617 |
| vn-embedding/p1-budget | 0.665 | 0.867 | 0.884 | 0.924 | 0.661 | 0.835 | 0.827 |
| vn-embedding/p2 | 0.665 | 0.867 | 0.884 | 0.902 | 0.673 | 0.835 | 0.826 |
| vn-embedding/router-p2 | 0.676 | 0.867 | 0.884 | 0.902 | 0.684 | 0.835 | 0.833 |

## So sánh cặp: group_recall@5, paired bootstrap CI 95%

| A | B | A − B | CI thấp | CI cao | Khác biệt có ý nghĩa |
|---|---|---:|---:|---:|---|
| bge-m3/p1-budget | bge-m3/p2 | +0.000 | +0.000 | +0.000 | không |
| bge-m3/p1-budget | bge-m3/router-p2 | -0.035 | -0.082 | +0.000 | không |
| bge-m3/p1-budget | e5-base/p1-budget | +0.053 | -0.035 | +0.141 | không |
| bge-m3/p1-budget | e5-base/p2 | +0.053 | -0.035 | +0.141 | không |
| bge-m3/p1-budget | e5-base/router-p2 | +0.041 | -0.049 | +0.133 | không |
| bge-m3/p1-budget | e5-small/p1-budget | +0.065 | -0.043 | +0.171 | không |
| bge-m3/p1-budget | e5-small/p2 | +0.082 | -0.029 | +0.190 | không |
| bge-m3/p1-budget | e5-small/router-p2 | +0.082 | -0.029 | +0.190 | không |
| bge-m3/p1-budget | vn-embedding/p1-budget | -0.118 | -0.194 | -0.047 | có |
| bge-m3/p1-budget | vn-embedding/p2 | -0.118 | -0.194 | -0.047 | có |
| bge-m3/p1-budget | vn-embedding/router-p2 | -0.118 | -0.194 | -0.047 | có |
| bge-m3/p2 | bge-m3/router-p2 | -0.035 | -0.082 | +0.000 | không |
| bge-m3/p2 | e5-base/p1-budget | +0.053 | -0.035 | +0.141 | không |
| bge-m3/p2 | e5-base/p2 | +0.053 | -0.035 | +0.141 | không |
| bge-m3/p2 | e5-base/router-p2 | +0.041 | -0.049 | +0.133 | không |
| bge-m3/p2 | e5-small/p1-budget | +0.065 | -0.043 | +0.171 | không |
| bge-m3/p2 | e5-small/p2 | +0.082 | -0.029 | +0.190 | không |
| bge-m3/p2 | e5-small/router-p2 | +0.082 | -0.029 | +0.190 | không |
| bge-m3/p2 | vn-embedding/p1-budget | -0.118 | -0.194 | -0.047 | có |
| bge-m3/p2 | vn-embedding/p2 | -0.118 | -0.194 | -0.047 | có |
| bge-m3/p2 | vn-embedding/router-p2 | -0.118 | -0.194 | -0.047 | có |
| bge-m3/router-p2 | e5-base/p1-budget | +0.088 | +0.006 | +0.176 | có |
| bge-m3/router-p2 | e5-base/p2 | +0.088 | +0.006 | +0.176 | có |
| bge-m3/router-p2 | e5-base/router-p2 | +0.076 | -0.004 | +0.159 | không |
| bge-m3/router-p2 | e5-small/p1-budget | +0.100 | +0.004 | +0.196 | có |
| bge-m3/router-p2 | e5-small/p2 | +0.118 | +0.020 | +0.216 | có |
| bge-m3/router-p2 | e5-small/router-p2 | +0.118 | +0.020 | +0.216 | có |
| bge-m3/router-p2 | vn-embedding/p1-budget | -0.082 | -0.149 | -0.022 | có |
| bge-m3/router-p2 | vn-embedding/p2 | -0.082 | -0.149 | -0.022 | có |
| bge-m3/router-p2 | vn-embedding/router-p2 | -0.082 | -0.149 | -0.022 | có |
| e5-base/p1-budget | e5-base/p2 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/router-p2 | -0.012 | -0.035 | +0.000 | không |
| e5-base/p1-budget | e5-small/p1-budget | +0.012 | -0.075 | +0.096 | không |
| e5-base/p1-budget | e5-small/p2 | +0.029 | -0.059 | +0.116 | không |
| e5-base/p1-budget | e5-small/router-p2 | +0.029 | -0.059 | +0.116 | không |
| e5-base/p1-budget | vn-embedding/p1-budget | -0.171 | -0.249 | -0.098 | có |
| e5-base/p1-budget | vn-embedding/p2 | -0.171 | -0.249 | -0.098 | có |
| e5-base/p1-budget | vn-embedding/router-p2 | -0.171 | -0.249 | -0.098 | có |
| e5-base/p2 | e5-base/router-p2 | -0.012 | -0.035 | +0.000 | không |
| e5-base/p2 | e5-small/p1-budget | +0.012 | -0.075 | +0.096 | không |
| e5-base/p2 | e5-small/p2 | +0.029 | -0.059 | +0.116 | không |
| e5-base/p2 | e5-small/router-p2 | +0.029 | -0.059 | +0.116 | không |
| e5-base/p2 | vn-embedding/p1-budget | -0.171 | -0.249 | -0.098 | có |
| e5-base/p2 | vn-embedding/p2 | -0.171 | -0.249 | -0.098 | có |
| e5-base/p2 | vn-embedding/router-p2 | -0.171 | -0.249 | -0.098 | có |
| e5-base/router-p2 | e5-small/p1-budget | +0.024 | -0.057 | +0.104 | không |
| e5-base/router-p2 | e5-small/p2 | +0.041 | -0.045 | +0.125 | không |
| e5-base/router-p2 | e5-small/router-p2 | +0.041 | -0.045 | +0.125 | không |
| e5-base/router-p2 | vn-embedding/p1-budget | -0.159 | -0.235 | -0.090 | có |
| e5-base/router-p2 | vn-embedding/p2 | -0.159 | -0.235 | -0.090 | có |
| e5-base/router-p2 | vn-embedding/router-p2 | -0.159 | -0.235 | -0.090 | có |
| e5-small/p1-budget | e5-small/p2 | +0.018 | +0.000 | +0.047 | không |
| e5-small/p1-budget | e5-small/router-p2 | +0.018 | +0.000 | +0.047 | không |
| e5-small/p1-budget | vn-embedding/p1-budget | -0.182 | -0.265 | -0.106 | có |
| e5-small/p1-budget | vn-embedding/p2 | -0.182 | -0.265 | -0.106 | có |
| e5-small/p1-budget | vn-embedding/router-p2 | -0.182 | -0.265 | -0.106 | có |
| e5-small/p2 | e5-small/router-p2 | +0.000 | +0.000 | +0.000 | không |
| e5-small/p2 | vn-embedding/p1-budget | -0.200 | -0.284 | -0.120 | có |
| e5-small/p2 | vn-embedding/p2 | -0.200 | -0.284 | -0.120 | có |
| e5-small/p2 | vn-embedding/router-p2 | -0.200 | -0.284 | -0.120 | có |
| e5-small/router-p2 | vn-embedding/p1-budget | -0.200 | -0.284 | -0.120 | có |
| e5-small/router-p2 | vn-embedding/p2 | -0.200 | -0.284 | -0.120 | có |
| e5-small/router-p2 | vn-embedding/router-p2 | -0.200 | -0.284 | -0.120 | có |
| vn-embedding/p1-budget | vn-embedding/p2 | +0.000 | +0.000 | +0.000 | không |
| vn-embedding/p1-budget | vn-embedding/router-p2 | +0.000 | +0.000 | +0.000 | không |
| vn-embedding/p2 | vn-embedding/router-p2 | +0.000 | +0.000 | +0.000 | không |

## Theo loại câu hỏi

| Cấu hình | Loại | Số câu | Recall nhóm @5 | Node chính @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|---:|
| bge-m3/p1-budget | direct | 8 | 0.625 | 0.625 | 0.625 |
| bge-m3/p1-budget | multi | 21 | 0.484 | 0.389 | 0.190 |
| bge-m3/p1-budget | natural | 56 | 0.893 | 0.839 | 0.893 |
| bge-m3/p2 | direct | 8 | 0.625 | 0.625 | 0.625 |
| bge-m3/p2 | multi | 21 | 0.484 | 0.389 | 0.190 |
| bge-m3/p2 | natural | 56 | 0.893 | 0.839 | 0.893 |
| bge-m3/router-p2 | direct | 8 | 1.000 | 1.000 | 1.000 |
| bge-m3/router-p2 | multi | 21 | 0.484 | 0.389 | 0.190 |
| bge-m3/router-p2 | natural | 56 | 0.893 | 0.839 | 0.893 |
| e5-base/p1-budget | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/p1-budget | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/p1-budget | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/p2 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/p2 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/p2 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/router-p2 | direct | 8 | 1.000 | 1.000 | 1.000 |
| e5-base/router-p2 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/router-p2 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-small/p1-budget | direct | 8 | 1.000 | 0.875 | 1.000 |
| e5-small/p1-budget | multi | 21 | 0.651 | 0.294 | 0.381 |
| e5-small/p1-budget | natural | 56 | 0.679 | 0.464 | 0.679 |
| e5-small/p2 | direct | 8 | 1.000 | 0.875 | 1.000 |
| e5-small/p2 | multi | 21 | 0.627 | 0.278 | 0.381 |
| e5-small/p2 | natural | 56 | 0.661 | 0.429 | 0.661 |
| e5-small/router-p2 | direct | 8 | 1.000 | 1.000 | 1.000 |
| e5-small/router-p2 | multi | 21 | 0.627 | 0.278 | 0.381 |
| e5-small/router-p2 | natural | 56 | 0.661 | 0.429 | 0.661 |
| vn-embedding/p1-budget | direct | 8 | 1.000 | 0.875 | 1.000 |
| vn-embedding/p1-budget | multi | 21 | 0.722 | 0.389 | 0.524 |
| vn-embedding/p1-budget | natural | 56 | 0.929 | 0.732 | 0.929 |
| vn-embedding/p2 | direct | 8 | 1.000 | 0.875 | 1.000 |
| vn-embedding/p2 | multi | 21 | 0.722 | 0.389 | 0.524 |
| vn-embedding/p2 | natural | 56 | 0.929 | 0.750 | 0.929 |
| vn-embedding/router-p2 | direct | 8 | 1.000 | 1.000 | 1.000 |
| vn-embedding/router-p2 | multi | 21 | 0.722 | 0.389 | 0.524 |
| vn-embedding/router-p2 | natural | 56 | 0.929 | 0.750 | 0.929 |

## Câu cần bằng chứng từ ≥ 2 văn bản

| Cấu hình | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---:|---:|---:|
| bge-m3/p1-budget | 15 | 0.456 | 0.200 |
| bge-m3/p2 | 15 | 0.456 | 0.200 |
| bge-m3/router-p2 | 15 | 0.456 | 0.200 |
| e5-base/p1-budget | 15 | 0.578 | 0.200 |
| e5-base/p2 | 15 | 0.578 | 0.200 |
| e5-base/router-p2 | 15 | 0.578 | 0.200 |
| e5-small/p1-budget | 15 | 0.644 | 0.333 |
| e5-small/p2 | 15 | 0.611 | 0.333 |
| e5-small/router-p2 | 15 | 0.611 | 0.333 |
| vn-embedding/p1-budget | 15 | 0.722 | 0.533 |
| vn-embedding/p2 | 15 | 0.722 | 0.533 |
| vn-embedding/router-p2 | 15 | 0.722 | 0.533 |

## Theo nguồn câu hỏi (team / nháp LLM đã duyệt)

| Cấu hình | Nguồn | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|
| bge-m3/p1-budget | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| bge-m3/p1-budget | team | 69 | 0.778 | 0.739 |
| bge-m3/p2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| bge-m3/p2 | team | 69 | 0.778 | 0.739 |
| bge-m3/router-p2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| bge-m3/router-p2 | team | 69 | 0.821 | 0.783 |
| e5-base/p1-budget | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/p1-budget | team | 69 | 0.713 | 0.667 |
| e5-base/p2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/p2 | team | 69 | 0.713 | 0.667 |
| e5-base/router-p2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/router-p2 | team | 69 | 0.727 | 0.681 |
| e5-small/p1-budget | llm_draft_confirmed | 16 | 0.594 | 0.375 |
| e5-small/p1-budget | team | 69 | 0.727 | 0.696 |
| e5-small/p2 | llm_draft_confirmed | 16 | 0.562 | 0.375 |
| e5-small/p2 | team | 69 | 0.713 | 0.681 |
| e5-small/router-p2 | llm_draft_confirmed | 16 | 0.562 | 0.375 |
| e5-small/router-p2 | team | 69 | 0.713 | 0.681 |
| vn-embedding/p1-budget | llm_draft_confirmed | 16 | 0.875 | 0.750 |
| vn-embedding/p1-budget | team | 69 | 0.886 | 0.855 |
| vn-embedding/p2 | llm_draft_confirmed | 16 | 0.875 | 0.750 |
| vn-embedding/p2 | team | 69 | 0.886 | 0.855 |
| vn-embedding/router-p2 | llm_draft_confirmed | 16 | 0.875 | 0.750 |
| vn-embedding/router-p2 | team | 69 | 0.886 | 0.855 |

## Từ chối trả lời theo điểm top-1

Từ chối khi cosine top-1 < ngưỡng. Ngưỡng chọn trên dev: tối đa hóa từ chối đúng với ràng buộc từ chối nhầm câu có đáp án ≤ giới hạn; `—` nghĩa là không từ chối.

| Cấu hình | Ngưỡng | Từ chối đúng | Từ chối nhầm | Câu có đáp án | Câu không trả lời được |
|---|---:|---:|---:|---:|---:|
| bge-m3/p1-budget | 0.610 | 0.357 | 0.035 | 85 | 14 |
| bge-m3/p2 | 0.610 | 0.357 | 0.035 | 85 | 14 |
| bge-m3/router-p2 | 0.610 | 0.357 | 0.035 | 85 | 14 |
| e5-base/p1-budget | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/p2 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/router-p2 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-small/p1-budget | 0.883 | 0.500 | 0.024 | 85 | 14 |
| e5-small/p2 | 0.883 | 0.500 | 0.024 | 85 | 14 |
| e5-small/router-p2 | 0.883 | 0.500 | 0.024 | 85 | 14 |
| vn-embedding/p1-budget | 0.470 | 0.571 | 0.071 | 85 | 14 |
| vn-embedding/p2 | 0.470 | 0.571 | 0.071 | 85 | 14 |
| vn-embedding/router-p2 | 0.470 | 0.571 | 0.071 | 85 | 14 |

## Câu chưa lấy đủ bằng chứng ở top 5

### bge-m3/p1-budget

- q029: Điểm b khoản 1 Điều 52 Luật BHXH 2024 quy định số ngày nghỉ tối đa khi thai từ đủ 5 đến dưới 13 tuần như thế nào?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q118: Khoản 5 Điều 3 Thông tư 10/2020/TT-BLĐTBXH quy định nội dung về tiền lương trong hợp đồng gồm những gì?
- q122: Khoản 1 Điều 6 Nghị định 12/2022/NĐ-CP quy định mức phạt tiền với tổ chức so với cá nhân như thế nào?
- q125: Tôi làm 5 năm 7 tháng, trong đó 4 năm đóng BHTN, lương 6 tháng cuối 12 triệu. Trợ cấp thôi việc tính thế nào?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q161: Lương theo sản phẩm được tính căn cứ vào đâu, và công ty có được trả lương qua tài khoản ngân hàng không?
- q165: Doanh nghiệp phải tổ chức đối thoại định kỳ tại nơi làm việc ít nhất bao lâu một lần, và quy chế dân chủ phải quy định gì về đối thoại định kỳ?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?

### bge-m3/p2

- q029: Điểm b khoản 1 Điều 52 Luật BHXH 2024 quy định số ngày nghỉ tối đa khi thai từ đủ 5 đến dưới 13 tuần như thế nào?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q118: Khoản 5 Điều 3 Thông tư 10/2020/TT-BLĐTBXH quy định nội dung về tiền lương trong hợp đồng gồm những gì?
- q122: Khoản 1 Điều 6 Nghị định 12/2022/NĐ-CP quy định mức phạt tiền với tổ chức so với cá nhân như thế nào?
- q125: Tôi làm 5 năm 7 tháng, trong đó 4 năm đóng BHTN, lương 6 tháng cuối 12 triệu. Trợ cấp thôi việc tính thế nào?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q161: Lương theo sản phẩm được tính căn cứ vào đâu, và công ty có được trả lương qua tài khoản ngân hàng không?
- q165: Doanh nghiệp phải tổ chức đối thoại định kỳ tại nơi làm việc ít nhất bao lâu một lần, và quy chế dân chủ phải quy định gì về đối thoại định kỳ?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?

### bge-m3/router-p2

- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q125: Tôi làm 5 năm 7 tháng, trong đó 4 năm đóng BHTN, lương 6 tháng cuối 12 triệu. Trợ cấp thôi việc tính thế nào?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q161: Lương theo sản phẩm được tính căn cứ vào đâu, và công ty có được trả lương qua tài khoản ngân hàng không?
- q165: Doanh nghiệp phải tổ chức đối thoại định kỳ tại nơi làm việc ít nhất bao lâu một lần, và quy chế dân chủ phải quy định gì về đối thoại định kỳ?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?

### e5-base/p1-budget

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q108: Công ty nhận người vào tập nghề 5 tháng rồi mới ký hợp đồng, có đúng không?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q113: Công ty không đăng ký nội quy lao động với cơ quan quản lý thì bị phạt bao nhiêu?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q118: Khoản 5 Điều 3 Thông tư 10/2020/TT-BLĐTBXH quy định nội dung về tiền lương trong hợp đồng gồm những gì?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q129: Người giúp việc gia đình có thuộc diện BHXH bắt buộc không và chủ nhà phải làm gì về BHXH?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?

### e5-base/p2

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q108: Công ty nhận người vào tập nghề 5 tháng rồi mới ký hợp đồng, có đúng không?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q113: Công ty không đăng ký nội quy lao động với cơ quan quản lý thì bị phạt bao nhiêu?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q118: Khoản 5 Điều 3 Thông tư 10/2020/TT-BLĐTBXH quy định nội dung về tiền lương trong hợp đồng gồm những gì?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q129: Người giúp việc gia đình có thuộc diện BHXH bắt buộc không và chủ nhà phải làm gì về BHXH?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?

### e5-base/router-p2

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q108: Công ty nhận người vào tập nghề 5 tháng rồi mới ký hợp đồng, có đúng không?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q113: Công ty không đăng ký nội quy lao động với cơ quan quản lý thì bị phạt bao nhiêu?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q129: Người giúp việc gia đình có thuộc diện BHXH bắt buộc không và chủ nhà phải làm gì về BHXH?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?

### e5-small/p1-budget

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q011: Tôi tổ chức đám cưới thì được nghỉ hưởng lương mấy ngày?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q054: Thuê người giúp việc thì chủ nhà có phải đóng BHXH cho họ không?
- q061: Làm ca đêm 8 tiếng thì được nghỉ giữa ca bao nhiêu phút?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q080: Nghỉ ốm hưởng BHXH thì được trả bao nhiêu phần trăm lương?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?
- q188: Doanh nghiệp mới thành lập phải khai trình việc sử dụng lao động trong thời hạn bao lâu?
- q191: Người đang hưởng lương hưu có thể từ chối không nhận lương hưu nữa được không?

### e5-small/p2

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q011: Tôi tổ chức đám cưới thì được nghỉ hưởng lương mấy ngày?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q054: Thuê người giúp việc thì chủ nhà có phải đóng BHXH cho họ không?
- q061: Làm ca đêm 8 tiếng thì được nghỉ giữa ca bao nhiêu phút?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q080: Nghỉ ốm hưởng BHXH thì được trả bao nhiêu phần trăm lương?
- q092: Bố tôi 76 tuổi không có lương hưu thì có được trợ cấp gì từ Nhà nước không?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?
- q188: Doanh nghiệp mới thành lập phải khai trình việc sử dụng lao động trong thời hạn bao lâu?
- q191: Người đang hưởng lương hưu có thể từ chối không nhận lương hưu nữa được không?

### e5-small/router-p2

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q011: Tôi tổ chức đám cưới thì được nghỉ hưởng lương mấy ngày?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q054: Thuê người giúp việc thì chủ nhà có phải đóng BHXH cho họ không?
- q061: Làm ca đêm 8 tiếng thì được nghỉ giữa ca bao nhiêu phút?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q080: Nghỉ ốm hưởng BHXH thì được trả bao nhiêu phần trăm lương?
- q092: Bố tôi 76 tuổi không có lương hưu thì có được trợ cấp gì từ Nhà nước không?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q159: Làm thêm vào ngày nghỉ lễ thì được làm tối đa bao nhiêu giờ một ngày, và cả năm được làm thêm tối đa bao nhiêu giờ?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?
- q188: Doanh nghiệp mới thành lập phải khai trình việc sử dụng lao động trong thời hạn bao lâu?
- q191: Người đang hưởng lương hưu có thể từ chối không nhận lương hưu nữa được không?

### vn-embedding/p1-budget

- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?

### vn-embedding/p2

- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?

### vn-embedding/router-p2

- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?

## Giao thức

- Tìm trên toàn bộ node Điều/Khoản/Điểm; chỉ dùng KG và embedding node, không BM25, không embed chunk.
- Recall nhóm cho phép node tổ tiên nếu chứa nguyên văn bằng chứng; node chính là chỉ số khắt khe hơn.
- Câu không trả lời được không tính vào Recall/MRR; chỉ dùng cho ngưỡng từ chối.
- CI 95% là paired bootstrap trên cùng câu hỏi, 10.000 mẫu, seed cố định.
- Nhãn do nhóm biên soạn và duyệt, chưa phải thẩm định của chuyên gia pháp lý.
- Nhãn v2: thêm 49 node đúng từ pooling mù; 10 do người duyệt tự quyết, 39 do người xác nhận nháp Claude. Nháp chưa xác nhận không bao giờ thành nhãn (xem `evaluation/summary.json`).
