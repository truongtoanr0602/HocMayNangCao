# K-hop và ontology trên dev (e5-base, nhãn v2 sau pooling)

Bộ câu hỏi: 99 câu, split dev, hash `c9d7c1d32632`. Sinh tự động bởi `python -m legal_kg.retrieval_eval`.

| Cấu hình | Recall nhóm @1 | @3 | @5 | @10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 (1 nhóm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| e5-base | 0.502 | 0.675 | 0.725 | 0.767 | 0.555 | 0.647 | 0.638 |
| e5-base/p1-budget | 0.502 | 0.675 | 0.714 | 0.737 | 0.555 | 0.635 | 0.639 |
| e5-base/p2 | 0.502 | 0.675 | 0.714 | 0.778 | 0.555 | 0.635 | 0.645 |
| e5-base/khop-k0 | 0.502 | 0.675 | 0.714 | 0.737 | 0.555 | 0.635 | 0.639 |
| e5-base/khop-k1 | 0.502 | 0.675 | 0.714 | 0.778 | 0.555 | 0.635 | 0.645 |
| e5-base/khop-k2 | 0.502 | 0.675 | 0.714 | 0.790 | 0.555 | 0.635 | 0.647 |
| e5-base/khop-k2-bfs | 0.502 | 0.675 | 0.714 | 0.790 | 0.555 | 0.635 | 0.647 |
| e5-base/khop-k2-nodedup | 0.502 | 0.675 | 0.714 | 0.790 | 0.555 | 0.635 | 0.647 |
| e5-base/khop-k3 | 0.502 | 0.675 | 0.714 | 0.790 | 0.555 | 0.635 | 0.647 |
| e5-base/onto | 0.502 | 0.675 | 0.714 | 0.737 | 0.555 | 0.635 | 0.639 |
| e5-base/onto-nomerge | 0.502 | 0.675 | 0.714 | 0.802 | 0.555 | 0.635 | 0.647 |
| e5-base/onto-notitle | 0.502 | 0.675 | 0.714 | 0.737 | 0.555 | 0.635 | 0.639 |
| e5-base/onto-uniform | 0.502 | 0.675 | 0.714 | 0.737 | 0.555 | 0.635 | 0.639 |

## So sánh cặp: group_recall@5, paired bootstrap CI 95%

| A | B | A − B | CI thấp | CI cao | Khác biệt có ý nghĩa |
|---|---|---:|---:|---:|---|
| e5-base | e5-base/p1-budget | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/p2 | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/khop-k0 | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/khop-k1 | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/khop-k2 | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/khop-k2-bfs | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/khop-k2-nodedup | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/khop-k3 | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/onto | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/onto-nomerge | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/onto-notitle | +0.012 | +0.000 | +0.035 | không |
| e5-base | e5-base/onto-uniform | +0.012 | +0.000 | +0.035 | không |
| e5-base/p1-budget | e5-base/p2 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/khop-k0 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/khop-k1 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/khop-k2 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/khop-k2-bfs | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/khop-k2-nodedup | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/p1-budget | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/khop-k0 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/khop-k1 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/khop-k2 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/khop-k2-bfs | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/khop-k2-nodedup | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/p2 | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/khop-k1 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/khop-k2 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/khop-k2-bfs | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/khop-k2-nodedup | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k0 | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/khop-k2 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/khop-k2-bfs | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/khop-k2-nodedup | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k1 | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/khop-k2-bfs | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/khop-k2-nodedup | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2 | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-bfs | e5-base/khop-k2-nodedup | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-bfs | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-bfs | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-bfs | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-bfs | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-bfs | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-nodedup | e5-base/khop-k3 | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-nodedup | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-nodedup | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-nodedup | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k2-nodedup | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k3 | e5-base/onto | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k3 | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k3 | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/khop-k3 | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/onto | e5-base/onto-nomerge | +0.000 | +0.000 | +0.000 | không |
| e5-base/onto | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/onto | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/onto-nomerge | e5-base/onto-notitle | +0.000 | +0.000 | +0.000 | không |
| e5-base/onto-nomerge | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |
| e5-base/onto-notitle | e5-base/onto-uniform | +0.000 | +0.000 | +0.000 | không |

## Theo loại câu hỏi

| Cấu hình | Loại | Số câu | Recall nhóm @5 | Node chính @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|---:|
| e5-base | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base | natural | 56 | 0.768 | 0.589 | 0.768 |
| e5-base/p1-budget | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/p1-budget | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/p1-budget | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/p2 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/p2 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/p2 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/khop-k0 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/khop-k0 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/khop-k0 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/khop-k1 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/khop-k1 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/khop-k1 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/khop-k2 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/khop-k2 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/khop-k2 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/khop-k2-bfs | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/khop-k2-bfs | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/khop-k2-bfs | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/khop-k2-nodedup | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/khop-k2-nodedup | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/khop-k2-nodedup | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/khop-k3 | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/khop-k3 | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/khop-k3 | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/onto | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/onto | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/onto | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/onto-nomerge | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/onto-nomerge | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/onto-nomerge | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/onto-notitle | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/onto-notitle | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/onto-notitle | natural | 56 | 0.750 | 0.589 | 0.750 |
| e5-base/onto-uniform | direct | 8 | 0.875 | 0.750 | 0.875 |
| e5-base/onto-uniform | multi | 21 | 0.556 | 0.389 | 0.238 |
| e5-base/onto-uniform | natural | 56 | 0.750 | 0.589 | 0.750 |

## Câu cần bằng chứng từ ≥ 2 văn bản

| Cấu hình | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---:|---:|---:|
| e5-base | 15 | 0.578 | 0.200 |
| e5-base/p1-budget | 15 | 0.578 | 0.200 |
| e5-base/p2 | 15 | 0.578 | 0.200 |
| e5-base/khop-k0 | 15 | 0.578 | 0.200 |
| e5-base/khop-k1 | 15 | 0.578 | 0.200 |
| e5-base/khop-k2 | 15 | 0.578 | 0.200 |
| e5-base/khop-k2-bfs | 15 | 0.578 | 0.200 |
| e5-base/khop-k2-nodedup | 15 | 0.578 | 0.200 |
| e5-base/khop-k3 | 15 | 0.578 | 0.200 |
| e5-base/onto | 15 | 0.578 | 0.200 |
| e5-base/onto-nomerge | 15 | 0.578 | 0.200 |
| e5-base/onto-notitle | 15 | 0.578 | 0.200 |
| e5-base/onto-uniform | 15 | 0.578 | 0.200 |

## Theo nguồn câu hỏi (team / nháp LLM đã duyệt)

| Cấu hình | Nguồn | Số câu | Recall nhóm @5 | Đủ mọi nhóm @5 |
|---|---|---:|---:|---:|
| e5-base | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base | team | 69 | 0.727 | 0.681 |
| e5-base/p1-budget | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/p1-budget | team | 69 | 0.713 | 0.667 |
| e5-base/p2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/p2 | team | 69 | 0.713 | 0.667 |
| e5-base/khop-k0 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/khop-k0 | team | 69 | 0.713 | 0.667 |
| e5-base/khop-k1 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/khop-k1 | team | 69 | 0.713 | 0.667 |
| e5-base/khop-k2 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/khop-k2 | team | 69 | 0.713 | 0.667 |
| e5-base/khop-k2-bfs | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/khop-k2-bfs | team | 69 | 0.713 | 0.667 |
| e5-base/khop-k2-nodedup | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/khop-k2-nodedup | team | 69 | 0.713 | 0.667 |
| e5-base/khop-k3 | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/khop-k3 | team | 69 | 0.713 | 0.667 |
| e5-base/onto | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/onto | team | 69 | 0.713 | 0.667 |
| e5-base/onto-nomerge | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/onto-nomerge | team | 69 | 0.713 | 0.667 |
| e5-base/onto-notitle | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/onto-notitle | team | 69 | 0.713 | 0.667 |
| e5-base/onto-uniform | llm_draft_confirmed | 16 | 0.719 | 0.500 |
| e5-base/onto-uniform | team | 69 | 0.713 | 0.667 |

## Từ chối trả lời theo điểm top-1

Từ chối khi cosine top-1 < ngưỡng. Ngưỡng chọn trên dev: tối đa hóa từ chối đúng với ràng buộc từ chối nhầm câu có đáp án ≤ giới hạn; `—` nghĩa là không từ chối.

| Cấu hình | Ngưỡng | Từ chối đúng | Từ chối nhầm | Câu có đáp án | Câu không trả lời được |
|---|---:|---:|---:|---:|---:|
| e5-base | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/p1-budget | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/p2 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/khop-k0 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/khop-k1 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/khop-k2 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/khop-k2-bfs | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/khop-k2-nodedup | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/khop-k3 | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/onto | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/onto-nomerge | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/onto-notitle | 0.852 | 0.500 | 0.012 | 85 | 14 |
| e5-base/onto-uniform | 0.852 | 0.500 | 0.012 | 85 | 14 |

## Encode

| Model | Thiết bị | Số window | Node nhiều cửa sổ | Token nội dung lớn nhất | RAM đỉnh (MB) | GPU đỉnh (MB) | Giây encode (session) |
|---|---|---:|---:|---:|---:|---:|---:|
| e5-base | Tesla T4 | 4829 | 219 | 4123 | 2574 | 1605 | 58 |

## Câu chưa lấy đủ bằng chứng ở top 5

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

### e5-base/khop-k0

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

### e5-base/khop-k1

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

### e5-base/khop-k2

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

### e5-base/khop-k2-bfs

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

### e5-base/khop-k2-nodedup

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

### e5-base/khop-k3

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

### e5-base/onto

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

### e5-base/onto-nomerge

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

### e5-base/onto-notitle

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

### e5-base/onto-uniform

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

## Giao thức

- Tìm trên toàn bộ node Điều/Khoản/Điểm; chỉ dùng KG và embedding node, không BM25, không embed chunk.
- Recall nhóm cho phép node tổ tiên nếu chứa nguyên văn bằng chứng; node chính là chỉ số khắt khe hơn.
- Câu không trả lời được không tính vào Recall/MRR; chỉ dùng cho ngưỡng từ chối.
- CI 95% là paired bootstrap trên cùng câu hỏi, 10.000 mẫu, seed cố định.
- Nhãn do nhóm biên soạn và duyệt, chưa phải thẩm định của chuyên gia pháp lý.
- Nhãn v2: thêm 49 node đúng từ pooling mù; 10 do người duyệt tự quyết, 39 do người xác nhận nháp Claude. Nháp chưa xác nhận không bao giờ thành nhãn (xem `evaluation/summary.json`).
