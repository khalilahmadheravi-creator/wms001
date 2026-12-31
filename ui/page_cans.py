# -*- coding: utf-8 -*-
"""صفحه‌ی انواع قوطی/سرپوش و دریافت‌ها."""
from __future__ import annotations

from typing import Optional

from .base_page import CrudPage
from .util import fa_date, fa_num
from .widgets import Column, Field

STOCK_BADGE = {"موجود": "green", "کمبود": "orange", "تمام‌شده": "red"}
COND_BADGE = {"سالم": "green", "آسیب‌دیده": "orange", "قرنطینه": "blue"}


def stock_badge(row: dict):
    st = row.get("status", "")
    return (st, STOCK_BADGE.get(st, "gray")) if st else None


def cond_badge(row: dict):
    st = row.get("condition", "")
    return (st, COND_BADGE.get(st, "gray")) if st else None


class CansPage(CrudPage):
    title_text = "انواع قوطی و سرپوش"
    subtitle_text = "اقلام بسته‌بندی: قوطی خالی و سرپوش با برند، اندازه و حداقل موجودی"
    icon_name = "cans"
    add_text = "افزودن قلم"
    dialog_icon = "cans"
    dialog_subtitle = "مشخصات قلم بسته‌بندی را وارد کنید."
    search_placeholder = "جستجو در کد، نام، برند، تأمین‌کننده…"
    empty_text = "هنوز قلمی ثبت نشده است."

    def build_columns(self) -> list[Column]:
        return [
            Column("code", "کد قلم", 96, align="center"),
            Column("name", "نام قلم", stretch=True, align="right"),
            Column("item_type", "نوع قلم", 96, align="center"),
            Column("brand", "برند", 96, align="center"),
            Column("size", "اندازه", 80, align="center"),
            Column("unit", "واحد", 64, align="center"),
            Column("supplier", "تأمین‌کننده پیش‌فرض", 150, align="right"),
            Column("stock", "موجودی سالم", 96, fmt=lambda r: fa_num(r["stock"])),
            Column("min_stock", "حداقل موجودی", 96, fmt=lambda r: fa_num(r["min_stock"])),
            Column("status", "وضعیت", 88, badge=stock_badge),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.list_cans(search)

    def build_fields(self, row: Optional[dict]) -> list:
        self._editing_id = row["id"] if row else None
        return [
            Field("code", "کد قلم", kind="text", required=True, placeholder="مثلاً CAN-330",
                  validator=self._v_code),
            Field("name", "نام قلم", kind="text", required=True, placeholder="مثلاً قوطی آلومینیومی ۳۳۰"),
            Field("item_type", "نوع قلم", kind="combo", required=True,
                  options=[("قوطی خالی", "قوطی خالی"), ("سرپوش", "سرپوش")]),
            Field("brand", "برند", kind="text", placeholder="مثلاً اکسیر", default=""),
            Field("size", "اندازه", kind="text", placeholder="مثلاً 330ml", default=""),
            Field("unit", "واحد", kind="combo",
                  options=[("عدد", "عدد"), ("کارتن", "کارتن"), ("بسته", "بسته")]),
            Field("supplier", "تأمین‌کننده پیش‌فرض", kind="text", default=""),
            Field("min_stock", "حداقل موجودی", kind="number", required=True, default=0,
                  validator=self._v_non_neg),
        ]

    @staticmethod
    def _v_non_neg(val, _all):
        try:
            if float(val) < 0:
                return "حداقل موجودی نمی‌تواند منفی باشد."
        except (TypeError, ValueError):
            return "عدد معتبر وارد کنید."
        return None

    def _v_code(self, val, _all):
        txt = str(val).strip()
        if len(txt) < 2:
            return "کد قلم باید حداقل ۲ نویسه باشد."
        cur_id = getattr(self, "_editing_id", None)
        for c in self.db.list_cans():
            if c["code"].lower() == txt.lower() and c["id"] != cur_id:
                return "این کد قلم قبلاً ثبت شده است."
        return None

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        self.db.save_can(values, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_can(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"{row['code']} — {row['name']}"


class CanReceiptsPage(CrudPage):
    title_text = "دریافت قوطی و سرپوش"
    subtitle_text = "موجودی هر قلم برابر است با جمع مقدارهای «سالم» در دریافت‌ها"
    icon_name = "receipts"
    add_text = "افزودن دریافت"
    dialog_icon = "receipts"
    dialog_subtitle = "اطلاعات فاکتور و لات دریافت را وارد کنید."
    search_placeholder = "جستجو در کد قلم، تأمین‌کننده، فاکتور، لات…"
    empty_text = "هنوز دریافتی ثبت نشده است."

    def build_columns(self) -> list[Column]:
        return [
            Column("date", "تاریخ", 92, fmt=lambda r: fa_date(r["date"])),
            Column("can_code", "کد قلم", 90, align="center"),
            Column("can_name", "نام قلم", stretch=True, align="right"),
            Column("supplier", "تأمین‌کننده", 130, align="right"),
            Column("invoice_no", "شماره فاکتور", 96, align="center"),
            Column("lot_no", "شماره بچ/لات", 96, align="center"),
            Column("quantity", "مقدار", 80, fmt=lambda r: fa_num(r["quantity"])),
            Column("condition", "وضعیت کیفی", 96, badge=cond_badge),
            Column("receiver", "تحویل‌گیرنده", 100, align="right"),
            Column("notes", "ملاحظات", 120, align="right"),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.list_can_receipts(search)

    def build_fields(self, row: Optional[dict]) -> list:
        cans = [(f"{c['code']} — {c['name']}", c["id"]) for c in self.db.list_cans()]
        return [
            Field("date", "تاریخ دریافت", kind="date", required=True),
            Field("can_id", "کد قلم", kind="combo", required=True, options=cans),
            Field("supplier", "تأمین‌کننده", kind="text", default=""),
            Field("invoice_no", "شماره فاکتور", kind="text", default=""),
            Field("lot_no", "شماره بچ/لات", kind="text", default=""),
            Field("quantity", "مقدار", kind="number", required=True, placeholder="۰",
                  validator=self._v_positive),
            Field("condition", "وضعیت کیفی", kind="combo", required=True,
                  options=[("سالم", "سالم"), ("آسیب‌دیده", "آسیب‌دیده"), ("قرنطینه", "قرنطینه")]),
            Field("receiver", "تحویل‌گیرنده", kind="text", default=""),
            Field("notes", "ملاحظات", kind="textarea", span=2, default=""),
        ]

    @staticmethod
    def _v_positive(val, _all):
        try:
            if float(val) <= 0:
                return "مقدار دریافت باید بزرگ‌تر از صفر باشد."
        except (TypeError, ValueError):
            return "عدد معتبر وارد کنید."
        return None

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        self.db.save_can_receipt(values, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_can_receipt(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"دریافت {row['can_name']} به مقدار {row['quantity']:g}"
