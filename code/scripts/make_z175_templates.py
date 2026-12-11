"""Tạo các mẫu của Nhà máy Z175 từ chính file quy định gốc, vào mau-that/<nhóm>/.

    python code/scripts/make_z175_templates.py "Quy định văn bản.doc"

Nguyên tắc: giữ nguyên chữ và định dạng có sẵn, chỉ đặt {{...}} vào chỗ để trống "......".
Bỏ khung chú thích, ghi chú hướng dẫn và chỗ ghi độ mật.
Phần đầu văn bản và chữ ký được đặt trong bảng không viền để chữ dài không làm xô lệch.
File .doc cần LibreOffice (lệnh `soffice`) để chuyển sang .docx.
"""
import copy
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.placeholders import open_document  # noqa: E402

OUT = ROOT.parent / "mau-that"
CENTER = WD_ALIGN_PARAGRAPH.CENTER
FONT = "Times New Roman"
DOTS = r"[.…]{2,}"
FILL = r"(?:…|\.{2,})[.…]*"  # chỗ chờ điền: "…" hoặc từ hai dấu chấm trở lên
DROP, BLANK = "drop", "blank"
SIGN_NOTE = (r"\s*\((?:Vị trí|Ký đảm bảo).*$", "")  # ghi chú vị trí ký, không thuộc văn bản


def load_source(path: Path) -> bytes:
    if path.suffix.lower() == ".docx":
        return path.read_bytes()
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(
            ["soffice", "--headless", "--convert-to", "docx", "--outdir", folder, str(path)],
            check=True, capture_output=True,
        )
        return (Path(folder) / f"{path.stem}.docx").read_bytes()


def element(tag: str, **attributes):
    node = OxmlElement(tag)
    for key, value in attributes.items():
        node.set(qn(f"w:{key}"), str(value))
    return node


def fix_fonts(root):
    """Bỏ tên font ghép do chuyển đổi và font cũ .VnTime."""
    for fonts in root.iter(qn("w:rFonts")):
        for key, value in list(fonts.attrib.items()):
            if value.startswith((".Vn", "Times New Roman;")):
                fonts.set(key, FONT)


def plain_text(paragraph) -> str:
    return "".join(t.text or "" for t in paragraph.iter(qn("w:t")))


def replace(paragraph, pattern: str, new: str):
    """Thay chỗ khớp đầu tiên, giữ định dạng của ký tự đầu chỗ khớp."""
    nodes = list(paragraph.iter(qn("w:t")))
    full = plain_text(paragraph)
    match = re.search(pattern, full)
    if not match:
        raise ValueError(f"File gốc khác dự kiến: không thấy {pattern!r} trong {full!r}")
    position, placed = 0, False
    for node in nodes:
        text = node.text or ""
        start, end = position, position + len(text)
        position = end
        if end <= match.start() or start >= match.end():
            continue
        head = text[: max(0, match.start() - start)]
        tail = text[match.end() - start :] if end > match.end() else ""
        node.text = head + ("" if placed else new) + tail
        node.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        placed = True


def clean_paragraph(source):
    paragraph = copy.deepcopy(source)
    for run in paragraph.findall(qn("w:r")):  # khung chú thích
        if any(child.tag.endswith(("}AlternateContent", "}drawing", "}pict", "}br")) for child in run):
            run.getparent().remove(run)
    return paragraph


def write(paragraph, text, size=14, bold=False, italic=False, align=None, condensed=False):
    if align is not None:
        paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    run = paragraph.add_run(text)
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold, run.italic = bold, italic
    if condensed:  # thu hẹp khoảng cách chữ đúng như bản gốc
        run._r.get_or_add_rPr().insert_element_before(
            element("w:spacing", val=-24), "w:w", "w:kern", "w:position", "w:sz", "w:szCs"
        )


def columns(doc, cells, widths, indent_mm=0):
    """Bảng không viền, lề ô bằng 0. Mỗi cột là danh sách (chữ, tuỳ chọn)."""
    table = doc.add_table(rows=1, cols=len(cells))
    table.autofit = False
    properties = table._tbl.tblPr
    for style in properties.findall(qn("w:tblStyle")):
        properties.remove(style)
    if indent_mm:
        properties.insert_element_before(
            element("w:tblInd", w=int(Mm(indent_mm).twips), type="dxa"),
            "w:tblBorders", "w:shd", "w:tblLayout", "w:tblCellMar", "w:tblLook",
        )
    margins = element("w:tblCellMar")
    for side in ("left", "right"):
        margins.append(element(f"w:{side}", w=0, type="dxa"))
    properties.insert_element_before(margins, "w:tblLook")
    for column, width in zip(table.columns, widths):
        column.width = Mm(width)
    for cell, lines, width in zip(table.rows[0].cells, cells, widths):
        cell.width = Mm(width)
        for i, (text, options) in enumerate(lines):
            write(cell.paragraphs[0] if i == 0 else cell.add_paragraph(), text, **options)


def heading_block(doc, number_line, under_number=(), unit="NHÀ MÁY Z175"):
    small = dict(size=13, align=CENTER)
    columns(
        doc,
        [
            [
                ("TỔNG CỤC CÔNG NGHIỆP QUỐC PHÒNG", dict(**small, condensed=True)),
                (unit, dict(**small, bold=True)),
                ("___________", small),
                (number_line, small),
                *under_number,
            ],
            [
                ("CỘNG HOÀ XÃ HỘI CHỦ NGHĨA VIỆT NAM", dict(**small, bold=True, condensed=True)),
                ("Độc lập - Tự do - Hạnh phúc", dict(**small, bold=True)),
                ("_________________________", small),
                ("Hà Nội, {{ngay_ban_hanh|ngay_chu}}", dict(**small, italic=True)),
            ],
        ],
        widths=(77, 96),
        indent_mm=-9,
    )


def subject_line():
    return [("V/v {{trich_yeu}}", dict(size=12, align=CENTER))]


def signature_block(doc, titles, recipients, signer="{{cap_bac_ho_ten}}"):
    center = dict(align=CENTER, bold=True)
    columns(
        doc,
        [
            [("Nơi nhận:", dict(size=12, bold=True, italic=True))]
            + [(line, dict(size=11)) for line in recipients],
            [(t, center) for t in titles] + [("", center)] * 4 + [(signer, center)],
        ],
        widths=(80, 80),
    )


def representatives(doc, parties):
    """Hàng chữ ký đại diện các bên: (chức danh, họ tên)."""
    center = dict(align=CENTER, bold=True)
    columns(
        doc,
        [[(title, center)] + [("", center)] * 4 + [(name, center)] for title, name in parties],
        widths=[160 / len(parties)] * len(parties),
    )


class Builder:
    def __init__(self, source: bytes):
        self.doc = open_document(source)  # giữ lề, style, số trang của bản gốc
        body = self.doc.element.body
        self.original = list(body)
        for child in self.original:
            if child.tag != qn("w:sectPr"):
                body.remove(child)
        fix_fonts(self.doc.styles.element)
        # Ghi chú "* Lưu ý ... độ Mật" ở đầu trang là hướng dẫn, không thuộc văn bản.
        header = self.doc.sections[0].first_page_header
        for paragraph in header.paragraphs:
            if "Lưu ý" in paragraph.text:
                for run in paragraph._p.findall(qn("w:r")):
                    paragraph._p.remove(run)

    def find(self, start_text: str, after: int = 0) -> int:
        for index in range(after, len(self.original)):
            if start_text in plain_text(self.original[index]):
                return index
        raise ValueError(f"File gốc khác dự kiến: không thấy “{start_text}”")

    def add(self, index: int, *changes, blank=False):
        paragraph = clean_paragraph(self.original[index])
        if blank:
            for run in paragraph.findall(qn("w:r")):
                paragraph.remove(run)
        for pattern, new in changes:
            replace(paragraph, pattern, new)
        self.doc.element.body.find(qn("w:sectPr")).addprevious(paragraph)

    def body(self, start: int, stop: int, *rules):
        """Chép các đoạn trong khoảng [start, stop). Mỗi luật (chữ nhận dạng, thao tác) áp cho
        đoạn đầu tiên còn lại có chứa chữ đó; đoạn không có luật được giữ nguyên."""
        rules = list(rules)
        for index in range(start, stop):
            text = plain_text(clean_paragraph(self.original[index]))
            action = None
            if rules and rules[0][0] in text:
                action = rules.pop(0)[1]
            if action == DROP:
                continue
            if action == BLANK:
                self.add(index, blank=True)
            else:
                self.add(index, *(action or []))
        if rules:
            raise ValueError(f"File gốc khác dự kiến: không thấy “{rules[0][0]}”")

    def save(self, path: Path):
        fix_fonts(self.doc.element.body)
        self.doc.save(path)


def report(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /BC - Z175")
    title = b.find("BÁO CÁO")
    greeting = b.find("Kính gửi", title)
    basis = b.find("Căn cứ Kế hoạch", greeting)
    b.add(title - 3, blank=True)
    b.add(title - 2, blank=True)  # dòng ghi chú đỏ -> dòng trống
    b.add(title - 1)
    b.add(title)
    b.add(title + 1, (DOTS + r"[.…]*", "{{trich_yeu}}"))
    b.add(title + 2)
    b.add(greeting - 1)
    b.add(greeting, (r"(?<=Cục)[.…]+", " {{ten_cuc}}"))
    b.add(basis - 1)
    b.add(
        basis,
        (DOTS, "{{so_ke_hoach}}"),
        (DOTS, "{{ky_hieu_ke_hoach}}"),
        (r"[.…]+/[.…]+/[.…]+", "{{ngay_ke_hoach}}"),
        (DOTS, "{{cong_tac}}"),
    )
    b.add(basis + 1, (DOTS + r"[.…]*", " {{ten_noi_dung}}"))
    b.add(basis + 2, (DOTS + r"[.…]*", "{{noi_dung}}"))
    b.add(basis + 3)
    signature_block(b.doc, ["GIÁM ĐỐC"], ["- Như trên;", "- Lưu: VT, KTCN. T03."])
    return b


def official_letter(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /Z175-HCHC", under_number=subject_line())
    start = b.find("Mẫu công văn gửi 1 nơi")
    greeting = b.find("Kính gửi", start)
    first = b.find("Căn cứ", greeting)
    last = b.find("Nnnnnnnmmm", first)
    b.add(greeting - 3, blank=True)
    b.add(greeting - 1)
    b.add(greeting, (r"(?<=Cục)[.…]+", " {{ten_cuc}}"))
    b.add(greeting + 1)
    b.add(first, (DOTS + r"[.…]*", "{{can_cu_1}}"))
    b.add(first + 1, (DOTS + r"[.…]*", "{{can_cu_2}}"))
    b.add(first + 2, (DOTS, " {{de_nghi_cua}}"))
    # "Nnnn... mmm" là chỗ viết nội dung; bỏ ghi chú "(Vị trí ký đảm bảo nội dung)".
    b.add(last, (r"N[nm]+", "{{noi_dung}} "), (r"\s*\(Vị trí.*$", ""))
    b.add(last + 1)
    signature_block(b.doc, DEPUTY, ["- Như trên;", "- Lưu: VT, HCHC. H03."])
    return b


DEPUTY = ["KT.GIÁM ĐỐC", "PHÓ GIÁM ĐỐC"]


def basis_rules():
    return [("Căn cứ", [(FILL, "{{can_cu_1}}")]), ("Căn cứ", [(FILL, "{{can_cu_2}}")])]


def last_articles():
    return [
        ("Điều 2.", [(FILL, "{{dieu_2}}")]),
        ("Điều n.", [(r"n(?=\.)", "{{so_dieu_cuoi}}"), (FILL, "{{dieu_cuoi}}"), SIGN_NOTE]),
    ]


def span(b: Builder, number_text: str, stop_text: str = "Nơi nhận", after: int = 0):
    """Phần thân của một mẫu: sau dòng "Số: ..." đến trước khối chữ ký."""
    start = b.find(number_text, after) + 1
    return start, b.find(stop_text, start)


def decision_direct(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /QĐ-Z175")
    b.body(
        *span(b, "/QĐ-Z175", after=b.find("Mẫu Quyết định (quy định trực tiếp)")),
        ("Khoảng cách", BLANK),
        ("……", [(FILL, "{{trich_yeu}}")]),
        *basis_rules(),
        ("Theo đề nghị", [(FILL, "{{de_nghi_cua}}")]),
        ("Điều 1.", [(FILL, " {{dieu_1}}")]),
        ("Đ/c", [(FILL, "{{dong_chi}}")]),
        *last_articles(),
    )
    signature_block(
        b.doc, ["GIÁM ĐỐC"],
        ["- Như điều {{dieu_nhan}};", "- {{noi_nhan_1}};", "- Lưu: VT, TCLĐ. M20."],
    )
    return b


def decision_approval(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /QĐ-Z175")
    b.body(
        *span(b, "/QĐ-Z175", after=b.find("Mẫu Quyết định phê duyệt")),
        ("Phê duyệt kế hoạch", [(FILL, "{{ten_ke_hoach}}")]),
        *basis_rules(),
        ("Theo đề nghị", [(FILL, "{{de_nghi_cua}}")]),
        (
            "Điều 1.",
            [
                (FILL, " {{so_ke_hoach}}"),
                (r"\s*\(Tên đơn vị[^)]*\)", ""),
                (r"ngày[.…]+ tháng [.…]+ năm [.…]+", "{{ngay_ke_hoach|ngay_chu}}"),
                (FILL, "{{phong_ban}}"),
                (FILL, " {{ve_viec}}"),
            ],
        ),
        *last_articles(),
    )
    signature_block(
        b.doc, ["GIÁM ĐỐC"],
        ["- Như điều {{dieu_nhan}};", "- {{noi_nhan_1}};", "- Lưu: VT, TCLĐ. M20."],
    )
    return b


def regulation(source: bytes, code: str, title: str, word: str) -> Builder:
    """File gốc ghi "Quy chế (quy định)": tách thành hai mẫu."""
    b = Builder(source)
    heading_block(b.doc, f"Số: {{{{so}}}} /{code}-Z175")
    b.body(
        *span(b, "/QC (QyĐ)-Z175"),
        ("QUY CHẾ (QUY ĐỊNH)", [(r"QUY CHẾ \(QUY ĐỊNH\)", title)]),
        ("……", [(FILL, "{{trich_yeu}}")]),
        *basis_rules(),
        ("Theo đề nghị", [(FILL, " {{de_nghi_cua}}")]),
        ("ban hành quy chế", [(r"quy chế \(quy định\)", word), (FILL, "{{ten_quy_che}}")]),
        ("Điều 1.", [(FILL, "{{dieu_1}}")]),
        ("Thành lập", [(FILL, "{{khoan_1}}")]),
        ("Điều 2.", [(FILL, "{{dieu_2}}")]),
        ("....", [(FILL, "{{ten_chuong_2}}")]),
        ("Điều n.", [(r"n(?=\.)", "{{so_dieu_cuoi}}"), (FILL, "{{dieu_cuoi}}")]),
        ("./.", [(FILL, "{{noi_dung_cuoi}}")]),
    )
    signature_block(
        b.doc, ["GIÁM ĐỐC"], ["- {{noi_nhan_1}};", "- {{noi_nhan_2}};", "- Lưu: VT, TCLĐ. M20."]
    )
    return b


def plan(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /KH - Z175")
    b.body(
        *span(b, "/KH - Z175"),
        ("....", [(FILL, "{{trich_yeu}}")]),
        ("Đối với", [(FILL, "{{doi_tuong}}")]),
        ("....", [(FILL, "{{noi_dung_muc_dich}}")]),
        ("....", [(FILL, "{{noi_dung}}")]),
        ("....", [(FILL, "{{noi_dung_thanh_phan}}")]),
        ("IV.", [(FILL, "{{ten_muc_4}}")]),
        ("./.", [(FILL, "{{noi_dung_muc_4}}")]),
    )
    signature_block(
        b.doc, ["GIÁM ĐỐC"],
        ["- Tổng cục CNQP;", "- Phòng {{phong_nhan}};", "- Lưu: VT, KTCN. V04."],
    )
    return b


def official_letter_many(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /Z175-HCHC", under_number=subject_line())
    b.body(
        *span(b, "V/v", after=b.find("Mẫu công văn gửi nhiều nơi")),
        ("Khoảng cách", BLANK),
        ("Cục", [(r"(?<=Cục)[.…]+", " {{ten_cuc}}")]),
        ("- ..", [(FILL, "{{noi_gui_2}}")]),
        ("- ..", [(r"[.…]{2,} (?=\.)", "{{noi_gui_3}}")]),
        ("( Nội dung)", DROP),
        *basis_rules(),
        ("Theo đề nghị", [(FILL, " {{de_nghi_cua}}")]),
        ("Nnnn", DROP),
        ("mmm", [(r"N[nm]+", "{{noi_dung}} "), SIGN_NOTE]),
    )
    signature_block(b.doc, DEPUTY, ["- Như trên;", "- Lưu: VT, HCHC. H05."])
    return b


def minutes_handover(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /BB-Z175")
    people = []
    for n in (1, 2):
        people += [
            (f"{n}. Đại diện", [(FILL, f"{{{{ben_{n}}}}}")]),
            ("Họ và tên", [(FILL, f"{{{{ho_ten_{n}}}}}"), (FILL, f"{{{{cap_bac_{n}}}}}")]),
            ("Chức vụ", [(FILL, f"{{{{chuc_vu_{n}}}}}"), (FILL, f" {{{{don_vi_{n}}}}}")]),
        ]
    b.body(
        *span(b, "/BB-Z175", "ĐẠI DIỆN ĐOÀN"),
        ("……", [(FILL, "{{trich_yeu}}")]),
        ("bàn giao", [(FILL, "{{van_ban_truoc}}"), (FILL, " {{van_ban_sau}}")]),
        (
            "Tiến hành",
            [
                (FILL, "{{gio}}"),
                (r"(?<=giờ)[.…]+", " {{phut}}"),
                (r"ngày [.…]+ tháng [.…]+ năm [.…]+", "{{ngay_tien_hanh|ngay_chu}}"),
            ],
        ),
        ("Địa điểm", [(FILL, "{{dia_diem}}")]),
        *people,
        ("/.", [(r"[.…]{2,}\s*/\..*$", "{{noi_dung}} ./.")]),
    )
    representatives(
        b.doc,
        [("ĐẠI DIỆN ĐOÀN KIỂM TRA", "{{dai_dien_doan}}"), ("ĐẠI DIỆN NHÀ MÁY", "{{dai_dien_nha_may}}")],
    )
    write(b.doc.add_paragraph(), "")
    signature_block(
        b.doc, DEPUTY, ["- Đoàn kiểm tra;", "- {{noi_nhan_1}}", "- Lưu: VT, KHKD. M4."]
    )
    return b


def minutes_parties(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(b.doc, "Số: {{so}} /BB-Z175")
    first = b.find("/BB-Z175")
    start = b.find("/BB-Z175", first + 1) + 1
    stop = b.find("Đại diện", b.find("được lập thành", start) + 1)
    b.body(
        start, stop,
        ("……", [(FILL, "{{trich_yeu}}")]),
        ("( Nội dung )", DROP),
        ("Nnnn", [(r"N[nm]+\.?", "{{noi_dung}}")]),
        ("Mmmm", DROP),
        (
            "được lập thành",
            [(FILL, "{{so_ban}}"), (FILL, " {{ben_1}}"), (FILL, "{{ben_2}}"), SIGN_NOTE],
        ),
    )
    representatives(
        b.doc,
        [
            ("Đại diện {{ben_1}}", "{{dai_dien_1}}"),
            ("Đại diện {{ben_2}}", "{{dai_dien_2}}"),
            ("GIÁM ĐỐC", "{{cap_bac_ho_ten}}"),
        ],
    )
    return b


def rubber_letter(source: bytes) -> Builder:
    b = Builder(source)
    heading_block(
        b.doc, "Số: {{so}} /CS75-KHKD", under_number=subject_line(), unit="CÔNG TY TNHH MTV CAO SU 75"
    )
    b.body(
        *span(b, "V/v", after=b.find("/CS75-KHKD")),
        ("Nnnn", DROP),
        ("Mmmm", [(r"M+m+", "{{noi_dung}} "), SIGN_NOTE]),
    )
    signature_block(b.doc, ["GIÁM ĐỐC"], ["- Như trên;", "- Lưu: VT, KHKD. M03."])
    return b


TEMPLATES = {
    "bao-cao-ke-hoach/bao-cao": report,
    "bao-cao-ke-hoach/ke-hoach": plan,
    "quyet-dinh/quyet-dinh-truc-tiep": decision_direct,
    "quyet-dinh/quyet-dinh-phe-duyet": decision_approval,
    "quy-che-quy-dinh/quy-che": lambda source: regulation(source, "QC", "QUY CHẾ", "quy chế"),
    "quy-che-quy-dinh/quy-dinh": lambda source: regulation(source, "QyĐ", "QUY ĐỊNH", "quy định"),
    "cong-van/cong-van-gui-1-noi": official_letter,
    "cong-van/cong-van-gui-nhieu-noi": official_letter_many,
    "cong-van/cong-van-cao-su-75": rubber_letter,
    "bien-ban/bien-ban-ban-giao": minutes_handover,
    "bien-ban/bien-ban-nhieu-ben": minutes_parties,
}


def main():
    if len(sys.argv) != 2:
        sys.exit('Cách dùng: python code/scripts/make_z175_templates.py "Quy định văn bản.doc"')
    source = load_source(Path(sys.argv[1]))
    OUT.mkdir(exist_ok=True)
    for name, build in TEMPLATES.items():
        path = OUT / f"{name}.docx"
        path.parent.mkdir(exist_ok=True)
        build(source).save(path)
    print(f"Đã tạo {len(TEMPLATES)} mẫu trong {OUT}")


if __name__ == "__main__":
    main()
