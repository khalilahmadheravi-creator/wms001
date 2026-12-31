# -*- coding: utf-8 -*-
"""صفحه‌ی تولید (بچ‌ها)."""
from __future__ import annotations

from typing import Optional

from .base_page import CrudPage
from .util import fa_date, fa_num
from .widgets import Column, Field

QC_BADGE = {"تأیید شده": "green", "قرنطینه": "orange", "رد شده": "red", "در انتظار بازرسی": "gray"}


def qc_badge(row: dict):
    st = row.get("qc_status", "")
    return (st, QC_BADGE.get(st, "gray")) if st else None


class ProductionPage(CrudPage):
    title_text = "تولید"
    subtitle_text = "ثبت بچ‌های تولید با شماره‌ی خودکار PRD-000001 و وضعیت کیفی محاسبه‌شده"
    icon_name = "production"
    add_text = "افزودن تولید"
    dialog_icon = "production"
    dialog_subtitle = "شماره بچ هنگام ذخیره به‌صورت خودکار تولید می‌شود."
    search_placeholder = "جستجو در شماره بچ، محصول، سرپرست…"
    empty_text = "هنوز بچ تولیدی ثبت نشده است."

    def build_columns(self) -> list[Column]:
        return [
            Column("batch_no", "شماره بچ", 108, align="center"),
            Column("date", "تاریخ", 92, fmt=lambda r: fa_date(r["date"])),
            Column("product_name", "محصول", stretch=True, align="right"),
            Column("line", "خط تولید", 78, align="center"),
            Column("shift", "شیفت", 62, align="center"),
            Column("supervisor", "سرپرست", 100, align="right"),
            Column("quantity", "مقدار تولید", 90, fmt=lambda r: fa_num(r["quantity"])),
            Column("duration_h", "مدت (ساعت)", 84, fmt=lambda r: fa_num(r["duration_h"])),
            Column("qc_status", "وضعیت کیفی", 120, badge=qc_badge),
            Column("effective_scrap", "ضایعات مؤثر", 90, fmt=lambda r: fa_num(r["effective_scrap"])),
            Column("loaded", "بارگیری‌شده", 88, fmt=lambda r: fa_num(r["loaded"])),
            Column("remaining", "باقیمانده بچ", 96,
                   fmt=lambda r: fa_num(r["remaining"]) if r.get("remaining") is not None else "—"),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.productions_enriched(search)

    def build_fields(self, row: Optional[dict]) -> list:
        products = [(f"{p['code']} — {p['name']}", p["id"]) for p in self.db.list_products()]
        fields = []
        if row:
            fields.append(Field("batch_no", "شماره بچ", kind="readonly", default=row.get("batch_no", "")))
        fields += [
            Field("date", "تاریخ تولید", kind="date", required=True, default=None),
            Field("product_id", "کد محصول", kind="combo", required=True, options=products),
            Field("line", "خط تولید", kind="text", placeholder="مثلاً خط ۱", default=""),
            Field("shift", "شیفت", kind="combo",
                  options=[("صبح", "صبح"), ("عصر", "عصر"), ("شب", "شب")]),
            Field("supervisor", "سرپرست تولید", kind="text", placeholder="نام و نام خانوادگی", default=""),
            Field("quantity", "مقدار تولیدشده", kind="number", required=True,
                  placeholder="۰", validator=self._v_positive("مقدار تولید")),
            Field("duration_h", "مدت تولید (ساعت)", kind="number", required=True, default=0,
                  placeholder="۰", validator=self._v_non_neg),
            Field("notes", "ملاحظات", kind="textarea", span=2, default=""),
        ]
        return fields

    @staticmethod
    def _v_positive(label: str):
        def v(val, _all):
            try:
                if float(val) <= 0:
                    return f"{label} باید بزرگ‌تر از صفر باشد."
            except (TypeError, ValueError):
                return "عدد معتبر وارد کنید."
            return None
        return v

    @staticmethod
    def _v_non_neg(val, _all):
        try:
            if float(val) < 0:
                return "مدت تولید نمی‌تواند منفی باشد."
        except (TypeError, ValueError):
            return "عدد معتبر وارد کنید."
        return None

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        self.db.save_production(values, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_production(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"بچ {row['batch_no']} — {row['product_name']}"
