"""Chạy máy chủ "Văn bản chuẩn".

    python code/run.py                      chạy máy chủ (cổng 8000)
    python code/run.py --port 80            đổi cổng
    python code/run.py --seed-admin         tạo / đặt lại tài khoản admin, mật khẩu admin
    python code/run.py --reset-password     tự đặt mật khẩu quản trị khác
    python code/run.py --seed-areas         thêm lại các mảng công tác mặc định còn thiếu
    python code/run.py --backup D:\\SaoLuu  sao lưu mẫu + cơ sở dữ liệu
"""
import argparse
import getpass
import sys
from pathlib import Path

import uvicorn

from app import auth, config
from app.db import Store
from app.main import create_app


def reset_password(store: Store):
    admin = store.get_admin()
    current = admin["username"] if admin else "admin"
    username = input(f"Tên đăng nhập [{current}]: ").strip() or current
    password = getpass.getpass("Mật khẩu mới: ")
    error = auth.password_problem(password, getpass.getpass("Nhập lại mật khẩu: "))
    if error:
        sys.exit(error)
    store.set_admin(username, auth.hash_password(password))
    print("Đã đặt lại mật khẩu.")


def main():
    for stream in (sys.stdout, sys.stderr):
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")  # console Windows

    parser = argparse.ArgumentParser(description="Máy chủ Văn bản chuẩn")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=config.DEFAULT_PORT)
    parser.add_argument("--data", type=Path, default=None, help="thư mục dữ liệu")
    parser.add_argument("--seed-admin", action="store_true")
    parser.add_argument("--reset-password", action="store_true")
    parser.add_argument("--seed-areas", action="store_true")
    parser.add_argument("--backup", type=Path, metavar="THU_MUC")
    args = parser.parse_args()
    data_dir = args.data or config.default_data_dir()

    if args.seed_admin:
        auth.seed_admin(Store(data_dir))
        print(f"Tài khoản quản trị: {auth.DEFAULT_USERNAME} / {auth.DEFAULT_PASSWORD}")
    elif args.seed_areas:
        store = Store(data_dir)
        store.seed_areas(config.AREAS)
        print(f"Mảng công tác: {', '.join(store.list_areas())}")
    elif args.reset_password:
        reset_password(Store(data_dir))
    elif args.backup:
        print(f"Đã sao lưu: {Store(data_dir).backup(args.backup)}")
    else:
        print(f"Dữ liệu: {data_dir}")
        print(f"Mở trên máy chủ: http://localhost:{args.port}  (quản trị: /admin)")
        uvicorn.run(create_app(data_dir), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
