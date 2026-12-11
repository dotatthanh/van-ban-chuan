"""Tiện ích chung cho các trang."""
from urllib.parse import quote

from fastapi import Request, Response
from fastapi.templating import Jinja2Templates

from . import __version__, auth, config
from .fields import AUTO_NUMBER_COLUMN, COLUMN_TYPES, TYPE_LABELS

templates = Jinja2Templates(directory=str(config.APP_DIR / "templates"))
templates.env.globals.update(
    BLOCKS=config.BLOCKS,
    TYPE_LABELS=TYPE_LABELS,
    COLUMN_TYPES=COLUMN_TYPES,
    AUTO_NUMBER_COLUMN=AUTO_NUMBER_COLUMN,
    VERSION=__version__,
)

DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def page(request: Request, name: str, status_code: int = 200, **context):
    context.setdefault("is_admin", auth.is_admin(request))
    if context["is_admin"]:
        context.setdefault("csrf", auth.csrf_token(request))
        context.setdefault("flash", request.session.pop("flash", None))
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def docx_response(content: bytes, filename: str) -> Response:
    filename = "".join(c for c in filename if c not in '\\/:*?"<>|\r\n\t').strip()[:120] or "van-ban"
    return Response(
        content,
        media_type=DOCX_MIME,
        headers={
            "Content-Disposition": f"attachment; filename=\"van-ban.docx\"; filename*=UTF-8''{quote(filename + '.docx')}",
            "Cache-Control": "no-store",
        },
    )
