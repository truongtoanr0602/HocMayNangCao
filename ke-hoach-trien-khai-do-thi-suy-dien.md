# Kế hoạch triển khai: Đồ thị suy diễn k-hop

**Dự án:** Trợ lý ảo tư vấn pháp luật Việt Nam (LegalTech)
**Thành phần:** Neo4j KG · Qdrant + `vietnamese-bi-encoder` + BM25 + RRF · Claude API
**Ngày lập:** 17/11/2026 · **Thời lượng dự kiến:** 4 tuần (18/11 – 15/12/2026)

---

## 1. Mục tiêu

| # | Mục tiêu | Tiêu chí hoàn thành |
|---|----------|---------------------|
| M1 | Mở rộng ngữ cảnh truy hồi qua KG tối đa **k hop** từ các node seed | Có tham số `k` cấu hình được; trả về đồ thị đúng số hop |
| M2 | **Truy vết suy diễn**: mỗi node biết được suy ra từ node nào, qua quan hệ nào, chiều nào | Mỗi node có `derived_from`; `explain()` in được đường từ seed |
| M3 | Xác định **quan hệ hỗ trợ truy vấn** (nằm trên đường dẫn tới node được trích dẫn) | Cạnh `supporting=true`; thống kê `relations_supporting` |
| M4 | **Không suy diễn qua văn bản hết hiệu lực** | Tỷ lệ node hết hiệu lực trong context = 0 trên tập eval |
| M5 | **Trực quan hóa** trên giao diện chat | Nút "Xem đồ thị suy diễn" mở được đồ thị của từng câu trả lời |
| M6 | **Chọn k dựa trên số liệu** | Bảng so sánh k = 0/1/2/3 về recall, độ trễ, kích thước context |

**Ngoài phạm vi:** suy luận logic hình thức (rule engine), học trọng số quan hệ bằng GNN.

---

## 2. Kiến trúc tổng thể

```
Câu hỏi người dùng
   │
   ▼
[1] Truy hồi lai: Qdrant (dense) + BM25 ──► RRF ──► top-N seed (Điều/Khoản/Điểm)
   │
   ▼
[2] ReasoningGraphBuilder.build(seeds, k)
       • BFS theo từng hop, chỉ đi theo quan hệ trong whitelist
       • giới hạn fanout / max_nodes / timeout
       • lọc node hết hiệu lực
       • ghi provenance: hop, derived_from(parent, rel, direction)
   │
   ▼
[3] Xếp hạng node mở rộng ──► chọn top-M node đưa vào context
       score = score_seed × decay^hop × w(rel)
   │
   ▼
[4] Claude API sinh câu trả lời + danh sách ID node được trích dẫn (structured output)
   │
   ▼
[5] Đánh dấu used_ids ──► truy ngược ──► cạnh/quan hệ hỗ trợ truy vấn
   │
   ├──► Lưu reasoning trace (JSON) theo query_id
   └──► API GET /queries/{id}/reasoning-graph ──► Frontend (vis-network)
```

---

## 3. Chuẩn hóa schema KG (điều kiện tiên quyết)

### 3.1. Node

| Label | Thuộc tính bắt buộc | Ghi chú |
|-------|---------------------|---------|
| `VanBan` | `id`, `so_hieu`, `ten`, `loai` (Luật/NĐ/TT), `ngay_hieu_luc`, `ngay_het_hieu_luc`, `trang_thai` | Trạng thái: `con_hieu_luc`, `het_hieu_luc`, `bi_thay_the`, `bi_bai_bo`, `het_hieu_luc_mot_phan` |
| `Dieu` | `id`, `so`, `ten`, `noi_dung`, `trang_thai` | `id` dạng `BLLD2019_D35` |
| `Khoan` | `id`, `so`, `noi_dung`, `trang_thai` | `BLLD2019_D35_K1` |
| `Diem` | `id`, `ky_hieu`, `noi_dung`, `trang_thai` | `BLLD2019_D35_K2_a` |

> **Quy ước quan trọng:** `id` trong Neo4j phải **trùng** với `node_id` trong payload Qdrant để seed từ RAG ánh xạ thẳng sang KG.

### 3.2. Quan hệ (whitelist mặc định)

| Nhóm | Quan hệ | Chiều | Trọng số đề xuất `w(rel)` |
|------|---------|-------|---------------------------|
| Cấu trúc | `CO_DIEU`, `CO_KHOAN`, `CO_DIEM` | cha → con | 0.6 |
| Hướng dẫn | `HUONG_DAN`, `QUY_DINH_CHI_TIET` | NĐ/TT → Luật | 1.0 |
| Viện dẫn | `DAN_CHIEU` | điều nguồn → điều đích | 0.9 |
| Sửa đổi | `SUA_DOI`, `BO_SUNG` | văn bản mới → cũ | 0.8 |
| Thay thế | `THAY_THE`, `BAI_BO` | văn bản mới → cũ | 0.3 (chỉ dùng để chuyển sang bản mới) |

### 3.3. Index & ràng buộc

```cypher
CREATE CONSTRAINT vb_id   IF NOT EXISTS FOR (n:VanBan) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT dieu_id IF NOT EXISTS FOR (n:Dieu)   REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT khoan_id IF NOT EXISTS FOR (n:Khoan) REQUIRE n.id IS UNIQUE;
CREATE CONSTRAINT diem_id IF NOT EXISTS FOR (n:Diem)   REQUIRE n.id IS UNIQUE;
CREATE INDEX trang_thai_dieu IF NOT EXISTS FOR (n:Dieu) ON (n.trang_thai);
```

> Lưu ý: `Neo4jBackend` hiện truy vấn `MATCH (n {id: fid})` **không có label** → không dùng được index theo label. Cần bổ sung nhãn chung `:LegalNode` cho mọi node và tạo constraint trên `:LegalNode(id)`, hoặc sửa Cypher thành `MATCH (n:LegalNode {id: fid})`.

---

## 4. Lộ trình chi tiết

### Tuần 1 (18/11 – 24/11): Nền tảng dữ liệu & module lõi

| # | Công việc | Đầu ra | Ước lượng |
|---|-----------|--------|-----------|
| 1.1 | Rà soát schema hiện tại, đối chiếu mục 3; viết migration thêm `:LegalNode`, chuẩn hóa `trang_thai` | `migrations/001_legal_node.cypher` | 0.5 ngày |
| 1.2 | Kiểm tra ánh xạ `id` Qdrant ↔ Neo4j (script đếm ID lệch) | `scripts/check_id_mapping.py`, báo cáo lệch = 0 | 0.5 ngày |
| 1.3 | Bổ sung quan hệ còn thiếu khi parse vbpl.vn: `HUONG_DAN`, `DAN_CHIEU` (regex "theo quy định tại Điều X…") | Cập nhật module ingest | 1.5 ngày |
| 1.4 | Đưa `reasoning_graph.py` vào codebase (module `kg/reasoning/`), sửa Cypher dùng `:LegalNode` | Module + `Neo4jBackend` chạy trên DB thật | 0.5 ngày |
| 1.5 | Viết unit test với `DictBackend`: số hop, đa cha, cạnh chéo, lọc hết hiệu lực, truy ngược supporting | `tests/test_reasoning_graph.py` (≥ 10 case) | 1 ngày |

**Mốc M-W1:** `build(seeds, k=2)` chạy trên Neo4j thật, test xanh.

### Tuần 2 (25/11 – 01/12): Tích hợp pipeline RAG

| # | Công việc | Đầu ra | Ước lượng |
|---|-----------|--------|-----------|
| 2.1 | Chèn bước mở rộng KG sau RRF: top-N seed (N = 5) → `build()` | Pipeline mới, có cờ `ENABLE_KG_EXPANSION` | 0.5 ngày |
| 2.2 | Xếp hạng node mở rộng: `score = score_seed × decay^hop × w(rel)`, lấy top-M (M = 8) đưa vào context | `rank_expanded_nodes()` | 1 ngày |
| 2.3 | Xử lý hiệu lực theo thời điểm: nếu gặp `THAY_THE`/`SUA_DOI` → nhảy sang phiên bản còn hiệu lực; hỗ trợ `as_of_date` | `resolve_current_version()` | 1 ngày |
| 2.4 | Prompt Claude trả về JSON gồm `answer` + `citations: [node_id]`; validate ID có trong context | Prompt mới + parser có fallback regex | 1 ngày |
| 2.5 | Gán `used_ids = citations` → `_mark_supporting`; lưu trace (Postgres JSONB hoặc file) theo `query_id` | Bảng `reasoning_traces` | 0.5 ngày |
| 2.6 | Giới hạn hiệu năng: `max_fanout=15`, `max_nodes=300`, timeout truy vấn Neo4j 2s, cache LRU theo `(seed_ids, k)` | Cấu hình trong `settings.py` | 0.5 ngày |

**Mốc M-W2:** Hỏi một câu → câu trả lời có trích dẫn + trace được lưu.

### Tuần 3 (02/12 – 08/12): API, giao diện & đánh giá

| # | Công việc | Đầu ra | Ước lượng |
|---|-----------|--------|-----------|
| 3.1 | API `GET /queries/{id}/reasoning-graph` (trả `ReasoningGraph.to_dict()`), `GET /queries/{id}/explain/{node_id}` | FastAPI router + schema Pydantic | 0.5 ngày |
| 3.2 | Component frontend `ReasoningGraphView` (vis-network, layout phân cấp theo hop), tái dùng logic từ `render_html` | Nút "Xem đồ thị suy diễn" dưới mỗi câu trả lời | 1.5 ngày |
| 3.3 | Panel chi tiết node: hop, "suy diễn từ", đường từ seed, trạng thái hiệu lực; bật/tắt "chỉ đường hỗ trợ" | UI hoàn chỉnh | 0.5 ngày |
| 3.4 | Chạy eval trên bộ 50–100 câu hỏi luật lao động với k = 0/1/2/3 (mục 5) | `eval/kg_hop_results.md` | 1.5 ngày |

**Mốc M-W3:** Demo end-to-end + bảng kết quả chọn k.

### Tuần 4 (09/12 – 15/12): Tinh chỉnh, kiểm thử & viết báo cáo

| # | Công việc | Đầu ra | Ước lượng |
|---|-----------|--------|-----------|
| 4.1 | Tinh chỉnh `w(rel)`, `decay`, M theo kết quả eval; chốt k | Cấu hình cuối | 1 ngày |
| 4.2 | Kiểm thử tích hợp + kiểm thử tải (20 truy vấn đồng thời) | Báo cáo p50/p95 latency | 1 ngày |
| 4.3 | Phân tích lỗi: câu hỏi mà ground truth không với tới được trong k hop → bổ sung quan hệ còn thiếu | Danh sách lỗi + hướng khắc phục | 1 ngày |
| 4.4 | Viết chương báo cáo khóa luận: thiết kế, thuật toán, kết quả, hình đồ thị minh họa | Chương "Suy diễn trên đồ thị tri thức" | 2 ngày |

**Mốc M-W4:** Tính năng đóng băng, báo cáo hoàn thành.

---

## 5. Kế hoạch đánh giá

### 5.1. Dữ liệu

Tái sử dụng bộ 50–100 câu hỏi luật lao động (nghỉ việc, thử việc, trợ cấp, tăng ca…) có ground truth mức Điều/Khoản. Bổ sung cột `can_suy_dien` (câu cần ≥ 2 văn bản, VD luật + nghị định hướng dẫn).

### 5.2. Chỉ số

| Chỉ số | Định nghĩa | Mục tiêu |
|--------|-----------|----------|
| **Recall@context** | % node ground truth có trong context gửi LLM | k tốt nhất > k=0 ít nhất 15 điểm % ở nhóm `can_suy_dien` |
| **Reachability@k** | % node ground truth nằm trong đồ thị k hop (trước xếp hạng) | Đo trần lý thuyết của từng k |
| **Citation precision** | % trích dẫn của LLM đúng ground truth | ≥ 0.8 |
| **Hop xa nhất được dùng** | Phân bố `max_hop_of_used` | Căn cứ chọn k |
| **Expired leakage** | % node hết hiệu lực trong context | = 0 |
| **Kích thước context** | Số node / token đưa vào LLM | Không tăng quá 2× so với k=0 |
| **Độ trễ** | p50 / p95 của bước mở rộng KG | p95 < 500 ms |
| **Quan hệ hỗ trợ** | Phân bố `relations_supporting` | Phân tích định tính trong báo cáo |

### 5.3. Thiết kế thí nghiệm

| Cấu hình | k | Xếp hạng node mở rộng | Lọc hiệu lực |
|----------|---|------------------------|--------------|
| Baseline | 0 | — | Có |
| A | 1 | Có | Có |
| B | 2 | Có | Có |
| C | 3 | Có | Có |
| Ablation 1 | 2 | Không (lấy hết) | Có |
| Ablation 2 | 2 | Có | Không |

Quy tắc chọn k: **k nhỏ nhất** mà Recall@context không tăng thêm > 3 điểm % khi tăng k lên 1, và p95 latency vẫn đạt.

---

## 6. Kiểm thử

| Loại | Nội dung |
|------|----------|
| Unit | Đúng số hop; node nhiều cha; cạnh chéo không vào provenance; lọc hết hiệu lực; seed không tồn tại; k=0; đồ thị có chu trình; `max_nodes` cắt đúng |
| Tích hợp | Pipeline end-to-end với Neo4j trong Docker (testcontainers hoặc compose profile `test`) |
| Hồi quy | Chạy lại bộ eval mỗi khi thay đổi ingest/quan hệ, so với kết quả đã lưu |
| Tải | 20 truy vấn đồng thời, đo p95; kiểm tra pool kết nối Neo4j |
| UI | Đồ thị 300 node vẫn tương tác mượt; truy vấn không có cạnh hỗ trợ hiển thị đúng |

---

## 7. Rủi ro & phương án

| Rủi ro | Mức | Phương án |
|--------|-----|-----------|
| Bùng nổ số node khi k ≥ 3 (node `VanBan` có hàng trăm `CO_DIEU`) | Cao | `max_fanout`, `max_nodes`; không mở rộng ngược lên `VanBan` qua `CO_DIEU` từ hop ≥ 1 (cấu hình chiều theo từng quan hệ) |
| Thiếu quan hệ `DAN_CHIEU`/`HUONG_DAN` do parse kém | Cao | Regex + kiểm tra thủ công mẫu 50 điều; ghi nhận trong phân tích lỗi |
| LLM trích dẫn ID không có trong context hoặc sai định dạng | Trung bình | Structured output + validate; fallback khớp theo "Điều X Khoản Y" |
| ID Qdrant và Neo4j lệch nhau | Trung bình | Script kiểm tra ở bước 1.2, chạy trong CI |
| Độ trễ tăng do nhiều truy vấn Neo4j mỗi hop | Trung bình | Gộp frontier bằng `UNWIND` (đã làm), cache LRU, timeout |
| Trạng thái hiệu lực chưa đầy đủ trong dữ liệu | Trung bình | Mặc định coi là còn hiệu lực nhưng gắn cảnh báo; ưu tiên cập nhật từ Công báo |

---

## 8. Cấu hình đề xuất

```python
# settings.py
KG_EXPANSION = {
    "enabled": True,
    "k": 2,                       # chốt lại sau eval (mục 5.3)
    "num_seeds": 5,
    "max_fanout": 15,
    "max_nodes": 300,
    "top_m_context": 8,
    "hop_decay": 0.7,
    "skip_expired": True,
    "neo4j_timeout_s": 2,
    "rel_weights": {
        "HUONG_DAN": 1.0, "QUY_DINH_CHI_TIET": 1.0, "DAN_CHIEU": 0.9,
        "SUA_DOI": 0.8, "BO_SUNG": 0.8,
        "CO_DIEU": 0.6, "CO_KHOAN": 0.6, "CO_DIEM": 0.6,
        "THAY_THE": 0.3, "BAI_BO": 0.3,
    },
}
```

---

## 9. Cấu trúc thư mục

```
legaltech/
├── kg/
│   └── reasoning/
│       ├── __init__.py
│       ├── graph.py          # ReasoningGraphBuilder, data model
│       ├── backends.py       # Neo4jBackend, DictBackend
│       ├── ranking.py        # rank_expanded_nodes
│       ├── validity.py       # resolve_current_version, is_expired
│       └── explain.py        # provenance_paths, explain
├── api/routers/reasoning.py  # GET /queries/{id}/reasoning-graph
├── migrations/001_legal_node.cypher
├── scripts/check_id_mapping.py
├── eval/
│   ├── questions_labor.md
│   ├── run_kg_hop_eval.py
│   └── kg_hop_results.md
└── tests/test_reasoning_graph.py
```

---

## 10. Checklist bàn giao

- [ ] Migration `:LegalNode` + constraint đã chạy
- [ ] Ánh xạ ID Qdrant ↔ Neo4j lệch = 0
- [ ] Unit test ≥ 10 case, tất cả pass
- [ ] Pipeline có cờ bật/tắt mở rộng KG
- [ ] Claude trả `citations` dạng ID, có validate
- [ ] Trace lưu theo `query_id`, API trả được đồ thị
- [ ] UI hiển thị đồ thị, panel chi tiết, lọc đường hỗ trợ
- [ ] Bảng eval k = 0/1/2/3 + ablation, đã chốt k
- [ ] Expired leakage = 0 trên tập eval
- [ ] p95 latency bước mở rộng < 500 ms
- [ ] Chương báo cáo + hình minh họa đồ thị suy diễn
