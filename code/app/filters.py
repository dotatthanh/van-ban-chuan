"""Bộ lọc tiếng Việt dùng trong mẫu: {{ten|in_hoa}}, {{ngay_ban_hanh|ngay_chu}}..."""
import datetime as dt


class VNDate(str):
    """Giá trị ngày: mặc định in ra dd/mm/yyyy, bộ lọc `ngay_chu` in dạng chữ."""

    date: dt.date

    def __new__(cls, date: dt.date):
        obj = super().__new__(cls, short_date(date))
        obj.date = date
        return obj


def short_date(date: dt.date) -> str:
    return f"{date.day:02d}/{date.month:02d}/{date.year}"


def long_date(date: dt.date) -> str:
    # Thể thức: ngày nhỏ hơn 10 và tháng 1, 2 thêm số 0 phía trước.
    month = f"{date.month:02d}" if date.month < 3 else str(date.month)
    return f"ngày {date.day:02d} tháng {month} năm {date.year}"


def ngay_chu(value):
    return long_date(value.date) if isinstance(value, VNDate) else value


def ngay_so(value):
    return value


def in_hoa(value):
    return str(value).upper()


def in_thuong(value):
    return str(value).lower()


def hoa_dau(value):
    """Viết hoa chữ cái đầu, giữ nguyên phần còn lại."""
    text = str(value)
    return text[:1].upper() + text[1:]


FILTERS = {
    "in_hoa": in_hoa,
    "upper": in_hoa,
    "in_thuong": in_thuong,
    "lower": in_thuong,
    "hoa_dau": hoa_dau,
    "ngay_chu": ngay_chu,
    "ngay_so": ngay_so,
}
