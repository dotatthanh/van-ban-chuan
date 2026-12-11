# Văn bản chuẩn

Điền form trên trình duyệt → nhận file Word đúng thể thức của mẫu. Chạy trong mạng LAN, không cần Internet.
Yêu cầu và bối cảnh: [CLAUDE.md](CLAUDE.md).

## Chạy thử khi phát triển

    python3.12 -m venv .venv
    .venv/bin/pip install -r code/requirements-dev.txt
    .venv/bin/python code/scripts/make_sample_templates.py
    .venv/bin/python code/run.py

Mở http://localhost:8000/admin, đăng nhập bằng tài khoản mặc định, rồi tải mẫu lên.

## Tài khoản quản trị

| Tên đăng nhập | Mật khẩu |
|---|---|
| `admin` | `admin` |

Tài khoản được **tự tạo** khi chạy lần đầu (chưa có tài khoản nào). Lệnh seed, dùng khi muốn
đưa tài khoản về mặc định (ví dụ quên mật khẩu) — **ghi đè** mật khẩu hiện tại:

    .venv/bin/python code/run.py --seed-admin

Trên máy chủ Windows đã đóng gói: `mi-an-lien.exe --seed-admin`.

Mật khẩu mặc định ai trong mạng cũng đoán được: hãy vào **Đổi mật khẩu** ngay sau khi cài đặt.

## Mảng công tác

| Mảng |
|---|
| Kiểm tra giám sát |
| Giáo dục chính trị |
| Thi đua khen thưởng |

Ba mảng trên được **tự seed** khi chạy lần đầu. Lệnh seed, dùng khi cần thêm lại mảng còn thiếu
(không xoá, không đổi dữ liệu đang có):

    .venv/bin/python code/run.py --seed-areas

Trên máy chủ Windows đã đóng gói: `mi-an-lien.exe --seed-areas`.
Giao diện không có chỗ thêm mảng; danh sách mặc định nằm ở `AREAS` trong `code/app/config.py`.

Chạy test: `.venv/bin/pytest code`

## Cấu trúc
| Thư mục | Nội dung |
|---|---|
| `code/` | Mã nguồn, test, script, file đóng gói |
| `data/` | Dữ liệu thật: cơ sở dữ liệu và file mẫu đã tải lên |
| `docs/` | Tài liệu hướng dẫn |
| `mau-that/`, `mau-vi-du/` | File Word mẫu |

| File | Nội dung |
|---|---|
| `code/app/placeholders.py` | Đọc, kiểm tra, ghép lại ký hiệu `{{...}}` |
| `code/app/fields.py` | Đoán kiểu, thư viện trường, kiểm tra dữ liệu |
| `code/app/render.py`, `code/app/richtext.py` | Ghép dữ liệu vào Word |
| `code/app/routes_admin.py`, `code/app/routes_public.py` | Trang quản trị / trang cán bộ |
| `code/app/db.py` | SQLite, file mẫu, sao lưu |
| `code/windows/` | Đóng gói, cài dịch vụ, sao lưu |

## Tài liệu
- [Cài đặt máy chủ](docs/cai-dat.md)
- [Hướng dẫn quản trị viên](docs/huong-dan-quan-tri.md)
- [Hướng dẫn cán bộ](docs/huong-dan-can-bo.md)
