# Test: text Điều v1 và v2

Bộ câu hỏi: 98 câu, split test, hash `839d75fba418`. Sinh tự động bởi `python -m legal_kg.retrieval_eval`.

| Cấu hình | Recall nhóm @1 | @3 | @5 | @10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 (1 nhóm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| bge-m3 | 0.583 | 0.812 | 0.893 | 0.952 | 0.744 | 0.845 | 0.800 |
| bge-m3/node-text-v2 | 0.548 | 0.784 | 0.871 | 0.921 | 0.744 | 0.821 | 0.754 |
| e5-base | 0.492 | 0.730 | 0.831 | 0.905 | 0.583 | 0.762 | 0.690 |
| e5-base/node-text-v2 | 0.444 | 0.671 | 0.772 | 0.833 | 0.619 | 0.714 | 0.636 |
| e5-small | 0.466 | 0.687 | 0.732 | 0.885 | 0.468 | 0.667 | 0.645 |
| e5-small/node-text-v2 | 0.486 | 0.702 | 0.762 | 0.839 | 0.575 | 0.702 | 0.658 |
| vn-embedding | 0.754 | 0.919 | 0.935 | 0.958 | 0.748 | 0.869 | 0.923 |
| vn-embedding/node-text-v2 | 0.619 | 0.782 | 0.853 | 0.911 | 0.760 | 0.786 | 0.812 |

## So sánh cặp: group_recall@5, paired bootstrap CI 95%

| A | B | A − B | CI thấp | CI cao | Khác biệt có ý nghĩa |
|---|---|---:|---:|---:|---|
| bge-m3 | bge-m3/node-text-v2 | +0.022 | -0.024 | +0.067 | không |
| bge-m3 | e5-base | +0.062 | -0.012 | +0.137 | không |
| bge-m3 | e5-base/node-text-v2 | +0.121 | +0.044 | +0.202 | có |
| bge-m3 | e5-small | +0.161 | +0.069 | +0.252 | có |
| bge-m3 | e5-small/node-text-v2 | +0.131 | +0.046 | +0.220 | có |
| bge-m3 | vn-embedding | -0.042 | -0.097 | +0.008 | không |
| bge-m3 | vn-embedding/node-text-v2 | +0.040 | -0.030 | +0.113 | không |
| bge-m3/node-text-v2 | e5-base | +0.040 | -0.032 | +0.113 | không |
| bge-m3/node-text-v2 | e5-base/node-text-v2 | +0.099 | +0.028 | +0.177 | có |
| bge-m3/node-text-v2 | e5-small | +0.139 | +0.050 | +0.228 | có |
| bge-m3/node-text-v2 | e5-small/node-text-v2 | +0.109 | +0.018 | +0.202 | có |
| bge-m3/node-text-v2 | vn-embedding | -0.063 | -0.123 | -0.006 | có |
| bge-m3/node-text-v2 | vn-embedding/node-text-v2 | +0.018 | -0.040 | +0.077 | không |
| e5-base | e5-base/node-text-v2 | +0.060 | +0.004 | +0.121 | có |
| e5-base | e5-small | +0.099 | +0.026 | +0.175 | có |
| e5-base | e5-small/node-text-v2 | +0.069 | -0.022 | +0.163 | không |
| e5-base | vn-embedding | -0.103 | -0.173 | -0.038 | có |
| e5-base | vn-embedding/node-text-v2 | -0.022 | -0.107 | +0.062 | không |
| e5-base/node-text-v2 | e5-small | +0.040 | -0.044 | +0.123 | không |
| e5-base/node-text-v2 | e5-small/node-text-v2 | +0.010 | -0.073 | +0.093 | không |
| e5-base/node-text-v2 | vn-embedding | -0.163 | -0.242 | -0.089 | có |
| e5-base/node-text-v2 | vn-embedding/node-text-v2 | -0.081 | -0.163 | -0.002 | có |
| e5-small | e5-small/node-text-v2 | -0.030 | -0.097 | +0.036 | không |
| e5-small | vn-embedding | -0.202 | -0.292 | -0.115 | có |
| e5-small | vn-embedding/node-text-v2 | -0.121 | -0.214 | -0.026 | có |
| e5-small/node-text-v2 | vn-embedding | -0.173 | -0.256 | -0.089 | có |
| e5-small/node-text-v2 | vn-embedding/node-text-v2 | -0.091 | -0.171 | -0.012 | có |
| vn-embedding | vn-embedding/node-text-v2 | +0.081 | +0.024 | +0.145 | có |

## Theo loại câu hỏi

| Cấu hình | Loại | Số câu | Recall nhóm @5 | Node chính @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|---:|
| bge-m3 | direct | 6 | 0.833 | 0.833 | 0.833 |
| bge-m3 | multi | 21 | 0.714 | 0.452 | 0.524 |
| bge-m3 | natural | 57 | 0.965 | 0.842 | 0.965 |
| bge-m3/node-text-v2 | direct | 6 | 0.833 | 0.833 | 0.833 |
| bge-m3/node-text-v2 | multi | 21 | 0.675 | 0.500 | 0.476 |
| bge-m3/node-text-v2 | natural | 57 | 0.947 | 0.825 | 0.947 |
| e5-base | direct | 6 | 1.000 | 0.833 | 1.000 |
| e5-base | multi | 21 | 0.659 | 0.381 | 0.381 |
| e5-base | natural | 57 | 0.877 | 0.632 | 0.877 |
| e5-base/node-text-v2 | direct | 6 | 1.000 | 1.000 | 1.000 |
| e5-base/node-text-v2 | multi | 21 | 0.563 | 0.381 | 0.333 |
| e5-base/node-text-v2 | natural | 57 | 0.825 | 0.667 | 0.825 |
| e5-small | direct | 6 | 0.833 | 0.833 | 0.833 |
| e5-small | multi | 21 | 0.595 | 0.302 | 0.333 |
| e5-small | natural | 57 | 0.772 | 0.491 | 0.772 |
| e5-small/node-text-v2 | direct | 6 | 0.833 | 0.667 | 0.833 |
| e5-small/node-text-v2 | multi | 21 | 0.619 | 0.349 | 0.381 |
| e5-small/node-text-v2 | natural | 57 | 0.807 | 0.649 | 0.807 |
| vn-embedding | direct | 6 | 1.000 | 1.000 | 1.000 |
| vn-embedding | multi | 21 | 0.738 | 0.468 | 0.476 |
| vn-embedding | natural | 57 | 1.000 | 0.825 | 1.000 |
| vn-embedding/node-text-v2 | direct | 6 | 1.000 | 1.000 | 1.000 |
| vn-embedding/node-text-v2 | multi | 21 | 0.698 | 0.516 | 0.429 |
| vn-embedding/node-text-v2 | natural | 57 | 0.895 | 0.825 | 0.895 |

## Câu có bằng chứng trong bảng/Phụ lục

| Cấu hình | Số câu | Recall nhóm @5 | Node chính @5 |
|---|---:|---:|---:|
| bge-m3 | 6 | 0.833 | 0.667 |
| bge-m3/node-text-v2 | 6 | 0.583 | 0.417 |
| e5-base | 6 | 0.667 | 0.417 |
| e5-base/node-text-v2 | 6 | 0.500 | 0.333 |
| e5-small | 6 | 0.417 | 0.250 |
| e5-small/node-text-v2 | 6 | 0.583 | 0.250 |
| vn-embedding | 6 | 0.917 | 0.750 |
| vn-embedding/node-text-v2 | 6 | 0.417 | 0.333 |

## Câu cần bằng chứng từ ≥ 2 văn bản

| Cấu hình | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---:|---:|---:|
| bge-m3 | 19 | 0.711 | 0.526 |
| bge-m3/node-text-v2 | 19 | 0.667 | 0.474 |
| e5-base | 19 | 0.649 | 0.368 |
| e5-base/node-text-v2 | 19 | 0.570 | 0.368 |
| e5-small | 19 | 0.553 | 0.263 |
| e5-small/node-text-v2 | 19 | 0.605 | 0.368 |
| vn-embedding | 19 | 0.737 | 0.474 |
| vn-embedding/node-text-v2 | 19 | 0.693 | 0.421 |

## Theo nguồn câu hỏi (team / nháp LLM đã duyệt)

| Cấu hình | Nguồn | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|
| bge-m3 | llm_draft_confirmed | 18 | 0.833 | 0.722 |
| bge-m3 | team | 66 | 0.909 | 0.879 |
| bge-m3/node-text-v2 | llm_draft_confirmed | 18 | 0.806 | 0.667 |
| bge-m3/node-text-v2 | team | 66 | 0.889 | 0.864 |
| e5-base | llm_draft_confirmed | 18 | 0.778 | 0.611 |
| e5-base | team | 66 | 0.846 | 0.803 |
| e5-base/node-text-v2 | llm_draft_confirmed | 18 | 0.722 | 0.556 |
| e5-base/node-text-v2 | team | 66 | 0.785 | 0.758 |
| e5-small | llm_draft_confirmed | 18 | 0.667 | 0.500 |
| e5-small | team | 66 | 0.750 | 0.712 |
| e5-small/node-text-v2 | llm_draft_confirmed | 18 | 0.694 | 0.556 |
| e5-small/node-text-v2 | team | 66 | 0.780 | 0.742 |
| vn-embedding | llm_draft_confirmed | 18 | 0.778 | 0.556 |
| vn-embedding | team | 66 | 0.977 | 0.955 |
| vn-embedding/node-text-v2 | llm_draft_confirmed | 18 | 0.778 | 0.611 |
| vn-embedding/node-text-v2 | team | 66 | 0.874 | 0.833 |

## Từ chối trả lời theo điểm top-1

Từ chối khi cosine top-1 < ngưỡng. Ngưỡng chọn trên dev: tối đa hóa từ chối đúng với ràng buộc từ chối nhầm câu có đáp án ≤ giới hạn; `—` nghĩa là không từ chối.

| Cấu hình | Ngưỡng | Từ chối đúng | Từ chối nhầm | Câu có đáp án | Câu không trả lời được |
|---|---:|---:|---:|---:|---:|
| bge-m3 | 0.610 | 0.286 | 0.012 | 84 | 14 |
| bge-m3/node-text-v2 | — | 0.000 | 0.000 | 84 | 14 |
| e5-base | 0.852 | 0.214 | 0.048 | 84 | 14 |
| e5-base/node-text-v2 | — | 0.000 | 0.000 | 84 | 14 |
| e5-small | 0.883 | 0.357 | 0.083 | 84 | 14 |
| e5-small/node-text-v2 | — | 0.000 | 0.000 | 84 | 14 |
| vn-embedding | 0.470 | 0.357 | 0.060 | 84 | 14 |
| vn-embedding/node-text-v2 | — | 0.000 | 0.000 | 84 | 14 |

## Encode

| Model | Thiết bị | Số window | Node nhiều cửa sổ | Token nội dung lớn nhất | RAM đỉnh (MB) | GPU đỉnh (MB) | Giây encode (session) |
|---|---|---:|---:|---:|---:|---:|---:|
| bge-m3 | Tesla T4 | 4534 | 0 | 4123 | 3696 | 2207 | 206 |
| bge-m3/node-text-v2 | Tesla T4 | 4534 | 0 | 1086 | 3640 | 2207 | 160 |
| e5-base | Tesla T4 | 4829 | 219 | 4123 | 2573 | 1095 | 63 |
| e5-base/node-text-v2 | Tesla T4 | 4588 | 52 | 1086 | 2538 | 1119 | 50 |
| e5-small | Tesla T4 | 4829 | 219 | 4123 | 1986 | 472 | 19 |
| e5-small/node-text-v2 | Tesla T4 | 4588 | 52 | 1086 | 1924 | 508 | 14 |
| vn-embedding | Tesla T4 | 4534 | 0 | 4123 | 3687 | 2207 | 214 |
| vn-embedding/node-text-v2 | Tesla T4 | 4534 | 0 | 1086 | 3636 | 2207 | 167 |

## Câu chưa lấy đủ bằng chứng ở top 5

### bge-m3

- q032: Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?
- q099: Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?
- q115: Sau khi hết thời hạn tạm dừng đóng BHXH, công ty phải đóng bù trong bao lâu?
- q117: Khoản 1 Điều 7 Nghị định 145/2020/NĐ-CP liệt kê những ngành, nghề, công việc đặc thù nào?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q134: Tôi đóng BHXH 14 tháng, phải nghỉ dưỡng thai theo chỉ định bác sĩ nên 12 tháng trước sinh chỉ đóng được 4 tháng. Tôi có được hưởng thai sản không?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q177: Công ty không bố trí thời gian cho ban lãnh đạo công đoàn cơ sở làm nhiệm vụ thì bị phạt bao nhiêu?

### bge-m3/node-text-v2

- q007: Nếu công ty bố trí giờ làm theo ngày thì giờ làm bình thường tối đa bao nhiêu một ngày và một tuần?
- q017: Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu?
- q032: Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?
- q099: Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?
- q117: Khoản 1 Điều 7 Nghị định 145/2020/NĐ-CP liệt kê những ngành, nghề, công việc đặc thù nào?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q134: Tôi đóng BHXH 14 tháng, phải nghỉ dưỡng thai theo chỉ định bác sĩ nên 12 tháng trước sinh chỉ đóng được 4 tháng. Tôi có được hưởng thai sản không?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q170: Người lao động nước ngoài tham gia bảo hiểm xã hội ở Việt Nam qua đời thì chế độ tử tuất được giải quyết khi nào, và cơ quan bảo hiểm xã hội phải giải quyết trong bao lâu?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q177: Công ty không bố trí thời gian cho ban lãnh đạo công đoàn cơ sở làm nhiệm vụ thì bị phạt bao nhiêu?

### e5-base

- q005: Tôi làm hợp đồng không xác định thời hạn, muốn nghỉ việc thì thường phải báo trước mấy ngày?
- q017: Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu?
- q032: Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?
- q033: Tuổi nghỉ hưu trong điều kiện bình thường được Bộ luật Lao động quy định theo lộ trình nào và bảng tại Nghị định 135 ghi năm 2026 ra sao?
- q041: Trong thời gian thử việc công ty trả tôi 70% lương; nếu bị thanh tra thì công ty bị xử lý thế nào?
- q062: Năm nay tôi nghỉ ốm 3 tháng, thời gian này có bị trừ khi tính ngày phép năm không?
- q085: Tôi nghỉ việc trước khi sinh 1 tháng nhưng đã đóng đủ 6 tháng trong 12 tháng trước sinh, có còn được hưởng thai sản không?
- q098: Tôi tự thỏa thuận với công ty không đóng BHXH để nhận lương cao hơn, tôi có bị phạt không?
- q107: Công ty thu phí 200.000 đồng của người nộp hồ sơ ứng tuyển, có hợp pháp không?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q134: Tôi đóng BHXH 14 tháng, phải nghỉ dưỡng thai theo chỉ định bác sĩ nên 12 tháng trước sinh chỉ đóng được 4 tháng. Tôi có được hưởng thai sản không?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q170: Người lao động nước ngoài tham gia bảo hiểm xã hội ở Việt Nam qua đời thì chế độ tử tuất được giải quyết khi nào, và cơ quan bảo hiểm xã hội phải giải quyết trong bao lâu?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q177: Công ty không bố trí thời gian cho ban lãnh đạo công đoàn cơ sở làm nhiệm vụ thì bị phạt bao nhiêu?

### e5-base/node-text-v2

- q004: Đang thử việc mà thấy không phù hợp, tôi có phải báo trước khi nghỉ không?
- q005: Tôi làm hợp đồng không xác định thời hạn, muốn nghỉ việc thì thường phải báo trước mấy ngày?
- q017: Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu?
- q032: Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?
- q062: Năm nay tôi nghỉ ốm 3 tháng, thời gian này có bị trừ khi tính ngày phép năm không?
- q085: Tôi nghỉ việc trước khi sinh 1 tháng nhưng đã đóng đủ 6 tháng trong 12 tháng trước sinh, có còn được hưởng thai sản không?
- q097: Công ty không đóng BHXH cho toàn bộ nhân viên suốt 2 năm thì bị phạt hành chính thế nào?
- q098: Tôi tự thỏa thuận với công ty không đóng BHXH để nhận lương cao hơn, tôi có bị phạt không?
- q099: Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?
- q105: Xưởng may dùng lao động 14 tuổi làm thêm giờ thì bị xử phạt thế nào?
- q107: Công ty thu phí 200.000 đồng của người nộp hồ sơ ứng tuyển, có hợp pháp không?
- q126: Làm thêm 2 giờ ban đêm vào ngày lễ, người hưởng lương thời gian được trả bao nhiêu phần trăm?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q134: Tôi đóng BHXH 14 tháng, phải nghỉ dưỡng thai theo chỉ định bác sĩ nên 12 tháng trước sinh chỉ đóng được 4 tháng. Tôi có được hưởng thai sản không?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q162: Hợp đồng lao động bị tuyên bố vô hiệu từng phần thì xử lý thế nào, và nếu hai bên không thống nhất được việc sửa đổi thì sao?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q170: Người lao động nước ngoài tham gia bảo hiểm xã hội ở Việt Nam qua đời thì chế độ tử tuất được giải quyết khi nào, và cơ quan bảo hiểm xã hội phải giải quyết trong bao lâu?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q177: Công ty không bố trí thời gian cho ban lãnh đạo công đoàn cơ sở làm nhiệm vụ thì bị phạt bao nhiêu?

### e5-small

- q004: Đang thử việc mà thấy không phù hợp, tôi có phải báo trước khi nghỉ không?
- q016: Thỏa thuận giữ bí mật kinh doanh có nhất thiết phải nằm ngay trong hợp đồng lao động không?
- q017: Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu?
- q021: Nộp hồ sơ BHXH trực tiếp thì cơ quan BHXH có thể xác nhận bản sao sau khi đối chiếu bản chính không?
- q032: Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?
- q033: Tuổi nghỉ hưu trong điều kiện bình thường được Bộ luật Lao động quy định theo lộ trình nào và bảng tại Nghị định 135 ghi năm 2026 ra sao?
- q041: Trong thời gian thử việc công ty trả tôi 70% lương; nếu bị thanh tra thì công ty bị xử lý thế nào?
- q043: Tôi làm việc 3 tháng mà công ty chỉ thỏa thuận miệng, không ký hợp đồng. Công ty có vi phạm không?
- q062: Năm nay tôi nghỉ ốm 3 tháng, thời gian này có bị trừ khi tính ngày phép năm không?
- q085: Tôi nghỉ việc trước khi sinh 1 tháng nhưng đã đóng đủ 6 tháng trong 12 tháng trước sinh, có còn được hưởng thai sản không?
- q098: Tôi tự thỏa thuận với công ty không đóng BHXH để nhận lương cao hơn, tôi có bị phạt không?
- q099: Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?
- q107: Công ty thu phí 200.000 đồng của người nộp hồ sơ ứng tuyển, có hợp pháp không?
- q110: Công ty chuyển tôi sang làm ở chi nhánh khác tỉnh trái với địa điểm trong hợp đồng thì bị gì?
- q119: Khoản 2 Điều 4 Thông tư 10/2020/TT-BLĐTBXH quy định thỏa thuận bảo vệ bí mật kinh doanh có thể gồm những nội dung nào?
- q124: Nam giới đóng BHXH 17 năm, nghỉ hưu năm 2026 ở điều kiện bình thường thì tuổi nghỉ hưu là bao nhiêu và tỷ lệ lương hưu bao nhiêu?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q170: Người lao động nước ngoài tham gia bảo hiểm xã hội ở Việt Nam qua đời thì chế độ tử tuất được giải quyết khi nào, và cơ quan bảo hiểm xã hội phải giải quyết trong bao lâu?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q176: Nghỉ thai sản xong quay lại làm, công ty bố trí việc khác với lương thấp hơn trước thì có đúng không và công ty có bị phạt không?
- q180: Tôi đang nuôi con 8 tháng tuổi mà công ty không cho nghỉ 60 phút mỗi ngày thì công ty bị phạt thế nào?
- q190: Công ty đóng bảo hiểm xã hội hằng tháng thì hạn chót phải đóng là ngày nào?

### e5-small/node-text-v2

- q004: Đang thử việc mà thấy không phù hợp, tôi có phải báo trước khi nghỉ không?
- q016: Thỏa thuận giữ bí mật kinh doanh có nhất thiết phải nằm ngay trong hợp đồng lao động không?
- q032: Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?
- q041: Trong thời gian thử việc công ty trả tôi 70% lương; nếu bị thanh tra thì công ty bị xử lý thế nào?
- q043: Tôi làm việc 3 tháng mà công ty chỉ thỏa thuận miệng, không ký hợp đồng. Công ty có vi phạm không?
- q058: Tôi là thành viên tổ lái tàu bay ký hợp đồng không xác định thời hạn, muốn nghỉ việc phải báo trước bao lâu?
- q097: Công ty không đóng BHXH cho toàn bộ nhân viên suốt 2 năm thì bị phạt hành chính thế nào?
- q098: Tôi tự thỏa thuận với công ty không đóng BHXH để nhận lương cao hơn, tôi có bị phạt không?
- q099: Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?
- q107: Công ty thu phí 200.000 đồng của người nộp hồ sơ ứng tuyển, có hợp pháp không?
- q110: Công ty chuyển tôi sang làm ở chi nhánh khác tỉnh trái với địa điểm trong hợp đồng thì bị gì?
- q119: Khoản 2 Điều 4 Thông tư 10/2020/TT-BLĐTBXH quy định thỏa thuận bảo vệ bí mật kinh doanh có thể gồm những nội dung nào?
- q124: Nam giới đóng BHXH 17 năm, nghỉ hưu năm 2026 ở điều kiện bình thường thì tuổi nghỉ hưu là bao nhiêu và tỷ lệ lương hưu bao nhiêu?
- q126: Làm thêm 2 giờ ban đêm vào ngày lễ, người hưởng lương thời gian được trả bao nhiêu phần trăm?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q162: Hợp đồng lao động bị tuyên bố vô hiệu từng phần thì xử lý thế nào, và nếu hai bên không thống nhất được việc sửa đổi thì sao?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q170: Người lao động nước ngoài tham gia bảo hiểm xã hội ở Việt Nam qua đời thì chế độ tử tuất được giải quyết khi nào, và cơ quan bảo hiểm xã hội phải giải quyết trong bao lâu?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q190: Công ty đóng bảo hiểm xã hội hằng tháng thì hạn chót phải đóng là ngày nào?

### vn-embedding

- q126: Làm thêm 2 giờ ban đêm vào ngày lễ, người hưởng lương thời gian được trả bao nhiêu phần trăm?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q175: Thuê người 17 tuổi làm công việc thuộc danh mục cấm đối với người chưa thành niên thì bị xử phạt theo quy định nào?
- q177: Công ty không bố trí thời gian cho ban lãnh đạo công đoàn cơ sở làm nhiệm vụ thì bị phạt bao nhiêu?
- q180: Tôi đang nuôi con 8 tháng tuổi mà công ty không cho nghỉ 60 phút mỗi ngày thì công ty bị phạt thế nào?

### vn-embedding/node-text-v2

- q007: Nếu công ty bố trí giờ làm theo ngày thì giờ làm bình thường tối đa bao nhiêu một ngày và một tuần?
- q016: Thỏa thuận giữ bí mật kinh doanh có nhất thiết phải nằm ngay trong hợp đồng lao động không?
- q017: Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu?
- q058: Tôi là thành viên tổ lái tàu bay ký hợp đồng không xác định thời hạn, muốn nghỉ việc phải báo trước bao lâu?
- q097: Công ty không đóng BHXH cho toàn bộ nhân viên suốt 2 năm thì bị phạt hành chính thế nào?
- q099: Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?
- q124: Nam giới đóng BHXH 17 năm, nghỉ hưu năm 2026 ở điều kiện bình thường thì tuổi nghỉ hưu là bao nhiêu và tỷ lệ lương hưu bao nhiêu?
- q133: Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?
- q134: Tôi đóng BHXH 14 tháng, phải nghỉ dưỡng thai theo chỉ định bác sĩ nên 12 tháng trước sinh chỉ đóng được 4 tháng. Tôi có được hưởng thai sản không?
- q136: Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?
- q137: Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?
- q160: Trường hợp nào công ty được yêu cầu làm thêm giờ mà không cần người lao động đồng ý, còn các trường hợp khác phải thỏa thuận những nội dung gì?
- q164: Người giúp việc gia đình được pháp luật hiểu là ai, và có bắt buộc phải ký hợp đồng lao động bằng văn bản không?
- q166: Người sử dụng lao động đóng bảo hiểm xã hội vào quỹ hưu trí và tử tuất bao nhiêu phần trăm, và Nghị định 158 quy định trường hợp nào không phải đóng trong tháng?
- q168: Khi tính lương hưu, tiền lương đóng bảo hiểm xã hội của các năm trước được điều chỉnh thế nào và hệ số điều chỉnh tính theo công thức nào?
- q174: Cho nhân viên 16 tuổi làm 10 tiếng mỗi ngày thì doanh nghiệp vi phạm quy định nào và bị xử phạt theo đâu?
- q175: Thuê người 17 tuổi làm công việc thuộc danh mục cấm đối với người chưa thành niên thì bị xử phạt theo quy định nào?
- q177: Công ty không bố trí thời gian cho ban lãnh đạo công đoàn cơ sở làm nhiệm vụ thì bị phạt bao nhiêu?

## Giao thức

- Tìm trên toàn bộ node Điều/Khoản/Điểm; chỉ dùng KG và embedding node, không BM25, không embed chunk.
- Recall nhóm cho phép node tổ tiên nếu chứa nguyên văn bằng chứng; node chính là chỉ số khắt khe hơn.
- Câu không trả lời được không tính vào Recall/MRR; chỉ dùng cho ngưỡng từ chối.
- CI 95% là paired bootstrap trên cùng câu hỏi, 10.000 mẫu, seed cố định.
- Nhãn do nhóm biên soạn và duyệt, chưa phải thẩm định của chuyên gia pháp lý.
- Nhãn v2: thêm 74 node đúng từ pooling mù; 2 do người duyệt tự quyết, 72 do người xác nhận nháp Claude. Nháp chưa xác nhận không bao giờ thành nhãn (xem `evaluation/summary.json`).
