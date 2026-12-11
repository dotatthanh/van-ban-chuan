"""Đăng nhập quản trị viên: bcrypt + session cookie + chống CSRF."""
import secrets
import time

import bcrypt
from fastapi import HTTPException, Request

# Tài khoản được tạo sẵn; nên đổi mật khẩu sau khi cài đặt.
DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin"
MIN_PASSWORD = 8
MAX_FAILURES = 5
LOCK_SECONDS = 300


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("ascii"))
    except ValueError:
        return False


def seed_admin(store):
    """Tạo (hoặc đặt lại) tài khoản quản trị mặc định."""
    store.set_admin(DEFAULT_USERNAME, hash_password(DEFAULT_PASSWORD))


def password_problem(password: str, confirm: str) -> str | None:
    if len(password) < MIN_PASSWORD:
        return f"Mật khẩu cần ít nhất {MIN_PASSWORD} ký tự."
    if len(password.encode("utf-8")) > 72:
        return "Mật khẩu quá dài."
    if password != confirm:
        return "Hai lần nhập mật khẩu không khớp."
    return None


class LoginLimiter:
    """Tạm khoá một địa chỉ IP khi nhập sai nhiều lần."""

    def __init__(self):
        self.failures: dict[str, list[float]] = {}

    def locked(self, ip: str) -> bool:
        recent = [t for t in self.failures.get(ip, []) if time.monotonic() - t < LOCK_SECONDS]
        self.failures[ip] = recent
        return len(recent) >= MAX_FAILURES

    def fail(self, ip: str):
        self.failures.setdefault(ip, []).append(time.monotonic())

    def reset(self, ip: str):
        self.failures.pop(ip, None)


def log_in(request: Request, password_hash: str):
    request.session.clear()
    # Đổi mật khẩu thì các phiên cũ hết hiệu lực.
    request.session["auth"] = password_hash[-16:]


def is_admin(request: Request) -> bool:
    admin = request.app.state.store.get_admin()
    return admin is not None and request.session.get("auth") == admin["password_hash"][-16:]


def require_admin(request: Request):
    if not is_admin(request):
        raise HTTPException(status_code=303, headers={"Location": "/admin/dang-nhap"})


def csrf_token(request: Request) -> str:
    if "csrf" not in request.session:
        request.session["csrf"] = secrets.token_hex(16)
    return request.session["csrf"]


async def check_csrf(request: Request):
    form = await request.form()
    expected = request.session.get("csrf", "")
    if not expected or not secrets.compare_digest(str(form.get("csrf", "")).encode(), expected.encode()):
        raise HTTPException(status_code=403, detail="Phiên làm việc đã hết hạn. Hãy tải lại trang.")
