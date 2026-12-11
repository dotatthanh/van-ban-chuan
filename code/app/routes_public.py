"""Trang cho nhân viên: chọn mẫu, điền form, tải file Word. Không đăng nhập, không lưu văn bản."""
import datetime as dt
import json
import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from . import config
from .fields import validate_values
from .render import render_document
from .web import docx_response, page

router = APIRouter()
log = logging.getLogger("mi-an-lien")


def _active_template(request: Request, template_id: int) -> dict:
    template = request.app.state.store.get_template(template_id)
    if template is None or template["status"] != "active":
        raise HTTPException(404, "Mẫu không còn được sử dụng. Hãy quay lại danh sách mẫu.")
    return template


@router.get("/")
def home(request: Request, khoi: str = "", mang: str = "", loai: str = ""):
    items = request.app.state.store.list_templates(only_active=True)
    if khoi in config.BLOCKS:
        items = [t for t in items if t["block"] == khoi]
    areas = sorted({a for t in items for a in t["areas"]}, key=str.casefold)
    if mang in areas:
        items = [t for t in items if mang in t["areas"]]
    else:
        mang = ""
    doc_types = sorted({t["doc_type"] for t in items}, key=str.casefold)
    if loai in doc_types:
        items = [t for t in items if t["doc_type"] == loai]
    else:
        loai = ""
    return page(
        request, "home.html", items=items, areas=areas, doc_types=doc_types, khoi=khoi, mang=mang, loai=loai
    )


@router.get("/mau/{template_id}")
def fill_form(request: Request, template_id: int):
    return page(request, "fill.html", template=_active_template(request, template_id))


@router.post("/mau/{template_id}/tao")
async def create_document(request: Request, template_id: int):
    template = _active_template(request, template_id)
    # Chỉ nhận JSON: trang web khác không thể gửi giả bằng form thường.
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        raise HTTPException(415, "Yêu cầu không hợp lệ.")
    body = bytearray()
    async for chunk in request.stream():
        body += chunk
        if len(body) > config.MAX_REQUEST_BYTES:
            raise HTTPException(413, "Nội dung quá dài.")
    try:
        values = json.loads(body)
    except (ValueError, RecursionError):
        raise HTTPException(400, "Dữ liệu gửi lên không hợp lệ.")

    data, errors = validate_values(template["fields"], values)
    if errors:
        return JSONResponse({"errors": errors}, status_code=422)
    store = request.app.state.store
    try:
        content = await run_in_threadpool(
            lambda: render_document(store.read_file(template), template["fields"], data)
        )
    except Exception as exc:
        # Không ghi nội dung nhân viên điền vào log.
        log.error("Lỗi ghép mẫu %s: %s", template_id, type(exc).__name__)
        raise HTTPException(500, "Không tạo được văn bản. Hãy báo quản trị viên kiểm tra mẫu.")
    return docx_response(content, f"{template['name']} - {dt.date.today():%d-%m-%Y}")
