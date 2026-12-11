"""Ghép dữ liệu vào mẫu .docx (tất cả trong bộ nhớ, không ghi văn bản ra đĩa)."""
import copy
import io

from docxtpl import DocxTemplate
from jinja2.sandbox import SandboxedEnvironment

from . import richtext
from .filters import FILTERS
from .placeholders import (
    PLACEHOLDER_RE,
    W_T,
    enclosing_row,
    iter_paragraphs,
    normalize_paragraph,
    open_document,
    paragraph_text,
    parse_placeholder,
    set_text,
    story_roots,
)


def _marker(index: int) -> str:
    return f"{index}"


def _save(document) -> bytes:
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def render_document(template: bytes, config: list[dict], data: dict) -> bytes:
    types = {item["name"]: item["type"] for item in config}
    context: dict = {}
    rich_values: list = []

    document = open_document(template)
    for root in story_roots(document):
        for p in iter_paragraphs(root):
            normalize_paragraph(p)

    def bind(value, filters=()) -> str:
        """Thay một ký hiệu bằng khoá nội bộ k0, k1... để tên trường không đụng từ khoá Jinja."""
        key = f"k{len(context)}"
        context[key] = value
        return "{{" + key + "".join(f"|{f}" for f in filters) + "}}"

    def rewrite(element, row_values=None, table=None):
        for node in element.iter(W_T):
            if not node.text or "{{" not in node.text:
                continue

            def substitute(match):
                ph = parse_placeholder(match.group(0))
                if ph is None:
                    return match.group(0)
                if row_values is not None:  # lượt 2: chỉ thay ký hiệu cột của bảng này
                    if ph.column is None or ph.name != table:
                        return match.group(0)
                    return bind(row_values.get(ph.column, ""), ph.filters)
                if ph.column is not None:  # lượt 1: chừa ký hiệu cột lại
                    return match.group(0)
                value = data.get(ph.name, "")
                if types.get(ph.name) == "richtext":
                    rich_values.append(value)
                    return bind(_marker(len(rich_values) - 1))
                return bind(value, ph.filters)

            set_text(node, PLACEHOLDER_RE.sub(substitute, node.text))

    for root in story_roots(document):
        # 1. Ô đơn.
        rewrite(root)
        # 2. Nhân bản dòng bảng theo số dòng nhân viên nhập.
        rows: dict = {}
        for p in iter_paragraphs(root):
            for match in PLACEHOLDER_RE.finditer(paragraph_text(p)):
                ph = parse_placeholder(match.group(0))
                if ph and ph.column is not None and enclosing_row(p) is not None:
                    rows.setdefault(enclosing_row(p), ph.name)
        for row, table in rows.items():
            for values in data.get(table) or []:
                clone = copy.deepcopy(row)
                row.addprevious(clone)
                rewrite(clone, values, table)
            parent = row.getparent()
            parent.remove(row)
            if parent.find(row.tag) is None:  # bảng không còn dòng nào -> bỏ cả bảng
                parent.getparent().remove(parent)

    template_doc = DocxTemplate(io.BytesIO(_save(document)))
    env = SandboxedEnvironment(autoescape=True)
    env.filters.update(FILTERS)
    template_doc.render(context, jinja_env=env, autoescape=True)
    buffer = io.BytesIO()
    template_doc.save(buffer)

    if not rich_values:
        return buffer.getvalue()

    # 3. Thay các dấu đoạn văn dài bằng đoạn văn thật.
    result = open_document(buffer.getvalue())
    bullet_style = richtext.find_bullet_style(result)
    for root in story_roots(result):
        for p in list(iter_paragraphs(root)):
            text = paragraph_text(p)
            if "" not in text:
                continue
            index = int(text[text.index("") + 1 : text.index("")])
            richtext.replace_paragraph(p, _marker(index), rich_values[index], bullet_style)
    return _save(result)
