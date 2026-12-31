# -*- coding: utf-8 -*-
"""صفحه‌ی تنظیمات: قفل با رمز، پشتیبان‌گیری دستی، اطلاعات دیتابیس."""
from __future__ import annotations

import hashlib
import os
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QFrame, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget)

from . import icons
from .theme import BLUE, GREEN, MUTED, NAVY, ORANGE, RED
from .util import fa_datetime_now, fa_num
from .widgets import PageHeader


def hash_password(pw: str) -> str:
    return hashlib.sha256(("wms::" + pw).encode("utf-8")).hexdigest()


class SettingsPage(QWidget):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.db = app.db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(10)
        outer.addWidget(PageHeader("تنظیمات", "قفل برنامه، پشتیبان‌گیری و اطلاعات پایگاه داده", "settings"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        outer.addWidget(scroll, 1)
        content = QWidget()
        scroll.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(0, 0, 6, 6)
        root.setSpacing(12)

        # ---- کارت قفل ----
        lock_card = QFrame()
        lock_card.setObjectName("Card")
        ll = QVBoxLayout(lock_card)
        ll.setContentsMargins(18, 16, 18, 16)
        ll.setSpacing(10)

        t = QLabel("قفل برنامه با رمز عبور")
        t.setObjectName("SectionTitle")
        ll.addWidget(t)
        s = QLabel("در صورت فعال بودن، هنگام باز شدن برنامه رمز عبور پرسیده می‌شود. "
                   "رمز به‌صورت هش‌شده در پایگاه داده ذخیره می‌شود.")
        s.setObjectName("SectionHint")
        s.setWordWrap(True)
        ll.addWidget(s)

        self.chk_lock = QCheckBox("فعال‌سازی قفل برنامه با رمز عبور")
        ll.addWidget(self.chk_lock)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.pw1 = QLineEdit()
        self.pw1.setEchoMode(QLineEdit.Password)
        self.pw1.setPlaceholderText("رمز عبور جدید")
        self.pw1.setMinimumHeight(36)
        self.pw2 = QLineEdit()
        self.pw2.setEchoMode(QLineEdit.Password)
        self.pw2.setPlaceholderText("تکرار رمز عبور")
        self.pw2.setMinimumHeight(36)
        row.addWidget(self.pw1)
        row.addWidget(self.pw2)
        ll.addLayout(row)

        self.pw_err = QLabel("")
        self.pw_err.setObjectName("FieldError")
        self.pw_err.setVisible(False)
        ll.addWidget(self.pw_err)

        btn_row = QHBoxLayout()
        self.btn_save_pw = QPushButton("  ذخیره‌ی تنظیمات قفل")
        self.btn_save_pw.setObjectName("Primary")
        self.btn_save_pw.setIcon(icons.icon("lock", "#FFFFFF", 16))
        self.btn_save_pw.setMinimumHeight(38)
        self.btn_save_pw.setCursor(Qt.PointingHandCursor)
        self.btn_save_pw.clicked.connect(self._save_lock)
        btn_row.addWidget(self.btn_save_pw)
        self.btn_lock_now = QPushButton("  قفل کردن همین حالا")
        self.btn_lock_now.setIcon(icons.icon("lock", NAVY, 16))
        self.btn_lock_now.setMinimumHeight(38)
        self.btn_lock_now.setCursor(Qt.PointingHandCursor)
        self.btn_lock_now.clicked.connect(self._lock_now)
        btn_row.addWidget(self.btn_lock_now)
        btn_row.addStretch(1)
        ll.addLayout(btn_row)
        root.addWidget(lock_card)

        # ---- کارت پشتیبان‌گیری ----
        bk_card = QFrame()
        bk_card.setObjectName("Card")
        bl = QVBoxLayout(bk_card)
        bl.setContentsMargins(18, 16, 18, 16)
        bl.setSpacing(10)
        bt = QLabel("پشتیبان‌گیری از پایگاه داده")
        bt.setObjectName("SectionTitle")
        bl.addWidget(bt)
        bs = QLabel("هر بار باز شدن برنامه یک نسخه‌ی پشتیبان با تاریخ در پوشه‌ی backups کنار برنامه ساخته می‌شود. "
                    "می‌توانید همین حالا هم یک نسخه‌ی دستی بگیرید.")
        bs.setObjectName("SectionHint")
        bs.setWordWrap(True)
        bl.addWidget(bs)

        self.backup_info = QLabel("")
        self.backup_info.setObjectName("SectionHint")
        bl.addWidget(self.backup_info)

        b_row = QHBoxLayout()
        self.btn_backup = QPushButton("  پشتیبان‌گیری دستی")
        self.btn_backup.setObjectName("Info")
        self.btn_backup.setIcon(icons.icon("backup", "#FFFFFF", 16))
        self.btn_backup.setMinimumHeight(38)
        self.btn_backup.setCursor(Qt.PointingHandCursor)
        self.btn_backup.clicked.connect(self._manual_backup)
        b_row.addWidget(self.btn_backup)
        self.btn_open_folder = QPushButton("  باز کردن پوشه‌ی پشتیبان‌ها")
        self.btn_open_folder.setMinimumHeight(38)
        self.btn_open_folder.setCursor(Qt.PointingHandCursor)
        self.btn_open_folder.clicked.connect(self._open_backup_folder)
        b_row.addWidget(self.btn_open_folder)
        b_row.addStretch(1)
        bl.addLayout(b_row)
        root.addWidget(bk_card)

        # ---- کارت اطلاعات دیتابیس ----
        db_card = QFrame()
        db_card.setObjectName("Card")
        dl = QVBoxLayout(db_card)
        dl.setContentsMargins(18, 16, 18, 16)
        dl.setSpacing(8)
        dt = QLabel("اطلاعات پایگاه داده")
        dt.setObjectName("SectionTitle")
        dl.addWidget(dt)
        self.db_path_label = QLabel("")
        self.db_path_label.setObjectName("SectionHint")
        self.db_path_label.setWordWrap(True)
        self.db_path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        dl.addWidget(self.db_path_label)
        self.db_size_label = QLabel("")
        self.db_size_label.setObjectName("SectionHint")
        dl.addWidget(self.db_size_label)
        root.addWidget(db_card)
        root.addStretch(1)

    # ------------------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.refresh)

    def refresh(self):
        enabled = self.db.get_setting("lock_enabled", "0") == "1"
        self.chk_lock.setChecked(enabled)
        self.pw1.clear()
        self.pw2.clear()
        self.pw_err.setVisible(False)
        self.btn_lock_now.setEnabled(enabled)

        backups = self.db.list_backups()
        if backups:
            self.backup_info.setText(
                f"تعداد نسخه‌های پشتیبان: {fa_num(len(backups))} — آخرین نسخه: {backups[0]['name']} "
                f"({fa_num(backups[0]['size_kb'])} کیلوبایت)")
        else:
            self.backup_info.setText("هنوز نسخه‌ی پشتیبانی ساخته نشده است.")

        self.db_path_label.setText(f"مسیر فایل دیتابیس: {self.db.path}")
        try:
            size_kb = os.path.getsize(self.db.path) / 1024
            self.db_size_label.setText(f"حجم فایل: {fa_num(size_kb)} کیلوبایت — آخرین ذخیره: {fa_datetime_now()}")
        except OSError:
            self.db_size_label.setText("")

    def _save_lock(self):
        enabled = self.chk_lock.isChecked()
        pw1 = self.pw1.text()
        pw2 = self.pw2.text()
        if enabled:
            if len(pw1) < 4:
                self._show_pw_error("رمز عبور باید حداقل ۴ نویسه باشد.")
                return
            if pw1 != pw2:
                self._show_pw_error("رمز عبور و تکرار آن یکسان نیستند.")
                return
            self.db.set_setting("lock_enabled", "1")
            self.db.set_setting("lock_hash", hash_password(pw1))
            self.app.mark_saved()
            self.pw1.clear()
            self.pw2.clear()
            self.pw_err.setVisible(False)
            self.btn_lock_now.setEnabled(True)
            QMessageBox.information(self, "تنظیمات قفل", "قفل برنامه فعال شد. از این پس هنگام باز شدن برنامه رمز پرسیده می‌شود.")
        else:
            self.db.set_setting("lock_enabled", "0")
            self.db.set_setting("lock_hash", "")
            self.app.mark_saved()
            self.pw1.clear()
            self.pw2.clear()
            self.pw_err.setVisible(False)
            self.btn_lock_now.setEnabled(False)
            QMessageBox.information(self, "تنظیمات قفل", "قفل برنامه غیرفعال شد.")

    def _show_pw_error(self, msg: str):
        self.pw_err.setText(msg)
        self.pw_err.setVisible(True)

    def _lock_now(self):
        if self.db.get_setting("lock_enabled", "0") != "1":
            return
        self.app.lock_now()

    def _manual_backup(self):
        try:
            path = self.db.backup("manual")
            if path:
                self.app.mark_saved()
                self.refresh()
                QMessageBox.information(self, "پشتیبان‌گیری", f"نسخه‌ی پشتیبان ساخته شد:\n{path}")
            else:
                QMessageBox.warning(self, "پشتیبان‌گیری", "فایل دیتابیس یافت نشد.")
        except Exception as e:
            QMessageBox.warning(self, "خطا در پشتیبان‌گیری", str(e))

    def _open_backup_folder(self):
        os.makedirs(self.db.backup_dir, exist_ok=True)
        try:
            from PySide6.QtGui import QDesktopServices
            from PySide6.QtCore import QUrl
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.db.backup_dir))
        except Exception:
            pass
