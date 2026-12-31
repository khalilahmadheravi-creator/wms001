# -*- coding: utf-8 -*-
"""صفحه‌ی بارگیری با اعتبارسنجی بچ تأییدشده و مقدار باقیمانده."""
from __future__ import annotations

from typing import Optional

from PySide6.QtWidgets import QMessageBox

from .base_page import CrudPage
from .util import fa_date, fa_num
from .widgets import Column, Field


class LoadingPage(CrudPage):
    title_text = "بارگیری"
    subtitle_text = "بارگیری فقط از بچ تأییدشده و تا سقف باقیمانده‌ی همان بچ مجاز است"
    icon_name = "loading"
    add_text = "افزودن بارگیری"
    dialog_icon = "loading"
    dialog_subtitle = "شماره بچ را انتخاب کنید؛ موجودی باقیمانده‌ی بچ کنار هر گزینه نمایش داده می‌شود."
    search_placeholder = "جستجو در بچ، مشتری، مقصد، وسیله نقلیه…"
    empty_text = "هنوز بارگیری‌ای ثبت نشده است."

    def build_columns(self) -> list[Column]:
        return [
            Column("date", "تاریخ", 92, fmt=lambda r: fa_date(r["date"])),
            Column("batch_no", "شماره بچ", 104, align="center"),
            Column("product_name", "محصول", stretch=True, align="right"),
            Column("customer", "مشتری", 120, align="right"),
            Column("destination", "مقصد", 110, align="right"),
            Column("vehicle_no", "وسیله نقلیه", 90, align="center"),
            Column("driver", "راننده", 96, align="right"),
            Column("quantity", "مقدار", 76, fmt=lambda r: fa_num(r["quantity"])),
            Column("loading_supervisor", "سرپرست بارگیری", 110, align="right"),
            Column("authorized_by", "مجاز توسط", 96, align="right"),
            Column("delivery_ref", "شماره مرجع", 96, align="center"),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.list_loadings(search)

    def _batch_options(self, all_vals: dict = None) -> list:
        """بچ‌های تأییدشده با نمایش باقیمانده‌ی دقیق کنار هر گزینه."""
        opts = []
        for b in self.db.productions_enriched():
            if b["qc_status"] != "تأیید شده":
                continue
            rem = b.get("remaining")
            if rem is None:
                continue
            label = f"{b['batch_no']} — {b['product_name']} | باقیمانده: {fa_num(rem)}"
            opts.append((label, b["id"]))
        if not opts:
            opts = [("— هیچ بچ تأییدشده‌ای با موجودی باقیمانده وجود ندارد —", None)]
        return opts

    def build_fields(self, row: Optional[dict]) -> list:
        return [
            Field("date", "تاریخ بارگیری", kind="date", required=True),
            Field("batch_id", "شماره بچ", kind="combo", required=True,
                  options=self._batch_options, validator=self._v_batch),
            Field("destination", "مقصد", kind="text", placeholder="مثلاً شهرک صنعتی", default=""),
            Field("customer", "مشتری", kind="text", required=True,
                  placeholder="نام مشتری", default=""),
            Field("vehicle_no", "شماره وسیله نقلیه", kind="text", placeholder="مثلاً ۱۲۳ ب ۴۵", default=""),
            Field("driver", "راننده", kind="text", placeholder="نام راننده", default=""),
            Field("quantity", "مقدار", kind="number", required=True, placeholder="۰",
                  validator=self._v_quantity),
            Field("loading_supervisor", "سرپرست بارگیری", kind="text", default=""),
            Field("authorized_by", "مجاز توسط", kind="text", default=""),
            Field("delivery_ref", "شماره مرجع تحویل", kind="text", default=""),
        ]

    def _v_batch(self, val, all_vals):
        if not val:
            return "هیچ بچ تأییدشده‌ای با موجودی باقیمانده وجود ندارد."
        return None

    def _v_quantity(self, val, all_vals):
        try:
            q = float(val)
        except (TypeError, ValueError):
            return "عدد معتبر وارد کنید."
        if q <= 0:
            return "مقدار بارگیری باید بزرگ‌تر از صفر باشد."
        bid = all_vals.get("batch_id")
        if not bid:
            return None
        try:
            rem = self.db.batch_remaining(int(bid))
        except Exception:
            rem = None
        if rem is None:
            return "این بچ تأیید نشده است و بارگیری از آن مجاز نیست."
        if q > rem + 1e-9:
            return f"مقدار بیش از موجودی باقیمانده‌ی بچ است. باقیمانده‌ی دقیق: {fa_num(rem)}"
        return None

    def _row_values(self, row: dict) -> dict:
        v = dict(row)
        return v

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        self.db.save_loading(values, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_loading(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"بارگیری {row['batch_no']} برای {row['customer']} به مقدار {row['quantity']:g}"
