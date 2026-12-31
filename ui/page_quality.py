# -*- coding: utf-8 -*-
"""صفحه‌ی کنترل کیفی (بازرسی بچ‌ها)."""
from __future__ import annotations

from typing import Optional

from .base_page import CrudPage
from .util import fa_date
from .widgets import Column, Field

QC_BADGE = {"تأیید شده": "green", "قرنطینه": "orange", "رد شده": "red"}


def result_badge(row: dict):
    st = row.get("result", "")
    return (st, QC_BADGE.get(st, "gray")) if st else None


class QualityPage(CrudPage):
    title_text = "کنترل کیفی"
    subtitle_text = "آخرین بازرسی هر بچ (بر اساس تاریخ) وضعیت فعلی آن را تعیین می‌کند"
    icon_name = "quality"
    add_text = "افزودن بازرسی"
    dialog_icon = "quality"
    dialog_subtitle = "نتیجه‌ی بازرسی، دلیل و اقدام اصلاحی را ثبت کنید."
    search_placeholder = "جستجو در شماره بچ، بازرس، نتیجه…"
    empty_text = "هنوز بازرسی‌ای ثبت نشده است."

    COLUMNS = [
        ("date", "تاریخ بازرسی", 96),
        ("batch_no", "شماره بچ", 108),
        ("product_name", "محصول", 0),
        ("inspector", "بازرس", 100),
        ("result", "نتیجه", 100),
        ("reason", "دلیل", 150),
        ("corrective_action", "اقدام اصلاحی", 130),
        ("recheck_date", "بازبینی مجدد", 96),
    ]

    def build_columns(self) -> list[Column]:
        return [
            Column("date", "تاریخ بازرسی", 96, fmt=lambda r: fa_date(r["date"])),
            Column("batch_no", "شماره بچ", 108, align="center"),
            Column("product_name", "محصول", stretch=True, align="right"),
            Column("inspector", "بازرس", 100, align="right"),
            Column("result", "نتیجه", 100, badge=result_badge),
            Column("reason", "دلیل", 150, align="right"),
            Column("corrective_action", "اقدام اصلاحی", 130, align="right"),
            Column("recheck_date", "بازبینی مجدد", 96,
                   fmt=lambda r: fa_date(r["recheck_date"]) if r.get("recheck_date") else "—"),
        ]

    def load_rows(self, search: str = "") -> list[dict]:
        return self.db.list_inspections(search)

    def build_fields(self, row: Optional[dict]) -> list:
        batches = []
        for b in self.db.productions_enriched():
            label = f"{b['batch_no']} — {b['product_name']} (مقدار {b['quantity']:g})"
            batches.append((label, b["id"]))
        return [
            Field("date", "تاریخ بازرسی", kind="date", required=True),
            Field("batch_id", "شماره بچ", kind="combo", required=True, options=batches),
            Field("inspector", "بازرس", kind="text", placeholder="نام بازرس", default=""),
            Field("result", "نتیجه‌ی بازرسی", kind="combo", required=True,
                  options=[("تأیید شده", "تأیید شده"), ("قرنطینه", "قرنطینه"), ("رد شده", "رد شده")],
                  validator=self._v_result),
            Field("reason", "دلیل (در صورت عدم تأیید)", kind="text", span=2,
                  placeholder="مثلاً تست میکروبی ناموفق", default="",
                  validator=self._v_reason),
            Field("corrective_action", "اقدام اصلاحی", kind="text", span=2,
                  placeholder="مثلاً بازبینی خط پرکن", default=""),
            Field("recheck_date", "تاریخ بازبینی مجدد (برای قرنطینه)", kind="date", span=2),
        ]

    def _v_result(self, val, all_vals):
        if not val:
            return "نتیجه‌ی بازرسی را انتخاب کنید."
        return None

    def _v_reason(self, val, all_vals):
        result = all_vals.get("result")
        if result in ("قرنطینه", "رد شده") and not str(val or "").strip():
            return "برای نتیجه‌ی غیر از «تأیید شده»، دلیل الزامی است."
        return None

    def _row_values(self, row: dict) -> dict:
        v = dict(row)
        v["recheck_date"] = row.get("recheck_date") or ""
        return v

    def save_row(self, values: dict, row: Optional[dict]) -> None:
        keys = {"date", "batch_id", "inspector", "result", "reason", "corrective_action", "recheck_date"}
        payload = {k: values.get(k) for k in keys}
        if row:
            payload["batch_id"] = row["batch_id"]
        self.db.save_inspection(payload, row["id"] if row else None)

    def delete_row(self, row: dict) -> None:
        self.db.delete_inspection(row["id"])

    def _delete_label(self, row: dict) -> str:
        return f"بازرسی {row['batch_no']} مورخ {fa_date(row['date'])}"
