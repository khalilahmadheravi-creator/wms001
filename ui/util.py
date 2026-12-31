# -*- coding: utf-8 -*-
"""ابزارهای مشترک: قالب‌بندی اعداد، تاریخ شمسی، مسیر منابع، بارگذاری فونت."""
from __future__ import annotations

import os
import sys
from datetime import date, datetime
from typing import Optional

import jdatetime

# ---------------------------------------------------------------------------
# مسیر منابع (سازگار با PyInstaller --onefile)
# ---------------------------------------------------------------------------


def resource_path(*parts: str) -> str:
    base = getattr(sys, "_MEIPASS", None)
    if base is None:
        base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, *parts)


def asset_path(*parts: str) -> str:
    return resource_path("assets", *parts)


# ---------------------------------------------------------------------------
# اعداد و تاریخ
# ---------------------------------------------------------------------------

FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa_num(value, decimals: int = 0) -> str:
    """عدد را با جداکننده‌ی هزارگان و ارقام فارسی برمی‌گرداند."""
    if value is None or value == "":
        return "—"
    try:
        v = float(value)
    except (TypeError, ValueError):
        return str(value)
    if abs(v - round(v)) < 1e-9:
        s = f"{int(round(v)):,}"
    else:
        s = f"{v:,.{decimals}f}" if decimals else f"{v:,.2f}".rstrip("0").rstrip(".")
    return s.translate(FA_DIGITS)


def fa_int(value) -> str:
    try:
        return f"{int(round(float(value))):,}".translate(FA_DIGITS)
    except (TypeError, ValueError):
        return "—"


def to_fa_digits(text) -> str:
    return str(text).translate(FA_DIGITS)


def fa_date(iso: Optional[str], with_time: bool = False) -> str:
    """تاریخ ذخیره‌شده (YYYY-MM-DD) را به شمسی با ارقام فارسی تبدیل می‌کند."""
    if not iso:
        return "—"
    try:
        d = datetime.strptime(iso[:10], "%Y-%m-%d").date()
        j = jdatetime.date.fromgregorian(date=d)
        s = f"{j.year}/{j.month:02d}/{j.day:02d}"
        if with_time and len(iso) >= 16:
            s += " " + iso[11:16]
        return s.translate(FA_DIGITS)
    except Exception:
        return str(iso)


def today_iso() -> str:
    return date.today().isoformat()


def today_fa() -> str:
    return fa_date(today_iso())


def jalali_to_iso(text: str) -> Optional[str]:
    """«1405/10/09» یا «1405-10-09» را به YYYY-MM-DD میلادی تبدیل می‌کند."""
    if not text:
        return None
    s = str(text).strip().translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))
    s = s.replace("-", "/").replace(".", "/")
    parts = s.split("/")
    if len(parts) != 3:
        return None
    try:
        j = jdatetime.date(int(parts[0]), int(parts[1]), int(parts[2]))
        return j.togregorian().isoformat()
    except Exception:
        return None


def fa_datetime_now() -> str:
    now = datetime.now()
    j = jdatetime.datetime.fromgregorian(datetime=now)
    return f"{j.year}/{j.month:02d}/{j.day:02d} {now:%H:%M}".translate(FA_DIGITS)


def fa_month_label(iso_month: str) -> str:
    """«2026-12» -> «۱۴۰۵/۱۰» (ماه شمسی)"""
    try:
        y, m = iso_month.split("-")
        first = date(int(y), int(m), 1)
        j = jdatetime.date.fromgregorian(date=first)
        return f"{j.year}/{j.month:02d}".translate(FA_DIGITS)
    except Exception:
        return iso_month


def fa_month_name(iso_month: str) -> str:
    """نام ماه شمسی معادل؛ مثلاً «۱۴۰۵-۱۰» -> «۱۴۰۵ دی»"""
    try:
        y, m = iso_month.split("-")
        first = date(int(y), int(m), 1)
        j = jdatetime.date.fromgregorian(date=first)
        months = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                  "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
        return f"{months[j.month - 1]} {j.year}".translate(FA_DIGITS)
    except Exception:
        return iso_month
