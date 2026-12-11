"""SQLite + thư mục file mẫu."""
import datetime as dt
import json
import os
import sqlite3
import uuid
import zipfile
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS admin (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    username TEXT NOT NULL,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS templates (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    block TEXT NOT NULL,
    doc_type TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'hidden',
    configured INTEGER NOT NULL DEFAULT 0,
    filename TEXT NOT NULL,
    fields TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    areas TEXT NOT NULL DEFAULT '[]'
);
CREATE TABLE IF NOT EXISTS areas (
    name TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS field_library (
    name TEXT PRIMARY KEY,
    config TEXT NOT NULL
);
"""


def _now() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Store:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.templates_dir = self.data_dir / "templates"
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "mi-an-lien.db"
        with self.connect() as db:
            db.executescript(SCHEMA)
            # Cơ sở dữ liệu tạo từ bản trước chưa có cột "mảng công tác".
            if "areas" not in {r["name"] for r in db.execute("PRAGMA table_info(templates)")}:
                db.execute("ALTER TABLE templates ADD COLUMN areas TEXT NOT NULL DEFAULT '[]'")

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.db_path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def secret_key(self) -> str:
        path = self.data_dir / "secret.key"
        if not path.exists():
            path.write_text(os.urandom(32).hex(), encoding="ascii")
        return path.read_text(encoding="ascii").strip()

    # --- Quản trị viên ---
    def get_admin(self):
        with self.connect() as db:
            return db.execute("SELECT * FROM admin WHERE id = 1").fetchone()

    def set_admin(self, username: str, password_hash: str):
        with self.connect() as db:
            db.execute(
                "INSERT INTO admin (id, username, password_hash) VALUES (1, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET username = excluded.username, "
                "password_hash = excluded.password_hash",
                (username, password_hash),
            )

    # --- Mảng công tác ---
    def list_areas(self) -> list[str]:
        with self.connect() as db:
            return [r["name"] for r in db.execute("SELECT name FROM areas ORDER BY rowid")]

    def seed_areas(self, names: list[str]):
        """Thêm các mảng còn thiếu; không xoá, không sửa mảng đang có."""
        with self.connect() as db:
            db.executemany("INSERT OR IGNORE INTO areas (name) VALUES (?)", [(n,) for n in names])

    # --- Mẫu ---
    @staticmethod
    def _row_to_template(row):
        if row is None:
            return None
        item = dict(row)
        item["fields"] = json.loads(item["fields"])
        item["areas"] = json.loads(item["areas"])
        return item

    def list_templates(self, only_active=False):
        sql = "SELECT * FROM templates"
        if only_active:
            sql += " WHERE status = 'active'"
        with self.connect() as db:
            rows = [self._row_to_template(r) for r in db.execute(sql)]
        return sorted(rows, key=lambda t: (t["block"], t["doc_type"].casefold(), t["name"].casefold()))

    def get_template(self, template_id: int):
        with self.connect() as db:
            row = db.execute("SELECT * FROM templates WHERE id = ?", (template_id,)).fetchone()
        return self._row_to_template(row)

    def read_file(self, template: dict) -> bytes:
        return (self.templates_dir / template["filename"]).read_bytes()

    def _write_file(self, content: bytes) -> str:
        filename = f"{uuid.uuid4().hex}.docx"
        (self.templates_dir / filename).write_bytes(content)
        return filename

    def add_template(self, *, name, block, doc_type, note, content: bytes, fields: list, areas=()) -> int:
        filename = self._write_file(content)
        with self.connect() as db:
            cursor = db.execute(
                "INSERT INTO templates (name, block, doc_type, note, filename, fields, areas, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (name, block, doc_type, note, filename, json.dumps(fields, ensure_ascii=False),
                 json.dumps(list(areas), ensure_ascii=False), _now()),
            )
            return cursor.lastrowid

    def update_template(self, template_id: int, **values):
        allowed = {"name", "block", "doc_type", "note", "status", "configured", "filename", "fields", "areas"}
        values = {k: v for k, v in values.items() if k in allowed}
        for key in ("fields", "areas"):
            if key in values:
                values[key] = json.dumps(values[key], ensure_ascii=False)
        values["updated_at"] = _now()
        assignments = ", ".join(f"{k} = ?" for k in values)
        with self.connect() as db:
            db.execute(f"UPDATE templates SET {assignments} WHERE id = ?", (*values.values(), template_id))

    def replace_file(self, template: dict, content: bytes, fields: list):
        filename = self._write_file(content)
        self.update_template(template["id"], filename=filename, fields=fields, configured=0, status="hidden")
        (self.templates_dir / template["filename"]).unlink(missing_ok=True)

    def delete_template(self, template: dict):
        with self.connect() as db:
            db.execute("DELETE FROM templates WHERE id = ?", (template["id"],))
        (self.templates_dir / template["filename"]).unlink(missing_ok=True)

    # --- Thư viện trường dùng chung ---
    def field_library(self) -> dict:
        with self.connect() as db:
            return {r["name"]: json.loads(r["config"]) for r in db.execute("SELECT * FROM field_library")}

    def save_to_library(self, entries: dict):
        with self.connect() as db:
            db.executemany(
                "INSERT INTO field_library (name, config) VALUES (?, ?) "
                "ON CONFLICT(name) DO UPDATE SET config = excluded.config",
                [(n, json.dumps(c, ensure_ascii=False)) for n, c in entries.items()],
            )

    # --- Sao lưu ---
    def backup(self, target_dir: Path) -> Path:
        """Nén CSDL (bản chụp nhất quán) + toàn bộ file mẫu vào một file .zip."""
        target_dir = Path(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        target = target_dir / f"mi-an-lien-{stamp}.zip"
        snapshot = target_dir / f".snapshot-{stamp}.db"
        source, copy_db = sqlite3.connect(self.db_path), sqlite3.connect(snapshot)
        try:
            source.backup(copy_db)
        finally:
            source.close()
            copy_db.close()
        try:
            with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.write(snapshot, self.db_path.name)
                for path in self.templates_dir.glob("*.docx"):
                    zf.write(path, f"templates/{path.name}")
        finally:
            snapshot.unlink()
        return target
