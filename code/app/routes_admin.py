"""Trang quản trị: đăng nhập, quản lý mẫu, cấu hình trường."""
from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse

from . import auth, config
from .fields import build_config, library_entries, update_config
from .placeholders import TemplateError, scan_template
from .web import docx_response, page

router = APIRouter(prefix="/admin")
protected = [Depends(auth.require_admin)]
protected_post = [Depends(auth.require_admin), Depends(auth.check_csrf)]


def _redirect(url: str, request: Request | None = None, flash: str | None = None):
    if request is not None and flash:
        request.session["flash"] = flash
    return RedirectResponse(url, status_code=303)


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else ""


def _template_or_404(request: Request, template_id: int) -> dict:
    template = request.app.state.store.get_template(template_id)
    if template is None:
        raise HTTPException(404, "Không tìm thấy mẫu.")
    return template


# --- Đăng nhập ---
@router.get("/dang-nhap")
def login_form(request: Request):
    if auth.is_admin(request):
        return _redirect("/admin")
    return page(request, "login.html")


@router.post("/dang-nhap")
def login(request: Request, username: str = Form(""), password: str = Form("")):
    limiter, ip = request.app.state.limiter, _client_ip(request)
    if limiter.locked(ip):
        return page(request, "login.html", 429, error="Nhập sai quá nhiều lần. Hãy thử lại sau 5 phút.")
    admin = request.app.state.store.get_admin()
    if admin and username.strip() == admin["username"] and auth.verify_password(password, admin["password_hash"]):
        limiter.reset(ip)
        auth.log_in(request, admin["password_hash"])
        return _redirect("/admin")
    limiter.fail(ip)
    return page(request, "login.html", 401, error="Sai tên đăng nhập hoặc mật khẩu.")


@router.post("/dang-xuat", dependencies=protected_post)
def logout(request: Request):
    request.session.clear()
    return _redirect("/")


@router.get("/mat-khau", dependencies=protected)
def password_form(request: Request):
    return page(request, "password.html")


@router.post("/mat-khau", dependencies=protected_post)
def change_password(
    request: Request, current: str = Form(""), password: str = Form(""), confirm: str = Form("")
):
    store = request.app.state.store
    admin = store.get_admin()
    if not auth.verify_password(current, admin["password_hash"]):
        return page(request, "password.html", 400, error="Mật khẩu hiện tại không đúng.")
    error = auth.password_problem(password, confirm)
    if error:
        return page(request, "password.html", 400, error=error)
    password_hash = auth.hash_password(password)
    store.set_admin(admin["username"], password_hash)
    auth.log_in(request, password_hash)
    return _redirect("/admin", request, "Đã đổi mật khẩu.")


# --- Danh sách + tải mẫu ---
@router.get("", dependencies=protected)
def dashboard(request: Request):
    return page(request, "admin.html", items=request.app.state.store.list_templates())


def _area_options(request: Request, current=()) -> list[str]:
    """Các mảng đã seed, kèm mảng mà mẫu đang mang nhưng không còn trong danh sách."""
    return list(dict.fromkeys([*request.app.state.store.list_areas(), *current]))


def _form_options(request: Request, values: dict) -> dict:
    """Danh sách gợi ý cho phần thông tin phân loại của mẫu."""
    used = [t["doc_type"] for t in request.app.state.store.list_templates()]
    return {
        "doc_types": list(dict.fromkeys(config.DOC_TYPES + used)),
        "area_options": _area_options(request, values.get("areas", [])),
    }


def _upload_page(request: Request, status_code=200, **context):
    options = _form_options(request, context["values"])
    return page(request, "upload.html", status_code, **options, **context)


@router.get("/mau/moi", dependencies=protected)
def upload_form(request: Request):
    return _upload_page(request, values={})


def _read_upload(upload: UploadFile | None):
    """Trả về (nội dung, kết quả quét, lỗi)."""
    if upload is None or not upload.filename:
        return None, None, ["Chưa chọn file mẫu."]
    if not upload.filename.lower().endswith(".docx"):
        return None, None, ["Chỉ nhận file Word .docx (file .doc cũ cần lưu lại thành .docx)."]
    content = upload.file.read(config.MAX_UPLOAD_BYTES + 1)
    if len(content) > config.MAX_UPLOAD_BYTES:
        return None, None, ["File mẫu quá lớn (tối đa 10 MB)."]
    try:
        scan = scan_template(content)
    except TemplateError as exc:
        return None, None, [str(exc)]
    return content, scan, scan.errors


def _meta(name: str, block: str, doc_type: str, note: str):
    values = {
        "name": name.strip()[:200],
        "block": block,
        "doc_type": doc_type.strip()[:100],
        "note": note.strip()[:500],
    }
    errors = []
    if not values["name"]:
        errors.append("Chưa nhập tên mẫu.")
    if block not in config.BLOCKS:
        errors.append("Chưa chọn khối.")
    if not values["doc_type"]:
        errors.append("Chưa nhập loại văn bản.")
    return values, errors


def _scan_flash(scan) -> str:
    return " ".join(["Đã đọc mẫu. Hãy kiểm tra các trường rồi đưa vào sử dụng.", *scan.warnings])


@router.post("/mau/moi", dependencies=protected_post)
def upload(
    request: Request,
    name: str = Form(""),
    block: str = Form(""),
    doc_type: str = Form(""),
    note: str = Form(""),
    areas: list[str] = Form([]),
    file: UploadFile | None = File(None),
):
    values, errors = _meta(name, block, doc_type, note)
    values["areas"] = [a for a in _area_options(request) if a in areas]
    content, scan, file_errors = _read_upload(file)
    errors += file_errors
    if errors:
        return _upload_page(request, 400, values=values, errors=errors)
    store = request.app.state.store
    fields = build_config(scan.fields, store.field_library())
    template_id = store.add_template(**values, content=content, fields=fields)
    return _redirect(f"/admin/mau/{template_id}", request, _scan_flash(scan))


# --- Sửa mẫu ---
def _edit_page(request: Request, template: dict, status_code=200, **context):
    options = _form_options(request, template)
    return page(request, "edit.html", status_code, template=template, **options, **context)


@router.get("/mau/{template_id}", dependencies=protected)
def edit_form(request: Request, template_id: int):
    return _edit_page(request, _template_or_404(request, template_id))


@router.post("/mau/{template_id}", dependencies=protected_post)
async def save_template(request: Request, template_id: int):
    store = request.app.state.store
    template = _template_or_404(request, template_id)
    form = await request.form()
    values, errors = _meta(*(str(form.get(k, "")) for k in ("name", "block", "doc_type", "note")))
    selected = form.getlist("areas")
    values["areas"] = [a for a in _area_options(request, template["areas"]) if a in selected]
    fields, field_errors = update_config(template["fields"], form)
    errors += field_errors
    if errors:
        template.update(values, fields=fields)
        return _edit_page(request, template, 400, errors=errors)
    status = "active" if form.get("status") == "active" else "hidden"
    store.update_template(template_id, **values, fields=fields, status=status, configured=1)
    store.save_to_library(library_entries(fields))
    shown = "nhân viên đã thấy mẫu này" if status == "active" else "mẫu đang ẩn với nhân viên"
    return _redirect("/admin", request, f"Đã lưu “{values['name']}” — {shown}.")


@router.post("/mau/{template_id}/thay-file", dependencies=protected_post)
def replace_file(request: Request, template_id: int, file: UploadFile | None = File(None)):
    store = request.app.state.store
    template = _template_or_404(request, template_id)
    content, scan, errors = _read_upload(file)
    if errors:
        return _edit_page(request, template, 400, errors=errors)
    fields = build_config(scan.fields, store.field_library(), template["fields"])
    store.replace_file(template, content, fields)
    return _redirect(f"/admin/mau/{template_id}", request, _scan_flash(scan))


@router.post("/mau/{template_id}/an-hien", dependencies=protected_post)
def toggle(request: Request, template_id: int):
    template = _template_or_404(request, template_id)
    if template["status"] == "active":
        status = "hidden"
    elif template["configured"]:
        status = "active"
    else:
        return _redirect(f"/admin/mau/{template_id}", request, "Hãy kiểm tra các trường rồi lưu trước.")
    request.app.state.store.update_template(template_id, status=status)
    verb = "hiện" if status == "active" else "ẩn"
    return _redirect("/admin", request, f"Đã {verb} “{template['name']}”.")


@router.post("/mau/{template_id}/xoa", dependencies=protected_post)
def delete(request: Request, template_id: int):
    template = _template_or_404(request, template_id)
    request.app.state.store.delete_template(template)
    return _redirect("/admin", request, f"Đã xoá “{template['name']}”.")


@router.get("/mau/{template_id}/tai-ve", dependencies=protected)
def download_original(request: Request, template_id: int):
    template = _template_or_404(request, template_id)
    return docx_response(request.app.state.store.read_file(template), template["name"])
