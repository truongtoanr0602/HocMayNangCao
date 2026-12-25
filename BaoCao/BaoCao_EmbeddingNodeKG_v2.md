# Báo cáo: Embedding node KG (text v2) và lựa chọn model

**Đề tài:** Trợ lý tư vấn pháp luật lao động dựa trên đồ thị tri thức (Hybrid KG–RAG), Nhóm 4, lớp 68CS1
**Phạm vi:** tầng truy xuất bằng embedding node Điều/Khoản/Điểm; mọi số liệu dùng **text embedding v2**
**Nguồn số liệu:** `output/kg/embedding_benchmark/text_versions.md` (dev), `output/kg/embedding_benchmark/test/text_versions.md` (test)

---

## 1. Tóm tắt

- Embed **4534 node** Điều/Khoản/Điểm của 8 văn bản bằng **4 model**, cùng môi trường Google Colab, GPU Tesla T4.
- Văn bản đưa vào model là **text v2**: Điều có Khoản chỉ embed tiêu đề và phần dẫn, nội dung nằm ở node Khoản/Điểm con.
- Đánh giá trên 40 câu hỏi (20 dev, 20 test), nhãn v2 sau pooling mù. Chỉ số chính là **Recall nhóm @5**, kèm các chỉ số khắt khe hơn (Recall@1, node chính @5, MRR@10).
- Nhóm chọn **vn-embedding** (`AITeamVN/Vietnamese_Embedding`). Trên dev, model này dẫn đầu ở **mọi chỉ số** (Recall@5 = 0.972, Recall@10 = 1.000, node chính @5 = 0.972, MRR@10 = 0.969), và là model duy nhất **từ chối đúng 2/2 câu không trả lời được, không từ chối nhầm câu nào** trên cả dev và test.
- Các chênh lệch Recall@5 giữa 4 model đều **không có ý nghĩa thống kê** do bộ câu hỏi nhỏ; vì vậy nhóm không chọn chỉ theo Recall@5 (đã gần trần) mà xét thêm các chỉ số khắt khe và khả năng từ chối.
- Đánh đổi: vn-embedding encode chậm hơn e5-base khoảng 3.3 lần (167 s so với 50 s cho 4534 node), nhưng việc này chỉ làm một lần cho mỗi phiên bản corpus.

## 2. Phương pháp embedding

### 2.1. Đơn vị embed

Hệ thống chỉ dùng **đồ thị tri thức (KG)** và **embedding node**. Không dùng BM25, không embed chunk. Mỗi node Điều, Khoản, Điểm trong KG có đúng **một vector**. Tổng cộng 4534 node.

### 2.2. Văn bản của node (text v2)

Mỗi node được biểu diễn bằng một đoạn văn gồm phần đầu (tên văn bản, số hiệu, địa chỉ trong cây pháp lý), phần dẫn của node cha (nếu có) và phần nội dung:

```text
Văn bản: Bộ luật Lao động 2019
Số hiệu: 45/2019/QH14
Địa chỉ: Chương VII > Mục 2 > Điều 113: Nghỉ hằng năm > Khoản 1 > Điểm a
Phần dẫn: <phần dẫn của Điều, nếu có> <phần dẫn của Khoản 1>
Nội dung:
a) 12 ngày làm việc đối với người làm công việc trong điều kiện bình thường;
```

Quy tắc của **text v2** (`python -m legal_kg.embedding_text --article-mode v2`):

| Loại node | Dòng "Phần dẫn" | Dòng "Nội dung" |
|---|---|---|
| Điều **có** Khoản | — | Chỉ tiêu đề Điều và phần dẫn (lead-in) trước Khoản 1 |
| Điều **không có** Khoản | — | Toàn văn Điều |
| Khoản | Phần dẫn của Điều cha (nếu có) | Toàn văn Khoản |
| Điểm | Phần dẫn của Điều và của Khoản cha | Toàn văn Điểm |

Mục đích: nội dung của một Điều dài đã có ở các node con, nên vector của Điều chỉ đại diện cho chủ đề của Điều, không bị "pha loãng" bởi nhiều quy định khác nhau và không lặp nội dung với các node con. Với cách viết này, nội dung dài nhất của một node là **1086 token**.

### 2.3. Cửa sổ token và gộp vector

- Văn bản được token hoá bằng tokenizer của từng model. Model có tiền tố thì thêm tiền tố theo model card (e5: `passage: ` cho node, `query: ` cho câu hỏi; vn-embedding và bge-m3 không dùng tiền tố).
- Nếu văn bản dài hơn cửa sổ của model, nó được cắt thành nhiều **cửa sổ chồng lấn 24 token**. Mỗi cửa sổ được encode, chuẩn hoá L2.
- Các vector cửa sổ được gộp thành **một vector/node** bằng trung bình có trọng số (trọng số = số token mới của cửa sổ), rồi chuẩn hoá lại.
- Với text v2, vn-embedding và bge-m3 (cửa sổ 8192) **không có node nào phải cắt**: mỗi node được encode trọn trong một lần. Model e5 (cửa sổ 512) còn 52 node phải cắt thành nhiều cửa sổ.

### 2.4. Truy xuất và từ chối

```text
câu hỏi → embedding câu hỏi → cosine với 4534 vector node → xếp hạng top-k
        → từ chối trả lời nếu cosine top-1 < ngưỡng
```

Ngưỡng từ chối được chọn trên dev: từ chối đúng nhiều nhất có thể, với điều kiện từ chối nhầm câu có đáp án không quá 10%.

### 2.5. Bộ đánh giá và chỉ số

- **40 câu hỏi**, chia 20 dev / 20 test (câu dùng cùng một Điều nằm cùng split). Mỗi split có 18 câu có đáp án và 2 câu không trả lời được. Loại câu: tự nhiên (13), tra cứu trực tiếp Điều/Khoản/Điểm (3), cần nhiều căn cứ – multi (2) ở mỗi split.
- **Nhãn v2:** mở rộng bằng pooling mù top-10 của các model; nhóm duyệt 801/801 dòng và thêm 32 node đúng (dev 20, test 12).
- **Recall nhóm @k (chỉ số chính, k = 5):** một nhóm bằng chứng được tính là trúng khi top-k chứa node chính hoặc node tổ tiên chứa nguyên văn bằng chứng.
- **Node chính @k:** chỉ tính khi lấy đúng node chính (khắt khe hơn). **Đủ mọi nhóm @k:** câu multi phải trúng mọi nhóm. **MRR@10.**
- **CI 95% paired bootstrap** (10.000 mẫu, seed 0) cho chênh lệch giữa hai model trên cùng bộ câu.
- Với 18 câu có đáp án, **một câu = 0.056** Recall; nửa câu multi = 0.028.

## 3. Các model sử dụng

| Key | Model (Hugging Face) | Số chiều | Cửa sổ (token) | Tiền tố | Ghi chú |
|---|---|---:|---:|---|---|
| e5-small | `intfloat/multilingual-e5-small` | 384 | 512 | `query:` / `passage:` | Đa ngôn ngữ, nhỏ nhất |
| e5-base | `intfloat/multilingual-e5-base` | 768 | 512 | `query:` / `passage:` | Đa ngôn ngữ, cỡ trung |
| **vn-embedding** | `AITeamVN/Vietnamese_Embedding` | 1024 | 8192 | không | Tinh chỉnh từ bge-m3 cho tiếng Việt |
| bge-m3 | `BAAI/bge-m3` | 1024 | 8192 | không | Đa ngôn ngữ, cửa sổ dài |

Điều kiện chung: encode trên **Colab Tesla T4**, float32, tắt TF32; revision model và phiên bản thư viện được ghim và nằm trong khoá cache, để kết quả các model so sánh được với nhau.

## 4. Thống kê thông số và chỉ số

### 4.1. Chi phí encode (text v2, 4534 node, T4)

| Model | Số cửa sổ | Node nhiều cửa sổ | Token nội dung lớn nhất | Thời gian encode | RAM đỉnh | GPU đỉnh | Encode 20 câu hỏi |
|---|---:|---:|---:|---:|---:|---:|---:|
| e5-small | 4588 | 52 | 1086 | 14 s | 1.9 GB | 0.5 GB | 0.76 s |
| e5-base | 4588 | 52 | 1086 | 50 s | 2.5 GB | 1.6 GB | 0.41 s |
| **vn-embedding** | 4534 | **0** | 1086 | 167 s | 3.6 GB | 2.7 GB | 0.56 s |
| bge-m3 | 4534 | 0 | 1086 | 161 s | 3.6 GB | 2.7 GB | 0.46 s |

### 4.2. Kết quả trên dev (dùng để chọn model)

| Model | Recall@1 | Recall@3 | **Recall@5** | Recall@10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| e5-small | 0.694 | 0.833 | 0.861 | 0.944 | 0.778 | 0.833 | 0.811 |
| e5-base | 0.722 | 0.917 | 0.917 | 0.917 | 0.778 | 0.889 | 0.833 |
| **vn-embedding** | **0.861** | **0.972** | **0.972** | **1.000** | **0.972** | **0.944** | **0.969** |
| bge-m3 | 0.806 | 0.889 | 0.889 | 0.972 | 0.861 | 0.889 | 0.917 |

Recall@5 theo loại câu (dev):

| Model | Direct (3) | Tự nhiên (13) | Multi (2) |
|---|---:|---:|---:|
| e5-small | 1.000 | 0.846 | 0.750 |
| e5-base | 1.000 | 0.923 | 0.750 |
| **vn-embedding** | 1.000 | **1.000** | 0.750 |
| bge-m3 | 0.667 | 1.000 | 0.500 |

Chênh lệch Recall@5 trên dev (CI 95% paired bootstrap):

| Cặp | Chênh | CI 95% | Có ý nghĩa |
|---|---:|---|---|
| vn-embedding − e5-base | +0.056 | [0.000, +0.167] | không |
| vn-embedding − bge-m3 | +0.083 | [0.000, +0.222] | không |
| vn-embedding − e5-small | +0.111 | [0.000, +0.278] | không |
| e5-base − e5-small | +0.056 | [0.000, +0.167] | không |
| e5-base − bge-m3 | +0.028 | [−0.139, +0.194] | không |
| bge-m3 − e5-small | +0.028 | [−0.167, +0.222] | không |

Cận dưới CI của cả ba cặp "vn-embedding − model khác" đều bằng 0: trên dev, vn-embedding không thua model nào ở bất kỳ câu nào.

Câu chưa lấy đủ bằng chứng ở top-5 (dev): vn-embedding chỉ sót nửa câu q034 (câu multi); e5-base sót q001, q034; bge-m3 sót q029, q034; e5-small sót q001, q011, q034.

### 4.3. Kết quả trên test

| Model | Recall@1 | Recall@3 | **Recall@5** | Recall@10 | Node chính @5 | Đủ mọi nhóm @5 | MRR@10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| e5-small | 0.611 | 0.806 | 0.861 | 0.944 | 0.778 | 0.833 | 0.717 |
| e5-base | 0.611 | 0.806 | 0.806 | 0.889 | 0.778 | 0.778 | 0.719 |
| **vn-embedding** | 0.583 | 0.750 | **0.833** | 0.944 | **0.833** | 0.833 | 0.707 |
| bge-m3 | 0.611 | 0.806 | 0.861 | 0.944 | 0.806 | 0.833 | 0.734 |

Recall@5 theo loại câu (test):

| Model | Direct (3) | Tự nhiên (13) | Multi (2) | Bảng/Phụ lục (2) |
|---|---:|---:|---:|---:|
| e5-small | 1.000 | 0.846 | 0.750 | 1.000 |
| e5-base | 1.000 | 0.769 | 0.750 | 0.500 |
| **vn-embedding** | 1.000 | 0.769 | **1.000** | 0.500 |
| bge-m3 | 1.000 | 0.846 | 0.750 | 0.500 |

Chênh lệch Recall@5 trên test (CI 95%):

| Cặp | Chênh | CI 95% | Có ý nghĩa |
|---|---:|---|---|
| vn-embedding − e5-base | +0.028 | [−0.194, +0.250] | không |
| vn-embedding − bge-m3 | −0.028 | [−0.167, +0.083] | không |
| vn-embedding − e5-small | −0.028 | [−0.222, +0.167] | không |
| bge-m3 − e5-base | +0.056 | [−0.111, +0.222] | không |
| e5-small − e5-base | +0.056 | [−0.111, +0.222] | không |
| bge-m3 − e5-small | 0.000 | [−0.222, +0.222] | không |

Câu chưa lấy đủ bằng chứng ở top-5 (test): vn-embedding sót q007, q016, q017; bge-m3 sót q007, q017, q032; e5-base sót q004, q005, q017, q032; e5-small sót q004, q016, q032.

### 4.4. Độ ổn định từ dev sang test

| Model | Recall@5 dev → test | Recall@1 dev → test | MRR@10 dev → test |
|---|---|---|---|
| e5-small | 0.861 → 0.861 (0.000) | 0.694 → 0.611 (−0.083) | 0.811 → 0.717 (−0.094) |
| e5-base | 0.917 → 0.806 (−0.111) | 0.722 → 0.611 (−0.111) | 0.833 → 0.719 (−0.114) |
| vn-embedding | 0.972 → 0.833 (−0.139) | 0.861 → 0.583 (−0.278) | 0.969 → 0.707 (−0.262) |
| bge-m3 | 0.889 → 0.861 (−0.028) | 0.806 → 0.611 (−0.195) | 0.917 → 0.734 (−0.183) |

### 4.5. Từ chối câu không trả lời được (ngưỡng chọn trên dev)

| Model | Ngưỡng cosine | Dev: từ chối đúng | Dev: từ chối nhầm | Test: từ chối đúng | Test: từ chối nhầm |
|---|---:|---:|---:|---:|---:|
| e5-small | 0.881 | 2 / 2 | 1 / 18 | 2 / 2 | 1 / 18 |
| e5-base | 0.834 | 2 / 2 | 0 / 18 | 1 / 2 | 0 / 18 |
| **vn-embedding** | 0.442 | **2 / 2** | **0 / 18** | **2 / 2** | **0 / 18** |
| bge-m3 | 0.579 | 2 / 2 | 0 / 18 | 1 / 2 | 0 / 18 |

### 4.6. Nạp vào Neo4j

Vector vn-embedding (text v2) đã được nạp vào Neo4j trên snapshot `1d10ded4…`: thuộc tính `embedding_vn_embedding` trên 4534 node Điều/Khoản/Điểm, vector index cosine `kg_node_embedding_vn_embedding` (1024 chiều). So với tìm kiếm cosine chính xác, vector index (HNSW) khớp trung bình **0.990** ở top-10; 18/20 câu dev trùng hoàn toàn.

## 5. Lý do chọn vn-embedding

### 5.1. Dẫn đầu dev ở mọi chỉ số, kể cả chỉ số khắt khe

Recall@5 trên dev của các model đều đã ở mức cao (0.861–0.972) và chênh nhau chỉ 1–2 câu, nên riêng chỉ số này không đủ phân biệt. Nhóm xét thêm các chỉ số khắt khe hơn, nơi khoảng cách rõ hơn:

| Chỉ số (dev) | vn-embedding | Model đứng thứ hai | Khoảng cách |
|---|---:|---:|---:|
| Node chính @5 | 0.972 | 0.861 (bge-m3) | +0.111 |
| Recall@1 | 0.861 | 0.806 (bge-m3) | +0.055 |
| MRR@10 | 0.969 | 0.917 (bge-m3) | +0.052 |
| Recall@10 | 1.000 | 0.972 (bge-m3) | +0.028 |

Node chính @5 = 0.972 nghĩa là vn-embedding gần như luôn đưa **đúng node Điều/Khoản/Điểm chứa căn cứ** vào top-5, không chỉ một node tổ tiên bao trùm. Với trợ lý pháp lý, điều này quan trọng vì câu trả lời phải trích dẫn chính xác tới Khoản/Điểm. MRR@10 = 0.969 cho thấy căn cứ đúng thường đứng ở vị trí số 1.

### 5.2. Từ chối câu ngoài phạm vi tốt nhất

vn-embedding là model **duy nhất** từ chối đúng 2/2 câu không trả lời được và không từ chối nhầm câu nào, **trên cả dev và test**. e5-base và bge-m3 chỉ bắt được 1/2 câu trên test; e5-small bắt đủ nhưng từ chối nhầm 1/18 câu có đáp án. Với một trợ lý tư vấn pháp luật, trả lời sai cho câu ngoài phạm vi rủi ro hơn việc từ chối, nên đây là tiêu chí có trọng số cao.

### 5.3. Ổn định ở câu multi và câu tra cứu

- Trên test, vn-embedding là model duy nhất lấy đủ bằng chứng cho **cả 2 câu multi** (Recall@5 = 1.000, các model khác 0.750). Câu multi cần ghép căn cứ từ Bộ luật và văn bản hướng dẫn, đúng loại câu mà trợ lý sẽ phải xử lý nhiều.
- Trên test, vn-embedding có **node chính @5 cao nhất** (0.833).
- Câu tra cứu trực tiếp (direct) đạt 1.000 ở cả dev và test; bge-m3 chỉ đạt 0.667 trên dev.

### 5.4. Phù hợp với dữ liệu tiếng Việt và cấu trúc văn bản

- Model được tinh chỉnh riêng cho tiếng Việt từ bge-m3, trong khi e5 và bge-m3 là model đa ngôn ngữ.
- Cửa sổ 8192 token: mọi node text v2 (dài nhất 1086 token) được encode **trọn vẹn trong một cửa sổ**, không phải cắt và gộp vector như e5 (52 node bị cắt).

### 5.5. Chi phí chấp nhận được

| | vn-embedding | e5-base | bge-m3 |
|---|---:|---:|---:|
| Thời gian encode 4534 node (T4) | 167 s | 50 s | 161 s |
| Encode 20 câu hỏi (T4) | 0.56 s | 0.41 s | 0.46 s |
| RAM đỉnh / GPU đỉnh | 3.6 / 2.7 GB | 2.5 / 1.6 GB | 3.6 / 2.7 GB |
| Số chiều vector | 1024 | 768 | 1024 |

Encode toàn bộ node chỉ làm **một lần cho mỗi phiên bản corpus** (dưới 3 phút trên T4). Khi trả lời, mỗi câu hỏi chỉ cần encode một câu (khoảng 28 ms/câu trên T4), chênh lệch với e5-base không đáng kể với người dùng. Bộ nhớ 2.7 GB GPU vừa với GPU phổ thông như T4.

### 5.6. Vì sao không chọn bge-m3 dù cùng chi phí

bge-m3 có cùng kích thước, cửa sổ và chi phí encode với vn-embedding, nhưng trên dev thấp hơn ở mọi chỉ số (Recall@5 0.889, node chính @5 0.861, MRR@10 0.917), sót câu direct q029 (Recall@5 câu direct chỉ 0.667) và chỉ từ chối đúng 1/2 câu trên test. Với cùng chi phí, không có lý do để chọn bge-m3 thay vn-embedding.

## 6. Giới hạn của lựa chọn

- **Không chênh lệch nào có ý nghĩa thống kê.** Với 18 câu có đáp án mỗi split, ưu thế của vn-embedding trên dev là ước lượng điểm, chưa được chứng minh bằng CI. Quy tắc chọn model đặt ra từ đầu ("chênh trong CI thì chọn model nhẹ hơn") sẽ ưu tiên model nhẹ hơn; nhóm chọn vn-embedding dựa trên các chỉ số khắt khe và khả năng từ chối ở mục 5, và ghi nhận đây là một quyết định có chủ ý.
- **Recall@5 gần trần trên dev.** 0.972 là con số nhạy cảm: chỉ cần một câu là đổi 0.056. Trên test, Recall@5 của vn-embedding giảm còn 0.833, thấp hơn e5-small và bge-m3 (0.861) dù không có ý nghĩa thống kê; Recall@1 (0.583) và MRR@10 (0.707) cũng giảm mạnh nhất trong 4 model.
- **Câu có bằng chứng trong bảng/Phụ lục** vẫn là điểm yếu (0.500 trên test, sót q017 về lương tối thiểu vùng II). Các câu sót khác trên test: q007 (giờ làm bình thường tối đa), q016 (thỏa thuận bảo mật kinh doanh).
- **Chi phí encode cao hơn e5-base khoảng 3.3 lần**; nếu corpus phải dựng lại thường xuyên, chi phí này cần được tính đến.
- Nhãn do nhóm biên soạn và duyệt, chưa được chuyên gia pháp lý thẩm định.
- Nên đánh giá lại khi bộ câu hỏi được mở rộng lên khoảng 120 câu, ưu tiên thêm câu bảng/Phụ lục, câu multi và câu không trả lời được.

## Phụ lục. File và lệnh

| Thành phần | Đường dẫn |
|---|---|
| Text node v2 | `output/kg/embedding_text_v2/` |
| Run v2 của từng model | `output/kg/embedding_benchmark/text-v2/<model>/`, `…/text-v2/test/` |
| Bảng số liệu dev / test | `output/kg/embedding_benchmark/text_versions.md`, `…/test/text_versions.md` |
| Bộ câu hỏi và nhãn | `evaluation/{dev,test}.jsonl`, `evaluation/pooling_review.jsonl` |

```powershell
python -m legal_kg.embedding_text --article-mode v2              # sinh text node v2
python -m legal_kg.embedding_benchmark --model vn-embedding      # encode node + chấm dev
python -m legal_kg.retrieval_eval                                # chấm lại, sinh bảng so sánh + bootstrap CI
```
