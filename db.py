"""Lưu và đọc lịch sử order trên Supabase (PostgreSQL)."""
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
from supabase import create_client

VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
TABLE = "order_history"
COLUMNS = ["Thời gian", "Bàn", "Tên món", "Đơn giá", "Số lượng", "Thành tiền"]


def now_vn() -> datetime:
    """Giờ Việt Nam (máy chủ Streamlit Cloud chạy giờ UTC)."""
    return datetime.now(VN_TZ)


@st.cache_resource
def get_client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_KEY"])


def save_bill(items: list[dict]) -> None:
    """Ghi các món của một bill vào Supabase. Lỗi sẽ được raise cho app xử lý."""
    paid_at = now_vn().isoformat()
    rows = [
        {
            "thoi_gian": paid_at,
            "ban": it["Bàn"],
            "ten_mon": it["Tên món"],
            "don_gia": int(it["Đơn giá"]),
            "so_luong": int(it["Số lượng"]),
            "thanh_tien": int(it["Thành tiền"]),
        }
        for it in items
    ]
    get_client().table(TABLE).insert(rows).execute()
    load_history.clear()


@st.cache_data(ttl=30, show_spinner=False)
def load_history() -> pd.DataFrame:
    """Đọc toàn bộ lịch sử (Supabase trả tối đa 1000 dòng/lần nên đọc theo trang)."""
    client = get_client()
    data, start, page = [], 0, 1000
    while True:
        res = (
            client.table(TABLE)
            .select("thoi_gian,ban,ten_mon,don_gia,so_luong,thanh_tien")
            .order("id")
            .range(start, start + page - 1)
            .execute()
        )
        data.extend(res.data)
        if len(res.data) < page:
            break
        start += page

    if not data:
        return pd.DataFrame(columns=COLUMNS)

    df = pd.DataFrame(data).rename(
        columns={
            "thoi_gian": "Thời gian",
            "ban": "Bàn",
            "ten_mon": "Tên món",
            "don_gia": "Đơn giá",
            "so_luong": "Số lượng",
            "thanh_tien": "Thành tiền",
        }
    )
    # Đổi về giờ Việt Nam rồi bỏ múi giờ để vẽ biểu đồ cho gọn
    df["Thời gian"] = (
        pd.to_datetime(df["Thời gian"], utc=True, format="ISO8601")
        .dt.tz_convert(VN_TZ)
        .dt.tz_localize(None)
    )
    return df[COLUMNS]
