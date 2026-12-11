"""Luồng đầy đủ qua web: thiết lập, đăng nhập, tải mẫu, cấu hình, nhân viên tạo văn bản."""
import io
import re
import sqlite3
import sys
import zipfile
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import make_sample_templates as samples  # noqa: E402

from app.main import create_app  # noqa: E402

PASSWORD = "admin"  # tài khoản seed sẵn


def sample_bytes(builder) -> bytes:
    buffer = io.BytesIO()
    builder().save(buffer)
    return buffer.getvalue()


@pytest.fixture
def app(tmp_path):
    return create_app(tmp_path)


def csrf_of(client, url="/admin"):
    return re.search(r'name="csrf" value="([0-9a-f]+)"', client.get(url).text).group(1)


@pytest.fixture
def admin(app):
    client = TestClient(app, client=("127.0.0.1", 5000))
    client.post("/admin/dang-nhap", data={"username": "admin", "password": PASSWORD})
    return client


def upload(admin, content, **extra):
    data = {"csrf": csrf_of(admin), "name": "Công văn", "block": "chinh_quyen", "doc_type": "Công văn", **extra}
    return admin.post("/admin/mau/moi", data=data, files={"file": ("mau.docx", content)}, follow_redirects=False)


def publish(admin, app, template_id):
    template = app.state.store.get_template(template_id)
    form = {"csrf": csrf_of(admin), "status": "active", "name": template["name"],
            "block": template["block"], "doc_type": template["doc_type"]}
    for f in template["fields"]:
        for key, item in [(f["name"], f)] + [(f"{f['name']}.{c['name']}", c) for c in f.get("columns", [])]:
            form[f"label__{key}"] = item["label"]
            form[f"type__{key}"] = item["type"]
            form[f"required__{key}"] = "on"
    return admin.post(f"/admin/mau/{template_id}", data=form)


def test_default_admin_is_seeded_once(app, tmp_path):
    seeded = app.state.store.get_admin()
    assert seeded["username"] == "admin"
    app.state.store.set_admin("admin", "da-doi")
    # Khởi động lại không đè mật khẩu đã đổi.
    assert create_app(tmp_path).state.store.get_admin()["password_hash"] == "da-doi"


def test_setup_page_is_gone(app):
    client = TestClient(app)
    assert "Đăng nhập quản trị" in client.get("/admin/dang-nhap").text
    assert client.post("/admin/thiet-lap", data={}).status_code == 404


def test_admin_pages_need_login_and_csrf(app, admin):
    stranger = TestClient(app, client=("192.168.1.50", 5000))
    response = stranger.get("/admin", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"] == "/admin/dang-nhap"
    assert admin.post("/admin/mau/1/xoa", data={}).status_code == 403


def test_login_is_locked_after_repeated_failures(app, admin):
    stranger = TestClient(app, client=("192.168.1.51", 5000))
    for _ in range(5):
        assert stranger.post("/admin/dang-nhap", data={"username": "admin", "password": "sai"}).status_code == 401
    assert stranger.post("/admin/dang-nhap", data={"username": "admin", "password": PASSWORD}).status_code == 429


def test_full_flow(app, admin):
    response = upload(admin, sample_bytes(samples.party_report), block="dang", doc_type="Báo cáo")
    assert response.status_code == 303
    template_id = int(response.headers["location"].rsplit("/", 1)[1])
    staff = TestClient(app, client=("192.168.1.60", 5000))
    assert staff.get(f"/mau/{template_id}").status_code == 404  # chưa đưa vào sử dụng

    assert publish(admin, app, template_id).status_code == 200
    assert "Công văn" in staff.get("/?khoi=dang").text
    assert f"/mau/{template_id}" not in staff.get("/?khoi=chinh_quyen").text
    assert "Thêm dòng" in staff.get(f"/mau/{template_id}").text

    bad = staff.post(f"/mau/{template_id}/tao", json={})
    assert bad.status_code == 422 and "noi_dung" in bad.json()["errors"]

    values = {f["name"]: "thử" for f in app.state.store.get_template(template_id)["fields"]}
    values["ngay_ban_hanh"] = "2026-12-08"
    values["noi_dung"] = {"ops": [{"insert": "Nội dung bí mật\n"}]}
    values["noi_nhan"] = {"ops": [{"insert": "- Lưu.\n"}]}
    values["bang_dang_vien"] = [{"ho_ten": "Lê Thị Hồng", "chuc_vu": "Đảng viên", "ngay_vao_dang": "2020-05-19"}]
    response = staff.post(f"/mau/{template_id}/tao", json=values)
    assert response.status_code == 200
    assert "filename*=UTF-8''" in response.headers["content-disposition"]
    doc = Document(io.BytesIO(response.content))
    assert "Nội dung bí mật" in [p.text for p in doc.paragraphs]
    assert [c.text for c in doc.tables[1].rows[1].cells] == ["1", "Lê Thị Hồng", "Đảng viên", "19/05/2020"]
    xml = zipfile.ZipFile(io.BytesIO(response.content)).read("word/document.xml").decode()
    assert "{{" not in xml

    # Máy chủ chỉ lưu mẫu, không lưu văn bản đã tạo.
    stored = list(app.state.store.data_dir.rglob("*.docx"))
    assert len(stored) == 1
    assert "bí mật".encode() not in app.state.store.db_path.read_bytes()


def test_upload_broken_template_is_rejected(app, admin):
    doc = Document()
    doc.add_paragraph("{{ho_ten}")
    buffer = io.BytesIO()
    doc.save(buffer)
    response = upload(admin, buffer.getvalue())
    assert response.status_code == 400 and "Ký hiệu hỏng" in response.text
    assert app.state.store.list_templates() == []


def test_hide_replace_delete_and_backup(app, admin, tmp_path):
    template_id = int(upload(admin, sample_bytes(samples.official_letter)).headers["location"].rsplit("/", 1)[1])
    publish(admin, app, template_id)
    token = csrf_of(admin)
    admin.post(f"/admin/mau/{template_id}/an-hien", data={"csrf": token})
    assert app.state.store.get_template(template_id)["status"] == "hidden"

    admin.post(
        f"/admin/mau/{template_id}/thay-file",
        data={"csrf": token},
        files={"file": ("moi.docx", sample_bytes(samples.official_letter))},
    )
    assert app.state.store.get_template(template_id)["configured"] == 0

    archive = app.state.store.backup(tmp_path / "sao-luu")
    names = zipfile.ZipFile(archive).namelist()
    assert "mi-an-lien.db" in names and any(n.startswith("templates/") for n in names)

    admin.post(f"/admin/mau/{template_id}/xoa", data={"csrf": token})
    assert app.state.store.list_templates() == []
    assert not list(app.state.store.templates_dir.iterdir())


def test_template_can_belong_to_several_areas(app, admin):
    store = app.state.store
    assert store.list_areas() == ["Kiểm tra giám sát", "Giáo dục chính trị", "Thi đua khen thưởng"]
    response = upload(
        admin, sample_bytes(samples.official_letter),
        areas=["Thi đua khen thưởng", "Giáo dục chính trị", "Mảng lạ"],
    )
    template_id = int(response.headers["location"].rsplit("/", 1)[1])
    assert store.get_template(template_id)["areas"] == ["Giáo dục chính trị", "Thi đua khen thưởng"]

    publish(admin, app, template_id)  # lưu mà không chọn ô nào → bỏ hết mảng
    assert store.get_template(template_id)["areas"] == []

    # Mảng cũ không nằm trong danh sách seed vẫn hiện để quản trị viên bỏ tick.
    store.update_template(template_id, areas=["Giáo dục chính trị", "Mảng cũ"])
    assert 'value="Mảng cũ" checked' in admin.get(f"/admin/mau/{template_id}").text

    staff = TestClient(app, client=("192.168.1.61", 5000))
    link = f'href="/mau/{template_id}"'
    for area in store.get_template(template_id)["areas"]:
        assert link in staff.get("/", params={"mang": area}).text
    # Mảng không có mẫu thì không hiện trong bộ lọc.
    assert "Kiểm tra giám sát" not in staff.get("/").text


def test_old_database_gets_areas_column(tmp_path):
    db = sqlite3.connect(tmp_path / "mi-an-lien.db")
    db.executescript(
        "CREATE TABLE templates (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, block TEXT, doc_type TEXT,"
        " note TEXT, status TEXT, configured INTEGER, filename TEXT, fields TEXT, updated_at TEXT);"
        "INSERT INTO templates VALUES (1, 'Cũ', 'dang', 'Báo cáo', '', 'active', 1, 'a.docx', '[]', '');"
    )
    db.close()
    store = create_app(tmp_path).state.store
    assert store.get_template(1)["areas"] == [] and store.get_template(1)["name"] == "Cũ"
