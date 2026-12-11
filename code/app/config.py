"""Đường dẫn và hằng số của ứng dụng."""
import os
import sys
from pathlib import Path

# Mã nguồn + file tĩnh (khi đóng gói PyInstaller nằm trong thư mục giải nén)
APP_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "app"

MAX_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_REQUEST_BYTES = 2 * 1024 * 1024  # dữ liệu form nhân viên gửi lên
DEFAULT_PORT = 8000

BLOCKS = {"chinh_quyen": "Chính quyền", "dang": "Đảng"}
DOC_TYPES = [
    "Kế hoạch",
    "Báo cáo",
    "Tờ trình",
    "Nghị quyết",
    "Công văn",
    "Báo cáo thành tích",
    "Bản kiểm điểm",
]

# Mảng công tác được seed vào cơ sở dữ liệu.
AREAS = ["Kiểm tra giám sát", "Giáo dục chính trị", "Thi đua khen thưởng"]


def default_data_dir() -> Path:
    """Thư mục dữ liệu: biến môi trường MIALIEN_DATA, hoặc `data/` cạnh file .exe / dự án."""
    env = os.environ.get("MIALIEN_DATA")
    if env:
        return Path(env)
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "data"
    return Path(__file__).resolve().parents[2] / "data"
