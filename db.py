# -*- coding: utf-8 -*-
"""
لایه‌ی داده و منطق کسب‌وکار سامانه‌ی مدیریت تولید و انبار نوشیدنی (WMS).

پایگاه داده: SQLite محلی در فایل wms.db کنار برنامه.
تمام محاسبات «مشتق‌شده» (موجودی فعلی، وضعیت کیفی بچ، باقیمانده‌ی بچ و ...)
در زمان اجرا از روی رکوردهای خام محاسبه می‌شوند تا همیشه با هم سازگار بمانند.
"""
from __future__ import annotations

import os
import shutil
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any, Iterable, Optional

# ---------------------------------------------------------------------------
# مسیر پایگاه داده
# ---------------------------------------------------------------------------

APP_DIR_NAME = "WMS"


def _default_data_dir() -> str:
    """پوشه‌ی داده: کنار فایل اجرایی (در حالت frozen) یا کنار db.py."""
    if getattr(__import__("sys"), "frozen", False):
        base = os.path.dirname(os.path.abspath(__import__("sys").executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return base


DATA_DIR = _default_data_dir()
DB_PATH = os.path.join(DATA_DIR, "wms.db")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")

# ---------------------------------------------------------------------------
# ثابت‌های دامنه
# ---------------------------------------------------------------------------

QC_APPROVED = "تأیید شده"
QC_QUARANTINE = "قرنطینه"
QC_REJECTED = "رد شده"
QC_PENDING = "در انتظار بازرسی"

QC_RESULTS = [QC_APPROVED, QC_QUARANTINE, QC_REJECTED]

STAGE_PRODUCTION = "تولید"
STAGE_LOADING = "بارگیری"
STAGE_WAREHOUSE = "انبار"
SCRAP_STAGES = [STAGE_PRODUCTION, STAGE_LOADING, STAGE_WAREHOUSE]

CAN_TYPE_CAN = "قوطی خالی"
CAN_TYPE_LID = "سرپوش"
CAN_TYPES = [CAN_TYPE_CAN, CAN_TYPE_LID]

CAN_CONDITION_GOOD = "سالم"
CAN_CONDITION_DAMAGED = "آسیب‌دیده"
CAN_CONDITION_QUARANTINE = "قرنطینه"
CAN_CONDITIONS = [CAN_CONDITION_GOOD, CAN_CONDITION_DAMAGED, CAN_CONDITION_QUARANTINE]

SHIFTS = ["صبح", "عصر", "شب"]
UNITS = ["عدد", "کارتن", "لیتر", "کیلوگرم", "بسته"]

STOCK_OK = "موجود"
STOCK_LOW = "کمبود"
STOCK_OUT = "تمام‌شده"

# جدول مپینگ نام جدول -> (نام فارسی، ستون‌های قابل ویرایش)
# ---------------------------------------------------------------------------


class ValidationError(Exception):
    """خطای اعتبارسنجی کسب‌وکار — پیام فارسی."""

    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message)
        self.message = message
        self.field = field


class NotFoundError(Exception):
    pass


# ---------------------------------------------------------------------------
# اتصال و طرح جداول
# ---------------------------------------------------------------------------

SCHEMA = """
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);

CREATE TABLE IF NOT EXISTS products (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    code              TEXT NOT NULL UNIQUE,
    name              TEXT NOT NULL,
    unit              TEXT NOT NULL DEFAULT 'عدد',
    opening_balance   REAL NOT NULL DEFAULT 0,
    min_stock         REAL NOT NULL DEFAULT 0,
    notes             TEXT DEFAULT '',
    created_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS productions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_no      TEXT NOT NULL UNIQUE,
    date          TEXT NOT NULL,
    product_id    INTEGER NOT NULL REFERENCES products(id),
    line          TEXT DEFAULT '',
    shift         TEXT DEFAULT '',
    supervisor    TEXT DEFAULT '',
    quantity      REAL NOT NULL DEFAULT 0,
    duration_h    REAL NOT NULL DEFAULT 0,
    notes         TEXT DEFAULT '',
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS inspections (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    date              TEXT NOT NULL,
    batch_id          INTEGER NOT NULL REFERENCES productions(id) ON DELETE CASCADE,
    inspector         TEXT DEFAULT '',
    result            TEXT NOT NULL,
    reason            TEXT DEFAULT '',
    corrective_action TEXT DEFAULT '',
    recheck_date      TEXT DEFAULT '',
    created_at        TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS scraps (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    date        TEXT NOT NULL,
    stage       TEXT NOT NULL,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    batch_id    INTEGER REFERENCES productions(id) ON DELETE SET NULL,
    quantity    REAL NOT NULL DEFAULT 0,
    reason      TEXT DEFAULT '',
    responsible TEXT DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS loadings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    date            TEXT NOT NULL,
    batch_id        INTEGER NOT NULL REFERENCES productions(id),
    destination     TEXT DEFAULT '',
    customer        TEXT DEFAULT '',
    vehicle_no      TEXT DEFAULT '',
    driver          TEXT DEFAULT '',
    quantity        REAL NOT NULL DEFAULT 0,
    loading_supervisor TEXT DEFAULT '',
    authorized_by   TEXT DEFAULT '',
    delivery_ref    TEXT DEFAULT '',
    created_at      TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cans (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    item_type   TEXT NOT NULL DEFAULT 'قوطی خالی',
    brand       TEXT DEFAULT '',
    size        TEXT DEFAULT '',
    unit        TEXT NOT NULL DEFAULT 'عدد',
    supplier    TEXT DEFAULT '',
    min_stock   REAL NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS can_receipts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date         TEXT NOT NULL,
    can_id       INTEGER NOT NULL REFERENCES cans(id) ON DELETE CASCADE,
    supplier     TEXT DEFAULT '',
    invoice_no   TEXT DEFAULT '',
    lot_no       TEXT DEFAULT '',
    quantity     REAL NOT NULL DEFAULT 0,
    condition    TEXT NOT NULL DEFAULT 'سالم',
    receiver     TEXT DEFAULT '',
    notes        TEXT DEFAULT '',
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@dataclass
class DB:
    """نقطه‌ی دسترسی به پایگاه داده. یک نمونه در کل برنامه کافی است."""

    path: str = DB_PATH
    backup_dir: str = BACKUP_DIR

    # -- اتصال -------------------------------------------------------------
    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def session(self):
        conn = self.connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init(self) -> None:
        """ساخت جداول در صورت نبود. اگر دیتابیس قبلی باشد، دست نمی‌خورد."""
        os.makedirs(os.path.dirname(os.path.abspath(self.path)) or ".", exist_ok=True)
        with self.session() as c:
            c.executescript(SCHEMA)
            c.execute(
                "INSERT OR IGNORE INTO settings(key,value) VALUES('schema_version','1')"
            )

    # -- پشتیبان‌گیری -----------------------------------------------------
    def backup(self, tag: str = "auto") -> Optional[str]:
        """کپی فیزیکی فایل دیتابیس در پوشه‌ی backups با مهر زمانی."""
        if not os.path.exists(self.path):
            return None
        os.makedirs(self.backup_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = os.path.join(self.backup_dir, f"wms_{tag}_{stamp}.db")
        shutil.copy2(self.path, target)
        # فقط ۳۰ نسخه‌ی آخر را نگه می‌داریم
        files = sorted(
            (f for f in os.listdir(self.backup_dir) if f.endswith(".db")),
            key=lambda f: os.path.getmtime(os.path.join(self.backup_dir, f)),
            reverse=True,
        )
        for old in files[30:]:
            try:
                os.remove(os.path.join(self.backup_dir, old))
            except OSError:
                pass
        return target

    def list_backups(self) -> list[dict]:
        if not os.path.isdir(self.backup_dir):
            return []
        out = []
        for f in sorted(os.listdir(self.backup_dir), reverse=True):
            if not f.endswith(".db"):
                continue
            p = os.path.join(self.backup_dir, f)
            out.append(
                {"name": f, "path": p, "size_kb": round(os.path.getsize(p) / 1024, 1),
                 "mtime": datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d %H:%M")}
            )
        return out

    # -- تنظیمات -----------------------------------------------------------
    def get_setting(self, key: str, default: str = "") -> str:
        with self.session() as c:
            row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return row["value"] if row else default

    def set_setting(self, key: str, value: str) -> None:
        with self.session() as c:
            c.execute(
                "INSERT INTO settings(key,value) VALUES(?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    # =====================================================================
    # محصولات (کالاها)
    # =====================================================================
    def list_products(self, search: str = "") -> list[dict]:
        q = """SELECT id, code, name, unit, opening_balance, min_stock, notes
               FROM products ORDER BY code"""
        with self.session() as c:
            rows = c.execute(q).fetchall()
        items = [dict(r) for r in rows]
        if search:
            s = search.strip().lower()
            items = [i for i in items
                     if s in i["code"].lower() or s in i["name"].lower()
                     or s in (i["notes"] or "").lower()]
        return items

    def get_product(self, pid: int) -> dict:
        with self.session() as c:
            row = c.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if not row:
            raise NotFoundError("کالا یافت نشد.")
        return dict(row)

    def save_product(self, data: dict, pid: Optional[int] = None) -> int:
        code = (data.get("code") or "").strip()
        name = (data.get("name") or "").strip()
        if not code:
            raise ValidationError("کد کالا الزامی است.", "code")
        if not name:
            raise ValidationError("نام کالا الزامی است.", "name")
        try:
            opening = float(data.get("opening_balance") or 0)
            min_stock = float(data.get("min_stock") or 0)
        except (TypeError, ValueError):
            raise ValidationError("مقادیر عددی نامعتبر است.", "opening_balance")
        if opening < 0:
            raise ValidationError("موجودی اول دوره نمی‌تواند منفی باشد.", "opening_balance")
        if min_stock < 0:
            raise ValidationError("حداقل موجودی نمی‌تواند منفی باشد.", "min_stock")
        unit = (data.get("unit") or "عدد").strip()
        notes = (data.get("notes") or "").strip()

        with self.session() as c:
            dup = c.execute("SELECT id FROM products WHERE code=? AND id<>?", (code, pid or -1)).fetchone()
            if dup:
                raise ValidationError("این کد کالا قبلاً ثبت شده است.", "code")
            if pid:
                c.execute(
                    "UPDATE products SET code=?, name=?, unit=?, opening_balance=?, min_stock=?, notes=? WHERE id=?",
                    (code, name, unit, opening, min_stock, notes, pid),
                )
                return pid
            cur = c.execute(
                "INSERT INTO products(code,name,unit,opening_balance,min_stock,notes) VALUES(?,?,?,?,?,?)",
                (code, name, unit, opening, min_stock, notes),
            )
            return int(cur.lastrowid)

    def delete_product(self, pid: int) -> None:
        with self.session() as c:
            used = c.execute(
                "SELECT (SELECT COUNT(*) FROM productions WHERE product_id=?) + "
                "(SELECT COUNT(*) FROM scraps WHERE product_id=?) AS n",
                (pid, pid),
            ).fetchone()["n"]
            if used:
                raise ValidationError("این کالا در اسناد تولید یا ضایعات استفاده شده و قابل حذف نیست.")
            c.execute("DELETE FROM products WHERE id=?", (pid,))

    # =====================================================================
    # تولید (بچ)
    # =====================================================================
    def _next_batch_no(self, c: sqlite3.Connection) -> str:
        row = c.execute("SELECT COALESCE(MAX(CAST(substr(batch_no,5) AS INTEGER)),0)+1 AS n "
                        "FROM productions WHERE batch_no LIKE 'PRD-%'").fetchone()
        return f"PRD-{int(row['n']):06d}"

    def list_productions(self, search: str = "") -> list[dict]:
        with self.session() as c:
            rows = c.execute(
                """SELECT p.*, pr.code AS product_code, pr.name AS product_name, pr.unit AS unit
                   FROM productions p JOIN products pr ON pr.id = p.product_id
                   ORDER BY date DESC, p.id DESC"""
            ).fetchall()
        items = [dict(r) for r in rows]
        if search:
            s = search.strip().lower()
            items = [i for i in items if s in i["batch_no"].lower()
                     or s in i["product_code"].lower() or s in i["product_name"].lower()
                     or s in (i["supervisor"] or "").lower()]
        return items

    def get_production(self, batch_id: int) -> dict:
        with self.session() as c:
            row = c.execute("SELECT * FROM productions WHERE id=?", (batch_id,)).fetchone()
        if not row:
            raise NotFoundError("بچ تولید یافت نشد.")
        return dict(row)

    def get_production_by_no(self, batch_no: str) -> dict:
        with self.session() as c:
            row = c.execute("SELECT * FROM productions WHERE batch_no=?", (batch_no,)).fetchone()
        if not row:
            raise NotFoundError("بچ تولید یافت نشد.")
        return dict(row)

    def save_production(self, data: dict, batch_id: Optional[int] = None) -> int:
        if not data.get("date"):
            raise ValidationError("تاریخ تولید الزامی است.", "date")
        if not data.get("product_id"):
            raise ValidationError("کد محصول را انتخاب کنید.", "product_id")
        try:
            qty = float(data.get("quantity") or 0)
            dur = float(data.get("duration_h") or 0)
        except (TypeError, ValueError):
            raise ValidationError("مقدار تولید نامعتبر است.", "quantity")
        if qty <= 0:
            raise ValidationError("مقدار تولید باید بزرگ‌تر از صفر باشد.", "quantity")
        if dur < 0:
            raise ValidationError("مدت تولید نمی‌تواند منفی باشد.", "duration_h")

        with self.session() as c:
            if batch_id:
                old = c.execute("SELECT * FROM productions WHERE id=?", (batch_id,)).fetchone()
                if not old:
                    raise NotFoundError("بچ تولید یافت نشد.")
                loaded = c.execute("SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE batch_id=?",
                                   (batch_id,)).fetchone()["q"]
                if qty < loaded:
                    raise ValidationError(
                        f"مقدار تولید نمی‌تواند کمتر از مقدار بارگیری‌شده ({loaded:g}) باشد.", "quantity")
                c.execute(
                    """UPDATE productions SET date=?, product_id=?, line=?, shift=?, supervisor=?,
                       quantity=?, duration_h=?, notes=? WHERE id=?""",
                    (data["date"], data["product_id"], data.get("line", ""), data.get("shift", ""),
                     data.get("supervisor", ""), qty, dur, data.get("notes", ""), batch_id),
                )
                return batch_id
            batch_no = self._next_batch_no(c)
            cur = c.execute(
                """INSERT INTO productions(batch_no,date,product_id,line,shift,supervisor,quantity,duration_h,notes)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (batch_no, data["date"], data["product_id"], data.get("line", ""), data.get("shift", ""),
                 data.get("supervisor", ""), qty, dur, data.get("notes", "")),
            )
            return int(cur.lastrowid)

    def delete_production(self, batch_id: int) -> None:
        with self.session() as c:
            n = c.execute("SELECT COUNT(*) AS n FROM loadings WHERE batch_id=?", (batch_id,)).fetchone()["n"]
            if n:
                raise ValidationError("برای این بچ بارگیری ثبت شده و قابل حذف نیست.")
            c.execute("DELETE FROM inspections WHERE batch_id=?", (batch_id,))
            c.execute("DELETE FROM productions WHERE id=?", (batch_id,))

    def latest_inspection(self, c: sqlite3.Connection, batch_id: int) -> Optional[sqlite3.Row]:
        return c.execute(
            "SELECT * FROM inspections WHERE batch_id=? ORDER BY date DESC, id DESC LIMIT 1",
            (batch_id,),
        ).fetchone()

    def batch_qc_status(self, batch_id: int) -> str:
        with self.session() as c:
            row = self.latest_inspection(c, batch_id)
        return row["result"] if row else QC_PENDING

    def batch_effective_scrap(self, batch_id: int) -> float:
        with self.session() as c:
            row = c.execute(
                "SELECT COALESCE(SUM(quantity),0) AS q FROM scraps WHERE batch_id=? AND stage IN (?,?)",
                (batch_id, STAGE_LOADING, STAGE_WAREHOUSE),
            ).fetchone()
        return float(row["q"])

    def batch_loaded(self, batch_id: int) -> float:
        with self.session() as c:
            row = c.execute("SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE batch_id=?",
                            (batch_id,)).fetchone()
        return float(row["q"])

    def batch_remaining(self, batch_id: int) -> Optional[float]:
        """موجودی باقیمانده‌ی بچ — فقط اگر بچ «تأیید شده» باشد، وگرنه None."""
        with self.session() as c:
            prow = c.execute("SELECT * FROM productions WHERE id=?", (batch_id,)).fetchone()
            if not prow:
                return None
            insp = self.latest_inspection(c, batch_id)
            if not insp or insp["result"] != QC_APPROVED:
                return None
            loaded = c.execute("SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE batch_id=?",
                               (batch_id,)).fetchone()["q"]
            scrap = c.execute(
                "SELECT COALESCE(SUM(quantity),0) AS q FROM scraps WHERE batch_id=? AND stage IN (?,?)",
                (batch_id, STAGE_LOADING, STAGE_WAREHOUSE),
            ).fetchone()["q"]
            return float(prow["quantity"]) - float(loaded) - float(scrap)

    def productions_enriched(self, search: str = "") -> list[dict]:
        """لیست تولید با ستون‌های محاسبه‌شده: وضعیت کیفی، ضایعات مؤثر، بارگیری، باقیمانده."""
        rows = self.list_productions(search)
        for r in rows:
            bid = r["id"]
            with self.session() as c:
                insp = self.latest_inspection(c, bid)
                loaded = c.execute("SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE batch_id=?",
                                   (bid,)).fetchone()["q"]
                scrap = c.execute(
                    "SELECT COALESCE(SUM(quantity),0) AS q FROM scraps WHERE batch_id=? AND stage IN (?,?)",
                    (bid, STAGE_LOADING, STAGE_WAREHOUSE),
                ).fetchone()["q"]
            r["qc_status"] = insp["result"] if insp else QC_PENDING
            r["loaded"] = float(loaded)
            r["effective_scrap"] = float(scrap)
            r["remaining"] = (float(r["quantity"]) - float(loaded) - float(scrap)
                              if r["qc_status"] == QC_APPROVED else None)
        return rows

    def approved_batches(self) -> list[dict]:
        """بچ‌های تأییدشده با باقیمانده — برای کمبوی بارگیری."""
        out = []
        for p in self.productions_enriched():
            if p["qc_status"] == QC_APPROVED and (p["remaining"] or 0) > 0:
                out.append(p)
        return out

    # =====================================================================
    # کنترل کیفی
    # =====================================================================
    def list_inspections(self, search: str = "") -> list[dict]:
        with self.session() as c:
            rows = c.execute(
                """SELECT i.*, p.batch_no, p.date AS production_date, pr.name AS product_name,
                          pr.code AS product_code
                   FROM inspections i
                   JOIN productions p ON p.id = i.batch_id
                   JOIN products pr ON pr.id = p.product_id
                   ORDER BY i.date DESC, i.id DESC"""
            ).fetchall()
        items = [dict(r) for r in rows]
        if search:
            s = search.strip().lower()
            items = [i for i in items if s in i["batch_no"].lower()
                     or s in (i["inspector"] or "").lower() or s in i["result"]
                     or s in (i["reason"] or "").lower()]
        return items

    def save_inspection(self, data: dict, insp_id: Optional[int] = None) -> int:
        if not data.get("date"):
            raise ValidationError("تاریخ بازرسی الزامی است.", "date")
        if not data.get("batch_id"):
            raise ValidationError("شماره بچ را انتخاب کنید.", "batch_id")
        result = data.get("result")
        if result not in QC_RESULTS:
            raise ValidationError("نتیجه‌ی بازرسی را انتخاب کنید.", "result")
        if result != QC_APPROVED and not (data.get("reason") or "").strip():
            raise ValidationError("برای نتیجه‌ی غیر از «تأیید شده»، دلیل الزامی است.", "reason")
        recheck = (data.get("recheck_date") or "").strip()
        if result == QC_QUARANTINE and recheck and recheck < data["date"]:
            raise ValidationError("تاریخ بازبینی مجدد نمی‌تواند قبل از تاریخ بازرسی باشد.", "recheck_date")

        with self.session() as c:
            if insp_id:
                c.execute(
                    """UPDATE inspections SET date=?, batch_id=?, inspector=?, result=?, reason=?,
                       corrective_action=?, recheck_date=? WHERE id=?""",
                    (data["date"], data["batch_id"], data.get("inspector", ""), result,
                     data.get("reason", ""), data.get("corrective_action", ""), recheck, insp_id),
                )
                return insp_id
            cur = c.execute(
                """INSERT INTO inspections(date,batch_id,inspector,result,reason,corrective_action,recheck_date)
                   VALUES(?,?,?,?,?,?,?)""",
                (data["date"], data["batch_id"], data.get("inspector", ""), result,
                 data.get("reason", ""), data.get("corrective_action", ""), recheck),
            )
            return int(cur.lastrowid)

    def delete_inspection(self, insp_id: int) -> None:
        with self.session() as c:
            c.execute("DELETE FROM inspections WHERE id=?", (insp_id,))

    # =====================================================================
    # ضایعات
    # =====================================================================
    def list_scraps(self, search: str = "") -> list[dict]:
        with self.session() as c:
            rows = c.execute(
                """SELECT s.*, pr.code AS product_code, pr.name AS product_name, pr.unit AS unit,
                          p.batch_no AS batch_no
                   FROM scraps s
                   JOIN products pr ON pr.id = s.product_id
                   LEFT JOIN productions p ON p.id = s.batch_id
                   ORDER BY s.date DESC, s.id DESC"""
            ).fetchall()
        items = [dict(r) for r in rows]
        for i in items:
            i["affects_stock"] = i["stage"] in (STAGE_LOADING, STAGE_WAREHOUSE)
        if search:
            s = search.strip().lower()
            items = [i for i in items if s in i["product_code"].lower()
                     or s in i["product_name"].lower() or s in i["stage"]
                     or s in (i["reason"] or "").lower() or s in (i["responsible"] or "").lower()
                     or s in (i["batch_no"] or "").lower()]
        return items

    def save_scrap(self, data: dict, scrap_id: Optional[int] = None) -> int:
        if not data.get("date"):
            raise ValidationError("تاریخ ضایعات الزامی است.", "date")
        if data.get("stage") not in SCRAP_STAGES:
            raise ValidationError("مرحله‌ی وقوع ضایعات را انتخاب کنید.", "stage")
        if not data.get("product_id"):
            raise ValidationError("کد کالا را انتخاب کنید.", "product_id")
        try:
            qty = float(data.get("quantity") or 0)
        except (TypeError, ValueError):
            raise ValidationError("مقدار ضایعات نامعتبر است.", "quantity")
        if qty <= 0:
            raise ValidationError("مقدار ضایعات باید بزرگ‌تر از صفر باشد.", "quantity")
        if not (data.get("reason") or "").strip():
            raise ValidationError("دلیل ضایعات الزامی است.", "reason")

        # اگر بچ انتخاب شده، کالای بچ باید با کالای ضایعات یکی باشد
        batch_id = data.get("batch_id") or None
        if batch_id:
            with self.session() as c:
                b = c.execute("SELECT product_id FROM productions WHERE id=?", (batch_id,)).fetchone()
            if not b:
                raise ValidationError("بچ انتخابی یافت نشد.", "batch_id")
            if int(b["product_id"]) != int(data["product_id"]):
                raise ValidationError("بچ انتخابی متعلق به این کالا نیست.", "batch_id")

        with self.session() as c:
            if scrap_id:
                c.execute(
                    """UPDATE scraps SET date=?, stage=?, product_id=?, batch_id=?, quantity=?, reason=?,
                       responsible=? WHERE id=?""",
                    (data["date"], data["stage"], data["product_id"], batch_id, qty,
                     data.get("reason", ""), data.get("responsible", ""), scrap_id),
                )
                return scrap_id
            cur = c.execute(
                """INSERT INTO scraps(date,stage,product_id,batch_id,quantity,reason,responsible)
                   VALUES(?,?,?,?,?,?,?)""",
                (data["date"], data["stage"], data["product_id"], batch_id, qty,
                 data.get("reason", ""), data.get("responsible", "")),
            )
            return int(cur.lastrowid)

    def delete_scrap(self, scrap_id: int) -> None:
        with self.session() as c:
            c.execute("DELETE FROM scraps WHERE id=?", (scrap_id,))

    # =====================================================================
    # بارگیری
    # =====================================================================
    def list_loadings(self, search: str = "") -> list[dict]:
        with self.session() as c:
            rows = c.execute(
                """SELECT l.*, p.batch_no, pr.code AS product_code, pr.name AS product_name, pr.unit AS unit
                   FROM loadings l
                   JOIN productions p ON p.id = l.batch_id
                   JOIN products pr ON pr.id = p.product_id
                   ORDER BY l.date DESC, l.id DESC"""
            ).fetchall()
        items = [dict(r) for r in rows]
        if search:
            s = search.strip().lower()
            items = [i for i in items if s in i["batch_no"].lower()
                     or s in (i["customer"] or "").lower()
                     or s in (i["destination"] or "").lower()
                     or s in (i["vehicle_no"] or "").lower()
                     or s in (i["driver"] or "").lower()
                     or s in (i["delivery_ref"] or "").lower()]
        return items

    def validate_loading(self, batch_id: int, qty: float, loading_id: Optional[int] = None) -> float:
        """اعتبارسنجی بارگیری؛ مقدار باقیمانده‌ی معتبر را برمی‌گرداند یا ValidationError می‌دهد."""
        with self.session() as c:
            prow = c.execute("SELECT * FROM productions WHERE id=?", (batch_id,)).fetchone()
            if not prow:
                raise ValidationError("بچ تولید یافت نشد.", "batch_id")
            insp = self.latest_inspection(c, batch_id)
            if not insp or insp["result"] != QC_APPROVED:
                status = insp["result"] if insp else QC_PENDING
                raise ValidationError(
                    f"بارگیری از این بچ مجاز نیست؛ وضعیت کیفی بچ «{status}» است. "
                    "ابتدا باید بچ توسط کنترل کیفی تأیید شود.", "batch_id")
            loaded = c.execute(
                "SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE batch_id=? AND id<>?",
                (batch_id, loading_id or -1)).fetchone()["q"]
            scrap = c.execute(
                "SELECT COALESCE(SUM(quantity),0) AS q FROM scraps WHERE batch_id=? AND stage IN (?,?)",
                (batch_id, STAGE_LOADING, STAGE_WAREHOUSE)).fetchone()["q"]
            remaining = float(prow["quantity"]) - float(loaded) - float(scrap)
        if qty > remaining + 1e-9:
            raise ValidationError(
                f"مقدار بارگیری ({qty:g}) بیش از باقیمانده‌ی بچ است. "
                f"موجودی باقیمانده‌ی این بچ دقیقاً {remaining:g} است.", "quantity")
        return remaining

    def save_loading(self, data: dict, loading_id: Optional[int] = None) -> int:
        if not data.get("date"):
            raise ValidationError("تاریخ بارگیری الزامی است.", "date")
        if not data.get("batch_id"):
            raise ValidationError("شماره بچ را انتخاب کنید.", "batch_id")
        try:
            qty = float(data.get("quantity") or 0)
        except (TypeError, ValueError):
            raise ValidationError("مقدار بارگیری نامعتبر است.", "quantity")
        if qty <= 0:
            raise ValidationError("مقدار بارگیری باید بزرگ‌تر از صفر باشد.", "quantity")
        if not (data.get("customer") or "").strip():
            raise ValidationError("نام مشتری الزامی است.", "customer")

        self.validate_loading(int(data["batch_id"]), qty, loading_id)

        with self.session() as c:
            if loading_id:
                c.execute(
                    """UPDATE loadings SET date=?, batch_id=?, destination=?, customer=?, vehicle_no=?,
                       driver=?, quantity=?, loading_supervisor=?, authorized_by=?, delivery_ref=?
                       WHERE id=?""",
                    (data["date"], data["batch_id"], data.get("destination", ""), data.get("customer", ""),
                     data.get("vehicle_no", ""), data.get("driver", ""), qty,
                     data.get("loading_supervisor", ""), data.get("authorized_by", ""),
                     data.get("delivery_ref", ""), loading_id),
                )
                return loading_id
            cur = c.execute(
                """INSERT INTO loadings(date,batch_id,destination,customer,vehicle_no,driver,quantity,
                   loading_supervisor,authorized_by,delivery_ref) VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (data["date"], data["batch_id"], data.get("destination", ""), data.get("customer", ""),
                 data.get("vehicle_no", ""), data.get("driver", ""), qty,
                 data.get("loading_supervisor", ""), data.get("authorized_by", ""),
                 data.get("delivery_ref", "")),
            )
            return int(cur.lastrowid)

    def delete_loading(self, loading_id: int) -> None:
        with self.session() as c:
            c.execute("DELETE FROM loadings WHERE id=?", (loading_id,))

    # =====================================================================
    # قوطی / سرپوش
    # =====================================================================
    def list_cans(self, search: str = "") -> list[dict]:
        with self.session() as c:
            rows = c.execute(
                """SELECT c.*, COALESCE((SELECT SUM(r.quantity) FROM can_receipts r
                       WHERE r.can_id=c.id AND r.condition='سالم'),0) AS stock
                   FROM cans c ORDER BY c.code"""
            ).fetchall()
        items = [dict(r) for r in rows]
        if search:
            s = search.strip().lower()
            items = [i for i in items if s in i["code"].lower() or s in i["name"].lower()
                     or s in (i["brand"] or "").lower() or s in (i["supplier"] or "").lower()
                     or s in i["item_type"]]
        for i in items:
            st = float(i["stock"] or 0)
            mn = float(i["min_stock"] or 0)
            i["status"] = STOCK_OUT if st <= 0 else (STOCK_LOW if st < mn else STOCK_OK)
        return items

    def get_can(self, cid: int) -> dict:
        with self.session() as c:
            row = c.execute("SELECT * FROM cans WHERE id=?", (cid,)).fetchone()
        if not row:
            raise NotFoundError("قلم یافت نشد.")
        return dict(row)

    def save_can(self, data: dict, cid: Optional[int] = None) -> int:
        code = (data.get("code") or "").strip()
        name = (data.get("name") or "").strip()
        if not code:
            raise ValidationError("کد قلم الزامی است.", "code")
        if not name:
            raise ValidationError("نام قلم الزامی است.", "name")
        if data.get("item_type") not in CAN_TYPES:
            raise ValidationError("نوع قلم را انتخاب کنید.", "item_type")
        try:
            min_stock = float(data.get("min_stock") or 0)
        except (TypeError, ValueError):
            raise ValidationError("حداقل موجودی نامعتبر است.", "min_stock")
        if min_stock < 0:
            raise ValidationError("حداقل موجودی نمی‌تواند منفی باشد.", "min_stock")
        with self.session() as c:
            dup = c.execute("SELECT id FROM cans WHERE code=? AND id<>?", (code, cid or -1)).fetchone()
            if dup:
                raise ValidationError("این کد قلم قبلاً ثبت شده است.", "code")
            if cid:
                c.execute(
                    """UPDATE cans SET code=?, name=?, item_type=?, brand=?, size=?, unit=?,
                       supplier=?, min_stock=? WHERE id=?""",
                    (code, name, data["item_type"], data.get("brand", ""), data.get("size", ""),
                     data.get("unit", "عدد"), data.get("supplier", ""), min_stock, cid),
                )
                return cid
            cur = c.execute(
                """INSERT INTO cans(code,name,item_type,brand,size,unit,supplier,min_stock)
                   VALUES(?,?,?,?,?,?,?,?)""",
                (code, name, data["item_type"], data.get("brand", ""), data.get("size", ""),
                 data.get("unit", "عدد"), data.get("supplier", ""), min_stock),
            )
            return int(cur.lastrowid)

    def delete_can(self, cid: int) -> None:
        with self.session() as c:
            n = c.execute("SELECT COUNT(*) AS n FROM can_receipts WHERE can_id=?", (cid,)).fetchone()["n"]
            if n:
                raise ValidationError("برای این قلم دریافت ثبت شده و قابل حذف نیست.")
            c.execute("DELETE FROM cans WHERE id=?", (cid,))

    def list_can_receipts(self, search: str = "") -> list[dict]:
        with self.session() as c:
            rows = c.execute(
                """SELECT r.*, c.code AS can_code, c.name AS can_name, c.unit AS unit
                   FROM can_receipts r JOIN cans c ON c.id = r.can_id
                   ORDER BY r.date DESC, r.id DESC"""
            ).fetchall()
        items = [dict(r) for r in rows]
        if search:
            s = search.strip().lower()
            items = [i for i in items if s in i["can_code"].lower() or s in i["can_name"].lower()
                     or s in (i["supplier"] or "").lower() or s in (i["invoice_no"] or "").lower()
                     or s in (i["lot_no"] or "").lower()]
        return items

    def save_can_receipt(self, data: dict, rid: Optional[int] = None) -> int:
        if not data.get("date"):
            raise ValidationError("تاریخ دریافت الزامی است.", "date")
        if not data.get("can_id"):
            raise ValidationError("کد قلم را انتخاب کنید.", "can_id")
        try:
            qty = float(data.get("quantity") or 0)
        except (TypeError, ValueError):
            raise ValidationError("مقدار دریافت نامعتبر است.", "quantity")
        if qty <= 0:
            raise ValidationError("مقدار دریافت باید بزرگ‌تر از صفر باشد.", "quantity")
        if data.get("condition") not in CAN_CONDITIONS:
            raise ValidationError("وضعیت کیفی را انتخاب کنید.", "condition")
        with self.session() as c:
            if rid:
                c.execute(
                    """UPDATE can_receipts SET date=?, can_id=?, supplier=?, invoice_no=?, lot_no=?,
                       quantity=?, condition=?, receiver=?, notes=? WHERE id=?""",
                    (data["date"], data["can_id"], data.get("supplier", ""), data.get("invoice_no", ""),
                     data.get("lot_no", ""), qty, data["condition"], data.get("receiver", ""),
                     data.get("notes", ""), rid),
                )
                return rid
            cur = c.execute(
                """INSERT INTO can_receipts(date,can_id,supplier,invoice_no,lot_no,quantity,condition,receiver,notes)
                   VALUES(?,?,?,?,?,?,?,?,?)""",
                (data["date"], data["can_id"], data.get("supplier", ""), data.get("invoice_no", ""),
                 data.get("lot_no", ""), qty, data["condition"], data.get("receiver", ""),
                 data.get("notes", "")),
            )
            return int(cur.lastrowid)

    def delete_can_receipt(self, rid: int) -> None:
        with self.session() as c:
            c.execute("DELETE FROM can_receipts WHERE id=?", (rid,))

    # =====================================================================
    # محاسبات موجودی
    # =====================================================================
    def inventory_rows(self, search: str = "") -> list[dict]:
        """
        موجودی کامل هر کالا:
        موجودی فعلی = موجودی اول دوره + تولید تأییدشده − بارگیری − ضایعات مؤثر
        """
        with self.session() as c:
            prods = c.execute("SELECT * FROM products ORDER BY code").fetchall()
            rows = []
            for p in prods:
                pid = p["id"]
                approved = c.execute(
                    """SELECT COALESCE(SUM(p.quantity),0) AS q FROM productions p
                       WHERE p.product_id=? AND (
                           SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                           ORDER BY i.date DESC, i.id DESC LIMIT 1) = ?""",
                    (pid, QC_APPROVED),
                ).fetchone()["q"]
                loaded = c.execute(
                    """SELECT COALESCE(SUM(l.quantity),0) AS q FROM loadings l
                       JOIN productions p ON p.id=l.batch_id WHERE p.product_id=?""",
                    (pid,),
                ).fetchone()["q"]
                scrap = c.execute(
                    "SELECT COALESCE(SUM(quantity),0) AS q FROM scraps WHERE product_id=? AND stage IN (?,?)",
                    (pid, STAGE_LOADING, STAGE_WAREHOUSE),
                ).fetchone()["q"]
                quarantine = c.execute(
                    """SELECT COALESCE(SUM(p.quantity),0) AS q FROM productions p
                       WHERE p.product_id=? AND (
                           SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                           ORDER BY i.date DESC, i.id DESC LIMIT 1) = ?""",
                    (pid, QC_QUARANTINE),
                ).fetchone()["q"]
                rejected = c.execute(
                    """SELECT COALESCE(SUM(p.quantity),0) AS q FROM productions p
                       WHERE p.product_id=? AND (
                           SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                           ORDER BY i.date DESC, i.id DESC LIMIT 1) = ?""",
                    (pid, QC_REJECTED),
                ).fetchone()["q"]
                current = float(p["opening_balance"]) + float(approved) - float(loaded) - float(scrap)
                mn = float(p["min_stock"])
                status = STOCK_OUT if current <= 0 else (STOCK_LOW if current < mn else STOCK_OK)
                rows.append({
                    "id": pid, "code": p["code"], "name": p["name"], "unit": p["unit"],
                    "opening_balance": float(p["opening_balance"]), "min_stock": mn,
                    "approved_production": float(approved), "total_loaded": float(loaded),
                    "effective_scrap": float(scrap), "current_stock": current,
                    "status": status, "quarantine": float(quarantine), "rejected": float(rejected),
                    "notes": p["notes"] or "",
                })
        if search:
            s = search.strip().lower()
            rows = [r for r in rows if s in r["code"].lower() or s in r["name"].lower()]
        return rows

    # =====================================================================
    # داشبورد
    # =====================================================================
    def dashboard_metrics(self) -> dict:
        today = date.today()
        month_start = today.replace(day=1).isoformat()
        today_s = today.isoformat()
        inv = self.inventory_rows()
        with self.session() as c:
            approved_this_month = c.execute(
                """SELECT COALESCE(SUM(p.quantity),0) AS q FROM productions p
                   WHERE substr(p.date,1,7)=? AND (
                       SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                       ORDER BY i.date DESC, i.id DESC LIMIT 1) = ?""",
                (today_s[:7], QC_APPROVED),
            ).fetchone()["q"]
            loading_this_month = c.execute(
                "SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE substr(date,1,7)=?",
                (today_s[:7],),
            ).fetchone()["q"]
            scrap_this_month = c.execute(
                """SELECT COALESCE(SUM(quantity),0) AS q FROM scraps
                   WHERE substr(date,1,7)=? AND stage IN (?,?)""",
                (today_s[:7], STAGE_LOADING, STAGE_WAREHOUSE),
            ).fetchone()["q"]
            pending = c.execute(
                """SELECT COUNT(*) AS n FROM productions p
                   WHERE (SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                          ORDER BY i.date DESC, i.id DESC LIMIT 1) IS NULL"""
            ).fetchone()["n"]
            pending_recheck = c.execute(
                """SELECT COUNT(*) AS n FROM productions p
                   WHERE (SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                          ORDER BY i.date DESC, i.id DESC LIMIT 1) = ?
                     AND (SELECT i.recheck_date FROM inspections i WHERE i.batch_id=p.id
                          ORDER BY i.date DESC, i.id DESC LIMIT 1) <> ''
                     AND (SELECT i.recheck_date FROM inspections i WHERE i.batch_id=p.id
                          ORDER BY i.date DESC, i.id DESC LIMIT 1) <= ?""",
                (QC_QUARANTINE, today_s),
            ).fetchone()["n"]
            total_batches = c.execute("SELECT COUNT(*) AS n FROM productions").fetchone()["n"]
            total_loadings = c.execute("SELECT COUNT(*) AS n FROM loadings").fetchone()["n"]
            can_stock = c.execute(
                "SELECT COALESCE(SUM(quantity),0) AS q FROM can_receipts WHERE condition=?",
                (CAN_CONDITION_GOOD,),
            ).fetchone()["q"]
            can_low = c.execute(
                """SELECT COUNT(*) AS n FROM cans c WHERE
                   COALESCE((SELECT SUM(r.quantity) FROM can_receipts r
                             WHERE r.can_id=c.id AND r.condition='سالم'),0) < c.min_stock"""
            ).fetchone()["n"]

        total_items = len(inv)
        total_stock = sum(r["current_stock"] for r in inv)
        low_items = [r for r in inv if r["status"] == STOCK_LOW]
        out_items = [r for r in inv if r["status"] == STOCK_OUT]
        quarantine = sum(r["quarantine"] for r in inv)
        rejected = sum(r["rejected"] for r in inv)

        return {
            "total_items": total_items,
            "total_stock": total_stock,
            "approved_this_month": float(approved_this_month),
            "loading_this_month": float(loading_this_month),
            "low_or_out_count": len(low_items) + len(out_items),
            "low_count": len(low_items),
            "out_count": len(out_items),
            "quarantine": quarantine,
            "rejected": rejected,
            "scrap_this_month": float(scrap_this_month),
            "pending_inspections": int(pending),
            "pending_recheck": int(pending_recheck),
            "total_batches": int(total_batches),
            "total_loadings": int(total_loadings),
            "can_stock": float(can_stock),
            "can_low": int(can_low),
            "low_items": low_items + out_items,
            "inventory": inv,
        }

    def stock_status_breakdown(self) -> dict:
        inv = self.inventory_rows()
        return {
            STOCK_OK: sum(1 for r in inv if r["status"] == STOCK_OK),
            STOCK_LOW: sum(1 for r in inv if r["status"] == STOCK_LOW),
            STOCK_OUT: sum(1 for r in inv if r["status"] == STOCK_OUT),
        }

    def monthly_production_vs_loading(self, months: int = 6) -> tuple[list[str], list[float], list[float]]:
        """ماه‌های اخیر: (برچسب‌ها، تولید تأییدشده، بارگیری)."""
        today = date.today()
        labels, prod, load = [], [], []
        y, m = today.year, today.month
        seq = []
        for _ in range(months):
            seq.append((y, m))
            m -= 1
            if m == 0:
                m = 12
                y -= 1
        seq.reverse()
        with self.session() as c:
            for (yy, mm) in seq:
                key = f"{yy:04d}-{mm:02d}"
                p = c.execute(
                    """SELECT COALESCE(SUM(p.quantity),0) AS q FROM productions p
                       WHERE substr(p.date,1,7)=? AND (
                           SELECT i.result FROM inspections i WHERE i.batch_id=p.id
                           ORDER BY i.date DESC, i.id DESC LIMIT 1) = ?""",
                    (key, QC_APPROVED),
                ).fetchone()["q"]
                l = c.execute(
                    "SELECT COALESCE(SUM(quantity),0) AS q FROM loadings WHERE substr(date,1,7)=?",
                    (key,),
                ).fetchone()["q"]
                labels.append(key)
                prod.append(float(p))
                load.append(float(l))
        return labels, prod, load

    def top_products_by_stock(self, n: int = 6) -> tuple[list[str], list[float]]:
        inv = [r for r in self.inventory_rows() if r["current_stock"] > 0]
        inv.sort(key=lambda r: r["current_stock"], reverse=True)
        top = inv[:n]
        return [r["name"] for r in top], [r["current_stock"] for r in top]

    def products_status_for_chart(self) -> dict:
        return self.stock_status_breakdown()
