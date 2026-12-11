"""Tạo 2 mẫu VÍ DỤ trong thư mục mau-vi-du/ để chạy thử.

Đây chỉ là mẫu minh hoạ cách đặt ký hiệu, KHÔNG phải mẫu chuẩn thể thức để dùng thật.
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

OUT = Path(__file__).resolve().parents[2] / "mau-vi-du"
CENTER, JUSTIFY, RIGHT, LEFT = (
    WD_ALIGN_PARAGRAPH.CENTER,
    WD_ALIGN_PARAGRAPH.JUSTIFY,
    WD_ALIGN_PARAGRAPH.RIGHT,
    WD_ALIGN_PARAGRAPH.LEFT,
)


def new_document():
    doc = Document()
    section = doc.sections[0]
    section.page_width, section.page_height = Mm(210), Mm(297)
    section.top_margin, section.bottom_margin = Mm(20), Mm(20)
    section.left_margin, section.right_margin = Mm(30), Mm(15)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(14)
    normal.paragraph_format.space_after = Pt(0)
    return doc


def write(paragraph, text, align=None, size=None, bold=False, italic=False, indent=None, after=None):
    if align is not None:
        paragraph.alignment = align
    fmt = paragraph.paragraph_format
    if indent is not None:
        fmt.first_line_indent = Mm(indent)
    if after is not None:
        fmt.space_after = Pt(after)
    run = paragraph.add_run(text)
    run.bold, run.italic = bold, italic
    if size:
        run.font.size = Pt(size)
    return paragraph


def two_columns(doc, left, right, widths=(70, 95)):
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for cell, lines, width in zip(table.rows[0].cells, (left, right), widths):
        cell.width = Mm(width)
        for i, (text, options) in enumerate(lines):
            write(cell.paragraphs[0] if i == 0 else cell.add_paragraph(), text, **options)
    for col, width in zip(table.columns, widths):
        col.width = Mm(width)
    return table


def body(doc, text, **options):
    return write(doc.add_paragraph(), text, align=JUSTIFY, indent=12.7, after=6, **options)


def official_letter():
    doc = new_document()
    c = dict(align=CENTER)
    two_columns(
        doc,
        [
            ("{{co_quan_chu_quan|in_hoa}}", dict(**c, size=12)),
            ("{{co_quan|in_hoa}}", dict(**c, size=12, bold=True)),
            ("Số: {{so_ky_hieu}}", dict(**c, size=13)),
            ("V/v {{trich_yeu}}", dict(**c, size=12)),
        ],
        [
            ("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM", dict(**c, size=12, bold=True)),
            ("Độc lập - Tự do - Hạnh phúc", dict(**c, size=13, bold=True)),
            ("{{dia_danh}}, {{ngay_ban_hanh|ngay_chu}}", dict(**c, size=13, italic=True)),
        ],
    )
    doc.add_paragraph()
    write(doc.add_paragraph(), "Kính gửi: {{kinh_gui}}", align=CENTER, after=12)
    body(doc, "{{noi_dung}}")
    doc.add_paragraph()
    c = dict(align=CENTER)
    two_columns(
        doc,
        [("Nơi nhận:", dict(size=12, bold=True, italic=True)), ("{{noi_nhan}}", dict(size=11))],
        [
            ("{{chuc_vu|in_hoa}}", dict(**c, bold=True)),
            ("", c),
            ("", c),
            ("", c),
            ("{{nguoi_ky}}", dict(**c, bold=True)),
        ],
        widths=(85, 80),
    )
    return doc


def party_report():
    doc = new_document()
    c = dict(align=CENTER)
    two_columns(
        doc,
        [
            ("{{dang_bo_cap_tren|in_hoa}}", dict(**c)),
            ("{{to_chuc_dang|in_hoa}}", dict(**c, bold=True)),
            ("*", dict(**c)),
            ("Số {{so_ky_hieu}}", dict(**c)),
        ],
        [
            ("ĐẢNG CỘNG SẢN VIỆT NAM", dict(**c, size=15, bold=True)),
            ("{{dia_danh}}, {{ngay_ban_hanh|ngay_chu}}", dict(**c, italic=True)),
        ],
    )
    doc.add_paragraph()
    write(doc.add_paragraph(), "BÁO CÁO", align=CENTER, size=16, bold=True)
    write(doc.add_paragraph(), "{{trich_yeu|hoa_dau}}", align=CENTER, bold=True, after=12)
    body(doc, "{{noi_dung}}")
    body(doc, "Danh sách đảng viên được đề nghị biểu dương:")

    table = doc.add_table(rows=2, cols=4, style="Table Grid")
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["TT", "Họ và tên", "Chức vụ", "Ngày vào Đảng"]
    cells = [f"{{{{bang_dang_vien.{n}}}}}" for n in ("stt", "ho_ten", "chuc_vu", "ngay_vao_dang")]
    widths = (14, 66, 45, 40)
    for r, values in enumerate((headers, cells)):
        for i, (cell, value) in enumerate(zip(table.rows[r].cells, values)):
            cell.width = Mm(widths[i])
            write(cell.paragraphs[0], value, align=CENTER if i in (0, 3) or r == 0 else LEFT, size=13, bold=r == 0)
    doc.add_paragraph()
    two_columns(
        doc,
        [("Nơi nhận:", dict(size=14)), ("{{noi_nhan}}", dict(size=12))],
        [
            ("T/M {{quyen_han|in_hoa}}", dict(align=CENTER, bold=True)),
            ("BÍ THƯ", dict(align=CENTER)),
            ("", {}),
            ("", {}),
            ("{{nguoi_ky}}", dict(align=CENTER, bold=True)),
        ],
        widths=(85, 80),
    )
    return doc


def main():
    OUT.mkdir(exist_ok=True)
    official_letter().save(OUT / "cong-van-chinh-quyen.docx")
    party_report().save(OUT / "bao-cao-dang.docx")
    print(f"Đã tạo mẫu ví dụ trong {OUT}")


if __name__ == "__main__":
    main()
