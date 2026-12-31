# -*- coding: utf-8 -*-
"""
سامانه‌ی مدیریت تولید و انبار نوشیدنی (WMS) — نقطه‌ی ورود برنامه‌ی دسکتاپ.

اجرا:  python main.py
ساخت exe:  pyinstaller --onefile --windowed --name "WMS" --icon=icon.ico main.py
"""
from __future__ import annotations

import os
import sys
import traceback

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QApplication, QFrame, QHBoxLayout, QLabel, QListWidget,
                               QListWidgetItem, QMainWindow, QMessageBox, QStackedWidget,
                               QVBoxLayout, QWidget)

import db as db_module
from ui import icons
from ui.lock_dialog import LockDialog
from ui.page_cans import CansPage, CanReceiptsPage
from ui.page_dashboard import DashboardPage
from ui.page_inventory import InventoryPage
from ui.page_loading import LoadingPage
from ui.page_production import ProductionPage
from ui.page_quality import QualityPage
from ui.page_reports import ReportsPage
from ui.page_scrap import ScrapPage
from ui.page_settings import SettingsPage
from ui.theme import apply_theme
from ui.util import fa_datetime_now, fa_num


class MainWindow(QMainWindow):
    def __init__(self, db: db_module.DB):
        super().__init__()
        self.db = db
        self.setWindowTitle("سامانه مدیریت تولید و انبار نوشیدنی — WMS")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(1440, 900)
        self.setMinimumSize(1180, 720)

        icon_path = icons.app_icon_path()
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))
        else:
            self.setWindowIcon(QIcon(icons.make_app_pixmap(128)))

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------- نوار کناری (سمت راست در RTL) ----------------
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(232)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(0, 0, 0, 0)
        sl.setSpacing(0)

        header = QFrame()
        header.setObjectName("SidebarHeader")
        header.setFixedHeight(84)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(14, 10, 14, 10)
        hl.setSpacing(10)
        logo = QLabel()
        logo.setFixedSize(44, 44)
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(icons.make_app_pixmap(44))
        hl.addWidget(logo)
        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        bt = QLabel("WMS")
        bt.setObjectName("BrandTitle")
        bs = QLabel("مدیریت تولید و انبار")
        bs.setObjectName("BrandSub")
        brand_col.addWidget(bt)
        brand_col.addWidget(bs)
        hl.addLayout(brand_col)
        hl.addStretch(1)
        sl.addWidget(header)

        self.nav = QListWidget()
        self.nav.setObjectName("NavList")
        self.nav.setIconSize(QSize(20, 20))
        self.nav.setSpacing(2)
        self.nav.setFocusPolicy(Qt.NoFocus)
        self.nav.setCursor(Qt.PointingHandCursor)
        sl.addWidget(self.nav, 1)

        footer = QLabel("نسخه ۱.۰ — داده‌ها به‌صورت محلی ذخیره می‌شوند")
        footer.setObjectName("SidebarFooter")
        footer.setWordWrap(True)
        sl.addWidget(footer)

        root.addWidget(sidebar)

        # ---------------- ناحیه‌ی محتوا ----------------
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)

        self.pages = {
            "dashboard": DashboardPage(self),
            "inventory": InventoryPage(self),
            "production": ProductionPage(self),
            "quality": QualityPage(self),
            "scrap": ScrapPage(self),
            "loading": LoadingPage(self),
            "cans": CansPage(self),
            "receipts": CanReceiptsPage(self),
            "reports": ReportsPage(self),
            "settings": SettingsPage(self),
        }
        nav_items = [
            ("dashboard", "داشبورد", "dashboard"),
            ("inventory", "موجودی", "inventory"),
            ("production", "تولید", "production"),
            ("quality", "کنترل کیفی", "quality"),
            ("scrap", "ضایعات", "scrap"),
            ("loading", "بارگیری", "loading"),
            ("cans", "قوطی و سرپوش", "cans"),
            ("receipts", "دریافت‌ها", "receipts"),
            ("reports", "گزارش‌ها", "reports"),
            ("settings", "تنظیمات", "settings"),
        ]
        for key, label, ic in nav_items:
            self.stack.addWidget(self.pages[key])
            item = QListWidgetItem(icons.icon(ic, "#C7D6E8", 20), "  " + label)
            item.setData(Qt.UserRole, key)
            item.setSizeHint(QSize(200, 46))
            self.nav.addItem(item)

        self.nav.currentRowChanged.connect(self._on_nav_changed)
        self.nav.setCurrentRow(0)

        # ---------------- نوار وضعیت ----------------
        sb = self.statusBar()
        sb.setSizeGripEnabled(False)
        self.status_db = QLabel(f"  مسیر دیتابیس: {self.db.path}")
        self.status_saved = QLabel("")
        self.status_count = QLabel("")
        sb.addWidget(self.status_db, 1)
        sb.addPermanentWidget(self.status_count)
        sb.addPermanentWidget(self.status_saved)
        self.mark_saved()

    # ------------------------------------------------------------------
    def _on_nav_changed(self, row: int):
        if row < 0:
            return
        item = self.nav.item(row)
        key = item.data(Qt.UserRole)
        page = self.pages[key]
        self.stack.setCurrentWidget(page)
        # رنگ آیکن آیتم انتخاب‌شده
        for i in range(self.nav.count()):
            it = self.nav.item(i)
            k = it.data(Qt.UserRole)
            ic_name = next((n[2] for n in [
                ("dashboard", "", "dashboard"), ("inventory", "", "inventory"),
                ("production", "", "production"), ("quality", "", "quality"),
                ("scrap", "", "scrap"), ("loading", "", "loading"),
                ("cans", "", "cans"), ("receipts", "", "receipts"),
                ("reports", "", "reports"), ("settings", "", "settings")] if n[0] == k), "box")
            it.setIcon(icons.icon(ic_name, "#FFFFFF" if i == row else "#C7D6E8", 20))
        if hasattr(page, "refresh"):
            page.refresh()

    def mark_saved(self):
        self.status_saved.setText(f"آخرین ذخیره: {fa_datetime_now()}  ")
        try:
            n = len(self.db.inventory_rows())
            self.status_count.setText(f"اقلام: {fa_num(n)}  |  ")
        except Exception:
            pass

    def notify_changed(self):
        """پس از هر تغییر داده، داشبورد و نوار وضعیت را تازه می‌کند."""
        self.mark_saved()
        dash = self.pages.get("dashboard")
        if dash is not None and self.stack.currentWidget() is dash:
            dash.refresh()

    def lock_now(self):
        dlg = LockDialog(self.db, self)
        if dlg.exec():
            return
        # اگر کاربر انصراف داد، برنامه را می‌بندیم
        self.close()


def _excepthook(exc_type, exc, tb):
    msg = "".join(traceback.format_exception(exc_type, exc, tb))
    try:
        with open(os.path.join(db_module.DATA_DIR, "wms_error.log"), "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass
    try:
        QMessageBox.critical(None, "خطای غیرمنتظره",
                             "خطایی رخ داد. جزئیات در فایل wms_error.log ذخیره شد.\n\n" + str(exc))
    except Exception:
        pass


def main() -> int:
    sys.excepthook = _excepthook
    app = QApplication(sys.argv)
    app.setApplicationName("WMS")
    app.setOrganizationName("WMS")
    app.setLayoutDirection(Qt.RightToLeft)
    apply_theme(app)

    # آیکن برنامه (اگر icon.ico موجود نباشد، در حافظه ساخته می‌شود)
    icon_path = icons.app_icon_path()
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        app.setWindowIcon(QIcon(icons.make_app_pixmap(128)))

    database = db_module.DB()
    database.init()

    # پشتیبان‌گیری خودکار در هر بار باز شدن برنامه
    try:
        database.backup("auto")
    except Exception:
        pass

    # قفل برنامه در صورت فعال بودن
    if database.get_setting("lock_enabled", "0") == "1":
        lock = LockDialog(database)
        if not lock.exec():
            return 0

    win = MainWindow(database)
    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
