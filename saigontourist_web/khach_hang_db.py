import hashlib
import os
import secrets
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_NAME = os.path.join(BASE_DIR, "saigontourist.db")


def _hash_password(password: str, salt: Optional[str] = None) -> str:
    """Băm mật khẩu bằng PBKDF2-SHA256 kèm salt ngẫu nhiên."""
    if salt is None:
        salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000).hex()
    return f"{salt}${digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    """Kiểm tra mật khẩu khớp với chuỗi băm đã lưu."""
    if "$" not in stored_hash:
        return False
    salt, _ = stored_hash.split("$", 1)
    return secrets.compare_digest(_hash_password(password, salt), stored_hash)


def ket_noi_csdl(db_name: str = DB_NAME) -> sqlite3.Connection:
    """Kết nối CSDL SQLite, khởi tạo/nâng cấp các bảng và nạp dữ liệu mẫu khi trống."""
    conn = sqlite3.connect(db_name, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS khach_hang (
            ma_kh TEXT PRIMARY KEY,
            ho_ten TEXT NOT NULL,
            ngay_sinh TEXT NOT NULL,
            gioi_tinh TEXT NOT NULL,
            sdt TEXT NOT NULL,
            email TEXT NOT NULL,
            dia_chi TEXT NOT NULL
        )
    """)

    # Bổ sung cột ghi_chu và ngay_tao nếu bảng khach_hang cũ chưa có
    cols = {row["name"] for row in cursor.execute("PRAGMA table_info(khach_hang)").fetchall()}
    if "ghi_chu" not in cols:
        cursor.execute("ALTER TABLE khach_hang ADD COLUMN ghi_chu TEXT NOT NULL DEFAULT ''")
    if "ngay_tao" not in cols:
        cursor.execute("ALTER TABLE khach_hang ADD COLUMN ngay_tao TEXT NOT NULL DEFAULT ''")

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tours (
            ma_tour TEXT PRIMARY KEY,
            ten_tour TEXT NOT NULL,
            loai_tour TEXT NOT NULL,
            ngay_khoi_hanh TEXT NOT NULL,
            so_ngay TEXT NOT NULL,
            gia_tour INTEGER NOT NULL,
            so_cho_toi_da INTEGER NOT NULL DEFAULT 30,
            mo_ta TEXT NOT NULL DEFAULT '',
            trang_thai TEXT NOT NULL DEFAULT 'Đang mở bán'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dang_ky_tour (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_kh TEXT NOT NULL,
            ma_tour TEXT NOT NULL,
            ngay_dang_ky TEXT NOT NULL,
            so_luong_khach INTEGER NOT NULL DEFAULT 1,
            tong_tien INTEGER NOT NULL,
            da_thanh_toan INTEGER NOT NULL DEFAULT 0,
            trang_thai_tour TEXT NOT NULL DEFAULT 'Đang tham gia',
            ghi_chu TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (ma_kh) REFERENCES khach_hang(ma_kh) ON DELETE CASCADE,
            FOREIGN KEY (ma_tour) REFERENCES tours(ma_tour) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS thong_bao (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tieu_de TEXT NOT NULL,
            loai TEXT NOT NULL DEFAULT 'tour',
            ngay_tao TEXT NOT NULL,
            da_doc INTEGER NOT NULL DEFAULT 0
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tai_khoan (
            username TEXT PRIMARY KEY,
            password_hash TEXT NOT NULL,
            ho_ten TEXT NOT NULL,
            vai_tro TEXT NOT NULL
        )
    """)

    conn.commit()
    them_du_lieu_mau(conn)
    return conn


def them_du_lieu_mau(conn: sqlite3.Connection) -> None:
    """Nạp dữ liệu mẫu ban đầu cho khách hàng, tour, đăng ký tour, thông báo và tài khoản."""
    cursor = conn.cursor()

    if cursor.execute("SELECT COUNT(*) FROM khach_hang").fetchone()[0] == 0:
        du_lieu_mau = [
            ("KH001", "Nguyễn Văn An", "15/05/1995", "Nam", "0912345678", "an.nguyen@gmail.com", "Quận 1, TP. Hồ Chí Minh", "Khách hàng thân thiết", "01/11/2026"),
            ("KH002", "Trần Thị Bích", "20/11/1998", "Nữ", "0987654321", "bich.tran@gmail.com", "Cầu Giấy, Hà Nội", "Ưu tiên phòng đôi", "05/11/2026"),
            ("KH003", "Lê Minh Hoàng", "03/02/1990", "Nam", "0905123456", "hoang.le@gmail.com", "Hải Châu, Đà Nẵng", "Ăn chay ngày rằm", "10/11/2026"),
            ("KH004", "Phạm Thu Hương", "12/08/2001", "Nữ", "0938765432", "huong.pham@gmail.com", "Hạ Long, Quảng Ninh", "", "12/11/2026"),
            ("KH005", "Đỗ Quốc Bảo", "28/09/1988", "Nam", "0971234567", "bao.do@gmail.com", "Ninh Kiều, Cần Thơ", "Đi cùng gia đình", "15/11/2026"),
        ]
        cursor.executemany("""
            INSERT INTO khach_hang (ma_kh, ho_ten, ngay_sinh, gioi_tinh, sdt, email, dia_chi, ghi_chu, ngay_tao)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, du_lieu_mau)

    if cursor.execute("SELECT COUNT(*) FROM tours").fetchone()[0] == 0:
        tours_mau = [
            ("T001", "Đà Nẵng – Hà Nội", "Tour trong nước", "20/12/2026", "4N3Đ", 8000000, 25, "Khám phá Bà Nà Hills, phố cổ Hội An và Thủ đô Hà Nội.", "Đang mở bán"),
            ("T002", "Phú Quốc – Đảo Ngọc", "Tour trong nước", "28/12/2026", "4N3Đ", 6500000, 20, "Nghỉ dưỡng resort 4 sao, lặn ngắm san hô Nam Đảo.", "Sắp khởi hành"),
            ("T003", "Hà Nội – Hạ Long", "Tour trong nước", "05/01/2027", "3N2Đ", 4500000, 30, "Du thuyền Vịnh Hạ Long đón năm mới 2027.", "Đang mở bán"),
            ("T004", "Huế – Đà Nẵng", "Tour trong nước", "15/12/2026", "3N2Đ", 5200000, 22, "Hành trình di sản miền Trung: Đại Nội Huế & Ngũ Hành Sơn.", "Sắp khởi hành"),
            ("T005", "Thái Lan: Bangkok – Pattaya", "Tour nước ngoài", "10/01/2027", "5N4Đ", 9800000, 28, "Tham quan Chùa Vàng, đảo San Hô và thưởng thức Buffet Baiyoke.", "Đang mở bán"),
            ("T006", "Nhật Bản: Tokyo – Phú Sĩ", "Tour nước ngoài", "22/01/2027", "6N5Đ", 28900000, 18, "Trải nghiệm tàu Shinkansen, núi Phú Sĩ và tắm Onsen truyền thống.", "Đang mở bán"),
            ("T007", "Du thuyền Sông Sài Gòn", "Dịch vụ khác", "06/12/2026", "1 buổi tối", 1200000, 40, "Ăn tối và ngắm cảnh Sài Gòn về đêm trên tàu Saigontourist.", "Đang mở bán"),
        ]
        cursor.executemany("""
            INSERT INTO tours (ma_tour, ten_tour, loai_tour, ngay_khoi_hanh, so_ngay, gia_tour, so_cho_toi_da, mo_ta, trang_thai)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, tours_mau)

    if cursor.execute("SELECT COUNT(*) FROM dang_ky_tour").fetchone()[0] == 0:
        kh_list = [r["ma_kh"] for r in cursor.execute("SELECT ma_kh FROM khach_hang ORDER BY ma_kh ASC").fetchall()]
        tours_rows = cursor.execute("SELECT ma_tour, gia_tour FROM tours ORDER BY ma_tour ASC").fetchall()
        if kh_list and tours_rows:
            sample_bookings = []
            statuses = ["Đã hoàn thành", "Đang tham gia", "Chờ khởi hành"]
            dates = ["15/10/2026", "25/11/2026", "01/12/2026", "03/12/2026", "10/12/2026"]
            for idx, ma_kh in enumerate(kh_list):
                t = tours_rows[idx % len(tours_rows)]
                gia = t["gia_tour"]
                paid = gia if idx % 2 == 0 else int(gia * 0.6)
                status = statuses[idx % len(statuses)]
                sample_bookings.append((
                    ma_kh,
                    t["ma_tour"],
                    dates[idx % len(dates)],
                    1,
                    gia,
                    paid,
                    status,
                    ""
                ))
            cursor.executemany("""
                INSERT INTO dang_ky_tour (ma_kh, ma_tour, ngay_dang_ky, so_luong_khach, tong_tien, da_thanh_toan, trang_thai_tour, ghi_chu)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, sample_bookings)

    if cursor.execute("SELECT COUNT(*) FROM thong_bao").fetchone()[0] == 0:
        notifs = [
            ("Nhắc Tour: Hạ Long 3N2Đ khởi hành vào ngày 05/01/2027", "plane", "01/12/2026", 0),
            ("Tour Huế – Đà Nẵng sắp khởi hành (15/12/2026)", "calendar", "01/12/2026", 0),
            ("Tour Phú Quốc 4N3Đ chỉ còn ít chỗ trống", "mail", "01/12/2026", 0),
        ]
        cursor.executemany("""
            INSERT INTO thong_bao (tieu_de, loai, ngay_tao, da_doc)
            VALUES (?, ?, ?, ?)
        """, notifs)

    if cursor.execute("SELECT COUNT(*) FROM tai_khoan").fetchone()[0] == 0:
        default_pw = os.environ.get("ADMIN_DEFAULT_PASSWORD", "admin123")
        cursor.execute("""
            INSERT INTO tai_khoan (username, password_hash, ho_ten, vai_tro)
            VALUES (?, ?, ?, ?)
        """, ("admin", _hash_password(default_pw), "Admin", "Quản trị viên"))

    conn.commit()


def dong_ket_noi(conn: sqlite3.Connection) -> None:
    """Đóng kết nối CSDL an toàn."""
    if conn:
        conn.close()


# --- XÁC THỰC TÀI KHOẢN ---

def xac_thuc_tai_khoan(conn: sqlite3.Connection, username: str, password: str) -> Optional[Dict[str, str]]:
    """Kiểm tra thông tin đăng nhập, trả về thông tin tài khoản nếu hợp lệ."""
    row = conn.execute(
        "SELECT username, password_hash, ho_ten, vai_tro FROM tai_khoan WHERE username = ?",
        (username.strip(),),
    ).fetchone()
    if row and _verify_password(password, row["password_hash"]):
        return {"username": row["username"], "ho_ten": row["ho_ten"], "vai_tro": row["vai_tro"]}
    return None


def doi_mat_khau(conn: sqlite3.Connection, username: str, old_pw: str, new_pw: str) -> bool:
    """Đổi mật khẩu tài khoản quản trị sau khi xác minh mật khẩu cũ."""
    if not xac_thuc_tai_khoan(conn, username, old_pw):
        return False
    conn.execute(
        "UPDATE tai_khoan SET password_hash = ? WHERE username = ?",
        (_hash_password(new_pw), username),
    )
    conn.commit()
    return True


# --- CRUD KHÁCH HÀNG (TƯƠNG THÍCH BẢN CONSOLE) ---

def kiem_tra_ton_tai(conn: sqlite3.Connection, ma_kh: str) -> bool:
    """Kiểm tra mã khách hàng đã tồn tại trong CSDL hay chưa."""
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM khach_hang WHERE ma_kh = ?", (ma_kh.strip().upper(),))
    return cursor.fetchone() is not None


def them_khach_hang(conn: sqlite3.Connection, kh: Dict[str, Any]) -> None:
    """Thêm mới một bản ghi khách hàng vào CSDL."""
    cursor = conn.cursor()
    ngay_tao = kh.get("ngay_tao") or datetime.now().strftime("%d/%m/%Y")
    cursor.execute("""
        INSERT INTO khach_hang (ma_kh, ho_ten, ngay_sinh, gioi_tinh, sdt, email, dia_chi, ghi_chu, ngay_tao)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        kh["ma_kh"].strip().upper(),
        kh["ho_ten"].strip(),
        kh["ngay_sinh"].strip(),
        kh["gioi_tinh"].strip().capitalize(),
        kh["sdt"].strip(),
        kh["email"].strip(),
        kh["dia_chi"].strip(),
        (kh.get("ghi_chu") or "").strip(),
        ngay_tao,
    ))
    conn.commit()


def xoa_khach_hang(conn: sqlite3.Connection, ma_kh: str) -> bool:
    """Xóa bản ghi khách hàng theo mã (kèm các đăng ký tour liên quan)."""
    ma_chuan = ma_kh.strip().upper()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM dang_ky_tour WHERE ma_kh = ?", (ma_chuan,))
    cursor.execute("DELETE FROM khach_hang WHERE ma_kh = ?", (ma_chuan,))
    conn.commit()
    return cursor.rowcount > 0


def cap_nhat_khach_hang(conn: sqlite3.Connection, ma_kh: str, kh: Dict[str, Any]) -> bool:
    """Cập nhật thông tin của khách hàng đã tồn tại theo mã."""
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE khach_hang
        SET ho_ten = ?, ngay_sinh = ?, gioi_tinh = ?, sdt = ?, email = ?, dia_chi = ?, ghi_chu = ?
        WHERE ma_kh = ?
    """, (
        kh["ho_ten"].strip(),
        kh["ngay_sinh"].strip(),
        kh["gioi_tinh"].strip().capitalize(),
        kh["sdt"].strip(),
        kh["email"].strip(),
        kh["dia_chi"].strip(),
        (kh.get("ghi_chu") or "").strip(),
        ma_kh.strip().upper(),
    ))
    conn.commit()
    return cursor.rowcount > 0


def tim_kiem_khach_hang(conn: sqlite3.Connection, ma_kh: str) -> Optional[Dict[str, Any]]:
    """Truy vấn thông tin chi tiết của một khách hàng theo mã."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM khach_hang WHERE ma_kh = ?", (ma_kh.strip().upper(),))
    row = cursor.fetchone()
    return dict(row) if row else None


def lay_tat_ca_khach_hang(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """Lấy toàn bộ danh sách khách hàng sắp xếp tăng dần theo mã."""
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM khach_hang ORDER BY ma_kh ASC")
    return [dict(row) for row in cursor.fetchall()]


# --- HÀM MỞ RỘNG CHO WEBSITE QUẢN TRỊ ---

def goi_y_ma_kh_tiep_theo(conn: sqlite3.Connection) -> str:
    """Gợi ý mã khách hàng tiếp theo dạng KH00x chưa trùng trong CSDL."""
    rows = conn.execute("SELECT ma_kh FROM khach_hang").fetchall()
    existing = {r["ma_kh"].upper() for r in rows}
    max_num = 0
    for code in existing:
        if code.startswith("KH") and code[2:].isdigit():
            max_num = max(max_num, int(code[2:]))
    candidate_num = max(max_num + 1, 1)
    while f"KH{candidate_num:03d}" in existing:
        candidate_num += 1
    return f"KH{candidate_num:03d}"


def lay_khach_hang_kem_tour(
    conn: sqlite3.Connection, keyword: str = "", ma_tour: str = ""
) -> List[Dict[str, Any]]:
    """Lấy danh sách khách hàng kèm tên tour đăng ký gần nhất, hỗ trợ lọc theo từ khóa và tour."""
    sql = """
        SELECT
            kh.*,
            COALESCE(latest.ma_tour, '') AS ma_tour,
            COALESCE(t.ten_tour, 'Chưa đăng ký tour') AS ten_tour,
            COALESCE(latest.trang_thai_tour, '') AS trang_thai_tour,
            COALESCE(latest.tong_tien, 0) AS tong_tien,
            COALESCE(latest.da_thanh_toan, 0) AS da_thanh_toan
        FROM khach_hang kh
        LEFT JOIN (
            SELECT d1.*
            FROM dang_ky_tour d1
            INNER JOIN (
                SELECT ma_kh, MAX(id) AS max_id
                FROM dang_ky_tour
                GROUP BY ma_kh
            ) d2 ON d1.id = d2.max_id
        ) latest ON kh.ma_kh = latest.ma_kh
        LEFT JOIN tours t ON latest.ma_tour = t.ma_tour
        WHERE 1 = 1
    """
    params: List[Any] = []
    kw = keyword.strip().lower()
    if kw:
        like_kw = f"%{kw}%"
        sql += """
            AND (
                LOWER(kh.ma_kh) LIKE ?
                OR LOWER(kh.ho_ten) LIKE ?
                OR LOWER(kh.sdt) LIKE ?
                OR LOWER(kh.email) LIKE ?
                OR LOWER(COALESCE(t.ten_tour, '')) LIKE ?
            )
        """
        params.extend([like_kw, like_kw, like_kw, like_kw, like_kw])
    if ma_tour.strip():
        sql += " AND latest.ma_tour = ?"
        params.append(ma_tour.strip())

    sql += " ORDER BY kh.ma_kh ASC"
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def lay_danh_sach_tour(conn: sqlite3.Connection, loai_tour: str = "") -> List[Dict[str, Any]]:
    """Lấy danh sách tour du lịch kèm số khách đã đăng ký."""
    sql = """
        SELECT
            t.*,
            COALESCE(SUM(d.so_luong_khach), 0) AS da_dat
        FROM tours t
        LEFT JOIN dang_ky_tour d ON t.ma_tour = d.ma_tour
    """
    params: List[Any] = []
    if loai_tour.strip():
        sql += " WHERE t.loai_tour = ?"
        params.append(loai_tour.strip())
    sql += " GROUP BY t.ma_tour ORDER BY t.ma_tour ASC"
    return [dict(row) for row in conn.execute(sql, params).fetchall()]


def them_tour(conn: sqlite3.Connection, tour: Dict[str, Any]) -> None:
    """Thêm tour du lịch mới vào CSDL."""
    conn.execute("""
        INSERT INTO tours (ma_tour, ten_tour, loai_tour, ngay_khoi_hanh, so_ngay, gia_tour, so_cho_toi_da, mo_ta, trang_thai)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        tour["ma_tour"].strip().upper(),
        tour["ten_tour"].strip(),
        tour["loai_tour"].strip(),
        tour["ngay_khoi_hanh"].strip(),
        tour["so_ngay"].strip(),
        int(tour["gia_tour"]),
        int(tour.get("so_cho_toi_da", 30)),
        (tour.get("mo_ta") or "").strip(),
        tour.get("trang_thai", "Đang mở bán"),
    ))
    conn.commit()


def xoa_tour(conn: sqlite3.Connection, ma_tour: str) -> bool:
    """Xóa tour theo mã."""
    cur = conn.execute("DELETE FROM tours WHERE ma_tour = ?", (ma_tour.strip().upper(),))
    conn.commit()
    return cur.rowcount > 0


def them_dang_ky_tour(
    conn: sqlite3.Connection,
    ma_kh: str,
    ma_tour: str,
    so_luong_khach: int = 1,
    da_thanh_toan: int = 0,
    trang_thai_tour: str = "Đang tham gia",
    ghi_chu: str = "",
) -> int:
    """Ghi nhận khách hàng đăng ký một tour mới và tính tổng tiền tự động."""
    tour = conn.execute("SELECT gia_tour FROM tours WHERE ma_tour = ?", (ma_tour.strip().upper(),)).fetchone()
    if not tour:
        raise ValueError("Tour không tồn tại.")
    qty = max(1, int(so_luong_khach))
    tong_tien = int(tour["gia_tour"]) * qty
    paid = max(0, min(int(da_thanh_toan), tong_tien))
    ngay_dk = datetime.now().strftime("%d/%m/%Y")
    cur = conn.execute("""
        INSERT INTO dang_ky_tour (ma_kh, ma_tour, ngay_dang_ky, so_luong_khach, tong_tien, da_thanh_toan, trang_thai_tour, ghi_chu)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (ma_kh.strip().upper(), ma_tour.strip().upper(), ngay_dk, qty, tong_tien, paid, trang_thai_tour, ghi_chu.strip()))
    conn.commit()
    return cur.lastrowid


def gan_hoac_cap_nhat_tour_kh(conn: sqlite3.Connection, ma_kh: str, ma_tour: str) -> None:
    """Cập nhật tour đăng ký gần nhất của khách hàng hoặc tạo mới nếu chưa có."""
    ma_kh = ma_kh.strip().upper()
    ma_tour = ma_tour.strip().upper()
    if not ma_tour:
        return
    latest = conn.execute(
        "SELECT id, ma_tour FROM dang_ky_tour WHERE ma_kh = ? ORDER BY id DESC LIMIT 1",
        (ma_kh,),
    ).fetchone()
    if latest and latest["ma_tour"] == ma_tour:
        return
    if latest:
        tour = conn.execute("SELECT gia_tour FROM tours WHERE ma_tour = ?", (ma_tour,)).fetchone()
        if tour:
            conn.execute(
                "UPDATE dang_ky_tour SET ma_tour = ?, tong_tien = ? WHERE id = ?",
                (ma_tour, int(tour["gia_tour"]), latest["id"]),
            )
            conn.commit()
    else:
        them_dang_ky_tour(conn, ma_kh, ma_tour)


def lay_lich_su_dang_ky(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """Lấy toàn bộ lịch sử đăng ký tour và công nợ kèm thông tin khách hàng."""
    sql = """
        SELECT
            d.id,
            d.ma_kh,
            kh.ho_ten,
            kh.sdt,
            d.ma_tour,
            t.ten_tour,
            t.loai_tour,
            t.ngay_khoi_hanh,
            d.ngay_dang_ky,
            d.so_luong_khach,
            d.tong_tien,
            d.da_thanh_toan,
            (d.tong_tien - d.da_thanh_toan) AS con_no,
            d.trang_thai_tour,
            CASE
                WHEN d.da_thanh_toan >= d.tong_tien THEN 'Đã hoàn thành'
                ELSE 'Chờ thanh toán'
            END AS trang_thai_thanh_toan
        FROM dang_ky_tour d
        INNER JOIN khach_hang kh ON d.ma_kh = kh.ma_kh
        INNER JOIN tours t ON d.ma_tour = t.ma_tour
        ORDER BY d.id DESC
    """
    return [dict(row) for row in conn.execute(sql).fetchall()]


def cap_nhat_booking(
    conn: sqlite3.Connection,
    booking_id: int,
    trang_thai_tour: Optional[str] = None,
    da_thanh_toan: Optional[int] = None,
) -> bool:
    """Cập nhật trạng thái tham gia tour hoặc số tiền đã thanh toán."""
    row = conn.execute("SELECT tong_tien, da_thanh_toan, trang_thai_tour FROM dang_ky_tour WHERE id = ?", (booking_id,)).fetchone()
    if not row:
        return False
    new_status = trang_thai_tour if trang_thai_tour is not None else row["trang_thai_tour"]
    new_paid = row["da_thanh_toan"] if da_thanh_toan is None else max(0, min(int(da_thanh_toan), int(row["tong_tien"])))
    conn.execute(
        "UPDATE dang_ky_tour SET trang_thai_tour = ?, da_thanh_toan = ? WHERE id = ?",
        (new_status, new_paid, booking_id),
    )
    conn.commit()
    return True


def lay_thong_bao(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """Lấy danh sách nhắc việc & thông báo."""
    return [dict(r) for r in conn.execute("SELECT * FROM thong_bao ORDER BY id DESC").fetchall()]


def them_thong_bao(conn: sqlite3.Connection, tieu_de: str, loai: str = "tour") -> int:
    """Thêm nhắc việc hoặc thông báo mới."""
    cur = conn.execute(
        "INSERT INTO thong_bao (tieu_de, loai, ngay_tao, da_doc) VALUES (?, ?, ?, 0)",
        (tieu_de.strip(), loai, datetime.now().strftime("%d/%m/%Y")),
    )
    conn.commit()
    return cur.lastrowid


def danh_dau_da_doc(conn: sqlite3.Connection, notif_id: int) -> None:
    """Đánh dấu đã đọc một thông báo."""
    conn.execute("UPDATE thong_bao SET da_doc = 1 WHERE id = ?", (notif_id,))
    conn.commit()


def xoa_thong_bao(conn: sqlite3.Connection, notif_id: int) -> None:
    """Xóa thông báo."""
    conn.execute("DELETE FROM thong_bao WHERE id = ?", (notif_id,))
    conn.commit()


def lay_thong_ke_tong_quan(conn: sqlite3.Connection) -> Dict[str, Any]:
    """Tổng hợp các chỉ số KPI hiển thị trên trang Tổng quan."""
    tong_kh = conn.execute("SELECT COUNT(*) FROM khach_hang").fetchone()[0]
    tong_tour = conn.execute("SELECT COUNT(*) FROM tours").fetchone()[0]
    tour_sap_kh = conn.execute("SELECT COUNT(*) FROM tours WHERE trang_thai = 'Sắp khởi hành'").fetchone()[0]
    money = conn.execute(
        "SELECT COALESCE(SUM(tong_tien), 0) AS tong, COALESCE(SUM(da_thanh_toan), 0) AS da_thu FROM dang_ky_tour"
    ).fetchone()
    tong_doanh_thu = int(money["tong"])
    da_thu = int(money["da_thu"])
    con_no = max(0, tong_doanh_thu - da_thu)
    so_don_cho = conn.execute("SELECT COUNT(*) FROM dang_ky_tour WHERE da_thanh_toan < tong_tien").fetchone()[0]
    return {
        "tong_khach_hang": tong_kh,
        "tong_tour": tong_tour,
        "tour_sap_khoi_hanh": tour_sap_kh,
        "tong_doanh_thu": tong_doanh_thu,
        "da_thu": da_thu,
        "con_no": con_no,
        "so_don_cho_thanh_toan": so_don_cho,
    }
