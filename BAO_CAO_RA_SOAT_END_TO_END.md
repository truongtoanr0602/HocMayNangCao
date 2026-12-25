# Rà soát end-to-end dự án trợ lý pháp luật lao động

## Rà soát lại và phương án tinh gọn · 17/12/2026

[Từng bước](#quy-trinh) · [Lỗi cần kiểm thử](#hoi-quy) · [So sánh các nhánh](#so-sanh) · [Danh sách 60 tệp](#tinh-gon) · [Thứ tự xử lý](#thu-tu)

Nhánh `feat/node-embedding-eval`, commit `ece3b82`. Phần này cập nhật kết quả ngày 09/12 ở dưới. Các mã RR chỉ các ca lỗi chi tiết trong hồ sơ lần trước. Chỉ kiểm tra quy trình kỹ thuật trên 8 DOCX của dự án. Chưa đánh giá hiệu lực pháp luật hay chất lượng tư vấn.

**Đề xuất giữ một luồng tra cứu mặc định dùng `vn-embedding`, văn bản nút v1 và P1.** Đồ thị vẫn cần để xác định cấu trúc Điều, Khoản, Điểm và nguồn. P1 xếp hạng các nút theo độ tương đồng cosine với câu hỏi. Mở rộng theo cạnh, suy diễn, ghi lại đường đi và Neo4j là lựa chọn khi cần giải thích hoặc làm thí nghiệm. Điểm dừng hiện tại là danh sách điều khoản kèm tín hiệu từ chối. Dự án chưa tạo và kiểm chứng câu trả lời hoàn chỉnh.

**Ưu tiên sửa địa chỉ bị gộp, viện dẫn sai và trường hợp hệ thống chấp nhận câu hỏi dù thiếu bằng chứng.** Sau đó mới đánh giá lại các biến thể. Bản sao thử nghiệm đã loại 60 tệp, giảm **79,00 MiB trong tổng số 164,77 MiB** do Git theo dõi. Kết quả truy vấn mẫu giữ nguyên và lệnh chấm dev mặc định chạy lại được. Chỉ bổ sung báo cáo này trong dự án gốc.

<a id="quy-trinh"></a>

### Luồng nên giữ

| Khi nào | Các bước cần chạy | Phần có thể tách riêng |
|---|---|---|
| Nguồn hoặc quy tắc thay đổi | 8 DOCX → parse và chia đoạn → kiểm tra cấu trúc, nguồn → KG và viện dẫn → văn bản nút v1 → tạo hoặc xác nhận bộ vector tương ứng | Xuất từng văn bản, v2, Turtle, R6 và nạp Neo4j theo nhu cầu |
| Mỗi câu hỏi | Kiểm tra bộ dữ liệu lúc khởi động → mã hóa câu hỏi → tìm nút P1 → kiểm tra ngưỡng và xem đã đủ bằng chứng chưa → hiển thị địa chỉ, trích đoạn, nguồn | HTML, Cypher và trace khi cần minh họa. Bước kiểm tra đủ bằng chứng ngoài ngưỡng là đề xuất mới |
| Đổi nhãn, mô hình hoặc phương pháp | Duyệt nhãn → chấm dev → so sánh cùng ngân sách → chốt cấu hình → chấm tập giữ riêng theo giao thức | Colab hỗ trợ tính toán. Không chạy lại pooling, bốn mô hình và test cho mỗi lần demo |

### Rà soát theo bước

| Bước | Bằng chứng và đánh giá | Việc nên làm |
|---|---|---|
| 1. Nguồn và tiền xử lý | [Manifest](legal_preprocessing/manifest.py#L6) đọc đúng 8 DOCX. 10 kiểm tra QA đều đạt. Thử gây lỗi ở tài liệu thứ hai cho thấy tệp con tài liệu thứ nhất đã đổi trong khi JSONL chung và QA vẫn cũ (RR-03). | Ghi một lần chạy vào thư mục riêng và chỉ chuyển sang dùng sau khi QA đạt. Giữ `intermediate/*.blocks.json` vì bước tạo văn bản nút đọc lại các khối sạch. |
| 2. Parse, chia đoạn và đối chiếu | **12 đường dẫn Điểm có nhiều nội dung khác nhau bị gộp**. QA theo đoạn đã parse chưa phát hiện. Còn lỗi tiêu đề nhiều dòng ở `doc-01` và `doc-05` (RR-02). | Sửa phạm vi đoạn trích và nhận dạng Khoản. Kiểm tra từng marker nguồn, địa chỉ trùng và độ phủ nội dung trước khi sinh vector. Xem ca cụ thể bên dưới. |
| 3. Đồ thị và viện dẫn | Dựng lại 3.689 chunk, 8.432 nút, 10.816 cạnh. JSONL và đồ thị trùng từng byte. Hai ví dụ RR-01 vẫn tái hiện. 208 cảnh báo có 105 nội dung khác nhau sau khi bỏ mã chunk. `doc-02` và `doc-06` mỗi văn bản 56 cảnh báo. | Sửa nối sai văn bản trước. Duyệt theo nhóm, tách thiếu văn bản ngoài corpus khỏi lỗi tách danh sách và sai địa chỉ. Kiểm cả cạnh đã nối vì cảnh báo chỉ phản ánh một phần lỗi. |
| 4. Địa chỉ và bảng | [Router](legal_kg/router.py#L44) nhận yêu cầu BLLĐ 2012 thành bản 2019, Khoản 999 Điều 113 thành cả Điều 113. 13 đoạn bảng có mã Khoản nhưng thiếu cấp Khoản trong đường dẫn. Cả 6 câu gắn cờ bảng/phụ lục đều dùng **bảng** và đều ở test (RR-04, RR-11). | Chặn sai năm và sai cấp, áp dụng cùng quy tắc cho `--expect`. Giữ bảng gắn với đơn vị nguồn. Bổ sung ca dev cho bảng và phụ lục thật trước khi tuyên bố độ phủ. |
| 5. Văn bản nút và vector | V1 và v2 đều có 4.534 nút. V1 khớp nội dung sau chuẩn hóa xuống dòng. V2 rút ngắn Điều, làm mất câu trích trong 130/324 cặp nhóm–nút được chấp nhận ở dev và 125/323 ở test nếu dùng chính `body_text` v2 để hiển thị. | Tách văn bản dùng để tìm kiếm và toàn văn dùng để dẫn chứng. Đọc lại [toàn văn v1](legal_kg/embedding_text.py#L127) theo ID khi cần trích. Giữ v2 cho thí nghiệm. So manifest, revision, thứ tự ID và hash nội dung trước khi dùng vector (RR-10). |
| 6. Xếp hạng và hiển thị | [P1](legal_kg/ask.py#L84) ghi đè kết quả cắt ngân sách bằng `dense[:max_nodes]`. Thử `--max-chars 50` vẫn lấy 5 nút với 2.337 ký tự nội dung. Top 5 vượt 12.000 ký tự ở 12/99 câu dev và 6/98 câu test. | Dùng chung hàm xếp hạng cho CLI và benchmark. Nêu rõ P1 thuần và P1 có ngân sách. Kiểm tra `k`, độ dài câu và giữ riêng cosine đầu tiên để xét từ chối. |
| 7. K-hop, ontology và trace | Tái hiện đường hiển thị `R6 → R4` dù R6 phải dừng. Một dòng `correct` vẫn bật R6 trong thử nghiệm. Mẫu thật có 50/50 dòng được đánh dấu đúng cho 171 cạnh. `supporting_edges` trong [ask](legal_kg/ask.py#L161) phụ thuộc `--expect` (RR-05, RR-06). | Chỉ bật suy diễn khi cần. Lưu đúng đường tạo điểm, tách đường trúng nhãn khỏi đường tới kết quả. Ràng buộc mẫu với tập cạnh và phiên bản. Không dùng đường trúng nhãn để chứng minh câu trả lời. |
| 8. Xây câu hỏi và pooling | Dựng lại 197 câu, 99 dev và 98 test, khớp hash. 4.359 cặp duyệt duy nhất, không chờ, thêm 123 node được chấp nhận. [Bản Markdown](evaluation/pooling_review.md) vẫn có 3.558 dòng chờ. Họ Điều chung giữa hai tập là 0 theo nhãn chính và 9 theo toàn bộ nhãn cuối. Import dòng chờ cũ xóa được quyết định đã duyệt trong ca thử (RR-09, RR-13). | Lấy JSONL đã duyệt làm gốc. Sinh lại bản đọc khi cần. Khóa ID câu khi duyệt hàng loạt, kiểm phiên bản và thời điểm khi nhập. Báo cả hai mức giao nhau, tránh mô tả tập sau pooling là tách tuyệt đối theo Điều. |
| 9. Colab, chốt và chấm | Hai mô hình E5 lệch cấu hình giữa dev và test. Lệnh chấm tự dò lỗi vì MiniLM cũ. Bộ chấm vẫn nhận bản sao `predictions.json` test thiếu metadata và dùng ngưỡng rỗng (RR-07, RR-12, RR-14). | Dùng cùng cấu hình cho encode và pool, chỉ cho pool đọc cache. So mã bộ vector ở dev, test và lúc đóng gói. Từ chối chấm run thiếu thông tin, thiếu ngưỡng hoặc sai cấu hình. |
| 10. Neo4j và bàn giao | [Kiểm ANN](legal_kg/cli.py#L93) với hai ID và một vector mô phỏng vẫn báo khớp 100% trên một câu. [Nạp vector](legal_kg/repository.py#L218) dùng cùng thuộc tính theo model cho v1/v2. README gốc còn ghi chưa có embedding (RR-08, RR-15). | Giữ Neo4j tùy chọn. Kiểm đủ ID và số vector trước khi so ANN. Không nạp hai bản nội dung vào cùng thuộc tính. Dùng README gốc cho cách chạy hiện tại, [quy trình đánh giá](evaluation/README.md) cho thí nghiệm và [REPORT](output/kg/embedding_benchmark/REPORT.md) cho kết quả đã chốt. |

<a id="hoi-quy"></a>

### Ba phát hiện cần bổ sung vào các ca hồi quy

**1. Mất nội dung ở cấp Điểm dù QA đạt.** Từ 1.849 chunk Điểm có 1.828 nút Điểm. Kiểm tra 13 đường dẫn có nhiều chunk cho thấy 12 đường dẫn thiếu tổng cộng 20 phần nội dung Điểm trong `body_text` của chính nút đó. Các đoạn vẫn có trong nguồn và JSONL. Không có địa chỉ nào trong 12 địa chỉ này thuộc `acceptable_node_ids` của 197 câu hiện có.

- `doc-01` Điều 219 có 7 đường dẫn và `doc-06` Điều 43 có 3 đường dẫn bị ảnh hưởng. Các Khoản, Điểm trong phần sửa đổi được phân tích chung với phần văn bản bao ngoài. Ví dụ `doc-01/chapter-XVII/article-219/clause-1/point-a` nhận 4 chunk kết thúc tại khối 1317, 1319, 1332 và 1346 nhưng thân nút chỉ dài 72 ký tự. Cần nhận biết phần trích dẫn lồng trong Điều sửa đổi.
- `doc-02` Điều 107 có 2 đường dẫn bị ảnh hưởng. Khối 985 bắt đầu bằng `3.Giải quyết`. Quy tắc yêu cầu khoảng trắng nên KG chỉ có các Khoản 1, 2 và 4. Điểm a/b của Khoản 3 bị gộp dưới Khoản 2. Nên có ca kiểm tra riêng cho số thứ tự sát chữ và các số thập phân.
- Trường hợp còn lại ở `doc-06` Điều 16 Khoản 1 Điểm a là nội dung nối tiếp qua bảng. Phải giữ khả năng nối này. [Parser](legal_preprocessing/parse.py#L194) và [chunker](legal_preprocessing/chunk.py#L94) cùng nhận diện cấp. [Khi gộp tiêu đề](legal_preprocessing/chunk.py#L155), khóa đã gặp trong cùng đơn vị bị bỏ qua. [Embedding](legal_kg/embedding_text.py#L79) lấy tiêu đề làm thân Khoản/Điểm. Nên nhận diện cấp một lần và chỉ nối các đoạn có bằng chứng tiếp diễn.

**2. Cấu hình E5 bị thay khi chạy pooling.** [Notebook encode](evaluation/colab_encode.ipynb#L74) đặt batch 64 cho `e5-small` và 32 cho `e5-base`, nhưng gọi `--pool-only` với mặc định 16. [Cache](legal_kg/embedding_benchmark.py#L222) phụ thuộc batch và được ghi trước khi chương trình tách đầu ra pooling. Với v1, `results.json` dev giữ mã cache bắt đầu bằng `0bfbceed` và `6c79c23d`, còn manifest tại chỗ và kết quả test lần lượt dùng `844312f1` và `285b661e`. Đây là khác biệt về cấu hình. Tính lại cosine bằng các mảng đang có vẫn khớp thứ tự top 10 trên 99/99 câu dev của từng E5 v1. Không đủ căn cứ xác nhận ma trận gốc giống từng byte. `vn-embedding` và `bge-m3` v1 khớp mã cache giữa ba nơi. Nên truyền cùng batch và `--require-cache` khi pooling, kiểm tra checksum của ma trận và giữ thư mục riêng cho mỗi lần chạy.

**3. Trúng mã nút chưa chắc đưa được bằng chứng ra màn hình.** Với `q033`, `vn-embedding` v2 tìm thấy `doc-07/article-4` ở hạng 2. Bộ chấm tính trúng nhóm bảng vì mã nút đúng, nhưng `body_text` v2 không chứa dòng bảng năm 2026 của nhãn. Khi đối chiếu cả nhãn gốc và câu trích bổ sung của từng node, 4 nhóm test không còn bất kỳ node chấp nhận nào chứa câu trích tương ứng trong v2. V1 giữ đủ 647/647 cặp nhóm–nút. Điểm theo ID vẫn có nghĩa khi bước sau đọc lại toàn văn. Nên kiểm riêng việc chuyển đúng đoạn có bằng chứng đến người đọc.

<a id="so-sanh"></a>

### Đóng góp của từng nhánh

Dùng dự đoán dev đã lưu của `vn-embedding` v1, dựng lại các nhánh cùng ngân sách tối đa 10 nút và 12.000 ký tự. Các chỉ số truy hồi tính trên 85 câu dev có đáp án. Chỉ số “đủ nhóm” đòi hỏi mỗi nhóm bằng chứng có ít nhất một nút được chấp nhận trong top k. [Bảng k-hop đã lưu](output/kg/embedding_benchmark/khop_onto_dev.md) dùng `e5-base` nên không lấy số của bảng đó để suy ra hiệu quả cho mô hình chính.

| Biến thể | Recall nhóm @5 | Recall nhóm @10 | Câu nhiều ý đủ nhóm @5 | Câu nhiều ý đủ nhóm @10 |
|---|---:|---:|---:|---:|
| P1 có ngân sách | 0,884 | 0,924 | 11/21 | 15/21 |
| P2 hoặc router + P2 | 0,884 | 0,902 | 11/21 | 14/21 |
| K-hop, k = 2 | 0,884 | 0,906 | 11/21 | 14/21 |
| Ontology có R6 | 0,884 | 0,918 | 11/21 | 14/21 |

- **Không có câu dev nào tăng hoặc giảm Recall nhóm @5 so với P1 có ngân sách** trong bốn nhánh mở rộng trên. [P2](legal_kg/kg_expansion.py#L236) và [k-hop](legal_kg/kg_expansion.py#L124) giữ 5 hạt giống ở đầu trước khi cắt ngân sách. Nếu cả 5 vừa ngân sách, nút mới chỉ bắt đầu từ hạng 6. Muốn đo đóng góp của cạnh, cần xem thêm @10, số nhóm đầy đủ và chi phí. Trên kết quả test đã lưu, P2 tăng @10 từ 0,958 lên 0,970. Nên giữ làm đối chứng.
- **Có thể gọn phần hiển thị mà vẫn giữ địa chỉ con.** 81/99 câu dev P1 có ít nhất một nút con trong top 5 mà toàn bộ thân đã nằm trong nút cha xếp trước. Khi thử bỏ các nút con này rồi lấy bù trong top 20 với cùng ngân sách, số câu nhiều ý đủ nhóm @5 tăng từ 11/21 lên 14/21. Tuy nhiên, Recall nút chính @5 giảm từ 0,661 còn 0,280. Nên gộp đoạn hiển thị và giữ liên kết Khoản/Điểm. Không loại các nút con khỏi KG.
- **Giảm việc lặp trong mã.** Chỉ tạo router khi cần tra địa chỉ, chỉ tạo bộ mở rộng khi chọn nhánh tương ứng. [Khởi tạo truy vấn](legal_kg/ask.py#L285) đang dựng các bộ này cả với P1. [Bộ chạy mở rộng](legal_kg/kg_expansion.py#L274) vẫn tính P2 và router khi dùng `--khop-only`. [R6](legal_kg/ontology_derive.py#L115) tính lại [hash toàn đồ thị](legal_kg/models.py#L81) 226 lần khi suy ra cạnh và 171 lần khi nạp. Thử tính một lần cho mỗi thao tác vẫn cho cùng 171 cạnh.

**Đọc kết quả đến bước từ chối.** Trên 98 câu test đã lưu, 84 câu có đáp án. P1 thuần đạt Recall nhóm @5 bằng 0,935, có 73/84 câu đủ mọi nhóm. Sau ngưỡng đã chốt 0,4695187, **68/84** vừa qua ngưỡng vừa đủ nhóm, 11 câu qua ngưỡng nhưng thiếu nhóm, 5 câu đủ nhóm bị từ chối. Thêm **9/14 câu ngoài phạm vi vẫn qua ngưỡng**. Trong 21 câu nhiều ý chỉ 10 câu đủ nhóm. Đây là phép kiểm tra trên nhãn truy hồi. Chưa có số đo độ đúng của câu trả lời sinh ra. Giữ cách tách 20 câu test đã xem trước đây và 78 câu mới của lần chốt thứ hai, trong đó Recall nhóm @5 tính trên 66 câu mới có đáp án là 0,917.

<a id="tinh-gon"></a>

### Phần có thể bỏ, chuyển kho hoặc gộp

Đã thử trên bản sao từ 387 tệp Git. Các dòng dưới đây cộng lại là 60 tệp, xấp xỉ 48% dung lượng tệp của bản làm việc. Mức giảm không bao gồm lịch sử Git, cache mô hình hay ZIP cục bộ. Chuyển thư mục trong cùng repo chỉ giúp sắp xếp, muốn giảm dung lượng bàn giao cần loại khỏi gói.

| Xử lý đề xuất | Đường dẫn | Số tệp | MiB | Điều kiện |
|---|---|---:|---:|---|
| Bỏ ngay khỏi gói | Tệp gốc tên đúng `source_hash` bắt đầu bằng `1d10ded4` và `output/preprocessed/extraction_results.jsonl` | 2 | 0 | Cả hai đều rỗng. Không áp dụng với `legal_chunks.jsonl`. |
| Chuyển sang lưu trữ | `output/leaf_validation/` | 21 | 31,27 | Snapshot `4444aca8` có 10.832 cạnh và 213 cảnh báo. Giữ mốc cũ nếu cần đối chiếu. 8 tệp khối trung gian trùng byte với bản hiện hành. |
| Chuyển sang lưu trữ | `output/kg/embedding_benchmark/minilm/` | 4 | 1,28 | Chỉ 20 câu dev. Đưa khỏi thư mục dò mặc định, vẫn giữ dữ liệu nếu cần tái lập lần cũ. |
| Sinh khi cần | `output/preprocessed/by_document/` | 8 | 10,69 | Ghép theo thứ tự cho đúng các dòng JSONL chung. Giữ chức năng xuất và [test hiện có](tests/test_pipeline.py#L16). |
| Chuyển sang lưu trữ | `output/kg/node_content_audit/` | 2 | 2,41 | Bản kiểm tra ngày 03/11 còn giá trị đối chiếu. Không có bước tra cứu đọc thư mục này. |
| Tách khỏi gói chạy | `data/tuychon/`, bản `.doc` của tài liệu 07 và `models/tessdata/` | 13 | 24,88 | Giữ nguồn gốc và các PDF ngoài gói. Cần bảo toàn bản `.docx` của tài liệu 07 và 7 DOCX khác. |
| Lưu nghiên cứu cũ | `json_KG/` | 6 | 1,16 | 595 dòng trích xuất ngữ nghĩa cũ, không tham gia dựng KG hiện tại. |
| Gộp lệnh | [summarize_benchmark.py](evaluation/summarize_benchmark.py) | 1 | <0,01 | Chỉ gọi lại `legal_kg.retrieval_eval`. Bỏ sau khi chuyển các lệnh ngoài dự án nếu có. |
| Tái sinh hoặc bỏ khỏi gói | `output/kg/build_report.json` | 1 | 0,04 | Hash `4eccf553` khác `1d10ded4`. Nếu giữ thì sinh cùng lần dựng graph. |
| Sinh theo đợt duyệt | `evaluation/pooling_review.md` và `evaluation/pooling_review_page/index.html` | 2 | 7,25 | Giữ JSONL quyết định, template và `draft.js`. Trang dựng lại chỉ đổi hash nguồn. Lưu riêng bản từng dùng để duyệt nếu cần truy vết. |

**Không dọn theo đuôi tệp.** Giữ 8 DOCX, JSONL chung, các khối sạch, QA, KG, văn bản nút, manifest, tệp câu hỏi, nhãn duyệt, cấu hình chốt và dự đoán làm bằng chứng. Các mảng `.npy` bị Git bỏ qua. Muốn demo trên máy mới cần kèm vector tương ứng hoặc quy trình dựng lại và trọng số đúng revision. [Kiểm thử đối chiếu P2](tests/test_kg_expansion.py#L186) dùng dự đoán `e5-base`. Hai [bundle encode](evaluation/build_encode_bundle.py#L20) và [bundle test](evaluation/build_colab_bundle.py#L19) vẫn tham chiếu v2 nên giữ v2 trong bộ thí nghiệm.

**Dọn ngoài danh sách 60 tệp.** Bốn `colab*.zip` cục bộ chiếm khoảng 219,43 MiB, Git đã bỏ qua. `colab_bundle.zip` còn hai tệp câu hỏi cũ, `colab_results.zip` có 8 tệp `results.json` khác bản sau gắn lại nhãn. Tránh giải nén đè bản hiện tại. Chỉ bỏ bản cục bộ khi đã lưu đủ ma trận và kết quả gốc. Đánh dấu tài liệu kế hoạch cũ là lịch sử, thống nhất một nơi báo cáo kết quả và giữ tài liệu môn học ngoài gói chạy.

<a id="thu-tu"></a>

### Xác nhận và thứ tự thực hiện

1. **Tách MiniLM cũ và sửa hướng dẫn chấm.** Đính chính RR-12 của ngày 09/12 — hàm dò có quét đệ quy nhưng [CLI chỉ nhận thư mục con trực tiếp](legal_kg/retrieval_eval.py#L353). Lỗi đến từ MiniLM cũ. Các lần chạy test nằm sâu hơn đã được lọc ra. Chưa di chuyển tệp vẫn có thể chấm đúng bốn run dev bằng lệnh dưới đây.
2. **Thêm ca hồi quy rồi sửa dữ liệu.** Bắt đầu với Điều 107 của `doc-02`, Điều 219 của `doc-01`, Điều 43 của `doc-06`, tiếp theo là RR-01 đến RR-04. Sau mỗi thay đổi về địa chỉ, so sánh đường dẫn cũ/mới, kiểm nhãn và dựng lại các đầu ra phụ thuộc trong thư mục riêng.
3. **Đồng bộ cache và chấm điểm trước lần thí nghiệm sau.** Khóa cấu hình trước pooling, buộc kiểm thông tin run, làm mới báo cáo mở rộng. 10 pool dense và 10 pool mở rộng đã lưu dùng hash cũ. [Bộ thu pool](evaluation/pool_candidates.py#L94) từ chối nạp trực tiếp với câu hỏi hiện tại. Cần phân biệt đổi nhãn và đổi nội dung câu, giữ lịch sử, không sửa hash thủ công. Không dùng lại test đã xem để chọn ngưỡng.
4. **Chỉ đưa suy diễn vào luồng chính khi đã kiểm đường đi và có lợi ích đo được.** Ưu tiên ca nhiều ý, ngoài phạm vi và bằng chứng bảng. Xác nhận riêng trên Neo4j cô lập nếu cần bàn giao tính năng này.

Lệnh PowerShell đã kiểm tra từ thư mục gốc, ghi báo cáo dev vào thư mục tạm.

```powershell
$b = 'output/kg/embedding_benchmark'
$runs = (Get-Content -Raw -Encoding UTF8 evaluation/frozen_config.json | ConvertFrom-Json).models |
    ForEach-Object { Join-Path $b $_ }
$dest = Join-Path $env:TEMP ([guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $dest | Out-Null
python -m legal_kg.retrieval_eval --runs $runs --output "$dest/dev.md" --json "$dest/dev.json"
```

**Phạm vi kiểm chứng ngày 17/12.** Cả bản gốc và bản sao tinh gọn đều qua 220 kiểm thử Python và một bộ JavaScript. Bản sao chấm dev mặc định được, khớp chỉ số từng run và chênh lệch theo cặp sau khi thống nhất thứ tự. Dựng lại JSONL, KG, văn bản nút v1 và kết quả JSON/HTML của cùng truy vấn Điều 113 cho tệp trùng từng byte giữa hai lần. Truy vấn dùng vector `vn-embedding` đã có và trọng số cache trên máy. Cả P1 cho Điều 113 và ontology cho Điều 98 đều trả đúng địa chỉ mong đợi ở hạng 1 trong hai ca mẫu.

Đã chấm lại dự đoán có sẵn và kiểm tra cosine từ mảng lưu, không mã hóa lại tập test. Chưa chạy ba kiểm thử tích hợp Neo4j vì cổng 7687 và Docker daemon không hoạt động. Kiểm tra notebook và bundle thực hiện cục bộ, chưa chạy GPU Colab hay ghi vào kho duyệt chung.

---

## Hồ sơ rà soát ngày 09/12/2026

Ngày rà soát **09/12/2026** · Nhánh `feat/node-embedding-eval` · Commit `ece3b82`

## Kết luận

Pipeline dựng lại được dữ liệu và đồ thị từ 8 DOCX. Truy vấn thử bằng model thật tìm đúng Điều 98 trong ca kiểm tra, và các pipeline mở rộng chạy được trên kết quả dev đã lưu. Bộ test mặc định đạt **220 test Python** và **1 bộ test JavaScript**. Rà soát phát hiện **9 vấn đề P1, 5 vấn đề P2 và 1 vấn đề P3**. Ưu tiên sửa cạnh viện dẫn và tra cứu sai văn bản, sai đường suy diễn, sau đó khóa tính nhất quán của dữ liệu, nhãn và bản chạy benchmark.

Phạm vi gồm mã nguồn và CLI tiền xử lý, đồ thị và viện dẫn, Neo4j, embedding, router, k-hop, ontology, đánh giá, trang duyệt nhãn, notebook Colab, tài liệu thiết kế và các artifact liên quan. Tiêu chí được đối chiếu với README, thiết kế trong `docs/superpowers`, quy ước trong `CLAUDE.md` và hồ sơ `TON_DONG_VA_HUONG_GIAI_QUYET.md`. Tài liệu PDF/DOC tùy chọn, dữ liệu trích xuất ngữ nghĩa cũ và tệp OCR được kiểm kê theo vai trò trong pipeline. Các nhận xét về văn bản dựa trên nội dung corpus và luồng xử lý của dự án. [Quy ước dự án](CLAUDE.md) · [Thiết kế KG](docs/superpowers/specs/2026-10-12-structural-kg-design.md) · [Quy trình benchmark](evaluation/README.md)

## Kết quả chạy kiểm tra

| Luồng | Kết quả |
| --- | --- |
| Kiểm thử Python và JavaScript | `python -m pytest -q -ra` đạt 220, bỏ qua 3 test Neo4j yêu cầu bật riêng. `node --test tests/js/pooling_draft.test.js` đạt. |
| DOCX → JSONL → KG | Dựng lại trong thư mục tạm, tạo 3.689 chunk, 8.432 node và 10.816 cạnh. JSONL hợp nhất và graph khớp từng byte với bản trong Git. `search` tìm được `BLLĐ 2019` và `inspect` đọc được chunk mẫu. KG ghi 208 cảnh báo viện dẫn. |
| Nội dung embedding và ontology | Cả v1 và v2 tạo 4.534 node Điều/Khoản/Điểm. V1 chỉ lệch cách xuống dòng, v2 khớp từng byte. 171 cạnh R6 và mẫu duyệt 50 dòng tái tạo trùng bản lưu. Turtle tái tạo có hai dòng R6 khác bản trong Git, xem RR-15. |
| Truy vấn và HTML | `ask --pipeline onto` dùng `vn-embedding` đã cache, encode câu hỏi trên CPU và ghi JSON/HTML. Ca hỏi về làm thêm ngày nghỉ hằng tuần tìm kỳ vọng Điều 98 ở hạng 1. Chrome headless dựng được trang truy vấn và trang pooling từ file cục bộ. |
| Bộ câu hỏi, pooling và benchmark | Dựng lại 197 câu, gồm dev 99 và test 98. JSONL và summary khớp nội dung bản lưu. 4.359 dòng pooling đã xử lý, không còn dòng chờ theo summary. Tái tạo P1/P2/router/k-hop/ontology trên dự đoán dev của `e5-base` và chấm bằng danh sách run chỉ định. Chấm lại bốn run dense test đã lưu với file freeze, không encode lại tập test. |
| Bundle Colab | Dựng được bundle encode và bundle test từ artifact cục bộ. Chưa chạy notebook trên GPU Colab trong đợt rà soát này. |
| Neo4j và trang duyệt dùng chung | Đã chạy kiểm thử đơn vị cho loader, truy vấn và trace. Docker daemon và cổng Neo4j mặc định đều chưa chạy. Tải bản Neo4j và Java 21 vào thư mục tạm để chạy 3 test tích hợp gặp timeout, nên kết quả trên máy chủ Neo4j thật còn chờ xác nhận. Trang pooling đã được kiểm cục bộ, bao gồm ca chuyển câu trong lúc ghi nhãn bằng mô phỏng kho. Kho duyệt dùng chung chưa được gọi. [Yêu cầu môi trường Neo4j](https://neo4j.com/docs/operations-manual/current/installation/requirements/) |

Graph được dựng lại có `source_hash` `1d10ded4d2cfbf1b63efa639a7d8e36499eb0f99cf053e8ceefd3b1077b471c1` và `graph_hash` `ca845a6b36a110807cac7881c688270721b74bc20a99410f121b26bdac85ee1f`. Các lượt kiểm tra ghi đầu ra ra thư mục tạm. Báo cáo này là thay đổi duy nhất trong dự án.

## Phát hiện cần xử lý

### P1 · Ảnh hưởng đến bằng chứng, suy diễn hoặc độ tin cậy benchmark

#### RR-01 · Bộ dựng KG tạo cạnh viện dẫn nhầm văn bản và bỏ sót Điểm trong danh sách

**Bằng chứng.** Trong chunk `17cf9428021ebc564a37` thuộc NĐ 145, tên Bộ luật Lao động chỉ xuất hiện ở cuối chuỗi liệt kê. Bộ tách câu cắt tại dấu chấm phẩy và mặc định các mệnh đề đầu thuộc văn bản nguồn. Đồ thị thực tế có cạnh tới Điều 14, 16, 40 và 41 của NĐ 145. Trong chunk `e958a489f6e9d8b839b8`, cụm “điểm b, điểm c khoản 2 Điều 107” tạo cạnh tới Điểm c và bỏ Điểm b dù node đích tồn tại. [references.py – cú pháp viện dẫn](legal_kg/references.py#L23) · [references.py – tách mệnh đề](legal_kg/references.py#L189) · [references.py – văn bản mặc định](legal_kg/references.py#L224)

**Cần sửa.** Giữ phạm vi tên văn bản chung cho cả danh sách, đọc được tiền tố Khoản/Điểm lặp và phát cảnh báo với các cụm còn mơ hồ. Dùng hai chunk thực tế làm ca hồi quy. Rà soát 208 cảnh báo theo nhóm thiếu văn bản, sai phạm vi và sai cú pháp trước khi dựng lại graph.

#### RR-02 · Parser có thể cắt tiêu đề nhiều dòng hoặc nuốt Điều đầu tiên

**Bằng chứng.** Chương II `doc-05` bị cắt tên tại “VÀ TỔ”, phần tiếp theo bị xuất thành preamble `f4b446163a796cf684bd`. Chương V `doc-01` có hiện tượng tương tự với dòng “THỎA ƯỚC LAO ĐỘNG TẬP THỂ”. Trong ca kiểm tra `Chương I` đứng ngay trước `Điều 1. Scope`, parser lấy dòng Điều 1 làm tiêu đề Chương. Kiểm tra phủ nguồn lấy đơn vị đã parse làm mốc nên có thể bỏ qua việc mất một nút cấu trúc. [parse.py](legal_preprocessing/parse.py#L153) · [qa.py](legal_preprocessing/qa.py#L60)

**Cần sửa.** Ưu tiên nhận diện marker cấu trúc mới trước khi tiêu thụ dòng chờ tiêu đề, gộp dòng nối có căn cứ từ DOCX và bổ sung kiểm tra số thứ tự Điều theo nguồn. Đối chiếu thay đổi về đường dẫn và phần ngữ cảnh embedding sau khi dựng lại.

#### RR-03 · Chạy lại tiền xử lý gặp lỗi có thể trộn đầu ra của hai lần chạy

**Bằng chứng.** Tái hiện trong thư mục tạm bằng cách sửa nguồn doc-01 rồi cho extractor lỗi ở doc-02. Hai file con của doc-01 đã đổi trong khi `legal_chunks.jsonl` hợp nhất và `qa_report.json` vẫn thuộc lần chạy trước. Bước dựng embedding đọc đồng thời cả chunk hợp nhất và block trung gian. [pipeline.py](legal_preprocessing/pipeline.py#L32) · [embedding_text.py](legal_kg/embedding_text.py#L168)

**Cần sửa.** Ghi và kiểm tra toàn bộ lần chạy trong thư mục staging riêng. Chỉ công bố một bộ đầu ra hoàn chỉnh sau khi QA đạt. Giữ nguyên bộ đã công bố khi một lần chạy thất bại và tránh dùng chung tên tạm giữa các tiến trình.

#### RR-04 · Router trả sai phiên bản văn bản hoặc hạ cấp địa chỉ được yêu cầu

**Bằng chứng.** Trên KG thực, địa chỉ “Điều 1 Luật Bảo hiểm xã hội năm 2014” được route tới Điều 1 của luật 2024. “Điều 113 Bộ luật Lao động 2012” được route tới bản 2019. Truy vấn thử có `--expect 'Khoản 999 Điều 113 Bộ luật Lao động 2019'` báo kỳ vọng hạng 1 khi kết quả thực là Khoản 1 vì router hạ xuống Điều 113 rồi matcher chấp nhận hậu duệ. [router.py – nhận dạng văn bản](legal_kg/router.py#L44) · [router.py – khớp Khoản/Điểm](legal_kg/router.py#L85) · [ask.py](legal_kg/ask.py#L144)

**Cần sửa.** Xác thực năm và số văn bản khi câu đã chỉ rõ, dùng tra cứu nghiêm ngặt cho Khoản/Điểm và `--expect`, báo rõ khi địa chỉ không có trong snapshot. Nếu bổ sung fallback ở mức Điều cho tìm kiếm tự nhiên, lưu rõ mức khớp vào kết quả.

#### RR-05 · Suy diễn ontology có thể bỏ đường hợp lệ hoặc hiển thị đường khác đường tính điểm

**Bằng chứng.** Ca kiểm tra hai seed tới cùng node S cho thấy đường mạnh nhất đi qua R4 làm mất khả năng nối tiếp bằng R4, dù S còn đường tới qua R3 đủ điều kiện. Ở ca khác, S được tính đường tiếp bằng một nhánh R3 hợp lệ nhưng `reasoning_chain` in `R6 → R4` do lần theo nhánh mạnh nhất của S. R6 được định nghĩa là luật kết thúc. Trong các kết quả dev còn có trường hợp node xếp hạng nhờ cosine cao hơn nhưng `ask` gắn nguồn `KG` vì node từng được suy diễn tới. [onto_reasoner.py](legal_kg/onto_reasoner.py#L125) · [reasoning_chain](legal_kg/onto_reasoner.py#L160) · [ask.py – nguồn kết quả](legal_kg/ask.py#L57)

**Cần sửa.** Duy trì trạng thái theo node và quy tắc liên quan đến khả năng đi tiếp. Lưu đường tiền nhiệm đã dùng để tính điểm và tái sử dụng nó khi xuất CLI, HTML và Neo4j. Hiển thị riêng nguồn tính hạng và đường đồ thị tới node.

#### RR-06 · Điều kiện bật R6 có thể chấp nhận mẫu quá nhỏ hoặc mẫu thuộc bản cũ

**Bằng chứng.** `title_match_status` lấy `min(50, số dòng file)`. Một dòng duy nhất được duyệt `correct` vẫn bật R6 với precision 100% trong ca thử. File duyệt không ràng buộc snapshot, graph hash và nội dung mẫu. Khi tái lấy mẫu, quyết định cũ được giữ theo bộ khóa nguồn, đích và cụm từ. Mẫu hiện lưu có đủ 50 dòng được duyệt, nên lỗi nằm ở điều kiện công nhận lần duyệt về sau. [ontology_derive.py](legal_kg/ontology_derive.py#L132)

**Cần sửa.** Xác thực 50 mẫu khác nhau nếu tập cạnh đủ lớn, gắn mẫu và quyết định với hash tập cạnh cùng phiên bản luật, yêu cầu duyệt lại khi bằng chứng thay đổi. Giữ `--allow-unreviewed` cho luồng thử nghiệm có ghi trạng thái.

#### RR-07 · Bộ chấm test xác thực câu hỏi nhưng chưa xác thực cấu hình run

**Bằng chứng.** Một ca test tối giản có hash câu hỏi hợp lệ vẫn chấm thành công với predictions của run không nằm trong danh sách model chốt và thiếu `run.json`/`results.json`. Bộ chấm nhận metadata thiếu và tra ngưỡng theo tên run. Khi không có tên tương ứng, phần từ chối có thể chạy với ngưỡng `None`. [retrieval_eval.py – nạp và kiểm run](legal_kg/retrieval_eval.py#L158) · [retrieval_eval.py – ngưỡng](legal_kg/retrieval_eval.py#L202) · [retrieval_eval.py – freeze](legal_kg/retrieval_eval.py#L343)

**Cần sửa.** Đưa manifest phiên bản graph/corpus, model/revision, pipeline, cấu hình/ngưỡng và danh sách ablation được phép vào hợp đồng chấm test. Báo lỗi khi thiếu metadata cần thiết hoặc sai cấu hình đã chốt. Giữ metadata cho run lịch sử để báo cáo cũ còn đọc được đúng ngữ cảnh.

#### RR-08 · Nạp vector và kiểm ANN có thể báo thành công với artifact không đồng bộ

**Bằng chứng.** Thử với hai ID câu hỏi và hai dự đoán nhưng chỉ một query vector, `check_ann` vẫn trả `questions=1` và overlap 100% với Neo4j mô phỏng vì dùng `zip`. `_run_vectors` cũng chấp nhận `results.json` và manifest khác snapshot nếu shape node vector đúng. Cùng model key trên một snapshot dùng chung thuộc tính vector cho text v1/v2, nên lần nạp sau có thể ghi đè hoặc để lại một phần vector bản trước. [cli.py](legal_kg/cli.py#L75) · [repository.py](legal_kg/repository.py#L218)

**Cần sửa.** Kiểm tra tập ID, số lượng, thứ tự, chiều vector và phiên bản artifact tại lúc nạp lẫn lúc chấm ANN. Ràng buộc namespace lưu vector với model/revision và hash corpus embedding. Chỉ dùng báo cáo ANN khi tất cả câu của run đã được đối chiếu.

#### RR-09 · Luồng pooling có thể gán nhãn nhầm câu hoặc ghi đè quyết định đã duyệt

**Bằng chứng.** Khi bấm xác nhận hàng loạt ở câu A, `bulkConfirm` lấy danh sách node của A rồi `await` từng lần ghi. Nếu chuyển sang câu B trong lúc chờ, `write` đọc lại `current` và có thể lưu node tiếp theo của A dưới mã câu B. Ca JavaScript mô phỏng cho kết quả `qA~node1` rồi `qB~node2`. Thử import một dòng pending cũ cũng làm quyết định `relevant` đang có bị xóa. Importer bỏ qua `generated_from`, còn bước pooling tái dùng nhãn theo cặp mã câu và node ngay cả khi nội dung câu thay đổi. [template.html](evaluation/pooling_review_page/template.html#L386) · [bulkConfirm](evaluation/pooling_review_page/template.html#L433) · [import_pooling_decisions.py](evaluation/import_pooling_decisions.py#L31) · [pool_candidates.py](evaluation/pool_candidates.py#L39)

**Cần sửa.** Chốt ID câu khi bắt đầu thao tác. Gắn quyết định với fingerprint của câu, rubric, node và bản bằng chứng. So phiên bản và thời điểm quyết định khi import, ghi thao tác bỏ quyết định riêng với trạng thái chưa duyệt, và công bố file nhãn mới sau khi mọi kiểm tra đạt.

### P2 · Ảnh hưởng khả năng tái lập hoặc chất lượng truy hồi

#### RR-10 · Truy vấn thực tế chưa dùng chung hợp đồng embedding và tín hiệu từ chối với benchmark

`ask` chạy được khi dùng vector text v2, corpus hiển thị v1 và ngưỡng đã chốt cho v1 vì chỉ so snapshot/graph. Luồng tương tác dùng cosine dense đầu tiên, trong khi bộ chấm run có ngân sách lấy điểm của node đầu tiên còn giữ lại. Ví dụ `q113` dev của `e5-small` có hai điểm khác nhau khi node dense đầu bị loại vì độ dài. Với `e5-small`, hai câu hơn 1.100 token có cùng phần đầu nhưng khác câu hỏi cuối cũng cho cùng điểm và hạng do model cắt ở giới hạn 512 token. Ca `max_nodes=0` còn cho thấy `apply_budget` vẫn giữ node. Cần dùng chung kiểm tra manifest, độ dài token và tham số ngân sách, lưu riêng cosine dense top-1 và ghim ngưỡng theo đúng cấu hình. [ask.py – encoder](legal_kg/ask.py#L102) · [ask.py – ngưỡng](legal_kg/ask.py#L157) · [embedding_benchmark.py – giới hạn token](legal_kg/embedding_benchmark.py#L304) · [retrieval_eval.py](legal_kg/retrieval_eval.py#L158) · [apply_budget](legal_kg/kg_expansion.py#L219)

#### RR-11 · Bằng chứng chỉ có ở bảng và phụ lục chưa có đường truy hồi đầy đủ

Graph có 69 node `Table` và 13 `Appendix`, còn v1/v2 đều chỉ có vector Điều/Khoản/Điểm. Có 13 chunk bảng mang `clause_ids` nhưng đường dẫn KG gắn bảng dưới Điều, trong đó có bảng liên quan Khoản 1 Điều 3 của `doc-04` và Khoản 2 Điều 4 của `doc-07`. Bộ câu hỏi có 6 câu gắn cờ bảng/phụ lục, đều ở test. Cần bảo toàn liên kết bảng theo đơn vị nguồn, bổ sung cách truy hồi bảng theo địa chỉ hoặc nội dung và có slice dev riêng để kiểm tra. [parse.py](legal_preprocessing/parse.py#L97) · [embedding_text.py](legal_kg/embedding_text.py#L37) · [build_questions.py](evaluation/build_questions.py#L730) · [summary.json](evaluation/summary.json)

#### RR-12 · Lệnh chấm dev mặc định lỗi trong checkout hiện tại

Chạy `python -m legal_kg.retrieval_eval` với đường dẫn đầu ra tạm dừng ở `Run minilm does not cover exactly the question set`. Tự dò đệ quy gom cả run lịch sử 20 câu và thư mục test. Chấm dev thành công khi chỉ định danh sách run đúng tập. Cần có danh sách run mặc định theo split và hash, thông báo những run bị loại và tiếp tục kiểm tra nghiêm ngặt với đường dẫn người dùng chỉ định. [retrieval_eval.py](legal_kg/retrieval_eval.py#L171) · [README đánh giá](evaluation/README.md)

#### RR-13 · Báo cáo tách dev/test chỉ kiểm Điều của nhãn gốc trước pooling

Tập Điều của nhãn chính tách rời, còn sau pooling có **9 họ Điều** chung khi xét toàn bộ `acceptable_node_ids`. Chẳng hạn `doc-02/.../article-55/clause-1/point-b` có thể được chấm đúng cho cả `q034` dev và `q126` test. `summary.json` vẫn ghi overlap bằng 0. Cần đo cả nhãn chính và nhãn chấp nhận cuối, mô tả rõ việc đánh giá câu hỏi mới trên cùng corpus, và áp dụng điều kiện chia tập theo họ Điều sau pooling nếu đó là tiêu chí của thí nghiệm. [build_questions.py](evaluation/build_questions.py#L730) · [build_questions.py – summary](evaluation/build_questions.py#L778) · [README đánh giá](evaluation/README.md#L14)

#### RR-14 · Notebook test có thể dừng trước khi cài dependency trên runtime mới

Cell Colab gọi `importlib.metadata.version` cho từng package trước nhánh cài đặt. Runtime thiếu một package sẽ nhận `PackageNotFoundError` ngay ở bước kiểm tra. Đọc luồng notebook đã xác nhận điểm dừng, còn bundle test được dựng thành công trên máy hiện tại. Cần xử lý trường hợp package chưa có, lấy danh sách phiên bản cần thiết từ môi trường encode được ghi nhận và chạy thử notebook trên runtime sạch. [colab_test.ipynb](evaluation/colab_test.ipynb#L64)

### P3 · Tài liệu và artifact bàn giao

#### RR-15 · Một số tài liệu và artifact phản ánh mốc cũ

README gốc còn ghi embedding chưa triển khai. README đánh giá có đoạn dùng 20 dev / 20 test và 40 câu, trong khi bộ hiện hành là 99 / 98 và 197 câu. Lệnh `build_questions.py --enforce-composition` theo hướng dẫn báo lỗi vì tiêu chí 70/15/20/15 thuộc đợt xây bộ câu hỏi trước. Lệnh E2 truyền wildcard cho Python, PowerShell chuyển nguyên chuỗi thay vì danh sách tệp. `build_report.json` dùng UTF-16LE và ghi source hash `4eccf553…`, khác đồ thị hiện tại. Turtle trong Git thiếu cập nhật mô tả và mẫu kết luận R6. Cần cập nhật lệnh và tài liệu hiện hành, ghi rõ mốc cho báo cáo lịch sử và tái sinh artifact từ đúng snapshot. Tệp 0 byte ở thư mục gốc có tên trùng `source_hash` cũng cần kiểm tra trước khi dọn bàn giao. [README](README.md#L3) · [README đánh giá](evaluation/README.md) · [build_report.json](output/kg/build_report.json) · [legal_kg.ttl](output/kg/ontology/legal_kg.ttl#L89)

## Đối chiếu với danh sách tồn đọng

- **TD-01, TD-02 và tình trạng lệch hash ở TD-03 đã được giải quyết với bản hiện tại.** Nhãn v2 đủ 197 câu, `pooling_pending=0`, summary và freeze khớp hash dev/test. Hồ sơ benchmark đã ghi lần mở rộng bộ test và tách 20 câu từng được xem khỏi 78 câu mới. Các bảo đảm khi thay đổi hoặc công bố lại benchmark vẫn cần xử lý theo RR-07, RR-09, RR-12 và RR-13. [Summary](evaluation/summary.json) · [Freeze](evaluation/frozen_config.json) · [Lịch sử benchmark](output/kg/embedding_benchmark/REPORT.md)
- **TD-05, TD-09, TD-10 và TD-16 còn liên quan trực tiếp đến bản hiện tại.** RR-01, RR-06, RR-11 và RR-15 có các điểm kiểm chứng cụ thể. Nhận xét mã ontology/trace chưa được Git theo dõi ở TD-17 đã lỗi thời ở commit `ece3b82`. Vector cache và phụ thuộc môi trường Colab vẫn ảnh hưởng khả năng tái lập trên máy mới. [Danh sách tồn đọng](TON_DONG_VA_HUONG_GIAI_QUYET.md) · [Quy trình Colab](evaluation/README.md#L50)
- **Phạm vi sản phẩm hiện tại là truy xuất điều khoản và giải thích đường đồ thị.** Lớp sinh câu trả lời kèm xác thực citation, hiệu lực pháp luật theo thời điểm, hội thoại và API là các hạng mục sản phẩm còn thiếu nếu mục tiêu bàn giao là trợ lý tư vấn hoàn chỉnh. BM25 và embedding chunk nằm ngoài phạm vi thí nghiệm đã thống nhất. [Lộ trình](docs/superpowers/plans/2026-10-12-structural-kg-rag-roadmap.md) · [Quy ước phạm vi](CLAUDE.md)

## Thứ tự xử lý

1. Sửa RR-01 đến RR-06 và thêm ca hồi quy cho các đường sai đã tái hiện. Sau đó dựng lại đồng bộ chunk, graph, embedding text, ontology và truy vấn mẫu.
2. Sửa RR-07 đến RR-10, khóa danh tính artifact và quyết định pooling. Xác nhận nạp graph, vector, ANN và trace qua Neo4j cô lập và đối chiếu số lượng cũng như hash.
3. Sửa RR-11 đến RR-15 trước vòng benchmark tiếp theo. Dùng dev để chọn thay đổi, ghi lịch sử freeze và tiếp tục giữ riêng phần test đã mở trong báo cáo.
