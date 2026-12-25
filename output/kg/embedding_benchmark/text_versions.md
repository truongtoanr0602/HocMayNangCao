# Text Điều v1 và v2 trên development (nhãn v2 sau pooling)

Bộ câu hỏi: 99 câu, split dev, hash `c9d7c1d32632`. Sinh tự động bởi `python -m legal_kg.retrieval_eval`.

| Cấu hình | Recall nhóm @1 | @3 | @5 | @10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 (1 nhóm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-m3 | 0.573 | 0.704 | 0.767 | 0.886 | 0.708 | 0.694 | 0.747 |
| bge-m3/node-text-v2 | 0.537 | 0.686 | 0.749 | 0.869 | 0.724 | 0.682 | 0.711 |
| e5-base | 0.502 | 0.675 | 0.725 | 0.767 | 0.555 | 0.647 | 0.638 |
| e5-base/node-text-v2 | 0.473 | 0.635 | 0.698 | 0.753 | 0.584 | 0.612 | 0.621 |
| e5-small | 0.457 | 0.645 | 0.684 | 0.765 | 0.410 | 0.624 | 0.582 |
| e5-small/node-text-v2 | 0.378 | 0.543 | 0.590 | 0.720 | 0.502 | 0.506 | 0.526 |
| vn-embedding | 0.665 | 0.867 | 0.884 | 0.924 | 0.673 | 0.835 | 0.827 |
| vn-embedding/node-text-v2 | 0.622 | 0.771 | 0.810 | 0.886 | 0.765 | 0.741 | 0.768 |

## So sánh cặp: group_recall@5, paired bootstrap CI 95%

| A | B | A − B | CI thấp | CI cao | Khác biệt có ý nghĩa |
|---|---|---:|---:|---:|---|
| bge-m3 | bge-m3/node-text-v2 | +0.018 | -0.018 | +0.059 | không |
| bge-m3 | e5-base | +0.041 | -0.051 | +0.135 | không |
| bge-m3 | e5-base/node-text-v2 | +0.069 | -0.020 | +0.159 | không |
| bge-m3 | e5-small | +0.082 | -0.029 | +0.192 | không |
| bge-m3 | e5-small/node-text-v2 | +0.176 | +0.078 | +0.276 | có |
| bge-m3 | vn-embedding | -0.118 | -0.194 | -0.047 | có |
| bge-m3 | vn-embedding/node-text-v2 | -0.043 | -0.120 | +0.031 | không |
| bge-m3/node-text-v2 | e5-base | +0.024 | -0.067 | +0.116 | không |
| bge-m3/node-text-v2 | e5-base/node-text-v2 | +0.051 | -0.029 | +0.133 | không |
| bge-m3/node-text-v2 | e5-small | +0.065 | -0.047 | +0.175 | không |
| bge-m3/node-text-v2 | e5-small/node-text-v2 | +0.159 | +0.067 | +0.253 | có |
| bge-m3/node-text-v2 | vn-embedding | -0.135 | -0.218 | -0.057 | có |
| bge-m3/node-text-v2 | vn-embedding/node-text-v2 | -0.061 | -0.133 | +0.008 | không |
| e5-base | e5-base/node-text-v2 | +0.027 | -0.022 | +0.078 | không |
| e5-base | e5-small | +0.041 | -0.051 | +0.133 | không |
| e5-base | e5-small/node-text-v2 | +0.135 | +0.053 | +0.218 | có |
| e5-base | vn-embedding | -0.159 | -0.235 | -0.088 | có |
| e5-base | vn-embedding/node-text-v2 | -0.084 | -0.165 | -0.004 | có |
| e5-base/node-text-v2 | e5-small | +0.014 | -0.071 | +0.098 | không |
| e5-base/node-text-v2 | e5-small/node-text-v2 | +0.108 | +0.041 | +0.178 | có |
| e5-base/node-text-v2 | vn-embedding | -0.186 | -0.265 | -0.112 | có |
| e5-base/node-text-v2 | vn-embedding/node-text-v2 | -0.112 | -0.184 | -0.041 | có |
| e5-small | e5-small/node-text-v2 | +0.094 | +0.008 | +0.180 | có |
| e5-small | vn-embedding | -0.200 | -0.284 | -0.120 | có |
| e5-small | vn-embedding/node-text-v2 | -0.125 | -0.220 | -0.031 | có |
| e5-small/node-text-v2 | vn-embedding | -0.294 | -0.386 | -0.210 | có |
| e5-small/node-text-v2 | vn-embedding/node-text-v2 | -0.220 | -0.306 | -0.139 | có |
| vn-embedding | vn-embedding/node-text-v2 | +0.075 | +0.012 | +0.141 | có |

## Theo loại câu hỏi

| Cấu hình | Loại | Số câu | Recall nhóm @5 | Node chính @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|---:|
| bge-m3 | direct | 8 | 0.625 | 0.625 | 0.625 |
| bge-m3 | multi | 21 | 0.484 | 0.389 | 0.190 |
| bge-m3 | natural | 56 | 0.893 | 0.839 | 0.893 |
| bge-m3/node-text-v2 | direct | 8 | 0.625 | 0.625 | 0.625 |
| bge-m3/node-text-v2 | multi | 21 | 0.508 | 0.452 | 0.238 |
| bge-m3/node-text-v2 | natural | 56 | 0.857 | 0.839 | 0.857 |
| e5-base | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base | natural | 56 | 0.768 | 0.589 | 0.768 |
| e5-base/node-text-v2 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/node-text-v2 | multi | 21 | 0.540 | 0.460 | 0.190 |
| e5-base/node-text-v2 | natural | 56 | 0.732 | 0.607 | 0.732 |
| e5-small | direct | 8 | 1.000 | 0.875 | 1.000 |
| e5-small | multi | 21 | 0.627 | 0.278 | 0.381 |
| e5-small | natural | 56 | 0.661 | 0.393 | 0.661 |
| e5-small/node-text-v2 | direct | 8 | 0.875 | 0.875 | 0.875 |
| e5-small/node-text-v2 | multi | 21 | 0.437 | 0.365 | 0.095 |
| e5-small/node-text-v2 | natural | 56 | 0.607 | 0.500 | 0.607 |
| vn-embedding | direct | 8 | 1.000 | 0.875 | 1.000 |
| vn-embedding | multi | 21 | 0.722 | 0.389 | 0.524 |
| vn-embedding | natural | 56 | 0.929 | 0.750 | 0.929 |
| vn-embedding/node-text-v2 | direct | 8 | 1.000 | 1.000 | 1.000 |
| vn-embedding/node-text-v2 | multi | 21 | 0.659 | 0.571 | 0.381 |
| vn-embedding/node-text-v2 | natural | 56 | 0.839 | 0.804 | 0.839 |

## Câu cần bằng chứng từ ≥ 2 văn bản

| Cấu hình | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---:|---:|---:|
| bge-m3 | 15 | 0.456 | 0.200 |
| bge-m3/node-text-v2 | 15 | 0.489 | 0.267 |
| e5-base | 15 | 0.578 | 0.200 |
| e5-base/node-text-v2 | 15 | 0.556 | 0.200 |
| e5-small | 15 | 0.611 | 0.333 |
| e5-small/node-text-v2 | 15 | 0.456 | 0.067 |
| vn-embedding | 15 | 0.722 | 0.533 |
| vn-embedding/node-text-v2 | 15 | 0.656 | 0.400 |

## Theo nguồn câu hỏi (team / nháp LLM đã duyệt)

| Cấu hình | Nguồn | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|
| bge-m3 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| bge-m3 | team | 69 | 0.778 | 0.739 |
| bge-m3/node-text-v2 | llm_draft_confirmed | 16 | 0.688 | 0.500 |
| bge-m3/node-text-v2 | team | 69 | 0.763 | 0.725 |
| e5-base | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base | team | 69 | 0.727 | 0.681 |
| e5-base/node-text-v2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/node-text-v2 | team | 69 | 0.693 | 0.638 |
| e5-small | llm_draft_confirmed | 16 | 0.625 | 0.438 |
| e5-small | team | 69 | 0.698 | 0.667 |
| e5-small/node-text-v2 | llm_draft_confirmed | 16 | 0.500 | 0.250 |
| e5-small/node-text-v2 | team | 69 | 0.611 | 0.565 |
| vn-embedding | llm_draft_confirmed | 16 | 0.875 | 0.750 |
| vn-embedding | team | 69 | 0.886 | 0.855 |
| vn-embedding/node-text-v2 | llm_draft_confirmed | 16 | 0.750 | 0.562 |
| vn-embedding/node-text-v2 | team | 69 | 0.824 | 0.783 |

## Từ chối trả lời theo điểm top-1

Từ chối khi cosine top-1 < ngưỡng. Ngưỡng chọn trên dev: tối đa hóa từ chối đúng với ràng buộc từ chối nhầm câu có đáp án ≤ giới hạn; `—` nghĩa là không từ chối.

| Cấu hình | Ngưỡng | Từ chối đúng | Từ chối nhầm | Câu có đáp án | Câu không trả lời được |
|---|---:|---:|---:|---:|---:|
| bge-m3 | 0.610 | 0.357 | 0.035 | 85 | 14 |
| bge-m3/node-text-v2 | 0.605 | 0.357 | 0.035 | 85 | 14 |
| e5-base | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/node-text-v2 | 0.851 | 0.500 | 0.035 | 85 | 14 |
| e5-small | 0.883 | 0.500 | 0.024 | 85 | 14 |
| e5-small/node-text-v2 | 0.877 | 0.500 | 0.082 | 85 | 14 |
| vn-embedding | 0.470 | 0.571 | 0.071 | 85 | 14 |
| vn-embedding/node-text-v2 | 0.450 | 0.500 | 0.082 | 85 | 14 |

## Encode

| Model | Thiết bị | Số window | Node nhiều cửa sổ | Token nội dung lớn nhất | RAM đỉnh (MB) | GPU đỉnh (MB) | Giây encode (session) |
|---|---|---:|---:|---:|---:|---:|---:|
| bge-m3 | Tesla T4 | 4534 | 0 | 4123 | 3696 | 2902 | 206 |
| bge-m3/node-text-v2 | Tesla T4 | 4534 | 0 | 1086 | 3643 | 2725 | 160 |
| e5-base | Tesla T4 | 4829 | 219 | 4123 | 2574 | 1605 | 58 |
| e5-base/node-text-v2 | Tesla T4 | 4588 | 52 | 1086 | 2539 | 1605 | 50 |
| e5-small | Tesla T4 | 4829 | 219 | 4123 | 1987 | 729 | 18 |
| e5-small/node-text-v2 | Tesla T4 | 4588 | 52 | 1086 | 1928 | 728 | 14 |
| vn-embedding | Tesla T4 | 4534 | 0 | 4123 | 3701 | 2902 | 214 |
| vn-embedding/node-text-v2 | Tesla T4 | 4534 | 0 | 1086 | 3637 | 2725 | 167 |

## Câu chưa lấy đủ bằng chứng ở top 5

### bge-m3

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

### bge-m3/node-text-v2

- q029: Điểm b khoản 1 Điều 52 Luật BHXH 2024 quy định số ngày nghỉ tối đa khi thai từ đủ 5 đến dưới 13 tuần như thế nào?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q094: Người đang hưởng lương hưu qua đời thì gia đình được trợ cấp mai táng bao nhiêu?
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
- q165: Doanh nghiệp phải tổ chức đối thoại định kỳ tại nơi làm việc ít nhất bao lâu một lần, và quy chế dân chủ phải quy định gì về đối thoại định kỳ?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?

### e5-base

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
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

### e5-base/node-text-v2

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q080: Nghỉ ốm hưởng BHXH thì được trả bao nhiêu phần trăm lương?
- q094: Người đang hưởng lương hưu qua đời thì gia đình được trợ cấp mai táng bao nhiêu?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q108: Công ty nhận người vào tập nghề 5 tháng rồi mới ký hợp đồng, có đúng không?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q118: Khoản 5 Điều 3 Thông tư 10/2020/TT-BLĐTBXH quy định nội dung về tiền lương trong hợp đồng gồm những gì?
- q125: Tôi làm 5 năm 7 tháng, trong đó 4 năm đóng BHTN, lương 6 tháng cuối 12 triệu. Trợ cấp thôi việc tính thế nào?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q129: Người giúp việc gia đình có thuộc diện BHXH bắt buộc không và chủ nhà phải làm gì về BHXH?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q132: Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?

### e5-small

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q011: Tôi tổ chức đám cưới thì được nghỉ hưởng lương mấy ngày?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q035: Nhà tuyển dụng bắt tôi đặt cọc tiền để bảo đảm thực hiện hợp đồng lao động có được không?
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

### e5-small/node-text-v2

- q001: Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?
- q011: Tôi tổ chức đám cưới thì được nghỉ hưởng lương mấy ngày?
- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q056: Tôi bị mất việc do công ty tái cơ cấu, làm được 18 tháng nhưng đã đóng BHTN toàn bộ, có được trợ cấp mất việc không?
- q065: Công ty có 80 nhân viên thì bên người lao động cần ít nhất bao nhiêu người tham gia đối thoại?
- q067: Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?
- q070: Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?
- q071: Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?
- q073: Nhân viên người nước ngoài ký hợp đồng 6 tháng có phải đóng BHXH bắt buộc không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q080: Nghỉ ốm hưởng BHXH thì được trả bao nhiêu phần trăm lương?
- q094: Người đang hưởng lương hưu qua đời thì gia đình được trợ cấp mai táng bao nhiêu?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q106: Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?
- q108: Công ty nhận người vào tập nghề 5 tháng rồi mới ký hợp đồng, có đúng không?
- q112: Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q122: Khoản 1 Điều 6 Nghị định 12/2022/NĐ-CP quy định mức phạt tiền với tổ chức so với cá nhân như thế nào?
- q125: Tôi làm 5 năm 7 tháng, trong đó 4 năm đóng BHTN, lương 6 tháng cuối 12 triệu. Trợ cấp thôi việc tính thế nào?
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
- q165: Doanh nghiệp phải tổ chức đối thoại định kỳ tại nơi làm việc ít nhất bao lâu một lần, và quy chế dân chủ phải quy định gì về đối thoại định kỳ?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q169: Lương hưu bị tạm dừng chi trả trong những trường hợp nào, và người nước ngoài đang hưởng lương hưu tại Việt Nam có thể đề nghị gì?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q178: Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?
- q188: Doanh nghiệp mới thành lập phải khai trình việc sử dụng lao động trong thời hạn bao lâu?
- q191: Người đang hưởng lương hưu có thể từ chối không nhận lương hưu nữa được không?

### vn-embedding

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

### vn-embedding/node-text-v2

- q034: Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?
- q044: Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?
- q046: Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?
- q056: Tôi bị mất việc do công ty tái cơ cấu, làm được 18 tháng nhưng đã đóng BHTN toàn bộ, có được trợ cấp mất việc không?
- q075: Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?
- q077: Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?
- q094: Người đang hưởng lương hưu qua đời thì gia đình được trợ cấp mai táng bao nhiêu?
- q096: Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?
- q114: Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?
- q128: Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?
- q130: Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?
- q131: Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?
- q135: Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?
- q138: Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?
- q139: Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?
- q161: Lương theo sản phẩm được tính căn cứ vào đâu, và công ty có được trả lương qua tài khoản ngân hàng không?
- q163: Trước khi họp xử lý bồi thường thiệt hại, công ty phải thông báo trước bao lâu, và mức bồi thường được quyết định dựa trên những yếu tố nào?
- q167: Doanh nghiệp trốn đóng bảo hiểm xã hội phải nộp thêm khoản tiền nào, và khi tăng lương hồi tố thì có phải truy đóng không?
- q171: Hợp đồng lao động hết hạn mà công ty không thông báo bằng văn bản cho tôi về việc chấm dứt thì công ty bị phạt bao nhiêu?
- q172: Công ty bắt nhân viên làm thêm giờ mà không hỏi ý kiến người lao động thì vi phạm quy định nào và bị phạt bao nhiêu?
- q173: Công ty tạm đình chỉ công việc của tôi hơn 3 tháng để điều tra vi phạm thì có đúng luật không và bị xử phạt thế nào?
- q184: Thân nhân của người tham gia bảo hiểm xã hội qua đời được hưởng trợ cấp tuất hằng tháng bao nhiêu?

## Giao thức

- Tìm trên toàn bộ node Điều/Khoản/Điểm; chỉ dùng KG và embedding node, không BM25, không embed chunk.
- Recall nhóm cho phép node tổ tiên nếu chứa nguyên văn bằng chứng; node chính là chỉ số khắt khe hơn.
- Câu không trả lời được không tính vào Recall/MRR; chỉ dùng cho ngưỡng từ chối.
- CI 95% là paired bootstrap trên cùng câu hỏi, 10.000 mẫu, seed cố định.
- Nhãn do nhóm biên soạn và duyệt, chưa phải thẩm định của chuyên gia pháp lý.
- Nhãn v2: thêm 49 node đúng từ pooling mù; 10 do người duyệt tự quyết, 39 do người xác nhận nháp Claude. Nháp chưa xác nhận không bao giờ thành nhãn (xem `evaluation/summary.json`).
