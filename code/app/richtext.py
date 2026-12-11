"""Chuyển nội dung ô soạn thảo Quill (delta) thành đoạn văn Word.

Mỗi đoạn mới sao chép định dạng đoạn và định dạng chữ của chính chỗ đặt ký hiệu
trong mẫu, nên font, cỡ chữ, giãn dòng, thụt đầu dòng luôn theo mẫu.
"""
import copy
import re
from dataclasses import dataclass

from docx.oxml import OxmlElement
from docx.oxml.ns import qn

from .placeholders import END_MARK_RE, W_P, W_R, W_T, set_text

BULLET_STYLE_NAME = "Gạch đầu dòng"
TYPED_BULLET_RE = re.compile(r"^[-–—•●▪+*]\s+")


@dataclass
class Run:
    text: str
    bold: bool = False
    italic: bool = False


@dataclass
class Line:
    runs: list[Run]
    bullet: bool = False


def parse_delta(delta, clean) -> list[Line]:
    """Delta của Quill -> danh sách dòng. Bỏ dòng trống và khoảng trắng đầu/cuối dòng."""
    lines: list[Line] = []
    current: list[Run] = []
    ops = delta.get("ops", []) if isinstance(delta, dict) else []
    for op in ops if isinstance(ops, list) else []:
        if not isinstance(op, dict) or not isinstance(op.get("insert"), str):
            continue  # ảnh, đối tượng nhúng: bỏ
        attrs = op.get("attributes") or {}
        parts = op["insert"].split("\n")
        for i, part in enumerate(parts):
            if i > 0:
                _close_line(lines, current, bool(attrs.get("list")))
                current = []
            text = clean(part)
            if text:
                current.append(Run(text, bool(attrs.get("bold")), bool(attrs.get("italic"))))
    _close_line(lines, current, False)
    return lines


def _close_line(lines, runs, bullet):
    runs = [Run(r.text, r.bold, r.italic) for r in runs]
    _strip_edges(runs)
    if not runs:
        return
    # Người dùng tự gõ "- " ở đầu dòng: coi là gạch đầu dòng.
    joined = "".join(r.text for r in runs)
    typed = TYPED_BULLET_RE.match(joined)
    if typed:
        _cut_prefix(runs, typed.end())
        _strip_edges(runs)
        bullet = True
    if runs:
        lines.append(Line(runs, bullet))


def _strip_edges(runs):
    while runs:
        runs[0].text = runs[0].text.lstrip()
        if runs[0].text:
            break
        runs.pop(0)
    while runs:
        runs[-1].text = runs[-1].text.rstrip()
        if runs[-1].text:
            break
        runs.pop()


def _cut_prefix(runs, length):
    while runs and length:
        take = min(length, len(runs[0].text))
        runs[0].text = runs[0].text[take:]
        length -= take
        if not runs[0].text:
            runs.pop(0)


def find_bullet_style(document) -> str | None:
    for style in document.styles:
        if style.name and style.name.casefold() == BULLET_STYLE_NAME.casefold():
            return style.style_id
    return None


def replace_paragraph(p, marker: str, lines: list[Line], bullet_style: str | None):
    """Thay đoạn chứa `marker` bằng các đoạn tương ứng với `lines`."""
    source_run = None
    suffix = []  # chữ cố định đứng sau ký hiệu (vd. "./."), giữ nguyên định dạng
    for t in p.iter(W_T):
        text = t.text or ""
        if source_run is None:
            if marker not in text:
                continue
            source_run = t.getparent()
            text = text.split(marker, 1)[1]
        if text:
            suffix.append((t.getparent().find(qn("w:rPr")), text))
    if not "".join(text for _, text in suffix).strip():
        suffix = []
    elif lines:
        _drop_typed_end_mark(lines)
    base_rpr = source_run.find(qn("w:rPr")) if source_run is not None else None
    ppr = p.find(qn("w:pPr"))
    sect = ppr.find(qn("w:sectPr")) if ppr is not None else None

    new_paragraphs = [_build_paragraph(line, ppr, base_rpr, bullet_style) for line in lines]
    parent = p.getparent()
    if suffix:
        if not new_paragraphs:
            new_paragraphs = [_build_paragraph(Line([]), ppr, base_rpr, bullet_style)]
        for rpr, text in suffix:
            new_paragraphs[-1].append(_build_run(rpr, text))
    if not new_paragraphs:
        has_sibling = any(c is not p for c in parent.findall(W_P))
        if sect is not None or not has_sibling:
            for run in p.findall(W_R):
                p.remove(run)
        else:
            parent.remove(p)
        return
    if sect is not None:
        new_paragraphs[-1].get_or_add_pPr().append(copy.deepcopy(sect))
    for new_p in new_paragraphs:
        p.addprevious(new_p)
    parent.remove(p)


def _build_paragraph(line: Line, ppr, base_rpr, bullet_style):
    p = OxmlElement("w:p")
    if ppr is not None:
        new_ppr = copy.deepcopy(ppr)
        for sect in new_ppr.findall(qn("w:sectPr")):
            new_ppr.remove(sect)
        p.append(new_ppr)
    runs = line.runs
    if line.bullet:
        if bullet_style:
            new_ppr = p.get_or_add_pPr()
            new_ppr._remove_numPr()
            new_ppr._remove_ind()
            new_ppr.style = bullet_style
        else:
            runs = [Run("- ")] + runs
    for run in runs:
        r = _build_run(base_rpr, run.text)
        if run.bold:
            rpr = r.get_or_add_rPr()
            rpr.get_or_add_b().val = True
            rpr.get_or_add_bCs().val = True
        if run.italic:
            rpr = r.get_or_add_rPr()
            rpr.get_or_add_i().val = True
            rpr.get_or_add_iCs().val = True
        p.append(r)
    return p


def _build_run(rpr, text: str):
    r = OxmlElement("w:r")
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = OxmlElement("w:t")
    set_text(t, text)
    r.append(t)
    return r


def _drop_typed_end_mark(lines):
    """Mẫu đã có sẵn "./." thì bỏ dấu người dùng tự gõ để không bị lặp."""
    last = lines[-1].runs
    joined = "".join(r.text for r in last)
    match = END_MARK_RE.search(joined)
    if not match:
        return
    cut = len(joined) - match.start()
    while cut and last:
        take = min(cut, len(last[-1].text))
        last[-1].text = last[-1].text[:-take]
        cut -= take
        if not last[-1].text:
            last.pop()
    if not last:
        lines.pop()
