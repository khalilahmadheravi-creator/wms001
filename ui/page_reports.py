# -*- coding: utf-8 -*-
"""صفحه‌ی گزارش‌ها: پیش‌نمایش، چاپ مستقیم با QPrinter و خروجی Excel با openpyxl."""
from __future__ import annotations

import os
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter, QPrintPreviewDialog
from PySide6.QtWidgets import (QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QVBoxLayout, QWidget)

from . import icons
from .theme import BLUE, GREEN, MUTED, NAVY
from .util import fa_date, fa_datetime_now, fa_num
from .widgets import Column, DataTable, PageHeader

# تعریف گزارش‌ها: کلید -> (عنوان، ستون‌ها، تابع داده)
REPORTS = {}


def _register(key, title, columns, loader):
    REPORTS[key] = {"title": title, "columns": columns, "loader": loader}


_register("inventory", "گزارش موجودی کالا", [
    Column("code", "کد کالا", 90), Column("name", "نام کالا", 200, align="right"),
    Column("unit", "واحد", 60), Column("opening_balance", "اول دوره", 80, fmt=lambda r: fa_num(r["opening_balance"])),
    Column("approved_production", "تولید تأییدشده", 100, fmt=lambda r: fa_num(r["approved_production"])),
    Column("total_loaded", "بارگیری", 80, fmt=lambda r: fa_num(r["total_loaded"])),
    Column("effective_scrap", "ضایعات مؤثر", 90, fmt=lambda r: fa_num(r["effective_scrap"])),
    Column("current_stock", "موجودی فعلی", 90, fmt=lambda r: fa_num(r["current_stock"])),
    Column("min_stock", "حداقل", 70, fmt=lambda r: fa_num(r["min_stock"])),
    Column("status", "وضعیت", 80),
    Column("quarantine", "قرنطینه", 80, fmt=lambda r: fa_num(r["quarantine"])),
    Column("rejected", "ردشده", 70, fmt=lambda r: fa_num(r["rejected"])),
], lambda db: db.inventory_rows())

_register("production", "گزارش تولید (بچ‌ها)", [
    Column("batch_no", "شماره بچ", 100), Column("date", "تاریخ", 90, fmt=lambda r: fa_date(r["date"])),
    Column("product_name", "محصول", 190, align="right"), Column("line", "خط", 60),
    Column("shift", "شیفت", 60), Column("supervisor", "سرپرست", 100, align="right"),
    Column("quantity", "مقدار", 80, fmt=lambda r: fa_num(r["quantity"])),
    Column("duration_h", "مدت (ساعت)", 80, fmt=lambda r: fa_num(r["duration_h"])),
    Column("qc_status", "وضعیت کیفی", 110),
    Column("loaded", "بارگیری‌شده", 80, fmt=lambda r: fa_num(r["loaded"])),
    Column("remaining", "باقیمانده", 80, fmt=lambda r: fa_num(r["remaining"]) if r.get("remaining") is not None else "—"),
], lambda db: db.productions_enriched())

_register("quality", "گزارش کنترل کیفی", [
    Column("date", "تاریخ", 90, fmt=lambda r: fa_date(r["date"])),
    Column("batch_no", "شماره بچ", 100), Column("product_name", "محصول", 180, align="right"),
    Column("inspector", "بازرس", 100, align="right"), Column("result", "نتیجه", 90),
    Column("reason", "دلیل", 150, align="right"), Column("corrective_action", "اقدام اصلاحی", 130, align="right"),
    Column("recheck_date", "بازبینی", 90, fmt=lambda r: fa_date(r["recheck_date"]) if r.get("recheck_date") else "—"),
], lambda db: db.list_inspections())

_register("scrap", "گزارش ضایعات", [
    Column("date", "تاریخ", 90, fmt=lambda r: fa_date(r["date"])),
    Column("stage", "مرحله", 80), Column("product_name", "کالا", 180, align="right"),
    Column("batch_no", "بچ", 100, fmt=lambda r: r.get("batch_no") or "—"),
    Column("quantity", "مقدار", 80, fmt=lambda r: fa_num(r["quantity"])),
    Column("reason", "دلیل", 160, align="right"), Column("responsible", "مسئول", 100, align="right"),
    Column("affects_stock", "اثر بر موجودی", 110, fmt=lambda r: "کسر از موجودی" if r.get("affects_stock") else "فقط اطلاعاتی"),
], lambda db: db.list_scraps())

_register("loading", "گزارش بارگیری", [
    Column("date", "تاریخ", 90, fmt=lambda r: fa_date(r["date"])),
    Column("batch_no", "شماره بچ", 100), Column("product_name", "محصول", 170, align="right"),
    Column("customer", "مشتری", 120, align="right"), Column("destination", "مقصد", 110, align="right"),
    Column("vehicle_no", "وسیله", 80), Column("driver", "راننده", 90, align="right"),
    Column("quantity", "مقدار", 80, fmt=lambda r: fa_num(r["quantity"])),
    Column("loading_supervisor", "سرپرست", 100, align="right"),
    Column("authorized_by", "مجاز توسط", 90, align="right"),
    Column("delivery_ref", "مرجع", 90),
], lambda db: db.list_loadings())

_register("cans", "گزارش موجودی قوطی و سرپوش", [
    Column("code", "کد قلم", 90), Column("name", "نام قلم", 190, align="right"),
    Column("item_type", "نوع", 90), Column("brand", "برند", 90), Column("size", "اندازه", 70),
    Column("unit", "واحد", 60), Column("supplier", "تأمین‌کننده", 140, align="right"),
    Column("stock", "موجودی سالم", 90, fmt=lambda r: fa_num(r["stock"])),
    Column("min_stock", "حداقل", 70, fmt=lambda r: fa_num(r["min_stock"])),
    Column("status", "وضعیت", 80),
], lambda db: db.list_cans())

_register("can_receipts", "گزارش دریافت قوطی و سرپوش", [
    Column("date", "تاریخ", 90, fmt=lambda r: fa_date(r["date"])),
    Column("can_code", "کد قلم", 90), Column("can_name", "نام قلم", 180, align="right"),
    Column("supplier", "تأمین‌کننده", 130, align="right"), Column("invoice_no", "فاکتور", 90),
    Column("lot_no", "لات", 90), Column("quantity", "مقدار", 80, fmt=lambda r: fa_num(r["quantity"])),
    Column("condition", "وضعیت کیفی", 90), Column("receiver", "تحویل‌گیرنده", 100, align="right"),
], lambda db: db.list_can_receipts())


class ReportsPage(QWidget):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.db = app.db
        self._current_key = "inventory"
        self._rows: list[dict] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        root.addWidget(PageHeader("گزارش‌ها", "پیش‌نمایش، چاپ مستقیم و خروجی Excel از هر جدول", "reports"))

        bar = QFrame()
        bar.setObjectName("Card")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(14, 10, 14, 10)
        bl.setSpacing(10)

        lbl = QLabel("انتخاب گزارش:")
        lbl.setObjectName("FieldLabel")
        bl.addWidget(lbl)

        self.combo = QComboBox()
        self.combo.setMinimumWidth(280)
        for key, meta in REPORTS.items():
            self.combo.addItem(meta["title"], key)
        self.combo.currentIndexChanged.connect(self._on_report_changed)
        bl.addWidget(self.combo)
        bl.addStretch(1)

        self.btn_print = QPushButton("  چاپ گزارش")
        self.btn_print.setObjectName("Info")
        self.btn_print.setIcon(icons.icon("print", "#FFFFFF", 16))
        self.btn_print.setMinimumHeight(38)
        self.btn_print.setCursor(Qt.PointingHandCursor)
        self.btn_print.clicked.connect(self.print_report)
        bl.addWidget(self.btn_print)

        self.btn_excel = QPushButton("  خروجی Excel")
        self.btn_excel.setObjectName("Primary")
        self.btn_excel.setIcon(icons.icon("excel", "#FFFFFF", 16))
        self.btn_excel.setMinimumHeight(38)
        self.btn_excel.setCursor(Qt.PointingHandCursor)
        self.btn_excel.clicked.connect(self.export_excel)
        bl.addWidget(self.btn_excel)

        root.addWidget(bar)

        self.table = DataTable(REPORTS["inventory"]["columns"], show_actions=False)
        root.addWidget(self.table, 1)

        self.summary = QLabel("")
        self.summary.setObjectName("SectionHint")
        root.addWidget(self.summary)

    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.refresh)

    def _on_report_changed(self):
        key = self.combo.currentData()
        if key and key != self._current_key:
            self._current_key = key
            self.table.deleteLater()
            self.table = DataTable(REPORTS[key]["columns"], show_actions=False)
            self.layout().insertWidget(2, self.table, 1)
            self.refresh()

    def refresh(self):
        meta = REPORTS[self._current_key]
        self._rows = meta["loader"](self.db)
        self.table.set_rows(self._rows)
        self.summary.setText(
            f"{meta['title']} — {fa_num(len(self._rows))} ردیف — تاریخ تهیه: {fa_datetime_now()}")

    # ------------------------------------------------------------------
    def _html_report(self) -> str:
        meta = REPORTS[self._current_key]
        cols = meta["columns"]
        head = "".join(f"<th>{c.title}</th>" for c in cols)
        body = []
        for r in self._rows:
            tds = []
            for c in cols:
                try:
                    v = c.fmt(r) if c.fmt else ("" if r.get(c.key) is None else str(r.get(c.key)))
                except Exception:
                    v = ""
                tds.append(f"<td>{v}</td>")
            body.append("<tr>" + "".join(tds) + "</tr>")
        return f"""
        <html dir="rtl"><head><meta charset="utf-8"><style>
        body {{ font-family: 'Vazirmatn', Tahoma; font-size: 9pt; color:#122033; }}
        h1 {{ font-size: 14pt; color:#0B2545; margin: 0 0 4px 0; }}
        .sub {{ color:#68758A; font-size: 8.5pt; margin-bottom: 10px; }}
        table {{ border-collapse: collapse; width: 100%; }}
        th {{ background:#0B2545; color:#FFFFFF; padding: 5px 4px; font-size: 8.5pt; border: 1px solid #0B2545; }}
        td {{ padding: 4px; border: 1px solid #DDE3EC; text-align: center; font-size: 8.5pt; }}
        tr:nth-child(even) td {{ background:#F7F9FC; }}
        </style></head><body>
        <h1>{meta['title']}</h1>
        <div class="sub">تاریخ تهیه: {fa_datetime_now()} — تعداد ردیف: {fa_num(len(self._rows))}</div>
        <table><thead><tr>{head}</tr></thead><tbody>{''.join(body)}</tbody></table>
        </body></html>"""

    def print_report(self):
        if not self._rows:
            QMessageBox.information(self, "چاپ", "داده‌ای برای چاپ وجود ندارد.")
            return
        printer = QPrinter(QPrinter.HighResolution)
        printer.setDocName(REPORTS[self._current_key]["title"])
        printer.setPageOrientation(QPrinter.Landscape)
        printer.setPageMargins(10, 10, 10, 10, QPrinter.Millimeter)

        dlg = QPrintPreviewDialog(printer, self)
        dlg.setWindowTitle("پیش‌نمایش چاپ")
        dlg.setLayoutDirection(Qt.RightToLeft)
        dlg.resize(1000, 700)

        def render(pr):
            doc = QTextDocument()
            doc.setHtml(self._html_report())
            doc.print_(pr)

        dlg.paintRequested.connect(render)
        dlg.exec()

    def export_excel(self):
        if not self._rows:
            QMessageBox.information(self, "خروجی Excel", "داده‌ای برای خروجی وجود ندارد.")
            return
        meta = REPORTS[self._current_key]
        default_name = f"{self._current_key}_{datetime.now():%Y%m%d_%H%M}.xlsx"
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره‌ی فایل Excel", default_name,
                                              "Excel Workbook (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        try:
            self._write_xlsx(path, meta)
            QMessageBox.information(self, "خروجی Excel",
                                    f"فایل Excel با موفقیت ذخیره شد:\n{path}")
        except Exception as e:
            QMessageBox.warning(self, "خطا در خروجی Excel", str(e))

    def _write_xlsx(self, path: str, meta: dict):
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = meta["title"][:28]
        ws.sheet_view.rightToLeft = True

        cols = meta["columns"]
        ws.append([c.title for c in cols])
        for r in self._rows:
            row = []
            for c in cols:
                try:
                    v = c.fmt(r) if c.fmt else r.get(c.key)
                except Exception:
                    v = ""
                row.append(v)
            ws.append(row)

        header_fill = PatternFill("solid", fgColor="0B2545")
        header_font = Font(name="Vazirmatn", bold=True, color="FFFFFF", size=11)
        thin = Side(style="thin", color="DDE3EC")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border
        for row in ws.iter_rows(min_row=2):
            for cell in row:
                cell.font = Font(name="Vazirmatn", size=10)
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.border = border
        for i, c in enumerate(cols, start=1):
            ws.column_dimensions[get_column_letter(i)].width = max(12, min(34, len(c.title) + 8))
        ws.freeze_panes = "A2"
        wb.save(path)
