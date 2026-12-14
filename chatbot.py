"""Chatbot AI dùng Google Gemini (API key miễn phí từ Google AI Studio)."""
import pandas as pd
import streamlit as st

try:
    from google import genai
    from google.genai import types
except ImportError:  # chưa cài google-genai
    genai = None

# Model có thể đổi trong Secrets (GEMINI_MODEL).
# Google hay ngừng model cũ, nên nếu model bị báo 404 thì thử lần lượt các model dự phòng.
DEFAULT_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODELS = ["gemini-flash-lite-latest", "gemini-flash-latest"]
MAX_TURNS = 10  # chỉ gửi 10 lượt hỏi đáp gần nhất cho đỡ tốn hạn mức


def _api_key():
    try:
        return st.secrets.get("GEMINI_API_KEY")
    except Exception:
        return None


@st.cache_resource
def _get_client(api_key: str):
    return genai.Client(api_key=api_key)


def _ask(system_prompt: str, history: list[dict]) -> str:
    client = _get_client(_api_key())
    contents = [
        types.Content(
            role="user" if m["role"] == "user" else "model",
            parts=[types.Part(text=m["content"])],
        )
        for m in history[-MAX_TURNS * 2 :]
    ]
    config = types.GenerateContentConfig(system_instruction=system_prompt, temperature=0.4)
    first = st.secrets.get("GEMINI_MODEL", DEFAULT_MODEL)
    models = [first] + [m for m in [DEFAULT_MODEL, *FALLBACK_MODELS] if m != first]
    last_err = None
    for model in models:
        try:
            res = client.models.generate_content(model=model, contents=contents, config=config)
            return (res.text or "").strip() or "Xin lỗi, mình chưa trả lời được câu này."
        except Exception as e:
            # Model bị ngừng hoặc không tồn tại (404) thì thử model tiếp theo
            if "404" in str(e) or "NOT_FOUND" in str(e):
                last_err = e
                continue
            raise
    raise last_err


def _friendly_error(e: Exception) -> str:
    msg = str(e)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
        return "⏳ Đã hết lượt hỏi miễn phí trong lúc này. Vui lòng đợi khoảng 1 phút rồi hỏi lại."
    if "404" in msg or "NOT_FOUND" in msg:
        return ("🔧 Model Gemini đang dùng đã bị Google ngừng. Admin thêm dòng "
                'GEMINI_MODEL = "tên-model-mới" vào Secrets (xem tên model trong thông báo lỗi của Google).')
    if "API key" in msg or "API_KEY" in msg or "403" in msg or "401" in msg:
        return "🔑 API key Gemini không hợp lệ. Admin kiểm tra lại GEMINI_API_KEY trong Secrets."
    return f"⚠️ Trợ lý AI đang gặp lỗi: {msg[:200]}"


def chat_ui(key: str, system_prompt: str, greeting: str, placeholder: str) -> None:
    """Khung chat dùng chung cho khách và Admin. `key` tách lịch sử chat của từng nơi."""
    if genai is None:
        st.error("Chưa cài thư viện google-genai. Thêm dòng `google-genai` vào requirements.txt.")
        return
    if not _api_key():
        st.warning("Chưa có GEMINI_API_KEY trong Secrets nên trợ lý AI chưa hoạt động.")
        return

    state_key = f"chat_{key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = []
    history = st.session_state[state_key]

    box = st.container(height=480)
    with box:
        with st.chat_message("assistant"):
            st.markdown(greeting)
        for m in history:
            with st.chat_message(m["role"]):
                st.markdown(m["content"])

    col_in, col_clear = st.columns([5, 1])
    with col_clear:
        if st.button("🧹 Xóa chat", key=f"clear_{key}"):
            st.session_state[state_key] = []
            st.rerun()
    with col_in:
        question = st.chat_input(placeholder, key=f"input_{key}")

    if question:
        history.append({"role": "user", "content": question})
        with box:
            with st.chat_message("user"):
                st.markdown(question)
            with st.chat_message("assistant"):
                with st.spinner("Đang suy nghĩ..."):
                    try:
                        answer = _ask(system_prompt, history)
                    except Exception as e:
                        history.pop()  # bỏ câu hỏi lỗi để lần sau hỏi lại được
                        st.error(_friendly_error(e))
                        return
                st.markdown(answer)
        history.append({"role": "assistant", "content": answer})


# ---------- Prompt cho khách ----------
def customer_prompt(menu: dict) -> str:
    lines = []
    for cat, items in menu.items():
        lines.append(f"{cat}:")
        lines += [f"- {name}: {price:,.0f} VNĐ" for name, price in items.items()]
    menu_text = "\n".join(lines)
    return f"""Bạn là trợ lý gọi món thân thiện của nhà hàng Dr Bình. Luôn trả lời bằng tiếng Việt, ngắn gọn.
THỰC ĐƠN (chỉ dùng đúng tên và giá này, không bịa món):
{menu_text}

QUY TẮC:
- Giảm 5% cho hóa đơn có tạm tính trên 1.000.000 VNĐ.
- Khi tính tiền: liệt kê từng món x số lượng = thành tiền, rồi tạm tính, giảm giá (nếu có), tổng.
- Gợi ý combo theo số người và ngân sách khách đưa ra, có cả đồ ăn và thức uống.
- Bạn KHÔNG đặt món thay khách. Nhắc khách chọn món ở trang "🍽️ Order" hoặc báo nhân viên.
- Câu hỏi không liên quan đến nhà hàng thì lịch sự từ chối."""


# ---------- Prompt cho Admin ----------
def revenue_summary(df: pd.DataFrame) -> str:
    """Chỉ gửi số liệu tổng hợp cho AI, không gửi từng dòng giao dịch."""
    if df.empty:
        return "Chưa có giao dịch nào."
    d = df.copy()
    d["Ngày"] = d["Thời gian"].dt.date
    d["Tháng"] = d["Thời gian"].dt.strftime("%m/%Y")
    d["Giờ"] = d["Thời gian"].dt.hour

    def table(g, by, n=None):
        t = g.groupby(by).agg(SL=("Số lượng", "sum"), DT=("Thành tiền", "sum"))
        if n:
            t = t.sort_values("DT", ascending=False).head(n)
        return "\n".join(f"- {i}: {int(r.SL)} phần, {r.DT:,.0f} VNĐ" for i, r in t.iterrows())

    return f"""Khoảng thời gian: {d['Thời gian'].min():%d/%m/%Y} đến {d['Thời gian'].max():%d/%m/%Y}
Tổng doanh thu: {d['Thành tiền'].sum():,.0f} VNĐ; tổng số phần: {int(d['Số lượng'].sum())}

Theo món:
{table(d, 'Tên món')}

Theo tháng:
{table(d, 'Tháng')}

Theo ngày (30 ngày doanh thu cao nhất):
{table(d, 'Ngày', 30)}

Theo bàn:
{table(d, 'Bàn')}

Theo giờ trong ngày:
{table(d, 'Giờ')}"""


def admin_prompt(df: pd.DataFrame) -> str:
    return f"""Bạn là trợ lý phân tích kinh doanh cho chủ nhà hàng Dr Bình. Trả lời bằng tiếng Việt, rõ ràng, có số liệu.
Chỉ dựa trên số liệu dưới đây; nếu thiếu dữ liệu để trả lời thì nói rõ. Có thể đưa gợi ý kinh doanh ngắn gọn.

SỐ LIỆU DOANH THU:
{revenue_summary(df)}"""
