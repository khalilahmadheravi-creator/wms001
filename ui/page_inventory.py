# -*- coding: utf-8 -*-
"""صفحه‌ی موجودی (محصولات + ستون‌های محاسبه‌شده)."""
from __future__ import annotations

from typing import Optional

from . import icons
from .base_page import CrudPage
from .theme import BLUE, GREEN, MUTED, ORANGE, RED
from .util import fa_num
from .widgets import Column, Field

BADGE = {
    "موجود": "green", "کمبود": "orange", "تمام‌شده": "red",
}


def stock_badge(row: dict):
    st = row.get("status", "")
    return (st, BADGE.get(st, "gray")) if st else None


class InventoryPage(CrudPage):
    title_text = "موجودی"
    subtitle_text = "موجودی محاسبه‌شده: اول دوره + تولید تأییدشده − بارگیری − ضایعات مؤثر"
    icon_name = "inventory"
    add_text = "افزودن کالا"
    dialog_icon = "box"
    dialog_subtitle = "اطلاعات پایه‌ی کالا را وارد کنید؛ ستون‌های محاسبه‌شده خودکار به‌روز می‌شوند."
    search_placeholder = "جستجو در کد یا نام کالا…"
    empty_text = "هنوز کالایی ثبت نشده است. با دکمه‌ی «افزودن کالا» شروع کنید."

    def build_columns(self) -> list[Column]:
        return [
            Column("code", "کد کالا", 100, align="center"),
            Column("name", "نام کالا", stretch=True, align="right"),
            Column("unit", "واحد", 70, align="center"),
            Column("opening_balance", "اول دوره", 86, fmt=lambda r: fa_num(r["opening_balance"])),
            Column("approved_production", "تولید تأییدشده", 110, fmt=lambda r: fa_num(r["approved_production"])),
            Column("total_loaded", "کل بارگیری", 90, fmt=lambda r: fa_num(r["total_loaded"])),
            Column("effective_scrap", "ضایعات مؤثر", 90, fmt=lambda r: fa_num(r["effective_scrap"])),
            Column("current_stock", "موجودی فعلی", 100, fmt=lambda r: fa_num(r["current_stock"])),
            Column("min_stock", "حداقل", 72, fmt=lambda r: fa_num(r["min_stock"])),
            Column("status", "وضعیت", 90, badge=stock_badge),
            Column("quarantine", "قرنطینه", 82, fmt=lambda r: fa_num(r["quarantine"])),
            Column("rejected", "ردشده", 72, fmt=lambda r: fa_num(r["rejected"])),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.inventory_rows(search)

    def build_fields(self, row: Optional[dict]) -> list:
        self._editing_id = row["id"] if row else None
        return [
            Field("code", "کد کالا", kind="text", required=True,
                  placeholder="مثلاً DRK-001", validator=self._v_code),
            Field("name", "نام کالا", kind="text", required=True,
                  placeholder="مثلاً نوشابه کولا ۳۳۰ میلی‌لیتر"),
            Field("unit", "واحد", kind="combo", required=True,
                  options=[("عدد", "عدد"), ("کارتن", "کارتن"), ("لیتر", "لیتر"),
                           ("کیلوگرم", "کیلوگرم"), ("بسته", "بسته")]),
            Field("opening_balance", "موجودی اول دوره", kind="number", required=True,
                  default=0, placeholder="۰",
                  validator=self._v_non_negative("موجودی اول دوره")),
            Field("min_stock", "حداقل موجودی", kind="number", required=True,
                  default=0, placeholder="۰",
                  validator=self._v_non_negative("حداقل موجودی")),
            Field("notes", "ملاحظات", kind="textarea", span=2, default=""),
        ]

    @staticmethod
    def _v_non_negative(label: str):
        def v(val, _all):
            try:
                if float(val) < 0:
                    return f"{label} نمی‌تواند منفی باشد."
            except (TypeError, ValueError):
                return "عدد معتبر وارد کنید."
            return None
        return v

    def _v_code(self, val, _all):
        txt = str(val).strip()
        if len(txt) < 2:
            return "کد کالا باید حداقل ۲ نویسه باشد."
        if " " in txt:
            return "کد کالا نباید فاصله داشته باشد."
        cur_id = getattr(self, "_editing_id", None)
        for p in self.db.list_products():
            if p["code"].lower() == txt.lower() and p["id"] != cur_id:
                return "این کد کالا قبلاً ثبت شده است."
        return None

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        self.db.save_product(values, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_product(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"{row['code']} — {row['name']}"
