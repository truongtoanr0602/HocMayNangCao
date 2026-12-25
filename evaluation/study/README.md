# LegalQA · Đánh giá P1 và P2

## Đợt hiện tại

Các kết quả mới nằm riêng trong `output/kg/study/current/`. Thư mục này không đưa lên Git. [Báo cáo tổng hợp](../../BaoCao/DanhGia_E2E_P1_P2.md) chỉ chứa số liệu. Cả hai phương pháp lấy toàn văn v1 trước khi gửi Gemini. P2 tìm trên v2, dùng ontology tối đa hai bước rồi tỉa.

| Lệnh sau `python -m` | Chức năng |
|---|---|
| `evaluation.study.benchmark` | Đo 7 cấu hình DEV, ghi cấu hình cố định vào `retrieval/plan.json` |
| `evaluation.study.benchmark --test` | Dùng vector TEST đã lưu, chấm P1 và P2, tách riêng 78 câu sau đợt 40 câu ban đầu |
| `evaluation.study.report --current` | Tổng hợp cả đợt dở dang vào `results.json` và `pilot.csv` |
| `evaluation.study.e2e` | Đối chiếu nguồn v1 và trích dẫn, xuất báo cáo, tạo [phiếu chấm](../../output/kg/study/current/review.html) cho đợt mới |
| `evaluation.study.review --current --import-file <file.json>` | Kiểm tra và lưu phiếu đã xác nhận vào thư mục riêng trong `current/reviews/` |

Các lệnh trên không gọi dịch vụ bên ngoài. TEST yêu cầu cấu hình, cache, phiên bản câu hỏi và nhãn khớp với bản chốt. Khi đã có kết quả TEST, chạy lại chỉ đọc kết quả đã lưu và dựng lại Markdown. Không thay cấu hình theo kết quả TEST. Đợt này không mã hóa lại câu TEST và không thay bộ đếm các lần chạy embedding cũ.

Precision@K và nDCG@K dùng nhãn nhị phân trên node được chấp nhận. Vị trí trống và node lặp có trọng số bằng 0. Tính trung bình theo câu có đáp án. Recall@K tính theo nhóm căn cứ. Evidence Recall kiểm tra nguyên văn sau ánh xạ. Thống kê hop lấy độ sâu lớn nhất của chứng cứ cuối mỗi câu, rồi lấy trung bình cả các câu có 0 bước. Tỷ lệ tỉa tính trước giới hạn 30 ứng viên và trước khi gộp nguồn. Hai cột tăng và mất Recall được tính bằng hiệu ở hai phía mỗi bước.

### Chạy Gemini có tính phí

Chỉ dùng các lệnh sau khi cần tạo phản hồi mới hoặc khôi phục yêu cầu lỗi. Cả ba lệnh dùng chung sổ `output/kg/study/budget.sqlite` với đợt gốc. Mức 1 USD là trần ước tính cộng dồn, gồm cả khoản dự phòng. Giữ sổ chi phí và cả thư mục thí nghiệm khi chuyển máy.

```powershell
python -m evaluation.study.pilot --current --real --judge --max-usd 1
python -m evaluation.study.pilot --current --real --judge --max-usd 1 --recover
python -m evaluation.study.score --current --real --max-usd 1
```

Đợt này chỉ dùng 10 câu DEV cố định. Tùy chọn `--recover` bỏ qua phản hồi đã xử lý thành công kể cả từ chối. Lệnh cuối chỉ chấm bổ sung phiếu thiếu. Việc chấm dùng một lượt Gemini riêng, chưa phải kết quả do người duyệt. Độ trung thành được đo cả theo nhận định và theo câu có trả lời. Các tỷ lệ thiếu mẫu số là `null`. Chi phí mỗi câu dùng số token thực tế của tất cả lượt phục vụ, gồm cả kiểm chứng và thử lại, loại lượt chấm. Tổng sổ phí vẫn tính lượt chấm.

## Đợt đã lưu trước khi bổ sung ontology

[Bàn duyệt tại máy](../../output/kg/study/review.html) hiển thị 20 câu trả lời đã lưu từ 10 câu DEV.
Trong bộ **câu trả lời Gemini đã lưu**, A dùng P1 với Text v1, B dùng P2 với Text v2 cả khi tìm và trả lời.
Các lần truy xuất ngoại tuyến mới của B tìm trên Text v2, dùng ontology tối đa hai bước, tỉa nhánh rồi lấy nguồn Text v1.
Tên phương pháp được ẩn khi chấm.
Có thể mở [biểu đồ ngưỡng](../../output/kg/study/calibration/tradeoff.html) trực tiếp bằng trình duyệt.

Bộ 197 câu hỏi đã kế thừa quyết định về căn cứ trong [dữ liệu gốc](../pooling_review.jsonl).
Không cần duyệt lại từ đầu. Chỉ dùng phần căn cứ DEV để bổ sung hoặc sửa tiêu chí khi có nhu cầu.
Chấm câu trả lời Gemini và xác nhận nhãn 100 câu hiệu chỉnh là hai việc riêng.

## Chạy tại thư mục gốc

Chạy từ thư mục dự án như trong [README](../../README.md). Cần đồ thị, văn bản nút v1/v2,
chỉ mục embedding, mô hình cục bộ và vector DEV đã lưu. Lệnh sau tạo báo cáo so sánh,
danh sách đối chiếu và trang duyệt. Lệnh chỉ đọc tập DEV để đo truy xuất và không gọi Gemini.

```powershell
python -B -X utf8 -m evaluation.study
```

Lệnh trên chỉ dùng dữ liệu cục bộ. Nó chạy lần lượt các bước dưới đây, giữ lại các kết quả Gemini đã có. Nếu chưa chạy Gemini, danh sách chấm câu trả lời sẽ rỗng. Các đầu ra nằm dưới `output/kg/study/`, được loại khỏi Git. Không xóa thư mục này khi tiếp tục một đợt có phí.

| Lệnh riêng sau `python -m` | Tác vụ và đầu ra |
|---|---|
| `evaluation.qa_eval` | Đo lại P1 và P2 trên 99 câu DEV, tạo báo cáo, bảng xếp hạng và danh sách đối chiếu trong `dev/` |
| `evaluation.study.p2_compare` | Chạy riêng để so sánh P1, P2 gốc, ánh xạ thẳng, P2 một bước và ontology với giới hạn 1, 2, 3 bước. Ghi `p2_comparison.json` |
| `evaluation.study.graph` | Kiểm tra toàn bộ đồ thị, tạo `graph/queue.json`, bản thử và so sánh 99 DEV trong `graph/preview/` |
| `evaluation.study.calibrate` | Mã hóa [100 câu riêng](calibration.jsonl) tại máy, tạo `calibration/scores.json`, `sweep.json`, `tradeoff.csv` và `tradeoff.html` |
| `evaluation.study.pilot` | Chạy thử truy xuất 10 câu × 2 phương pháp vào `dry/<mã thí nghiệm>/`, tách riêng khi mã nguồn hay cấu hình đổi |
| `evaluation.study.security` | Kiểm tra đầu vào, đầu ra, lỗi dịch vụ giả lập và nhật ký trong `security.json` |
| `evaluation.study.review` | Tạo `labels.draft.json` và `review.html` với dữ liệu hiện có |
| `evaluation.study.report` | Tổng hợp `results.json` và `pilot.csv` từ kết quả Gemini cục bộ |
| `evaluation.study.verify` | Kiểm lại ảnh chụp dữ liệu, siêu dữ liệu đoạn, trích dẫn và chi phí, ghi `verified.json` |

## Duyệt đề xuất

1. Mở `output/kg/study/review.html`, nhập mã người duyệt. Chọn bộ lọc **Chưa duyệt**. Dùng mã nội bộ để tránh lưu tên, thư điện tử hoặc thông tin cá nhân.
2. Trong **Căn cứ DEV**, có thể lọc nhóm ưu tiên. Đối chiếu nội dung và điều kiện áp dụng với từng đoạn. Các phương án ban đầu chỉ là gợi ý dựa trên nhãn gốc. Xóa phương án không đủ hỗ trợ. Mỗi ý có thể có nhiều phương án thay thế. Trong một phương án, phải có đủ tất cả đoạn trích.
3. Để bổ sung đoạn, nhập thứ tự ý và phương án từ 1, bôi đen đoạn nguyên văn rồi nhấn **Thêm đoạn đã chọn**. Có thể sửa JSON trực tiếp. Chỉ số `start` tính từ 0, `end` không bao gồm ký tự kết thúc. Đặt `issues` thành `[]` với câu cần hỏi thêm hoặc từ chối.
4. Trong **Hiệu chỉnh**, chọn trạng thái kỳ vọng trước khi xem biểu đồ. Trong **Câu trả lời**, chấm từng ý, cặp nhận định và nguồn, mức đủ nguồn, độ đúng chung và nhận định thiếu căn cứ. Tên phương pháp được ẩn. Người duyệt có thể mở gợi ý AI sau khi tự chấm.
5. Trong **Đồ thị**, kiểm tra ngữ cảnh trước khi giữ, thêm, chuyển đích, bỏ căn cứ hoặc tách điểm trùng. Nhập lý do. Việc thêm liên kết từ cảnh báo cần một đoạn nguyên văn. Đích ngoài tám văn bản không được thêm.
6. **Xác nhận và tiếp tục** lưu tại trình duyệt. **Xuất phiếu JSON** tải toàn bộ phiếu đã xác nhận còn khớp phiên bản. Nên xuất trước khi chuyển máy, đổi đường dẫn, xóa dữ liệu trình duyệt hay tạo lại thí nghiệm. Tránh chia sẻ tệp và trang duyệt ra ngoài nhóm.

```powershell
python -B -X utf8 -m evaluation.study.review --import-file "$HOME\Downloads\legalqa-review.json"
```

Lệnh nhập kiểm tra mã phiên bản, mã người duyệt, độ dài danh sách, trạng thái, văn bản trích và vị trí trong nguồn. Kết quả mỗi lần nhập nằm riêng trong `reviews/<mã>/`. Nếu có quyết định đồ thị, bản dựng tương ứng nằm ở `graph/reviewed-<mã>/`. Không ghi đè nhãn gốc hay thay đồ thị phục vụ truy vấn. Các lần nhập độc lập, hãy dùng bản xuất đầy đủ cho mỗi lần tổng hợp. Không chấm lại độ phủ nguồn cho câu không có yêu cầu căn cứ. Giao diện ngoại tuyến không xác thực danh tính hay phân quyền.

## Kết quả Gemini đã lưu

Bộ kết quả đã nhập chỉ dùng để đọc, đối chiếu trích dẫn và chấm. Có 10 kết quả cho mỗi phương pháp.
Các lệnh tổng hợp không tạo thêm chi phí. Trường `usage` trong `results.json` giữ toàn bộ chi phí lịch sử
của sổ gốc, gồm cả các thí nghiệm đã lưu trữ. Không phân bổ số tổng này riêng cho P1 và P2.

Bảng kết quả cũ, đề xuất và sổ chi phí gốc nằm trong thư mục lưu trữ cục bộ
[ngày 22/12/2026](../../output/kg/archives/2026-12-22/). Dữ liệu này độc lập với mã đang chạy.
Không thay đổi kết quả gốc, nhãn đã xuất hoặc khóa TEST khi tạo lại báo cáo.

## Cách đọc chỉ số

- Mọi cấu hình đều dùng cùng ảnh chụp tám văn bản, P2 mặc định dùng tối đa hai bước theo bộ luật ontology. `top_nodes` đo kết quả ở bước tìm kiếm. `context.items` chứa nguồn sau khi ánh xạ và gộp. [Báo cáo P2](../../BaoCao/P2_Ontology_KHop.md) đo độ đủ căn cứ ở bước này.
- Hiệu chỉnh ngoại tuyến dùng điểm căn cứ theo từ khóa. Chia năm phần theo nhóm tình huống, không tách các diễn đạt thuộc cùng nhóm. Với từng phần, chọn ngưỡng từ bốn phần còn lại, ưu tiên ít trả lời vượt phạm vi nhất, rồi số câu đủ dữ kiện được cho trả lời đầy đủ, sau đó số trạng thái đúng. Mốc 1,01 tắt trả lời. Không ghi ngưỡng vào cấu hình.
- `unsafe` gồm trả lời câu cần từ chối, trả lời khi cần hỏi thêm và trả lời đầy đủ khi chỉ đủ một phần. Đây là sai lệch của quyết định cho phép trả lời so với nhãn nháp.
- `ai_provisional` và `human` có mẫu số riêng. Độ phủ tính theo số ý tham chiếu. Tính đúng trích dẫn dựa trên từng cặp nhận định và nguồn. `faithful_answers` đếm câu đã trả lời không có nhận định thiếu căn cứ. `false_refusal` chỉ tính trên câu cần trả lời đầy đủ. Lỗi dịch vụ được tách khỏi từ chối.
- Thời gian mỗi cấu hình gồm tiền xử lý dùng chung, truy xuất bằng vector có sẵn, gọi API, chờ giới hạn tốc độ và kiểm chứng, loại trừ chấm AI. Phần sử dụng token tổng hợp trên sổ bao gồm thử lại, chấm và các lần không nhận đủ phản hồi. Các số liệu phục vụ phân tích thử nghiệm nhỏ.
