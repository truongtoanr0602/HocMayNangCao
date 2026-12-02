# Giải thích đồ thị suy diễn k-hop trên Neo4j

Câu hỏi: **"Làm thêm giờ vào ban đêm được trả lương thế nào?"**

```powershell
python -m legal_kg.ask "Làm thêm giờ vào ban đêm được trả lương thế nào?" --pipeline khop --hops 2 --expect "Điều 98 BLLĐ 2019" --neo4j
```

Lệnh dùng model e5-base, 5 seed, tối đa 2 bước (hop), hệ số giảm 0.9 mỗi bước, mỗi node mở rộng tối đa 15 láng giềng, và ngân sách context 10 node / 12.000 ký tự.

![Đồ thị suy diễn trong Neo4j Browser (bản trước khi bổ sung đường phụ và cạnh CONTAINS)](hinh/do_thi_suy_dien_neo4j.png)

> **Ảnh trên là bản cũ.** Bản cũ chỉ ghi một đường đến cho mỗi node và không vẽ cạnh cấu trúc. Vì vậy trên ảnh chỉ thấy Khoản 3 nối vào Điều 98, còn Khoản 1 và Khoản 2 thì không, dù cả ba đều thuộc Điều 98. Bản hiện tại đã sửa ba điểm (mục 1). Hãy chạy lại lệnh `ask … --neo4j` để ghi đè trace cũ (cùng id), rồi dán câu Cypher mới ở mục 7 để có hình đầy đủ.

---

## 1. Cách đọc đồ thị

| Thành phần | Ý nghĩa |
|---|---|
| **Nút `ReasoningTrace`** (1 nút, ở giữa) | Một lần hỏi. Nút lưu câu hỏi, model, số hop, thời điểm hỏi và `expected_rank` (hạng đầu tiên khớp đáp án). |
| **Nút `KGNode`** | Điều/Khoản/Điểm thật trong KG: 13 node thuộc đồ thị suy diễn, cộng 4 Khoản trung gian do cạnh `CONTAINS` kéo vào. |
| `SEED` (5 cạnh) | Trace → các node **xuất phát** (top-5 tìm bằng vector). |
| `INFERRED` (12 cạnh) | Một **bước đi** trong quá trình suy diễn: từ node đã có sang node kế tiếp, theo một quan hệ có sẵn trong KG. Không phải quan hệ pháp lý mới. Thuộc tính: `hop`, `rel`, `direction`, `first`, `supporting`. |
| `RETURNED` (10 cạnh) | Trace → các node **được giữ lại làm kết quả**. Thuộc tính: `rank` (1–10), `hop`, `matches_expected`. |
| `EXPECTED` (1 cạnh) | Trace → đáp án mong đợi trong `--expect`. Chỉ dùng để kiểm tra, không ảnh hưởng kết quả. |
| `CONTAINS` (12 cạnh) | Cạnh cấu trúc **có sẵn trong KG**: Điều → Khoản → Điểm. Dùng để thấy node nào nằm trong Điều nào. |

**Ba thuộc tính quan trọng:**

- `first` trên `INFERRED`:
  - `true`: **đường chính**, tức đường tìm thấy node đầu tiên. Đường này quyết định điểm và thứ tự xếp hạng.
  - `false`: **đường phụ**, tức một đường khác cũng tới node đó ở **cùng hop**.
  - Đồ thị lưu **mọi đường ngắn nhất**. Đường quay ngược về hop nhỏ hơn không được lưu.
- `direction` trên `INFERRED`: cạnh luôn được vẽ theo chiều suy diễn (node cũ → node mới); `direction` cho biết chiều của cạnh thật trong KG.
  - `up`: đi lên Điều cha (`rel = PARENT_ARTICLE`);
  - `out`: node cũ dẫn chiếu tới node mới;
  - `in`: node mới dẫn chiếu ngược về node cũ.
- `matches_expected` trên `RETURNED`: `true` khi node **chính là** đáp án mong đợi **hoặc nằm bên trong** nó (mọi Khoản/Điểm của Điều 98).

Trong Neo4j Browser, nên đặt caption của `INFERRED` là `rel` (hoặc `hop`) và caption của `KGNode` là `title`.

---

## 2. Danh sách node

| Node | Loại | Vai trò trong trace |
|---|---|---|
| NĐ 145/2020 › Điều 57 › Khoản 1 › **Điểm a** | Point | SEED #1, RETURNED hạng 1 |
| BLLĐ 2019 › Điều 98 › **Khoản 3** | Clause | SEED #2, RETURNED hạng 2, **khớp đáp án** |
| BLLĐ 2019 › Điều 98 › **Khoản 2** | Clause | SEED #3, RETURNED hạng 3, **khớp đáp án** |
| BLLĐ 2019 › Điều 98 › Khoản 1 › **Điểm a** | Point | SEED #4, RETURNED hạng 4, **khớp đáp án** |
| NĐ 145/2020 › Điều 57 › Khoản 2 › **Điểm b** | Point | SEED #5, RETURNED hạng 5 |
| NĐ 145/2020 › **Điều 57** "Tiền lương làm thêm giờ vào ban đêm" | Article | hop 1, RETURNED hạng 6 |
| NĐ 145/2020 › Điều 55 › Khoản 1 › **Điểm a** | Point | hop 1, RETURNED hạng 7 |
| BLLĐ 2019 › **Điều 98** "Tiền lương làm thêm giờ, làm việc vào ban đêm" | Article | hop 1, RETURNED hạng 8, **EXPECTED** |
| NĐ 145/2020 › **Điều 56** "Tiền lương làm việc vào ban đêm" | Article | hop 1, RETURNED hạng 9 |
| NĐ 145/2020 › **Điều 55** "Tiền lương làm thêm giờ" | Article | hop 2, RETURNED hạng 10 |
| BLLĐ 2019 › **Điều 104** "Thưởng" | Article | hop 2, bị loại do ngân sách |
| NĐ 145/2020 › Điều 56 › **Khoản 1** | Clause | hop 2, bị loại do ngân sách |
| BLLĐ 2019 › Điều 98 › **Khoản 4** | Clause | hop 2, bị loại do ngân sách |
| BLLĐ 2019 › Điều 98 › **Khoản 1** | Clause | chỉ xuất hiện nhờ `CONTAINS` (chứa Điểm a) |
| NĐ 145/2020 › Điều 57 › **Khoản 1**, **Khoản 2** | Clause | chỉ xuất hiện nhờ `CONTAINS` (chứa Điểm a, Điểm b) |
| NĐ 145/2020 › Điều 55 › **Khoản 1** | Clause | chỉ xuất hiện nhờ `CONTAINS` (chứa Điểm a) |

Tiêu đề ngắn có thể trùng nhau trên hình, ví dụ "a) Tiền lương giờ th…" là cả Điều 57 K1 a và Điều 55 K1 a. Khi cần phân biệt, bấm vào nút để xem `id` (đường dẫn đầy đủ).

---

## 3. Đồ thị được dựng ra sao

### Bước 0: tìm bằng vector và chọn 5 seed

Câu hỏi được mã hóa bằng e5-base rồi so cosine với 4.534 node Điều/Khoản/Điểm. Năm node đầu là **seed**:

| Seed | Cosine | Node |
|---:|---:|---|
| #1 | 0.905 | NĐ 145 › Điều 57 › K1 › Điểm a: "Tiền lương giờ thực trả … được xác định theo điểm a khoản 1 Điều 55" |
| #2 | 0.895 | BLLĐ › Điều 98 › Khoản 3: làm thêm giờ vào ban đêm "còn được trả thêm 20% tiền lương" |
| #3 | 0.893 | BLLĐ › Điều 98 › Khoản 2: làm việc vào ban đêm "được trả thêm ít nhất bằng 30%" |
| #4 | 0.889 | BLLĐ › Điều 98 › K1 › Điểm a: "Vào ngày thường, ít nhất bằng 150%" |
| #5 | 0.889 | NĐ 145 › Điều 57 › K2 › Điểm b: đơn giá tiền lương sản phẩm của ngày nghỉ hằng tuần |

Cosine cao nhất là 0.905, lớn hơn ngưỡng từ chối 0.838, nên hệ thống trả lời chứ không báo "không đủ bằng chứng".

### Bước 1 (hop 1): mỗi seed đi một bước

Một bước là **lên Điều cha** hoặc **đi theo một cạnh dẫn chiếu có sẵn** (`REFERS_TO`/`GUIDES`/`DETAILS`, cả hai chiều). Điểm của node mới = điểm seed × 0.9.

**Đường chính** (`first = true`, quyết định điểm):

| Cạnh | rel / direction | Bằng chứng trong văn bản | Điểm |
|---|---|---|---:|
| Seed #1 → **Điều 57** | PARENT_ARTICLE / up | Điểm a thuộc Điều 57 | 0.815 |
| Seed #1 → **Điều 55 K1 a** | REFERS_TO / out | Seed #1: "…được xác định theo **điểm a khoản 1 Điều 55** Nghị định này" | 0.815 |
| Seed #2 (K3) → **Điều 98** | PARENT_ARTICLE / up | Khoản 3 thuộc Điều 98 | 0.805 |
| Seed #3 (K2) → **Điều 56** | REFERS_TO / in | Điều 56: "Tiền lương làm việc vào ban đêm **theo khoản 2 Điều 98** của Bộ luật Lao động…" | 0.804 |

**Đường phụ** (`first = false`). Mỗi đường tới một node đã có, ở cùng hop 1:

| Cạnh | rel / direction | Ý nghĩa |
|---|---|---|
| Seed #3 (**K2**) → **Điều 98** | PARENT_ARTICLE / up | Khoản 2 cũng thuộc Điều 98 |
| Seed #4 (**K1 Điểm a**) → **Điều 98** | PARENT_ARTICLE / up | Điểm a (qua Khoản 1) cũng thuộc Điều 98 |
| Seed #2 (K3) → **Điều 57** | REFERS_TO / in | NĐ 145 Điều 57 dẫn chiếu về khoản 3 Điều 98, tức nghị định hướng dẫn trực tiếp khoản này |
| Seed #5 (Đ57 K2 b) → **Điều 57** | PARENT_ARTICLE / up | Điểm b (qua Khoản 2) cũng thuộc Điều 57 |

Đường phụ **không làm thay đổi điểm hay thứ tự**: Điều 98 vẫn mang điểm 0.805 của đường K3. Đường phụ chỉ cho thấy **mọi** lý do khiến node được tìm tới. Bản cũ chỉ giữ đường đầu tiên, nên trên ảnh cũ thiếu cạnh từ K2 và K1 a vào Điều 98.

Hai cạnh dẫn chiếu `in` ở trên (về Điều 56 và Điều 57) là **cạnh đã gộp**. Trong KG, câu dẫn "theo khoản … Điều 98" được chép xuống từng Khoản hoặc Điểm con của Điều trong nghị định. Bước khử trùng gộp các cạnh trùng đó về node Điều chung.

### Bước 2 (hop 2): đi tiếp từ các node của hop 1

Điểm = điểm seed × 0.9 × 0.9. Ở hop này không có đường phụ.

| Cạnh | rel / direction | Bằng chứng | Điểm |
|---|---|---|---:|
| Điều 55 K1 a → **Điều 55** | PARENT_ARTICLE / up | Điểm a thuộc Điều 55 | 0.733 |
| Điều 55 K1 a → **Điều 104 "Thưởng"** | REFERS_TO / out | Định nghĩa tiền lương giờ thực trả loại trừ "tiền thưởng theo quy định tại **Điều 104** của Bộ luật Lao động" | 0.733 |
| Điều 55 K1 a → **Điều 56 K1** | REFERS_TO / in | Điều 56 K1: "Tiền lương giờ thực trả … được xác định theo **điểm a khoản 1 Điều 55**" | 0.733 |
| Điều 98 → **Điều 98 K4** | REFERS_TO / in | Khoản 4: "Chính phủ quy định chi tiết **Điều này**" | 0.725 |

Tổng cộng **13 node** trong đồ thị suy diễn và **12 cạnh `INFERRED`** (8 chính + 4 phụ).

```mermaid
flowchart LR
  subgraph H0[hop 0: seed]
    S1["#1 NĐ145 Đ57 K1 a"]
    S2["#2 BLLĐ Đ98 K3 ✓"]
    S3["#3 BLLĐ Đ98 K2 ✓"]
    S4["#4 BLLĐ Đ98 K1 a ✓"]
    S5["#5 NĐ145 Đ57 K2 b"]
  end
  subgraph H1[hop 1]
    A57["NĐ145 Điều 57"]
    P55["NĐ145 Đ55 K1 a"]
    A98["BLLĐ Điều 98 ★ expected ✓"]
    A56["NĐ145 Điều 56"]
  end
  subgraph H2[hop 2]
    A55["NĐ145 Điều 55"]
    A104["BLLĐ Điều 104 Thưởng ✗"]
    C561["NĐ145 Đ56 K1 ✗"]
    C984["BLLĐ Đ98 K4 ✗"]
  end
  S1 -- "Điều cha" --> A57
  S1 -- "dẫn chiếu →" --> P55
  S2 == "Điều cha (hỗ trợ)" ==> A98
  S3 -- "← dẫn chiếu (gộp)" --> A56
  S3 == "Điều cha (phụ, hỗ trợ)" ==> A98
  S4 == "Điều cha (phụ, hỗ trợ)" ==> A98
  S2 -. "← dẫn chiếu (phụ, gộp)" .-> A57
  S5 -. "Điều cha (phụ)" .-> A57
  P55 -- "Điều cha" --> A55
  P55 -- "dẫn chiếu →" --> A104
  P55 -- "← dẫn chiếu" --> C561
  A98 -- "← dẫn chiếu" --> C984
```

Chú thích:
- nét liền: đường chính;
- nét đứt: đường phụ không nằm trên đường hỗ trợ;
- nét đậm: cạnh nằm trên đường hỗ trợ (`supporting = true`), gồm cả đường chính lẫn đường phụ;
- ✓: node khớp đáp án (`matches_expected`);
- ✗: có trong đồ thị suy diễn nhưng bị loại khỏi kết quả.

### Cạnh `CONTAINS`: node nằm trong Điều nào

Câu Cypher mới vẽ thêm đường cấu trúc từ Điều chứa node tới chính node đó (12 cạnh, lấy nguyên từ KG):

| Đường `CONTAINS` | Node trung gian được kéo vào |
|---|---|
| Điều 98 → Khoản 1 → **Điểm a** | Điều 98 Khoản 1 |
| Điều 98 → **Khoản 2**, Điều 98 → **Khoản 3**, Điều 98 → **Khoản 4** | không có |
| Điều 57 → Khoản 1 → **Điểm a**; Điều 57 → Khoản 2 → **Điểm b** | Điều 57 Khoản 1, Khoản 2 |
| Điều 55 → Khoản 1 → **Điểm a** | Điều 55 Khoản 1 |
| Điều 56 → **Khoản 1** | không có |

Nhờ các cạnh này, trên hình thấy ngay **Điều 98 bao trọn Khoản 1 (Điểm a), Khoản 2, Khoản 3**, tức cả ba seed khớp đáp án đều nằm trong node `EXPECTED`.

---

## 4. Từ đồ thị tới kết quả cuối cùng

Đồ thị suy diễn mới là **ứng viên**. Kết quả cuối được chọn qua hai bước.

**a) Xếp hạng.** Thứ tự là: 5 seed theo cosine → các node suy diễn theo điểm đường chính, giảm dần (hop 1 trước hop 2) → các node còn lại của danh sách vector.

**b) Cắt theo ngân sách context:** tối đa **10 node** và **12.000 ký tự**. Lần này giới hạn 10 node chạm trước (10 node đầu dài 9.497 ký tự). Ba node hop 2 có điểm thấp nhất bị loại: Điều 104, Điều 56 K1, Điều 98 K4.

### Kết quả cuối cùng: 10 cạnh `RETURNED`

| Hạng | Node | Hop | Điểm | `matches_expected` |
|---:|---|---:|---:|:-:|
| 1 | NĐ 145 › Điều 57 › K1 › Điểm a | 0 | 0.905 | |
| 2 | **BLLĐ › Điều 98 › Khoản 3** | 0 | 0.895 | ✓ |
| 3 | BLLĐ › Điều 98 › Khoản 2 | 0 | 0.893 | ✓ |
| 4 | BLLĐ › Điều 98 › K1 › Điểm a | 0 | 0.889 | ✓ |
| 5 | NĐ 145 › Điều 57 › K2 › Điểm b | 0 | 0.889 | |
| 6 | NĐ 145 › Điều 57 | 1 | 0.815 | |
| 7 | NĐ 145 › Điều 55 › K1 › Điểm a | 1 | 0.815 | |
| 8 | BLLĐ › Điều 98 | 1 | 0.805 | ✓ |
| 9 | NĐ 145 › Điều 56 | 1 | 0.804 | |
| 10 | NĐ 145 › Điều 55 | 2 | 0.733 | |

`expected_rank = 2`. Đây là **toàn bộ đầu ra của hệ thống truy hồi**: 10 điều khoản làm căn cứ. Hệ thống **chưa sinh câu trả lời bằng chữ**, vì lớp sinh câu trả lời chưa được triển khai. Kết quả này **giống hệt** bản trước khi sửa, vì việc ghi đường phụ không làm thay đổi điểm hay thứ tự.

Về nội dung, các node trả về đủ căn cứ để trả lời câu hỏi:
- **BLLĐ Điều 98 K1 điểm a:** làm thêm giờ ngày thường ít nhất **150%**.
- **BLLĐ Điều 98 K2:** làm việc ban đêm được trả thêm ít nhất **30%**.
- **BLLĐ Điều 98 K3:** làm thêm giờ vào ban đêm, ngoài hai khoản trên, còn được trả thêm **20%** tiền lương của công việc làm vào ban ngày.
- **NĐ 145 Điều 55, 56, 57:** hướng dẫn cách tính tiền lương giờ thực trả và công thức tính cho từng trường hợp. Điều 57 dẫn chiếu thẳng về khoản 3 Điều 98, đó là đường phụ K3 → Điều 57 ở trên.

Tóm lại: làm thêm giờ vào ban đêm được trả mức làm thêm giờ (Khoản 1), cộng phần làm việc ban đêm (Khoản 2), cộng thêm 20% tiền lương của công việc làm vào ban ngày (Khoản 3). Công thức cụ thể nằm ở NĐ 145 Điều 57. Hệ thống chỉ chỉ ra các căn cứ này; đây không phải tư vấn pháp lý.

---

## 5. Đáp án mong đợi và đường hỗ trợ

- `--expect "Điều 98 BLLĐ 2019"` tạo **một cạnh `EXPECTED`** tới node Điều 98. Nó **không thay đổi** seed, cách mở rộng, cách xếp hạng hay ngân sách. Bỏ `--expect` thì 10 node `RETURNED` vẫn y hệt.
- **Bốn node** trong kết quả khớp đáp án (`matches_expected = true`): Khoản 3 (hạng 2), Khoản 2 (hạng 3), Khoản 1 Điểm a (hạng 4) và chính Điều 98 (hạng 8). Ba Khoản/Điểm được tìm thấy **trực tiếp bằng vector** (seed); Điều 98 được tìm thấy **nhờ suy diễn** (hop 1).
- **Đường hỗ trợ** gồm mọi cạnh `INFERRED` trên các đường ngắn nhất tới node khớp đáp án. Lần này có **3 cạnh**, cùng đi lên Điều 98:
  - Khoản 3 → Điều 98 (đường chính);
  - Khoản 2 → Điều 98 (đường phụ);
  - Khoản 1 Điểm a → Điều 98 (đường phụ).

  Tức là cả ba seed khớp đáp án đều hội tụ về node `EXPECTED`. Ảnh cũ chỉ cho thấy cạnh đầu tiên.

Khi người dùng hỏi thật thì không có `--expect`. Đường hỗ trợ khi đó phải lấy từ các điều mà câu trả lời trích dẫn. Phần này sẽ có khi bổ sung lớp trả lời (dự kiến dùng Gemini, trả về câu trả lời kèm danh sách node được trích dẫn).

---

## 6. Nhận xét

1. **Suy diễn có ích ở hop 1.** Node Điều 98 (đi lên từ cả ba seed của Điều 98) và NĐ 145 Điều 56/57 (theo dẫn chiếu, trong đó Điều 57 dẫn chiếu về khoản 3 Điều 98) đưa vào context toàn văn Điều luật cùng nghị định hướng dẫn. Nếu chỉ tìm bằng vector thì chỉ có các Khoản/Điểm rời rạc.
2. **Đường phụ cho thấy mức độ "đồng thuận".** Điều 98 được ba seed cùng dẫn tới; Điều 57 được ba seed dẫn tới (Đ57 K1 a, Đ57 K2 b, Đ98 K3). Hiện chưa dùng con số này để chấm điểm. Có thể thử cộng điểm cho node có nhiều đường đến, rồi đo trên bộ dev.
3. **Hop 2 bắt đầu lệch chủ đề.** Điều 104 "Thưởng" xuất hiện chỉ vì định nghĩa tiền lương giờ có nhắc tới tiền thưởng để loại trừ. Node này đã bị loại nhờ ngân sách.
4. **Thứ tự xếp hạng có một điểm yếu.** Các node vector hạng 6–12 (Điều 98 K1 điểm b, c, Điều 98 K1, cosine khoảng 0.887) bị xếp **sau** NĐ 145 Điều 55 ở hop 2 (điểm 0.733, dài 3.473 ký tự), vì node suy diễn luôn đứng trước phần còn lại của danh sách vector. Ở câu này không mất thông tin, vì node Điều 98 đã chứa toàn văn cả Điều. Đây là đánh đổi cần đo bằng bảng so sánh k = 0/1/2/3 trên bộ dev.
5. **Khử trùng cạnh hoạt động đúng.** Các cạnh dẫn chiếu về Điều 56 và Điều 57 là kết quả gộp những cạnh giống hệt nhau từ các Khoản/Điểm con. Nếu không gộp, các node cùng nội dung dẫn sẽ chiếm nhiều suất trong context.

---

## 7. Truy vấn để tự kiểm tra trên Neo4j

Thay `<trace_id>` bằng mã in ra sau khi chạy `ask … --neo4j` (hoặc lấy bằng `python -m legal_kg.cli traces --snapshot <source_hash>`).

```cypher
// Vẽ toàn bộ: trace, các bước suy diễn và cạnh CONTAINS
MATCH p = (t:ReasoningTrace {id: "<trace_id>"})-[:SEED|RETURNED|EXPECTED]->(:KGNode)
WITH collect(p) AS links
OPTIONAL MATCH q = (:KGNode)-[:INFERRED {trace_id: "<trace_id>"}]->(:KGNode)
WITH links, collect(q) AS steps
WITH links, steps, [x IN links | last(nodes(x))] + reduce(acc = [], s IN steps | acc + nodes(s)) AS members
UNWIND members AS m
OPTIONAL MATCH c = (:Article)-[:CONTAINS*1..3]->(m)
RETURN links, steps, collect(DISTINCT c) AS structure
```

```cypher
// Bảng các bước suy diễn: đường chính trước, đường phụ sau
MATCH (a:KGNode)-[r:INFERRED {trace_id: "<trace_id>"}]->(b:KGNode)
RETURN r.hop AS hop, r.first AS duong_chinh, r.seed AS seed, r.rel AS rel, r.direction AS chieu,
       r.supporting AS ho_tro, a.title AS tu, b.title AS den
ORDER BY hop, duong_chinh DESC, seed
```

```cypher
// Kết quả cuối theo hạng, kèm node nào khớp đáp án
MATCH (t:ReasoningTrace {id: "<trace_id>"})-[r:RETURNED]->(n:KGNode)
RETURN r.rank AS hang, r.hop AS hop, r.matches_expected AS khop_dap_an, round(r.score, 3) AS diem,
       labels(n) AS loai, n.title AS tieu_de
ORDER BY hang
```

```cypher
// Chỉ xem đường hỗ trợ tới đáp án
MATCH p = (:KGNode)-[r:INFERRED {trace_id: "<trace_id>", supporting: true}]->(:KGNode)
RETURN p
```

Điểm số trong tài liệu này lấy từ một lần chạy cùng câu lệnh, mã hóa câu hỏi trên CPU. Số trên máy khác có thể lệch ở chữ số thập phân thứ ba, nhưng cấu trúc đồ thị và thứ tự kết quả vẫn như vậy.
