"""Đọc, kiểm tra và chuẩn hoá ký hiệu {{...}} trong file .docx.

Word thường tách một ký hiệu thành nhiều mảnh (kiểm tra chính tả, đổi định dạng).
`normalize_paragraph` gom các mảnh đó lại; ký hiệu hỏng thật sự thì báo lỗi.
"""
import io
import re
import zipfile
from dataclasses import dataclass, field

from docx import Document
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml.ns import qn

from .filters import FILTERS

PLACEHOLDER_RE = re.compile(r"\{\{(.*?)\}\}", re.DOTALL)
INNER_RE = re.compile(
    r"^\s*([A-Za-z][A-Za-z0-9_]*)(?:\.([A-Za-z][A-Za-z0-9_]*))?((?:\s*\|\s*[A-Za-z_]+)*)\s*$"
)
SINGLE_BRACE_RE = re.compile(r"\{\s*[A-Za-z][A-Za-z0-9]*_[A-Za-z0-9_]*\s*\}?")

W_P, W_T, W_R, W_TAB, W_BR = (qn(t) for t in ("w:p", "w:t", "w:r", "w:tab", "w:br"))
W_TR = qn("w:tr")
# Đoạn văn dài được phép có dấu kết thúc văn bản đứng ngay sau ký hiệu.
END_MARK_RE = re.compile(r"\s*\./\.$")
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
FORMAT_TAGS = [qn(t) for t in ("w:b", "w:i", "w:u", "w:sz", "w:rFonts", "w:color", "w:caps")]


class TemplateError(Exception):
    """File không phải .docx hợp lệ."""


@dataclass
class Placeholder:
    text: str  # nguyên văn, gồm cả {{ }}
    name: str
    column: str | None
    filters: list[str]


@dataclass
class FieldInfo:
    name: str
    is_table: bool = False
    columns: list[str] = field(default_factory=list)
    standalone: bool = True  # mọi chỗ xuất hiện đều đứng riêng một đoạn
    filtered: bool = False

    @property
    def allows_richtext(self) -> bool:
        return not self.is_table and self.standalone and not self.filtered


@dataclass
class ScanResult:
    fields: list[FieldInfo]
    errors: list[str]
    warnings: list[str]


def open_document(data: bytes):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            if sum(i.file_size for i in zf.infolist()) > 100 * 1024 * 1024:
                raise TemplateError("File quá lớn sau khi giải nén.")
        document = Document(io.BytesIO(data))
        _fix_core_properties(document)
        return document
    except TemplateError:
        raise
    except Exception as exc:
        raise TemplateError(
            "Không đọc được file. Hãy lưu mẫu ở định dạng Word (.docx) rồi tải lại."
        ) from exc


def _fix_core_properties(document):
    """File do LibreOffice chuyển đổi khai báo core.xml theo kiểu không chuẩn; nếu để nguyên,
    file xuất ra có hai core.xml trùng tên và Word có thể báo file hỏng."""
    for rel in document.part.package.rels.values():
        if rel.reltype.endswith("/officedocument/2006/relationships/metadata/core-properties"):
            rel._reltype = RT.CORE_PROPERTIES


def story_roots(document):
    """Thân văn bản, rồi đến đầu trang / chân trang."""
    yield document.element.body
    for rel in document.part.rels.values():
        if rel.reltype in (RT.HEADER, RT.FOOTER):
            yield rel.target_part.element


def iter_paragraphs(root):
    yield from root.iter(W_P)


def _owner_paragraph(node):
    parent = node.getparent()
    while parent is not None and parent.tag != W_P:
        parent = parent.getparent()
    return parent


def _segments(p):
    """Các mảnh chữ thuộc riêng đoạn này (không tính khung chữ lồng bên trong)."""
    out = []
    for node in p.iter(W_T, W_TAB, W_BR):
        if node.tag != W_T and node.getparent().tag != W_R:
            continue  # w:tab trong phần khai báo tab stop
        if _owner_paragraph(node) is not p:
            continue
        text = node.text or "" if node.tag == W_T else ("\t" if node.tag == W_TAB else "\n")
        out.append((node, text))
    return out


def paragraph_text(p) -> str:
    return "".join(text for _, text in _segments(p))


def set_text(node, text: str):
    node.text = text
    node.set(XML_SPACE, "preserve")


def _format_signature(t_node):
    run = t_node.getparent()
    rpr = run.find(qn("w:rPr"))
    if rpr is None:
        return ()
    return tuple(
        (child.tag, tuple(sorted(child.attrib.items()))) for child in rpr if child.tag in FORMAT_TAGS
    )


def normalize_paragraph(p) -> list[str]:
    """Gom mỗi ký hiệu về một mảnh duy nhất. Trả về các ký hiệu có định dạng không đồng nhất."""
    segments = _segments(p)
    full = "".join(text for _, text in segments)
    mixed = []
    if "{{" not in full:
        return mixed
    starts, pos = [], 0
    for _, text in segments:
        starts.append(pos)
        pos += len(text)

    def locate(offset):
        for i in range(len(segments) - 1, -1, -1):
            if starts[i] <= offset and segments[i][1]:
                return i
        return 0

    for match in reversed(list(PLACEHOLDER_RE.finditer(full))):
        i, j = locate(match.start()), locate(match.end() - 1)
        if i == j or any(segments[k][0].tag != W_T for k in range(i, j + 1)):
            continue
        nodes = [segments[k][0] for k in range(i, j + 1)]
        if len({_format_signature(n) for n in nodes if n.text}) > 1:
            mixed.append(match.group(0))
        head = (nodes[0].text or "")[: match.start() - starts[i]]
        tail = (nodes[-1].text or "")[match.end() - starts[j] :]
        set_text(nodes[0], head + match.group(0))
        for node in nodes[1:-1]:
            set_text(node, "")
        set_text(nodes[-1], tail)
    return mixed


def parse_placeholder(text: str) -> Placeholder | None:
    match = INNER_RE.match(text[2:-2])
    if not match:
        return None
    name, column, raw_filters = match.groups()
    filters = [f.strip() for f in raw_filters.split("|") if f.strip()]
    return Placeholder(text=text, name=name, column=column, filters=filters)


def is_standalone(p, placeholder_text: str) -> bool:
    if END_MARK_RE.sub("", paragraph_text(p).strip()) != placeholder_text:
        return False
    return not any(True for _ in p.iter(qn("w:drawing"), qn("w:pict"), qn("w:object")))


def enclosing_row(p):
    parent = p.getparent()
    while parent is not None:
        if parent.tag == W_TR:
            return parent
        if parent.tag in (qn("w:body"), qn("w:txbxContent")):
            return None
        parent = parent.getparent()
    return None


def _snippet(text: str, at: int) -> str:
    start = max(0, at - 15)
    return text[start : at + 35].replace("\n", " ").replace("\t", " ").strip()


def _check_leftovers(full: str, errors: list[str]):
    rest = PLACEHOLDER_RE.sub(lambda m: " " * len(m.group(0)), full)
    for token in ("{{", "}}", "{%", "{#"):
        at = rest.find(token)
        if at < 0:
            continue
        if token in ("{%", "{#"):
            errors.append(f"Không hỗ trợ lệnh “{token}” trong mẫu, gần: “{_snippet(full, at)}”.")
        else:
            errors.append(
                f"Ký hiệu hỏng (thiếu hoặc thừa ngoặc), gần: “{_snippet(full, at)}”. "
                "Hãy xoá cả ký hiệu và gõ lại dạng {{ten_truong}}."
            )
        return
    match = SINGLE_BRACE_RE.search(rest)
    if match:
        errors.append(
            f"Ký hiệu hỏng (chỉ có một ngoặc nhọn): “{_snippet(full, match.start())}”. "
            "Dạng đúng là {{ten_truong}}."
        )


def scan_template(data: bytes) -> ScanResult:
    document = open_document(data)
    fields: dict[str, FieldInfo] = {}
    errors: list[str] = []
    warnings: list[str] = []
    plain_names: set[str] = set()
    row_tables: dict = {}

    for root in story_roots(document):
        for p in iter_paragraphs(root):
            for bad in normalize_paragraph(p):
                warnings.append(
                    f"Ký hiệu {bad} có nhiều kiểu định dạng; sẽ lấy theo định dạng của ký tự đầu."
                )
            full = paragraph_text(p)
            if "{" not in full and "}" not in full:
                continue
            _check_leftovers(full, errors)
            for match in PLACEHOLDER_RE.finditer(full):
                ph = parse_placeholder(match.group(0))
                if ph is None:
                    errors.append(
                        f"Ký hiệu không hợp lệ: “{match.group(0)}”. Tên chỉ gồm chữ không dấu, "
                        "số và dấu gạch dưới, ví dụ {{ho_ten}}."
                    )
                    continue
                unknown = [f for f in ph.filters if f not in FILTERS]
                if unknown:
                    errors.append(
                        f"Ký hiệu {ph.text}: không có bộ lọc “{unknown[0]}”. "
                        f"Các bộ lọc dùng được: {', '.join(FILTERS)}."
                    )
                    continue
                info = fields.get(ph.name)
                if info is None:
                    info = fields[ph.name] = FieldInfo(ph.name, is_table=ph.column is not None)
                if ph.column is None:
                    plain_names.add(ph.name)
                    info.standalone = info.standalone and is_standalone(p, ph.text)
                    info.filtered = info.filtered or bool(ph.filters)
                    continue
                if not ph.name.startswith("bang_"):
                    errors.append(
                        f"Ký hiệu {ph.text}: dấu chấm chỉ dùng cho bảng, tên bảng phải bắt đầu "
                        "bằng “bang_”, ví dụ {{bang_thanh_tich.noi_dung}}."
                    )
                    continue
                info.is_table = True
                if ph.column not in info.columns:
                    info.columns.append(ph.column)
                row = enclosing_row(p)
                if row is None:
                    errors.append(f"Ký hiệu {ph.text} phải nằm trong một dòng của bảng Word.")
                elif row_tables.setdefault(row, ph.name) != ph.name:
                    errors.append(
                        f"Một dòng bảng chỉ được chứa ký hiệu của một bảng (lỗi tại {ph.text})."
                    )

    for name, info in fields.items():
        if info.is_table and name in plain_names:
            errors.append(f"“{name}” vừa dùng làm bảng vừa dùng làm ô đơn. Hãy đổi tên một trong hai.")

    _check_footnotes(document, errors)
    if not fields and not errors:
        errors.append("Mẫu không có ký hiệu {{...}} nào để điền.")
    return ScanResult(list(fields.values()), list(dict.fromkeys(errors)), list(dict.fromkeys(warnings)))


def _check_footnotes(document, errors: list[str]):
    for rel in document.part.rels.values():
        if rel.reltype in (RT.FOOTNOTES, RT.ENDNOTES) and b"{{" in rel.target_part.blob:
            errors.append("Không hỗ trợ ký hiệu trong chú thích cuối trang / cuối văn bản.")
