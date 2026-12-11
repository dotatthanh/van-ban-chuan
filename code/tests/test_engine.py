"""Đọc mẫu, kiểm tra ký hiệu, ghép dữ liệu."""
import datetime as dt
import io
import zipfile

import pytest
from docx import Document

from app.fields import build_config, validate_values
from app.filters import long_date
from app.placeholders import TemplateError, scan_template
from app.render import render_document


def make(*paragraphs, rows=None, setup=None) -> bytes:
    """Mỗi đoạn là chuỗi, hoặc danh sách mảnh (giả lập Word tách ký hiệu)."""
    doc = Document()
    if setup:
        setup(doc)
    for item in paragraphs:
        p = doc.add_paragraph()
        for piece in [item] if isinstance(item, str) else item:
            p.add_run(piece)
    if rows:
        table = doc.add_table(rows=len(rows), cols=len(rows[0]))
        for r, values in enumerate(rows):
            for c, value in enumerate(values):
                table.rows[r].cells[c].text = value
    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def fill(template: bytes, values: dict, config=None):
    config = config or build_config(scan_template(template).fields, {})
    data, errors = validate_values(config, values)
    assert not errors, errors
    return Document(io.BytesIO(render_document(template, config, data)))


def texts(doc):
    return [p.text for p in doc.paragraphs]


def delta(*ops):
    return {"ops": [dict(insert=o[0], attributes=o[1]) if len(o) > 1 else dict(insert=o[0]) for o in ops]}


def test_scan_and_guess_types():
    scan = scan_template(make("{{ho_ten}} {{ngay_sinh}} {{so_luong_nguoi}}", "{{noi_dung}}"))
    assert scan.errors == []
    types = {f["name"]: f["type"] for f in build_config(scan.fields, {})}
    assert types == {"ho_ten": "text", "ngay_sinh": "date", "so_luong_nguoi": "number", "noi_dung": "richtext"}


def test_split_placeholder_is_repaired():
    template = make(["Tên: {", "{ho_", "ten", "}", "} hết"])
    assert scan_template(template).errors == []
    assert texts(fill(template, {"ho_ten": "Nguyễn Văn Ánh"})) == ["Tên: Nguyễn Văn Ánh hết"]


@pytest.mark.parametrize(
    "bad",
    [
        "{{ho_ten}",
        "{ho_ten}}",
        "{ho_ten}",
        "{{họ_tên}}",
        "{{ho ten}}",
        "{% if x %}",
        "{{ho_ten|abc}}",
        "{{a.b}}",
    ],
)
def test_broken_placeholders_are_reported(bad):
    assert scan_template(make("Xin chào " + bad)).errors


def test_table_placeholder_outside_table_is_reported():
    assert scan_template(make("{{bang_x.ten}}")).errors


def test_nonstandard_core_properties_do_not_duplicate_parts():
    source = zipfile.ZipFile(io.BytesIO(make("{{ho_ten}}")))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as target:
        for name in source.namelist():
            content = source.read(name)
            if name == "_rels/.rels":
                content = content.replace(
                    b"package/2006/relationships/metadata/core-properties",
                    b"officedocument/2006/relationships/metadata/core-properties",
                )
            target.writestr(name, content)
    config = build_config(scan_template(buffer.getvalue()).fields, {})
    out = render_document(buffer.getvalue(), config, {"ho_ten": "a"})
    names = zipfile.ZipFile(io.BytesIO(out)).namelist()
    assert len(names) == len(set(names))


def test_not_a_docx():
    with pytest.raises(TemplateError):
        scan_template(b"khong phai docx")


def test_filters_and_escaping():
    template = make("{{trich_yeu|in_hoa}}", "{{ngay_ban_hanh|ngay_chu}}", "{{ngay_ban_hanh}}", "{{if}} {{loop}}")
    doc = fill(
        template,
        {"trich_yeu": "về việc <đề nghị> & {{x}}", "ngay_ban_hanh": "2026-12-08", "if": "a", "loop": "b"},
    )
    assert texts(doc) == ["VỀ VIỆC <ĐỀ NGHỊ> & {{X}}", "ngày 08 tháng 12 năm 2026", "08/12/2026", "a b"]


def test_long_date_padding():
    assert long_date(dt.date(2026, 2, 3)) == "ngày 03 tháng 02 năm 2026"
    assert long_date(dt.date(2026, 3, 15)) == "ngày 15 tháng 3 năm 2026"


def test_richtext_keeps_template_formatting():
    doc = Document()
    doc.add_paragraph("Trước")
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = 457200
    run = p.add_run("{{noi_dung}}")
    run.font.size = 177800
    doc.add_paragraph("Sau")
    buffer = io.BytesIO()
    doc.save(buffer)

    out = fill(
        buffer.getvalue(),
        {
            "noi_dung": delta(
                ("   Đoạn một ",),
                ("đậm", {"bold": True}),
                ("\n\n",),
                ("nghiêng", {"italic": True}),
                ("\nÝ thứ nhất",),
                ("\n", {"list": "bullet"}),
                ("- ý tự gõ\n",),
            )
        },
    )
    assert texts(out) == ["Trước", "Đoạn một đậm", "nghiêng", "- Ý thứ nhất", "- ý tự gõ", "Sau"]
    for paragraph in out.paragraphs[1:5]:
        assert paragraph.paragraph_format.first_line_indent == 457200
        assert all(r.font.size == 177800 for r in paragraph.runs)
    assert out.paragraphs[1].runs[-1].bold
    assert out.paragraphs[2].runs[0].italic


@pytest.mark.parametrize("typed", ["Đoạn cuối", "Đoạn cuối ./."])
def test_richtext_keeps_end_mark_from_template(typed):
    out = fill(make("{{noi_dung}} ./."), {"noi_dung": delta(("Đầu\n" + typed + "\n",))})
    assert texts(out) == ["Đầu", "Đoạn cuối ./."]


def test_bullet_uses_template_style_when_present():
    template = make("{{noi_dung}}", setup=lambda d: d.styles.add_style("Gạch đầu dòng", 1))
    out = fill(template, {"noi_dung": delta(("Một ý",), ("\n", {"list": "bullet"}))})
    assert out.paragraphs[0].style.name == "Gạch đầu dòng"
    assert out.paragraphs[0].text == "Một ý"


def test_table_rows_and_auto_number():
    template = make(rows=[["TT", "Tên"], ["{{bang_ds.stt}}", "{{bang_ds.ten|in_hoa}}"], ["", "Cộng"]])
    out = fill(template, {"bang_ds": [{"ten": "an"}, {"ten": ""}, {"ten": "bình"}]})
    cells = [[c.text for c in row.cells] for row in out.tables[0].rows]
    assert cells == [["TT", "Tên"], ["1", "AN"], ["2", "BÌNH"], ["", "Cộng"]]


def test_empty_optional_table_and_richtext():
    template = make("A", "{{noi_dung}}", rows=[["{{bang_ds.ten}}"]])
    config = build_config(scan_template(template).fields, {})
    for item in config:
        item["required"] = False
    out = fill(template, {}, config)
    assert texts(out) == ["A"]
    assert not out.tables


def test_validation():
    config = build_config(scan_template(make("{{ho_ten}} {{ngay}} {{so_luong}}")).fields, {})
    _, errors = validate_values(config, {"ngay": "2026-02-30", "so_luong": "mười"})
    assert set(errors) == {"ho_ten", "ngay", "so_luong"}
    _, errors = validate_values(config, {"ho_ten": "a", "ngay": "2026-02-28", "so_luong": "1.250.000,5"})
    assert not errors


def test_library_and_previous_config_are_reused():
    fields = scan_template(make("{{ho_ten}} {{don_vi}}")).fields
    library = {"ho_ten": {"label": "Họ tên đầy đủ", "type": "text", "required": False, "options": []}}
    config = build_config(fields, library)
    assert config[0]["label"] == "Họ tên đầy đủ" and config[0]["required"] is False
    config[1]["label"] = "Phòng"
    assert build_config(fields, library, config)[1]["label"] == "Phòng"
