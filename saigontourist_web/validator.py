import re
from datetime import datetime, date


def kiem_tra_ma_kh(ma_kh: str) -> bool:
    """
    Kiểm tra tính hợp lệ của mã khách hàng.
    Ràng buộc: Gồm cả chữ cái và chữ số, độ dài <= 6 ký tự, không chứa ký tự đặc biệt.
    """
    ma_kh = ma_kh.strip()
    if not (1 <= len(ma_kh) <= 6) or not ma_kh.isalnum():
        return False
    co_chu = any(c.isalpha() for c in ma_kh)
    co_so = any(c.isdigit() for c in ma_kh)
    return co_chu and co_so


def kiem_tra_ho_ten(ho_ten: str) -> bool:
    """
    Kiểm tra tính hợp lệ của họ tên.
    Ràng buộc: Không rỗng, chỉ gồm chữ cái (hỗ trợ tiếng Việt) và khoảng trắng.
    """
    ho_ten = ho_ten.strip()
    if not ho_ten:
        return False
    return all(c.isalpha() or c.isspace() for c in ho_ten)


def kiem_tra_ngay_sinh(ngay_sinh: str) -> bool:
    """
    Kiểm tra tính hợp lệ của ngày sinh.
    Ràng buộc: Đúng định dạng dd/mm/yyyy, là ngày hợp lệ và không ở tương lai.
    """
    ngay_sinh = ngay_sinh.strip()
    try:
        ngay_hop_le = datetime.strptime(ngay_sinh, "%d/%m/%Y").date()
        return ngay_hop_le <= date.today()
    except ValueError:
        return False


def kiem_tra_gioi_tinh(gioi_tinh: str) -> bool:
    """
    Kiểm tra giới tính.
    Ràng buộc: Chỉ nhận giá trị 'Nam' hoặc 'Nữ'.
    """
    return gioi_tinh.strip().capitalize() in ("Nam", "Nữ")


def kiem_tra_sdt(sdt: str) -> bool:
    """
    Kiểm tra số điện thoại.
    Ràng buộc: Gồm đúng 10 chữ số và bắt đầu bằng số 0.
    """
    sdt = sdt.strip()
    return len(sdt) == 10 and sdt.isdigit() and sdt.startswith("0")


def kiem_tra_email(email: str) -> bool:
    """
    Kiểm tra địa chỉ email bằng biểu thức chính quy.
    Ràng buộc: Đúng định dạng ten@mien.xx.
    """
    email = email.strip()
    pattern = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"
    return re.match(pattern, email) is not None


def kiem_tra_dia_chi(dia_chi: str) -> bool:
    """
    Kiểm tra địa chỉ.
    Ràng buộc: Không được để trống.
    """
    return len(dia_chi.strip()) > 0


def kiem_tra_khach_hang_form(data: dict, kiem_tra_ma: bool = True) -> dict:
    """
    Kiểm tra toàn bộ dữ liệu biểu mẫu khách hàng và trả về dict lỗi theo từng trường.
    Trả về dict rỗng nếu mọi trường đều hợp lệ.
    """
    errors = {}
    if kiem_tra_ma and not kiem_tra_ma_kh(str(data.get("ma_kh", ""))):
        errors["ma_kh"] = "Mã khách hàng phải gồm chữ và số, dài 1-6 ký tự (VD: KH006)."
    if not kiem_tra_ho_ten(str(data.get("ho_ten", ""))):
        errors["ho_ten"] = "Họ tên không hợp lệ (không rỗng, chỉ chứa chữ cái và khoảng trắng)."
    if not kiem_tra_ngay_sinh(str(data.get("ngay_sinh", ""))):
        errors["ngay_sinh"] = "Ngày sinh phải đúng định dạng dd/mm/yyyy và không ở tương lai."
    if not kiem_tra_gioi_tinh(str(data.get("gioi_tinh", ""))):
        errors["gioi_tinh"] = "Giới tính chỉ nhận giá trị Nam hoặc Nữ."
    if not kiem_tra_sdt(str(data.get("sdt", ""))):
        errors["sdt"] = "Số điện thoại phải gồm đúng 10 chữ số và bắt đầu bằng số 0."
    if not kiem_tra_email(str(data.get("email", ""))):
        errors["email"] = "Email không đúng định dạng (VD: ten@mien.com)."
    if not kiem_tra_dia_chi(str(data.get("dia_chi", ""))):
        errors["dia_chi"] = "Địa chỉ không được để trống."
    return errors