import base64
import html
import os
from datetime import datetime
from typing import Dict

import streamlit as st

import export_xlsx
import khach_hang_db as db
import validator as val

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_DIR = os.path.join(BASE_DIR, "static", "img")
LOGO_PATH = os.path.join(IMG_DIR, "logo-flower.png")
SAIGON_IMG_PATH = os.path.join(IMG_DIR, "hero-saigon.png")
HALONG_IMG_PATH = os.path.join(IMG_DIR, "hero-halong.jpg")

st.set_page_config(
    page_title="Quản trị Khách hàng – Saigontourist",
    page_icon=LOGO_PATH if os.path.exists(LOGO_PATH) else "🌸",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_db_connection():
    """Khởi tạo kết nối SQLite dùng chung."""
    return db.ket_noi_csdl()


@st.cache_data
def _img_data_uri(path: str) -> str:
    """Chuyển ảnh nội bộ thành Data URI base64 để nhúng an toàn vào HTML."""
    if not os.path.exists(path):
        return ""
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    with open(path, "rb") as f:
        encoded = base64.b64encode(f.read()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def _esc(val_str: object) -> str:
    return html.escape("" if val_str is None else str(val_str), quote=True)


def _fmt_vnd(amount: object) -> str:
    return f"{int(amount or 0):,}".replace(",", ".") + " đ"


def _normalize_date(raw: str) -> str:
    s = (raw or "").strip()
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        try:
            return datetime.strptime(s, "%Y-%m-%d").strftime("%d/%m/%Y")
        except ValueError:
            return s
    return s


def inject_theme_css() -> None:
    """Áp dụng bảng màu thương hiệu Saigontourist từ bộ nhận diện Canva."""
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:wght@400;500;600;700;800&family=Dancing+Script:wght@700&display=swap');

        :root {
            --bg-main: #eaf5fe;
            --sidebar-bg: #0f3469;
            --sidebar-dark: #0a2650;
            --text-primary: #064091;
            --brand-blue: #0b418d;
            --brand-blue-mid: #115cb2;
            --accent-orange: #ff7521;
            --accent-gold: #ffdc5d;
            --success-mint: #5ce6a8;
            --danger-red: #ff3131;
            --tint-blue: #e7f2fc;
        }

        html, body, [class*="css"], .stApp {
            font-family: 'Be Vietnam Pro', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }

        .stApp {
            background-color: #eaf5fe;
            color: #1e3352;
        }

        #MainMenu, footer { visibility: hidden; }
        header[data-testid="stHeader"] {
            background: rgba(234, 245, 254, 0.8);
            backdrop-filter: blur(8px);
        }

        .block-container,
        [data-testid="stMainBlockContainer"] {
            padding-top: 3.2rem !important;
            padding-left: 1.8rem !important;
            padding-right: 1.8rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 100% !important;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f3469 0%, #0a2650 100%);
            color: #ffffff;
            border-right: none;
            min-width: 248px !important;
            max-width: 256px !important;
        }
        section[data-testid="stSidebar"] * {
            color: #ffffff;
        }
        section[data-testid="stSidebar"] .stButton > button {
            width: 100%;
            justify-content: flex-start !important;
            text-align: left !important;
            border-radius: 12px;
            padding: 0.62rem 0.9rem;
            font-size: 0.88rem;
            font-weight: 500;
            border: none;
            transition: all 0.16s ease;
            margin-bottom: 2px;
        }
        section[data-testid="stSidebar"] .stButton > button > div {
            width: 100%;
            text-align: left !important;
        }
        section[data-testid="stSidebar"] .stButton > button[kind="secondary"] {
            background: transparent;
            color: rgba(255, 255, 255, 0.86);
        }
        section[data-testid="stSidebar"] .stButton > button[kind="secondary"]:hover {
            background: rgba(255, 255, 255, 0.12);
            color: #ffffff;
        }
        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(90deg, rgba(255, 255, 255, 0.22) 0%, rgba(255, 255, 255, 0.08) 100%);
            color: #ffffff;
            font-weight: 700;
            border-left: 4px solid #ff7521;
        }

        /* Primary CTA buttons in main content */
        .main .stButton > button[kind="primary"],
        .main .stFormSubmitButton > button,
        .main .stDownloadButton > button {
            background: linear-gradient(135deg, #ff7521 0%, #fa8f39 100%);
            color: #ffffff;
            border: none;
            border-radius: 11px;
            font-weight: 700;
            box-shadow: 0 6px 16px rgba(255, 117, 33, 0.24);
        }
        .main .stButton > button[kind="primary"]:hover,
        .main .stFormSubmitButton > button:hover,
        .main .stDownloadButton > button:hover {
            background: linear-gradient(135deg, #e56212 0%, #ff7521 100%);
            color: #ffffff;
        }

        .main .stButton > button[kind="secondary"] {
            background: #ffffff;
            color: #0b418d;
            border: 1.5px solid #c2daf2;
            border-radius: 11px;
            font-weight: 600;
        }
        .main .stButton > button[kind="secondary"]:hover {
            background: #e7f2fc;
            border-color: #115cb2;
        }

        /* Inputs & Forms */
        .stTextInput input, .stNumberInput input, .stTextArea textarea, .stSelectbox > div > div {
            background-color: #f4f9ff !important;
            border-radius: 10px !important;
            border: 1.5px solid #d4e5f7 !important;
            color: #064091 !important;
        }
        div[data-testid="stForm"] {
            background: #ffffff;
            padding: 24px 26px;
            border-radius: 20px;
            border: 1px solid #d7e6f7;
            box-shadow: 0 10px 28px rgba(15, 52, 105, 0.08);
        }

        /* Custom Cards & Banners */
        .st-card {
            background: #ffffff;
            border-radius: 18px;
            border: 1px solid #d7e6f7;
            padding: 18px 20px;
            box-shadow: 0 4px 14px rgba(15, 52, 105, 0.06);
        }
        .st-banner {
            position: relative;
            border-radius: 20px;
            overflow: hidden;
            background: linear-gradient(90deg, #ffffff 0%, #f4faff 62%, rgba(255,255,255,0.75) 100%);
            border: 1px solid #d7e6f7;
            padding: 20px 26px;
            margin-bottom: 18px;
            box-shadow: 0 4px 14px rgba(15, 52, 105, 0.06);
            min-height: 112px;
        }
        .st-banner-img {
            position: absolute;
            right: 0; top: 0; bottom: 0;
            width: 38%; height: 100%;
            object-fit: cover; object-position: center 66%;
            -webkit-mask-image: linear-gradient(to right, transparent 0%, black 55%);
            mask-image: linear-gradient(to right, transparent 0%, black 55%);
            pointer-events: none;
        }
        .st-banner-title {
            position: relative; z-index: 2;
            max-width: 62%;
            font-size: 1.55rem; font-weight: 800; color: #0b418d; margin: 0; line-height: 1.25;
        }
        .st-banner-sub {
            position: relative; z-index: 2;
            max-width: 62%;
            font-size: 0.88rem; color: #5a7499; margin-top: 4px;
        }

        .st-kpi {
            background: #ffffff;
            border-radius: 16px;
            border: 1px solid #d7e6f7;
            padding: 16px 18px;
            box-shadow: 0 4px 14px rgba(15, 52, 105, 0.06);
        }
        .st-kpi-label { font-size: 0.82rem; font-weight: 600; color: #5a7499; }
        .st-kpi-value {
            font-size: 1.42rem; font-weight: 800; color: #0b418d;
            margin: 4px 0; white-space: nowrap; font-variant-numeric: tabular-nums;
        }
        .st-kpi-sub { font-size: 0.78rem; color: #5a7499; }

        .st-hero {
            position: relative;
            border-radius: 22px;
            overflow: hidden;
            padding: 36px 28px;
            text-align: center;
            color: #ffffff;
            margin: 14px 0 20px;
            box-shadow: 0 12px 32px rgba(15, 52, 105, 0.14);
            background-size: cover;
            background-position: center;
        }
        .st-hero h2 {
            font-size: 2.15rem; font-weight: 800; color: #ffffff;
            text-shadow: 0 4px 16px rgba(0, 0, 0, 0.4); margin-bottom: 6px;
        }
        .st-hero p {
            font-size: 0.98rem; color: rgba(255,255,255,0.95);
            text-shadow: 0 2px 10px rgba(0,0,0,0.4); margin-bottom: 0;
        }

        .st-pill {
            display: inline-block;
            padding: 4px 11px;
            border-radius: 999px;
            font-size: 0.76rem;
            font-weight: 700;
            white-space: nowrap;
        }
        .pill-mint { background: #5ce6a8; color: #064e32; }
        .pill-sky { background: #92d8ff; color: #063d66; }
        .pill-rose { background: #fde2e2; color: #9b1c1c; }
        .pill-amber { background: #fef3c7; color: #92400e; }

        .st-table-wrap {
            width: 100%;
            max-width: 100%;
            background: #ffffff;
            border-radius: 16px;
            border: 1px solid #d7e6f7;
            overflow-x: auto;
            box-shadow: 0 4px 14px rgba(15, 52, 105, 0.06);
        }
        table.sg-table {
            width: 100%; border-collapse: collapse; text-align: left;
        }
        table.sg-table th {
            background: #e7f2fc; color: #0b418d; font-size: 0.8rem;
            font-weight: 700; padding: 11px 10px; border-bottom: 1px solid #d7e6f7;
            white-space: nowrap;
        }
        table.sg-table td {
            padding: 10px 10px; font-size: 0.82rem; color: #1e3352;
            border-bottom: 1px solid #eef4fb; vertical-align: middle;
        }
        table.sg-table td.nw, table.sg-table th.nw {
            white-space: nowrap;
            font-variant-numeric: tabular-nums;
        }
        table.sg-table tr:hover td { background: #f7fbff; }

        .st-split-visual {
            position: relative;
            border-radius: 20px;
            overflow: hidden;
            min-height: 460px;
            padding: 28px;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            box-shadow: 0 12px 30px rgba(11, 65, 141, 0.14);
            background-size: cover;
            background-position: center;
        }
        .st-warning-box {
            background: #ffe4e4; color: #b91c1c; border: 1px solid #fecaca;
            border-radius: 12px; padding: 14px 16px; font-weight: 600; font-size: 0.9rem;
            margin: 12px 0 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_banner(title: str, subtitle: str) -> None:
    saigon_uri = _img_data_uri(SAIGON_IMG_PATH)
    img_tag = f'<img src="{saigon_uri}" class="st-banner-img" alt="Saigontourist" />' if saigon_uri else ""
    st.markdown(
        f"""
        <div class="st-banner">
          {img_tag}
          <h1 class="st-banner-title">{_esc(title)}</h1>
          <div class="st-banner-sub">{_esc(subtitle)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_login_screen(conn) -> None:
    """Màn hình 1: Đăng nhập quản trị theo thiết kế Canva."""
    saigon_uri = _img_data_uri(SAIGON_IMG_PATH)
    logo_uri = _img_data_uri(LOGO_PATH)

    col_hero, col_form = st.columns([1.15, 1], gap="large")
    with col_hero:
        bg_style = (
            f"background-image: linear-gradient(180deg, rgba(234,245,254,0.78) 0%, "
            f"rgba(15,52,105,0.18) 48%, rgba(10,38,80,0.68) 100%), url('{saigon_uri}');"
            if saigon_uri else "background: linear-gradient(135deg, #0f3469 0%, #115cb2 100%);"
        )
        logo_html = (
            f'<img src="{logo_uri}" style="width:54px;height:54px;border-radius:50%;background:#fff;padding:4px;box-shadow:0 4px 12px rgba(0,0,0,0.16);" />'
            if logo_uri else ""
        )
        st.markdown(
            f"""
            <div class="st-split-visual" style="{bg_style} min-height:510px;">
              <div style="display:flex;align-items:center;gap:14px;">
                {logo_html}
                <div>
                  <div style="font-size:1.8rem;font-weight:800;color:#0b418d;line-height:1.05;">SAIGONTOURIST</div>
                  <div style="font-size:0.9rem;font-weight:600;color:#064091;">Connect People – Explore the World</div>
                </div>
              </div>
              <div style="text-align:right;font-family:'Dancing Script',cursive;font-size:2.6rem;color:#ffffff;text-shadow:0 4px 16px rgba(10,38,80,0.75);line-height:1.05;">
                Travel More<br/>Live Better
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_form:
        st.markdown(
            """
            <div class="st-card" style="padding:22px 24px 10px;margin-bottom:12px;">
              <div style="font-size:1rem;color:#064091;font-weight:500;">Chào mừng bạn đến với</div>
              <div style="font-size:1.5rem;color:#0b418d;font-weight:800;line-height:1.15;">SAIGONTOURIST</div>
              <div style="font-size:0.82rem;color:#5a7499;margin-bottom:14px;">Tận hưởng bản sắc Việt</div>
              <h2 style="text-align:center;color:#0b418d;font-size:1.5rem;font-weight:700;margin:0;">Đăng nhập quản trị</h2>
              <p style="text-align:center;color:#5a7499;font-size:0.86rem;margin-top:4px;">Vui lòng nhập thông tin tài khoản của bạn</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if "login_user_prefill" not in st.session_state:
            st.session_state["login_user_prefill"] = ""
        if "login_pw_prefill" not in st.session_state:
            st.session_state["login_pw_prefill"] = ""

        with st.form("login_form"):
            username = st.text_input("Tên đăng nhập", value=st.session_state["login_user_prefill"], placeholder="Nhập tên đăng nhập")
            password = st.text_input("Mật khẩu", value=st.session_state["login_pw_prefill"], type="password", placeholder="Nhập mật khẩu")
            submitted = st.form_submit_button("Đăng nhập", use_container_width=True)

        if submitted:
            user = db.xac_thuc_tai_khoan(conn, username, password)
            if user:
                st.session_state["auth_user"] = user
                st.session_state["active_page"] = "home"
                st.rerun()
            else:
                st.error("Tên đăng nhập hoặc mật khẩu không chính xác. Vui lòng thử lại!")

        c1, c2 = st.columns([1.6, 1])
        c1.caption("Tài khoản mẫu: **admin** / **admin123**")
        if c2.button("Điền nhanh", use_container_width=True):
            st.session_state["login_user_prefill"] = "admin"
            st.session_state["login_pw_prefill"] = "admin123"
            st.rerun()


def render_sidebar() -> str:
    """Sidebar điều hướng thương hiệu Saigontourist."""
    logo_uri = _img_data_uri(LOGO_PATH)
    user = st.session_state["auth_user"]
    with st.sidebar:
        logo_tag = (
            f'<img src="{logo_uri}" style="width:40px;height:40px;border-radius:50%;background:#fff;padding:3px;object-fit:contain;" />'
            if logo_uri else ""
        )
        st.markdown(
            f"""
            <div style="display:flex;align-items:center;gap:11px;padding:4px 4px 16px;">
              {logo_tag}
              <div>
                <div style="font-size:1.05rem;font-weight:800;letter-spacing:0.4px;">SAIGONTOURIST</div>
                <div style="font-size:0.7rem;opacity:0.78;">Tận hưởng bản sắc Việt</div>
              </div>
            </div>
            <div style="font-size:0.72rem;font-weight:700;letter-spacing:1.2px;opacity:0.6;padding:0 4px 8px;">WORKSPACE</div>
            """,
            unsafe_allow_html=True,
        )

        nav_items = [
            ("home", "🏠  Trang chủ"),
            ("list", "🔍  Danh sách & tìm kiếm"),
            ("add", "➕  Nhập khách hàng mới"),
            ("edit", "🔄  Cập nhật thông tin"),
            ("delete", "🗑️  Xóa khách hàng"),
            ("management", "👥  Quản trị thông tin khách hàng"),
            ("settings", "⚙️  Cài đặt"),
        ]
        current = st.session_state.get("active_page", "home")
        for key, label in nav_items:
            if st.button(label, key=f"nav_{key}", type="primary" if current == key else "secondary", use_container_width=True):
                st.session_state["active_page"] = key
                st.rerun()

        st.markdown("---")
        st.markdown(
            f"""
            <div style="background:rgba(255,255,255,0.1);border-radius:12px;padding:10px 12px;margin-bottom:10px;">
              <div style="font-weight:700;font-size:0.86rem;">{_esc(user['ho_ten'])}</div>
              <div style="font-size:0.74rem;opacity:0.8;">{_esc(user['vai_tro'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("🚪  Đăng xuất", key="logout_btn", type="secondary", use_container_width=True):
            st.session_state.pop("auth_user", None)
            st.rerun()

    return st.session_state.get("active_page", "home")


def render_home(conn) -> None:
    """Màn hình 2: Trang chủ / Tổng quan."""
    render_page_banner(
        "Xin chào 👋  –  Kết nối khách hàng, Chạm đến hành trình",
        "YOUR NEXT JOURNEY STARTS HERE · Quản lý khách hàng hiệu quả – Kiến tạo hành trình trọn vẹn",
    )

    stats = db.lay_thong_ke_tong_quan(conn)
    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown(
            f"""
            <div class="st-kpi">
              <div class="st-kpi-label">👥 Tổng số khách hàng</div>
              <div class="st-kpi-value">{stats['tong_khach_hang']}</div>
              <div class="st-kpi-sub">Hồ sơ đang lưu trữ trong hệ thống</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k2:
        st.markdown(
            f"""
            <div class="st-kpi">
              <div class="st-kpi-label">✈️ Tổng số tour đang mở</div>
              <div class="st-kpi-value">{stats['tong_tour']}</div>
              <div class="st-kpi-sub"><strong>{stats['tour_sap_khoi_hanh']}</strong> tour sắp khởi hành</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with k3:
        st.markdown(
            f"""
            <div class="st-kpi">
              <div class="st-kpi-label">💰 Tổng giá trị đăng ký</div>
              <div class="st-kpi-value">{_fmt_vnd(stats['tong_doanh_thu'])}</div>
              <div class="st-kpi-sub">Đã thu: <strong>{_fmt_vnd(stats['da_thu'])}</strong></div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    halong_uri = _img_data_uri(HALONG_IMG_PATH)
    hero_bg = (
        f"background-image: linear-gradient(180deg, rgba(15,52,105,0.40) 0%, rgba(10,38,80,0.72) 100%), url('{halong_uri}');"
        if halong_uri else "background: linear-gradient(135deg, #0f3469 0%, #115cb2 100%);"
    )
    st.markdown(
        f"""
        <div class="st-hero" style="{hero_bg}">
          <h2>Đón Tết Dương Lịch 2027</h2>
          <p>Khởi đầu năm mới với những hành trình du lịch đầy cảm hứng cùng Lữ Hành Saigontourist!</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    cat_col1, cat_col2 = st.columns([2.7, 1.3])
    with cat_col1:
        selected_cat = st.radio(
            "Phân loại hành trình:",
            ["Tất cả", "Tour trong nước", "Tour nước ngoài", "Dịch vụ khác"],
            horizontal=True,
            label_visibility="collapsed",
        )
    with cat_col2:
        if st.button("Mở danh sách KH", type="primary", use_container_width=True):
            st.session_state["active_page"] = "list"
            st.rerun()

    tours = db.lay_danh_sach_tour(conn, "" if selected_cat == "Tất cả" else selected_cat)
    st.markdown(f"<h3 style='color:#0b418d;margin:8px 0 12px;'>Danh mục Tour nổi bật ({len(tours)})</h3>", unsafe_allow_html=True)

    if not tours:
        st.info("Chưa có tour nào trong phân loại này.")
        return

    cols = st.columns(3)
    for idx, t in enumerate(tours):
        con_cho = max(0, int(t["so_cho_toi_da"]) - int(t["da_dat"]))
        pill_cls = "pill-amber" if t["trang_thai"] == "Sắp khởi hành" else "pill-mint"
        with cols[idx % 3]:
            st.markdown(
                f"""
                <div class="st-card" style="margin-bottom:10px;min-height:195px;">
                  <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px;">
                    <span style="font-size:0.73rem;font-weight:700;color:#115cb2;background:#e7f2fc;padding:3px 8px;border-radius:6px;white-space:nowrap;">
                      {_esc(t['ma_tour'])} · {_esc(t['loai_tour'])}
                    </span>
                    <span class="st-pill {pill_cls}">{_esc(t['trang_thai'])}</span>
                  </div>
                  <div style="font-size:1rem;font-weight:700;color:#0b418d;margin:10px 0 4px;">{_esc(t['ten_tour'])}</div>
                  <div style="font-size:0.8rem;color:#5a7499;min-height:36px;">{_esc(t['mo_ta'])}</div>
                  <div style="font-size:0.8rem;color:#1e3352;margin-top:8px;">
                    Khởi hành: <strong>{_esc(t['ngay_khoi_hanh'])}</strong> · <strong>{_esc(t['so_ngay'])}</strong> · Còn <strong>{con_cho}</strong>/{t['so_cho_toi_da']} chỗ
                  </div>
                  <div style="font-size:1.05rem;font-weight:800;color:#ff7521;margin-top:8px;">{_fmt_vnd(t['gia_tour'])}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if st.button("Đăng ký khách vào tour này", key=f"book_home_{t['ma_tour']}", use_container_width=True):
                st.session_state["preselected_tour"] = t["ma_tour"]
                st.session_state["active_page"] = "add"
                st.rerun()


def render_list(conn) -> None:
    """Màn hình 3: Danh sách & tìm kiếm khách hàng + Xuất Excel."""
    render_page_banner(
        "Danh sách khách hàng",
        "Tra cứu nhanh theo Mã KH, họ tên, số điện thoại hoặc tên tour đăng ký",
    )

    tours = db.lay_danh_sach_tour(conn)
    tour_opts = {"": "Tất cả tour"} | {t["ma_tour"]: t["ten_tour"] for t in tours}

    c1, c2, c3 = st.columns([2.2, 1.3, 1.1])
    with c1:
        kw = st.text_input("Tìm kiếm", placeholder="Tìm theo Mã KH, họ tên, SĐT hoặc tên tour...", label_visibility="collapsed")
    with c2:
        selected_tour = st.selectbox(
            "Lọc theo tour",
            options=list(tour_opts.keys()),
            format_func=lambda k: tour_opts[k],
            label_visibility="collapsed",
        )
    with c3:
        if st.button("➕ Thêm mới", type="primary", use_container_width=True):
            st.session_state["active_page"] = "add"
            st.rerun()

    rows = db.lay_khach_hang_kem_tour(conn, keyword=kw, ma_tour=selected_tour)
    if not rows:
        st.info("Không tìm thấy khách hàng nào phù hợp.")
        return

    page_size = 7
    total_pages = max(1, (len(rows) + page_size - 1) // page_size)
    page = st.session_state.get("list_page", 1)
    if page > total_pages:
        page = 1
    slice_rows = rows[(page - 1) * page_size : page * page_size]

    tbody_html = "".join(
        f"""
        <tr>
          <td><strong style="color:#0b418d;">{_esc(r['ma_kh'])}</strong></td>
          <td><strong>{_esc(r['ho_ten'])}</strong></td>
          <td>{_esc(r['email'])}</td>
          <td>{_esc(r['sdt'])}</td>
          <td><span class="st-pill {'pill-mint' if r['ma_tour'] else 'pill-sky'}">{_esc(r['ten_tour'])}</span></td>
        </tr>
        """
        for r in slice_rows
    )
    st.markdown(
        f"""
        <div class="st-table-wrap">
          <table class="sg-table">
            <thead>
              <tr>
                <th>Mã khách hàng</th>
                <th>Họ và tên</th>
                <th>Email</th>
                <th>Số điện thoại</th>
                <th>Tour đăng kí</th>
              </tr>
            </thead>
            <tbody>{tbody_html}</tbody>
          </table>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    f_left, f_mid, f_right = st.columns([1.6, 1.2, 1.6])
    with f_left:
        xlsx_bytes = export_xlsx.tao_file_xlsx(
            ["Mã KH", "Họ và tên", "Ngày sinh", "Giới tính", "Số điện thoại", "Email", "Địa chỉ", "Tour đăng ký", "Ghi chú"],
            [[r["ma_kh"], r["ho_ten"], r["ngay_sinh"], r["gioi_tinh"], r["sdt"], r["email"], r["dia_chi"], r["ten_tour"], r.get("ghi_chu", "")] for r in rows],
            sheet_name="DanhSachKhachHang",
        )
        st.download_button(
            "📥 Xuất Excel (.xlsx)",
            data=xlsx_bytes,
            file_name=f"Saigontourist_KhachHang_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    with f_mid:
        if total_pages > 1:
            new_page = st.number_input(f"Trang (1 - {total_pages})", min_value=1, max_value=total_pages, value=page, step=1)
            if new_page != page:
                st.session_state["list_page"] = int(new_page)
                st.rerun()
        else:
            st.caption(f"Hiển thị **{len(rows)}** khách hàng")

    with f_right:
        quick_code = st.selectbox(
            "Thao tác nhanh với mã KH:",
            options=[r["ma_kh"] for r in slice_rows],
            format_func=lambda m: f"Chọn {m}",
            label_visibility="collapsed",
        )
        qa, qb = st.columns(2)
        if qa.button("✏️ Sửa", use_container_width=True):
            st.session_state["selected_edit_ma"] = quick_code
            st.session_state["active_page"] = "edit"
            st.rerun()
        if qb.button("🗑️ Xóa", use_container_width=True):
            st.session_state["selected_delete_ma"] = quick_code
            st.session_state["active_page"] = "delete"
            st.rerun()


def render_add(conn) -> None:
    """Màn hình 4: Nhập khách hàng mới."""
    saigon_uri = _img_data_uri(SAIGON_IMG_PATH)
    tours = db.lay_danh_sach_tour(conn)
    tour_opts = {"": "-- Chưa đăng ký tour --"} | {t["ma_tour"]: f"{t['ten_tour']} ({_fmt_vnd(t['gia_tour'])})" for t in tours}
    tour_keys = list(tour_opts.keys())
    pre_tour = st.session_state.pop("preselected_tour", "")
    default_tour_idx = tour_keys.index(pre_tour) if pre_tour in tour_keys else 0

    col_left, col_right = st.columns([0.9, 1.2], gap="large")
    with col_left:
        bg = (
            f"background-image: linear-gradient(180deg, rgba(234,245,254,0.92) 0%, rgba(234,245,254,0.38) 42%, rgba(15,52,105,0.45) 100%), url('{saigon_uri}');"
            if saigon_uri else "background: linear-gradient(135deg, #0f3469 0%, #115cb2 100%);"
        )
        st.markdown(
            f"""
            <div class="st-split-visual" style="{bg}">
              <div>
                <h2 style="font-size:1.95rem;font-weight:800;color:#0b418d;margin:0;">Thêm khách hàng</h2>
                <p style="color:#064091;font-size:0.92rem;margin-top:6px;">
                  Nhập thông tin khách hàng để lưu vào hệ thống quản trị Saigontourist
                </p>
              </div>
              <div style="color:#ffffff;font-size:0.86rem;font-weight:500;">
                Hồ sơ khách hàng được đồng bộ trực tiếp với cơ sở dữ liệu tour &amp; công nợ.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_right:
        suggested = db.goi_y_ma_kh_tiep_theo(conn)
        with st.form("form_them_kh"):
            r1a, r1b = st.columns(2)
            ma_kh = r1a.text_input("Mã khách hàng *", value=suggested, max_chars=6, help="Gồm chữ và số, tối đa 6 ký tự (VD: KH009)").strip().upper()
            ho_ten = r1b.text_input("Họ và tên *", placeholder="Nguyễn Văn A")

            r2a, r2b = st.columns(2)
            ngay_sinh = r2a.text_input("Ngày sinh (dd/mm/yyyy) *", placeholder="25/03/1995")
            gioi_tinh = r2b.selectbox("Giới tính *", ["Nam", "Nữ"])

            r3a, r3b = st.columns(2)
            email = r3a.text_input("Email *", placeholder="khachhang@gmail.com")
            sdt = r3b.text_input("Số điện thoại (10 số) *", max_chars=10, placeholder="0912345678")

            dia_chi = st.text_input("Địa chỉ *", placeholder="Quận 1, TP. Hồ Chí Minh")

            r4a, r4b = st.columns(2)
            ma_tour = r4a.selectbox("Tour đăng kí", options=tour_keys, index=default_tour_idx, format_func=lambda k: tour_opts[k])
            da_thanh_toan = r4b.number_input("Đã thanh toán (VNĐ)", min_value=0, step=100000, value=0)

            ghi_chu = st.text_area("Ghi chú", placeholder="Yêu cầu đặc biệt về ăn uống, phòng nghỉ, ghế ngồi...")

            b1, b2 = st.columns([1, 1])
            cancel = b1.form_submit_button("Hủy", use_container_width=True)
            submitted = b2.form_submit_button("Lưu khách hàng", use_container_width=True)

        if cancel:
            st.session_state["active_page"] = "list"
            st.rerun()

        if submitted:
            payload = {
                "ma_kh": ma_kh,
                "ho_ten": ho_ten.strip(),
                "ngay_sinh": _normalize_date(ngay_sinh),
                "gioi_tinh": gioi_tinh,
                "sdt": sdt.strip(),
                "email": email.strip(),
                "dia_chi": dia_chi.strip(),
                "ghi_chu": ghi_chu.strip(),
            }
            errors: Dict[str, str] = val.kiem_tra_khach_hang_form(payload, kiem_tra_ma=True)
            if not errors.get("ma_kh") and db.kiem_tra_ton_tai(conn, ma_kh):
                errors["ma_kh"] = f"Mã khách hàng {ma_kh} đã tồn tại trong hệ thống."

            if errors:
                for msg in errors.values():
                    st.error(msg)
            else:
                db.them_khach_hang(conn, payload)
                if ma_tour:
                    db.them_dang_ky_tour(conn, ma_kh, ma_tour, 1, int(da_thanh_toan), "Đang tham gia", payload["ghi_chu"])
                st.success(f"Đã thêm khách hàng {payload['ho_ten']} ({ma_kh}) thành công!")


def render_edit(conn) -> None:
    """Màn hình 5: Cập nhật thông tin khách hàng."""
    customers = db.lay_khach_hang_kem_tour(conn)
    if not customers:
        st.info("Chưa có khách hàng nào trong hệ thống.")
        return

    tours = db.lay_danh_sach_tour(conn)
    tour_opts = {"": "-- Giữ nguyên / Chưa chọn --"} | {t["ma_tour"]: f"{t['ten_tour']} ({_fmt_vnd(t['gia_tour'])})" for t in tours}
    tour_keys = list(tour_opts.keys())

    codes = [c["ma_kh"] for c in customers]
    pre_code = st.session_state.get("selected_edit_ma", codes[0])
    default_idx = codes.index(pre_code) if pre_code in codes else 0

    halong_uri = _img_data_uri(HALONG_IMG_PATH)
    col_left, col_right = st.columns([0.9, 1.2], gap="large")
    with col_left:
        bg = (
            f"background-image: linear-gradient(180deg, rgba(234,245,254,0.92) 0%, rgba(234,245,254,0.40) 45%, rgba(15,52,105,0.45) 100%), url('{halong_uri}');"
            if halong_uri else "background: linear-gradient(135deg, #0f3469 0%, #115cb2 100%);"
        )
        st.markdown(
            f"""
            <div class="st-split-visual" style="{bg}; min-height:260px; margin-bottom:12px;">
              <div>
                <h2 style="font-size:1.9rem;font-weight:800;color:#0b418d;margin:0;">Cập nhật thông tin khách hàng</h2>
                <p style="color:#064091;font-size:0.9rem;margin-top:6px;">
                  Chọn khách hàng bên dưới để chỉnh sửa hồ sơ hoặc thay đổi tour đăng ký
                </p>
              </div>
              <div style="color:#ffffff;font-size:0.84rem;">Mã khách hàng không thay đổi khi cập nhật.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        selected_code = st.selectbox(
            "Chọn khách hàng cần cập nhật:",
            options=codes,
            index=default_idx,
            format_func=lambda m: next((f"{c['ma_kh']} – {c['ho_ten']}" for c in customers if c["ma_kh"] == m), m),
        )
        st.session_state["selected_edit_ma"] = selected_code

    kh = next(c for c in customers if c["ma_kh"] == selected_code)
    cur_tour_idx = tour_keys.index(kh["ma_tour"]) if kh.get("ma_tour") in tour_keys else 0

    with col_right:
        with st.form("form_cap_nhat"):
            r1a, r1b = st.columns(2)
            r1a.text_input("Mã khách hàng", value=kh["ma_kh"], disabled=True)
            ho_ten = r1b.text_input("Họ và tên *", value=kh["ho_ten"])

            r2a, r2b = st.columns(2)
            ngay_sinh = r2a.text_input("Ngày sinh (dd/mm/yyyy) *", value=kh["ngay_sinh"])
            gioi_tinh = r2b.selectbox("Giới tính *", ["Nam", "Nữ"], index=0 if kh["gioi_tinh"] == "Nam" else 1)

            r3a, r3b = st.columns(2)
            email = r3a.text_input("Email *", value=kh["email"])
            sdt = r3b.text_input("Số điện thoại *", value=kh["sdt"], max_chars=10)

            r4a, r4b = st.columns(2)
            dia_chi = r4a.text_input("Địa chỉ *", value=kh["dia_chi"])
            ma_tour = r4b.selectbox("Tour đăng kí", options=tour_keys, index=cur_tour_idx, format_func=lambda k: tour_opts[k])

            ghi_chu = st.text_area("Ghi chú", value=kh.get("ghi_chu", ""))

            b1, b2 = st.columns(2)
            cancel = b1.form_submit_button("Hủy", use_container_width=True)
            saved = b2.form_submit_button("Lưu thay đổi", use_container_width=True)

        if cancel:
            st.session_state["active_page"] = "list"
            st.rerun()

        if saved:
            payload = {
                "ho_ten": ho_ten.strip(),
                "ngay_sinh": _normalize_date(ngay_sinh),
                "gioi_tinh": gioi_tinh,
                "sdt": sdt.strip(),
                "email": email.strip(),
                "dia_chi": dia_chi.strip(),
                "ghi_chu": ghi_chu.strip(),
            }
            errors = val.kiem_tra_khach_hang_form(payload, kiem_tra_ma=False)
            if errors:
                for msg in errors.values():
                    st.error(msg)
            else:
                db.cap_nhat_khach_hang(conn, kh["ma_kh"], payload)
                if ma_tour:
                    db.gan_hoac_cap_nhat_tour_kh(conn, kh["ma_kh"], ma_tour)
                st.success(f"Thông tin khách hàng {kh['ma_kh']} đã được cập nhật!")


def render_delete(conn) -> None:
    """Màn hình 6: Xóa khách hàng."""
    render_page_banner(
        "Xóa khách hàng",
        "Xóa khách hàng khỏi hệ thống (hiển thị chi tiết và xác nhận trước khi xóa)",
    )

    customers = db.lay_khach_hang_kem_tour(conn)
    if not customers:
        st.info("Danh sách khách hàng đang trống.")
        return

    col_left, col_right = st.columns([1.2, 1], gap="large")
    with col_left:
        kw = st.text_input("Tìm khách hàng cần xóa", placeholder="Tìm theo Mã KH, họ tên, SĐT hoặc tour...")
        filtered = [
            c for c in customers
            if not kw.strip()
            or kw.strip().lower() in c["ma_kh"].lower()
            or kw.strip().lower() in c["ho_ten"].lower()
            or kw.strip().lower() in c["sdt"].lower()
            or kw.strip().lower() in (c.get("ten_tour") or "").lower()
        ]
        if not filtered:
            st.warning("Không tìm thấy khách hàng phù hợp.")
            return

        codes = [c["ma_kh"] for c in filtered]
        pre = st.session_state.get("selected_delete_ma", codes[0])
        idx = codes.index(pre) if pre in codes else 0
        chosen_code = st.radio(
            "Chọn khách hàng cần xóa:",
            options=codes,
            index=idx,
            format_func=lambda m: next((f"{c['ma_kh']} · {c['ho_ten']} ({c['sdt']})" for c in filtered if c["ma_kh"] == m), m),
        )
        st.session_state["selected_delete_ma"] = chosen_code

    kh = next(c for c in filtered if c["ma_kh"] == chosen_code)
    with col_right:
        st.markdown(
            f"""
            <div class="st-card">
              <h3 style="color:#0b418d;margin-top:0;">Thông tin khách hàng được chọn</h3>
              <table class="sg-table" style="margin-top:10px;">
                <tr><th style="width:120px;">Mã KH</th><td><strong>{_esc(kh['ma_kh'])}</strong></td></tr>
                <tr><th>Họ và tên</th><td>{_esc(kh['ho_ten'])}</td></tr>
                <tr><th>SĐT</th><td>{_esc(kh['sdt'])}</td></tr>
                <tr><th>Email</th><td>{_esc(kh['email'])}</td></tr>
                <tr><th>Tour đăng kí</th><td>{_esc(kh['ten_tour'])}</td></tr>
              </table>
              <div class="st-warning-box">
                ⚠️ Bạn có chắc chắn muốn xóa khách hàng <strong>{_esc(kh['ma_kh'])} – {_esc(kh['ho_ten'])}</strong> không?
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        b1, b2 = st.columns(2)
        if b1.button("Hủy", use_container_width=True):
            st.session_state["active_page"] = "list"
            st.rerun()
        if b2.button("🗑️ Xác nhận xóa khách hàng", type="primary", use_container_width=True):
            db.xoa_khach_hang(conn, kh["ma_kh"])
            st.session_state.pop("selected_delete_ma", None)
            st.success(f"Đã xóa khách hàng {kh['ma_kh']} thành công!")
            st.rerun()


def render_management(conn) -> None:
    """Màn hình 7: Quản trị thông tin khách hàng (Lịch sử tour, Nhắc việc, Công nợ)."""
    render_page_banner(
        "Quản trị thông tin khách hàng",
        "Theo dõi lịch sử đăng kí tour, nhắc việc khởi hành và thanh toán công nợ",
    )

    customers = db.lay_tat_ca_khach_hang(conn)
    tours = db.lay_danh_sach_tour(conn)
    bookings = db.lay_lich_su_dang_ky(conn)
    notifs = db.lay_thong_bao(conn)

    with st.expander("➕ Đăng ký tour mới cho khách hàng"):
        if customers and tours:
            with st.form("form_new_booking"):
                c1, c2, c3, c4 = st.columns([1.4, 1.6, 0.8, 1.2])
                kh_sel = c1.selectbox("Khách hàng", [c["ma_kh"] for c in customers], format_func=lambda m: next((f"{x['ma_kh']} - {x['ho_ten']}" for x in customers if x["ma_kh"] == m), m))
                tour_sel = c2.selectbox("Tour du lịch", [t["ma_tour"] for t in tours], format_func=lambda m: next((f"{x['ten_tour']} ({_fmt_vnd(x['gia_tour'])})" for x in tours if x["ma_tour"] == m), m))
                qty = c3.number_input("Số khách", min_value=1, value=1)
                paid = c4.number_input("Đã thanh toán", min_value=0, step=100000, value=0)
                status = st.selectbox("Trạng thái tour", ["Chờ khởi hành", "Đang tham gia", "Đã hoàn thành"])
                if st.form_submit_button("Xác nhận đăng ký tour"):
                    db.them_dang_ky_tour(conn, kh_sel, tour_sel, int(qty), int(paid), status)
                    st.success("Đã tạo đăng ký tour thành công!")
                    st.rerun()

    tab_hist, tab_rem, tab_pay = st.tabs(["📅 Lịch sử đăng kí Tour", "🔔 Nhắc việc & Thông báo", "💳 Thanh toán và công nợ"])

    with tab_hist:
        if not bookings:
            st.info("Chưa có lịch sử đăng ký tour.")
        else:
            rows_html = ""
            for b in bookings:
                pcls = "pill-mint" if b["trang_thai_tour"] == "Đã hoàn thành" else ("pill-rose" if b["trang_thai_tour"] == "Chờ khởi hành" else "pill-sky")
                rows_html += (
                    f"<tr>"
                    f"<td><strong style='color:#0b418d;'>{_esc(b['ma_kh'])}</strong></td>"
                    f"<td><strong>{_esc(b['ho_ten'])}</strong></td>"
                    f"<td>{_esc(b['ten_tour'])}</td>"
                    f"<td>{_esc(b['ngay_dang_ky'])}</td>"
                    f"<td><span class='st-pill {pcls}'>{_esc(b['trang_thai_tour'])}</span></td>"
                    f"</tr>"
                )
            st.markdown(
                f"""
                <div class="st-table-wrap">
                  <table class="sg-table">
                    <thead><tr><th>Mã KH</th><th>Họ và tên</th><th>Tour đăng kí</th><th>Ngày đăng kí</th><th>Trạng thái</th></tr></thead>
                    <tbody>{rows_html}</tbody>
                  </table>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with tab_rem:
        with st.form("form_add_notif"):
            nc1, nc2 = st.columns([4, 1])
            new_title = nc1.text_input("Nội dung nhắc việc mới", placeholder="VD: Nhắc Tour Đà Lạt khởi hành cuối tuần...", label_visibility="collapsed")
            if nc2.form_submit_button("Thêm", use_container_width=True) and new_title.strip():
                db.them_thong_bao(conn, new_title.strip(), "tour")
                st.rerun()

        for n in notifs:
            c_txt, c_act1, c_act2 = st.columns([4.2, 1.1, 0.9])
            opacity = "0.6" if n["da_doc"] else "1"
            status_lbl = "Đã xem" if n["da_doc"] else "Chưa đọc"
            c_txt.markdown(
                f"""
                <div class="st-card" style="padding:12px 14px;opacity:{opacity};margin-bottom:8px;">
                  <div style="font-weight:600;color:#0b418d;">✈️ {_esc(n['tieu_de'])}</div>
                  <div style="font-size:0.76rem;color:#5a7499;">{_esc(n['ngay_tao'])} · {status_lbl}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if not n["da_doc"] and c_act1.button("Đã xem", key=f"read_n_{n['id']}", use_container_width=True):
                db.danh_dau_da_doc(conn, n["id"])
                st.rerun()
            if c_act2.button("Xóa", key=f"del_n_{n['id']}", use_container_width=True):
                db.xoa_thong_bao(conn, n["id"])
                st.rerun()

    with tab_pay:
        if not bookings:
            st.info("Chưa có dữ liệu thanh toán.")
        else:
            p_html = ""
            for b in bookings:
                done = b["con_no"] <= 0
                pcls = "pill-mint" if done else "pill-rose"
                debt_color = "#0b6b43" if done else "#b91c1c"
                p_html += (
                    f"<tr>"
                    f"<td class='nw'><strong style='color:#0b418d;'>{_esc(b['ma_kh'])}</strong></td>"
                    f"<td><strong>{_esc(b['ho_ten'])}</strong></td>"
                    f"<td>{_esc(b['ten_tour'])}</td>"
                    f"<td class='nw'><strong>{_fmt_vnd(b['tong_tien'])}</strong></td>"
                    f"<td class='nw'>{_fmt_vnd(b['da_thanh_toan'])}</td>"
                    f"<td class='nw' style='color:{debt_color};font-weight:700;'>{_fmt_vnd(b['con_no'])}</td>"
                    f"<td class='nw'><span class='st-pill {pcls}'>{_esc(b['trang_thai_thanh_toan'])}</span></td>"
                    f"</tr>"
                )
            st.markdown(
                f"""
                <div class="st-table-wrap">
                  <table class="sg-table">
                    <thead><tr><th>Mã KH</th><th>Họ và tên</th><th>Tour đăng kí</th><th>Tổng tiền</th><th>Đã thanh toán</th><th>Còn nợ</th><th>Trạng thái</th></tr></thead>
                    <tbody>{p_html}</tbody>
                  </table>
                </div>
                """,
                unsafe_allow_html=True,
            )

            st.write("")
            with st.form("form_update_pay"):
                st.markdown("**Cập nhật thanh toán / trạng thái đơn**")
                bid = st.selectbox(
                    "Chọn đơn đăng ký:",
                    options=[b["id"] for b in bookings],
                    format_func=lambda i: next((f"#{x['id']} | {x['ma_kh']} – {x['ho_ten']} ({x['ten_tour']})" for x in bookings if x["id"] == i), str(i)),
                )
                sel_b = next(b for b in bookings if b["id"] == bid)
                uc1, uc2 = st.columns(2)
                new_paid = uc1.number_input("Số tiền đã thanh toán (VNĐ)", min_value=0, max_value=int(sel_b["tong_tien"]), value=int(sel_b["da_thanh_toan"]), step=100000)
                st_opts = ["Chờ khởi hành", "Đang tham gia", "Đã hoàn thành"]
                st_idx = st_opts.index(sel_b["trang_thai_tour"]) if sel_b["trang_thai_tour"] in st_opts else 0
                new_status = uc2.selectbox("Trạng thái tour", st_opts, index=st_idx)
                if st.form_submit_button("Lưu cập nhật thanh toán"):
                    db.cap_nhat_booking(conn, bid, trang_thai_tour=new_status, da_thanh_toan=int(new_paid))
                    st.success("Đã cập nhật thanh toán thành công!")
                    st.rerun()


def render_settings(conn) -> None:
    """Màn hình 8: Cài đặt hệ thống & Danh mục Tour."""
    render_page_banner(
        "Cài đặt hệ thống & Danh mục Tour",
        "Quản lý danh sách tour du lịch và bảo mật tài khoản quản trị",
    )

    col_tours, col_pw = st.columns([1.4, 1], gap="large")
    with col_tours:
        tours = db.lay_danh_sach_tour(conn)
        rows_html = "".join(
            f"<tr><td><strong>{_esc(t['ma_tour'])}</strong></td><td>{_esc(t['ten_tour'])}</td><td>{_esc(t['loai_tour'])}</td><td>{_esc(t['ngay_khoi_hanh'])} ({_esc(t['so_ngay'])})</td><td><strong>{_fmt_vnd(t['gia_tour'])}</strong></td></tr>"
            for t in tours
        )
        st.markdown(
            f"""
            <div class="st-table-wrap" style="margin-bottom:14px;">
              <table class="sg-table">
                <thead><tr><th>Mã</th><th>Tên tour</th><th>Phân loại</th><th>Khởi hành</th><th>Giá</th></tr></thead>
                <tbody>{rows_html}</tbody>
              </table>
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.form("form_add_tour"):
            st.markdown("**Thêm Tour mới**")
            t1, t2 = st.columns(2)
            ma_t = t1.text_input("Mã Tour *", placeholder="T008").strip().upper()
            ten_t = t2.text_input("Tên Tour *", placeholder="Sapa – Fansipan 3N2Đ").strip()
            t3, t4 = st.columns(2)
            loai_t = t3.selectbox("Loại Tour", ["Tour trong nước", "Tour nước ngoài", "Dịch vụ khác"])
            ngay_t = t4.text_input("Ngày khởi hành *", placeholder="15/01/2027").strip()
            t5, t6 = st.columns(2)
            songay_t = t5.text_input("Thời lượng *", placeholder="3N2Đ").strip()
            gia_t = t6.number_input("Giá Tour (VNĐ) *", min_value=100000, step=100000, value=5500000)
            if st.form_submit_button("+ Lưu Tour mới"):
                if not ma_t or not ten_t or not ngay_t or not songay_t:
                    st.error("Vui lòng điền đầy đủ thông tin tour.")
                elif conn.execute("SELECT 1 FROM tours WHERE ma_tour = ?", (ma_t,)).fetchone():
                    st.error(f"Mã tour {ma_t} đã tồn tại.")
                else:
                    db.them_tour(conn, {
                        "ma_tour": ma_t,
                        "ten_tour": ten_t,
                        "loai_tour": loai_t,
                        "ngay_khoi_hanh": _normalize_date(ngay_t),
                        "so_ngay": songay_t,
                        "gia_tour": int(gia_t),
                        "so_cho_toi_da": 30,
                    })
                    st.success(f"Đã thêm tour {ten_t}!")
                    st.rerun()

    with col_pw:
        with st.form("form_change_pw"):
            st.markdown("**Đổi mật khẩu quản trị**")
            old_pw = st.text_input("Mật khẩu hiện tại", type="password")
            new_pw = st.text_input("Mật khẩu mới (tối thiểu 6 ký tự)", type="password")
            if st.form_submit_button("Cập nhật mật khẩu", use_container_width=True):
                if len(new_pw) < 6:
                    st.error("Mật khẩu mới phải có ít nhất 6 ký tự.")
                elif db.doi_mat_khau(conn, st.session_state["auth_user"]["username"], old_pw, new_pw):
                    st.success("Đã đổi mật khẩu quản trị thành công!")
                else:
                    st.error("Mật khẩu hiện tại không chính xác.")


def main() -> None:
    inject_theme_css()
    conn = get_db_connection()

    if "auth_user" not in st.session_state:
        render_login_screen(conn)
        return

    page = render_sidebar()
    if page == "home":
        render_home(conn)
    elif page == "list":
        render_list(conn)
    elif page == "add":
        render_add(conn)
    elif page == "edit":
        render_edit(conn)
    elif page == "delete":
        render_delete(conn)
    elif page == "management":
        render_management(conn)
    elif page == "settings":
        render_settings(conn)


if __name__ == "__main__":
    main()
