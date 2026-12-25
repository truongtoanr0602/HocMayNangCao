"""Giao diện demo hỏi đáp luật lao động. Chạy: streamlit run app.py"""
import re

import streamlit as st

from legal_kg.chat import Engine
from legal_kg.llm_client import Gemini, GeminiError
from legal_kg.privacy_filter import redact

SAMPLES = ("Vợ sinh đôi phải mổ, chồng được nghỉ bao nhiêu ngày và tiền mỗi ngày tính thế nào?",
           "Công ty yêu cầu giữ bản gốc bằng đại học khi nhận việc có được không?",
           "Công ty đóng cửa tạm thời nơi làm việc ngay trước giờ đình công bắt đầu thì có bị xử phạt không?",
           "Mức lương tối thiểu vùng áp dụng trong năm 2024 là bao nhiêu?")
MODES = {"P2 · Vector và đồ thị": ("p2",), "P1 · Chỉ vector": ("p1",), "So sánh P1 và P2": ("p1", "p2")}
NAMES = {"p1": "P1 · Chỉ vector", "p2": "P2 · Vector và đồ thị", "": "Hệ thống"}
HEADINGS = {"Kết luận", "Kết luận cho phần đủ căn cứ", "Cần thêm thông tin", "Chưa đủ căn cứ",
            "Giải thích và điều kiện áp dụng", "Phần cần làm rõ", "Lưu ý"}


@st.cache_resource(show_spinner="Đang nạp dữ liệu luật và mô hình, lần đầu mất khoảng 30 giây…")
def engine():
    return Engine.load()


def plain(text):
    """Show text literally. Neither law text nor model output may add formatting or links."""
    text = re.sub(r"([\\`*_{}\[\]<>()#+!|$~:&])", r"\\\1", text)
    return re.sub(r"^(\s*)(\d+)\.|^(\s*)-", lambda m: f"{m[1]}{m[2]}\\." if m[2] else f"{m[3]}\\-",
                  text, flags=re.M)


def show_answer(text):
    # The cited provisions follow as expandable cards, so skip their plain list.
    text = re.sub(r"\n\nCăn cứ pháp lý\n.*?(?=\n\n|\Z)", "", text, flags=re.S)
    for line in filter(str.strip, text.splitlines()):
        st.markdown(f"**{plain(line)}**" if line in HEADINGS else plain(line))


def show_source(source):
    label = f"{source['id']} · {source['address']}" + (f" · {source['title']}" if source["title"] else "")
    with st.expander(plain(label), icon=":material/gavel:" if source["cited"] else None):
        if source["lead"]:
            st.caption(plain(source["lead"]))
        for line in filter(str.strip, source["body"].splitlines()):
            quoted = any(line in q or q in line for q in source["quotes"])
            st.markdown(f":green-background[{plain(line)}]" if quoted else plain(line))
        if source["routes"]:
            st.markdown("**Đường suy diễn trên đồ thị**")
            for route in source["routes"]:
                st.markdown(plain(route))


def show_turn(turn):
    st.subheader(NAMES[turn.pipeline])
    if turn.notice:
        st.warning(f"{turn.notice} Dưới đây là các điều luật tìm được, chưa có câu trả lời.")
    if turn.answer:
        show_answer(turn.answer["text"])
    cited = [s for s in turn.sources if s["cited"]]
    others = [s for s in turn.sources if not s["cited"]]
    if cited:
        st.markdown("**Căn cứ pháp lý**")
        for source in cited:
            show_source(source)
    if others:
        st.markdown("**Điều luật khác đã tìm được**" if turn.answer else "**Điều luật tìm được**")
        for source in others:
            show_source(source)


def show_turns(turns):
    if len(turns) > 1:
        for column, turn in zip(st.columns(len(turns)), turns):
            with column:
                show_turn(turn)
    else:
        for turn in turns:
            show_turn(turn)


st.set_page_config(page_title="Hỏi đáp luật lao động", page_icon=":material/gavel:", layout="wide")
st.title("Hỏi đáp luật lao động")
st.caption("Kết quả dựa trên 8 văn bản đã nạp, dùng để tham khảo và không thay thế tư vấn pháp lý.")
history = st.session_state.setdefault("history", [])

with st.sidebar:
    mode = st.radio("Cách tìm", list(MODES))
    use_gemini = st.toggle("Trả lời bằng Gemini", value=True,
                           help="Tắt đi để chỉ xem điều luật tìm được, không cần mạng.")
    st.caption("Không nhập tên thật, số CCCD hay thông tin riêng của người khác.")
    if st.button("Xóa hội thoại", disabled=not history):
        history.clear()
        st.rerun()

question = st.chat_input("Nhập câu hỏi về lao động hoặc bảo hiểm xã hội")
if not history and not question:
    st.markdown("**Câu hỏi mẫu**")
    for sample in SAMPLES:
        if st.button(sample):
            question = sample

for asked, turns in history:
    with st.chat_message("user"):
        st.markdown(plain(asked))
    with st.chat_message("assistant"):
        show_turns(turns)

if question and question.strip():
    shown = redact(question.strip())[0]
    with st.chat_message("user"):
        st.markdown(plain(shown))
    with st.chat_message("assistant"):
        try:
            core = engine()
            client = Gemini(core.settings) if use_gemini else None
            with st.spinner("Đang tìm điều luật và kiểm tra câu trả lời…" if client else "Đang tìm điều luật…"):
                turns = list(core.ask(question.strip(), MODES[mode], client))
        except (GeminiError, OSError, ValueError) as exc:
            st.error(plain(str(exc)))
            st.stop()
    history.append((shown, turns))
    st.rerun()
