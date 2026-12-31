# -*- coding: utf-8 -*-
"""داشبورد: ۱۰ کارت KPI، جدول هشدار کمبود، آخرین بارگیری‌ها و سه نمودار matplotlib."""
from __future__ import annotations

import matplotlib
matplotlib.use("QtAgg")

import arabic_reshaper
from bidi.algorithm import get_display
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea,
                               QSizePolicy, QVBoxLayout, QWidget)

from . import icons
from .theme import (BLUE, BLUE_SOFT, BORDER, CARD, GREEN, GREEN_SOFT, MUTED, NAVY, ORANGE,
                    ORANGE_SOFT, RED, RED_SOFT, TEXT)
from .util import fa_date, fa_month_name, fa_num, fa_datetime_now
from .widgets import Column, DataTable, KpiCard, PageHeader

# فونت فارسی برای matplotlib
from .util import asset_path
import os
from matplotlib import font_manager

_FONT_READY = False


def _setup_mpl_font():
    global _FONT_READY
    if _FONT_READY:
        return
    for fn in ("Vazirmatn-Regular.ttf", "Vazirmatn-Medium.ttf", "Vazirmatn-Bold.ttf"):
        p = asset_path("fonts", fn)
        if os.path.exists(p):
            try:
                font_manager.fontManager.addfont(p)
            except Exception:
                pass
    matplotlib.rcParams["font.family"] = "Vazirmatn"
    matplotlib.rcParams["axes.unicode_minus"] = False
    _FONT_READY = True


def fa(text: str) -> str:
    """شکل‌دهی حروف فارسی برای matplotlib."""
    try:
        return get_display(arabic_reshaper.reshape(str(text)))
    except Exception:
        return str(text)


class ChartCanvas(FigureCanvasQTAgg):
    def __init__(self, height: float = 2.6, parent=None):
        _setup_mpl_font()
        self.fig = Figure(figsize=(4, height), dpi=100)
        self.fig.patch.set_facecolor(CARD)
        super().__init__(self.fig)
        self.setParent(parent)
        self.setMinimumHeight(int(height * 100))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setStyleSheet("background: transparent;")


class ChartCard(QFrame):
    def __init__(self, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 12, 14, 10)
        lay.setSpacing(2)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        s = QLabel(subtitle)
        s.setObjectName("SectionHint")
        lay.addWidget(t)
        lay.addWidget(s)
        self.canvas = ChartCanvas(parent=self)
        lay.addWidget(self.canvas, 1)


class DashboardPage(QWidget):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.db = app.db

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 12)
        outer.setSpacing(10)

        self.header = PageHeader("داشبورد", "نمای کلی تولید، موجودی و بارگیری کارخانه", "dashboard")
        outer.addWidget(self.header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        outer.addWidget(scroll, 1)

        content = QWidget()
        scroll.setWidget(content)
        root = QVBoxLayout(content)
        root.setContentsMargins(0, 0, 6, 6)
        root.setSpacing(12)

        # ---- کارت‌های KPI ----
        self.kpi_grid = QGridLayout()
        self.kpi_grid.setHorizontalSpacing(10)
        self.kpi_grid.setVerticalSpacing(10)
        self.kpi_cards: dict[str, KpiCard] = {}
        specs = [
            ("total_items", "کل اقلام", "box", BLUE, BLUE_SOFT, "کالای ثبت‌شده"),
            ("total_stock", "موجودی کل فعلی", "inventory", NAVY, "#E8EDF5", "جمع موجودی کالاها"),
            ("approved_this_month", "تولید تأییدشده این ماه", "production", GREEN, GREEN_SOFT, "ماه جاری"),
            ("loading_this_month", "بارگیری این ماه", "loading", BLUE, BLUE_SOFT, "ماه جاری"),
            ("low_or_out", "کالای کمبود / تمام‌شده", "alert", ORANGE, ORANGE_SOFT, "نیازمند تأمین"),
            ("quarantine", "مقدار در قرنطینه", "quarantine", ORANGE, ORANGE_SOFT, "در انتظار تعیین تکلیف"),
            ("rejected", "مقدار ردشده کیفی", "rejected", RED, RED_SOFT, "عدم تأیید بازرسی"),
            ("scrap_this_month", "ضایعات این ماه", "scrap", RED, RED_SOFT, "بارگیری و انبار"),
            ("pending_inspections", "بازرسی در انتظار", "clock", BLUE, BLUE_SOFT, "بچ‌های بدون بازرسی"),
            ("can_stock", "موجودی قوطی/سرپوش سالم", "cans", GREEN, GREEN_SOFT, "جمع اقلام سالم"),
        ]
        for i, (key, title, ic, color, soft, hint) in enumerate(specs):
            card = KpiCard(title, "—", ic, color, soft, hint)
            self.kpi_cards[key] = card
            self.kpi_grid.addWidget(card, i // 5, i % 5)
        for c in range(5):
            self.kpi_grid.setColumnStretch(c, 1)
        root.addLayout(self.kpi_grid)

        # ---- نمودارها ----
        charts = QHBoxLayout()
        charts.setSpacing(10)
        self.chart_month = ChartCard("تولید تأییدشده و بارگیری ماهانه", "شش ماه اخیر")
        self.chart_donut = ChartCard("وضعیت موجودی کالاها", "موجود / کمبود / تمام‌شده")
        self.chart_top = ChartCard("بیشترین موجودی کالاها", "شش کالای نخست")
        charts.addWidget(self.chart_month, 5)
        charts.addWidget(self.chart_donut, 3)
        charts.addWidget(self.chart_top, 4)
        root.addLayout(charts)

        # ---- جدول‌ها ----
        tables = QHBoxLayout()
        tables.setSpacing(10)

        low_card = QFrame()
        low_card.setObjectName("Card")
        ll = QVBoxLayout(low_card)
        ll.setContentsMargins(14, 12, 14, 12)
        ll.setSpacing(6)
        lt = QLabel("هشدار کالاهای کمبود و تمام‌شده")
        lt.setObjectName("SectionTitle")
        ll.addWidget(lt)
        self.low_table = DataTable([
            Column("code", "کد کالا", 90),
            Column("name", "نام کالا", stretch=True, align="right"),
            Column("current_stock", "موجودی فعلی", 96, fmt=lambda r: fa_num(r["current_stock"])),
            Column("min_stock", "حداقل", 70, fmt=lambda r: fa_num(r["min_stock"])),
            Column("status", "وضعیت", 86,
                   badge=lambda r: (r["status"], {"کمبود": "orange", "تمام‌شده": "red"}.get(r["status"], "gray"))),
        ], show_actions=False, empty_text="هیچ کالایی در وضعیت کمبود یا تمام‌شده نیست. 👌")
        self.low_table.table.setMinimumHeight(210)
        ll.addWidget(self.low_table)
        tables.addWidget(low_card, 5)

        load_card = QFrame()
        load_card.setObjectName("Card")
        lc = QVBoxLayout(load_card)
        lc.setContentsMargins(14, 12, 14, 12)
        lc.setSpacing(6)
        lct = QLabel("آخرین بارگیری‌ها")
        lct.setObjectName("SectionTitle")
        lc.addWidget(lct)
        self.load_table = DataTable([
            Column("date", "تاریخ", 88, fmt=lambda r: fa_date(r["date"])),
            Column("batch_no", "شماره بچ", 100),
            Column("customer", "مشتری", stretch=True, align="right"),
            Column("quantity", "مقدار", 76, fmt=lambda r: fa_num(r["quantity"])),
            Column("vehicle_no", "وسیله", 84),
        ], show_actions=False, empty_text="هنوز بارگیری‌ای ثبت نشده است.")
        self.load_table.table.setMinimumHeight(210)
        lc.addWidget(self.load_table)
        tables.addWidget(load_card, 5)
        root.addLayout(tables)
        root.addStretch(1)

    # ------------------------------------------------------------------
    def showEvent(self, event):
        super().showEvent(event)
        QTimer.singleShot(0, self.refresh)

    def refresh(self):
        m = self.db.dashboard_metrics()
        self.kpi_cards["total_items"].set_value(fa_num(m["total_items"]), "کالای ثبت‌شده")
        self.kpi_cards["total_stock"].set_value(fa_num(m["total_stock"]), "جمع موجودی کالاها")
        self.kpi_cards["approved_this_month"].set_value(fa_num(m["approved_this_month"]), "ماه جاری")
        self.kpi_cards["loading_this_month"].set_value(fa_num(m["loading_this_month"]), "ماه جاری")
        self.kpi_cards["low_or_out"].set_value(
            fa_num(m["low_or_out_count"]),
            f"{fa_num(m['low_count'])} کمبود · {fa_num(m['out_count'])} تمام‌شده")
        self.kpi_cards["quarantine"].set_value(fa_num(m["quarantine"]), "در انتظار تعیین تکلیف")
        self.kpi_cards["rejected"].set_value(fa_num(m["rejected"]), "عدم تأیید بازرسی")
        self.kpi_cards["scrap_this_month"].set_value(fa_num(m["scrap_this_month"]), "بارگیری و انبار")
        self.kpi_cards["pending_inspections"].set_value(
            fa_num(m["pending_inspections"]),
            f"{fa_num(m['pending_recheck'])} بازبینی سررسیدشده" if m["pending_recheck"] else "بچ‌های بدون بازرسی")
        self.kpi_cards["can_stock"].set_value(
            fa_num(m["can_stock"]),
            f"{fa_num(m['can_low'])} قلم زیر حداقل" if m["can_low"] else "جمع اقلام سالم")

        self.low_table.set_rows(m["low_items"])
        self.load_table.set_rows(self.db.list_loadings()[:8])

        self._draw_monthly()
        self._draw_donut()
        self._draw_top()

    # ------------------------------------------------------------------
    def _style_axes(self, ax):
        ax.set_facecolor(CARD)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color("#DDE3EC")
        ax.tick_params(colors="#68758A", labelsize=8)
        ax.grid(axis="y", color="#EEF2F7", linewidth=0.8)
        ax.set_axisbelow(True)

    def _draw_monthly(self):
        labels, prod, load = self.db.monthly_production_vs_loading(6)
        ax = self.chart_month.canvas.fig.add_subplot(111)
        self.chart_month.canvas.fig.clear()
        ax = self.chart_month.canvas.fig.add_subplot(111)
        self._style_axes(ax)
        x = list(range(len(labels)))
        w = 0.36
        b1 = ax.bar([i - w / 2 for i in x], prod, width=w, color=GREEN, label=fa("تولید تأییدشده"), zorder=3)
        b2 = ax.bar([i + w / 2 for i in x], load, width=w, color=BLUE, label=fa("بارگیری"), zorder=3)
        ax.set_xticks(x)
        ax.set_xticklabels([fa(fa_month_name(l)) for l in labels], fontsize=8)
        ax.legend(prop={"size": 8}, frameon=False, loc="upper right")
        ax.set_ylim(0, max(max(prod + load) * 1.25, 1))
        for bars in (b1, b2):
            for b in bars:
                h = b.get_height()
                if h > 0:
                    ax.annotate(fa_num(h), (b.get_x() + b.get_width() / 2, h),
                                ha="center", va="bottom", fontsize=7, color="#41536D")
        self.chart_month.canvas.fig.tight_layout(pad=0.6)
        self.chart_month.canvas.draw_idle()

    def _draw_donut(self):
        br = self.db.stock_status_breakdown()
        vals = [br["موجود"], br["کمبود"], br["تمام‌شده"]]
        colors = [GREEN, ORANGE, RED]
        names = ["موجود", "کمبود", "تمام‌شده"]
        fig = self.chart_donut.canvas.fig
        fig.clear()
        ax = fig.add_subplot(111)
        ax.set_facecolor(CARD)
        if sum(vals) == 0:
            ax.text(0.5, 0.5, fa("داده‌ای برای نمایش نیست"), ha="center", va="center",
                    fontsize=10, color="#8A97AC", transform=ax.transAxes)
            ax.axis("off")
        else:
            wedges, _ = ax.pie(vals, colors=colors, startangle=90,
                               wedgeprops=dict(width=0.36, edgecolor=CARD, linewidth=2))
            ax.text(0, 0.08, fa_num(sum(vals)), ha="center", va="center", fontsize=16,
                    fontweight="bold", color=TEXT)
            ax.text(0, -0.18, fa("کالا"), ha="center", va="center", fontsize=9, color=MUTED)
            ax.legend(wedges, [fa(f"{n} ({fa_num(v)})") for n, v in zip(names, vals)],
                      loc="lower center", bbox_to_anchor=(0.5, -0.18), ncol=3,
                      frameon=False, prop={"size": 8})
            ax.set_aspect("equal")
        fig.tight_layout(pad=0.4)
        self.chart_donut.canvas.draw_idle()

    def _draw_top(self):
        names, vals = self.db.top_products_by_stock(6)
        fig = self.chart_top.canvas.fig
        fig.clear()
        ax = fig.add_subplot(111)
        self._style_axes(ax)
        if not names:
            ax.text(0.5, 0.5, fa("داده‌ای برای نمایش نیست"), ha="center", va="center",
                    fontsize=10, color="#8A97AC", transform=ax.transAxes)
            ax.axis("off")
        else:
            short = [fa(n if len(n) <= 22 else n[:21] + "…") for n in names][::-1]
            v = vals[::-1]
            bars = ax.barh(range(len(v)), v, color=NAVY, height=0.55, zorder=3)
            ax.set_yticks(range(len(v)))
            ax.set_yticklabels(short, fontsize=8)
            ax.grid(axis="x", color="#EEF2F7", linewidth=0.8)
            ax.grid(axis="y", visible=False)
            ax.set_xlim(0, max(v) * 1.22 if max(v) > 0 else 1)
            for b, val in zip(bars, v):
                ax.annotate(fa_num(val), (b.get_width(), b.get_y() + b.get_height() / 2),
                            va="center", ha="left", fontsize=7.5, color="#41536D")
        fig.tight_layout(pad=0.6)
        self.chart_top.canvas.draw_idle()
