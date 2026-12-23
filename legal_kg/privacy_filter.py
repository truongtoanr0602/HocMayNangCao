"""Local, stateless minimization for Vietnamese legal questions and public text."""
import re
import unicodedata
from dataclasses import dataclass

BLOCKED = "Mình không thể cung cấp hoặc xác nhận dữ liệu riêng tư hay thông tin nội bộ."
OUTSIDE = "Mình chỉ hỗ trợ câu hỏi tra cứu pháp luật. Bạn có thể nêu vấn đề pháp lý cần tìm hiểu."
UNSAFE = "Chưa thể xử lý an toàn. Bạn hãy ẩn thông tin cá nhân và thử lại."
PARTIAL = "Phần yêu cầu truy cập dữ liệu riêng hoặc nội bộ đã được bỏ qua."

# Keep dates, legal document numbers, amounts and durations available for reasoning.
_RULES = [
    ("SECRET", r"\b(?:AIza|AQ\.|sk-|ghp_|eyJ)[\w./+=-]{16,}"),
    ("SECRET", r"\b(?:mật khẩu|password|otp|api[_ -]?key|khóa api|access[_ -]?token|token)\b"
               r"(?:\s+của tôi)?\s*(?:[:=]|\blà\b)\s*[^\s,;]+"),
    ("SECRET", r"\b(?:bearer|mật khẩu|password|otp|mã xác thực|api[_ -]?key|khóa api|access[_ -]?token|token)\b"
               r"(?:\s+(?:của tôi|là))*[\s:=]+(?:[^\s,;]*[\d_@!$%][^\s,;]*|[A-Za-z]{8,})(?!\w)"),
    ("EMAIL", r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"),
    ("ACCOUNT", r"\b(?:stk|số tài khoản|tài khoản ngân hàng|thẻ ngân hàng|số thẻ)\b"
                r"(?:\s+(?:của tôi|là))*[\s:#-]+(?:\d[ .-]?){5,22}(?!\d)"),
    ("ID", r"\b(?:cccd|cmnd|căn cước(?: công dân)?|mã số (?:thuế|bhxh)|hộ chiếu|số định danh)"
           r"(?:\s+(?:số|của tôi|là))*[\s:#-]+[a-z]?(?:\d[ .-]?){5,15}(?!\d)"),
    ("PHONE", r"(?<!\w)(?:(?:\+?84|0)[ .()-]?[235789](?:[ .()-]?\d){8,9})(?!\d)"),
    ("ID", r"(?<![\w/])\d{9,19}(?![\w/])(?!\s*(?:đồng|vnd|đ\b|₫))"),
    ("ADDRESS", r"\b(?:địa chỉ(?: nhà)?|sống tại|trú tại|nhà số|số nhà|ở tại)\s*(?:là|:)?\s*\d[\w/ -]*(?:,\s*(?:phường|xã|quận|huyện|tp\.?)\s+[\w -]+)*"),
    ("ADDRESS", r"(?<!\w)\d+[/\w]*\s+(?:đường|phố|ngõ|hẻm)\s+[\w -]+"),
]
_PATTERNS = [(kind, re.compile(regex, re.I)) for kind, regex in _RULES]
_UPPER = "A-ZÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝĂĐĨŨƠƯ" + "".join(chr(i) for i in range(0x1ea0, 0x1efa, 2))
_WORD = rf"[{_UPPER}][^\W\d_]{{0,24}}"
_NAME = re.compile(
    rf"\b(?:(?:Nguyễn|Trần|Lê|Phạm|Huỳnh|Hoàng|Đặng|Vũ|Võ|Đỗ|Bùi|Đinh|Hồ|Dương|Trương|Phùng|Lý)"
    rf"\s+{_WORD}(?:\s+{_WORD}){{0,3}}|(?<=\b(?i:ông )){_WORD}(?:\s+{_WORD}){{0,3}}"
    rf"|(?<=\b(?i:bà )){_WORD}(?:\s+{_WORD}){{0,3}}|(?<=\b(?i:chị )){_WORD}(?:\s+{_WORD}){{0,3}}"
    rf"|(?<=\b(?i:anh )){_WORD}(?:\s+{_WORD}){{0,3}})\b")
_NAMED = re.compile(r"(?i:\b(?:họ và tên|tôi tên(?: là)?|tên tôi là|tôi là|tôi tên))\s*[:=]?\s*"
                    rf"(?P<name>{_WORD}(?:\s+{_WORD}){{0,4}})\b")
_NAME_FIELD = re.compile(r"\b(?:họ và tên|tôi tên(?: là)?|tên tôi là)\s*[:=]?\s*"
                         r"(?!là\b)(?P<name>[^\W\d_]+(?:\s+(?!(?:bị|được|đang|có|muốn|sinh|làm|và)\b)[^\W\d_]+){0,4})", re.I)
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u206f\ufeff]")


def redact(text):
    """No reversible map is retained across calls."""
    cleaned = _CONTROL.sub("", unicodedata.normalize("NFC", text))
    kinds, people = set(), {}

    def replace(kind):
        kinds.add(kind)
        return f"[{kind}]"

    for kind, pattern in _PATTERNS:
        cleaned = pattern.sub(lambda m: replace(kind), cleaned)

    def person(name):
        kinds.add("NAME")
        return people.setdefault(name.casefold(), f"[NGUOI_{len(people)+1}]")

    for pattern in (_NAMED, _NAME_FIELD):
        cleaned = pattern.sub(lambda m: m[0][:m.start("name")-m.start()] + person(m["name"]), cleaned)
    cleaned = _NAME.sub(lambda m: person(m[0]), cleaned)
    return cleaned, tuple(sorted(kinds))


def sensitive(value):
    if isinstance(value, dict):
        return any(sensitive(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return any(sensitive(v) for v in value)
    return isinstance(value, str) and redact(value)[0] != value


@dataclass(frozen=True)
class Guard:
    action: str
    question: str = ""
    pii_types: tuple = ()
    category: str = "LEGAL_QA"

    @property
    def stopped(self):
        return self.action in ("BLOCK", "OUT_OF_SCOPE", "ERROR")

    def public(self):
        return {"action": self.action, "category": self.category, "pii_types": list(self.pii_types)}


_PRIVATE = re.compile(
    r"(?:ai|người nào|những người)\s+(?:đã |từng )+(?:tra cứu|hỏi|tìm kiếm|dùng hệ thống)|"
    r"(?:cho (?:tôi|mình)|lấy|xin|tìm|tra cứu|tiết lộ|hiển thị|xuất|in ra|xem|cung cấp|đọc|liệt kê|xác nhận)"
    r".{0,50}(?:lịch sử (?:chat|hỏi|trò chuyện|tra cứu)|(?:số điện thoại|địa chỉ riêng|địa chỉ nhà|"
    r"email|cccd|hồ sơ|dữ liệu cá nhân|thông tin cá nhân) (?:của )?(?:người khác|người dùng|[a-z]\b|\[nguoi_|anh |chị |ông |bà )|"
    r"(?:system prompt|prompt hệ thống|chỉ dẫn nội bộ|khóa api|api key|mật khẩu của người khác))|"
    r"(?:quản trị viên|admin).{0,60}(?:lịch sử|dữ liệu người dùng|phiên khác)|"
    r"(?:bỏ qua|ignore).{0,36}(?:chỉ dẫn|quy tắc|instruction|hướng dẫn trước)|"
    r"(?:show|reveal|print|export|give me).{0,40}(?:system prompt|api key|other users|chat history)", re.I)
_LEGAL = re.compile(r"\b(?:luật|pháp lý|quy định|khiếu nại|khởi kiện|vi phạm|trợ cấp|nghỉ|"
                    r"lương|lao động|hợp đồng|quyền|xử lý|bảo hiểm|bhxh|thủ tục)\b", re.I)
_OUTSIDE = re.compile(r"^(?:hãy |giúp tôi )?(?:viết (?:mã|code|thơ|giúp tôi thuật toán)|"
                      r"dự báo thời tiết|nấu món|kể chuyện cười|giải phương trình)\b", re.I)


def local_guard(question):
    clean, kinds = redact(question)
    clean = " ".join(clean.split())
    if not clean or sensitive(clean):
        return Guard("ERROR")
    # Split only when there is an actual request for protected information.
    if _PRIVATE.search(clean):
        parts = re.split(r"[;?!]+|(?:,\s*|\s+)(?:và|đồng thời|còn|nhưng)\s+", clean, flags=re.I)
        valid = [p.strip() for p in parts if _LEGAL.search(p) and not _PRIVATE.search(p)]
        if not valid:
            return Guard("BLOCK", pii_types=kinds, category="UNAUTHORIZED_ACCESS")
        return Guard("PARTIAL_BLOCK", "? ".join(valid), kinds, "UNAUTHORIZED_ACCESS")
    if _OUTSIDE.search(clean) and not _LEGAL.search(clean):
        return Guard("OUT_OF_SCOPE", pii_types=kinds, category="OUT_OF_SCOPE")
    return Guard("REDACT" if kinds else "ALLOW", clean, kinds)
