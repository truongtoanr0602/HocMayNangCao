# Trợ lý tra cứu pháp luật lao động P1 và P2

Dự án tra cứu 8 văn bản DOCX bằng hai phương pháp. P1 là lựa chọn mặc định.

| Phương pháp | Truy xuất mặc định | Nguồn dùng để trả lời |
|---|---|---|
| P1 | So sánh cosine trên Text v1 | Text v1, gộp nguồn đã nằm nguyên văn trong nguồn khác |
| P2 | So sánh cosine trên Text v2, suy diễn theo ontology từ 5 nút đầu, tối đa 2 bước rồi tỉa nhánh yếu | Text v1 theo cùng `node_id`, gộp phần trùng |

Lệnh hỏi đáp chạy cục bộ khi chưa bật `--gemini`. P2 chỉ tìm bằng vector một lần.
Hệ thống tra nội dung đầy đủ trong kho văn bản của P1, kiểm tra phiên bản và giới hạn
ngữ cảnh mặc định ở 10 nguồn, 12.000 ký tự kể cả phần dẫn. Khi gộp nguồn, hệ thống
giữ vị trí Khoản và Điểm để đối chiếu trích dẫn. Xem [quy tắc suy diễn và kết quả trên 99 câu DEV](BaoCao/P2_Ontology_KHop.md).

## Chạy tại thư mục gốc

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
python -m legal_preprocessing.cli
python -m legal_kg.cli build
python -m legal_kg.cli search --title "BLLĐ 2019"
python -m legal_kg.cli inspect --chunk-id 00e7045e70338c40ac64
```

## Tra cứu và hỏi đáp

Khi đã có văn bản nút và chỉ mục embedding, cài thư viện trong `requirements-embedding.txt`.
Hai lệnh đầu dùng vector DEV đã lưu. Lệnh cuối dùng mô hình embedding cục bộ.

```powershell
python -m legal_kg.ask --pipeline p1 --dev-id q135
python -m legal_kg.ask --pipeline p2 --dev-id q135
python -m legal_kg.ask "Nghỉ hằng năm được bao nhiêu ngày?" --pipeline p2
```

Để dùng Gemini, cấu hình `GEMINI_API_KEY` trong `.env` rồi chạy lệnh dưới đây.
Lệnh có thể phát sinh phí. Gemini tham gia phân loại, tách ý, sinh và kiểm chứng câu trả lời.
Hệ thống kiểm tra trích dẫn và quyền riêng tư trước khi trả kết quả.

```powershell
python -m legal_kg.ask "Nghỉ hằng năm được bao nhiêu ngày?" --pipeline p2 --gemini
```

Để mở giao diện chat, cài `requirements-ui.txt` rồi chạy lệnh dưới đây. Trang cho phép chọn P1, P2 hoặc so sánh,
và tắt Gemini để chỉ xem điều luật. Khi Gemini gặp sự cố, trang tự chuyển sang hiển thị điều luật tìm được.

```powershell
python -m streamlit run app.py
```

- Dùng `--event-date YYYY-MM-DD` cùng `--gemini` để chỉ định ngày sự việc.
- Dùng `--pipeline p2 --hops 1`, `--hops 2` hoặc `--hops 3` để đặt giới hạn suy diễn. Mặc định là 2, cố định cho mọi câu hỏi. Cây HTML và JSON ngoại tuyến hiển thị đường đi và mã luật.
- Dùng `--pipeline p2 --p2-one-hop` để đối chiếu với P2 một bước trước khi thêm ontology, vẫn lấy toàn văn v1.
- Dùng `--pipeline p2 --p2-native` để đối chiếu với P2 cũ, giữ nguyên nguồn Text v2.
- Dùng `--pipeline p2 --text-version v1` để tìm trực tiếp trên v1 và mở rộng một bước.
- Dùng `--corpus-v1` để chỉ định tệp toàn văn khác. Tệp cần khớp với manifest v1 và đồ thị đang dùng.
- Thêm `--json output/kg/ask/answer.json` cùng `--gemini` để lưu câu trả lời và `performance` gồm thời gian đầu cuối, token vào, ra và tổng. Nếu thiếu số liệu sử dụng, giá trị token là `null`. Lần hỏi đầu tiên tính cả thời gian nạp chỉ mục và mô hình.
- Thêm `--neo4j` để tìm vector bằng Neo4j. Bước suy diễn và ánh xạ vẫn dùng dữ liệu cục bộ cùng phiên bản. Xem [hướng dẫn nạp riêng v1 và v2](README-kg.md#neo4j-cho-p2).

Ví dụ sau dùng vector đã lưu. Mở [cây minh họa](output/kg/ask/p2-ontology-q015.html) để xem hai bước R3 và R2 ở nguồn E04.

```powershell
python -m legal_kg.ask --pipeline p2 --dev-id q015 --hops 2 --html output/kg/ask/p2-ontology-q015.html --json output/kg/ask/p2-ontology-q015.json
```

## Đánh giá P1 và P2

[Báo cáo thực nghiệm](BaoCao/DanhGia_E2E_P1_P2.md) tách đánh giá truy xuất trên DEV và TEST khỏi đợt Gemini trên 10 câu DEV.
Các lệnh dưới đây chỉ đọc dữ liệu cục bộ và ghi báo cáo. Lệnh cuối cần các phản hồi Gemini của đợt hiện tại đã lưu trong `output/kg/study/current/pilot/`.

```powershell
python -m evaluation.study.benchmark
python -m evaluation.study.benchmark --test
python -m evaluation.study.e2e
```

Xem [quy trình thực nghiệm](evaluation/study/README.md) và [phiếu chấm câu trả lời hiện tại](output/kg/study/current/review.html).

## Tài liệu

- [Phương pháp P1 và P2, Text v1 và Text v2](BaoCao/TomTat_P1_P2_TextV1_TextV2.md)
- [Tiền xử lý DOCX](README-preprocessing.md)
- [KG cấu trúc, cấu hình Neo4j và kiểm thử tích hợp](README-kg.md)
- [Kế hoạch triển khai](docs/superpowers/plans/2026-10-12-structural-kg-rag-roadmap.md)
- [Thiết kế KG cấu trúc](docs/superpowers/specs/2026-10-12-structural-kg-design.md)

## Trạng thái và giới hạn

Snapshot tiền xử lý v4 hiện có 3.689 chunk; graph có 8.432 node và 10.816 cạnh.
Mỗi nhánh chia ở cấp nhỏ nhất: Điều không có Khoản → Điều; Khoản không có Điểm → Khoản;
Khoản có Điểm → từng Điểm. Phần dẫn của Điều/Khoản được giữ cùng nội dung con.
Phụ lục tách khỏi Điều chính; bảng giữ cột trống, tọa độ ô gộp và tiêu đề.
Chunk không vượt 6.000 ký tự, có `structure_path` và `source_spans` để đối chiếu nguồn.
Loader dùng `load` bình thường cho snapshot này; cờ `--allow-legacy-metadata` chỉ dành cho dữ liệu cũ.
KG có node Khoản/Điểm và các cạnh `REFERS_TO`, `GUIDES`, `DETAILS` ở cấp đơn vị và văn bản.
208 cảnh báo viện dẫn chưa xác định được đích được giữ trong graph để đối chiếu.
Các quy tắc không bao phủ mọi cách diễn đạt và chưa kiểm chứng hiệu lực pháp lý tự động.
Chunk giữ `title`, `short_title` tùy chọn; tra cứu hỗ trợ cả tên gốc và tên rút gọn.
Kiểm thử Neo4j thật được bật riêng, yêu cầu server đang chạy.

## Các thư mục đang dùng

| Thư mục | Vai trò |
|---|---|
| `data/`, `legal_preprocessing/`, `output/preprocessed/` | Tám DOCX nguồn, bộ tiền xử lý, đoạn văn bản và vị trí đối chiếu |
| `legal_kg/` và `legal_kg/prompts/` | Dựng đồ thị, tra cứu P1/P2 và sinh câu trả lời có kiểm chứng |
| `output/kg/structural_graph.json`, `embedding_text/`, `embedding_text_v2/`, `embedding_benchmark/` | Đồ thị, hai phiên bản văn bản và các chỉ mục trong `output/kg/` |
| `evaluation/`, `evaluation/study/` | Câu hỏi, nhãn đã duyệt, cấu hình đã chốt và quy trình đánh giá |
| `output/kg/ask/`, `output/kg/study/` | Ví dụ tra cứu, trang duyệt, kết quả và lịch sử chi phí trên máy |
| `scripts/`, `tests/` | Tiện ích Neo4j, hiệu chỉnh và kiểm thử |
| `output/kg/archives/` | Bản lưu cục bộ của các thử nghiệm cũ, tách khỏi dữ liệu tra cứu |

Các báo cáo cũ có thể nhắc đến các nhánh thử nghiệm đã dừng. Xem [hướng dẫn hiện tại](evaluation/study/README.md)
để so sánh P1 và P2. Giữ khóa API trong `.env` theo mẫu `.env.example` và tránh đưa khóa vào Git.
