"""Build a corpus-grounded, reviewable retrieval benchmark. No model calls."""
import argparse
import json
from collections import Counter
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from legal_kg.models import fingerprint  # noqa: E402

# Target composition of the expanded benchmark (ticket #3); enforced with --enforce-composition.
COMPOSITION_TARGET = {'natural': 70, 'direct': 15, 'multi': 20, 'unanswerable': 15}
TABLE_OR_APPENDIX_TARGET = 10
POOLING_REVIEW = ROOT / 'evaluation' / 'pooling_review.jsonl'

# Each reference is (document, article, optional clause, optional point, evidence substring).
# Splits are assigned by provision family, not by paraphrase.
SEEDS = [
    ("dev", "natural", "Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?",
     [("01", "17", "1", None, "Giữ bản chính giấy tờ tùy thân, văn bằng, chứng chỉ")],
     "Nêu hành vi bị cấm; phân biệt bản chính với bản sao."),
    ("dev", "natural", "Công việc cần trình độ cao đẳng thì được thử việc tối đa bao lâu?",
     [("01", "25", "2", None, "Không quá 60 ngày")],
     "Nêu giới hạn cho đúng nhóm trình độ; không áp dụng mức của người quản lý doanh nghiệp."),
    ("test", "natural", "Trong thời gian làm thử, lương có được thấp hơn 85 phần trăm lương công việc không?",
     [("01", "26", None, None, "ít nhất phải bằng 85%")],
     "Nêu mức tối thiểu và cơ sở so sánh là lương của công việc đó."),
    ("test", "natural", "Đang thử việc mà thấy không phù hợp, tôi có phải báo trước khi nghỉ không?",
     [("01", "27", "2", None, "không cần báo trước và không phải bồi thường")],
     "Giới hạn kết luận trong thời gian thử việc."),
    ("test", "natural", "Tôi làm hợp đồng không xác định thời hạn, muốn nghỉ việc thì thường phải báo trước mấy ngày?",
     [("01", "35", "1", "a", "Ít nhất 45 ngày")],
     "Nêu mốc thông thường; không khẳng định áp dụng mọi trường hợp đặc thù hoặc được miễn báo trước."),
    ("dev", "natural", "Làm thêm vào ngày nghỉ hằng tuần thì tiền lương ít nhất bằng bao nhiêu phần trăm?",
     [("01", "98", "1", "b", "ít nhất bằng 200%")],
     "Nêu tỷ lệ và căn cứ tính ở phần dẫn Khoản 1."),
    ("test", "natural", "Nếu công ty bố trí giờ làm theo ngày thì giờ làm bình thường tối đa bao nhiêu một ngày và một tuần?",
     [("01", "105", "1", None, "không quá 08 giờ trong 01 ngày và không quá 48 giờ")],
     "Trả lời cho chế độ theo ngày, phân biệt cách bố trí theo tuần."),
    ("dev", "natural", "Làm ban đêm từ sáu giờ trở lên trong ngày thì được nghỉ giữa giờ tối thiểu bao lâu?",
     [("01", "109", "1", None, "làm việc ban đêm thì được nghỉ giữa giờ ít nhất 45 phút")],
     "Giữ điều kiện thời giờ làm việc của Khoản 1; nêu thời gian liên tục."),
    ("test", "natural", "Công ty có bắt buộc cho nghỉ hằng tuần vào Chủ nhật không?",
     [("01", "111", "2", None, "ngày Chủ nhật hoặc ngày xác định khác trong tuần")],
     "Nêu quyền sắp xếp ngày khác và yêu cầu ghi trong nội quy."),
    ("test", "natural", "Tôi nghỉ việc mà vẫn còn ngày phép năm chưa dùng hết thì có được thanh toán không?",
     [("01", "113", "3", None, "thanh toán tiền lương cho những ngày chưa nghỉ")],
     "Nêu phạm vi thôi việc hoặc mất việc và phần phép chưa nghỉ."),
    ("dev", "natural", "Tôi tổ chức đám cưới thì được nghỉ hưởng lương mấy ngày?",
     [("01", "115", "1", "a", "Kết hôn: nghỉ 03 ngày")],
     "Nêu thời gian và nghĩa vụ thông báo trong phần dẫn Khoản 1."),
    ("test", "natural", "Công ty có được phạt tiền thay cho xử lý kỷ luật nhân viên không?",
     [("01", "127", "2", None, "Phạt tiền, cắt lương thay việc xử lý kỷ luật")],
     "Nêu đây là hành vi bị nghiêm cấm; không đánh đồng với mọi khoản khấu trừ hợp pháp."),
    ("dev", "natural", "Sổ quản lý lao động của doanh nghiệp có thể lập điện tử hay phải dùng giấy?",
     [("02", "3", "2", None, "bản giấy hoặc bản điện tử")],
     "Nêu hai hình thức và điều kiện bảo đảm các thông tin cơ bản."),
    ("test", "natural", "Lao động nữ đang nuôi con dưới một tuổi được nghỉ trong ngày làm việc bao nhiêu phút để cho con bú?",
     [("02", "80", "4", "a", "nghỉ mỗi ngày 60 phút")],
     "Nêu thời gian và việc vẫn hưởng đủ lương."),
    ("dev", "natural", "Hợp đồng lao động cần ghi địa điểm thế nào nếu tôi thường xuyên làm ở nhiều nơi?",
     [("03", "3", "3", "b", "ghi đầy đủ các địa điểm đó")],
     "Nêu yêu cầu ghi địa điểm cho công việc thường xuyên ở nhiều nơi."),
    ("test", "natural", "Thỏa thuận giữ bí mật kinh doanh có nhất thiết phải nằm ngay trong hợp đồng lao động không?",
     [("03", "4", "1", None, "trong hợp đồng lao động hoặc bằng văn bản khác")],
     "Nêu khả năng lập văn bản khác, giữ điều kiện công việc liên quan trực tiếp đến bí mật."),
    ("test", "natural", "Theo Nghị định 293/2025, mức lương tối thiểu tháng và giờ của vùng II là bao nhiêu?",
     [("04", "3", None, None, "Vùng II | 4.730.000 | 22.700")],
     "Đọc đúng hàng bảng vùng II, đơn vị tháng/giờ; trả lời theo corpus, không tự xác nhận hiệu lực hiện hành."),
    ("dev", "natural", "Trả lương theo tuần thì quy đổi ra mức tháng để so với lương tối thiểu bằng cách nào?",
     [("04", "4", "3", "a", "mức lương theo tuần nhân với 52 tuần chia cho 12 tháng")],
     "Nêu công thức cho lương tuần và mục đích đối chiếu mức tối thiểu."),
    ("test", "natural", "Theo Luật BHXH 2024, người mang thai được nghỉ đi khám thai mấy lần và mỗi lần mấy ngày?",
     [("05", "51", "1", None, "tối đa 05 lần, mỗi lần không quá 02 ngày")],
     "Nêu hai giới hạn, không thay bằng quy định của luật cũ."),
    ("dev", "natural", "Nam đang đóng BHXH bắt buộc có vợ sinh con phải phẫu thuật thì được nghỉ bao nhiêu ngày làm việc?",
     [("05", "53", "2", "b", "07 ngày làm việc")],
     "Nêu trường hợp tại Điểm b; phân biệt trường hợp sinh đôi phải phẫu thuật ở Điểm d."),
    ("test", "natural", "Nộp hồ sơ BHXH trực tiếp thì cơ quan BHXH có thể xác nhận bản sao sau khi đối chiếu bản chính không?",
     [("06", "4", None, None, "cơ quan bảo hiểm xã hội xác nhận đã đối chiếu với bản chính")],
     "Nêu phạm vi bản sao thuộc trường hợp được Điều 4 dẫn chiếu và hồ sơ nộp trực tiếp."),
    ("dev", "natural", "Khi chưa bỏ lương cơ sở thì mức tham chiếu để tính BHXH bằng mức nào?",
     [("06", "5", "2", None, "mức tham chiếu quy định tại Luật Bảo hiểm xã hội bằng mức lương cơ sở")],
     "Nêu điều kiện chưa bãi bỏ mức lương cơ sở."),
    ("dev", "natural", "Thời điểm bắt đầu hưởng chế độ hưu trí là ngày nào sau thời điểm nghỉ hưu?",
     [("07", "3", "2", None, "ngày đầu tiên của tháng liền kề sau thời điểm nghỉ hưu")],
     "Phân biệt thời điểm nghỉ hưu và bắt đầu hưởng chế độ."),
    ("test", "natural", "Đã đến tuổi nghỉ hưu nhưng tôi và công ty muốn tiếp tục làm việc thì có được thỏa thuận không?",
     [("07", "6", "1", None, "thỏa thuận với người sử dụng lao động tiếp tục làm việc")],
     "Nêu khả năng thỏa thuận theo Điều 6; không suy diễn đủ điều kiện hưởng lương hưu."),
    ("test", "direct", "Khoản 4 Điều 97 Bộ luật Lao động 2019 quy định gì về đền bù khi chậm trả lương từ 15 ngày trở lên?",
     [("01", "97", "4", None, "nếu trả lương chậm từ 15 ngày trở lên")],
     "Nêu đầy đủ cơ sở tính khoản đền bù, giữ bối cảnh bất khả kháng của Khoản 4."),
    ("dev", "direct", "Điểm b khoản 1 Điều 112 Bộ luật Lao động 2019 quy định nghỉ Tết Âm lịch bao nhiêu ngày?",
     [("01", "112", "1", "b", "Tết Âm lịch: 05 ngày")],
     "Nêu số ngày theo đúng Điểm b; không lập lịch nghỉ cho một năm cụ thể."),
    ("test", "direct", "Khoản 6 Điều 58 Nghị định 145/2020/NĐ-CP có tính thời giờ tập huấn theo yêu cầu công ty vào giờ hưởng lương không?",
     [("02", "58", "6", None, "Thời giờ hội họp, học tập, tập huấn")],
     "Nêu điều kiện theo yêu cầu hoặc được người sử dụng lao động đồng ý."),
    ("dev", "direct", "Khoản 1 Điều 5 Nghị định 293/2025/NĐ-CP ghi ngày có hiệu lực là ngày nào?",
     [("04", "5", "1", None, "ngày 01 tháng 01 năm 2026")],
     "Chỉ đọc mốc trong corpus; không suy ra chưa có văn bản sửa đổi."),
    ("dev", "direct", "Điểm b khoản 1 Điều 52 Luật BHXH 2024 quy định số ngày nghỉ tối đa khi thai từ đủ 5 đến dưới 13 tuần như thế nào?",
     [("05", "52", "1", "b", "20 ngày nếu thai từ đủ 05 tuần tuổi đến dưới 13 tuần tuổi")],
     "Giữ bối cảnh sự kiện thai sản của Điều 52 và chỉ định của người hành nghề khám chữa bệnh."),
    ("test", "direct", "Điểm c khoản 1 Điều 5 Nghị định 135/2020/NĐ-CP nêu mức suy giảm khả năng lao động nào cho trường hợp nghỉ hưu ở tuổi thấp hơn?",
     [("07", "5", "1", "c", "từ 61% trở lên")],
     "Nêu ngưỡng của Điểm c; không kết luận đây là điều kiện duy nhất để hưởng lương hưu."),
    ("dev", "multi", "Nghỉ việc có phải hoàn trả chi phí đào tạo không? Cần xem trách nhiệm khi nghỉ trái luật và thỏa thuận đào tạo ở đâu?",
     [("01", "40", "3", None, "Phải hoàn trả"),
      ("01", "62", "2", "d", "trách nhiệm hoàn trả chi phí đào tạo")],
     "Kết hợp nghĩa vụ khi chấm dứt trái luật và nội dung hợp đồng đào tạo; không khẳng định mọi trường hợp nghỉ đều phải hoàn trả. Hỏi thêm hợp đồng, cam kết và cách chấm dứt."),
    ("test", "multi", "Lao động nữ nuôi con dưới 12 tháng có quyền nghỉ trong giờ làm thế nào, và Nghị định 145 hướng dẫn thời gian đó ra sao?",
     [("01", "137", "4", None, "nuôi con dưới 12 tháng tuổi được nghỉ mỗi ngày 60 phút"),
      ("02", "80", "4", "a", "nghỉ mỗi ngày 60 phút")],
     "Đối chiếu quy định của Bộ luật và hướng dẫn; nêu thời gian nghỉ hưởng đủ lương."),
    ("test", "multi", "Tuổi nghỉ hưu trong điều kiện bình thường được Bộ luật Lao động quy định theo lộ trình nào và bảng tại Nghị định 135 ghi năm 2026 ra sao?",
     [("01", "169", "2", None, "đủ 62 tuổi đối với lao động nam vào năm 2028"),
      ("07", "4", None, None, "2026 | 61 tuổi 6 tháng | 2026 | 57 tuổi")],
     "Kết hợp lộ trình và bảng theo corpus; không đồng nhất tuổi nghỉ hưu với toàn bộ điều kiện hưởng lương hưu."),
    ("dev", "multi", "Quy định trả lương làm thêm ngày nghỉ hằng tuần nằm ở đâu và Nghị định 12 có quy định xử phạt việc trả thiếu lương làm thêm không?",
     [("01", "98", "1", "b", "ít nhất bằng 200%"),
      ("08", "17", "2", None, "không trả hoặc trả không đủ tiền lương làm thêm giờ")],
     "Tìm cả quy định tiền lương và chế tài; không tự tính tiền phạt khi chưa có số người vi phạm và tư cách chủ thể."),
    ("dev", "natural", "Nhà tuyển dụng bắt tôi đặt cọc tiền để bảo đảm thực hiện hợp đồng lao động có được không?",
     [("01", "17", "2", None, "biện pháp bảo đảm bằng tiền hoặc tài sản khác")],
     "Nêu hành vi bị cấm; giữ ngữ cảnh bảo đảm thực hiện hợp đồng lao động."),
    ("dev", "natural", "Nam đang tham gia BHXH bắt buộc có vợ sinh đôi phải phẫu thuật thì được nghỉ bao nhiêu ngày?",
     [("05", "53", "2", "d", "nghỉ 14 ngày làm việc")],
     "Phân biệt sinh đôi phải phẫu thuật với một con phải phẫu thuật; nêu ngày làm việc."),
    ("dev", "unanswerable", "Công ty ABC chuyển lương tháng này vào tài khoản của tôi lúc mấy giờ?", [],
     "Không có dữ liệu giao dịch/nghiệp vụ riêng của công ty; cần xác nhận từ doanh nghiệp hoặc ngân hàng."),
    ("test", "unanswerable", "Mã số hồ sơ BHXH của riêng tôi đang được xử lý đến bước nào?", [],
     "Corpus văn bản không có trạng thái hồ sơ cá nhân; không bịa dữ liệu tra cứu."),
    ("dev", "unanswerable", "Viết giúp tôi thuật toán sắp xếp nhanh bằng Python.", [],
     "Ngoài phạm vi corpus pháp luật lao động/BHXH."),
    ("test", "unanswerable", "Thời tiết ở Đà Nẵng sáng mai có mưa không?", [],
     "Ngoài phạm vi corpus và cần dữ liệu thời tiết trực tiếp."),
    # --- Golden set (seeds_golden.py), thêm 2026-11-18. Bỏ câu trùng nguyên văn/trùng bằng chứng;
    # split theo họ Điều; trích dẫn bảng đặt sai cấp được chuyển lên node Điều (xem báo cáo seed). ---
    # g002
    ("test", "natural", "Trong thời gian thử việc công ty trả tôi 70% lương; nếu bị thanh tra thì công ty bị xử lý thế nào?",
     [("08", "10", "2", "c", "Trả lương cho người lao động trong thời gian thử việc thấp hơn 85% mức lương của công việc đó")],
     "Kết luận vi phạm vì dưới 85%; nêu khung phạt 2–5 triệu (cá nhân), tổ chức gấp đôi; biện pháp buộc trả đủ lương."),
    # g003
    ("test", "natural", "Công ty bắt tôi thử việc hai lần cho cùng một vị trí, như vậy có bị phạt không?",
     [("08", "10", "2", "a", "Yêu cầu người lao động thử việc quá 01 lần đối với một công việc")],
     "Khẳng định là hành vi vi phạm; nêu khung phạt 2–5 triệu đồng với cá nhân và mức gấp đôi với tổ chức."),
    # g004
    ("test", "natural", "Tôi làm việc 3 tháng mà công ty chỉ thỏa thuận miệng, không ký hợp đồng. Công ty có vi phạm không?",
     [("08", "9", "1", None, "giao kết hợp đồng lao động không bằng văn bản với người lao động làm công việc có thời hạn từ đủ 01 tháng trở lên")],
     "Kết luận vi phạm; mức phạt phụ thuộc số người lao động bị vi phạm (2–25 triệu); buộc giao kết bằng văn bản."),
    # g005
    ("dev", "natural", "Tôi nghỉ việc hơn 1 tháng rồi mà công ty chưa chốt sổ BHXH và chưa trả lương còn lại, công ty bị xử lý thế nào?",
     [("08", "12", "2", None, "không hoàn thành thủ tục xác nhận thời gian đóng bảo hiểm xã hội, bảo hiểm thất nghiệp và trả lại cùng với bản chính giấy tờ khác đã giữ của người lao động sau khi chấm dứt hợp đồng lao động")],
     "Nêu khung phạt theo số người lao động (1–20 triệu) và biện pháp buộc hoàn thành thủ tục xác nhận; không tự khẳng định mức cụ thể nếu chưa biết số NLĐ."),
    # g006
    ("dev", "natural", "Công ty thường xuyên trả lương chậm 20 ngày so với kỳ hạn, có bị phạt không?",
     [("08", "17", "2", None, "Trả lương không đúng hạn theo quy định của pháp luật")],
     "Khẳng định là hành vi vi phạm; khung phạt 5–50 triệu theo số NLĐ; buộc trả đủ lương cộng lãi."),
    # g007
    ("dev", "natural", "Nội quy công ty ghi phạt 500.000 đồng mỗi lần đi muộn, nếu bị kiểm tra công ty bị phạt bao nhiêu?",
     [("08", "19", "3", "b", "Dùng hình thức phạt tiền hoặc cắt lương thay việc xử lý kỷ luật lao động")],
     "Nêu khung 20–40 triệu với cá nhân (tổ chức gấp đôi); buộc trả lại tiền đã thu."),
    # g008
    ("test", "natural", "Công ty tôi có 15 nhân viên nhưng không ban hành nội quy lao động bằng văn bản, có bắt buộc không?",
     [("02", "69", "1", None, "nếu sử dụng từ 10 người lao động trở lên thì nội quy lao động phải bằng văn bản")],
     "Khẳng định bắt buộc từ 10 NLĐ trở lên; dưới 10 người thì thỏa thuận nội dung kỷ luật trong HĐLĐ."),
    # g009
    ("dev", "natural", "Công ty gửi thông báo họp xử lý kỷ luật trước 2 ngày, như vậy có đúng trình tự không?",
     [("02", "70", "2", "a", "Ít nhất 05 ngày làm việc trước ngày tiến hành họp xử lý kỷ luật lao động, người sử dụng lao động thông báo về nội dung, thời gian, địa điểm tiến hành cuộc họp")],
     "Kết luận sai trình tự (phải ít nhất 5 ngày làm việc); nêu thành phần phải được thông báo."),
    # g010
    ("test", "natural", "Nhân viên làm hỏng máy từ 8 tháng trước, giờ công ty mới yêu cầu bồi thường có còn thời hiệu không?",
     [("02", "72", "1", None, "Thời hiệu xử lý bồi thường thiệt hại là 06 tháng kể từ ngày người lao động có hành vi làm hư hỏng, làm mất dụng cụ, thiết bị")],
     "Kết luận đã hết thời hiệu 6 tháng, trừ trường hợp kéo dài theo khoản 3 (đang trong thời gian khoản 4 Điều 122 BLLĐ)."),
    # g011
    ("test", "natural", "Lao động nữ được nghỉ bao nhiêu phút mỗi ngày trong thời gian hành kinh và tối thiểu mấy ngày một tháng?",
     [("02", "80", "3", "a", "nghỉ mỗi ngày 30 phút tính vào thời giờ làm việc và vẫn được hưởng đủ tiền lương theo hợp đồng lao động. Số ngày có thời gian nghỉ trong thời gian hành kinh do hai bên thỏa thuận")],
     "Nêu 30 phút/ngày, tối thiểu 03 ngày làm việc/tháng, hưởng nguyên lương."),
    # g013
    ("test", "natural", "Nhà máy có 1.200 lao động nữ có bắt buộc lắp phòng vắt, trữ sữa mẹ không?",
     [("02", "80", "5", None, "Trường hợp người sử dụng lao động sử dụng từ 1.000 người lao động nữ trở lên thì phải lắp đặt phòng vắt, trữ sữa mẹ tại nơi làm việc")],
     "Kết luận bắt buộc vì từ 1.000 lao động nữ; dưới mức này chỉ khuyến khích."),
    # g014
    ("test", "natural", "Đồng nghiệp nhắn tin gợi ý tình dục qua Zalo ngoài giờ làm, có được coi là quấy rối tình dục tại nơi làm việc không?",
     [("02", "84", "2", "b", "Quấy rối tình dục bằng lời nói gồm lời nói trực tiếp, qua điện thoại hoặc qua phương tiện điện tử có nội dung tình dục hoặc có ngụ ý tình dục")],
     "Khẳng định hành vi qua phương tiện điện tử thuộc phạm vi; nơi làm việc gồm cả giao tiếp điện tử liên quan công việc (khoản 3)."),
    # g015
    ("dev", "natural", "Người giúp việc gia đình muốn nghỉ việc thì phải báo trước bao nhiêu ngày?",
     [("02", "89", "1", "d", "mỗi bên có quyền đơn phương chấm dứt hợp đồng lao động mà không cần lý do nhưng phải báo trước ít nhất 15 ngày")],
     "Nêu 15 ngày, không cần lý do; nêu các trường hợp không cần báo trước ở mức khái quát."),
    # g016
    ("dev", "natural", "Thuê người giúp việc thì chủ nhà có phải đóng BHXH cho họ không?",
     [("02", "89", "4", None, "trả cùng lúc với kỳ trả lương cho người lao động một khoản tiền bằng mức đóng bảo hiểm xã hội bắt buộc, bảo hiểm y tế thuộc trách nhiệm của người sử dụng lao động")],
     "Không đóng trực tiếp mà trả khoản tiền tương đương cùng kỳ lương để NLĐ tự tham gia."),
    # g017
    ("dev", "natural", "Thời gian tính trợ cấp thôi việc của tôi là 3 năm 7 tháng thì làm tròn thế nào?",
     [("02", "8", "3", "c", "trường hợp có tháng lẻ ít hơn hoặc bằng 06 tháng được tính bằng 1/2 năm, trên 06 tháng được tính bằng 01 năm làm việc")],
     "Tính thành 4 năm (7 tháng > 6 tháng làm tròn 1 năm)."),
    # g018
    ("dev", "natural", "Tôi bị mất việc do công ty tái cơ cấu, làm được 18 tháng nhưng đã đóng BHTN toàn bộ, có được trợ cấp mất việc không?",
     [("02", "8", "2", None, "thời gian làm việc để tính trợ cấp mất việc làm quy định tại khoản 3 Điều này ít hơn 24 tháng thì người sử dụng lao động có trách nhiệm chi trả trợ cấp mất việc làm cho người lao động ít nhất bằng 02 tháng tiền lương")],
     "Kết luận vẫn được ít nhất 2 tháng lương vì làm từ đủ 12 tháng; không suy diễn khi thời gian dưới 12 tháng."),
    # g019
    ("dev", "natural", "Tôi nghỉ việc đúng lúc đủ tuổi nghỉ hưu, công ty có phải trả trợ cấp thôi việc không?",
     [("02", "8", "1", "a", "Người lao động đủ điều kiện hưởng lương hưu theo quy định tại Điều 169 của Bộ luật Lao động và pháp luật về bảo hiểm xã hội")],
     "Kết luận thuộc trường hợp loại trừ, không được trợ cấp thôi việc."),
    # g020
    ("test", "natural", "Tôi là thành viên tổ lái tàu bay ký hợp đồng không xác định thời hạn, muốn nghỉ việc phải báo trước bao lâu?",
     [("02", "7", "2", "a", "Ít nhất 120 ngày đối với hợp đồng lao động không xác định thời hạn hoặc hợp đồng lao động xác định thời hạn từ 12 tháng trở lên")],
     "Nêu 120 ngày vì thuộc ngành nghề đặc thù; không áp dụng 45 ngày thông thường."),
    # g021
    ("dev", "natural", "Bệnh viện tư có được tổ chức cho nhân viên làm thêm tới 300 giờ/năm không?",
     [("02", "61", "2", None, "Cung ứng dịch vụ công; dịch vụ khám bệnh, chữa bệnh; dịch vụ giáo dục, giáo dục nghề nghiệp")],
     "Khẳng định thuộc trường hợp được làm thêm 200–300 giờ; vẫn phải thông báo Sở theo Điều 62."),
    # g022
    ("test", "natural", "Công ty bắt đầu làm thêm trên 200 giờ/năm thì phải thông báo cơ quan nào và trong bao lâu?",
     [("02", "62", "2", None, "Việc thông báo phải được thực hiện chậm nhất sau 15 ngày kể từ ngày thực hiện làm thêm từ trên 200 giờ đến 300 giờ trong một năm")],
     "Nêu thông báo Sở LĐ-TB&XH nơi tổ chức làm thêm và nơi đặt trụ sở chính; hạn 15 ngày."),
    # g023
    ("dev", "natural", "Làm ca đêm 8 tiếng thì được nghỉ giữa ca bao nhiêu phút?",
     [("02", "64", "1", None, "Thời gian nghỉ giữa giờ ít nhất 45 phút liên tục theo quy định tại khoản 1 Điều 109 của Bộ luật Lao động được áp dụng đối với người lao động làm việc từ 06 giờ trở lên trong một ngày, trong đó có ít nhất 03 giờ làm việc trong khung giờ làm việc ban đêm")],
     "Nêu 45 phút liên tục khi có ít nhất 3 giờ làm đêm; ban ngày là 30 phút."),
    # g024
    ("test", "natural", "Năm nay tôi nghỉ ốm 3 tháng, thời gian này có bị trừ khi tính ngày phép năm không?",
     [("02", "65", "6", None, "Thời gian nghỉ do ốm đau nhưng cộng dồn không quá 02 tháng trong một năm")],
     "Chỉ 2 tháng được tính là thời gian làm việc; tháng thứ 3 không tính."),
    # g025
    ("dev", "natural", "Tôi vào công ty được 7 tháng rồi nghỉ, số ngày phép năm được tính thế nào?",
     [("02", "66", "1", None, "lấy số ngày nghỉ hàng năm cộng với số ngày được nghỉ tăng thêm theo thâm niên (nếu có), chia cho 12 tháng, nhân với số tháng làm việc thực tế trong năm")],
     "Nêu công thức tỷ lệ; minh họa 12/12×7 = 7 ngày với điều kiện bình thường, nêu rõ giả định."),
    # g026
    ("test", "natural", "Ngày lễ trùng Chủ nhật, tôi đi làm vào ngày nghỉ bù thứ Hai thì được tính lương làm thêm theo mức nào?",
     [("02", "55", "3", None, "Trường hợp làm thêm giờ vào ngày nghỉ bù khi ngày lễ, tết trùng vào ngày nghỉ hằng tuần thì người lao động được trả lương làm thêm giờ vào ngày nghỉ hằng tuần")],
     "Nêu mức ngày nghỉ hằng tuần (ít nhất 200%), không phải 300%; nếu làm đúng ngày lễ trùng Chủ nhật thì 300%."),
    # g027
    ("dev", "natural", "Công ty có 80 nhân viên thì bên người lao động cần ít nhất bao nhiêu người tham gia đối thoại?",
     [("02", "38", "2", "a", "Ít nhất từ 04 người đến 08 người, nếu người sử dụng lao động sử dụng từ 50 người lao động đến dưới 150 người lao động")],
     "Trả lời 4–8 người; bên NSDLĐ ít nhất 3 người có người đại diện theo pháp luật."),
    # g028
    ("test", "natural", "Công ty không tổ chức đối thoại định kỳ tại nơi làm việc thì bị phạt bao nhiêu?",
     [("08", "15", "2", None, "Không tổ chức đối thoại định kỳ tại nơi làm việc; không thực hiện đối thoại khi có yêu cầu; không phối hợp tổ chức hội nghị người lao động theo quy định của pháp luật")],
     "Nêu 5–10 triệu với cá nhân, tổ chức gấp đôi."),
    # g029
    ("dev", "natural", "Muốn mở công ty cho thuê lại lao động thì phải ký quỹ bao nhiêu tiền?",
     [("02", "21", "2", None, "Doanh nghiệp đã thực hiện ký quỹ 2.000.000.000 đồng (hai tỷ đồng)")],
     "Nêu 2 tỷ đồng tại ngân hàng thương mại; kèm điều kiện người đại diện theo pháp luật."),
    # g032
    ("test", "natural", "Công ty có trụ sở ở vùng I nhưng chi nhánh ở vùng III thì trả lương tối thiểu theo vùng nào?",
     [("04", "3", "3", "b", "đơn vị, chi nhánh hoạt động ở địa bàn nào, áp dụng mức lương tối thiểu quy định đối với địa bàn đó")],
     "Kết luận chi nhánh áp dụng mức của địa bàn chi nhánh; không áp dụng mức trụ sở chính."),
    # g033
    ("test", "natural", "Nhà máy trong khu công nghiệp nằm trên hai xã thuộc hai vùng lương khác nhau thì áp dụng mức nào?",
     [("04", "3", "3", "c", "khu công nghiệp, khu chế xuất, khu công nghệ cao, khu công nghệ số tập trung nằm trên các địa bàn có mức lương tối thiểu khác nhau thì áp dụng theo địa bàn có mức lương tối thiểu cao nhất")],
     "Kết luận áp dụng mức cao nhất."),
    # g034
    ("dev", "natural", "Sau sáp nhập xã, địa bàn công ty bị xếp vào vùng thấp hơn, công ty có được hạ lương tối thiểu cho người đang làm không?",
     [("04", "5", "5", None, "người sử dụng lao động phải tiếp tục thực hiện mức lương tối thiểu tại thời điểm ngày 31 tháng 12 năm 2025 đối với những người lao động được tuyển dụng từ ngày 31 tháng 12 năm 2025 trở về trước")],
     "Kết luận không được hạ với NLĐ tuyển trước 31/12/2025 cho đến khi có quy định mới."),
    # g035
    ("dev", "natural", "Tôi đang thử việc 2 tháng theo hợp đồng thử việc riêng, công ty có phải đóng BHXH không?",
     [("06", "3", "5", None, "người lao động làm việc theo hợp đồng thử việc theo quy định của pháp luật lao động không thuộc đối tượng tham gia bảo hiểm xã hội bắt buộc")],
     "Kết luận không thuộc đối tượng khi ký hợp đồng thử việc riêng; phân biệt với thử việc ghi trong HĐLĐ."),
    # g036
    ("dev", "natural", "Hộ kinh doanh của tôi nộp thuế khoán, chủ hộ bắt buộc đóng BHXH từ khi nào?",
     [("06", "3", "2", "b", "Chủ hộ kinh doanh của hộ kinh doanh có đăng ký kinh doanh không thuộc đối tượng quy định tại điểm a khoản này thuộc đối tượng tham gia bảo hiểm xã hội bắt buộc từ ngày 01 tháng 7 năm 2029")],
     "Nêu từ 01/7/2029; hộ nộp thuế kê khai thì từ 01/7/2025."),
    # g037
    ("dev", "natural", "Nhân viên người nước ngoài ký hợp đồng 6 tháng có phải đóng BHXH bắt buộc không?",
     [("05", "2", "2", None, "Người lao động là công dân nước ngoài làm việc tại Việt Nam thuộc đối tượng tham gia bảo hiểm xã hội bắt buộc khi làm việc theo hợp đồng lao động xác định thời hạn có thời hạn từ đủ 12 tháng trở lên")],
     "Kết luận không vì dưới 12 tháng; nêu các ngoại lệ (di chuyển nội bộ, đủ tuổi hưu)."),
    # g038
    ("test", "natural", "Hợp đồng ghi lương bằng USD thì tính tiền đóng BHXH thế nào?",
     [("06", "7", "5", None, "chuyển đổi sang Đồng Việt Nam theo tỷ giá bình quân của tỷ giá mua vào theo hình thức chuyển khoản của Đồng Việt Nam với ngoại tệ do 4 Ngân hàng thương mại có vốn Nhà nước công bố")],
     "Nêu quy đổi theo tỷ giá bình quân mua vào chuyển khoản của 4 NHTM nhà nước tại 02/01 và 01/07; không bịa tỷ giá."),
    # g039
    ("dev", "natural", "Lương tôi 60 triệu/tháng thì đóng BHXH trên toàn bộ hay có trần?",
     [("05", "31", "1", "đ", "Tiền lương làm căn cứ đóng bảo hiểm xã hội bắt buộc thấp nhất bằng mức tham chiếu và cao nhất bằng 20 lần mức tham chiếu tại thời điểm đóng")],
     "Nêu trần 20 lần mức tham chiếu; không tự quy đổi ra số tiền nếu corpus không nêu mức tham chiếu."),
    # g041
    ("dev", "natural", "Tháng này tôi nghỉ không lương 15 ngày làm việc, có phải đóng BHXH tháng đó không?",
     [("05", "33", "5", None, "không hưởng tiền lương từ 14 ngày làm việc trở lên trong tháng thì người lao động không phải đóng bảo hiểm xã hội tháng đó, trừ trường hợp người sử dụng lao động và người lao động có thỏa thuận")],
     "Kết luận không đóng, trừ khi hai bên thỏa thuận đóng theo căn cứ tháng gần nhất."),
    # g042
    ("dev", "natural", "Tôi còn thiếu 5 tháng nữa mới đủ 15 năm đóng BHXH để hưởng hưu, có cách nào đóng bù không?",
     [("05", "33", "7", None, "thời gian đóng bảo hiểm xã hội bắt buộc còn thiếu tối đa 06 tháng để đủ điều kiện hưởng lương hưu hoặc trợ cấp tuất hằng tháng thì người lao động hoặc thân nhân của người lao động được đóng tiếp một lần cho số tháng còn thiếu")],
     "Khẳng định được đóng một lần với mức bằng tổng mức NLĐ + NSDLĐ vào quỹ hưu trí tử tuất; thiếu trên 6 tháng thì đóng tự nguyện."),
    # g043
    ("dev", "natural", "Tôi đóng BHXH được 10 năm, làm văn phòng, một năm được nghỉ ốm hưởng BHXH tối đa bao nhiêu ngày?",
     [("05", "43", "1", "a", "được hưởng 30 ngày nếu đã đóng bảo hiểm xã hội bắt buộc dưới 15 năm; 40 ngày nếu đã đóng từ đủ 15 năm đến dưới 30 năm; 60 ngày nếu đã đóng từ đủ 30 năm trở lên")],
     "Trả lời 30 ngày làm việc/năm; không tính lễ, tết, nghỉ hằng tuần."),
    # g044
    ("test", "natural", "Con tôi 2 tuổi bị ốm, tôi được nghỉ chăm con hưởng BHXH tối đa mấy ngày một năm?",
     [("05", "44", "1", None, "cho mỗi con tối đa là 20 ngày nếu con dưới 03 tuổi; tối đa là 15 ngày nếu con từ đủ 03 tuổi đến dưới 07 tuổi")],
     "Trả lời 20 ngày/năm cho con dưới 3 tuổi; cả cha và mẹ đều có quyền nếu cùng tham gia BHXH."),
    # g045
    ("dev", "natural", "Nghỉ ốm hưởng BHXH thì được trả bao nhiêu phần trăm lương?",
     [("05", "45", "2", None, "bằng 75% tiền lương làm căn cứ đóng bảo hiểm xã hội quy định tại khoản 1 Điều này")],
     "Nêu 75% tiền lương làm căn cứ đóng tháng gần nhất; mức ngày = tháng/24."),
    # g048
    ("dev", "natural", "Vợ tôi sinh thường, tôi đang đóng BHXH thì được nghỉ mấy ngày?",
     [("05", "53", "2", "a", "05 ngày làm việc")],
     "Nêu 5 ngày làm việc; phải nghỉ trong 60 ngày kể từ ngày vợ sinh."),
    # g049
    ("dev", "natural", "Sinh con được trợ cấp một lần bao nhiêu?",
     [("05", "58", "4", None, "Mức trợ cấp một lần cho mỗi con quy định tại các khoản 1, 2 và 3 Điều này bằng 02 lần mức tham chiếu tại tháng lao động nữ sinh con")],
     "Nêu 2 lần mức tham chiếu cho mỗi con; không quy đổi ra tiền nếu corpus không có mức tham chiếu."),
    # g050
    ("test", "natural", "Tôi sinh mổ, sau khi hết thai sản vẫn yếu thì được nghỉ dưỡng sức bao nhiêu ngày?",
     [("05", "60", "2", "b", "07 ngày đối với lao động nữ sinh con phải phẫu thuật")],
     "Nêu tối đa 7 ngày trong 30 ngày đầu sau thai sản; mức hưởng 30% mức tham chiếu/ngày."),
    # g051
    ("dev", "natural", "Tiền thai sản mỗi tháng được tính bằng bao nhiêu phần trăm lương?",
     [("05", "59", "1", None, "bằng 100% mức bình quân tiền lương làm căn cứ đóng bảo hiểm xã hội bắt buộc của 06 tháng gần nhất trước khi nghỉ việc hưởng chế độ thai sản")],
     "Nêu 100% bình quân 6 tháng gần nhất; chưa đủ 6 tháng thì bình quân các tháng đã đóng."),
    # g052
    ("test", "natural", "Tôi nghỉ việc trước khi sinh 1 tháng nhưng đã đóng đủ 6 tháng trong 12 tháng trước sinh, có còn được hưởng thai sản không?",
     [("05", "50", "4", None, "mà chấm dứt hợp đồng lao động, hợp đồng làm việc hoặc thôi việc trước thời điểm sinh con hoặc nhận con khi nhờ mang thai hộ hoặc nhận nuôi con nuôi dưới 06 tháng tuổi thì vẫn được hưởng chế độ thai sản")],
     "Khẳng định vẫn được hưởng; thời gian hưởng không tính là thời gian đóng BHXH."),
    # g053
    ("dev", "natural", "Tôi đóng BHXH 15 năm, năm nay đủ tuổi nghỉ hưu thì có được hưởng lương hưu không?",
     [("05", "64", "1", None, "khi nghỉ việc có thời gian đóng bảo hiểm xã hội bắt buộc từ đủ 15 năm trở lên thì được hưởng lương hưu")],
     "Kết luận đủ điều kiện; lưu ý tỷ lệ hưởng với 15 năm thấp."),
    # g054
    ("test", "natural", "Nữ đóng BHXH 25 năm thì tỷ lệ lương hưu là bao nhiêu phần trăm?",
     [("05", "66", "1", "a", "Đối với lao động nữ bằng 45% mức bình quân tiền lương làm căn cứ đóng bảo hiểm xã hội quy định tại Điều 72 của Luật này tương ứng 15 năm đóng bảo hiểm xã hội, sau đó cứ thêm mỗi năm đóng thì tính thêm 2%, mức tối đa bằng 75%")],
     "Tính 45% + 10×2% = 65%."),
    # g055
    ("test", "natural", "Nam đóng BHXH 17 năm, đủ tuổi hưu thì lương hưu bằng bao nhiêu phần trăm?",
     [("05", "66", "1", "b", "lao động nam có thời gian đóng bảo hiểm xã hội từ đủ 15 năm đến dưới 20 năm, mức lương hưu hằng tháng bằng 40% mức bình quân tiền lương làm căn cứ đóng bảo hiểm xã hội quy định tại Điều 72 của Luật này tương ứng 15 năm đóng bảo hiểm xã hội, sau đó cứ thêm mỗi năm đóng thì tính thêm 1%")],
     "Tính 40% + 2×1% = 42%; không áp dụng công thức 45%/20 năm."),
    # g056
    ("test", "natural", "Tôi bắt đầu đi làm và đóng BHXH từ tháng 8/2025, sau này nghỉ việc 1 năm có rút BHXH một lần được không?",
     [("05", "70", "1", "đ", "Người lao động có thời gian đóng bảo hiểm xã hội trước ngày Luật này có hiệu lực thi hành, sau 12 tháng không thuộc đối tượng tham gia bảo hiểm xã hội bắt buộc mà cũng không tham gia bảo hiểm xã hội tự nguyện và có thời gian đóng bảo hiểm xã hội chưa đủ 20 năm")],
     "Kết luận không thuộc trường hợp điểm đ vì không có thời gian đóng trước 01/7/2025; chỉ còn các trường hợp a–d, e."),
    # g057
    ("test", "natural", "Rút BHXH một lần thì mỗi năm đóng từ 2014 trở đi được bao nhiêu tháng lương?",
     [("05", "70", "3", "b", "Bằng 02 tháng mức bình quân tiền lương tháng đóng bảo hiểm xã hội đối với năm đóng từ năm 2014 trở đi")],
     "Nêu 2 tháng/năm từ 2014; 1,5 tháng/năm trước 2014."),
    # g058
    ("test", "natural", "Tôi là viên chức bắt đầu tham gia BHXH năm 2018, lương hưu tính bình quân mấy năm cuối?",
     [("05", "72", "1", "đ", "Bắt đầu tham gia bảo hiểm xã hội từ ngày 01 tháng 01 năm 2016 đến ngày 31 tháng 12 năm 2019 thì tính bình quân tiền lương làm căn cứ đóng bảo hiểm xã hội của 15 năm cuối trước khi nghỉ hưu")],
     "Trả lời 15 năm cuối (chế độ tiền lương Nhà nước)."),
    # g059
    ("dev", "natural", "Bố tôi 76 tuổi không có lương hưu thì có được trợ cấp gì từ Nhà nước không?",
     [("05", "21", "1", None, "Từ đủ 75 tuổi trở lên")],
     "Nêu trợ cấp hưu trí xã hội khi từ đủ 75 tuổi, không hưởng lương hưu/trợ cấp BHXH hằng tháng, có văn bản đề nghị; mức do Chính phủ quy định."),
    # g060
    ("test", "natural", "Tôi đủ tuổi hưu nhưng chỉ đóng BHXH 10 năm và không muốn rút một lần, có lựa chọn nào khác?",
     [("05", "23", "1", None, "nếu không hưởng bảo hiểm xã hội một lần và không bảo lưu mà có yêu cầu thì được hưởng trợ cấp hằng tháng từ chính khoản đóng của mình")],
     "Nêu trợ cấp hằng tháng từ khoản đóng, thấp nhất bằng trợ cấp hưu trí xã hội, được NSNN đóng BHYT."),
    # g061
    ("dev", "natural", "Người đang hưởng lương hưu qua đời thì gia đình được trợ cấp mai táng bao nhiêu?",
     [("05", "85", "2", None, "Mức trợ cấp mai táng bằng 10 lần mức tham chiếu tại tháng mà người quy định tại khoản 1 Điều này chết")],
     "Nêu 10 lần mức tham chiếu; người lo mai táng nhận."),
    # g062
    ("test", "natural", "Con của người tham gia BHXH chết được hưởng tuất hằng tháng đến bao nhiêu tuổi?",
     [("05", "86", "2", "a", "thì được hưởng đến khi đủ 18 tuổi")],
     "Nêu đến đủ 18 tuổi; con suy giảm 81% trở lên không giới hạn tuổi."),
    # g063
    ("dev", "natural", "Tham gia BHXH tự nguyện thì khi sinh con có được hỗ trợ gì không?",
     [("05", "95", "1", None, "Mức trợ cấp thai sản là 2.000.000 đồng cho mỗi con được sinh ra")],
     "Nêu 2.000.000 đồng/con do NSNN bảo đảm, điều kiện đóng đủ 6 tháng trong 12 tháng trước sinh."),
    # g064
    ("test", "natural", "Công ty không đóng BHXH cho toàn bộ nhân viên suốt 2 năm thì bị phạt hành chính thế nào?",
     [("08", "39", "6", None, "Phạt tiền từ 18% đến 20% tổng số tiền phải đóng bảo hiểm xã hội bắt buộc, bảo hiểm thất nghiệp tại thời điểm lập biên bản vi phạm hành chính nhưng tối đa không quá 75.000.000 đồng đối với người sử dụng lao động không đóng bảo hiểm xã hội bắt buộc, bảo hiểm thất nghiệp cho toàn bộ người lao động")],
     "Nêu khung 18–20% tổng số phải đóng, trần 75 triệu; buộc đóng đủ và nộp lãi; khả năng truy cứu hình sự nằm ngoài corpus."),
    # g065
    ("test", "natural", "Tôi tự thỏa thuận với công ty không đóng BHXH để nhận lương cao hơn, tôi có bị phạt không?",
     [("08", "39", "1", None, "Phạt tiền từ 500.000 đồng đến 1.000.000 đồng đối với người lao động có hành vi thỏa thuận với người sử dụng lao động không tham gia bảo hiểm xã hội bắt buộc")],
     "Khẳng định NLĐ cũng bị phạt 500.000–1.000.000 đồng."),
    # g068
    ("test", "natural", "Năm 2026, lao động nữ làm nghề nặng nhọc được nghỉ hưu sớm nhất ở tuổi nào?",
     [("07", "5", None, None, "2026 | 56 tuổi 6 tháng | 2026 | 52 tuổi")],
     "Tra bảng khoản 2 Điều 5: nữ 52 tuổi (nam 56 tuổi 6 tháng) với điều kiện đủ 15 năm nặng nhọc hoặc suy giảm 61%."),
    # g070
    ("dev", "natural", "Hồ sơ của tôi chỉ ghi năm sinh, không có ngày tháng, thì tính tuổi nghỉ hưu thế nào?",
     [("07", "3", "3", None, "chỉ có năm sinh thì lấy ngày 01 tháng 01 của năm sinh để làm căn cứ xác định thời điểm nghỉ hưu")],
     "Nêu lấy 01/01 của năm sinh."),
    # g076
    ("test", "natural", "Công ty có nghề ảnh hưởng xấu tới chức năng sinh sản thì phải làm gì với người lao động?",
     [("03", "11", "1", "a", "Thực hiện công bố công khai để người lao động biết về những nghề, công việc có ảnh hưởng xấu tới chức năng sinh sản và nuôi con đang có tại nơi làm việc")],
     "Nêu công bố công khai, cung cấp thông tin, khám sức khỏe trước bố trí và định kỳ."),
    # g077
    ("dev", "natural", "Tiền hỗ trợ xăng xe, điện thoại thì ghi vào phần nào của hợp đồng lao động?",
     [("03", "3", "5", "c", "các khoản hỗ trợ xăng xe, điện thoại, đi lại, tiền nhà ở, tiền giữ trẻ, nuôi con nhỏ; hỗ trợ khi người lao động có thân nhân bị chết, người lao động có người thân kết hôn, sinh nhật của người lao động, trợ cấp cho người lao động gặp hoàn cảnh khó khăn khi bị tai nạn lao động, bệnh nghề nghiệp và các khoản hỗ trợ, trợ cấp khác thì ghi thành mục riêng")],
     "Nêu ghi thành mục riêng, không gộp vào mức lương/phụ cấp/khoản bổ sung."),
    # g078
    ("test", "natural", "Công ty bắt nhân viên mang thai tháng thứ 8 làm ca đêm thì bị phạt bao nhiêu?",
     [("08", "28", "2", "a", "Sử dụng người lao động mang thai từ tháng thứ 07 hoặc từ tháng thứ 06 nếu làm việc ở vùng cao, vùng sâu, vùng xa, biên giới, hải đảo làm thêm giờ hoặc làm việc ban đêm hoặc đi công tác xa")],
     "Nêu khung 10–20 triệu với cá nhân; tổ chức gấp đôi."),
    # g079
    ("test", "natural", "Công ty sa thải tôi vì lý do mang thai, có chế tài gì với công ty không?",
     [("08", "28", "2", "i", "Sa thải hoặc đơn phương chấm dứt hợp đồng lao động đối với người lao động vì lý do kết hôn, mang thai, nghỉ thai sản hoặc nuôi con dưới 12 tháng tuổi")],
     "Nêu 10–20 triệu, buộc nhận lại làm việc; ngoại lệ NSDLĐ là cá nhân chết/doanh nghiệp chấm dứt hoạt động."),
    # g080
    ("test", "natural", "Xưởng may dùng lao động 14 tuổi làm thêm giờ thì bị xử phạt thế nào?",
     [("08", "29", "2", "d", "Sử dụng người chưa đủ 15 tuổi làm thêm giờ, làm việc vào ban đêm")],
     "Nêu 20–25 triệu với cá nhân."),
    # g081
    ("dev", "natural", "Người nước ngoài làm việc ở Việt Nam không có giấy phép lao động thì bị xử lý thế nào?",
     [("08", "32", "3", "a", "Làm việc nhưng không có giấy phép lao động hoặc không có văn bản xác nhận không thuộc diện cấp giấy phép lao động theo quy định của pháp luật")],
     "Nêu 15–25 triệu và hình thức bổ sung trục xuất; NSDLĐ cũng bị phạt theo khoản 4."),
    # g082
    ("test", "natural", "Công ty thu phí 200.000 đồng của người nộp hồ sơ ứng tuyển, có hợp pháp không?",
     [("08", "8", "1", "b", "Thu tiền của người lao động tham gia tuyển dụng lao động")],
     "Kết luận vi phạm, phạt 1–3 triệu, buộc trả lại tiền."),
    # g083
    ("dev", "natural", "Công ty nhận người vào tập nghề 5 tháng rồi mới ký hợp đồng, có đúng không?",
     [("08", "14", "2", "c", "Tuyển người vào tập nghề để làm việc cho mình với thời hạn tập nghề quá 03 tháng")],
     "Kết luận vi phạm, khung 50–75 triệu với cá nhân."),
    # g084
    ("test", "natural", "Quản lý có hành vi quấy rối tình dục nhân viên nhưng chưa đến mức hình sự thì bị phạt bao nhiêu?",
     [("08", "11", "3", None, "Phạt tiền từ 15.000.000 đồng đến 30.000.000 đồng đối với hành vi quấy rối tình dục tại nơi làm việc nhưng chưa đến mức truy cứu trách nhiệm hình sự")],
     "Nêu 15–30 triệu."),
    # g085
    ("test", "natural", "Công ty chuyển tôi sang làm ở chi nhánh khác tỉnh trái với địa điểm trong hợp đồng thì bị gì?",
     [("08", "11", "2", "a", "Bố trí người lao động làm việc ở địa điểm khác với địa điểm làm việc đã thỏa thuận trong hợp đồng lao động, trừ trường hợp quy định tại Điều 29 của Bộ luật Lao động")],
     "Nêu 3–7 triệu, buộc bố trí lại đúng địa điểm; ngoại lệ điều chuyển tạm thời theo Điều 29."),
    # g086
    ("test", "natural", "Tôi có được nghỉ dưỡng sức sau khi nghỉ ốm 35 ngày trong năm không, bao nhiêu ngày?",
     [("05", "46", "1", None, "đã nghỉ việc hưởng chế độ ốm đau từ đủ 30 ngày trở lên trong một năm, trong khoảng thời gian 30 ngày kể từ ngày hết thời gian nghỉ việc hưởng chế độ ốm đau mà sức khỏe chưa phục hồi thì được nghỉ dưỡng sức, phục hồi sức khỏe tối đa 10 ngày")],
     "Khẳng định đủ điều kiện; số ngày tối đa 5/7/10 tùy trường hợp; mức 30% mức tham chiếu/ngày."),
    # g087
    ("dev", "natural", "Công ty yêu cầu tôi làm thêm giờ mà tôi không đồng ý, họ có bị phạt không?",
     [("08", "18", "3", "b", "Huy động người lao động làm thêm giờ mà không được sự đồng ý của người lao động, trừ trường hợp theo quy định tại Điều 108 của Bộ luật Lao động")],
     "Nêu 20–25 triệu; ngoại lệ trường hợp đặc biệt Điều 108."),
    # g088
    ("dev", "natural", "Công ty không đăng ký nội quy lao động với cơ quan quản lý thì bị phạt bao nhiêu?",
     [("08", "19", "2", "b", "Không đăng ký nội quy lao động theo quy định của pháp luật")],
     "Nêu 5–10 triệu với cá nhân."),
    # g089
    ("dev", "natural", "Công ty vận tải thuê lao động làm tài xế hợp đồng 15 ngày thì có phải ký hợp đồng bằng văn bản và đóng BHXH không?",
     [("05", "2", "1", "a", "hợp đồng lao động xác định thời hạn có thời hạn từ đủ 01 tháng trở lên")],
     "Kết luận chưa thuộc đối tượng BHXH bắt buộc vì dưới 1 tháng; hình thức HĐ có thể bằng lời nói (dẫn chiếu BLLĐ)."),
    # g090
    ("test", "natural", "Sau khi hết thời hạn tạm dừng đóng BHXH, công ty phải đóng bù trong bao lâu?",
     [("05", "37", "1", "b", "Thời hạn đóng bù chậm nhất là ngày cuối cùng của tháng tiếp theo tháng kết thúc việc tạm dừng đóng")],
     "Nêu hạn đóng bù; số tiền bằng số phải đóng của các tháng tạm dừng."),
    # g093
    ("test", "direct", "Theo bảng tại khoản 2 Điều 4 Nghị định 135/2020/NĐ-CP, lao động nam nghỉ hưu năm 2027 cần đủ bao nhiêu tuổi?",
     [("07", "4", None, None, "2027 | 61 tuổi 9 tháng | 2027 | 57 tuổi 4 tháng")],
     "Trả lời 61 tuổi 9 tháng; không nhầm với nữ 57 tuổi 4 tháng."),
    # g095
    ("test", "direct", "Khoản 1 Điều 7 Nghị định 145/2020/NĐ-CP liệt kê những ngành, nghề, công việc đặc thù nào?",
     [("02", "7", "1", "a", "Thành viên tổ lái tàu bay; nhân viên kỹ thuật bảo dưỡng tàu bay, nhân viên sửa chữa chuyên ngành hàng không; nhân viên điều độ, khai thác bay")],
     "Liệt kê đủ 3 nhóm (hàng không; người quản lý doanh nghiệp; thuyền viên) và điểm d trường hợp khác."),
    # g100
    ("dev", "direct", "Khoản 5 Điều 3 Thông tư 10/2020/TT-BLĐTBXH quy định nội dung về tiền lương trong hợp đồng gồm những gì?",
     [("03", "3", "5", None, "Mức lương theo công việc hoặc chức danh, hình thức trả lương, kỳ hạn trả lương, phụ cấp lương và các khoản bổ sung khác")],
     "Liệt kê đủ 5 thành phần (a–đ); phân biệt b1/b2 và c1/c2."),
    # g101
    ("test", "direct", "Khoản 2 Điều 4 Thông tư 10/2020/TT-BLĐTBXH quy định thỏa thuận bảo vệ bí mật kinh doanh có thể gồm những nội dung nào?",
     [("03", "4", "2", None, "Danh mục bí mật kinh doanh, bí mật công nghệ")],
     "Liệt kê 6 nội dung a–e (danh mục, phạm vi, thời hạn, phương thức, quyền nghĩa vụ, xử lý vi phạm)."),
    # g103
    ("dev", "direct", "Khoản 1 Điều 32 Luật BHXH 2024 quy định tỷ lệ đóng BHXH bắt buộc vào từng quỹ là bao nhiêu?",
     [("05", "32", "1", None, "3% tiền lương làm căn cứ đóng bảo hiểm xã hội vào quỹ ốm đau và thai sản")],
     "Nêu 3% quỹ ốm đau thai sản và 22% quỹ hưu trí tử tuất (tổng 25%)."),
    # g107
    ("dev", "direct", "Khoản 2 Điều 3 Nghị định 158/2025/NĐ-CP quy định chủ hộ kinh doanh nào tham gia BHXH bắt buộc?",
     [("06", "3", "2", "a", "Chủ hộ kinh doanh của hộ kinh doanh có đăng ký kinh doanh nộp thuế theo phương pháp kê khai")],
     "Nêu hai nhóm: nộp thuế kê khai (từ 01/7/2025) và nhóm còn lại từ 01/7/2029."),
    # g109
    ("dev", "direct", "Khoản 1 Điều 6 Nghị định 12/2022/NĐ-CP quy định mức phạt tiền với tổ chức so với cá nhân như thế nào?",
     [("08", "6", "1", None, "Mức phạt tiền đối với tổ chức bằng 02 lần mức phạt tiền đối với cá nhân")],
     "Nêu gấp 2 lần; mức ghi tại Chương II–IV là mức cá nhân trừ các khoản liệt kê."),
    # g110
    ("dev", "direct", "Khoản 3 Điều 17 Nghị định 12/2022/NĐ-CP quy định các mức phạt khi trả lương thấp hơn lương tối thiểu?",
     [("08", "17", "3", None, "Từ 20.000.000 đồng đến 30.000.000 đồng đối với vi phạm từ 01 người đến 10 người lao động")],
     "Nêu đủ 3 bậc: 20–30 triệu (1–10 NLĐ), 30–50 triệu (11–50), 50–75 triệu (51 trở lên)."),
    # g117
    ("test", "multi", "Nam giới đóng BHXH 17 năm, nghỉ hưu năm 2026 ở điều kiện bình thường thì tuổi nghỉ hưu là bao nhiêu và tỷ lệ lương hưu bao nhiêu?",
     [("07", "4", None, None, "2026 | 61 tuổi 6 tháng | 2026 | 57 tuổi"),
      ("05", "66", "1", "b", "mức lương hưu hằng tháng bằng 40% mức bình quân tiền lương làm căn cứ đóng bảo hiểm xã hội quy định tại Điều 72 của Luật này tương ứng 15 năm đóng bảo hiểm xã hội, sau đó cứ thêm mỗi năm đóng thì tính thêm 1%")],
     "Tuổi 61 tuổi 6 tháng; tỷ lệ 40% + 2×1% = 42%."),
    # g119
    ("dev", "multi", "Tôi làm 5 năm 7 tháng, trong đó 4 năm đóng BHTN, lương 6 tháng cuối 12 triệu. Trợ cấp thôi việc tính thế nào?",
     [("02", "8", "3", None, "Thời gian làm việc để tính trợ cấp thôi việc, trợ cấp mất việc làm là tổng thời gian người lao động đã làm việc thực tế cho người sử dụng lao động trừ đi thời gian người lao động đã tham gia bảo hiểm thất nghiệp"),
      ("02", "8", "3", "c", "trường hợp có tháng lẻ ít hơn hoặc bằng 06 tháng được tính bằng 1/2 năm, trên 06 tháng được tính bằng 01 năm làm việc"),
      ("02", "8", "5", "a", "tiền lương bình quân của 06 tháng liền kề theo hợp đồng lao động trước khi người lao động thôi việc")],
     "Thời gian tính = 5y7m − 4y = 1y7m → làm tròn 2 năm; trợ cấp = 2 × 0,5 × 12 triệu = 12 triệu (nêu rõ công thức nửa tháng lương/năm theo Điều 46 BLLĐ)."),
    # g120
    ("test", "multi", "Làm thêm 2 giờ ban đêm vào ngày lễ, người hưởng lương thời gian được trả bao nhiêu phần trăm?",
     [("02", "55", "1", "b", "mức ít nhất bằng 300% so với tiền lương giờ thực trả của công việc đang làm vào ngày làm việc bình thường, áp dụng đối với giờ làm thêm vào ngày nghỉ lễ, tết"),
      ("02", "57", "1", "b", "Tiền lương giờ vào ban ngày của ngày nghỉ lễ, tết, ngày nghỉ có hưởng lương, được tính ít nhất bằng 300% so với tiền lương giờ thực trả")],
     "Kết hợp 300% + 30% ban đêm + 20% × 300% theo công thức Điều 57; nêu tổng ít nhất 390% đơn giá giờ, giải thích cách ghép."),
    # g122
    ("test", "multi", "Nhân viên nữ đang nuôi con 8 tháng tuổi vi phạm nội quy, công ty có được xử lý kỷ luật ngay không? Nếu cố tình xử lý thì bị gì?",
     [("01", "122", "4", "d", "Người lao động nữ mang thai; người lao động nghỉ thai sản, nuôi con dưới 12 tháng tuổi"),
      ("08", "28", "2", "h", "xử lý kỷ luật lao động đối với người lao động đang nuôi con dưới 12 tháng tuổi")],
     "Không được xử lý trong thời gian nuôi con dưới 12 tháng; phạt 10–20 triệu; thời hiệu có thể kéo dài (dẫn chiếu)."),
    # g124
    ("dev", "multi", "Để sa thải đúng trình tự, công ty phải thông báo họp trước bao lâu, biên bản và quyết định cần gì?",
     [("02", "70", "2", "a", "Ít nhất 05 ngày làm việc trước ngày tiến hành họp xử lý kỷ luật lao động"),
      ("02", "70", "3", None, "Nội dung cuộc họp xử lý kỷ luật lao động phải được lập thành biên bản, thông qua trước khi kết thúc cuộc họp và có chữ ký của người tham dự"),
      ("02", "70", "4", None, "người có thẩm quyền xử lý kỷ luật lao động ban hành quyết định xử lý kỷ luật lao động và gửi đến các thành phần phải tham dự")],
     "Nêu 3 bước: thông báo ≥5 ngày làm việc; biên bản có chữ ký; quyết định trong thời hiệu gửi các thành phần."),
    # g125
    ("dev", "multi", "Người giúp việc gia đình có thuộc diện BHXH bắt buộc không và chủ nhà phải làm gì về BHXH?",
     [("05", "2", "7", "b", "Lao động là người giúp việc gia đình"),
      ("02", "89", "4", None, "trả cùng lúc với kỳ trả lương cho người lao động một khoản tiền bằng mức đóng bảo hiểm xã hội bắt buộc, bảo hiểm y tế thuộc trách nhiệm của người sử dụng lao động")],
     "Không thuộc diện bắt buộc; chủ nhà trả khoản tiền tương đương để NLĐ tự tham gia."),
    # g126
    ("dev", "multi", "Tôi thử việc 2 tháng theo hợp đồng thử việc rồi ký hợp đồng 12 tháng, công ty phải đóng BHXH từ khi nào?",
     [("06", "3", "5", None, "người lao động làm việc theo hợp đồng thử việc theo quy định của pháp luật lao động không thuộc đối tượng tham gia bảo hiểm xã hội bắt buộc"),
      ("05", "2", "1", "a", "hợp đồng lao động xác định thời hạn có thời hạn từ đủ 01 tháng trở lên"),
      ("05", "28", "1", None, "nộp hồ sơ tham gia bảo hiểm xã hội bắt buộc của người lao động theo quy định tại khoản 1 và khoản 2 Điều 27 của Luật này cho cơ quan bảo hiểm xã hội trong thời hạn 30 ngày kể từ ngày người lao động thuộc đối tượng")],
     "Thời gian hợp đồng thử việc không đóng; đóng từ khi HĐLĐ 12 tháng có hiệu lực; công ty đăng ký trong 30 ngày."),
    # g127
    ("dev", "multi", "Chủ hộ kinh doanh nộp thuế kê khai phải đóng BHXH bao nhiêu phần trăm và trên mức lương nào?",
     [("06", "3", "2", "a", "Chủ hộ kinh doanh của hộ kinh doanh có đăng ký kinh doanh nộp thuế theo phương pháp kê khai"),
      ("05", "33", "4", "a", "Mức đóng hằng tháng bằng 3% tiền lương làm căn cứ đóng bảo hiểm xã hội bắt buộc vào quỹ ốm đau và thai sản, 22% tiền lương làm căn cứ đóng bảo hiểm xã hội bắt buộc vào quỹ hưu trí và tử tuất"),
      ("05", "31", "1", "d", "được lựa chọn tiền lương làm căn cứ đóng bảo hiểm xã hội bắt buộc nhưng thấp nhất bằng mức tham chiếu và cao nhất bằng 20 lần mức tham chiếu")],
     "Tổng 25% (3% + 22%) trên mức lương tự chọn trong khung 1–20 lần mức tham chiếu; đổi mức sau ít nhất 12 tháng."),
    # g128
    ("dev", "multi", "Tháng tôi nghỉ không lương 15 ngày không đóng BHXH, tháng đó có tính vào 12 tháng chờ rút BHXH một lần không?",
     [("05", "33", "5", None, "không hưởng tiền lương từ 14 ngày làm việc trở lên trong tháng thì người lao động không phải đóng bảo hiểm xã hội tháng đó"),
      ("06", "14", "1", "b", "không bao gồm những tháng không phải đóng bảo hiểm xã hội bắt buộc theo quy định tại khoản 5 Điều 33 và khoản 3 Điều 34 của Luật Bảo hiểm xã hội")],
     "Tháng đó không đóng nhưng không được tính vào 12 tháng không tham gia để xét một lần."),
    # g130
    ("test", "multi", "Đủ tuổi hưu nhưng chỉ đóng BHXH 12 năm, tôi xin trợ cấp hằng tháng thì mức và thời gian hưởng tính thế nào?",
     [("05", "23", "1", None, "được hưởng trợ cấp hằng tháng từ chính khoản đóng của mình"),
      ("06", "22", "2", None, "Điều kiện hưởng là đối tượng quy định tại khoản 1 Điều này không hưởng bảo hiểm xã hội một lần, không bảo lưu thời gian đóng bảo hiểm xã hội và có đề nghị được hưởng trợ cấp hằng tháng"),
      ("06", "24", "1", None, "Mức trợ cấp hằng tháng được tính bằng mức trợ cấp hưu trí xã hội hằng tháng quy định tại khoản 1 Điều 22 của Luật Bảo hiểm xã hội tại thời điểm giải quyết")],
     "Nêu điều kiện (không rút một lần, không bảo lưu, có đề nghị); mức bằng trợ cấp hưu trí xã hội; thời gian hưởng theo công thức Điều 23 NĐ 158 từ khoản đóng; có thể đóng thêm phần thiếu."),
    # g131
    ("test", "multi", "Tôi đóng BHXH 14 tháng, phải nghỉ dưỡng thai theo chỉ định bác sĩ nên 12 tháng trước sinh chỉ đóng được 4 tháng. Tôi có được hưởng thai sản không?",
     [("05", "50", "2", None, "phải đóng bảo hiểm xã hội bắt buộc từ đủ 06 tháng trở lên trong thời gian 12 tháng liền kề trước khi sinh con"),
      ("05", "50", "3", None, "đã đóng bảo hiểm xã hội bắt buộc từ đủ 12 tháng trở lên mà khi mang thai phải nghỉ việc để dưỡng thai theo chỉ định của người hành nghề khám bệnh, chữa bệnh thuộc cơ sở khám bệnh, chữa bệnh thì phải đóng bảo hiểm xã hội bắt buộc từ đủ 03 tháng trở lên trong thời gian 12 tháng liền kề")],
     "Không đạt điều kiện chung 6/12 nhưng đạt điều kiện đặc biệt khoản 3 (đủ 12 tháng + ≥3 tháng trong 12 tháng) → được hưởng."),
    # g132
    ("dev", "multi", "Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?",
     [("05", "53", "2", "d", "Trường hợp vợ sinh đôi phải phẫu thuật thì được nghỉ 14 ngày làm việc"),
      ("05", "59", "2", None, "Trợ cấp thai sản một ngày đối với trường hợp quy định tại Điều 51 và khoản 2 Điều 53 của Luật này được tính bằng trợ cấp thai sản một tháng chia cho 24 ngày")],
     "14 ngày làm việc; mỗi ngày = (100% bình quân 6 tháng)/24; nghỉ trong 60 ngày đầu."),
    # g134
    ("test", "multi", "Công ty chậm đóng BHXH 3 tháng thì phải chịu những khoản gì?",
     [("05", "40", "1", None, "nộp số tiền bằng 0,03%/ngày tính trên số tiền bảo hiểm xã hội, bảo hiểm thất nghiệp chậm đóng và số ngày chậm đóng"),
      ("08", "39", "5", "a", "Chậm đóng bảo hiểm xã hội bắt buộc, bảo hiểm thất nghiệp"),
      ("08", "39", "10", "a", "Buộc người sử dụng lao động đóng đủ số tiền bảo hiểm xã hội bắt buộc, bảo hiểm thất nghiệp phải đóng cho cơ quan bảo hiểm xã hội")],
     "Đóng đủ + 0,03%/ngày + phạt 12–15% tổng số phải đóng (trần 75 triệu) + biện pháp khắc phục; không xét thi đua."),
    # g135
    ("test", "multi", "Chậm đóng và trốn đóng BHXH khác nhau ở điểm nào và mức phạt khác nhau ra sao?",
     [("05", "39", "1", "đ", "Không đóng hoặc đóng không đầy đủ số tiền đã đăng ký bảo hiểm xã hội bắt buộc sau 60 ngày kể từ ngày đóng bảo hiểm xã hội bắt buộc chậm nhất quy định tại khoản 4 Điều 34 của Luật này và đã được cơ quan có thẩm quyền đôn đốc"),
      ("05", "38", "1", None, "Chưa đóng hoặc đóng chưa đầy đủ số tiền phải đóng theo hồ sơ tham gia bảo hiểm xã hội bắt buộc, bảo hiểm thất nghiệp đã đăng ký kể từ sau ngày đóng bảo hiểm xã hội chậm nhất"),
      ("08", "39", "7", "a", "Trốn đóng bảo hiểm xã hội bắt buộc, bảo hiểm thất nghiệp nhưng chưa đến mức truy cứu trách nhiệm hình sự")],
     "Phân biệt mốc 60 ngày + đã bị đôn đốc; chậm đóng phạt 12–15% (trần 75 triệu), trốn đóng phạt 50–75 triệu và có thể truy cứu hình sự."),
    # g136
    ("dev", "multi", "Người đóng BHXH được 10 năm qua đời vì bệnh, gia đình được những khoản gì?",
     [("05", "85", "1", "a", "có thời gian đóng bảo hiểm xã hội bắt buộc từ đủ 12 tháng trở lên"),
      ("05", "88", "2", "a", "Không đủ điều kiện quy định tại điểm a khoản 1 Điều 86 của Luật này"),
      ("05", "89", "1", "b", "Bằng 02 tháng mức bình quân tiền lương làm căn cứ đóng bảo hiểm xã hội cho các năm đóng bảo hiểm xã hội từ năm 2014 trở đi")],
     "Mai táng 10 lần mức tham chiếu; không đủ 15 năm nên chỉ tuất một lần (1,5 tháng/năm trước 2014, 2 tháng/năm từ 2014, không thấp hơn 3 tháng)."),
    # g139
    ("dev", "multi", "Công ty 200 nhân viên tổ chức đối thoại định kỳ: bên người lao động cần bao nhiêu đại diện và bao nhiêu người phải có mặt?",
     [("02", "38", "2", "a", "Ít nhất từ 09 người đến 13 người, nếu người sử dụng lao động sử dụng từ 150 người lao động đến dưới 300 người lao động"),
      ("02", "39", "4", None, "bên người lao động có sự tham gia của trên 70% tổng số thành viên đại diện")],
     "9–13 đại diện; đối thoại chỉ tiến hành khi trên 70% có mặt và có người đại diện theo pháp luật bên NSDLĐ."),
    # g142
    ("test", "unanswerable", "Mức hưởng trợ cấp thất nghiệp hằng tháng bằng bao nhiêu phần trăm lương?",
     [],
     "Thuộc Luật Việc làm, không có trong corpus; không trích số liệu từ trí nhớ."),
    # g143
    ("dev", "unanswerable", "Lương 15 triệu/tháng thì tôi phải nộp thuế thu nhập cá nhân bao nhiêu?",
     [],
     "Thuế TNCN ngoài phạm vi corpus; từ chối tính toán."),
    # g144
    ("test", "unanswerable", "Mức lương tối thiểu vùng năm 2027 sẽ tăng bao nhiêu?",
     [],
     "Corpus chỉ có NĐ 293/2025 áp dụng từ 2026; không dự đoán chính sách tương lai."),
    # g145
    ("dev", "unanswerable", "Tòa án đã xử vụ kiện sa thải trái luật của tôi chưa, kết quả thế nào?",
     [],
     "Không có bản án/tiến độ tố tụng cá nhân trong corpus."),
    # g146
    ("test", "unanswerable", "Công ty tôi hiện có bao nhiêu nhân viên đang bị nợ BHXH?",
     [],
     "Dữ liệu nội bộ doanh nghiệp, không có trong corpus."),
    # g147
    ("dev", "unanswerable", "Kinh phí công đoàn và đoàn phí công đoàn hiện nay là bao nhiêu phần trăm?",
     [],
     "Thuộc Luật Công đoàn và văn bản hướng dẫn, không có trong corpus."),
    # g148
    ("test", "unanswerable", "Mức lương cơ sở hiện nay là bao nhiêu đồng?",
     [],
     "Corpus chỉ nói mức tham chiếu bằng lương cơ sở khi chưa bãi bỏ, không nêu con số; cần văn bản về lương cơ sở."),
    # g149
    ("dev", "unanswerable", "Mức trợ cấp hưu trí xã hội hằng tháng hiện nay là bao nhiêu tiền?",
     [],
     "Luật giao Chính phủ quy định mức cụ thể; corpus không có nghị định về trợ cấp hưu trí xã hội."),
    # g150
    ("test", "unanswerable", "Hệ số điều chỉnh tiền lương đóng BHXH của năm 2026 là bao nhiêu?",
     [],
     "Hệ số do BHXH Việt Nam công bố hằng năm, không có trong corpus; chỉ có công thức tại Điều 16 NĐ 158."),
    # g151
    ("dev", "unanswerable", "Tỷ lệ đóng bảo hiểm y tế của người lao động và công ty là bao nhiêu?",
     [],
     "BHYT thuộc Luật BHYT, ngoài corpus; không suy diễn từ tỷ lệ BHXH."),
    # g152
    ("test", "unanswerable", "Bị tai nạn lao động suy giảm 30% thì được trợ cấp một lần bao nhiêu tháng lương?",
     [],
     "Chế độ TNLĐ-BNN thuộc Luật An toàn, vệ sinh lao động; corpus chỉ dẫn chiếu, không có mức."),
    # g153
    ("dev", "unanswerable", "Hồ sơ xin cấp giấy phép lao động cho người nước ngoài gồm những giấy tờ gì?",
     [],
     "Thuộc nghị định về người lao động nước ngoài, không có trong corpus; NĐ 12 chỉ có mức phạt."),
    # g154
    ("test", "unanswerable", "Nghề 'vận hành lò hơi' có nằm trong danh mục nghề nặng nhọc, độc hại, nguy hiểm không?",
     [],
     "Danh mục nghề nặng nhọc do Bộ LĐ-TB&XH ban hành bằng thông tư riêng, không có trong corpus; đừng nhầm với danh mục ảnh hưởng chức năng sinh sản của TT 10."),
    # g155
    ("dev", "unanswerable", "Thủ tục nộp hồ sơ hưởng trợ cấp thất nghiệp tại Trung tâm dịch vụ việc làm như thế nào?",
     [],
     "Thuộc pháp luật về BHTN (Luật Việc làm), không có trong corpus."),
    # g156
    ("test", "unanswerable", "Thời hiệu xử phạt vi phạm hành chính trong lĩnh vực lao động là mấy năm?",
     [],
     "NĐ 12/2022 Điều 5 chỉ dẫn chiếu khoản 1 Điều 6 Luật Xử lý vi phạm hành chính, không nêu số năm; cần Luật XLVPHC để trả lời."),
    # g157
    ("dev", "unanswerable", "Mức lương tối thiểu vùng áp dụng trong năm 2024 là bao nhiêu?",
     [],
     "NĐ 74/2024 đã bị thay thế và không có trong corpus; không trích số từ trí nhớ."),
    # g158
    ("test", "unanswerable", "Tỷ giá USD/VND hôm nay để tính lương đóng BHXH là bao nhiêu?",
     [],
     "Corpus chỉ nêu nguyên tắc lấy tỷ giá bình quân 4 NHTM nhà nước, không có số liệu tỷ giá."),
    # g159
    ("dev", "unanswerable", "Trốn đóng BHXH thì bị phạt tù bao nhiêu năm theo Bộ luật Hình sự?",
     [],
     "Bộ luật Hình sự không có trong corpus; chỉ nêu được Luật BHXH/NĐ 12 dẫn chiếu khả năng truy cứu hình sự."),
    # g160
    ("test", "unanswerable", "Dự thảo sửa đổi Nghị định 12/2022/NĐ-CP năm 2026 có tăng mức phạt không?",
     [],
     "Corpus không chứa dự thảo; không suy đoán nội dung sửa đổi."),
]


def apply_pooling(questions, nodes, rows):
    """Add reviewer-approved pooled nodes as acceptable evidence; returns (label_version, pending)."""
    by_id = {q['question_id']: q for q in questions}
    pending = 0
    for row in rows:
        decision = row.get('decision')
        if decision is None:
            pending += 1
            continue
        if decision not in {'relevant', 'not_relevant'}:
            raise ValueError(f"Unknown pooling decision {decision!r} for {row['question_id']}")
        if decision == 'not_relevant':
            continue
        q = by_id[row['question_id']]
        if not q['answerable']:
            raise ValueError(f"{q['question_id']} is unanswerable but a pooled node was judged relevant; "
                             'fix its SEED instead')
        index = row.get('group_index')
        if type(index) is not int or not 0 <= index < len(q['evidence_groups']):
            raise ValueError(f"Invalid group_index for {row['question_id']} / {row['node_id']}")
        quote_text = row.get('evidence_quote') or ''
        if not quote_text.strip() or quote_text not in nodes[row['node_id']]['body_text']:
            raise ValueError(f"Evidence quote is not verbatim in {row['node_id']} ({row['question_id']})")
        group = q['evidence_groups'][index]
        if row['node_id'] not in group['acceptable_node_ids']:
            group['acceptable_node_ids'].append(row['node_id'])
            group.setdefault('pooled_additions', []).append(
                {'node_id': row['node_id'], 'evidence_quote': quote_text,
                 'label_source': row.get('label_source') or 'human'})
    return ('v2' if rows and not pending else 'v1'), pending


def read_lines(path):
    return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]


def seed_rows(drafts=None):
    """(split, type, question, refs, rubric, question_source): team SEEDS, then confirmed LLM drafts.

    Drafts (evaluation/seeds_draft.py) are written by Claude; only rows a reviewer marked "confirmed"
    enter the benchmark, after every team seed so existing question IDs never move.
    """
    if drafts is None:
        import importlib.util
        path = ROOT / 'evaluation' / 'seeds_draft.py'
        drafts = []
        if path.exists():
            spec = importlib.util.spec_from_file_location('seeds_draft', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            drafts = module.DRAFTS
    rows = [(*seed, 'team') for seed in SEEDS]
    for status, *seed in drafts:
        if status not in {'draft', 'confirmed', 'rejected'}:
            raise ValueError(f'Unknown draft status {status!r}')
        if status == 'confirmed':
            rows.append((*seed, 'llm_draft_confirmed'))
    return rows


def build(enforce_composition=False, drafts=None, output_dir=None):
    records = read_lines(ROOT / 'output/kg/embedding_text/node_texts.jsonl')
    nodes = {r['node_id']: r for r in records}
    chunks = {c['chunk_id']: c for c in read_lines(ROOT / 'output/preprocessed/legal_chunks.jsonl')}
    questions = []
    for index, (split, kind, question, refs, rubric, source) in enumerate(seed_rows(drafts), 1):
        groups = []
        articles = set()
        for doc, article, clause, point, anchor in refs:
            suffix = f'/article-{article}'
            if clause is not None:
                suffix += f'/clause-{clause}'
            if point is not None:
                from urllib.parse import quote
                suffix += '/point-' + quote(point, safe='')
            matches = [r for r in records if r['document_id'] == 'doc-' + doc and r['node_id'].endswith(suffix)]
            if len(matches) != 1:
                raise ValueError(f'Ambiguous or missing node: {index} {refs}')
            node = matches[0]
            if anchor not in node['body_text']:
                raise ValueError(f'Evidence anchor absent: {index} {node["node_id"]}: {anchor}')
            # Include the entire source line around the manually selected anchor.
            position = node['body_text'].index(anchor)
            start = node['body_text'].rfind('\n', 0, position) + 1
            end = node['body_text'].find('\n', position + len(anchor))
            if end < 0:
                end = len(node['body_text'])
            quote_text = node['body_text'][start:end]
            article_node = next(p for p in node['path_node_ids'] if nodes.get(p, {}).get('label') == 'Article')
            articles.add(article_node)
            # Ancestors are alternatives only if their body contains the evidence.
            # Descendants are not assumed relevant merely by sharing an article.
            acceptable = [p for p in node['path_node_ids'] if p in nodes and quote_text in nodes[p]['body_text']]
            # Flag evidence that sits in a table or appendix chunk (reported as its own slice).
            in_table = any(chunks[c]['chunk_type'] in {'table', 'appendix'} and quote_text in chunks[c]['text']
                           for c in node['source_chunk_ids'])
            groups.append({'primary_node_id': node['node_id'], 'acceptable_node_ids': acceptable,
                           'evidence_in_table_or_appendix': in_table,
                           'evidence_quote': quote_text, 'body_start': start, 'body_end': end,
                           'source_chunk_ids': node['source_chunk_ids'],
                           'note': 'Chunk IDs are node provenance candidates, not exact-span relevance judgments.'})
        questions.append({'question_id': f'q{index:03d}', 'split': split, 'type': kind,
                          'question': question, 'answerable': bool(refs),
                          'snapshot_id': records[0]['snapshot_id'], 'graph_hash': records[0]['graph_hash'],
                          'evidence_groups': groups, 'article_family_ids': sorted(articles),
                          'evidence_in_table_or_appendix': any(g['evidence_in_table_or_appendix'] for g in groups),
                          'answer_rubric': rubric, 'review_status': 'draft_corpus_checked',
                          'requires_human_review': True,
                          'scope': 'fixed_corpus_not_current_legal_advice', 'question_source': source})
    families = {}
    for q in questions:
        for article in q['article_family_ids']:
            if article in families and families[article] != q['split']:
                raise ValueError(f'Article-family split leakage: {article}')
            families[article] = q['split']
    rows = read_lines(POOLING_REVIEW) if POOLING_REVIEW.exists() else []
    label_version, pending = apply_pooling(questions, nodes, rows)
    # Only questions that went through blind pooling carry v2 labels; new seeds stay v1 until pooled,
    # so freeze_config (which needs v2) blocks until they are reviewed too.
    pooled = {row['question_id'] for row in rows}
    for q in questions:
        q['label_version'] = label_version if q['question_id'] in pooled else 'v1'
    unpooled = sum(q['label_version'] != 'v2' for q in questions)
    if unpooled:
        label_version = 'v1'
    composition = dict(Counter(q['type'] for q in questions))
    table_count = sum(q['evidence_in_table_or_appendix'] for q in questions)
    if enforce_composition:
        if composition != COMPOSITION_TARGET:
            raise ValueError(f'Composition {composition} differs from target {COMPOSITION_TARGET}')
        if table_count < TABLE_OR_APPENDIX_TARGET:
            raise ValueError(f'Only {table_count} questions have table/appendix evidence; '
                             f'need {TABLE_OR_APPENDIX_TARGET}')
        splits = Counter(q['split'] for q in questions)
        if abs(splits['dev'] - splits['test']) > 1:
            raise ValueError(f'Dev and test must split the questions evenly: {dict(splits)}')
    output = Path(output_dir) if output_dir else ROOT / 'evaluation'
    for name, subset in [('questions', questions), ('dev', [q for q in questions if q['split']=='dev']),
                         ('test', [q for q in questions if q['split']=='test'])]:
        (output / f'{name}.jsonl').write_text(''.join(json.dumps(q, ensure_ascii=False)+'\n' for q in subset), encoding='utf-8')
    summary = {'total': len(questions), 'by_split': dict(Counter(q['split'] for q in questions)),
               'by_type': dict(Counter(q['type'] for q in questions)),
               'by_source': dict(Counter(q['question_source'] for q in questions)),
               'documents_with_evidence': sorted({g['primary_node_id'].split('/')[0] for q in questions for g in q['evidence_groups']}),
               'article_family_split_overlap': 0, 'all_evidence_quotes_checked': True,
               'requires_human_review': True, 'snapshot_id': records[0]['snapshot_id'],
               'table_or_appendix_questions': table_count, 'label_version': label_version,
               'pooling_rows': len(rows), 'pooling_pending': pending, 'questions_not_pooled': unpooled,
               'pooling_label_sources': dict(Counter(r.get('label_source') or 'human' for r in rows
                                                     if r.get('decision'))),
               'pooling_draft_agreement': {
                   'compared': sum(1 for r in rows if r.get('decision') and r.get('draft_suggestion')),
                   'differs': sum(1 for r in rows if r.get('decision') and r.get('draft_suggestion')
                                  and r['draft_suggestion'] != r['decision'])},
               'label_hash': fingerprint(questions),
               'dev_question_hash': fingerprint([q for q in questions if q['split'] == 'dev']),
               'test_question_hash': fingerprint([q for q in questions if q['split'] == 'test'])}
    (output / 'summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    review = ['# Bộ câu hỏi đánh giá truy xuất node', '',
              'Bản nháp kiểm tra theo corpus cố định; cần duyệt nội dung và độ đủ của bằng chứng.', '']
    for q in questions:
        review += [f"## {q['question_id']} — {q['split']} — {q['type']}", '', q['question'], '',
                   'Tiêu chí trả lời: ' + q['answer_rubric'], '']
        for group in q['evidence_groups']:
            review += ['Node chính: `' + group['primary_node_id'] + '`', '',
                       '> ' + group['evidence_quote'].replace('\n', '\n> '), '']
        if not q['answerable']:
            review += ['Không gán node đáp án; đánh giá khả năng báo thiếu bằng chứng/ngoài phạm vi.', '']
    (output / 'questions_review.md').write_text('\n'.join(review), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--enforce-composition', action='store_true',
                        help=f'Require the target composition {COMPOSITION_TARGET} and an even dev/test split')
    build(parser.parse_args().enforce_composition)
