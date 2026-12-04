# Tổng hợp Kết nối Tính năng Website Quản trị & Mã nguồn Python – Saigontourist CRM

Tài liệu này tổng hợp cách các tính năng trên **Website quản trị** (`templates/`, `static/js/app.js`, `server.py`) kết nối với **lớp nghiệp vụ Python dùng chung** (`khach_hang_db.py`, `validator.py`, `export_xlsx.py`) và đối chiếu với **phiên bản Python Console** (`main.py`) / **Streamlit** (`app.py`).

Các thao tác lặp lại (kiểm tra đăng nhập API, gọi `fetch`, hiển thị thông báo, kiểm tra 7 trường khách hàng) được gom vào **Mục 2** để không lặp lại ở từng tính năng.

---

## 1. Kiến trúc tổng thể & Vai trò từng tệp

Tất cả các giao diện (Console, Streamlit, Website) đều đọc/ghi trên **cùng một tệp CSDL SQLite** `saigontourist.db` thông qua `khach_hang_db.py` và dùng chung bộ kiểm tra dữ liệu `validator.py`.

```mermaid
flowchart LR
    subgraph GiaoDien["Giao diện người dùng"]
        WEB["Website Quản trị<br/>(login.html, index.html, app.js)"]
        CLI["Python Console<br/>(main.py)"]
        ST["Python Streamlit<br/>(app.py)"]
    end

    subgraph BackendWeb["Web Server (Starlette / Uvicorn)"]
        SRV["server.py<br/>Routes + Auth Cookie + API JSON"]
        XLSX["export_xlsx.py<br/>Tạo file Excel .xlsx"]
    end

    subgraph CorePython["Lớp Python dùng chung"]
        VAL["validator.py<br/>7 hàm kiểm tra + kiem_tra_khach_hang_form"]
        DB["khach_hang_db.py<br/>CRUD cơ bản + Hàm mở rộng Web"]
        SQLITE[("saigontourist.db<br/>5 bảng SQLite")]
    end

    WEB -->|"HTTP / JSON / Form"| SRV
    SRV --> XLSX
    SRV --> VAL
    SRV --> DB
    CLI --> VAL
    CLI --> DB
    ST --> VAL
    ST --> DB
    DB --> SQLITE
```

### Cấu trúc CSDL dùng chung (`khach_hang_db.py`)
Khi gọi `db.ket_noi_csdl()`, hệ thống tự bật `PRAGMA foreign_keys = ON`, tự nâng cấp bảng `khach_hang` cũ (bổ sung cột `ghi_chu`, `ngay_tao` nếu thiếu để tương thích dữ liệu từ `main.py`) và khởi tạo dữ liệu mẫu (`them_du_lieu_mau`) nếu bảng trống:
- `khach_hang`: Hồ sơ khách hàng (`ma_kh` là khóa chính).
- `tours`: Danh mục tour (`ma_tour`, `ten_tour`, `loai_tour`, `ngay_khoi_hanh`, `so_ngay`, `gia_tour`, `so_cho_toi_da`, `trang_thai`, `mo_ta`).
- `dang_ky_tour`: Lịch sử đăng ký tour & công nợ (`ma_kh`, `ma_tour` liên kết khóa ngoại `ON DELETE CASCADE`, `so_luong_khach`, `tong_tien`, `da_thanh_toan`, `trang_thai_tour`).
- `thong_bao`: Danh sách nhắc việc & thông báo (`tieu_de`, `loai`, `ngay_tao`, `da_doc`).
- `tai_khoan`: Tài khoản quản trị (`admin` / `admin123` mặc định, băm PBKDF2-SHA256 kèm salt).

---

## 2. Cơ chế dùng chung (Không lặp lại ở từng tính năng)

1. **Điều hướng SPA trên Website (`static/js/app.js` + `templates/index.html`)**:
   - Toàn bộ 7 màn hình (`view-home`, `view-list`, `view-add`, `view-edit`, `view-delete`, `view-management`, `view-settings`) nằm trong `index.html`.
   - Mọi nút chuyển trang (Sidebar `#sidebarNav .nav-item`, nút có `data-goto`, nút trên thẻ Tour, nút sửa/xóa từng dòng bảng) đều gọi chung hàm `switchView(viewName, opts)` để bật lớp `.active`, đổi tiêu đề `#topbarTitle` và gọi hàm tải dữ liệu tương ứng.

2. **Giao tiếp API & Chống XSS (`apiFetch`, `showToast`, `esc` trong `app.js`)**:
   - Mọi thao tác đọc/ghi dữ liệu trên Website (trừ form đăng nhập HTML và link tải Excel) đều đi qua `apiFetch(url, options)` với `Content-Type: application/json`.
   - Nếu Backend trả mã `401`, `apiFetch` tự chuyển hướng về `/login`. Nếu `!res.ok` hoặc `data.ok === false`, lỗi được ném ra và hiển thị bằng `showToast(err.message, 'error')`.
   - Dữ liệu hiển thị qua `innerHTML` đều đi qua `esc(str)` để thoát ký tự HTML đặc biệt.

3. **Xác thực phiên API (`_require_auth_api` & `_get_user` trong `server.py`)**:
   - Mọi endpoint `/api/*` đều kiểm tra cookie `saigontourist_session` (ký bằng `URLSafeTimedSerializer` với khóa trong `.session_secret`, thời hạn 12 giờ). Nếu không hợp lệ, trả về HTTP `401` JSON.

4. **Chuẩn hóa ngày (`_normalize_date` trong `server.py`)**:
   - Tự chuyển chuỗi `yyyy-mm-dd` (nếu nhập từ input kiểu date) sang `dd/mm/yyyy` trước khi validate hoặc lưu vào SQLite.

5. **Kiểm tra dữ liệu 7 trường khách hàng (`validator.py` dùng chung toàn hệ thống)**:
   - `main.py` và `app.py` gọi trực tiếp 7 hàm đơn lẻ (`kiem_tra_ma_kh`, `kiem_tra_ho_ten`, `kiem_tra_ngay_sinh`, `kiem_tra_gioi_tinh`, `kiem_tra_sdt`, `kiem_tra_email`, `kiem_tra_dia_chi`).
   - `server.py` gọi hàm gộp `val.kiem_tra_khach_hang_form(payload, kiem_tra_ma=...)` (bên trong gọi lại đúng 7 hàm trên) và trả về JSON `{"ok": False, "errors": {...}}` (HTTP `400`).
   - Frontend nhận `err.payload.errors` và gọi `showFormErrors(formId, errors)` để hiện thông báo đỏ ngay dưới từng `<span class="field-error" data-err="...">`.

   | Trường | Ràng buộc trong `validator.py` | Áp dụng khi Thêm | Áp dụng khi Sửa |
   | :--- | :--- | :---: | :---: |
   | `ma_kh` | Gồm cả chữ và số, 1–6 ký tự, không ký tự đặc biệt (`KH006`) + chưa tồn tại | Có | Không (`readonly`) |
   | `ho_ten` | Không rỗng, chỉ chứa chữ cái (có dấu tiếng Việt) và khoảng trắng | Có | Có |
   | `ngay_sinh` | Đúng định dạng `dd/mm/yyyy`, ngày hợp lệ và `<= date.today()` | Có | Có |
   | `gioi_tinh` | Chỉ nhận `Nam` hoặc `Nữ` (chuẩn hóa viết hoa chữ đầu) | Có | Có |
   | `sdt` | Đúng 10 chữ số, bắt đầu bằng `0` | Có | Có |
   | `email` | Khớp regex `ten@mien.xx` | Có | Có |
   | `dia_chi` | Không rỗng sau `.strip()` | Có | Có |

---

## 3. Bảng tổng hợp ánh xạ: Website ↔ Backend ↔ Code Python

| Tính năng trên Website | View / Thành phần Frontend (`index.html`, `login.html`, `app.js`) | Endpoint Backend (`server.py`) | Hàm Python (`khach_hang_db.py`, `export_xlsx.py`) | Tương thích với Python Console (`main.py`) / Streamlit (`app.py`) |
| :--- | :--- | :--- | :--- | :--- |
| **1. Đăng nhập / Đăng xuất** | `login.html` (`#loginForm`), nút Đăng xuất `.logout-link` | `GET/POST /login`, `GET /logout`, `GET /` | `xac_thuc_tai_khoan()` | **Mở rộng mới trên Web** (Console/Streamlit không có xác thực) |
| **2. Trang chủ & Lọc Tour** | `#view-home`, `#heroCategoryTabs`, `#homeTourCards` -> `loadOverview()` | `GET /api/overview` | `lay_thong_ke_tong_quan()`, `lay_danh_sach_tour()`, `lay_lich_su_dang_ky()` | **Mở rộng mới trên Web** |
| **3. Danh sách & Tìm kiếm KH** | `#view-list`, `#listSearchInput`, `#listTourFilter` -> `loadCustomers()` | `GET /api/customers?q=&ma_tour=` | `lay_khach_hang_kem_tour()` | **Nâng cấp từ Chức năng 4** (`tim_kiem_khach_hang` theo mã) & bảng `lay_tat_ca_khach_hang()` ở Streamlit |
| **4. Xuất file Excel** | Nút `#exportExcelBtn` (cập nhật `href` theo bộ lọc) | `GET /api/customers/export` | `lay_khach_hang_kem_tour()` + `export_xlsx.tao_file_xlsx()` | **Mở rộng mới trên Web** |
| **5. Nhập khách hàng mới** | `#view-add`, `#addCustomerForm`, `#suggestCodeBtn` -> `prepareAddForm()` | `GET /api/customers/next-code`, `POST /api/customers` | `goi_y_ma_kh_tiep_theo()`, `kiem_tra_ton_tai()`, `them_khach_hang()`, `them_dang_ky_tour()` | **Tương thích Chức năng 1** (`nhap_thong_tin_kh` dùng chung `them_khach_hang` & `validator`) + mở rộng gợi ý mã & gắn tour |
| **6. Cập nhật thông tin KH** | `#view-edit`, `#editSelector`, `#editCustomerForm` -> `prepareEditView()` | `PUT /api/customers/{ma_kh}` | `kiem_tra_ton_tai()`, `cap_nhat_khach_hang()`, `gan_hoac_cap_nhat_tour_kh()` | **Tương thích Chức năng 3** (`cap_nhat_thong_tin_kh` dùng chung `cap_nhat_khach_hang` & `validator`) + mở rộng đổi tour |
| **7. Xóa khách hàng** | `#view-delete`, `#deleteSearchInput`, `#confirmDeleteBtn` -> `prepareDeleteView()` | `DELETE /api/customers/{ma_kh}` | `xoa_khach_hang()` | **Tương thích Chức năng 2** (`xoa_thong_tin_kh` đều hiển thị chi tiết xác nhận trước khi gọi `xoa_khach_hang`) |
| **8. Quản trị Tour, Nhắc việc & Công nợ** | `#view-management`, `#bookingModal`, `#paymentModal`, `#addNotifForm` -> `loadManagement()` | `GET /api/management`, `POST /api/bookings`, `PATCH /api/bookings/{id}`, `/api/notifications*` | `lay_lich_su_dang_ky()`, `them_dang_ky_tour()`, `cap_nhat_booking()`, `*_thong_bao()` | **Mở rộng mới trên Web** |
| **9. Cài đặt Tour & Mật khẩu** | `#view-settings`, `#addTourForm`, `#changePasswordForm` -> `loadSettings()` | `GET/POST /api/tours`, `DELETE /api/tours/{ma_tour}`, `POST /api/settings/password` | `lay_danh_sach_tour()`, `them_tour()`, `xoa_tour()`, `doi_mat_khau()` | **Mở rộng mới trên Web** |

---

## 4. Giải thích chi tiết hoạt động Backend – Frontend & So sánh Python

### 4.1. Đăng nhập & Phiên làm việc (Mở rộng trên Web)
- **Frontend (`templates/login.html`)**: `#loginForm` gửi `POST /login` (hỗ trợ cả form HTML truyền thống lẫn JSON). Có nút `#togglePwBtn` ẩn/hiện mật khẩu và `#fillDemoBtn` điền nhanh `admin / admin123`.
- **Backend (`server.py` + `khach_hang_db.py`)**:
  - `login_submit` gọi `db.xac_thuc_tai_khoan(conn, username, password)` -> `_verify_password()` băm lại mật khẩu nhập vào bằng PBKDF2-SHA256 với salt lấy từ DB và so sánh bằng `secrets.compare_digest`.
  - Nếu đúng: đóng gói thông tin user (`username`, `ho_ten`, `vai_tro`) vào cookie `saigontourist_session` (`httponly=True, samesite="lax"`) và chuyển hướng về `/` (`dashboard_page` render `index.html` kèm `user`).
  - `GET /logout` xóa cookie và chuyển hướng về `/login`.

### 4.2. Trang chủ Tổng quan & Danh mục Tour (Mở rộng trên Web)
- **Frontend (`#view-home`, `loadOverview()`, `renderOverview()`)**:
  - Khi mở web hoặc nhấn tab Trang chủ, `loadOverview()` gọi `GET /api/overview`, lưu `state.stats` và `state.tours`, đồng thời nạp sẵn danh sách tour cho tất cả `<select>` qua `populateTourSelects()`.
  - Điền 5 chỉ số KPI (`tong_khach_hang`, `tong_tour`, `tour_sap_khoi_hanh`, `tong_doanh_thu`, `da_thu`).
  - Các nút `#heroCategoryTabs` lọc trực tiếp trên `state.tours` ở trình duyệt (không cần gọi lại API), tính số chỗ còn lại `so_cho_toi_da - da_dat`. Nút **Đăng ký khách** trên mỗi thẻ gọi `switchView('add', { maTour })` để chọn sẵn tour đó ở form thêm khách.
- **Backend (`api_overview`)**: Gọi `db.lay_thong_ke_tong_quan()` (tính `COUNT`/`SUM` từ `khach_hang`, `tours`, `dang_ky_tour`) và `db.lay_danh_sach_tour()` (`LEFT JOIN dang_ky_tour` tính `SUM(so_luong_khach) AS da_dat`).

### 4.3. Danh sách, Tìm kiếm, Lọc Tour & Xuất Excel (Tương thích nâng cao)
- **Hoạt động Web**:
  - `loadCustomers()` đọc từ khóa `#listSearchInput` và mã tour `#listTourFilter`, gọi `GET /api/customers?q=...&ma_tour=...` (kèm `GET /api/tours` nếu chưa có danh sách tour).
  - Backend `api_customers_list` gọi `db.lay_khach_hang_kem_tour()`: truy vấn `khach_hang` kết hợp (`LEFT JOIN`) với bản ghi `dang_ky_tour` có `id` lớn nhất của mỗi khách để lấy `ten_tour` gần nhất; lọc `LOWER(...) LIKE %kw%` trên 5 cột (`ma_kh`, `ho_ten`, `sdt`, `email`, `t.ten_tour`) và lọc theo `ma_tour`.
  - Frontend phân trang ở client (`pageSize = 7` dòng/trang) qua `renderCustomersTable()` và `renderPagination()`.
  - **Xuất Excel**: Mỗi lần `loadCustomers()` chạy, `href` của `#exportExcelBtn` được cập nhật thành `/api/customers/export?q=...&ma_tour=...`. Khi bấm nút, `api_customers_export` chạy lại truy vấn lọc tương ứng và gọi `export_xlsx.tao_file_xlsx()` tạo tệp `.xlsx` chuẩn XML/ZIP bằng thư viện chuẩn Python (tiêu đề in đậm nền xanh `#0F3469`, hỗ trợ tiếng Việt UTF-8) rồi trả về dạng tải xuống.
- **So với Python gốc (`main.py`, `app.py`)**:
  - `main.py` (`tim_kiem_thong_tin_kh`) chỉ cho nhập đúng 1 `ma_kh` -> gọi `db.tim_kiem_khach_hang()` -> in 7 trường ra console.
  - `app.py` tách thành 2 mục: tìm đúng 1 `ma_kh` (`st.table([kh])`) và xem toàn bộ (`db.lay_tat_ca_khach_hang()`).
  - Website hợp nhất cả hai thành 1 màn hình có tìm kiếm gần đúng đa trường, lọc theo tour, phân trang và xuất `.xlsx`.

### 4.4. Nhập khách hàng mới (Tương thích Chức năng 1)
- **Hoạt động Web**:
  - Khi vào `#view-add`, `prepareAddForm()` gọi `GET /api/customers/next-code` -> `db.goi_y_ma_kh_tiep_theo()` (tìm số lớn nhất trong các mã dạng `KHxxx` và tăng lên 1) để điền sẵn `#addMaKh` (có thể bấm `#suggestCodeBtn` để lấy lại). Nếu được điều hướng từ thẻ tour ở Trang chủ, `#addTour` được chọn sẵn.
  - Khi gửi `#addCustomerForm`, `POST /api/customers` tự sinh mã nếu người dùng xóa trống `ma_kh`, validate toàn bộ form (kèm `db.kiem_tra_ton_tai()`), lưu khách hàng bằng `db.them_khach_hang()`. Nếu có chọn `ma_tour`, backend gọi thêm `db.them_dang_ky_tour()` để ghi nhận luôn đơn đăng ký tour ban đầu (mặc định trạng thái `Đang tham gia`). Thành công thì reset form và chuyển về `#view-list`.
- **So với Python gốc (`main.py`, `app.py`)**:
  - Dùng chung `db.kiem_tra_ton_tai()`, `db.them_khach_hang()` và toàn bộ logic `validator.py`.
  - **Khác biệt luồng nhập**: `main.py` dùng 7 vòng lặp `while True` bắt nhập đúng từng trường mới qua trường sau; `app.py` và Website cho nhập cả biểu mẫu rồi kiểm tra 1 lần; Website bổ sung tự gợi ý mã, `ghi_chu`, và đăng ký tour ngay khi tạo khách.

### 4.5. Cập nhật thông tin khách hàng (Tương thích Chức năng 3)
- **Hoạt động Web**:
  - Có 2 lối vào `#view-edit`: bấm icon sửa trên dòng khách hàng ở `#view-list` (truyền `maKh`) hoặc chọn từ menu bên trái (tự chọn khách hàng đầu tiên trong `#editSelector`).
  - `prepareEditView()` tải mới `/api/customers` và `/api/tours`, điền dropdown `#editSelector` và gọi `fillEditForm()` đổ dữ liệu cũ vào form (`#editMaKh` đặt `readonly`). Đổi người trên `#editSelector` sẽ nạp lại form ngay lập tức.
  - Khi lưu, `PUT /api/customers/{ma_kh}` kiểm tra tồn tại, validate 6 trường (`kiem_tra_ma=False`), gọi `db.cap_nhat_khach_hang()`. Nếu có chọn `ma_tour`, gọi thêm `db.gan_hoac_cap_nhat_tour_kh()` để đổi tour trên đơn đăng ký gần nhất (hoặc tạo mới nếu khách chưa có đơn nào).
- **So với Python gốc (`main.py`, `app.py`)**:
  - Dùng chung `db.kiem_tra_ton_tai()`, `db.cap_nhat_khach_hang()` và 6 hàm validate.
  - `main.py` cho phép nhấn `Enter` để giữ giá trị cũ; `app.py` và Website điền sẵn giá trị cũ vào ô nhập. Riêng Website cho phép đổi tour đăng ký ngay trong màn hình sửa.

### 4.6. Xóa khách hàng (Tương thích Chức năng 2)
- **Hoạt động Web**:
  - `prepareDeleteView(preselectMaKh)` tải `/api/customers`. Khung trái lọc danh sách tức thì phía client theo `#deleteSearchInput` (`renderDeleteList`), khung phải hiển thị chi tiết khách đang chọn (`renderDeleteDetail`: Mã KH, Họ tên, SĐT, Email, Tour) kèm hộp cảnh báo xác nhận.
  - Khi bấm `#confirmDeleteBtn`, gọi `DELETE /api/customers/{ma_kh}` -> `db.xoa_khach_hang()` xóa các bản ghi trong `dang_ky_tour` của khách hàng đó rồi xóa bản ghi trong `khach_hang`. Sau đó tải lại danh sách xóa.
- **So với Python gốc (`main.py`, `app.py`)**:
  - Cả 3 phiên bản giữ nguyên quy trình an toàn: **tìm -> hiển thị chi tiết -> xác nhận -> mới gọi `db.xoa_khach_hang()`** (`main.py` hỏi `Y/N`, `app.py` hiện `st.json(kh)` + nút xác nhận, Website dùng bố cục 2 cột + `.warning-box`).

### 4.7. Quản trị Đăng ký Tour, Nhắc việc & Công nợ (Mở rộng trên Web)
- **Hoạt động Web (`#view-management`)**:
  - `loadManagement()` gọi song song `/api/management`, `/api/customers`, `/api/tours`. Giao diện chia 3 khối (có 4 tab lọc ở client: `Tất cả`, `Lịch sử đăng kí Tour`, `Nhắc việc & thông báo`, `Thanh toán và công nợ`; chuông `#topbarBellBtn` trên thanh topbar cũng nhảy thẳng vào tab Nhắc việc):
    1. **Đăng ký tour mới (`#bookingModal` -> `POST /api/bookings`)**: Chọn khách hàng, tour, số lượng khách, số tiền đã thanh toán, trạng thái tour. Backend `db.them_dang_ky_tour()` tự tính `tong_tien = gia_tour * so_luong_khach` và giới hạn `da_thanh_toan` trong `[0, tong_tien]`.
    2. **Nhắc việc & Thông báo**: Thêm (`POST /api/notifications` -> `db.them_thong_bao`), đánh dấu đã xem (`PATCH /api/notifications/{id}/read` -> `db.danh_dau_da_doc`), xóa (`DELETE /api/notifications/{id}` -> `db.xoa_thong_bao`). Chấm đỏ `#topbarNotifDot` tự bật/tắt theo số thông báo chưa đọc (`da_doc == 0`).
    3. **Thanh toán & Công nợ (`#paymentModal` -> `PATCH /api/bookings/{id}`)**: Bảng hiển thị `con_no = tong_tien - da_thanh_toan` và trạng thái thanh toán tính tự động trong SQL (`Đã hoàn thành` / `Chờ thanh toán`). Bấm **Cập nhật** mở modal sửa `da_thanh_toan` và `trang_thai_tour`, gọi `db.cap_nhat_booking()`.

### 4.8. Cài đặt Danh mục Tour & Đổi mật khẩu (Mở rộng trên Web)
- **Hoạt động Web (`#view-settings`)**:
  - **Quản lý Tour**: `loadSettings()` gọi `GET /api/tours` điền bảng `#settingsToursBody`. Thêm tour (`#addTourForm` -> `POST /api/tours`) kiểm tra `gia_tour > 0` và trùng `ma_tour` (trả `409`) rồi gọi `db.them_tour()`. Xóa tour (`DELETE /api/tours/{ma_tour}`) gọi `db.xoa_tour()`.
  - **Đổi mật khẩu (`#changePasswordForm` -> `POST /api/settings/password`)**: Yêu cầu `new_password` tối thiểu 6 ký tự; `db.doi_mat_khau()` xác minh lại mật khẩu cũ qua `xac_thuc_tai_khoan()` trước khi băm và cập nhật mật khẩu mới vào bảng `tai_khoan`.

---

## 5. Ghi chú kiểm tra tương thích (Phát hiện từ mã nguồn hiện tại)

Khi kiểm tra thực tế giữa Website và phần code Python, có 4 điểm kỹ thuật đáng lưu ý:

1. **Dữ liệu `ghi_chu` khi sửa từ Console (`main.py`) / Streamlit (`app.py`)**:
   - `them_khach_hang` và `cap_nhat_khach_hang` trong `khach_hang_db.py` hỗ trợ tương thích ngược qua `(kh.get("ghi_chu") or "").strip()`. Tuy nhiên, nếu một khách hàng được nhập `ghi_chu` trên Website rồi sau đó bị sửa bằng `main.py` hoặc `app.py` (hai file này không truyền khóa `ghi_chu`), câu lệnh `UPDATE` sẽ ghi đè `ghi_chu` thành chuỗi rỗng `""`.
2. **Đổi tour trên màn hình Cập nhật (`db.gan_hoac_cap_nhat_tour_kh`)**:
   - Khi khách hàng đã có đơn đăng ký tour trước đó (ví dụ `so_luong_khach = 2` hoặc đã thanh toán một phần) và người dùng đổi sang tour khác ở `#view-edit`, hàm chỉ cập nhật `ma_tour` và đặt `tong_tien = int(tour["gia_tour"])` (theo đơn giá 1 khách), chưa nhân lại theo `so_luong_khach` và chưa kiểm tra lại nếu `da_thanh_toan > tong_tien` mới.
3. **Bỏ qua lỗi số khi gắn tour lúc thêm khách hàng (`server.py`, `api_customers_create`)**:
   - Khi tạo khách hàng kèm `ma_tour`, nếu `da_thanh_toan` hoặc `so_luong_khach` bị lỗi chuyển đổi `int(...)`, khối `except ValueError: pass` bỏ qua việc tạo đơn đăng ký tour nhưng vẫn trả về thành công cho việc tạo khách hàng.
4. **Trường `recent_bookings` trong `GET /api/overview`**:
   - Backend `api_overview` có truy vấn và trả về `recent_bookings` (5 đơn đăng ký gần nhất), nhưng hàm `renderOverview()` trong `app.js` hiện chưa sử dụng trường này để hiển thị trên Trang chủ.

---

## 6. So sánh tương thích theo 10 bước xây dựng Website Quản trị

Dưới đây là bảng đối chiếu mức độ tương thích của dự án **Saigontourist CRM** (`saigontourist_web`) với quy trình chuẩn 10 bước tạo Website Quản trị:

| Bước chuẩn | Mức độ tương thích | Đã có trong dự án hiện tại | Còn thiếu / Cần bổ sung nếu mở rộng |
| :--- | :---: | :--- | :--- |
| **1. Xác định yêu cầu** | **Cao (80%)** | Quản lý rõ 3 nhóm dữ liệu: Khách hàng (`khach_hang`), Tour (`tours`), Đăng ký tour & Công nợ (`dang_ky_tour`) + Nhắc việc (`thong_bao`). Đủ chức năng cốt lõi: đăng nhập, CRUD, tìm kiếm, lọc, thống kê KPI, xuất Excel. | Chỉ phục vụ 1 vai trò quản trị viên (`admin`); chưa có quản lý nhiều tài khoản nhân viên / cộng tác viên và ma trận phân quyền. |
| **2. Thiết kế CSDL** | **Cao (85%)** | Có 5 bảng SQLite (`khach_hang`, `tours`, `dang_ky_tour`, `thong_bao`, `tai_khoan`); quan hệ 1–N từ `khach_hang` và `tours` sang `dang_ky_tour` (tương đương N–N có khóa ngoại `ON DELETE CASCADE`). Tự nâng cấp bảng cũ qua `ALTER TABLE`. | Chưa tách bảng `roles`/`permissions` (`vai_tro` hiện là chuỗi text). Chưa có tệp tài liệu sơ đồ ERD riêng trong `saigontourist_web` (xem sơ đồ quan hệ từ `khach_hang_db.py` bên dưới). |
| **3. Chọn công nghệ** | **Đạt (100% đúng hướng tự code nhẹ)** | Chọn hướng tự code toàn phần gọn nhẹ: Python (**Starlette + Uvicorn + Jinja2**) + **HTML/CSS/JS thuần** + **SQLite** + `zipfile`/XML thuần cho Excel (`requirements.txt` chỉ 6 thư viện). Dùng chung lõi Python với `main.py` & `app.py`. | Nếu nhiều người ghi dữ liệu đồng thời qua mạng (multi-user production), nên nâng cấp SQLite lên PostgreSQL hoặc MySQL. |
| **4. Thiết kế giao diện (UI/UX)** | **Đầy đủ (95%)** | Tự thiết kế theo nhận diện Saigontourist (không phụ thuộc AdminLTE/CoreUI): Sidebar (`#sidebar`), Topbar (`header.topbar`), 7 view SPA (`#view-home`, `list`, `add`, `edit`, `delete`, `management`, `settings`). Có responsive `@media` tại `1120px` và `900px` (`#mobileMenuBtn`). | Chưa có màn hình "Chi tiết khách hàng" riêng khi bấm từ danh sách (hiện xem đầy đủ nhất ở form Sửa hoặc khung Xóa). |
| **5. Xác thực & Phân quyền** | **Trung bình (60%)** | Đăng nhập/đăng xuất (`/login`, `/logout`), đổi mật khẩu (`/api/settings/password`). Băm mật khẩu bằng **PBKDF2-SHA256** (100.000 vòng + salt ngẫu nhiên) tương đương chuẩn `bcrypt`. Bảo vệ route trang (`/`) và mọi API (`/api/*`) qua cookie `saigontourist_session` (`itsdangerous`). | Chưa có **RBAC** (phân quyền Super Admin / Editor / Viewer — `_require_auth_api` mới kiểm tra đã đăng nhập) và chưa có luồng **Quên mật khẩu**. |
| **6. Chức năng chính** | **Khá đầy đủ (75%)** | Dashboard KPI + lọc tour theo loại; CRUD Khách hàng; Thêm/Xóa Tour; Tạo & cập nhật Công nợ/Trạng thái booking; Nhắc việc; Tìm kiếm đa trường + lọc tour + phân trang client (`7` dòng/trang); Xuất Excel `.xlsx`. | Chưa có **Biểu đồ** trên Dashboard, **Sắp xếp cột** trên bảng, **Sửa thông tin Tour** ở Cài đặt, **Upload ảnh/tệp**, **Xuất PDF**, và **Nhật ký hoạt động (Audit Log)**. |
| **7. Bảo mật** | **Cơ bản tốt (65%)** | Chống **SQL Injection** bằng parameterized queries (`?`) 100%; chống **XSS** bằng `esc()` ở JS & auto-escape của Jinja2; cookie dùng `HttpOnly` + `SameSite=Lax` + secret lưu trong `.session_secret`. | Chưa có **CSRF token**, **giới hạn số lần đăng nhập sai** (rate limit), **2FA**, và **HTTPS (`Secure` cookie)** do chạy nội bộ HTTP. Trang `/login` còn nút điền nhanh `admin / admin123` (`#fillDemoBtn`). |
| **8. Kiểm thử** | **Thấp (30%)** | Quy tắc kiểm tra dữ liệu sai/thiếu đã tách gọn trong `validator.py`; giao diện đã có breakpoint cho desktop/tablet/mobile trong `style.css`. | Chưa có bộ **test tự động** (`pytest` / `unittest` cho API & `validator.py`, hay test đa trình duyệt tự động). Hiện mới kiểm thử thủ công. |
| **9. Triển khai (Deploy)** | **Mức Local (25%)** | Có sẵn `chay_web.bat` tự kiểm tra Python, cài thư viện thiếu, mở trình duyệt và chạy `server.py` tại `http://127.0.0.1:8000` (chạy nội bộ 1 máy rất tiện). | Chưa sẵn sàng deploy cloud: `server.py` bind cứng `127.0.0.1:8000` (chưa đọc `PORT`/`.env`), chưa có `Dockerfile`/Procfile, chưa cấu hình SSL và chưa có sao lưu tự động `saigontourist.db`. |
| **10. Bảo trì** | **Cơ bản (40%)** | Code chia mô-đun sạch (`server.py`, `khach_hang_db.py`, `validator.py`, `export_xlsx.py`), dễ đọc/sửa; Uvicorn in log request ra console (`log_level="info"`). | Chưa có **ghi log lỗi ra file** xoay vòng, `requirements.txt` mới ghi `>=` (chưa khóa phiên bản ổn định), chưa có cơ chế theo dõi lỗi/thu thập phản hồi. |

### Sơ đồ ERD suy ra từ `khach_hang_db.py` (bổ sung cho Bước 2)

```mermaid
erDiagram
    KHACH_HANG ||--o{ DANG_KY_TOUR : "dang_ky (1-N)"
    TOURS ||--o{ DANG_KY_TOUR : "duoc_dat (1-N)"

    KHACH_HANG {
        TEXT ma_kh PK
        TEXT ho_ten
        TEXT ngay_sinh
        TEXT gioi_tinh
        TEXT sdt
        TEXT email
        TEXT dia_chi
        TEXT ghi_chu
        TEXT ngay_tao
    }
    TOURS {
        TEXT ma_tour PK
        TEXT ten_tour
        TEXT loai_tour
        TEXT ngay_khoi_hanh
        TEXT so_ngay
        INTEGER gia_tour
        INTEGER so_cho_toi_da
        TEXT mo_ta
        TEXT trang_thai
    }
    DANG_KY_TOUR {
        INTEGER id PK
        TEXT ma_kh FK
        TEXT ma_tour FK
        TEXT ngay_dang_ky
        INTEGER so_luong_khach
        INTEGER tong_tien
        INTEGER da_thanh_toan
        TEXT trang_thai_tour
        TEXT ghi_chu
    }
    THONG_BAO {
        INTEGER id PK
        TEXT tieu_de
        TEXT loai
        TEXT ngay_tao
        INTEGER da_doc
    }
    TAI_KHOAN {
        TEXT username PK
        TEXT password_hash
        TEXT ho_ten
        TEXT vai_tro
    }
```

### Tóm tắt ưu tiên nếu muốn hoàn thiện lên bản Production
1. **Ngắn hạn (dễ làm ngay)**: Gỡ nút điền nhanh tài khoản mẫu ở `login.html` và đổi mật khẩu mặc định; thêm bộ test `pytest` cho `validator.py` & các route `server.py`; thêm chức năng sửa Tour và sửa 4 điểm lưu ý ở **Mục 5**.
2. **Trung hạn (nâng cấp nghiệp vụ)**: Bổ sung bảng `roles`/RBAC (Super Admin, Nhân viên, Xem), `audit_log`, biểu đồ doanh thu trên Dashboard, và nút Xuất PDF / Upload ảnh tour.
3. **Khi đưa lên Internet (Deploy)**: Đọc `HOST`/`PORT`/`SECRET_KEY` từ biến môi trường (`.env`), bật HTTPS + `Secure` cookie + CSRF token + giới hạn đăng nhập sai, chuyển DB sang PostgreSQL (hoặc thiết lập cron sao lưu định kỳ `saigontourist.db`).
