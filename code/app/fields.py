"""Cấu hình trường: đoán kiểu, áp thư viện dùng chung, kiểm tra dữ liệu nhân viên điền."""
import datetime as dt
import re
import unicodedata

from .filters import VNDate
from .placeholders import FieldInfo
from .richtext import parse_delta

TYPE_LABELS = {
    "text": "Văn bản ngắn",
    "number": "Số",
    "date": "Ngày tháng",
    "select": "Danh sách chọn",
    "richtext": "Đoạn văn dài",
    "table": "Bảng",
}
COLUMN_TYPES = ["text", "number", "date", "select"]
AUTO_NUMBER_COLUMN = "stt"
MAX_ROWS = 200
MAX_TEXT = 2000

COMMON_LABELS = {
    "so": "Số",
    "so_ky_hieu": "Số, ký hiệu",
    "ky_hieu": "Ký hiệu",
    "dia_danh": "Địa danh",
    "ngay_ban_hanh": "Ngày ban hành",
    "ten_loai": "Tên loại văn bản",
    "trich_yeu": "Trích yếu",
    "kinh_gui": "Kính gửi",
    "can_cu": "Căn cứ",
    "noi_dung": "Nội dung",
    "noi_nhan": "Nơi nhận",
    "ho_ten": "Họ và tên",
    "chuc_vu": "Chức vụ",
    "ten_cuc": "Tên Cục (phần sau chữ “Cục”)",
    "ten_ke_hoach": "Tên kế hoạch được phê duyệt",
    "phong_ban": "Phòng (ban) lập kế hoạch",
    "ve_viec": "Về việc",
    "dieu_1": "Nội dung Điều 1",
    "dieu_2": "Nội dung Điều 2",
    "so_dieu_cuoi": "Số thứ tự điều cuối (vd. 3)",
    "dieu_cuoi": "Nội dung điều cuối",
    "dong_chi": "Đồng chí (họ tên, chức vụ)",
    "dieu_nhan": "Nơi nhận: như điều mấy",
    "noi_nhan_1": "Nơi nhận thêm",
    "noi_nhan_2": "Nơi nhận thêm (2)",
    "ten_quy_che": "Quy chế (quy định) về việc gì",
    "khoan_1": "Khoản 1 (sau chữ “Thành lập”)",
    "ten_chuong_2": "Tên Chương II",
    "noi_dung_cuoi": "Nội dung cuối văn bản",
    "doi_tuong": "Mục a) Đối với",
    "noi_dung_muc_dich": "Nội dung mục đích",
    "noi_dung_thanh_phan": "III. Thành phần",
    "ten_muc_4": "Tên mục IV",
    "noi_dung_muc_4": "Nội dung mục IV",
    "phong_nhan": "Phòng nhận",
    "noi_gui_2": "Kính gửi nơi thứ hai",
    "noi_gui_3": "Kính gửi nơi thứ ba",
    "van_ban_truoc": "Văn bản liên quan: phần đầu dòng",
    "van_ban_sau": "Văn bản liên quan đến bàn giao",
    "gio": "Giờ tiến hành",
    "phut": "Phút",
    "ngay_tien_hanh": "Ngày tiến hành",
    "dia_diem": "Địa điểm",
    "ben_1": "Bên thứ nhất",
    "ben_2": "Bên thứ hai",
    "ho_ten_1": "Người thứ nhất: họ và tên",
    "cap_bac_1": "Người thứ nhất: cấp bậc",
    "chuc_vu_1": "Người thứ nhất: chức vụ",
    "don_vi_1": "Người thứ nhất: đơn vị",
    "ho_ten_2": "Người thứ hai: họ và tên",
    "cap_bac_2": "Người thứ hai: cấp bậc",
    "chuc_vu_2": "Người thứ hai: chức vụ",
    "don_vi_2": "Người thứ hai: đơn vị",
    "so_ban": "Số bản",
    "dai_dien_doan": "Người đại diện đoàn kiểm tra",
    "dai_dien_nha_may": "Người đại diện Nhà máy",
    "dai_dien_1": "Người đại diện bên thứ nhất",
    "dai_dien_2": "Người đại diện bên thứ hai",
    "so_ke_hoach": "Số kế hoạch",
    "ky_hieu_ke_hoach": "Ký hiệu kế hoạch",
    "ngay_ke_hoach": "Ngày của kế hoạch",
    "cong_tac": "Báo cáo công tác gì",
    "ten_noi_dung": "Tên mục 1 (sau chữ “1. Nội dung”)",
    "can_cu_1": "Căn cứ thứ nhất",
    "can_cu_2": "Căn cứ thứ hai",
    "de_nghi_cua": "Theo đề nghị của",
    "cap_bac_ho_ten": "Cấp bậc, họ tên người ký",
    "don_vi": "Đơn vị",
    "co_quan": "Cơ quan",
    "nguoi_ky": "Người ký",
    "quyen_han": "Quyền hạn người ký",
    "stt": "STT",
    "nam": "Năm",
}

NUMBER_RE = re.compile(r"^-?(\d+|\d{1,3}(\.\d{3})+)(,\d+)?$")
# Bỏ ký tự điều khiển, ký tự không hợp lệ trong XML và vùng dùng riêng (làm dấu nội bộ).
BAD_CHARS_RE = re.compile("[\x00-\x08\x0b-\x1f\x7f\ud800-\udfff-￾￿]")


def clean_text(value: str) -> str:
    return BAD_CHARS_RE.sub("", unicodedata.normalize("NFC", value))


def default_label(name: str) -> str:
    if name in COMMON_LABELS:
        return COMMON_LABELS[name]
    base = name.removeprefix("bang_").replace("_", " ").strip() or name
    return base[:1].upper() + base[1:]


def guess_type(name: str, allows_richtext: bool = False) -> str:
    if name == "ngay" or name.startswith("ngay_"):
        return "date"
    if name.startswith("so_luong"):
        return "number"
    if (name.startswith("noi_dung") or name == "noi_nhan") and allows_richtext:
        return "richtext"
    return "text"


def type_allowed(info: FieldInfo, field_type: str) -> bool:
    if info.is_table:
        return field_type == "table"
    if field_type == "richtext":
        return info.allows_richtext
    return field_type in ("text", "number", "date", "select")


def _base_config(name: str, field_type: str) -> dict:
    return {"name": name, "label": default_label(name), "type": field_type, "required": True, "options": []}


def _inherit(config: dict, source: dict):
    for key in ("label", "type", "required", "options"):
        if key in source:
            config[key] = source[key]


def build_config(scanned: list[FieldInfo], library: dict, previous: list[dict] | None = None) -> list[dict]:
    """Thứ tự ưu tiên: cấu hình cũ của mẫu -> thư viện dùng chung -> đoán theo tên."""
    old = {f["name"]: f for f in previous or []}
    result = []
    for info in scanned:
        source = old.get(info.name) or library.get(info.name)
        if info.is_table:
            config = _base_config(info.name, "table")
            columns = {c["name"]: c for c in (source or {}).get("columns", [])}
            config["columns"] = []
            for column in info.columns:
                col = _base_config(column, guess_type(column))
                if column in columns:
                    _inherit(col, columns[column])
                config["columns"].append(col)
            if source and source.get("type") == "table":
                config["label"], config["required"] = source["label"], source["required"]
        else:
            config = _base_config(info.name, guess_type(info.name, info.allows_richtext))
            if source and type_allowed(info, source.get("type", "")):
                _inherit(config, source)
        config["standalone"] = info.standalone
        config["filtered"] = info.filtered
        result.append(config)
    return result


def parse_options(raw: str) -> list[str]:
    return list(dict.fromkeys(clean_text(line).strip() for line in raw.splitlines() if line.strip()))


def update_config(config: list[dict], form) -> tuple[list[dict], list[str]]:
    """Đọc form cấu hình của quản trị viên."""
    errors = []

    def apply(item: dict, key: str, allowed: list[str]):
        item["label"] = clean_text(form.get(f"label__{key}", "")).strip()[:200] or default_label(item["name"])
        field_type = form.get(f"type__{key}", item["type"])
        if field_type in allowed:
            item["type"] = field_type
        else:
            errors.append(f"“{item['label']}”: kiểu trường không dùng được ở vị trí này.")
        item["required"] = f"required__{key}" in form
        item["options"] = parse_options(form.get(f"options__{key}", ""))
        if item["type"] == "select" and not item["options"]:
            errors.append(f"“{item['label']}”: danh sách chọn cần ít nhất một lựa chọn.")

    for item in config:
        info = FieldInfo(
            item["name"],
            is_table=item["type"] == "table",
            standalone=item.get("standalone", False),
            filtered=item.get("filtered", False),
        )
        allowed = [t for t in TYPE_LABELS if type_allowed(info, t)]
        apply(item, item["name"], allowed)
        for column in item.get("columns", []):
            if column["name"] != AUTO_NUMBER_COLUMN:
                apply(column, f"{item['name']}.{column['name']}", COLUMN_TYPES)
    return config, errors


def library_entries(config: list[dict]) -> dict:
    keys = ("label", "type", "required", "options", "columns")
    return {item["name"]: {k: item[k] for k in keys if k in item} for item in config}


def _convert_scalar(item: dict, raw, label: str, errors: dict, key: str):
    value = clean_text(raw if isinstance(raw, str) else "")
    value = re.sub(r"\s*[\n\t]+\s*", " ", value).strip()
    if not value:
        if item["required"]:
            errors[key] = f"Chưa điền “{label}”."
        return ""
    if len(value) > MAX_TEXT:
        errors[key] = f"“{label}” quá dài (tối đa {MAX_TEXT} ký tự)."
    elif item["type"] == "number" and not NUMBER_RE.match(value):
        errors[key] = f"“{label}” phải là số, ví dụ 25 hoặc 1.250.000 hoặc 7,5."
    elif item["type"] == "select" and value not in item["options"]:
        errors[key] = f"“{label}”: hãy chọn một mục trong danh sách."
    elif item["type"] == "date":
        try:
            date = dt.date.fromisoformat(value)
            if not 1900 <= date.year <= 2200:
                raise ValueError
            return VNDate(date)
        except ValueError:
            errors[key] = f"“{label}” không phải ngày hợp lệ."
    return value


def validate_values(config: list[dict], values: dict) -> tuple[dict, dict]:
    """Trả về (dữ liệu đã chuẩn hoá, lỗi theo từng ô)."""
    data: dict = {}
    errors: dict = {}
    if not isinstance(values, dict):
        values = {}
    for item in config:
        name, label, raw = item["name"], item["label"], values.get(item["name"])
        if item["type"] == "richtext":
            lines = parse_delta(raw, clean_text)
            if item["required"] and not lines:
                errors[name] = f"Chưa điền “{label}”."
            data[name] = lines
        elif item["type"] == "table":
            data[name] = _validate_table(item, raw, errors)
        else:
            data[name] = _convert_scalar(item, raw, label, errors, name)
    return data, errors


def _validate_table(item: dict, raw, errors: dict) -> list[dict]:
    name, label = item["name"], item["label"]
    inputs = [c for c in item["columns"] if c["name"] != AUTO_NUMBER_COLUMN]
    rows = raw if isinstance(raw, list) else []
    if len(rows) > MAX_ROWS:
        errors[name] = f"“{label}” tối đa {MAX_ROWS} dòng."
        return []
    result = []
    for index, row in enumerate(rows):
        row = row if isinstance(row, dict) else {}
        # Dòng để trống hoàn toàn thì bỏ qua.
        if inputs and not any(str(row.get(c["name"]) or "").strip() for c in inputs):
            continue
        out = {AUTO_NUMBER_COLUMN: str(len(result) + 1)}
        for column in inputs:
            cell_label = f"{column['label']} (dòng {index + 1})"
            out[column["name"]] = _convert_scalar(
                column, row.get(column["name"]), cell_label, errors, f"{name}.{index}.{column['name']}"
            )
        result.append(out)
    if item["required"] and not result:
        errors[name] = f"“{label}” cần ít nhất một dòng."
    return result
