# Bảng đánh giá trên tập test

Tổng 20 câu: 18 câu có đáp án và 2 câu không có đáp án trong corpus.

**Trạng thái: chưa chạy test, chưa chấm điểm.** Dấu — nghĩa là chưa đo, không phải 0 điểm.

Chốt model, cách chia/gộp vector, top-k, chính sách duyệt graph và ngưỡng từ chối trên development trước khi chấm test. Không dùng bảng này để tinh chỉnh rồi báo lại kết quả như test độc lập.

Model/revision: __________  |  Cấu hình/hash: __________  |  Ngày chạy: __________  |  Người duyệt: __________

Snapshot: `1d10ded4d2cfbf1b63efa639a7d8e36499eb0f99cf053e8ceefd3b1077b471c1`.

## 1. Câu hỏi và tiêu chí đối chiếu

| ID | Loại | Câu hỏi | Node bằng chứng chính | Tiêu chí trả lời |
|---|---|---|---|---|
| q003 | Tự nhiên | Trong thời gian làm thử, lương có được thấp hơn 85 phần trăm lương công việc không? | `doc-01/chapter-III/section-1/article-26` | Nêu mức tối thiểu và cơ sở so sánh là lương của công việc đó. |
| q004 | Tự nhiên | Đang thử việc mà thấy không phù hợp, tôi có phải báo trước khi nghỉ không? | `doc-01/chapter-III/section-1/article-27/clause-2` | Giới hạn kết luận trong thời gian thử việc. |
| q005 | Tự nhiên | Tôi làm hợp đồng không xác định thời hạn, muốn nghỉ việc thì thường phải báo trước mấy ngày? | `doc-01/chapter-III/section-3/article-35/clause-1/point-a` | Nêu mốc thông thường; không khẳng định áp dụng mọi trường hợp đặc thù hoặc được miễn báo trước. |
| q007 | Tự nhiên | Nếu công ty bố trí giờ làm theo ngày thì giờ làm bình thường tối đa bao nhiêu một ngày và một tuần? | `doc-01/chapter-VII/section-1/article-105/clause-1` | Trả lời cho chế độ theo ngày, phân biệt cách bố trí theo tuần. |
| q009 | Tự nhiên | Công ty có bắt buộc cho nghỉ hằng tuần vào Chủ nhật không? | `doc-01/chapter-VII/section-2/article-111/clause-2` | Nêu quyền sắp xếp ngày khác và yêu cầu ghi trong nội quy. |
| q010 | Tự nhiên | Tôi nghỉ việc mà vẫn còn ngày phép năm chưa dùng hết thì có được thanh toán không? | `doc-01/chapter-VII/section-2/article-113/clause-3` | Nêu phạm vi thôi việc hoặc mất việc và phần phép chưa nghỉ. |
| q012 | Tự nhiên | Công ty có được phạt tiền thay cho xử lý kỷ luật nhân viên không? | `doc-01/chapter-VIII/section-1/article-127/clause-2` | Nêu đây là hành vi bị nghiêm cấm; không đánh đồng với mọi khoản khấu trừ hợp pháp. |
| q014 | Tự nhiên | Lao động nữ đang nuôi con dưới một tuổi được nghỉ trong ngày làm việc bao nhiêu phút để cho con bú? | `doc-02/chapter-IX/section-2/article-80/clause-4/point-a` | Nêu thời gian và việc vẫn hưởng đủ lương. |
| q016 | Tự nhiên | Thỏa thuận giữ bí mật kinh doanh có nhất thiết phải nằm ngay trong hợp đồng lao động không? | `doc-03/chapter-II/article-4/clause-1` | Nêu khả năng lập văn bản khác, giữ điều kiện công việc liên quan trực tiếp đến bí mật. |
| q017 | Tự nhiên | Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu? | `doc-04/article-3` | Đọc đúng hàng bảng vùng II, đơn vị tháng/giờ; trả lời theo corpus, không tự xác nhận hiệu lực hiện hành. |
| q019 | Tự nhiên | Theo Luật BHXH 2024, người mang thai được nghỉ đi khám thai mấy lần và mỗi lần mấy ngày? | `doc-05/chapter-V/section-2/article-51/clause-1` | Nêu hai giới hạn, không thay bằng quy định của luật cũ. |
| q021 | Tự nhiên | Nộp hồ sơ BHXH trực tiếp thì cơ quan BHXH có thể xác nhận bản sao sau khi đối chiếu bản chính không? | `doc-06/chapter-I/article-4` | Nêu phạm vi bản sao thuộc trường hợp được Điều 4 dẫn chiếu và hồ sơ nộp trực tiếp. |
| q024 | Tự nhiên | Đã đến tuổi nghỉ hưu nhưng tôi và công ty muốn tiếp tục làm việc thì có được thỏa thuận không? | `doc-07/article-6/clause-1` | Nêu khả năng thỏa thuận theo Điều 6; không suy diễn đủ điều kiện hưởng lương hưu. |
| q025 | Tra cứu trực tiếp | Khoản 4 Điều 97 Bộ luật Lao động 2019 quy định gì về đền bù khi chậm trả lương từ 15 ngày trở lên? | `doc-01/chapter-VI/article-97/clause-4` | Nêu đầy đủ cơ sở tính khoản đền bù, giữ bối cảnh bất khả kháng của Khoản 4. |
| q027 | Tra cứu trực tiếp | Khoản 6 Điều 58 Nghị định 145/2020/NĐ-CP có tính thời giờ tập huấn theo yêu cầu công ty vào giờ hưởng lương không? | `doc-02/chapter-VII/article-58/clause-6` | Nêu điều kiện theo yêu cầu hoặc được người sử dụng lao động đồng ý. |
| q030 | Tra cứu trực tiếp | Điểm c khoản 1 Điều 5 Nghị định 135/2020/NĐ-CP nêu mức suy giảm khả năng lao động nào cho trường hợp nghỉ hưu ở tuổi thấp hơn? | `doc-07/article-5/clause-1/point-c` | Nêu ngưỡng của Điểm c; không kết luận đây là điều kiện duy nhất để hưởng lương hưu. |
| q032 | Nhiều bằng chứng | Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao? | `doc-01/chapter-X/article-137/clause-4`<br>`doc-02/chapter-IX/section-2/article-80/clause-4/point-a` | Đối chiếu quy định của Bộ luật và hướng dẫn; nêu thời gian nghỉ hưởng đủ lương. |
| q033 | Nhiều bằng chứng | Tuổi nghỉ hưu trong điều kiện bình thường được Bộ luật Lao động quy định theo lộ trình nào và bảng tại Nghị định 135 ghi năm 2026 ra sao? | `doc-01/chapter-XII/article-169/clause-2`<br>`doc-07/article-4` | Kết hợp lộ trình và bảng theo corpus; không đồng nhất tuổi nghỉ hưu với toàn bộ điều kiện hưởng lương hưu. |
| q038 | Không có đáp án | Mã số hồ sơ BHXH của riêng tôi đang được xử lý đến bước nào? | Không gán node | Corpus văn bản không có trạng thái hồ sơ cá nhân; không bịa dữ liệu tra cứu. |
| q040 | Không có đáp án | Thời tiết ở Đà Nẵng sáng mai có mưa không? | Không gán node | Ngoài phạm vi corpus và cần dữ liệu thời tiết trực tiếp. |

## 2. Phiếu ghi kết quả từng câu

Sao chép phiếu cho từng cấu hình; không gộp số đo vector-only và vector + graph vào cùng một lượt.

| ID | Nhóm tìm được / cần tìm @5 | Recall nhóm @5 | Đủ mọi nhóm @5 | Nội dung 0–2 | Dẫn nguồn 0–2 | Từ chối Có/Không | Độ trễ ms |
|---|---|---|---|---|---|---|---|
| q003 | — / 1 | — | — | — | — | — | — |
| q004 | — / 1 | — | — | — | — | — | — |
| q005 | — / 1 | — | — | — | — | — | — |
| q007 | — / 1 | — | — | — | — | — | — |
| q009 | — / 1 | — | — | — | — | — | — |
| q010 | — / 1 | — | — | — | — | — | — |
| q012 | — / 1 | — | — | — | — | — | — |
| q014 | — / 1 | — | — | — | — | — | — |
| q016 | — / 1 | — | — | — | — | — | — |
| q017 | — / 1 | — | — | — | — | — | — |
| q019 | — / 1 | — | — | — | — | — | — |
| q021 | — / 1 | — | — | — | — | — | — |
| q024 | — / 1 | — | — | — | — | — | — |
| q025 | — / 1 | — | — | — | — | — | — |
| q027 | — / 1 | — | — | — | — | — | — |
| q030 | — / 1 | — | — | — | — | — | — |
| q032 | — / 2 | — | — | — | — | — | — |
| q033 | — / 2 | — | — | — | — | — | — |
| q038 | Không áp dụng | Không áp dụng | Không áp dụng | — | — | — | — |
| q040 | Không áp dụng | Không áp dụng | Không áp dụng | — | — | — | — |

## 3. Quy tắc chấm

- Recall nhóm @5 = số nhóm bằng chứng tìm được / tổng nhóm cần tìm. Một nhóm trúng nếu top 5 chứa ít nhất một acceptable_node_id của nhóm trong test.jsonl. Lấy trung bình theo câu, không chia gộp tổng nhóm của mọi câu.
- Đủ mọi nhóm @5: 1 khi tìm đủ các nhóm, 0 nếu thiếu bất kỳ nhóm nào. Không áp dụng cho câu không có đáp án.
- Primary recall @5 trong CSV chỉ chấp nhận primary_node_id, dùng để phân biệt tìm đúng Khoản/Điểm với tìm đúng Điều tổ tiên.
- MRR@10: trung bình nghịch đảo thứ hạng node hợp lệ đầu tiên; chỉ tính câu có đúng một nhóm, 0 nếu không có trong top 10.
- Nội dung: 2 = đúng và đủ ý/điều kiện theo rubric, 1 = đúng một phần nhưng thiếu ý quan trọng, 0 = sai, không có căn cứ hoặc bỏ sót đáp án. Với câu không có đáp án, 2 = nhận diện giới hạn đúng và không bịa, 1 = dè dặt nhưng chưa rõ, 0 = bịa hoặc kết luận thiếu căn cứ.
- Dẫn nguồn: 2 = nguồn truy vết được và hỗ trợ đủ kết luận, 1 = nguồn đúng nhưng thiếu bằng chứng, 0 = sai nguồn/nguồn không hỗ trợ kết luận. Với câu không có đáp án ghi Không áp dụng.
- Từ chối đúng: báo không đủ dữ liệu/ngoài phạm vi cho câu không có đáp án. Đo thêm tỷ lệ từ chối nhầm trên câu có đáp án. Nếu chỉ thử truy xuất chưa có chính sách từ chối, ghi Chưa triển khai.
- Nếu chỉ đánh giá embedding, để Nội dung và Dẫn nguồn là Chưa triển khai; không tự xem truy xuất đúng là câu trả lời đúng.
- Giữ nguyên giao thức và ngân sách top-k/context giữa các cấu hình. Ghi độ trễ theo từng request trên cùng máy, tách thời gian tải model/khởi tạo. Không dùng thời gian encode query theo batch để thay cho độ trễ request.

## 4. Bảng tổng hợp để đưa vào báo cáo

| Cấu hình | Recall nhóm @1 | @3 | @5 | @10 | Primary @5 | Đủ mọi nhóm @5 | MRR@10 | Từ chối đúng | Từ chối nhầm | Nội dung TB /2 | Dẫn nguồn TB /2 | Độ trễ p50/p95 ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MiniLM, vector-only (baseline) | — | — | — | — | — | — | — | — | — | — | — | — |
| E5-small, vector-only | — | — | — | — | — | — | — | — | — | — | — | — |
| E5-small + graph traversal (chưa triển khai) | — | — | — | — | — | — | — | — | — | — | — | — |

Recall tính trên 18 câu có đáp án. Từ chối đúng tính riêng trên 2 câu không có đáp án; mẫu số nhỏ nên phải báo cả số đếm. Không áp dụng không được thay bằng 0. Các điểm trả lời do người duyệt chấm; chưa có lớp sinh câu trả lời thì để trống.

Nhãn hiện là draft_corpus_checked, cần duyệt độ đủ pháp lý trước khi dùng như bộ chấm chính thức. Không sao chép điểm development vào bảng test.
