# -*- coding: utf-8 -*-
"""ایجاد داده‌ی نمونه برای نمایش و تست بصری."""
import os, sys, random
from datetime import date, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db as dbm

def seed(path):
    d = dbm.DB(path=path, backup_dir=os.path.join(os.path.dirname(path), "backups"))
    d.init()
    if d.list_products():
        return
    today = date.today()
    products = [
        ("DRK-001", "نوشابه کولا ۳۳۰ میلی‌لیتر", "کارتن", 120, 200),
        ("DRK-002", "نوشابه پرتقالی ۳۳۰ میلی‌لیتر", "کارتن", 80, 150),
        ("DRK-003", "آب معدنی ۵۰۰ میلی‌لیتر", "کارتن", 300, 250),
        ("DRK-004", "نوشیدنی انرژی‌زا ۲۵۰ میلی‌لیتر", "کارتن", 40, 100),
        ("DRK-005", "نوشابه لیمویی ۳۳۰ میلی‌لیتر", "کارتن", 0, 80),
        ("DRK-006", "آب گازدار ۱.۵ لیتری", "کارتن", 60, 90),
    ]
    pids = {}
    for code, name, unit, opening, mn in products:
        pids[code] = d.save_product({"code": code, "name": name, "unit": unit,
                                     "opening_balance": opening, "min_stock": mn})
    lines = ["خط ۱", "خط ۲", "خط ۳"]
    sups = ["رضا محمدی", "علی رضایی", "حسین کریمی", "مهدی صادقی"]
    inspectors = ["مریم کریمی", "سارا احمدی", "نرگس رحیمی"]
    customers = ["فروشگاه زنجیره‌ای الف", "پخش مواد غذایی ب", "سوپرمارکت ج", "شرکت توزیع د"]
    dests = ["شهرک صنعتی", "بازار مرکزی", "شعبه شمال", "شعبه جنوب"]
    drivers = ["حسن نوری", "کریم عباسی", "جواد رستمی", "امیر قاسمی"]
    batches = []
    for i in range(14):
        code = random.choice(list(pids))
        dt = today - timedelta(days=random.randint(0, 70))
        bid = d.save_production({
            "date": dt.isoformat(), "product_id": pids[code], "line": random.choice(lines),
            "shift": random.choice(["صبح", "عصر", "شب"]), "supervisor": random.choice(sups),
            "quantity": random.choice([60, 80, 100, 120, 150, 200]),
            "duration_h": random.choice([4, 5, 6, 8]),
            "notes": ""})
        batches.append(bid)
        # بازرسی
        if i < 11:
            res = random.choices(["تأیید شده", "قرنطینه", "رد شده"], weights=[75, 15, 10])[0]
            payload = {"date": (dt + timedelta(days=1)).isoformat(), "batch_id": bid,
                       "inspector": random.choice(inspectors), "result": res,
                       "reason": "" if res == "تأیید شده" else random.choice(
                           ["تست میکروبی در جریان", "نشتی در درب قوطی", "کدگذاری ناخوانا"]),
                       "corrective_action": "" if res == "تأیید شده" else "بازبینی خط پرکن",
                       "recheck_date": (dt + timedelta(days=5)).isoformat() if res == "قرنطینه" else ""}
            d.save_inspection(payload)
    # بارگیری از بچ‌های تأییدشده
    for b in d.approved_batches():
        rem = b["remaining"] or 0
        if rem <= 0:
            continue
        for _ in range(random.randint(0, 2)):
            rem = d.batch_remaining(b["id"]) or 0
            if rem <= 0:
                break
            q = max(1, int(rem * random.choice([0.3, 0.5, 0.7])))
            dt = today - timedelta(days=random.randint(0, 20))
            try:
                d.save_loading({"date": dt.isoformat(), "batch_id": b["id"],
                                "destination": random.choice(dests), "customer": random.choice(customers),
                                "vehicle_no": f"{random.randint(100,999)} ب {random.randint(10,99)}",
                                "driver": random.choice(drivers), "quantity": q,
                                "loading_supervisor": random.choice(sups),
                                "authorized_by": "مدیر فروش",
                                "delivery_ref": f"REF-{random.randint(1000,9999)}"})
            except Exception:
                pass
    # ضایعات
    for i in range(8):
        code = random.choice(list(pids))
        stage = random.choice(["تولید", "بارگیری", "انبار"])
        dt = today - timedelta(days=random.randint(0, 40))
        d.save_scrap({"date": dt.isoformat(), "stage": stage, "product_id": pids[code],
                      "batch_id": None, "quantity": random.choice([2, 3, 5, 8]),
                      "reason": random.choice(["پرتی خط پرکن", "شکستگی در انبار", "آسیب در حمل"]),
                      "responsible": random.choice(sups)})
    # قوطی و سرپوش
    cans = [
        ("CAN-330", "قوطی آلومینیومی ۳۳۰", "قوطی خالی", "اکسیر", "330ml", "عدد", "صنایع بسته‌بندی پارس", 2000),
        ("CAN-250", "قوطی آلومینیومی ۲۵۰", "قوطی خالی", "اکسیر", "250ml", "عدد", "صنایع بسته‌بندی پارس", 1500),
        ("LID-202", "سرپوش آلومینیومی ۲۰۲", "سرپوش", "کراون", "202", "عدد", "بسته‌بندی نوین", 3000),
        ("LID-206", "سرپوش آلومینیومی ۲۰۶", "سرپوش", "کراون", "206", "عدد", "بسته‌بندی نوین", 2500),
    ]
    for code, name, typ, brand, size, unit, sup, mn in cans:
        cid = d.save_can({"code": code, "name": name, "item_type": typ, "brand": brand,
                          "size": size, "unit": unit, "supplier": sup, "min_stock": mn})
        for j in range(random.randint(1, 3)):
            d.save_can_receipt({"date": (today - timedelta(days=random.randint(0, 30))).isoformat(),
                                "can_id": cid, "supplier": sup,
                                "invoice_no": f"INV-{random.randint(1000,9999)}",
                                "lot_no": f"LOT-{random.randint(100,999)}",
                                "quantity": random.choice([1000, 2000, 3000, 5000]),
                                "condition": random.choices(["سالم", "آسیب‌دیده", "قرنطینه"], weights=[85, 10, 5])[0],
                                "receiver": random.choice(sups), "notes": ""})
    print("seeded", path)

if __name__ == "__main__":
    seed(sys.argv[1] if len(sys.argv) > 1 else "wms.db")
