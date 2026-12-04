import os
import secrets
from datetime import datetime
from typing import Any, Dict

import uvicorn
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

import export_xlsx
import khach_hang_db as db
import validator as val

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Khởi tạo hoặc đọc secret key cục bộ để giữ phiên đăng nhập ổn định
_SECRET_FILE = os.path.join(BASE_DIR, ".session_secret")
if os.environ.get("SAIGONTOURIST_SECRET"):
    SECRET_KEY = os.environ["SAIGONTOURIST_SECRET"].strip()
elif os.path.exists(_SECRET_FILE):
    with open(_SECRET_FILE, "r", encoding="utf-8") as f:
        SECRET_KEY = f.read().strip() or secrets.token_hex(32)
else:
    SECRET_KEY = secrets.token_hex(32)
    with open(_SECRET_FILE, "w", encoding="utf-8") as f:
        f.write(SECRET_KEY)

serializer = URLSafeTimedSerializer(SECRET_KEY)
SESSION_COOKIE = "saigontourist_session"
SESSION_MAX_AGE = 60 * 60 * 12  # 12 giờ

conn = db.ket_noi_csdl()


def _normalize_date(raw: str) -> str:
    """Chuyển ngày yyyy-mm-dd (nếu từ input date) sang dd/mm/yyyy để đồng bộ CSDL."""
    s = (raw or "").strip()
    if len(s) == 10 and s[4] == "-" and s[7] == "-":
        try:
            return datetime.strptime(s, "%Y-%m-%d").strftime("%d/%m/%Y")
        except ValueError:
            return s
    return s


def _get_user(request: Request) -> Dict[str, str] | None:
    """Giải mã cookie phiên đăng nhập, trả về thông tin user hoặc None."""
    token = request.cookies.get(SESSION_COOKIE)
    if not token:
        return None
    try:
        data = serializer.loads(token, max_age=SESSION_MAX_AGE)
        if isinstance(data, dict) and data.get("username"):
            return data
    except (BadSignature, SignatureExpired):
        return None
    return None


def _require_auth_api(request: Request) -> Dict[str, str] | JSONResponse:
    """Kiểm tra xác thực cho các endpoint API."""
    user = _get_user(request)
    if not user:
        return JSONResponse({"ok": False, "message": "Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại."}, status_code=401)
    return user


# --- TRANG HTML ---

async def login_page(request: Request) -> Response:
    if _get_user(request):
        return RedirectResponse(url="/", status_code=302)
    return templates.TemplateResponse(request, "login.html", {"error": ""})


async def login_submit(request: Request) -> Response:
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        body = await request.json()
        username = str(body.get("username", "")).strip()
        password = str(body.get("password", ""))
        user = db.xac_thuc_tai_khoan(conn, username, password)
        if not user:
            return JSONResponse({"ok": False, "message": "Tên đăng nhập hoặc mật khẩu không đúng."}, status_code=401)
        token = serializer.dumps(user)
        resp = JSONResponse({"ok": True, "user": user})
        resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", max_age=SESSION_MAX_AGE)
        return resp

    form = await request.form()
    username = str(form.get("username", "")).strip()
    password = str(form.get("password", ""))
    user = db.xac_thuc_tai_khoan(conn, username, password)
    if not user:
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Tên đăng nhập hoặc mật khẩu không chính xác. Vui lòng thử lại!", "username": username},
            status_code=401,
        )
    token = serializer.dumps(user)
    resp = RedirectResponse(url="/", status_code=302)
    resp.set_cookie(SESSION_COOKIE, token, httponly=True, samesite="lax", max_age=SESSION_MAX_AGE)
    return resp


async def logout_route(request: Request) -> Response:
    resp = RedirectResponse(url="/login", status_code=302)
    resp.delete_cookie(SESSION_COOKIE)
    return resp


async def dashboard_page(request: Request) -> Response:
    user = _get_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(request, "index.html", {"user": user})


# --- API TỔNG QUAN & TOURS ---

async def api_overview(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    stats = db.lay_thong_ke_tong_quan(conn)
    tours = db.lay_danh_sach_tour(conn)
    recent = db.lay_lich_su_dang_ky(conn)[:5]
    return JSONResponse({"ok": True, "stats": stats, "tours": tours, "recent_bookings": recent})


async def api_tours_list(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    loai = request.query_params.get("loai_tour", "")
    return JSONResponse({"ok": True, "tours": db.lay_danh_sach_tour(conn, loai)})


async def api_tours_create(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    data = await request.json()
    ma_tour = str(data.get("ma_tour", "")).strip().upper()
    ten_tour = str(data.get("ten_tour", "")).strip()
    loai_tour = str(data.get("loai_tour", "Tour trong nước")).strip()
    ngay_kh = _normalize_date(str(data.get("ngay_khoi_hanh", "")))
    so_ngay = str(data.get("so_ngay", "")).strip()
    try:
        gia_tour = int(data.get("gia_tour", 0))
        so_cho = int(data.get("so_cho_toi_da", 30))
    except (TypeError, ValueError):
        return JSONResponse({"ok": False, "message": "Giá tour và số chỗ phải là số hợp lệ."}, status_code=400)

    if not ma_tour or not ten_tour or not ngay_kh or not so_ngay or gia_tour <= 0:
        return JSONResponse({"ok": False, "message": "Vui lòng nhập đầy đủ thông tin tour và giá tour > 0."}, status_code=400)

    existing = conn.execute("SELECT 1 FROM tours WHERE ma_tour = ?", (ma_tour,)).fetchone()
    if existing:
        return JSONResponse({"ok": False, "message": f"Mã tour {ma_tour} đã tồn tại."}, status_code=409)

    db.them_tour(conn, {
        "ma_tour": ma_tour,
        "ten_tour": ten_tour,
        "loai_tour": loai_tour,
        "ngay_khoi_hanh": ngay_kh,
        "so_ngay": so_ngay,
        "gia_tour": gia_tour,
        "so_cho_toi_da": max(1, so_cho),
        "mo_ta": str(data.get("mo_ta", "")),
        "trang_thai": str(data.get("trang_thai", "Đang mở bán")),
    })
    return JSONResponse({"ok": True, "message": f"Đã thêm tour {ten_tour} thành công!"})


async def api_tours_delete(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    ma_tour = request.path_params["ma_tour"].strip().upper()
    if db.xoa_tour(conn, ma_tour):
        return JSONResponse({"ok": True, "message": f"Đã xóa tour {ma_tour}."})
    return JSONResponse({"ok": False, "message": "Không tìm thấy mã tour."}, status_code=404)


# --- API KHÁCH HÀNG ---

async def api_customers_list(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    q = request.query_params.get("q", "")
    ma_tour = request.query_params.get("ma_tour", "")
    rows = db.lay_khach_hang_kem_tour(conn, keyword=q, ma_tour=ma_tour)
    return JSONResponse({"ok": True, "customers": rows, "total": len(rows)})


async def api_customers_next_code(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    return JSONResponse({"ok": True, "next_code": db.goi_y_ma_kh_tiep_theo(conn)})


async def api_customers_create(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    data: Dict[str, Any] = await request.json()
    ma_kh = str(data.get("ma_kh", "")).strip().upper()
    if not ma_kh:
        ma_kh = db.goi_y_ma_kh_tiep_theo(conn)

    payload = {
        "ma_kh": ma_kh,
        "ho_ten": str(data.get("ho_ten", "")).strip(),
        "ngay_sinh": _normalize_date(str(data.get("ngay_sinh", ""))),
        "gioi_tinh": str(data.get("gioi_tinh", "Nam")).strip(),
        "sdt": str(data.get("sdt", "")).strip(),
        "email": str(data.get("email", "")).strip(),
        "dia_chi": str(data.get("dia_chi", "")).strip(),
        "ghi_chu": str(data.get("ghi_chu", "")).strip(),
    }

    errors = val.kiem_tra_khach_hang_form(payload, kiem_tra_ma=True)
    if not errors.get("ma_kh") and db.kiem_tra_ton_tai(conn, ma_kh):
        errors["ma_kh"] = f"Mã khách hàng {ma_kh} đã tồn tại trong hệ thống."

    if errors:
        return JSONResponse({"ok": False, "message": "Dữ liệu chưa hợp lệ.", "errors": errors}, status_code=400)

    db.them_khach_hang(conn, payload)

    ma_tour = str(data.get("ma_tour", "")).strip().upper()
    if ma_tour:
        try:
            da_tt = int(data.get("da_thanh_toan", 0) or 0)
            so_luong = int(data.get("so_luong_khach", 1) or 1)
            trang_thai_tour = str(data.get("trang_thai_tour", "Đang tham gia")).strip() or "Đang tham gia"
            db.them_dang_ky_tour(conn, ma_kh, ma_tour, so_luong, da_tt, trang_thai_tour, payload["ghi_chu"])
        except ValueError:
            pass

    return JSONResponse({"ok": True, "message": f"Đã thêm khách hàng {payload['ho_ten']} ({ma_kh}) thành công!", "ma_kh": ma_kh})


async def api_customers_update(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    ma_kh = request.path_params["ma_kh"].strip().upper()
    if not db.kiem_tra_ton_tai(conn, ma_kh):
        return JSONResponse({"ok": False, "message": "Không tìm thấy khách hàng cần cập nhật."}, status_code=404)

    data: Dict[str, Any] = await request.json()
    payload = {
        "ho_ten": str(data.get("ho_ten", "")).strip(),
        "ngay_sinh": _normalize_date(str(data.get("ngay_sinh", ""))),
        "gioi_tinh": str(data.get("gioi_tinh", "Nam")).strip(),
        "sdt": str(data.get("sdt", "")).strip(),
        "email": str(data.get("email", "")).strip(),
        "dia_chi": str(data.get("dia_chi", "")).strip(),
        "ghi_chu": str(data.get("ghi_chu", "")).strip(),
    }

    errors = val.kiem_tra_khach_hang_form(payload, kiem_tra_ma=False)
    if errors:
        return JSONResponse({"ok": False, "message": "Thông tin cập nhật chưa hợp lệ.", "errors": errors}, status_code=400)

    db.cap_nhat_khach_hang(conn, ma_kh, payload)
    ma_tour = str(data.get("ma_tour", "")).strip().upper()
    if ma_tour:
        db.gan_hoac_cap_nhat_tour_kh(conn, ma_kh, ma_tour)

    return JSONResponse({"ok": True, "message": f"Đã cập nhật thông tin khách hàng {ma_kh}!"})


async def api_customers_delete(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    ma_kh = request.path_params["ma_kh"].strip().upper()
    if db.xoa_khach_hang(conn, ma_kh):
        return JSONResponse({"ok": True, "message": f"Đã xóa khách hàng {ma_kh} khỏi hệ thống."})
    return JSONResponse({"ok": False, "message": "Mã khách hàng không tồn tại."}, status_code=404)


async def api_customers_export(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    q = request.query_params.get("q", "")
    ma_tour = request.query_params.get("ma_tour", "")
    rows = db.lay_khach_hang_kem_tour(conn, keyword=q, ma_tour=ma_tour)

    headers = ["Mã KH", "Họ và tên", "Ngày sinh", "Giới tính", "Số điện thoại", "Email", "Địa chỉ", "Tour đăng ký", "Ghi chú"]
    data_rows = [
        [
            r["ma_kh"],
            r["ho_ten"],
            r["ngay_sinh"],
            r["gioi_tinh"],
            r["sdt"],
            r["email"],
            r["dia_chi"],
            r["ten_tour"],
            r.get("ghi_chu", ""),
        ]
        for r in rows
    ]
    xlsx_bytes = export_xlsx.tao_file_xlsx(headers, data_rows, sheet_name="DanhSachKhachHang")
    filename = f"Saigontourist_KhachHang_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# --- API QUẢN TRỊ ĐĂNG KÝ TOUR, NHẮC VIỆC & CÔNG NỢ ---

async def api_management(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    return JSONResponse({
        "ok": True,
        "bookings": db.lay_lich_su_dang_ky(conn),
        "notifications": db.lay_thong_bao(conn),
        "stats": db.lay_thong_ke_tong_quan(conn),
    })


async def api_bookings_create(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    data = await request.json()
    ma_kh = str(data.get("ma_kh", "")).strip().upper()
    ma_tour = str(data.get("ma_tour", "")).strip().upper()
    if not db.kiem_tra_ton_tai(conn, ma_kh):
        return JSONResponse({"ok": False, "message": "Mã khách hàng không tồn tại."}, status_code=404)
    try:
        so_luong = int(data.get("so_luong_khach", 1) or 1)
        da_tt = int(data.get("da_thanh_toan", 0) or 0)
        trang_thai = str(data.get("trang_thai_tour", "Chờ khởi hành")).strip()
        booking_id = db.them_dang_ky_tour(conn, ma_kh, ma_tour, so_luong, da_tt, trang_thai)
        return JSONResponse({"ok": True, "message": "Đã tạo đăng ký tour thành công!", "id": booking_id})
    except ValueError as exc:
        return JSONResponse({"ok": False, "message": str(exc)}, status_code=400)


async def api_bookings_patch(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    booking_id = int(request.path_params["booking_id"])
    data = await request.json()
    trang_thai = data.get("trang_thai_tour")
    da_thanh_toan = data.get("da_thanh_toan")
    if da_thanh_toan is not None:
        try:
            da_thanh_toan = int(da_thanh_toan)
        except (TypeError, ValueError):
            return JSONResponse({"ok": False, "message": "Số tiền thanh toán không hợp lệ."}, status_code=400)
    if db.cap_nhat_booking(conn, booking_id, trang_thai_tour=trang_thai, da_thanh_toan=da_thanh_toan):
        return JSONResponse({"ok": True, "message": "Đã cập nhật trạng thái & thanh toán!"})
    return JSONResponse({"ok": False, "message": "Không tìm thấy đơn đăng ký tour."}, status_code=404)


async def api_notifications_create(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    data = await request.json()
    tieu_de = str(data.get("tieu_de", "")).strip()
    loai = str(data.get("loai", "tour")).strip()
    if not tieu_de:
        return JSONResponse({"ok": False, "message": "Nội dung nhắc việc không được để trống."}, status_code=400)
    notif_id = db.them_thong_bao(conn, tieu_de, loai)
    return JSONResponse({"ok": True, "id": notif_id, "message": "Đã thêm nhắc việc mới."})


async def api_notifications_read(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    notif_id = int(request.path_params["notif_id"])
    db.danh_dau_da_doc(conn, notif_id)
    return JSONResponse({"ok": True})


async def api_notifications_delete(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    notif_id = int(request.path_params["notif_id"])
    db.xoa_thong_bao(conn, notif_id)
    return JSONResponse({"ok": True})


async def api_change_password(request: Request) -> Response:
    auth = _require_auth_api(request)
    if isinstance(auth, JSONResponse):
        return auth
    data = await request.json()
    old_pw = str(data.get("old_password", ""))
    new_pw = str(data.get("new_password", ""))
    if len(new_pw) < 6:
        return JSONResponse({"ok": False, "message": "Mật khẩu mới phải có ít nhất 6 ký tự."}, status_code=400)
    if db.doi_mat_khau(conn, auth["username"], old_pw, new_pw):
        return JSONResponse({"ok": True, "message": "Đã đổi mật khẩu quản trị thành công!"})
    return JSONResponse({"ok": False, "message": "Mật khẩu hiện tại không chính xác."}, status_code=400)


routes = [
    Route("/", dashboard_page, methods=["GET"]),
    Route("/login", login_page, methods=["GET"]),
    Route("/login", login_submit, methods=["POST"]),
    Route("/logout", logout_route, methods=["GET"]),
    Route("/api/overview", api_overview, methods=["GET"]),
    Route("/api/tours", api_tours_list, methods=["GET"]),
    Route("/api/tours", api_tours_create, methods=["POST"]),
    Route("/api/tours/{ma_tour}", api_tours_delete, methods=["DELETE"]),
    Route("/api/customers", api_customers_list, methods=["GET"]),
    Route("/api/customers/next-code", api_customers_next_code, methods=["GET"]),
    Route("/api/customers/export", api_customers_export, methods=["GET"]),
    Route("/api/customers", api_customers_create, methods=["POST"]),
    Route("/api/customers/{ma_kh}", api_customers_update, methods=["PUT"]),
    Route("/api/customers/{ma_kh}", api_customers_delete, methods=["DELETE"]),
    Route("/api/management", api_management, methods=["GET"]),
    Route("/api/bookings", api_bookings_create, methods=["POST"]),
    Route("/api/bookings/{booking_id:int}", api_bookings_patch, methods=["PATCH"]),
    Route("/api/notifications", api_notifications_create, methods=["POST"]),
    Route("/api/notifications/{notif_id:int}/read", api_notifications_read, methods=["PATCH"]),
    Route("/api/notifications/{notif_id:int}", api_notifications_delete, methods=["DELETE"]),
    Route("/api/settings/password", api_change_password, methods=["POST"]),
    Mount("/static", app=StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static"),
]

app = Starlette(debug=False, routes=routes)


if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    print("============================================================")
    print("  SAIGONTOURIST CRM - Website Quan Tri Khach Hang & Tour")
    print(f"  Truy cap tai: http://{host}:{port}")
    print("  Tai khoan mac dinh: admin / admin123")
    print("============================================================")
    uvicorn.run(app, host=host, port=port, log_level="info")
