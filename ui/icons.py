# -*- coding: utf-8 -*-
"""آیکن‌های برداری SVG (رسم‌شده در کد، بدون فایل تصویری) + ساخت آیکن برنامه."""
from __future__ import annotations

import os

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from .util import asset_path

# مسیرهای SVG (۲۴×۲۴، خطی، نازک) — رنگ با currentColor جایگزین می‌شود.
_PATHS = {
    "dashboard": '<rect x="3" y="3" width="7" height="9" rx="1.5"/><rect x="14" y="3" width="7" height="5" rx="1.5"/>'
                 '<rect x="14" y="12" width="7" height="9" rx="1.5"/><rect x="3" y="16" width="7" height="5" rx="1.5"/>',
    "inventory": '<path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z"/><path d="M3 7.5 12 12l9-4.5"/><path d="M12 12v9"/>',
    "production": '<path d="M3 21V10l5 3V10l5 3V8l8 5v8z"/><path d="M7 21v-4h3v4"/><path d="M17 8V4"/>',
    "quality": '<path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z"/><path d="m9 12 2.2 2.2L15.5 10"/>',
    "scrap": '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/><path d="M10 11v6M14 11v6"/>',
    "loading": '<path d="M3 16V6h11v10"/><path d="M14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="2"/>'
               '<circle cx="17.5" cy="18" r="2"/>',
    "cans": '<path d="M5 8h14"/><path d="M6 8v11a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V8"/><path d="M8 8V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v3"/>',
    "receipts": '<path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "reports": '<path d="M4 20h16"/><rect x="5" y="11" width="3.5" height="6" rx="1"/>'
               '<rect x="10.3" y="7" width="3.5" height="10" rx="1"/><rect x="15.6" y="4" width="3.5" height="13" rx="1"/>',
    "settings": '<circle cx="12" cy="12" r="3.2"/><path d="M19.4 15a1.6 1.6 0 0 0 .32 1.77l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06'
                'a1.6 1.6 0 0 0-1.77-.32 1.6 1.6 0 0 0-.97 1.47V21a2 2 0 1 1-4 0v-.09'
                'a1.6 1.6 0 0 0-1.05-1.46 1.6 1.6 0 0 0-1.77.32l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06'
                'a1.6 1.6 0 0 0 .32-1.77 1.6 1.6 0 0 0-1.47-.97H3a2 2 0 1 1 0-4h.09a1.6 1.6 0 0 0 1.46-1.05'
                ' 1.6 1.6 0 0 0-.32-1.77l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.6 1.6 0 0 0 1.77.32H9'
                'a1.6 1.6 0 0 0 .97-1.47V3a2 2 0 1 1 4 0v.09a1.6 1.6 0 0 0 .97 1.47 1.6 1.6 0 0 0 1.77-.32'
                'l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.6 1.6 0 0 0-.32 1.77V9a1.6 1.6 0 0 0 1.47.97H21'
                'a2 2 0 1 1 0 4h-.09a1.6 1.6 0 0 0-1.47.97z"/>',
    "add": '<path d="M12 5v14M5 12h14"/>',
    "edit": '<path d="M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17z"/><path d="M14 7l3 3"/>',
    "delete": '<path d="M4 7h16"/><path d="M9 7V4h6v3"/><path d="M6 7l1 13h10l1-13"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.3-4.3"/>',
    "print": '<path d="M7 8V3h10v5"/><rect x="4" y="8" width="16" height="8" rx="2"/>'
             '<path d="M7 16h10v5H7z"/>',
    "excel": '<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/><path d="m9 12 5 6M14 12l-5 6"/>',
    "refresh": '<path d="M20 11a8 8 0 0 0-14.3-4.9L4 8"/><path d="M4 4v4h4"/>'
               '<path d="M4 13a8 8 0 0 0 14.3 4.9L20 16"/><path d="M20 20v-4h-4"/>',
    "backup": '<path d="M4 7a8 8 0 1 1 1.2 10"/><path d="M4 3v4h4"/><path d="M12 8v4l3 2"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "unlock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 7.5-2"/>',
    "filter": '<path d="M4 5h16l-6 7v6l-4 2v-8z"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/>'
             '<path d="m4 19 5-5 4 4 3-3 4 4"/>',
    "box": '<path d="M3 7v10l9 5 9-5V7l-9-5z"/><path d="M3 7l9 5 9-5"/><path d="M12 12v10"/>',
    "alert": '<path d="M12 3 2 20h20z"/><path d="M12 9v5"/><circle cx="12" cy="17" r=".6"/>',
    "check": '<path d="m4 12 5 5L20 6"/>',
    "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    "truck": '<path d="M3 16V6h11v10"/><path d="M14 10h4l3 3v3h-7z"/><circle cx="7" cy="18" r="2"/>'
             '<circle cx="17.5" cy="18" r="2"/>',
    "trash_bin": '<path d="M4 7h16"/><path d="M6 7l1 13h10l1-13"/><path d="M9 7V4h6v3"/>',
    "shield": '<path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z"/>',
    "factory": '<path d="M3 21V10l5 3V10l5 3V8l8 5v8z"/><path d="M7 21v-4h3v4"/><path d="M17 8V4"/>',
    "quarantine": '<path d="M12 3 4 6v6c0 4.5 3.4 8 8 9 4.6-1 8-4.5 8-9V6z"/><path d="M12 8v5M12 16v.5"/>',
    "rejected": '<circle cx="12" cy="12" r="9"/><path d="m8 8 8 8M16 8l-8 8"/>',
    "fire": '<path d="M12 3s5 4.5 5 9a5 5 0 0 1-10 0c0-1.5.7-2.8 1.5-3.8.3 1.4 1.2 2.2 2 2.2'
            'C12.5 8 12 5.5 12 3z"/>',
    "logout": '<path d="M10 4H5v16h5"/><path d="M15 8l4 4-4 4"/><path d="M19 12H9"/>',
}

_TEMPLATE = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" '
             'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
             'stroke-linejoin="round">{body}</svg>')

_icon_cache: dict[tuple, QIcon] = {}


def svg_pixmap(name: str, color: str = "#FFFFFF", size: int = 24, width: float = 1.8) -> QPixmap:
    body = _PATHS.get(name, _PATHS["box"])
    svg = _TEMPLATE.format(color=color, width=width, body=body).encode("utf-8")
    renderer = QSvgRenderer(QByteArray(svg))
    pm = QPixmap(QSize(size, size))
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p)
    p.end()
    return pm


def icon(name: str, color: str = "#FFFFFF", size: int = 24) -> QIcon:
    key = (name, color, size)
    if key not in _icon_cache:
        _icon_cache[key] = QIcon(svg_pixmap(name, color, size))
    return _icon_cache[key]


def app_icon_path() -> str:
    """مسیر icon.ico — اگر ساخته نشده باشد، در زمان اجرا از SVG ساخته می‌شود."""
    path = asset_path("icon.ico")
    if os.path.exists(path):
        return path
    fallback = asset_path("icon.png")
    if os.path.exists(fallback):
        return fallback
    return path


def make_app_pixmap(size: int = 256) -> QPixmap:
    """آیکن برنامه: مربع سرمه‌ای گردگوشه با بطری/قوطی و برگ سبز."""
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QBrush, QLinearGradient, QPen, QFont, QPainterPath

    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)

    path = QPainterPath()
    radius = size * 0.22
    path.addRoundedRect(QRectF(0, 0, size, size), radius, radius)
    grad = QLinearGradient(0, 0, size, size)
    grad.setColorAt(0.0, QColor("#123A63"))
    grad.setColorAt(1.0, QColor("#0B2545"))
    p.fillPath(path, QBrush(grad))

    # قوطی
    body = QRectF(size * 0.30, size * 0.30, size * 0.40, size * 0.50)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#FFFFFF"))
    p.drawRoundedRect(body, size * 0.06, size * 0.06)
    p.setBrush(QColor("#2E9E6B"))
    p.drawRect(QRectF(size * 0.30, size * 0.46, size * 0.40, size * 0.14))
    p.setBrush(QColor("#F79009"))
    p.drawEllipse(QRectF(size * 0.36, size * 0.22, size * 0.28, size * 0.10))
    p.setBrush(QColor("#0B2545"))
    p.drawRoundedRect(QRectF(size * 0.42, size * 0.17, size * 0.16, size * 0.07), 4, 4)
    p.end()
    return pm


def write_ico(dest: str, sizes=(16, 24, 32, 48, 64, 128, 256)) -> bool:
    """ساخت icon.ico چندسایزی از تصویر برداری."""
    try:
        from PIL import Image
        from PySide6.QtCore import QBuffer, QIODevice

        pms = []
        for s in sizes:
            pm = make_app_pixmap(s)
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            pm.save(buf, "PNG")
            buf.close()
            png = bytes(buf.data())
            from io import BytesIO
            pms.append(Image.open(BytesIO(png)).convert("RGBA"))
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        pms[-1].save(dest, format="ICO", sizes=[(s, s) for s in sizes])
        return True
    except Exception:
        return False
