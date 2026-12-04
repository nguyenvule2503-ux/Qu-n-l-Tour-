import streamlit as st
import khach_hang_db as db
import validator as val

st.set_page_config(page_title="Quản lý Khách hàng - Saigontourist", layout="wide")

# Kết nối CSDL dùng chung với bản Python Console
conn = db.ket_noi_csdl()

st.title("Hệ thống Quản lý Khách hàng - Saigontourist")

menu = st.sidebar.radio(
    "Chọn chức năng:",
    [
        "1. Nhập thông tin khách hàng",
        "2. Xóa thông tin khách hàng",
        "3. Cập nhật thông tin khách hàng",
        "4. Tìm kiếm thông tin khách hàng",
        "Danh sách toàn bộ khách hàng",
    ],
)

# --- 1. NHẬP THÔNG TIN ---
if menu == "1. Nhập thông tin khách hàng":
    st.subheader("Nhập thông tin khách hàng mới")
    with st.form("form_them_kh"):
        ma_kh = st.text_input("Mã khách hàng (chữ + số, <= 6 ký tự, VD: KH001)").strip().upper()
        ho_ten = st.text_input("Họ tên")
        ngay_sinh = st.text_input("Ngày sinh (dd/mm/yyyy)", placeholder="25/03/2000")
        gioi_tinh = st.selectbox("Giới tính", ["Nam", "Nữ"])
        sdt = st.text_input("Số điện thoại (10 chữ số, bắt đầu bằng 0)")
        email = st.text_input("Email (ten@mien.xx)")
        dia_chi = st.text_input("Địa chỉ")
        submitted = st.form_submit_button("Lưu khách hàng")

    if submitted:
        loi = []
        if not val.kiem_tra_ma_kh(ma_kh) or db.kiem_tra_ton_tai(conn, ma_kh):
            loi.append("Mã không hợp lệ hoặc đã tồn tại.")
        if not val.kiem_tra_ho_ten(ho_ten):
            loi.append("Họ tên không hợp lệ (không rỗng, chỉ gồm chữ cái).")
        if not val.kiem_tra_ngay_sinh(ngay_sinh):
            loi.append("Ngày sinh không hợp lệ (đúng dd/mm/yyyy và không ở tương lai).")
        if not val.kiem_tra_gioi_tinh(gioi_tinh):
            loi.append("Giới tính chỉ nhận Nam hoặc Nữ.")
        if not val.kiem_tra_sdt(sdt):
            loi.append("Số điện thoại không hợp lệ (10 chữ số, bắt đầu bằng 0).")
        if not val.kiem_tra_email(email):
            loi.append("Email không hợp lệ.")
        if not val.kiem_tra_dia_chi(dia_chi):
            loi.append("Địa chỉ không được để trống.")

        if loi:
            for msg in loi:
                st.error(msg)
        else:
            db.them_khach_hang(conn, {
                "ma_kh": ma_kh,
                "ho_ten": ho_ten,
                "ngay_sinh": ngay_sinh,
                "gioi_tinh": gioi_tinh,
                "sdt": sdt,
                "email": email,
                "dia_chi": dia_chi,
            })
            st.success("Đã thêm khách hàng thành công!")

# --- 2. XÓA THÔNG TIN ---
elif menu == "2. Xóa thông tin khách hàng":
    st.subheader("Xóa thông tin khách hàng")
    ma_xoa = st.text_input("Nhập mã khách hàng cần xóa:").strip().upper()
    if ma_xoa:
        kh = db.tim_kiem_khach_hang(conn, ma_xoa)
        if not kh:
            st.error("Mã khách hàng không tồn tại. Vui lòng nhập lại!")
        else:
            st.json(kh)
            if st.button("Xác nhận xóa khách hàng này"):
                db.xoa_khach_hang(conn, ma_xoa)
                st.success(f"Đã xóa khách hàng {ma_xoa} thành công!")

# --- 3. CẬP NHẬT THÔNG TIN ---
elif menu == "3. Cập nhật thông tin khách hàng":
    st.subheader("Cập nhật thông tin khách hàng")
    ma_sua = st.text_input("Nhập mã khách hàng cần cập nhật:").strip().upper()
    if ma_sua:
        kh = db.tim_kiem_khach_hang(conn, ma_sua)
        if not kh:
            st.error("Mã khách hàng không tồn tại. Vui lòng nhập lại!")
        else:
            with st.form("form_cap_nhat"):
                ho_ten = st.text_input("Họ tên", value=kh["ho_ten"])
                ngay_sinh = st.text_input("Ngày sinh (dd/mm/yyyy)", value=kh["ngay_sinh"])
                gioi_tinh = st.selectbox("Giới tính", ["Nam", "Nữ"], index=0 if kh["gioi_tinh"] == "Nam" else 1)
                sdt = st.text_input("Số điện thoại", value=kh["sdt"])
                email = st.text_input("Email", value=kh["email"])
                dia_chi = st.text_input("Địa chỉ", value=kh["dia_chi"])
                saved = st.form_submit_button("Lưu cập nhật")

            if saved:
                hop_le = (
                    val.kiem_tra_ho_ten(ho_ten)
                    and val.kiem_tra_ngay_sinh(ngay_sinh)
                    and val.kiem_tra_gioi_tinh(gioi_tinh)
                    and val.kiem_tra_sdt(sdt)
                    and val.kiem_tra_email(email)
                    and val.kiem_tra_dia_chi(dia_chi)
                )
                if not hop_le:
                    st.error("Thông tin không hợp lệ. Vui lòng nhập lại!")
                else:
                    db.cap_nhat_khach_hang(conn, ma_sua, {
                        "ho_ten": ho_ten,
                        "ngay_sinh": ngay_sinh,
                        "gioi_tinh": gioi_tinh,
                        "sdt": sdt,
                        "email": email,
                        "dia_chi": dia_chi,
                    })
                    st.success("Thông tin đã được cập nhật!")

# --- 4. TÌM KIẾM THÔNG TIN ---
elif menu == "4. Tìm kiếm thông tin khách hàng":
    st.subheader("Tìm kiếm thông tin khách hàng")
    ma_tim = st.text_input("Nhập mã khách hàng cần tìm:").strip().upper()
    if ma_tim:
        kh = db.tim_kiem_khach_hang(conn, ma_tim)
        if kh:
            st.success("Tìm thấy thông tin khách hàng:")
            st.table([kh])
        else:
            st.error("Mã khách hàng không tồn tại. Vui lòng nhập lại!")

# --- XEM DANH SÁCH ---
elif menu == "Danh sách toàn bộ khách hàng":
    st.subheader("Danh sách khách hàng hiện có")
    ds = db.lay_tat_ca_khach_hang(conn)
    if ds:
        st.table(ds)
    else:
        st.info("Chưa có dữ liệu khách hàng nào.")