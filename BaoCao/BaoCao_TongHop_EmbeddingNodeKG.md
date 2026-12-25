# Báo cáo tổng hợp: Embedding node KG và đánh giá truy xuất

**Đề tài:** Trợ lý tư vấn pháp luật lao động dựa trên đồ thị tri thức (Hybrid KG–RAG), Nhóm 4, lớp 68CS1
**Giai đoạn báo cáo:** đến ngày 10/11/2026
**Mã nguồn:** repo `truongtoanr0602/HocMayNangCao`, nhánh `main` (PR #12 đã merge), issue #1–#11

---

## 1. Tóm tắt

Giai đoạn này nhóm xây dựng và đánh giá **tầng truy xuất** của trợ lý. Hệ thống chỉ dùng **đồ thị tri thức (KG)** và **embedding cho node Điều/Khoản/Điểm**; không dùng BM25 và không embed chunk. Đây là quyết định thay cho phương án Qdrant + BM25 trong đề xuất ban đầu.

Kết quả chính:

- Đã embed 4534 node Điều/Khoản/Điểm của 8 văn bản bằng 4 model, trong cùng một môi trường (Google Colab, GPU Tesla T4).
- Bộ đánh giá có 40 câu hỏi (20 dev, 20 test). Nhãn được mở rộng bằng **pooling mù**: nhóm duyệt 801 dòng và thêm 32 node đúng.
- Cấu hình được **chốt trên dev** trước khi chạy test: model **e5-base**, text Điều v1, pipeline P1. Test chỉ chạy **đúng một lần**.
- Trên test, e5-base đạt **Recall@5 = 0.833**. vn-embedding đạt **1.000** và hơn e5-base có ý nghĩa thống kê. Vì bộ dev nhỏ (18 câu có đáp án), quy tắc chọn model đã chọn sai model; báo cáo ghi nhận điều này và không sửa cấu hình sau khi xem test.
- Mở rộng KG (P2) và router không làm tăng Recall@5 trên bộ đánh giá. Tuy vậy, khi thử từng câu, P2 đã bù được bằng chứng còn thiếu.
- Vector đã được nạp vào Neo4j; độ khớp giữa vector index và tìm kiếm chính xác là 0.965 (top-10) với e5-base.
- Có công cụ `legal_kg.ask` để hỏi thử câu bất kỳ và **xem đường truy vấn trên cây KG** (trang HTML hoặc Neo4j Browser).

## 2. Bối cảnh và phạm vi

| Hạng mục | Trước giai đoạn này | Giai đoạn này |
|---|---|---|
| Dữ liệu | 8 file DOCX → chunk JSONL (`legal_preprocessing`) | Giữ nguyên |
| Đồ thị | Graph cấu trúc + cạnh dẫn chiếu (`legal_kg`), nạp Neo4j | Giữ nguyên, thêm thuộc tính vector |
| Truy xuất | Chưa có | Embedding node + mở rộng KG + router |
| Đánh giá | 40 câu hỏi nháp, nhãn v1 | Bộ nhãn v2, quy trình E0–E9, chạy test một lần |
| Sinh câu trả lời (LLM) | Chưa có | Chưa làm (giai đoạn sau) |

Phạm vi đánh giá chỉ gồm **truy xuất**: hệ thống có lấy đúng Điều/Khoản/Điểm chứa căn cứ pháp lý hay không. Chất lượng câu trả lời do LLM viết sẽ được chấm theo `answer_rubric` ở giai đoạn sau.

## 3. Các việc đã triển khai

| # | Việc | Issue | Kết quả |
|---|---|---|---|
| 1 | Scorer dùng chung cho mọi pipeline, CI paired bootstrap | #1 | `legal_kg/retrieval_eval.py` |
| 2 | Thêm 4 model, encode toàn bộ node | #2 | `legal_kg/embedding_benchmark.py`, notebook Colab |
| 3 | Mở rộng bộ câu hỏi lên ~120 câu | #3 | **Tạm hoãn**, dùng 40 câu |
| 4 | Pooling mù, chốt nhãn v2 | #4 | Trang duyệt dùng chung, 801/801 dòng |
| 5 | Chọn model M trên dev | #5 | e5-base |
| 6 | Text Điều v2 (tiêu đề + phần dẫn) | #6 | Giữ v1 |
| 7 | Pipeline P2: mở rộng KG trong ngân sách cố định | #7 | `legal_kg/kg_expansion.py` |
| 8 | Router cho câu ghi rõ địa chỉ Điều/Khoản/Điểm | #8 | `legal_kg/router.py`, đúng 3/3 câu direct ở mỗi split |
| 9 | Ngưỡng từ chối câu không trả lời được | #9 | Trong `retrieval_eval` |
| 10 | Vector vào Neo4j, vector index, kiểm tra ANN | #10 | `load-embeddings`, `check-ann` |
| 11 | Chốt cấu hình, chạy test một lần, báo cáo | #11 | `frozen_config.json`, `REPORT.md` |
| — | Công cụ hỏi thử và xem truy vấn trên cây KG | — | `legal_kg/ask.py`, `legal_kg/query_view.py` |

## 4. Phương pháp

### 4.1. Biểu diễn node

Mỗi node Điều/Khoản/Điểm được embed từ một đoạn văn bản gồm phần đầu (tên văn bản, số hiệu, địa chỉ trong cây) và toàn văn nội dung, ví dụ:

```text
Văn bản: Bộ luật Lao động 2019
Số hiệu: 45/2019/QH14
Địa chỉ: Chương VII > Mục 2 > Điều 113: Nghỉ hằng năm > Khoản 1 > Điểm a
Nội dung:
a) 12 ngày làm việc đối với người làm công việc trong điều kiện bình thường;
```

- **Text v1:** node Điều chứa toàn văn của Điều.
- **Text v2:** với Điều có Khoản, chỉ embed tiêu đề và phần dẫn, vì nội dung đã nằm ở các node Khoản/Điểm con.
- Văn bản dài hơn cửa sổ của model được cắt thành nhiều cửa sổ token có chồng lấn, rồi gộp lại thành **một vector cho mỗi node** bằng trung bình có trọng số.

### 4.2. Các model

| Key | Model | Chiều | Cửa sổ |
|---|---|---:|---:|
| e5-small | `intfloat/multilingual-e5-small` | 384 | 512 |
| e5-base | `intfloat/multilingual-e5-base` | 768 | 512 |
| vn-embedding | `AITeamVN/Vietnamese_Embedding` | 1024 | 8192 |
| bge-m3 | `BAAI/bge-m3` | 1024 | 8192 |

Mọi model được encode trên **Colab Tesla T4**, float32, tắt TF32. Revision của model và phiên bản thư viện được ghim, và nằm trong khoá cache, để kết quả so sánh được với nhau.

### 4.3. Các pipeline truy xuất

```text
câu hỏi
  └─ embedding câu hỏi → cosine với 4534 node → xếp hạng (P1)
       └─ P2: 5 node đầu làm "hạt"
             + Điều cha của hạt
             + node nối với hạt qua REFERS_TO / GUIDES / DETAILS (1 bước)
             trong ngân sách 10 node / 12.000 ký tự
       └─ router + P2: câu ghi rõ "Điều X Khoản Y … văn bản Z" → đưa node đó lên đầu
  └─ từ chối nếu cosine top-1 < ngưỡng (chọn trên dev, từ chối nhầm ≤ 10%)
```

### 4.4. Chỉ số

- **Recall nhóm @k:** một nhóm bằng chứng được tính là trúng khi top-k chứa node chính hoặc node tổ tiên có chứa nguyên văn bằng chứng. Đây là **chỉ số chính**, dùng k = 5.
- **Node chính @k:** chỉ tính khi lấy đúng node chính (khắt khe hơn).
- **Đủ mọi nhóm @k** (cho câu cần nhiều căn cứ) và **MRR@10**.
- **CI 95% paired bootstrap** (10.000 mẫu, seed 0) để biết chênh lệch giữa hai cấu hình có ý nghĩa hay không.
- **Từ chối:** tỷ lệ từ chối đúng trên câu không trả lời được, tỷ lệ từ chối nhầm trên câu có đáp án.

## 5. Bộ câu hỏi và nhãn

### 5.1. Bộ câu hỏi

| Loại | Số câu |
|---|---:|
| Diễn đạt tự nhiên | 26 |
| Tra cứu trực tiếp Điều/Khoản/Điểm | 6 |
| Cần nhiều nhóm bằng chứng (multi) | 4 |
| Không trả lời được từ corpus | 4 |

Chia 20 dev / 20 test. Các câu dùng cùng một Điều được xếp cùng split để tránh rò rỉ. Mỗi câu có nhóm bằng chứng, node chính, quote nguyên văn và `answer_rubric`.

### 5.2. Pooling mù (nhãn v2)

Nhãn ban đầu (v1) chỉ có node do người viết câu hỏi chọn, nên model có thể bị trừ điểm oan khi tìm được một căn cứ khác cũng đúng. Nhóm xử lý như sau:

1. Gom top-10 của 5 bộ truy xuất (4 model chính và minilm) cho cả 40 câu. Bỏ các node đã có trong nhãn, trộn thứ tự, ẩn điểm, thứ hạng và tên model. Được **801 dòng**.
2. Duyệt trên **trang web dùng chung** (claude.ai Artifact): mỗi dòng hiện câu hỏi, rubric, toàn văn node; người duyệt chọn *liên quan* (kèm quote nguyên văn), *không liên quan* hoặc *câu cần sửa*. Quyết định được lưu chung cho cả nhóm.
3. **Claude soạn nháp gợi ý** cho từng dòng để duyệt nhanh. Nháp **không bao giờ tự thành nhãn**: chỉ dòng có người xác nhận hoặc tự quyết định mới được nhập. Mỗi nhãn ghi nguồn (`human` / `draft_confirmed`).
4. Nhập kết quả về repo (`import_pooling_decisions.py`), kiểm tra quote phải khớp nguyên văn, rồi chốt `label_version = v2` bằng hash.

| Chỉ số pooling | Giá trị |
|---|---:|
| Dòng đã duyệt | 801 / 801 |
| Nháp được người xác nhận | 748 |
| Người tự quyết định | 53 |
| Số lần người quyết định khác nháp | 1 / 762 |
| Node đúng được thêm vào nhãn | 32 (dev 20, test 12) |

Phần lớn node được thêm thuộc Nghị định 12/2022 và Nghị định 145/2020, là các văn bản nhắc lại hoặc hướng dẫn cùng quy định với Bộ luật.

### 5.3. Kỷ luật với tập test

- Benchmark **từ chối chạy test** khi chưa có `evaluation/frozen_config.json` hoặc hash câu hỏi không khớp.
- File chốt ghi model, revision, phiên bản text, pipeline, ngưỡng từ chối, hash nhãn v2 và hash test.
- Lượt test **ghim revision model** theo file chốt và bắt buộc **dùng lại đúng vector node đã chấm trên dev** (`--require-cache`). Nếu môi trường khác, lượt chạy dừng trước khi encode và chưa được tính là một lần chạy.
- Số lần chạy test được đếm trong `test_runs.json`. Kết quả hiện tại là 1 cho mọi model.

## 6. Kết quả

### 6.1. Dev (nhãn v2), dùng để chọn cấu hình

| Model | Recall@1 | Recall@5 | Node chính @5 | MRR@10 |
|---|---:|---:|---:|---:|
| e5-small | 0.694 | 0.806 | 0.694 | 0.781 |
| e5-base | 0.722 | 0.917 | 0.750 | 0.823 |
| vn-embedding | 0.889 | 1.000 | 0.917 | 0.969 |
| bge-m3 | 0.806 | 0.889 | 0.861 | 0.917 |

**Quy tắc chọn đã chốt từ trước (#5):** nếu chênh lệch Recall@5 nằm trong CI 95% thì chọn model nhẹ và nhanh hơn. Trên dev, chỉ e5-small kém vn-embedding có ý nghĩa thống kê; e5-base (CI [0.000, +0.222]) và bge-m3 (CI [0.000, +0.278]) thì không. Trong nhóm không kém, e5-base nhẹ nhất (encode 62 s so với khoảng 210 s), nên **M = e5-base**. Text v2 và P2 không đổi Recall@5 của e5-base, nên giữ **text v1, P1**.

### 6.2. Test (chạy một lần)

| Model | Recall@1 | Recall@5 | @10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 |
|---|---:|---:|---:|---:|---:|---:|
| e5-small | 0.611 | 0.722 | 0.917 | 0.639 | 0.667 | 0.711 |
| **e5-base (M)** | 0.611 | **0.833** | 1.000 | 0.750 | 0.778 | 0.755 |
| vn-embedding | 0.833 | 1.000 | 1.000 | 0.806 | 1.000 | 0.927 |
| bge-m3 | 0.667 | 0.972 | 0.972 | 0.861 | 0.944 | 0.799 |

Chênh lệch Recall@5 trên test (CI 95%):

| Cặp | Chênh | CI | Có ý nghĩa |
|---|---:|---|---|
| vn-embedding − e5-base | +0.167 | [+0.028, +0.333] | có |
| bge-m3 − e5-base | +0.139 | [0.000, +0.306] | không |
| vn-embedding − bge-m3 | +0.028 | [0.000, +0.083] | không |
| vn-embedding − e5-small | +0.278 | [+0.111, +0.472] | có |
| bge-m3 − e5-small | +0.250 | [+0.056, +0.444] | có |
| e5-base − e5-small | +0.111 | [−0.111, +0.333] | không |

**Theo loại câu (test, Recall@5):**

| Model | Direct (3) | Tự nhiên (13) | Multi (2) | Bảng/Phụ lục (2) |
|---|---:|---:|---:|---:|
| e5-small | 1.000 | 0.692 | 0.500 | 0.250 |
| e5-base | 1.000 | 0.846 | 0.500 | 0.250 |
| vn-embedding | 1.000 | 1.000 | 1.000 | 1.000 |
| bge-m3 | 1.000 | 1.000 | 0.750 | 1.000 |

### 6.3. Text v2, P2 và router trên test

| Model | v1 | v2 | P2 | Router + P2 |
|---|---:|---:|---:|---:|
| e5-small | 0.722 | 0.861 | 0.778 | 0.778 |
| e5-base | 0.833 | 0.806 | 0.833 | 0.833 |
| vn-embedding | 1.000 | 0.833 | 1.000 | 1.000 |
| bge-m3 | 0.972 | 0.861 | 0.972 | 0.972 |

Không chênh lệch nào ở bảng này có ý nghĩa thống kê. Text v2 làm giảm Recall@5 ở 3/4 model, nên quyết định giữ v1 được xác nhận. Router định tuyến đúng 3/3 câu direct và không định tuyến nhầm câu nào khác; tuy vậy các câu direct vốn đã đạt 1.000 bằng tìm kiếm vector.

### 6.4. Từ chối trả lời (ngưỡng chốt trên dev)

| Model | Ngưỡng | Từ chối đúng | Từ chối nhầm |
|---|---:|---:|---:|
| e5-small | 0.888 | 2 / 2 | 1 / 18 |
| e5-base | 0.838 | 1 / 2 | 0 / 18 |
| vn-embedding | 0.470 | 2 / 2 | 0 / 18 |
| bge-m3 | 0.579 | 1 / 2 | 0 / 18 |

### 6.5. Chi phí và Neo4j

| Model | Encode 4534 node (T4) | RAM đỉnh | GPU đỉnh | Encode 20 câu hỏi (T4) | ANN khớp top-10 |
|---|---:|---:|---:|---:|---:|
| e5-small | 19 s | 1.9 GB | 0.5 GB | 0.76 s | 0.990 |
| e5-base | 62 s | 2.5 GB | 1.1 GB | 0.41 s | 0.965 |
| vn-embedding | 215 s | 3.6 GB | 2.2 GB | 0.56 s | 0.975 |
| bge-m3 | 206 s | 3.6 GB | 2.2 GB | 0.46 s | 0.945 |

Vector của cả 4 model nằm trong Neo4j, mỗi model một thuộc tính `embedding_<model>` và một vector index cosine, lọc theo snapshot. Cột "ANN khớp top-10" so kết quả của vector index (HNSW) với tìm kiếm cosine chính xác.

## 7. Công cụ hỏi thử và xem truy vấn trên cây KG

Lệnh `legal_kg.ask` cho phép hỏi câu bất kỳ, ngoài bộ đánh giá:

```powershell
python -m legal_kg.ask "Làm thêm giờ vào ban đêm thì được trả lương thế nào?" --pipeline p2 --k 10 --open
python -m legal_kg.ask "..." --expect "Điều 98 Bộ luật Lao động 2019" --model e5-base vn-embedding --cypher
```

- **Trong terminal:** danh sách node kèm điểm, nguồn (vector / mở rộng KG / router), địa chỉ đầy đủ và trích đoạn, cùng quyết định trả lời hay từ chối.
- **Trang HTML** (`--open`): mỗi model một cây Văn bản → Chương → Mục → Điều → Khoản → Điểm. Node lấy bằng vector tô xanh, node do mở rộng KG thêm vào tô tím kèm lý do (ví dụ "Điều cha của hạt #2", "hạt #1 → dẫn chiếu"), node router tô cam. Mỗi node có các cạnh dẫn chiếu kèm câu trích làm bằng chứng. Đáp án mong đợi bị bỏ sót có viền đỏ.
- **Neo4j Browser** (`--cypher`): in câu Cypher vẽ đúng subgraph đó từ snapshot đã nạp.

Đây là công cụ để khám phá, không dùng để đánh giá: câu hỏi được encode trên CPU của máy cá nhân nên điểm có thể lệch ở chữ số thứ ba so với lượt đánh giá chính thức.

## 8. Phát hiện quan trọng

1. **Quy tắc chọn model thiếu lực thống kê.** Với 18 câu có đáp án ở dev, quy tắc "chênh trong CI thì chọn model nhẹ hơn" đã chọn e5-base, trong khi trên test vn-embedding hơn có ý nghĩa. Cần bộ dev lớn hơn trước khi chọn lại.
2. **Recall@5 của vn-embedding chạm trần** (1.000 ở cả dev và test). Với bộ câu hỏi nhỏ, chỉ số này không còn phân biệt được các model ở nhóm đầu. Các chỉ số khắt khe hơn (Recall@1 0.833, node chính @5 0.806) vẫn còn khoảng cách tới trần.
3. **Câu có bằng chứng trong bảng/Phụ lục là điểm yếu của e5** (Recall@5 0.250). Lý do có thể là cửa sổ 512 token cắt các bảng dài thành nhiều mảnh.
4. **Ngưỡng từ chối mong manh.** Mỗi split chỉ có 2 câu âm. Khi thử câu ngoài phạm vi ("thủ tục đăng ký kết hôn với người nước ngoài"), e5-base không từ chối (0.841, so với ngưỡng 0.838), còn vn-embedding từ chối rõ ràng (0.364, so với ngưỡng 0.470).
5. **Mở rộng KG có ích theo từng câu nhưng chưa thấy trên chỉ số tổng.** Ở câu "làm thêm giờ vào ban đêm", chỉ P2 mới lấy được Điều 98 (Điều cha), là node duy nhất chứa mức 150/200/300%. P1 với k=5 thiếu thành phần này.
6. **Mất công thức trong dữ liệu.** Công thức tính lương trong DOCX là ảnh, nên 4 điều (NĐ 145 Điều 56, 57 và NĐ 158 Điều 23, 24) không còn công thức trong corpus.
7. **Cạnh dẫn chiếu bị nhân bản xuống node con.** Phần dẫn của một Điều được chép vào từng điểm con, nên cạnh "theo khoản 3 Điều 98" xuất hiện ở mọi điểm của NĐ 145 Điều 57. Hệ quả là P2 kéo nhiều node lặp nội dung vào ngữ cảnh.
8. **Kết quả nhạy với môi trường.** Chỉ nâng phiên bản thư viện đã làm e5-small đổi kết quả một câu trên dev (cosine lệch khoảng 0.001), nên mọi model phải được encode trong cùng một môi trường. Trong quá trình làm, một lượt encode CPU cũ đã ghi đè run bge-m3; lỗi này được phát hiện và khôi phục bản T4 trước khi chốt cấu hình (top-10 của hai bản trùng nhau ở mọi câu).

## 9. Giới hạn

- Bộ câu hỏi nhỏ (18 câu có đáp án mỗi split): chênh lệch cỡ một câu (0.056) nằm trong nhiễu.
- Nhãn do nhóm biên soạn và duyệt, có nháp gợi ý của Claude được người xác nhận; **chưa được chuyên gia pháp lý thẩm định**. Bằng chứng đúng nằm ngoài top-10 của cả 5 bộ truy xuất vẫn có thể bị bỏ sót.
- Câu hỏi được viết sau khi đọc văn bản, nên chưa đại diện cho câu hỏi thật của người dùng. Chỉ có 2 câu bảng/Phụ lục và 4 câu multi.
- 20 câu test hiện tại **đã được dùng**: nếu đổi cấu hình dựa trên kết quả test, các con số test không còn là ước lượng khách quan.
- Chưa có lớp sinh câu trả lời, nên chưa đo được chất lượng câu trả lời cuối cùng.

## 10. Việc tiếp theo

| Ưu tiên | Việc | Ghi chú |
|---|---|---|
| 1 | Mở rộng bộ câu hỏi lên ~120 câu (#3) | Viết trước khi chạy model. Ưu tiên câu multi, bảng/Phụ lục và câu không trả lời được. Chỉ thêm vào cuối `SEEDS` |
| 2 | Chọn lại model trên dev mới, chạy một lần trên **câu test mới** | Ứng viên hàng đầu: vn-embedding, bge-m3 |
| 3 | Chép tay 4 công thức thành văn bản | Dùng metadata ghi đè; cần dựng lại corpus và encode lại |
| 4 | Loại node trùng (cha/con) khi dựng ngữ cảnh; gắn cạnh lấy từ phần dẫn vào cấp Điều | Đánh giá trên dev mới |
| 5 | Lớp sinh câu trả lời bằng LLM, có trích dẫn | Chấm theo `answer_rubric` |

## Phụ lục A. File và lệnh chính

| Thành phần | Đường dẫn |
|---|---|
| Quy trình đánh giá E0–E9 | `evaluation/README.md` |
| Báo cáo kết quả chi tiết | `output/kg/embedding_benchmark/REPORT.md` |
| Bảng số liệu dev / test | `output/kg/embedding_benchmark/{comparison,pipelines,text_versions}.md`, `…/test/*.md` |
| Cấu hình đã chốt | `evaluation/frozen_config.json` |
| Bộ câu hỏi, nhãn, kết quả pooling | `evaluation/{questions,dev,test}.jsonl`, `evaluation/pooling_review.jsonl`, `evaluation/summary.json` |
| Notebook Colab (encode / test) | `evaluation/colab_encode.ipynb`, `evaluation/colab_test.ipynb` |
| Mã nguồn chính | `legal_kg/{embedding_benchmark,retrieval_eval,kg_expansion,router,relabel_runs,ask,query_view}.py` |

```powershell
python -m legal_kg.retrieval_eval                        # chấm lại các run dev, sinh comparison.md
python -m legal_kg.kg_expansion --run output/kg/embedding_benchmark/<model>
python -m legal_kg.cli load-embeddings --run output/kg/embedding_benchmark/<model>
python -m legal_kg.cli check-ann --run output/kg/embedding_benchmark/<model>
python -m legal_kg.ask "câu hỏi" --pipeline p2 --k 10 --open
python -m pytest -q                                      # 172 pass, 2 bỏ qua (cần Neo4j thật hoặc Node.js)
```

## Phụ lục B. Lịch sử mã nguồn

| Commit | Nội dung |
|---|---|
| `a62a2e4` | Pipeline đánh giá: scorer chung, mở rộng KG, router, vector Neo4j |
| `30dd0ed` | Kết quả dev tạm thời của 4 model (nhãn v1) |
| `01d6bac` | Trang duyệt pooling, nhãn v2, gắn lại nhãn cho các run dev |
| `5714f13` | Chốt cấu hình, chạy test một lần, báo cáo cuối |
| `db07fc4` | Merge PR #12 vào `main` |

Công cụ `legal_kg.ask` và phần hiển thị cây KG (`legal_kg/query_view.py`) được làm sau PR #12 và chưa được commit tại thời điểm viết báo cáo này.
