import khach_hang_db as db
import validator as val


def hien_thi_chi_tiet(kh: dict) -> None:
    """Hàm phụ trợ hiển thị đầy đủ 7 trường thông tin của một khách hàng."""
    print("-" * 45)
    print(f"Mã KH     : {kh['ma_kh']}")
    print(f"Họ tên    : {kh['ho_ten']}")
    print(f"Ngày sinh : {kh['ngay_sinh']}")
    print(f"Giới tính : {kh['gioi_tinh']}")
    print(f"Số ĐT     : {kh['sdt']}")
    print(f"Email     : {kh['email']}")
    print(f"Địa chỉ   : {kh['dia_chi']}")
    print("-" * 45)


def nhap_thong_tin_kh(conn) -> None:
    """Chức năng 1: Nhập mới thông tin khách hàng và kiểm tra ràng buộc từng trường."""
    print("\n--- NHẬP THÔNG TIN KHÁCH HÀNG MỚI ---")

    while True:
        ma_kh = input("Nhập mã khách hàng (chữ + số, <= 6 ký tự, VD: KH006): ").strip().upper()
        if val.kiem_tra_ma_kh(ma_kh) and not db.kiem_tra_ton_tai(conn, ma_kh):
            break
        print(">> Mã không hợp lệ hoặc đã tồn tại. Vui lòng nhập lại!")

    while True:
        ho_ten = input("Nhập họ tên: ").strip()
        if val.kiem_tra_ho_ten(ho_ten):
            break
        print(">> Họ tên không hợp lệ. Vui lòng nhập lại!")

    while True:
        ngay_sinh = input("Nhập ngày sinh (dd/mm/yyyy): ").strip()
        if val.kiem_tra_ngay_sinh(ngay_sinh):
            break
        print(">> Ngày sinh không hợp lệ. Vui lòng nhập lại!")

    while True:
        gioi_tinh = input("Nhập giới tính (Nam/Nữ): ").strip().capitalize()
        if val.kiem_tra_gioi_tinh(gioi_tinh):
            break
        print(">> Giới tính chỉ nhận Nam hoặc Nữ. Vui lòng nhập lại!")

    while True:
        sdt = input("Nhập số điện thoại (10 số, bắt đầu bằng 0): ").strip()
        if val.kiem_tra_sdt(sdt):
            break
        print(">> Số điện thoại không hợp lệ. Vui lòng nhập lại!")

    while True:
        email = input("Nhập email (ten@mien.xx): ").strip()
        if val.kiem_tra_email(email):
            break
        print(">> Email không hợp lệ. Vui lòng nhập lại!")

    while True:
        dia_chi = input("Nhập địa chỉ: ").strip()
        if val.kiem_tra_dia_chi(dia_chi):
            break
        print(">> Địa chỉ không được để trống. Vui lòng nhập lại!")

    db.them_khach_hang(conn, {
        "ma_kh": ma_kh,
        "ho_ten": ho_ten,
        "ngay_sinh": ngay_sinh,
        "gioi_tinh": gioi_tinh,
        "sdt": sdt,
        "email": email,
        "dia_chi": dia_chi,
    })
    print(">> Đã thêm khách hàng thành công!")


def xoa_thong_tin_kh(conn) -> None:
    """Chức năng 2: Xóa thông tin khách hàng theo mã có bước xác nhận an toàn."""
    print("\n--- XÓA THÔNG TIN KHÁCH HÀNG ---")
    if not db.lay_tat_ca_khach_hang(conn):
        print(">> Danh sách khách hàng đang trống!")
        return

    while True:
        ma_kh = input("Nhập mã khách hàng cần xóa (hoặc nhập 0 để hủy): ").strip().upper()
        if ma_kh == "0":
            return
        if db.kiem_tra_ton_tai(conn, ma_kh):
            break
        print(">> Mã khách hàng không tồn tại. Vui lòng nhập lại!")

    kh = db.tim_kiem_khach_hang(conn, ma_kh)
    hien_thi_chi_tiet(kh)
    xac_nhan = input("Bạn có chắc chắn muốn xóa khách hàng này? (Y/N): ").strip().upper()
    if xac_nhan == "Y":
        db.xoa_khach_hang(conn, ma_kh)
        print(">> Đã xóa khách hàng thành công!")
    else:
        print(">> Đã hủy thao tác xóa.")


def cap_nhat_thong_tin_kh(conn) -> None:
    """Chức năng 3: Cập nhật thông tin khách hàng và kiểm tra lại toàn bộ ràng buộc."""
    print("\n--- CẬP NHẬT THÔNG TIN KHÁCH HÀNG ---")
    if not db.lay_tat_ca_khach_hang(conn):
        print(">> Danh sách khách hàng đang trống!")
        return

    while True:
        ma_kh = input("Nhập mã khách hàng cần cập nhật (hoặc nhập 0 để hủy): ").strip().upper()
        if ma_kh == "0":
            return
        if db.kiem_tra_ton_tai(conn, ma_kh):
            break
        print(">> Mã khách hàng không tồn tại. Vui lòng nhập lại!")

    kh_cu = db.tim_kiem_khach_hang(conn, ma_kh)
    print("Thông tin hiện tại:")
    hien_thi_chi_tiet(kh_cu)
    print("(Nhấn Enter nếu muốn giữ nguyên thông tin cũ)")

    while True:
        ho_ten = input(f"Họ tên mới [{kh_cu['ho_ten']}]: ").strip() or kh_cu["ho_ten"]
        ngay_sinh = input(f"Ngày sinh mới [{kh_cu['ngay_sinh']}]: ").strip() or kh_cu["ngay_sinh"]
        gioi_tinh = (input(f"Giới tính mới [{kh_cu['gioi_tinh']}]: ").strip() or kh_cu["gioi_tinh"]).capitalize()
        sdt = input(f"SĐT mới [{kh_cu['sdt']}]: ").strip() or kh_cu["sdt"]
        email = input(f"Email mới [{kh_cu['email']}]: ").strip() or kh_cu["email"]
        dia_chi = input(f"Địa chỉ mới [{kh_cu['dia_chi']}]: ").strip() or kh_cu["dia_chi"]

        hop_le = (
            val.kiem_tra_ho_ten(ho_ten)
            and val.kiem_tra_ngay_sinh(ngay_sinh)
            and val.kiem_tra_gioi_tinh(gioi_tinh)
            and val.kiem_tra_sdt(sdt)
            and val.kiem_tra_email(email)
            and val.kiem_tra_dia_chi(dia_chi)
        )
        if hop_le:
            break
        print(">> Thông tin không hợp lệ. Vui lòng nhập lại!")

    db.cap_nhat_khach_hang(conn, ma_kh, {
        "ho_ten": ho_ten,
        "ngay_sinh": ngay_sinh,
        "gioi_tinh": gioi_tinh,
        "sdt": sdt,
        "email": email,
        "dia_chi": dia_chi,
    })
    print(">> Thông tin đã được cập nhật!")


def tim_kiem_thong_tin_kh(conn) -> None:
    """Chức năng 4: Tìm kiếm và hiển thị thông tin khách hàng theo mã."""
    print("\n--- TÌM KIẾM THÔNG TIN KHÁCH HÀNG ---")
    if not db.lay_tat_ca_khach_hang(conn):
        print(">> Danh sách khách hàng đang trống!")
        return

    while True:
        ma_kh = input("Nhập mã khách hàng cần tìm (hoặc nhập 0 để hủy): ").strip().upper()
        if ma_kh == "0":
            return
        kh = db.tim_kiem_khach_hang(conn, ma_kh)
        if kh:
            print(">> Kết quả tìm kiếm:")
            hien_thi_chi_tiet(kh)
            break
        print(">> Mã khách hàng không tồn tại. Vui lòng nhập lại!")


def main():
    """Hàm điều khiển chính của hệ thống quản lý khách hàng Saigontourist."""
    conn = db.ket_noi_csdl()

    while True:
        print("\n==============================================")
        print(" HỆ THỐNG QUẢN LÝ KHÁCH HÀNG SAIGONTOURIST")
        print("==============================================")
        print("1. Nhập thông tin khách hàng")
        print("2. Xóa thông tin khách hàng")
        print("3. Cập nhật thông tin khách hàng")
        print("4. Tìm kiếm thông tin khách hàng")
        print("0. Thoát chương trình")
        print("==============================================")

        choice = input("Nhập lựa chọn (choice): ").strip()

        if choice == "1":
            nhap_thong_tin_kh(conn)
        elif choice == "2":
            xoa_thong_tin_kh(conn)
        elif choice == "3":
            cap_nhat_thong_tin_kh(conn)
        elif choice == "4":
            tim_kiem_thong_tin_kh(conn)
        elif choice == "0":
            db.dong_ket_noi(conn)
            print(">> Đã đóng kết nối CSDL. Tạm biệt!")
            break
        else:
            print(">> Lựa chọn không hợp lệ! Vui lòng nhập từ 0 đến 4.")


if __name__ == "__main__":
    main()