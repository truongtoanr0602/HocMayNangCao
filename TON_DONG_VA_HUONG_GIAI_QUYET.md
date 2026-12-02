# Các vấn đề tồn đọng, điểm chưa hợp lý và hướng giải quyết

Ngày rà soát: **30/11/2026**.

Phạm vi: mã nguồn và artifact hiện có trong workspace, bao gồm các thay đổi chưa commit. Tài liệu này là danh sách công việc cần xử lý; việc tạo tài liệu chưa làm thay đổi trạng thái của các vấn đề.

## 1. Cơ sở đánh giá

Những phần đã được kiểm tra trong lần rà soát dự án:

- Bộ kiểm thử Python: **220 passed, 3 skipped**; ba test tích hợp Neo4j được bật riêng. Test JavaScript cho công cụ gợi ý pooling đã đạt.
- Tái tạo dữ liệu từ 8 DOCX: nội dung chunk sau khi tuần tự hóa JSON khớp dữ liệu đã lưu.
- Dựng lại graph từ chunk: khớp `source_hash` và `graph_hash` hiện tại.
- Tái tạo văn bản embedding v1/v2: khớp artifact hiện có.
- Vector của bốn model chính: đúng kích thước, hữu hạn, đã chuẩn hóa và khớp manifest nội dung.

Các con số được đối chiếu lại khi lập tài liệu:

| Hạng mục | Trạng thái hiện tại |
|---|---|
| Corpus | 8 DOCX, 3.689 chunk |
| KG | 8.432 node, 10.816 cạnh, 208 cảnh báo viện dẫn |
| Ứng viên embedding | 4.534 node Điều/Khoản/Điểm |
| Bộ câu hỏi | 197 câu: 99 dev, 98 test |
| Phiên bản nhãn | 40 câu v2, 157 câu v1 |
| Pooling thực tế | 4.359 dòng, 3.558 dòng chưa duyệt |
| Cạnh suy ra theo R6 | 171 cạnh; file duyệt ghi 50/50 mẫu đúng |

Các kiểm tra nhất quán dữ liệu chưa thay thế việc thẩm định tính đúng pháp lý của nhãn, quan hệ và câu trả lời.

## 2. Danh sách ưu tiên

- **P0:** điều kiện phải đáp ứng trước mốc được ghi trong bảng, như chốt benchmark hoặc đưa hệ thống vào sử dụng.
- **P1:** ảnh hưởng trực tiếp đến độ bao phủ, tính đúng đắn hoặc cách diễn giải kết quả; xử lý trong đợt hoàn thiện kế tiếp.
- **P2:** phần phát triển sản phẩm và khả năng bàn giao; lên kế hoạch sau khi các phụ thuộc đã ổn định.

| ID | Ưu tiên | Vấn đề | Mốc cần xử lý |
|---|---|---|---|
| TD-01 | P0 | Nhãn đánh giá chưa hoàn tất pooling | Trước khi chốt benchmark |
| TD-02 | P0 | Summary và trạng thái pooling không đồng bộ | Trước khi chốt benchmark |
| TD-03 | P0 | Cấu hình freeze thuộc bộ câu hỏi cũ | Trước khi đánh giá test phiên bản mới |
| TD-04 | P1 | Run cũ/mới dùng chung thư mục; lệnh đánh giá mặc định lỗi | Trước khi sinh báo cáo mới |
| TD-05 | P1 | Truy hồi chưa bao phủ đầy đủ bảng/phụ lục | Trước khi chốt phạm vi truy hồi |
| TD-06 | P1 | Recall@5 chưa phù hợp để đo đóng góp mở rộng KG | Trước khi kết luận hiệu quả KG |
| TD-07 | P1 | Ngân sách context chưa thống nhất giữa các luồng | Trước khi so sánh pipeline và tích hợp LLM |
| TD-08 | P0 | Chưa quản lý hiệu lực pháp lý theo thời điểm | Trước khi đưa trợ lý tư vấn vào sử dụng |
| TD-09 | P1 | Chưa phân loại và giải quyết 208 cảnh báo viện dẫn | Trước khi mở rộng suy diễn |
| TD-10 | P1 | Cổng duyệt R6 chưa bảo đảm đủ mẫu và đúng phiên bản | Trước khi dựa vào R6 trong kết quả chính thức |
| TD-11 | P1 | Cạnh hỗ trợ đang phụ thuộc đáp án kỳ vọng | Trước khi công bố trace của câu trả lời thực tế |
| TD-12 | P2 | Chưa có lớp sinh câu trả lời và kiểm tra trích dẫn | Trước khi hoàn thành trợ lý hỏi đáp |
| TD-13 | P2 | Chưa có hội thoại, API và giao diện chat hoàn chỉnh | Trước khi demo sản phẩm đầu cuối |
| TD-14 | P1 | Bộ đánh giá còn hạn chế về độ đại diện và thẩm định | Trước khi công bố kết luận chất lượng |
| TD-15 | P1 | Chưa xác nhận tích hợp Neo4j trên môi trường đang chạy | Trước khi bàn giao tích hợp database |
| TD-16 | P1 | Tài liệu và phạm vi kiến trúc mâu thuẫn nhau | Trong đợt cập nhật tài liệu kế tiếp |
| TD-17 | P2 | Trạng thái bàn giao và môi trường chưa được đóng gói đầy đủ | Trước khi chuyển sang máy khác |

## 3. Vấn đề chi tiết và cách xử lý

### TD-01 — Nhãn đánh giá chưa hoàn tất pooling

**Bằng chứng:** [summary.json](evaluation/summary.json), [questions.jsonl](evaluation/questions.jsonl), [pooling_review.jsonl](evaluation/pooling_review.jsonl).

- Hiện có 157/197 câu mang nhãn v1; file pooling còn 3.558/4.359 dòng chưa có quyết định.
- Nhãn thiếu bằng chứng thay thế có thể khiến một node đúng bị chấm là sai. Kết quả model/pipeline hiện tại vì vậy chỉ nên coi là tạm thời.
- **Hướng xử lý:** duyệt các dòng còn lại; xác nhận nhóm bằng chứng và câu trích nguyên văn cho node liên quan; xử lý câu bị phát hiện sai hoặc thiếu căn cứ; sau đó tái sinh bộ câu hỏi.
- **Tiêu chí hoàn thành:** mọi câu dự kiến đưa vào benchmark chính thức đã qua quy trình duyệt; không còn dòng chờ trong phạm vi đó; nhãn đủ điều kiện v2; có người duyệt và dấu vết quyết định.

### TD-02 — Summary chưa phản ánh file pooling hiện tại

**Bằng chứng:** [summary.json](evaluation/summary.json) ghi `pooling_rows = 801`, `pooling_pending = 0`, trong khi file review thực tế có 4.359 dòng và 3.558 dòng chưa duyệt. Hash câu hỏi hiện vẫn khớp summary, nên chỉ kiểm tra hash câu hỏi chưa phát hiện được lệch trạng thái này.

- **Điểm chưa hợp lý:** thao tác cập nhật pool và thao tác sinh câu hỏi/summary là các bước riêng; người đọc có thể hiểu nhầm việc duyệt đã xong.
- **Hướng xử lý:** sau khi thay đổi pool, sinh lại các artifact phụ thuộc bằng [build_questions.py](evaluation/build_questions.py). Bổ sung fingerprint của file review hoặc manifest chung để phát hiện summary cũ. Có thể dùng một lệnh điều phối các bước theo thứ tự.
- Việc sinh lại nhãn có thể đổi hash và làm run cũ mất tương thích; cần tái chấm hoặc chạy lại đúng quy trình. Chỉ dùng `relabel_runs` khi thay đổi thực sự chỉ thuộc nhãn và qua kiểm tra tương ứng.
- **Tiêu chí hoàn thành:** số dòng, số chờ, số câu đã pooling và hash được kiểm tra tự động từ cùng một phiên bản dữ liệu.

### TD-03 — Freeze và kết quả test thuộc phiên bản cũ

**Bằng chứng:** [frozen_config.json](evaluation/frozen_config.json) được chốt ngày 10/11/2026; các báo cáo [dev](output/kg/embedding_benchmark/comparison.md) và [test](output/kg/embedding_benchmark/test/comparison.md) cũ dùng 20 câu mỗi split. Tập hiện tại là 99 dev và 98 test; kiểm tra freeze với tập test hiện tại bị từ chối vì hash khác.

- **Hướng xử lý:** lưu bộ dữ liệu, cấu hình freeze và báo cáo cũ như một phiên bản benchmark riêng. Hoàn tất nhãn mới, chọn model/text/pipeline/ngưỡng từ chối trên dev, rồi tạo freeze mới và đánh giá test theo giao thức đã ghi nhận.
- Không sửa hash thủ công hoặc bỏ cổng kiểm tra để ép run cũ khớp dữ liệu mới. Nếu test đã được xem trong quá trình phát triển, phải ghi rõ lịch sử sử dụng; cân nhắc một tập giữ lại mới khi cần đánh giá độc lập.
- **Tiêu chí hoàn thành:** freeze, dữ liệu, revision model, cache vector, ngưỡng và báo cáo cùng phiên bản; công bố số lần sử dụng test và phạm vi kết luận của từng báo cáo.

### TD-04 — Run cũ/mới lẫn nhau và lệnh đánh giá mặc định lỗi

**Bằng chứng:** lần chạy rà soát của `python -m legal_kg.retrieval_eval` dừng với `ValueError: Run minilm does not cover exactly the question set`. MiniLM còn 20 câu, trong khi các run dense chính đã có 99 câu dev. Nhiều run P2/router của model khác và các run test cũng còn ở bộ cũ.

- **Hướng xử lý ngắn hạn:** truyền `--runs` để chọn rõ các run có cùng question hash. Lưu báo cáo mới vào đường dẫn riêng, tránh ghi đè báo cáo lịch sử.
- **Hướng xử lý lâu dài:** tổ chức thư mục theo phiên bản benchmark; bổ sung danh sách run được chọn trong manifest. Kiểm tra trước toàn bộ run và báo những mục không tương thích bằng thông báo có hướng dẫn xử lý.
- **Tiêu chí hoàn thành:** lệnh mặc định có tập run xác định và chạy được; lỗi tương thích liệt kê đủ run cần cập nhật; báo cáo chỉ so sánh các cấu hình dùng cùng dữ liệu và giao thức.

### TD-05 — Chưa có đường truy hồi đầy đủ cho bảng và phụ lục

**Bằng chứng:** [embedding_text.py](legal_kg/embedding_text.py) chỉ tạo ứng viên `Article`, `Clause`, `Point`. Có 155 chunk không nằm trong `source_chunk_ids` của bất kỳ ứng viên nào: 54 bảng, 75 phụ lục, 26 phần mở đầu. Các chunk phụ lục chứa “Bắc Ninh” trong doc-04 thuộc nhóm chưa được bao phủ.

- **Hệ quả:** dữ liệu đã được giữ trong corpus/KG, nhưng câu hỏi cần tra địa bàn, hàng bảng hoặc biểu mẫu có thể không tìm được bằng đường embedding hiện tại.
- **Hướng xử lý:** thiết kế cách truy hồi node Bảng/Phụ lục hoặc đơn vị hàng bảng có tiêu đề và ngữ cảnh cha. Với bài toán địa bàn–vùng–mức lương, cân nhắc ánh xạ có kiểm duyệt và hỏi thêm thông tin địa điểm khi cần. Xác định rõ phần mở đầu nào cần hỗ trợ tìm kiếm.
- Khi đổi tập ứng viên hoặc văn bản embedding, tạo phiên bản mới cho corpus/index; kiểm tra lại nhãn, pooling, hash và cache phụ thuộc.
- **Tiêu chí hoàn thành:** có thống kê độ bao phủ theo loại dữ liệu; truy hồi được các trường hợp bảng/phụ lục đã chọn; câu trả lời truy về đúng hàng và tiêu đề nguồn.

### TD-06 — Recall@5 chưa đo rõ phần đóng góp của KG

**Bằng chứng:** [kg_expansion.py](legal_kg/kg_expansion.py) mặc định `seeds = 5`; `expand` và `expand_k` trả seed trước rồi mới tới node mở rộng. Khi năm seed đều vừa ngân sách, top-5 giữ nguyên trước và sau mở rộng. Điều này cũng áp dụng cho biến thể ontology không trộn điểm; biến thể trộn điểm cần phân tích riêng.

- Trên [báo cáo dev hiện có](output/kg/embedding_benchmark/khop_onto_dev.md), Recall nhóm @5 của dense có ngân sách, k-hop k=2 và ontology không trộn điểm đều khoảng 69,0%; tại @10 lần lượt khoảng 72,5%, 77,8% và 79,0%. Các số này dùng nhãn còn pha v1/v2.
- **Hướng xử lý:** giữ Recall@5 để theo dõi, bổ sung Recall@10, đủ mọi nhóm bằng chứng, khả năng tới được bằng chứng và lợi ích riêng trên câu cần nhiều văn bản. Nếu muốn cải thiện top-5, thử số seed nhỏ hơn hoặc xếp hạng lại tập seed + mở rộng trên dev.
- So sánh dưới cùng ngân sách context và báo riêng câu do nhóm biên soạn với câu nháp được chọn từ quan hệ KG. Chỉ chọn k sau khi chốt nhãn và xét cả độ trễ.
- **Tiêu chí hoàn thành:** kết luận phân biệt được khả năng khám phá node với khả năng đưa node vào context; có khoảng tin cậy, ngân sách và phân tích trường hợp được lợi/bị giảm chất lượng.

### TD-07 — Ngân sách context giữa các luồng chưa thống nhất

**Bằng chứng:** [ask.rank](legal_kg/ask.py) gọi `apply_budget`, nhưng với pipeline `p1` lại thay kết quả bằng `dense[:max_nodes]`, khiến `max_chars` không còn giới hạn kết quả ở nhánh này. Benchmark có một cấu hình `p1-budget` riêng. Hàm budget hiện đếm ký tự `body_text`, chưa tính đầy đủ token, metadata, prompt và lịch sử hội thoại.

- **Hệ quả:** kết quả dùng thử P1 có thể khác baseline có ngân sách; số ký tự chưa bảo đảm context vừa cửa sổ của LLM.
- **Hướng xử lý:** đặt tên và mô tả rõ P1 không giới hạn ký tự với P1 có ngân sách; dùng chung bộ dựng context cho các luồng cần so sánh. Khi tích hợp LLM, tính token bằng tokenizer phù hợp, dành chỗ cho prompt/lịch sử/đầu ra và xử lý phần nội dung lặp giữa Điều cha với Khoản/Điểm.
- **Tiêu chí hoàn thành:** cùng cấu hình cho ra cùng chính sách budget ở CLI và benchmark; tổng context được đo và giới hạn theo ngân sách thực tế; vẫn giữ đủ định danh nguồn và bằng chứng cần thiết.

### TD-08 — Chưa quản lý hiệu lực pháp lý theo thời điểm

**Bằng chứng:** [manifest](legal_preprocessing/manifest.py) định danh 8 văn bản; các luồng truy hồi/mở rộng chưa có bộ lọc hiệu lực hoàn chỉnh theo thời điểm, sửa đổi hoặc hết hiệu lực từng phần.

- **Hệ quả:** nội dung có trong corpus chưa đủ để kết luận áp dụng được cho mọi tình huống và thời điểm. Nhận diện đúng phiên bản văn bản khi nối viện dẫn là một bước riêng với kiểm chứng hiệu lực.
- **Hướng xử lý:** bổ sung nguồn chính thức và metadata đã kiểm chứng về ban hành, hiệu lực, hết hiệu lực, văn bản sửa đổi/thay thế và phạm vi ảnh hưởng. Xác định ngày áp dụng của câu hỏi; lọc hoặc chuyển sang phiên bản phù hợp; yêu cầu làm rõ khi thiếu dữ kiện.
- Có thể tiếp tục thử nghiệm truy hồi trên corpus cố định trong khi xây phần này, nhưng phải giữ phạm vi kết luận đúng với dữ liệu thử nghiệm.
- **Tiêu chí hoàn thành:** có ca kiểm tra trước/sau mốc hiệu lực, sửa đổi từng phần và câu thiếu ngày; trace thể hiện căn cứ chọn phiên bản; người có chuyên môn duyệt các tình huống áp dụng.

### TD-09 — 208 cảnh báo viện dẫn chưa được phân loại xử lý

**Bằng chứng:** [structural_graph.json](output/kg/structural_graph.json) giữ 208 cảnh báo; logic nối quan hệ nằm trong [references.py](legal_kg/references.py).

- Cảnh báo có thể do văn bản ngoài corpus, thiếu phiên bản được viện dẫn, cú pháp chưa nhận diện hoặc sai nhận diện. Chưa có căn cứ coi toàn bộ cảnh báo là lỗi parser.
- **Hướng xử lý:** lập bảng theo nhóm nguyên nhân, số lần lặp, số chunk và ảnh hưởng tới câu hỏi; ưu tiên trường hợp thiếu cạnh làm mất bằng chứng. Mở rộng quy tắc hoặc bổ sung metadata viện dẫn đã duyệt; chỉ thêm văn bản khi phù hợp phạm vi dự án.
- Giữ trích dẫn nguyên văn, hướng cạnh và kiểm tra phiên bản; trường hợp không đủ căn cứ tiếp tục được báo rõ, tránh nối đoán sang một văn bản gần tên.
- **Tiêu chí hoàn thành:** mọi nhóm cảnh báo có quyết định xử lý hoặc lý do giữ lại; các cú pháp được bổ sung có ví dụ kiểm tra đúng/sai; đo lại độ bao phủ và độ chính xác cạnh.

### TD-10 — Cổng duyệt R6 có thể bật khi chưa đủ mẫu hoặc duyệt khác phiên bản

**Bằng chứng:** [ontology_derive.py](legal_kg/ontology_derive.py), [file review](evaluation/ontology_title_match_review.jsonl), [derived_edges.jsonl](output/kg/ontology/derived_edges.jsonl).

- `title_match_status` tính `needed = min(required, len(rows))`. Kiểm tra hàm với dữ liệu review giả lập chỉ có một dòng `correct` vẫn trả `enabled = True`, dù mặc định yêu cầu 50 mẫu. File hiện tại thực sự có 50 dòng; lỗi này là khả năng chấp nhận file thiếu mẫu.
- `review_sample` giữ quyết định cũ theo `(source, target, phrase)`. File review chưa gắn snapshot/graph/phiên bản thuật toán; cùng định danh nhưng câu trích hoặc nội dung đã đổi vẫn có thể nhận lại quyết định cũ. `load_derived` có kiểm tra phiên bản cạnh, nhưng chưa ràng buộc phiên bản của quyết định duyệt.
- **Hướng xử lý:** ràng buộc mẫu với snapshot, graph hash, phiên bản thuật toán, fingerprint nội dung và toàn bộ tập cạnh; kiểm tra đủ số mẫu duy nhất và mẫu thuộc tập cạnh hiện tại. Chỉ giảm số mẫu khi toàn bộ tập cạnh nhỏ hơn yêu cầu và được kiểm tra rõ. Hủy quyết định cũ khi căn cứ thay đổi.
- **Tiêu chí hoàn thành:** file thiếu/cắt bớt/lặp mẫu, khác snapshot hoặc thay nội dung không tự bật R6; tập nhỏ có quy tắc duyệt toàn bộ; lưu được người duyệt và căn cứ.
- 50/50 quyết định `correct` hiện ghi nhận độ chính xác trên mẫu; cần trình bày đúng phạm vi này và tiếp tục kiểm tra lỗi khớp tên, hướng cạnh, điều kiện/ngoại lệ pháp lý. Khớp cụm từ chưa chứng minh đầy đủ quan hệ áp dụng chế tài.

### TD-11 — Cạnh “hỗ trợ” đang dựa trên đáp án kỳ vọng

**Bằng chứng:** [ask.answer](legal_kg/ask.py) lấy `expected` từ `--expect`, rồi gọi `supporting_edges` cho các node trả về khớp địa chỉ đó. Khi không truyền đáp án kỳ vọng, luồng này chưa có danh sách node được LLM trích dẫn để xác định cạnh hỗ trợ câu trả lời.

- **Điểm chưa hợp lý:** trace hiện giải thích đường tới bằng chứng kỳ vọng trong công cụ kiểm tra; chưa xác nhận được bằng chứng nào đã được dùng trong một câu trả lời sinh ra.
- **Hướng xử lý:** phân biệt đường tới đáp án chuẩn trong đánh giá với đường hỗ trợ câu trả lời thực tế. Sau khi có LLM, nhận danh sách citation ID đã kiểm tra, xác định node được dùng và truy ngược provenance từ các node đó.
- **Tiêu chí hoàn thành:** truy vấn không có `--expect` vẫn ghi được trace theo citation thực tế; node chỉ được truy hồi không tự nhận là đã dùng; giao diện giải thích rõ loại trace.

### TD-12 — Chưa có lớp sinh câu trả lời và kiểm tra trích dẫn

**Bằng chứng:** [ask.py](legal_kg/ask.py) trả ranking, đoạn trích và thông tin suy diễn. Mã nguồn hiện chưa có luồng hoàn chỉnh tạo câu trả lời bằng LLM từ context và kiểm tra citation.

- **Hướng xử lý:** định nghĩa kết quả trả lời gồm nội dung, citation, dữ kiện cần làm rõ và trạng thái thiếu bằng chứng. Dựng context có evidence ID ổn định; dùng model sinh đầu ra có cấu trúc; kiểm tra citation thuộc bằng chứng được cung cấp; xử lý lỗi model và căn cứ mâu thuẫn.
- Giữ thông tin nguồn như dữ liệu để tham khảo, xử lý trường hợp nội dung nguồn chứa câu giống chỉ dẫn. Bổ sung kiểm tra nhận định nào thiếu hoặc vượt bằng chứng.
- **Tiêu chí hoàn thành:** các tình huống đủ/thiếu/mâu thuẫn bằng chứng, citation không tồn tại, lỗi model và câu ngoài phạm vi có hành vi xác định; kết quả được duyệt về độ đúng và đủ.

### TD-13 — Chưa có hội thoại, API và giao diện chat hoàn chỉnh

**Bằng chứng:** đã có [trang xem cây KG](legal_kg/query_view.py) và CLI tương tác; thư mục `legal_rag` hiện chỉ có cache `.pyc`, chưa có mã nguồn `.py` đầy đủ cho ứng dụng RAG.

- **Hướng xử lý:** xây service hỏi đáp có giao diện gọi rõ ràng; bổ sung lịch sử hội thoại và bước hỏi lại cho dữ kiện thiếu; sau đó bọc bằng API và giao diện chat có nguồn trích dẫn, trạng thái xử lý và liên kết xem trace.
- Không dựa vào `.pyc` như mã nguồn để bàn giao. Nếu phục hồi module cũ, cần xác định phiên bản và kiểm tra tương thích trước khi dùng.
- **Tiêu chí hoàn thành:** người dùng hỏi, bổ sung dữ kiện, nhận câu trả lời, xem nguồn và trace trong một luồng; xử lý được timeout và lỗi dịch vụ; có mã nguồn và hướng dẫn chạy từ môi trường sạch.

### TD-14 — Bộ đánh giá còn hạn chế về độ đại diện và thẩm định

**Bằng chứng:** [summary.json](evaluation/summary.json) ghi 158 câu từ nhóm, 39 câu nháp LLM đã xác nhận và 6 câu có bằng chứng trong bảng/phụ lục. [seeds_draft.py](evaluation/seeds_draft.py) có câu được biên soạn theo quan hệ KG; báo cáo hiện chưa thể hiện thẩm định độc lập đầy đủ bởi chuyên gia pháp lý.

- **Hệ quả:** câu được chọn theo cạnh KG có thể thuận lợi cho pipeline đồ thị; câu viết sau khi đọc corpus có thể khác câu hỏi người dùng thật. Chưa có lớp LLM nên các chỉ số truy hồi chưa đo chất lượng câu trả lời cuối cùng.
- **Hướng xử lý:** báo riêng theo nguồn câu hỏi, câu nhiều văn bản, bảng/phụ lục, thiếu dữ kiện và ngoài phạm vi; bổ sung câu thực tế và thẩm định độc lập. Khi có lớp trả lời, đánh giá độ đúng/đủ, trích dẫn, hỏi lại, từ chối và độ trễ đầu cuối.
- Việc mở rộng bộ câu hỏi phải giữ tách split và ghi nhận lịch sử sử dụng test. Điều chỉnh mục tiêu cơ cấu câu hỏi nếu phạm vi đã thay đổi, thay vì coi mục tiêu cũ là tiêu chí mặc nhiên còn áp dụng.
- **Tiêu chí hoàn thành:** có rubric, người duyệt và thống kê theo nhóm; kết luận ghi rõ cỡ mẫu, khoảng tin cậy, nguồn câu hỏi và giới hạn khái quát hóa.

### TD-15 — Tích hợp Neo4j chưa được xác nhận trong phiên kiểm tra

**Bằng chứng:** kết nối đọc tới `localhost:7687` bị từ chối trong lần rà soát. Ba test trong [test_kg_integration.py](tests/test_kg_integration.py) được bật riêng. Các file `ann_check.json` cho thấy từng có kiểm tra ANN trước đây, chủ yếu trên bộ dev cũ 20 câu.

- Trạng thái này xác nhận môi trường chưa phục vụ kết nối ở thời điểm kiểm tra; chưa đủ căn cứ kết luận loader bị lỗi.
- **Hướng xử lý:** chạy Neo4j bằng cách đã chọn trong [README-kg.md](README-kg.md); kiểm tra connectivity, snapshot sẵn sàng và vector index. Chạy integration test trên database thử nghiệm; kiểm tra lại ANN bằng tập truy vấn tương thích hiện tại và ghi nhận phiên bản môi trường.
- **Tiêu chí hoàn thành:** nạp lặp không tạo dữ liệu trùng, snapshot cách ly, rollback hoạt động, vector/trace được lưu và đọc lại đúng; có báo cáo ANN và cấu hình tái lập.

### TD-16 — Tài liệu và phạm vi kiến trúc chưa thống nhất

**Bằng chứng:** [README.md](README.md) ghi embedding chưa triển khai; mã nguồn và artifact đã có embedding. [CLAUDE.md](CLAUDE.md) ghi phạm vi hiện tại chỉ dùng KG + embedding node, trong khi đề cương/roadmap cũ còn BM25, RRF và Qdrant. [build_report.json](output/kg/build_report.json) ghi `source_hash` khác graph hiện tại.

- **Hướng xử lý:** xác nhận một kiến trúc mục tiêu đang áp dụng; cập nhật README, sơ đồ, lệnh chạy và trạng thái từng thành phần. Đánh dấu tài liệu lịch sử là đã được thay thế. Sinh lại build report từ đúng graph và dùng thống nhất định dạng UTF-8.
- BM25/RRF/Qdrant chỉ trở thành việc cần triển khai khi được giữ trong phạm vi đã thống nhất. Việc chúng chưa có không tự động là lỗi của hướng KG + embedding node hiện tại.
- **Tiêu chí hoàn thành:** tài liệu chính mô tả đúng mã nguồn; mỗi artifact có snapshot/phiên bản truy được; người đọc phân biệt được hiện trạng, mục tiêu và ghi chép lịch sử.

### TD-17 — Khả năng bàn giao và tái lập chưa được đóng gói đầy đủ

**Bằng chứng:** nhiều module ontology/ask/trace và test liên quan đang ở trạng thái chưa được Git theo dõi; dependency trong hai file requirements chủ yếu là khoảng phiên bản; chưa có cấu hình đóng gói dự án trong `pyproject.toml`. Vector được gitignore và phụ thuộc cache/bundle để chuyển môi trường.

- **Hướng xử lý:** rà soát tập file cần đưa vào phiên bản bàn giao, giữ bí mật môi trường ngoài Git; ghi nhận snapshot mã nguồn và artifact. Lưu phiên bản dependency thực tế cho môi trường đã kiểm tra, revision model, thiết bị encode và hướng dẫn lấy/tái tạo vector. Cân nhắc `pyproject.toml` và CI cho các kiểm tra phù hợp.
- Chưa commit là trạng thái công việc hiện tại; việc cần hoàn thiện là bảo đảm bản bàn giao chứa đủ nguồn và có thể chạy lại.
- **Tiêu chí hoàn thành:** một máy mới có thể cài môi trường, chạy test, kiểm tra hash và thực hiện truy hồi theo hướng dẫn; biết rõ bước nào cần GPU hoặc Neo4j; không phụ thuộc cache `.pyc` hay file không được bàn giao.

## 4. Thứ tự triển khai đề xuất

### Đợt 1 — Đồng bộ hiện trạng và xác định phạm vi

- [ ] Xử lý TD-02 và TD-04: summary đúng trạng thái, tách run theo phiên bản, lệnh chấm chọn đúng dữ liệu.
- [ ] Xử lý TD-16: cập nhật kiến trúc mục tiêu và đánh dấu rõ báo cáo lịch sử.
- [ ] Xác định những thay đổi corpus/index còn cần làm, đặc biệt TD-05, trước khi chốt nhãn và đánh giá cuối cùng.

### Đợt 2 — Hoàn thiện dữ liệu và suy diễn

- [ ] Xử lý TD-05, TD-09, TD-10: độ bao phủ bảng/phụ lục, chất lượng viện dẫn và cổng duyệt R6.
- [ ] Xử lý TD-07: thống nhất bộ dựng context và cách tính ngân sách.
- [ ] Thực hiện TD-15 trên môi trường Neo4j thử nghiệm.
- [ ] Triển khai nền tảng TD-08 song song nếu mục tiêu có tư vấn theo thời điểm.

### Đợt 3 — Hoàn tất đánh giá truy hồi

- [ ] Hoàn tất TD-01 sau các thay đổi ảnh hưởng tới tập ứng viên; sinh lại summary và kiểm tra TD-02.
- [ ] Thực hiện TD-06 và TD-14: so sánh cùng ngân sách, báo theo nhóm và chọn cấu hình trên dev.
- [ ] Xử lý TD-03: đóng phiên bản benchmark, freeze mới và đánh giá test theo giao thức đã thống nhất.

### Đợt 4 — Hoàn thiện trợ lý đầu cuối

- [ ] Thực hiện TD-12, sau đó TD-11 và TD-13: trả lời có citation, trace theo bằng chứng thực dùng, API và chat.
- [ ] Hoàn tất TD-08 trước khi đưa vào sử dụng cho tình huống cần kiểm chứng hiệu lực pháp luật.
- [ ] Mở rộng TD-14 sang chất lượng câu trả lời và độ trễ đầu cuối.
- [ ] Hoàn tất TD-17 để bàn giao và tái lập trên máy khác.

## 5. Quy tắc cập nhật tài liệu này

Chỉ đánh dấu một công việc hoàn tất khi đã đạt tiêu chí tương ứng và có bằng chứng kiểm tra. Khi thay đổi mã nguồn, corpus hoặc bộ câu hỏi, cập nhật số liệu và liên kết báo cáo liên quan; giữ lại lịch sử benchmark để các kết quả thuộc phiên bản khác nhau vẫn có thể đối chiếu.
