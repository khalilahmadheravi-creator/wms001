# -*- coding: utf-8 -*-
"""پالت رنگی، شیوه‌نامه‌ی QSS و بارگذاری فونت فارسی."""
from __future__ import annotations

import os

from PySide6.QtGui import QColor, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from .util import asset_path

# ---- پالت ----------------------------------------------------------------
NAVY = "#0B2545"
NAVY_2 = "#123A63"
NAVY_3 = "#1B4B7A"
GREEN = "#2E9E6B"
GREEN_DARK = "#1F7A50"
GREEN_SOFT = "#E7F6EE"
ORANGE = "#F79009"
ORANGE_SOFT = "#FEF3E2"
RED = "#D92D20"
RED_SOFT = "#FDECEA"
BLUE = "#175CD3"
BLUE_SOFT = "#E8F1FD"
BG = "#F1F4F8"
CARD = "#FFFFFF"
BORDER = "#DDE3EC"
TEXT = "#122033"
MUTED = "#68758A"
SIDEBAR_TEXT = "#C7D6E8"

FONT_FAMILY = "Vazirmatn"


def load_fonts() -> str:
    """فونت‌های وزیرمتن داخل assets/fonts را در برنامه ثبت می‌کند."""
    fonts_dir = asset_path("fonts")
    loaded = []
    if os.path.isdir(fonts_dir):
        for fn in sorted(os.listdir(fonts_dir)):
            if fn.lower().endswith((".ttf", ".otf")):
                fid = QFontDatabase.addApplicationFont(os.path.join(fonts_dir, fn))
                if fid >= 0:
                    fams = QFontDatabase.applicationFontFamilies(fid)
                    if fams:
                        loaded.append(fams[0])
    if loaded:
        return loaded[0]
    # فونت سیستمی جایگزین در صورت نبود فایل
    for cand in ("Vazirmatn", "B Nazanin", "Tahoma", "Segoe UI"):
        if cand in QFontDatabase.families():
            return cand
    return "Tahoma"


def apply_theme(app: QApplication) -> str:
    family = load_fonts()
    app.setStyle("Fusion")

    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(BG))
    pal.setColor(QPalette.WindowText, QColor(TEXT))
    pal.setColor(QPalette.Base, QColor(CARD))
    pal.setColor(QPalette.AlternateBase, QColor("#F7F9FC"))
    pal.setColor(QPalette.Text, QColor(TEXT))
    pal.setColor(QPalette.Button, QColor(CARD))
    pal.setColor(QPalette.ButtonText, QColor(TEXT))
    pal.setColor(QPalette.Highlight, QColor(BLUE))
    pal.setColor(QPalette.HighlightedText, QColor("#FFFFFF"))
    pal.setColor(QPalette.ToolTipBase, QColor(NAVY))
    pal.setColor(QPalette.ToolTipText, QColor("#FFFFFF"))
    app.setPalette(pal)

    app.setStyleSheet(QSS.replace("{FONT}", family))
    return family


QSS = """
* {
    font-family: "{FONT}";
    font-size: 10.5pt;
    color: #122033;
    outline: 0;
}

QMainWindow, QDialog { background: #F1F4F8; }

/* ---------------- نوار کناری ---------------- */
#Sidebar {
    background: #0B2545;
    border: none;
}
#SidebarHeader {
    background: #0B2545;
    border-bottom: 1px solid #1B4B7A;
}
#BrandTitle { color: #FFFFFF; font-size: 15pt; font-weight: 700; }
#BrandSub { color: #8FA9C6; font-size: 8.5pt; }

QListWidget#NavList {
    background: transparent;
    border: none;
    padding: 8px 8px 8px 8px;
    outline: 0;
}
QListWidget#NavList::item {
    color: #C7D6E8;
    padding: 11px 14px;
    margin: 3px 0px;
    border-radius: 10px;
    border: 1px solid transparent;
}
QListWidget#NavList::item:hover { background: #143657; color: #FFFFFF; }
QListWidget#NavList::item:selected {
    background: #1C446E;
    color: #FFFFFF;
    border: 1px solid #2B5E92;
    font-weight: 600;
}
#SidebarFooter { color: #7E98B6; font-size: 8.5pt; padding: 10px 16px; }

/* ---------------- هدر صفحه ---------------- */
#PageHeader {
    background: #0B2545;
    border-radius: 14px;
}
#PageTitle { color: #FFFFFF; font-size: 16pt; font-weight: 700; }
#PageSubtitle { color: #A9C0D8; font-size: 9.5pt; }
#PageHeaderIcon { background: #1C446E; border-radius: 12px; }
#ClockLabel { color: #A9C0D8; font-size: 9.5pt; }

/* ---------------- کارت‌ها ---------------- */
QFrame#Card, QFrame#KpiCard {
    background: #FFFFFF;
    border: 1px solid #DDE3EC;
    border-radius: 14px;
}
QFrame#KpiCard:hover { border: 1px solid #B9C8DC; }
#KpiTitle { color: #68758A; font-size: 9.5pt; }
#KpiValue { color: #122033; font-size: 18pt; font-weight: 700; }
#KpiHint { color: #93A0B5; font-size: 8pt; }
#SectionTitle { font-size: 12pt; font-weight: 700; color: #122033; }
#SectionHint { color: #68758A; font-size: 9pt; }
#Chip {
    background: #EEF2F8; color: #3A4A60; border-radius: 10px;
    padding: 3px 10px; font-size: 8.5pt;
}

/* ---------------- دکمه‌ها ---------------- */
QPushButton {
    background: #FFFFFF;
    border: 1px solid #CBD5E3;
    border-radius: 9px;
    padding: 8px 16px;
    color: #1F2D42;
}
QPushButton:hover { background: #F5F8FC; border-color: #9FB3CC; }
QPushButton:pressed { background: #E8EEF7; }
QPushButton:disabled { color: #A4B0C2; background: #F2F5F9; border-color: #E1E7F0; }

QPushButton#Primary {
    background: #2E9E6B; border: 1px solid #26895C; color: #FFFFFF; font-weight: 600;
}
QPushButton#Primary:hover { background: #34AD76; }
QPushButton#Primary:pressed { background: #237A53; }

QPushButton#Info { background: #175CD3; border: 1px solid #1450B4; color: #FFFFFF; font-weight: 600; }
QPushButton#Info:hover { background: #2A6BE0; }

QPushButton#Warning { background: #F79009; border: 1px solid #D97E08; color: #FFFFFF; font-weight: 600; }
QPushButton#Danger { background: #D92D20; border: 1px solid #BC2418; color: #FFFFFF; font-weight: 600; }
QPushButton#Danger:hover { background: #E24333; }

QPushButton#Ghost { background: transparent; border: 1px solid #1C446E; color: #C7D6E8; }
QPushButton#Ghost:hover { background: #143657; color: #FFFFFF; }

QPushButton#IconBtn {
    background: #F4F7FB; border: 1px solid #DFE6F0; border-radius: 8px; padding: 5px;
}
QPushButton#IconBtn:hover { background: #E7EEF8; }

/* ---------------- فیلدها ---------------- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit, QTextEdit, QPlainTextEdit {
    background: #FFFFFF;
    border: 1px solid #CBD5E3;
    border-radius: 9px;
    padding: 7px 10px;
    selection-background-color: #175CD3;
    selection-color: #FFFFFF;
    min-height: 22px;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus,
QDateEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border: 2px solid #175CD3;
    padding: 6px 9px;
    background: #FCFEFF;
}
QLineEdit[invalid="true"], QComboBox[invalid="true"], QDoubleSpinBox[invalid="true"],
QSpinBox[invalid="true"], QDateEdit[invalid="true"], QTextEdit[invalid="true"] {
    border: 2px solid #D92D20;
    background: #FFF8F7;
}
QLineEdit[invalid="true"]:focus, QComboBox[invalid="true"]:focus,
QDoubleSpinBox[invalid="true"]:focus, QTextEdit[invalid="true"]:focus { border: 2px solid #D92D20; }

QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: none; border-left: 4px solid transparent; border-right: 4px solid transparent;
                        border-top: 5px solid #68758A; width: 0; height: 0; margin-left: 8px; }
QComboBox QAbstractItemView {
    background: #FFFFFF; border: 1px solid #CBD5E3; border-radius: 8px;
    padding: 4px; selection-background-color: #E8F1FD; selection-color: #122033;
    outline: 0;
}

QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button { width: 18px; border: none; background: transparent; }

QDateEdit::drop-down { border: none; width: 22px; }

#FieldLabel { color: #2A3A52; font-size: 9.5pt; font-weight: 600; }
#FieldError { color: #D92D20; font-size: 8.5pt; }
#FieldHint { color: #7C8AA0; font-size: 8.5pt; }
QLabel#Req { color: #D92D20; }

/* جستجو */
QLineEdit#SearchBox {
    border-radius: 10px; padding: 8px 12px 8px 34px; background: #FFFFFF;
}
QLineEdit#SearchBox:focus { padding: 7px 11px 7px 34px; }

/* ---------------- جدول‌ها ---------------- */
QTableWidget, QTableView {
    background: #FFFFFF;
    border: 1px solid #DDE3EC;
    border-radius: 12px;
    gridline-color: #EEF2F7;
    alternate-background-color: #FAFCFF;
    selection-background-color: #E8F1FD;
    selection-color: #122033;
    outline: 0;
}
QHeaderView::section {
    background: #F3F6FB;
    color: #41536D;
    border: none;
    border-bottom: 1px solid #DDE3EC;
    border-top: 1px solid #E7ECF4;
    padding: 9px 8px;
    font-weight: 600;
    font-size: 9.5pt;
}
QTableWidget::item { padding: 6px 8px; border-bottom: 1px solid #F1F4F9; }
QTableWidget::item:selected { background: #E8F1FD; }
QTableCornerButton::section { background: #F3F6FB; border: none; }

/* ---------------- نوار وضعیت ---------------- */
QStatusBar {
    background: #FFFFFF;
    border-top: 1px solid #DDE3EC;
    color: #4A5B74;
    font-size: 9pt;
    padding: 2px 10px;
}
QStatusBar QLabel { color: #4A5B74; font-size: 9pt; }
QStatusBar::item { border: none; }

/* ---------------- اسکرول‌بار ---------------- */
QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: #C6D2E1; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #A9BBD1; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: #C6D2E1; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }

/* ---------------- دیالوگ ---------------- */
QDialog#FormDialog { background: #F1F4F8; }
#DialogHeader { background: #0B2545; }
#DialogTitle { color: #FFFFFF; font-size: 13pt; font-weight: 700; }
#DialogSub { color: #A9C0D8; font-size: 9pt; }
#DialogBody { background: #F1F4F8; }
#DialogFooter { background: #FFFFFF; border-top: 1px solid #DDE3EC; }

QMessageBox { background: #FFFFFF; }
QMessageBox QLabel { color: #122033; font-size: 10.5pt; }

QToolTip {
    background: #0B2545; color: #FFFFFF; border: 1px solid #1B4B7A;
    border-radius: 6px; padding: 5px 8px;
}

QTabWidget::pane { border: 1px solid #DDE3EC; border-radius: 10px; background: #FFFFFF; top: -1px; }
QTabBar::tab {
    background: #E9EEF6; color: #46586F; padding: 8px 18px; margin-left: 4px;
    border-top-left-radius: 9px; border-top-right-radius: 9px; border: 1px solid #DDE3EC;
}
QTabBar::tab:selected { background: #FFFFFF; color: #0B2545; font-weight: 600; border-bottom-color: #FFFFFF; }

QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border: 1px solid #B6C4D8; border-radius: 5px; background: #FFFFFF; }
QCheckBox::indicator:checked { background: #2E9E6B; border-color: #26895C; image: none; }

QGroupBox {
    border: 1px solid #DDE3EC; border-radius: 12px; margin-top: 14px; padding: 14px 10px 10px 10px;
    background: #FFFFFF; font-weight: 600;
}
QGroupBox::title { subcontrol-origin: margin; right: 14px; padding: 0 6px; color: #2A3A52; }

/* برچسب‌های وضعیت */
QLabel#BadgeGreen { background: #E7F6EE; color: #1B7A4C; border-radius: 9px; padding: 3px 9px; font-size: 8.5pt; font-weight: 600; }
QLabel#BadgeOrange { background: #FEF3E2; color: #A85E05; border-radius: 9px; padding: 3px 9px; font-size: 8.5pt; font-weight: 600; }
QLabel#BadgeRed { background: #FDECEA; color: #B42318; border-radius: 9px; padding: 3px 9px; font-size: 8.5pt; font-weight: 600; }
QLabel#BadgeBlue { background: #E8F1FD; color: #144DB0; border-radius: 9px; padding: 3px 9px; font-size: 8.5pt; font-weight: 600; }
QLabel#BadgeGray { background: #EEF2F8; color: #43556E; border-radius: 9px; padding: 3px 9px; font-size: 8.5pt; font-weight: 600; }

/* صفحه‌ی قفل */
#LockPanel { background: #FFFFFF; border: 1px solid #DDE3EC; border-radius: 18px; }
#LockTitle { font-size: 16pt; font-weight: 700; color: #0B2545; }
#LockInput { font-size: 13pt; padding: 12px 14px; text-align: center; }
"""
