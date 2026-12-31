# -*- coding: utf-8 -*-
"""صفحه‌ی ضایعات."""
from __future__ import annotations

from typing import Optional

from .base_page import CrudPage
from .util import fa_date, fa_num
from .widgets import Column, Field


def stage_badge(row: dict):
    st = row.get("stage", "")
    kind = {"تولید": "blue", "بارگیری": "orange", "انبار": "red"}.get(st, "gray")
    return (st, kind) if st else None


def impact_badge(row: dict):
    return ("کسر از موجودی", "red") if row.get("affects_stock") else ("فقط اطلاعاتی", "gray")


class ScrapPage(CrudPage):
    title_text = "ضایعات"
    subtitle_text = "ضایعات تولید فقط اطلاعاتی است؛ ضایعات بارگیری و انبار از موجودی کسر می‌شود"
    icon_name = "scrap"
    add_text = "افزودن ضایعات"
    dialog_icon = "scrap"
    dialog_subtitle = "مرحله‌ی وقوع ضایعات تعیین می‌کند که از موجودی کسر شود یا نه."
    search_placeholder = "جستجو در کالا، مرحله، دلیل، مسئول…"
    empty_text = "هنوز ضایعاتی ثبت نشده است."

    def build_columns(self) -> list[Column]:
        return [
            Column("date", "تاریخ", 92, fmt=lambda r: fa_date(r["date"])),
            Column("stage", "مرحله", 84, badge=stage_badge),
            Column("product_code", "کد کالا", 88, align="center"),
            Column("product_name", "نام کالا", stretch=True, align="right"),
            Column("batch_no", "شماره بچ", 100, align="center",
                   fmt=lambda r: r.get("batch_no") or "—"),
            Column("quantity", "مقدار", 74, fmt=lambda r: fa_num(r["quantity"])),
            Column("reason", "دلیل", 160, align="right"),
            Column("responsible", "مسئول", 96, align="right"),
            Column("affects_stock", "اثر بر موجودی", 112, badge=impact_badge),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.list_scraps(search)

    def build_fields(self, row: Optional[dict]) -> list:
        products = [(f"{p['code']} — {p['name']}", p["id"]) for p in self.db.list_products()]
        return [
            Field("date", "تاریخ", kind="date", required=True),
            Field("stage", "مرحله", kind="combo", required=True,
                  options=[("تولید", "تولید"), ("بارگیری", "بارگیری"), ("انبار", "انبار")],
                  hint="ضایعات «تولید» از موجودی کسر نمی‌شود."),
            Field("product_id", "کد کالا", kind="combo", required=True, options=products),
            Field("batch_id", "شماره بچ (اختیاری)", kind="combo", options=self._batch_options,
                  depends_on="product_id"),
            Field("quantity", "مقدار", kind="number", required=True, placeholder="۰",
                  validator=self._v_positive),
            Field("responsible", "مسئول", kind="text", placeholder="نام مسئول", default=""),
            Field("reason", "دلیل", kind="text", span=2, required=True,
                  placeholder="مثلاً شکستگی در انبار"),
        ]

    def _batch_options(self, all_vals: dict = None) -> list:
        """بچ‌های همان کالای انتخاب‌شده + گزینه‌ی خالی."""
        opts = [("— بدون بچ —", None)]
        pid = (all_vals or {}).get("product_id")
        if not pid:
            return opts
        for b in self.db.productions_enriched():
            if int(b["product_id"]) == int(pid):
                opts.append((f"{b['batch_no']} — {b['product_name']}", b["id"]))
        return opts

    @staticmethod
    def _v_positive(val, _all):
        try:
            if float(val) <= 0:
                return "مقدار ضایعات باید بزرگ‌تر از صفر باشد."
        except (TypeError, ValueError):
            return "عدد معتبر وارد کنید."
        return None

    def _on_open_hook(self, dlg):
        pass

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        self.db.save_scrap(values, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_scrap(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"ضایعات {row['product_name']} به مقدار {row['quantity']:g}"
