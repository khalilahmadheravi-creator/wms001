# -*- coding: utf-8 -*-
"""کلاس پایه‌ی صفحات جدولی (CRUD) و رفرنس به شیء برنامه."""
from __future__ import annotations

from typing import Any, Callable, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout,
                               QWidget)

from . import icons
from .theme import BLUE, MUTED, NAVY
from .widgets import Column, DataTable, FormDialog, PageHeader, TableToolbar


class CrudPage(QWidget):
    """صفحه‌ی استاندارد: هدر + نوار ابزار (جستجو/افزودن) + جدول."""

    title_text = ""
    subtitle_text = ""
    icon_name = "box"
    add_text = "افزودن"
    search_placeholder = "جستجو…"
    empty_text = "موردی برای نمایش نیست."
    dialog_icon = "edit"
    dialog_subtitle = "اطلاعات را وارد کنید."

    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.db = app.db
        self._columns = self.build_columns()
        self._fields_spec: list = []
        self._rows: list[dict] = []

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)
        root.setDirection(QVBoxLayout.TopToBottom)

        self.header = PageHeader(self.title_text, self.subtitle_text, self.icon_name)
        root.addWidget(self.header)

        self.toolbar = TableToolbar(self.add_text, self.search_placeholder)
        self.toolbar.search.textChanged.connect(self._on_search)
        self.toolbar.add_btn.clicked.connect(self._on_add)
        root.addWidget(self.toolbar)

        self.table = DataTable(self._columns, empty_text=self.empty_text)
        self.table.edit_clicked.connect(self._on_edit)
        self.table.delete_clicked.connect(self._on_delete)
        self.table.row_double_clicked.connect(self._on_edit)
        root.addWidget(self.table, 1)

    # -- برای بازنویسی در زیرکلاس‌ها ---------------------------------------
    def build_columns(self) -> list[Column]:
        raise NotImplementedError

    def load_rows(self, search: str = "") -> list[dict]:
        raise NotImplementedError

    def build_fields(self, row: Optional[dict]) -> list:
        raise NotImplementedError

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        raise NotImplementedError

    def delete_row(self, row: dict) -> None:
        raise NotImplementedError

    # -- رفتار مشترک --------------------------------------------------------
    def refresh(self):
        self._rows = self.load_rows()
        self.table.set_rows(self._rows)
        self.toolbar.set_count(len(self._rows))

    def showEvent(self, event):
        super().showEvent(event)
        # رفرش خودکار هنگام نمایش صفحه (داده‌ها از سایر بخش‌ها تغییر کرده باشد)
        QTimer.singleShot(0, self.refresh)

    def _on_search(self, text: str):
        self.table.set_filter(text)
        self.toolbar.set_count(len(self.table.visible_rows()))

    def _open_form(self, row: Optional[dict]):
        fields = self.build_fields(row)
        title = (self.add_text if row is None else "ویرایش " + self.add_text.replace("افزودن ", ""))
        values = self._row_values(row) if row is not None else None
        dlg = FormDialog(title=title, subtitle=self.dialog_subtitle, fields=fields,
                         values=values, icon_name=self.dialog_icon, parent=self)
        if dlg.exec():
            try:
                self.save_row(dlg.values(), row)
                self.app.mark_saved()
                self.refresh()
                self.app.notify_changed()
            except Exception as e:  # ValidationError یا خطای دیگر
                QMessageBox.warning(self, "خطا", str(e))

    def _row_values(self, row: dict) -> dict:
        return dict(row)

    def _on_add(self):
        self._open_form(None)

    def _on_edit(self, row: dict):
        self._open_form(row)

    def _on_delete(self, row: dict):
        label = self._delete_label(row)
        ans = QMessageBox(self)
        ans.setWindowTitle("تأیید حذف")
        ans.setText(f"آیا از حذف «{label}» مطمئن هستید؟")
        ans.setIcon(QMessageBox.Question)
        ans.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
        ans.button(QMessageBox.Yes).setText("بله، حذف شود")
        ans.button(QMessageBox.No).setText("انصراف")
        ans.setDefaultButton(QMessageBox.No)
        ans.setLayoutDirection(Qt.RightToLeft)
        if ans.exec() == QMessageBox.Yes:
            try:
                self.delete_row(row)
                self.app.mark_saved()
                self.refresh()
                self.app.notify_changed()
            except Exception as e:
                QMessageBox.warning(self, "امکان حذف نیست", str(e))

    def _delete_label(self, row: dict) -> str:
        return str(row.get("name") or row.get("batch_no") or row.get("code") or row.get("id") or "")
