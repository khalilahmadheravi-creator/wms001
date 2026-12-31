# -*- coding: utf-8 -*-
"""ویجت‌های مشترک: هدر صفحه، کارت KPI، جدول داده با جستجو و دکمه‌های ردیف، دیالوگ فرم."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from PySide6.QtCore import (QDate, QEvent, QPoint, QRect, QRectF, QSize, Qt, Signal)
from PySide6.QtGui import (QColor, QFont, QPainter, QPainterPath, QPen, QTextCharFormat,
                           QTextCursor, QTextDocument)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCalendarWidget, QComboBox,
                               QDialog, QDoubleSpinBox, QFrame, QHBoxLayout, QHeaderView,
                               QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSizePolicy,
                               QSpacerItem, QStyle, QStyledItemDelegate, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget, QTextEdit)

from . import icons
from .theme import (BLUE, BLUE_SOFT, BORDER, CARD, GREEN, GREEN_SOFT, MUTED, NAVY, NAVY_2,
                    ORANGE, ORANGE_SOFT, RED, RED_SOFT, TEXT)
from .util import (fa_date, fa_datetime_now, fa_num, jalali_to_iso, today_iso)

# ---------------------------------------------------------------------------
# هدر صفحه
# ---------------------------------------------------------------------------


class PageHeader(QFrame):
    def __init__(self, title: str, subtitle: str, icon_name: str, parent=None):
        super().__init__(parent)
        self.setObjectName("PageHeader")
        self.setFixedHeight(92)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(14)

        self.icon_box = QLabel()
        self.icon_box.setObjectName("PageHeaderIcon")
        self.icon_box.setFixedSize(46, 46)
        self.icon_box.setAlignment(Qt.AlignCenter)
        self.icon_box.setPixmap(icons.svg_pixmap(icon_name, "#FFFFFF", 26, 2.0))
        lay.addWidget(self.icon_box)

        col = QVBoxLayout()
        col.setSpacing(2)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("PageTitle")
        self.sub_label = QLabel(subtitle)
        self.sub_label.setObjectName("PageSubtitle")
        self.sub_label.setWordWrap(True)
        col.addWidget(self.title_label)
        col.addWidget(self.sub_label)
        lay.addLayout(col)
        lay.addStretch(1)

        self.clock = QLabel(fa_datetime_now())
        self.clock.setObjectName("ClockLabel")
        self.clock.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lay.addWidget(self.clock)


# ---------------------------------------------------------------------------
# کارت KPI
# ---------------------------------------------------------------------------


class KpiCard(QFrame):
    def __init__(self, title: str, value: str, icon_name: str, color: str, soft: str,
                 hint: str = "", parent=None):
        super().__init__(parent)
        self.setObjectName("KpiCard")
        self.setMinimumHeight(104)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(12)

        icon_box = QLabel()
        icon_box.setFixedSize(42, 42)
        icon_box.setAlignment(Qt.AlignCenter)
        icon_box.setStyleSheet(f"background:{soft}; border-radius:21px;")
        icon_box.setPixmap(icons.svg_pixmap(icon_name, color, 22, 2.0))
        lay.addWidget(icon_box, 0, Qt.AlignTop)

        col = QVBoxLayout()
        col.setSpacing(0)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("KpiTitle")
        self.value_label = QLabel(value)
        self.value_label.setObjectName("KpiValue")
        self.hint_label = QLabel(hint)
        self.hint_label.setObjectName("KpiHint")
        self.hint_label.setVisible(bool(hint))
        col.addWidget(self.title_label)
        col.addWidget(self.value_label)
        col.addWidget(self.hint_label)
        lay.addLayout(col, 1)

    def set_value(self, value: str, hint: Optional[str] = None):
        self.value_label.setText(value)
        if hint is not None:
            self.hint_label.setText(hint)
            self.hint_label.setVisible(bool(hint))


# ---------------------------------------------------------------------------
# برچسب رنگی (Badge) داخل جدول — با Delegate کشیده می‌شود
# ---------------------------------------------------------------------------

BADGE_COLORS = {
    "green": (GREEN_SOFT, "#1B7A4C"),
    "orange": (ORANGE_SOFT, "#A85E05"),
    "red": (RED_SOFT, "#B42318"),
    "blue": (BLUE_SOFT, "#144DB0"),
    "gray": ("#EEF2F8", "#43556E"),
}

BADGE_ROLE = Qt.UserRole + 7


class BadgeDelegate(QStyledItemDelegate):
    def paint(self, painter: QPainter, option, index):
        data = index.data(BADGE_ROLE)
        if not data:
            super().paint(painter, option, index)
            return
        text, kind = data
        bg, fg = BADGE_COLORS.get(kind, BADGE_COLORS["gray"])
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        if option.state & QStyle.State_Selected:
            painter.fillRect(option.rect, QColor("#E8F1FD"))
        fm = option.fontMetrics
        tw = fm.horizontalAdvance(text) + 18
        th = min(26, option.rect.height() - 8)
        r = QRectF(0, 0, tw, th)
        r.moveCenter(QRectF(option.rect).center())
        path = QPainterPath()
        path.addRoundedRect(r, th / 2, th / 2)
        painter.fillPath(path, QColor(bg))
        painter.setPen(QColor(fg))
        f = QFont(option.font)
        f.setBold(True)
        f.setPointSizeF(max(7.5, f.pointSizeF() - 1.2))
        painter.setFont(f)
        painter.drawText(r, Qt.AlignCenter, text)
        painter.restore()

    def sizeHint(self, option, index):
        return QSize(90, 40)


# ---------------------------------------------------------------------------
# ستون جدول
# ---------------------------------------------------------------------------


@dataclass
class Column:
    key: str
    title: str
    width: Optional[int] = None
    fmt: Optional[Callable[[dict], str]] = None
    align: str = "center"
    badge: Optional[Callable[[dict], Optional[tuple]]] = None
    stretch: bool = False
    icon: Optional[str] = None  # نام آیکن کوچک کنار متن


class DataTable(QWidget):
    """جدول داده با ردیف‌های دیکشنری، جستجوی زنده و ستون عملیات (ویرایش/حذف)."""

    edit_clicked = Signal(dict)
    delete_clicked = Signal(dict)
    row_double_clicked = Signal(dict)

    def __init__(self, columns: list[Column], parent=None, empty_text: str = "موردی برای نمایش نیست.",
                 show_actions: bool = True):
        super().__init__(parent)
        self._columns = columns
        self._all_rows: list[dict] = []
        self._visible: list[dict] = []
        self._empty_text = empty_text
        self._show_actions = show_actions

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)

        self.table = QTableWidget()
        self.table.setColumnCount(len(columns) + (1 if show_actions else 0))
        headers = (["عملیات"] if show_actions else []) + [c.title for c in columns]
        self.table.setHorizontalHeaderLabels(headers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setMouseTracking(True)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.setWordWrap(False)
        self.table.setIconSize(QSize(18, 18))

        hh = self.table.horizontalHeader()
        hh.setHighlightSections(False)
        hh.setDefaultAlignment(Qt.AlignCenter)
        hh.setMinimumHeight(40)
        hh.setStretchLastSection(False)

        self._badge_delegate = BadgeDelegate(self.table)
        offset = 1 if show_actions else 0
        for i, c in enumerate(columns):
            idx = i + offset
            if c.width:
                hh.setSectionResizeMode(idx, QHeaderView.Fixed)
                self.table.setColumnWidth(idx, c.width)
            elif c.stretch:
                hh.setSectionResizeMode(idx, QHeaderView.Stretch)
            else:
                hh.setSectionResizeMode(idx, QHeaderView.Interactive)
                self.table.setColumnWidth(idx, 120)
            if c.badge:
                self.table.setItemDelegateForColumn(idx, self._badge_delegate)
        if show_actions:
            hh.setSectionResizeMode(0, QHeaderView.Fixed)
            self.table.setColumnWidth(0, 96)

        self.table.cellDoubleClicked.connect(self._on_dbl)

        self.empty_label = QLabel(self._empty_text)
        self.empty_label.setAlignment(Qt.AlignCenter)
        self.empty_label.setStyleSheet("color:#8A97AC; padding:26px; font-size:10pt;")
        self.empty_label.setVisible(False)

        lay.addWidget(self.table, 1)
        lay.addWidget(self.empty_label)

    # -- داده ---------------------------------------------------------------
    def set_rows(self, rows: list[dict]):
        self._all_rows = list(rows)
        self._apply_filter()

    def set_filter(self, text: str):
        self._filter_text = text
        self._apply_filter()

    _filter_text = ""

    def _search_blob(self, r: dict) -> str:
        parts = []
        for c in self._columns:
            v = r.get(c.key)
            if c.fmt:
                try:
                    parts.append(str(c.fmt(r)))
                except Exception:
                    parts.append(str(v))
            else:
                parts.append(str(v) if v is not None else "")
        return " ".join(parts).lower()

    def _apply_filter(self):
        s = (self._filter_text or "").strip().lower()
        if s:
            self._visible = [r for r in self._all_rows if s in self._search_blob(r)]
        else:
            self._visible = list(self._all_rows)
        self._render()

    def _render(self):
        t = self.table
        t.setRowCount(0)
        t.setRowCount(len(self._visible))
        show_actions = self._show_actions
        offset = 1 if show_actions else 0
        for ridx, row in enumerate(self._visible):
            if show_actions:
                t.setCellWidget(ridx, 0, self._make_actions(row))
            for ci, c in enumerate(self._columns):
                val = ""
                try:
                    val = c.fmt(row) if c.fmt else ("" if row.get(c.key) is None else str(row.get(c.key)))
                except Exception:
                    val = ""
                item = QTableWidgetItem(val)
                align = {"center": Qt.AlignCenter, "right": Qt.AlignRight | Qt.AlignVCenter,
                         "left": Qt.AlignLeft | Qt.AlignVCenter}[c.align]
                item.setTextAlignment(align)
                if c.badge:
                    b = c.badge(row)
                    if b:
                        item.setData(BADGE_ROLE, b)
                    item.setForeground(QColor("#00000000"))
                if c.icon:
                    item.setIcon(icons.icon(c.icon, MUTED, 16))
                item.setToolTip(val)
                t.setItem(ridx, ci + offset, item)
        self.empty_label.setVisible(len(self._visible) == 0)
        self.table.setVisible(len(self._visible) > 0)

    def _make_actions(self, row: dict) -> QWidget:
        w = QWidget()
        w.setAttribute(Qt.WA_TranslucentBackground)
        lay = QHBoxLayout(w)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(4)
        lay.setAlignment(Qt.AlignCenter)

        btn_e = QPushButton()
        btn_e.setObjectName("IconBtn")
        btn_e.setFixedSize(34, 30)
        btn_e.setIcon(icons.icon("edit", BLUE, 16))
        btn_e.setIconSize(QSize(16, 16))
        btn_e.setToolTip("ویرایش")
        btn_e.setCursor(Qt.PointingHandCursor)
        btn_e.clicked.connect(lambda: self.edit_clicked.emit(row))
        lay.addWidget(btn_e)

        btn_d = QPushButton()
        btn_d.setObjectName("IconBtn")
        btn_d.setFixedSize(34, 30)
        btn_d.setIcon(icons.icon("delete", RED, 16))
        btn_d.setIconSize(QSize(16, 16))
        btn_d.setToolTip("حذف")
        btn_d.setCursor(Qt.PointingHandCursor)
        btn_d.clicked.connect(lambda: self.delete_clicked.emit(row))
        lay.addWidget(btn_d)
        return w

    def _on_dbl(self, r, c):
        if 0 <= r < len(self._visible):
            self.row_double_clicked.emit(self._visible[r])

    def visible_rows(self) -> list[dict]:
        return self._visible


# ---------------------------------------------------------------------------
# نوار ابزار جدول: جستجو + افزودن + دکمه‌های اضافه
# ---------------------------------------------------------------------------


class TableToolbar(QWidget):
    def __init__(self, add_text: str = "افزودن", placeholder: str = "جستجو…", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        self.search = QLineEdit()
        self.search.setObjectName("SearchBox")
        self.search.setPlaceholderText(placeholder)
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(330)
        self.search.addAction(icons.icon("search", MUTED, 16), QLineEdit.LeadingPosition)
        lay.addWidget(self.search)

        self.count_label = QLabel("")
        self.count_label.setObjectName("Chip")
        lay.addWidget(self.count_label)
        lay.addStretch(1)

        self.extra_layout = QHBoxLayout()
        self.extra_layout.setSpacing(8)
        lay.addLayout(self.extra_layout)

        self.add_btn = QPushButton("  " + add_text)
        self.add_btn.setObjectName("Primary")
        self.add_btn.setIcon(icons.icon("add", "#FFFFFF", 16))
        self.add_btn.setIconSize(QSize(16, 16))
        self.add_btn.setCursor(Qt.PointingHandCursor)
        self.add_btn.setMinimumHeight(38)
        lay.addWidget(self.add_btn)

    def add_extra_button(self, text: str, icon_name: str, slot, object_name: str = "") -> QPushButton:
        b = QPushButton("  " + text)
        if object_name:
            b.setObjectName(object_name)
        b.setIcon(icons.icon(icon_name, "#FFFFFF" if object_name else NAVY, 16))
        b.setIconSize(QSize(16, 16))
        b.setCursor(Qt.PointingHandCursor)
        b.setMinimumHeight(38)
        b.clicked.connect(slot)
        self.extra_layout.addWidget(b)
        return b

    def set_count(self, n: int):
        self.count_label.setText(f"{fa_num(n)} ردیف")


# ---------------------------------------------------------------------------
# دیالوگ فرم با اعتبارسنجی لحظه‌ای
# ---------------------------------------------------------------------------

FA_TO_EN = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def parse_number(text: str) -> Optional[float]:
    if text is None:
        return None
    s = str(text).strip().translate(FA_TO_EN).replace(",", "").replace("٬", "").replace(" ", "")
    s = s.replace("٫", ".")
    if s == "":
        return None
    try:
        return float(s)
    except ValueError:
        return None


class DateEdit(QWidget):
    """ورودی تاریخ شمسی (متن + دکمه‌ی تقویم). مقدار داخلی ISO میلادی است."""

    changed = Signal()

    def __init__(self, iso: Optional[str] = None, parent=None):
        super().__init__(parent)
        self._iso = iso or ""
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText("۱۴۰۵/۱۰/۰۹")
        self.edit.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.edit, 1)

        self.btn = QPushButton()
        self.btn.setObjectName("IconBtn")
        self.btn.setFixedSize(34, 34)
        self.btn.setIcon(icons.icon("clock", MUTED, 16))
        self.btn.setIconSize(QSize(16, 16))
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.setToolTip("انتخاب از تقویم")
        self.btn.clicked.connect(self._open_cal)
        lay.addWidget(self.btn)

        self.edit.textChanged.connect(self._on_text)
        self.edit.editingFinished.connect(self._on_edit_done)
        if self._iso:
            self.set_iso(self._iso)

    def set_iso(self, iso: str):
        self._iso = iso or ""
        self.edit.blockSignals(True)
        self.edit.setText(fa_date(iso) if iso else "")
        self.edit.blockSignals(False)

    def iso(self) -> str:
        return self._iso

    def _on_text(self, text: str):
        parsed = jalali_to_iso(text)
        if parsed:
            self._iso = parsed
        else:
            s = text.strip().translate(FA_TO_EN).replace(".", "/").replace("-", "/")
            parts = s.split("/")
            if len(parts) == 3 and len(parts[0]) == 4:
                try:
                    d = QDate(int(parts[0]), int(parts[1]), int(parts[2]))
                    if d.isValid():
                        from datetime import date
                        self._iso = date(d.year(), d.month(), d.day()).isoformat()
                except Exception:
                    pass
            elif not text.strip():
                self._iso = ""
        self.changed.emit()

    def _on_edit_done(self):
        if self._iso:
            self.edit.blockSignals(True)
            self.edit.setText(fa_date(self._iso))
            self.edit.blockSignals(False)

    def _open_cal(self):
        dlg = QDialog(self)
        dlg.setWindowTitle("انتخاب تاریخ")
        dlg.setLayoutDirection(Qt.RightToLeft)
        v = QVBoxLayout(dlg)
        cal = QCalendarWidget()
        cal.setLayoutDirection(Qt.LeftToRight)
        if self._iso:
            from datetime import date
            y, m, dd = map(int, self._iso.split("-"))
            cal.setSelectedDate(QDate(y, m, dd))
        v.addWidget(cal)
        ok = QPushButton("تأیید")
        ok.setObjectName("Primary")
        ok.clicked.connect(dlg.accept)
        v.addWidget(ok)
        if dlg.exec():
            d = cal.selectedDate()
            self.set_iso(d.toString("yyyy-MM-dd"))
            self.changed.emit()

    def set_invalid(self, invalid: bool):
        self.edit.setProperty("invalid", "true" if invalid else "false")
        self.edit.style().unpolish(self.edit)
        self.edit.style().polish(self.edit)


@dataclass
class Field:
    key: str
    label: str
    kind: str = "text"          # text | number | combo | date | textarea | readonly | check
    required: bool = False
    options: Any = None          # list[(label, value)] یا callable()
    default: Any = None
    hint: str = ""
    placeholder: str = ""
    validator: Optional[Callable[[Any, dict], Optional[str]]] = None
    span: int = 1
    depends_on: Optional[str] = None   # برای فیلدهای وابسته (مثل شماره بچ در بارگیری)
    emit_change: bool = True


class FormDialog(QDialog):
    """پنجره‌ی گفتگوی افزودن/ویرایش با اعتبارسنجی لحظه‌ای و پیام خطای فارسی زیر هر فیلد."""

    def __init__(self, title: str, subtitle: str, fields: list[Field], values: Optional[dict] = None,
                 icon_name: str = "edit", parent=None, save_text: str = "ذخیره",
                 width: int = 720):
        super().__init__(parent)
        self.setObjectName("FormDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setMinimumWidth(width)
        self.resize(width, 640)
        self._fields = fields
        self._values = dict(values or {})
        self._widgets: dict[str, QWidget] = {}
        self._error_labels: dict[str, QLabel] = {}
        self._field_widgets: dict[str, tuple[QWidget, QLabel]] = {}
        self._changed = bool(values is None)  # دیالوگ جدید یعنی «تغییر»

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # هدر
        header = QFrame()
        header.setObjectName("DialogHeader")
        header.setFixedHeight(72)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(18, 10, 18, 10)
        hl.setSpacing(12)
        ic = QLabel()
        ic.setFixedSize(40, 40)
        ic.setAlignment(Qt.AlignCenter)
        ic.setStyleSheet("background:#1C446E; border-radius:10px;")
        ic.setPixmap(icons.svg_pixmap(icon_name, "#FFFFFF", 22, 2.0))
        hl.addWidget(ic)
        tc = QVBoxLayout()
        tc.setSpacing(0)
        tl = QLabel(title)
        tl.setObjectName("DialogTitle")
        sl = QLabel(subtitle)
        sl.setObjectName("DialogSub")
        tc.addWidget(tl)
        tc.addWidget(sl)
        hl.addLayout(tc)
        hl.addStretch(1)
        root.addWidget(header)

        # بدنه
        body = QWidget()
        body.setObjectName("DialogBody")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(18, 16, 18, 16)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        grid = QVBoxLayout(inner)
        grid.setContentsMargins(0, 0, 4, 0)
        grid.setSpacing(12)

        from PySide6.QtWidgets import QGridLayout
        g = QGridLayout()
        g.setHorizontalSpacing(14)
        g.setVerticalSpacing(10)
        g.setColumnStretch(0, 1)
        g.setColumnStretch(1, 1)
        grid.addLayout(g)
        grid.addStretch(1)
        scroll.setWidget(inner)
        bl.addWidget(scroll)
        root.addWidget(body, 1)

        r = 0
        c = 0
        for f in fields:
            cell = self._build_field(f)
            span = 2 if f.span >= 2 else 1
            if span == 2 and c == 1:
                c = 0
                r += 1
            g.addWidget(cell, r, c, 1, span)
            if span == 2:
                r += 1
                c = 0
            else:
                if c == 0:
                    c = 1
                else:
                    c = 0
                    r += 1
        if grid.count() >= 0:
            pass
        self._grid = g

        # پاورقی
        footer = QFrame()
        footer.setObjectName("DialogFooter")
        footer.setFixedHeight(66)
        fl = QHBoxLayout(footer)
        fl.setContentsMargins(18, 10, 18, 10)
        fl.setSpacing(10)
        self.btn_cancel = QPushButton("انصراف")
        self.btn_cancel.setMinimumWidth(110)
        self.btn_cancel.setMinimumHeight(38)
        self.btn_cancel.clicked.connect(self.reject)
        fl.addWidget(self.btn_cancel)
        fl.addStretch(1)
        self.error_summary = QLabel("")
        self.error_summary.setStyleSheet("color:#D92D20; font-size:9pt;")
        fl.addWidget(self.error_summary)
        self.btn_save = QPushButton("  " + save_text)
        self.btn_save.setObjectName("Primary")
        self.btn_save.setIcon(icons.icon("check", "#FFFFFF", 16))
        self.btn_save.setIconSize(QSize(16, 16))
        self.btn_save.setMinimumWidth(130)
        self.btn_save.setMinimumHeight(38)
        self.btn_save.setCursor(Qt.PointingHandCursor)
        self.btn_save.clicked.connect(self._on_save)
        fl.addWidget(self.btn_save)
        root.addWidget(footer)

        self._populate()
        self._validate_all_silent()

    # -- ساخت فیلد ---------------------------------------------------------
    def _build_field(self, f: Field) -> QWidget:
        cell = QWidget()
        v = QVBoxLayout(cell)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(3)

        lbl = QLabel(f.label + (" *" if f.required else ""))
        lbl.setObjectName("FieldLabel")
        v.addWidget(lbl)

        w = self._make_control(f)
        self._widgets[f.key] = w
        v.addWidget(w)

        err = QLabel("")
        err.setObjectName("FieldError")
        err.setVisible(False)
        err.setWordWrap(True)
        v.addWidget(err)
        self._error_labels[f.key] = err

        if f.hint:
            h = QLabel(f.hint)
            h.setObjectName("FieldHint")
            h.setWordWrap(True)
            h.setVisible(not bool(f.hint.startswith("!")))
            if f.hint and not f.hint.startswith("!"):
                v.addWidget(h)
            self._hint_label = h
        return cell

    def _make_control(self, f: Field) -> QWidget:
        if f.kind == "combo":
            cb = QComboBox()
            cb.setMinimumHeight(36)
            cb.setCursor(Qt.PointingHandCursor)
            opts = f.options() if callable(f.options) else (f.options or [])
            for label, value in opts:
                cb.addItem(str(label), value)
            cb.currentIndexChanged.connect(lambda *_: self._on_changed(f.key))
            return cb
        if f.kind == "date":
            de = DateEdit()
            de.changed.connect(lambda: self._on_changed(f.key))
            return de
        if f.kind == "textarea":
            te = QTextEdit()
            te.setMinimumHeight(76)
            te.setMaximumHeight(110)
            te.textChanged.connect(lambda: self._on_changed(f.key))
            return te
        if f.kind == "readonly":
            le = QLineEdit()
            le.setReadOnly(True)
            le.setStyleSheet("background:#F2F5F9; color:#43556E;")
            return le
        if f.kind == "check":
            from PySide6.QtWidgets import QCheckBox
            ch = QCheckBox()
            ch.toggled.connect(lambda *_: self._on_changed(f.key))
            return ch
        le = QLineEdit()
        le.setMinimumHeight(36)
        le.setPlaceholderText(f.placeholder)
        if f.kind == "number":
            le.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            le.setPlaceholderText(f.placeholder or "مثلاً ۱۲۰")
        le.textChanged.connect(lambda *_: self._on_changed(f.key))
        return le

    # -- مقداردهی ----------------------------------------------------------
    def _populate(self):
        for f in self._fields:
            val = self._values.get(f.key, f.default)
            w = self._widgets[f.key]
            if isinstance(w, QComboBox):
                if val is None and w.count():
                    continue
                idx = w.findData(val)
                if idx >= 0:
                    w.setCurrentIndex(idx)
                elif val is not None:
                    # اگر مقدار در گزینه‌ها نبود، نزدیک‌ترین را انتخاب کن
                    txt = str(val)
                    for i in range(w.count()):
                        if str(w.itemData(i)) == txt:
                            w.setCurrentIndex(i)
                            break
            elif isinstance(w, DateEdit):
                w.set_iso(val or today_iso())
            elif isinstance(w, QTextEdit):
                w.setPlainText("" if val is None else str(val))
            elif isinstance(w, QLineEdit):
                if f.kind == "number" and val not in (None, ""):
                    w.setText(fa_num(val, 2).replace("—", "") if isinstance(val, (int, float)) else str(val))
                else:
                    w.setText("" if val is None else str(val))
            elif isinstance(w, type(w)) and w.__class__.__name__ == "QCheckBox":
                w.setChecked(bool(val))

    # -- خواندن مقدار ------------------------------------------------------
    def value(self, key: str) -> Any:
        f = next((x for x in self._fields if x.key == key), None)
        if f is None:
            return None
        return self._read(f)

    def _read(self, f: Field) -> Any:
        w = self._widgets[f.key]
        if isinstance(w, QComboBox):
            return w.currentData()
        if isinstance(w, DateEdit):
            return w.iso()
        if isinstance(w, QTextEdit):
            return w.toPlainText().strip()
        if isinstance(w, type(w)) and w.__class__.__name__ == "QCheckBox":
            return w.isChecked()
        txt = w.text().strip()
        if f.kind == "number":
            n = parse_number(txt)
            return n if n is not None else (txt if txt else None)
        return txt

    def values(self) -> dict:
        return {f.key: self._read(f) for f in self._fields}

    # -- اعتبارسنجی --------------------------------------------------------
    def _error_for(self, f: Field, val: Any, all_vals: dict) -> Optional[str]:
        if f.kind == "readonly":
            return None
        empty = val is None or (isinstance(val, str) and val.strip() == "")
        if f.required and empty:
            return f"«{f.label}» را وارد کنید."
        if f.kind == "number" and not empty:
            if isinstance(val, str):
                return "مقدار عددی نامعتبر است. فقط عدد وارد کنید."
        if f.kind == "date" and not empty:
            if not val or len(str(val)) != 10:
                return "تاریخ نامعتبر است. قالب درست: ۱۴۰۵/۱۰/۰۹"
        if f.validator and not empty:
            msg = f.validator(val, all_vals)
            if msg:
                return msg
        if f.validator and empty and f.required:
            return None
        if f.validator and empty and not f.required:
            return None
        return None

    def _set_field_error(self, f: Field, msg: Optional[str]):
        err = self._error_labels[f.key]
        err.setText(msg or "")
        err.setVisible(bool(msg))
        w = self._widgets[f.key]
        if isinstance(w, DateEdit):
            w.set_invalid(bool(msg))
        elif isinstance(w, (QLineEdit, QComboBox, QTextEdit)):
            w.setProperty("invalid", "true" if msg else "false")
            w.style().unpolish(w)
            w.style().polish(w)

    def _on_changed(self, key: str):
        self._changed = True
        f = next((x for x in self._fields if x.key == key), None)
        if f is None:
            return
        all_vals = self.values()
        self._set_field_error(f, self._error_for(f, all_vals.get(key), all_vals))
        # فیلدهای وابسته به این فیلد را تازه‌سازی کن
        for other in self._fields:
            if other.depends_on == key:
                self._refresh_dynamic(other, all_vals)
        self._update_save_enabled()

    def _refresh_dynamic(self, other: Field, all_vals: dict):
        """فیلدهای وابسته (مثل لیست بچ‌های بارگیری) را بر اساس مقدار والد به‌روز می‌کند."""
        if other.kind != "combo":
            return
        w = self._widgets[other.key]
        if not callable(other.options):
            return
        try:
            opts = other.options(all_vals)
        except TypeError:
            return
        cur = w.currentData()
        w.blockSignals(True)
        w.clear()
        for label, value in opts:
            w.addItem(str(label), value)
        idx = w.findData(cur)
        if idx >= 0:
            w.setCurrentIndex(idx)
        w.blockSignals(False)

    def _validate_all_silent(self) -> bool:
        all_vals = self.values()
        ok = True
        first = None
        for f in self._fields:
            msg = self._error_for(f, all_vals.get(f.key), all_vals)
            self._set_field_error(f, msg)
            if msg:
                ok = False
                if first is None:
                    first = f
        self._update_save_enabled(ok)
        return ok

    def _update_save_enabled(self, ok: Optional[bool] = None):
        if ok is None:
            ok = self._validate_all_silent()
        self.btn_save.setEnabled(True)
        if ok:
            self.error_summary.setText("")
        else:
            self.error_summary.setText("لطفاً خطاهای مشخص‌شده را برطرف کنید.")

    def validate(self) -> Optional[Field]:
        all_vals = self.values()
        first = None
        for f in self._fields:
            msg = self._error_for(f, all_vals.get(f.key), all_vals)
            self._set_field_error(f, msg)
            if msg and first is None:
                first = f
        return first

    def _on_save(self):
        first = self.validate()
        if first is not None:
            w = self._widgets[first.key]
            w.setFocus()
            return
        self.accept()

    def is_changed(self) -> bool:
        return self._changed
