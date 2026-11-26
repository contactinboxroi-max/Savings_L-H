"""Find active promotions on what we buy, and worthwhile deals on related staples.

usage: python grocery/deals.py                 -> markdown report to stdout
       python grocery/deals.py --format text   -> plain text (for Telegram)
       python grocery/deals.py --out FILE
Needs grocery/raw/ filled by fetch_prices.py.
"""
import argparse
import datetime
import glob
import json
import os
import re
from zoneinfo import ZoneInfo

from prices import HERE, RAW, load_store, read_text

FIELDS = re.compile(r"<(\w+)>([^<]*)</\1>")
BUNDLE = re.compile(r"(\d+)\s*(?:קג|ק\"ג|יח'?)?\s*-?\s*ב\s*-?\s*(\d+(?:\.\d+)?)")


def _num(s, default=0.0):
    try:
        return float(s)
    except (TypeError, ValueError):
        return default


def load_promos(key, regular, today):
    """Active, all-customer, non-coupon promotions -> list of dicts, one per item."""
    out = []
    for f in glob.glob(os.path.join(RAW, key, "PromoFull*")):
        if os.path.isdir(f):
            continue
        for block in re.findall(r"<Promotion>(.*?)</Promotion>", read_text(f), re.S | re.I):
            head = {k.lower(): v.strip() for k, v in FIELDS.findall(re.split(r"<PromotionItems>", block, maxsplit=1, flags=re.I)[0])}
            if head.get("additionaliscoupon") == "1":
                continue  # needs a printed/app coupon
            start = (head.get("promotionstartdatetime") or head.get("promotionstartdate") or "")[:10]
            end = (head.get("promotionenddatetime") or head.get("promotionenddate") or "")[:10]
            if (start and start > today) or (end and end < today):
                continue
            club = re.match(r"\s*(\d+)", head.get("clubid") or "0")
            club_only = bool(club and club.group(1) != "0")
            min_buy = _num(head.get("minpurchaseamount"))
            desc = head.get("promotiondescription", "")
            if re.search(r"תביעה|פיצוי|קופון", desc):
                continue
            for item in re.findall(r"<(?:PromotionItem|Item)>(.*?)</(?:PromotionItem|Item)>", block, re.S | re.I):
                g = {k.lower(): v.strip() for k, v in FIELDS.findall(item)}
                code = g.get("itemcode")
                reg = regular.get(code, {}).get("price")
                dp, mq = _num(g.get("discountedprice")), max(_num(g.get("minqty"), 1.0), 1.0)
                if not reg or dp <= 0 or g.get("rewardtype") == "2":  # 2 = gift item
                    continue
                ok = lambda u: 0.3 * reg <= u < reg
                # The description ("2ב24", "3 ב 21", "2 קג ב 60") is the most reliable source for
                # multi-buys; the numeric fields mean bundle total in some chains, per unit in others.
                m = BUNDLE.search(desc)
                if m and ok(float(m.group(2)) / int(m.group(1))):
                    qty, unit = int(m.group(1)), float(m.group(2)) / int(m.group(1))
                elif ok(dp / mq):
                    qty, unit = int(mq), dp / mq
                elif ok(dp):
                    qty, unit = 1, dp
                else:
                    continue
                if reg - unit < 0.05:
                    continue
                out.append({"code": code, "name": regular[code]["name"], "desc": desc, "end": end,
                            "qty": qty, "regular": reg, "unit": round(unit, 2), "kg": regular[code]["weighted"],
                            "pct": round(100 * (1 - unit / reg)), "club": club_only, "min_buy": min_buy})
    return out


def price_txt(p):
    per = " לק״ג" if p["kg"] else ""
    return f"{p['unit']:.2f} ₪{per} במקום {p['regular']:.2f} (-{p['pct']}%)"


def note(p):
    bits = []
    if p["qty"] > 1:
        bits.append(f"בקנייה של {p['qty']}" + (" ק״ג" if p["kg"] else ""))
    if p["club"]:
        bits.append("לחברי מועדון")
    if p["min_buy"] > 0:
        bits.append(f"בקנייה מעל {p['min_buy']:.0f} ₪")
    if p["end"]:
        bits.append("עד " + datetime.date.fromisoformat(p["end"]).strftime("%d/%m"))
    return ", ".join(bits)


def build(cfg, today):
    stores = []
    for s in cfg["stores"]:
        reg = load_store(s["key"])
        if reg:
            stores.append(dict(s, regular=reg, promos=load_promos(s["key"], reg, today)))
    local = [s for s in stores if s.get("local")]
    far = [s for s in stores if not s.get("local")]
    basket_codes = {b for i in cfg["basket"] for b in i["barcodes"]}

    # 1) deals on the basket
    basket_lines = []
    totals = {s["key"]: 0.0 for s in stores}
    for item in cfg["basket"]:
        best_local = None
        per_store = {}
        for s in stores:
            reg = min((s["regular"][b]["price"] for b in item["barcodes"] if b in s["regular"]), default=None)
            deals = [p for p in s["promos"] if p["code"] in item["barcodes"]]
            deal = min(deals, key=lambda p: p["unit"], default=None)
            price = deal["unit"] if deal else reg
            per_store[s["key"]] = (reg, deal, price)
            if s.get("local") and price is not None:
                best_local = price if best_local is None else min(best_local, price)
        for s in stores:
            reg, deal, price = per_store[s["key"]]
            totals[s["key"]] += price or 0
            if not deal:
                continue
            if not s.get("local") and best_local is not None and deal["unit"] > 0.75 * best_local:
                continue  # far store: only worth mentioning if clearly cheaper than Yokneam
            basket_lines.append((item["name"], s, deal))
    missing = {s["key"]: sum(1 for i in cfg["basket"] if not any(b in s["regular"] for b in i["barcodes"])) for s in stores}

    # 2) suggestions: big discounts on related staples, local stores only
    watch = re.compile("|".join(cfg.get("watch", [])))
    sugg, seen = [], set()
    for s in local:
        for p in s["promos"]:
            if p["code"] in basket_codes or p["pct"] < cfg.get("min_suggest_pct", 25) or p["club"]:
                continue
            if not watch.pattern or not watch.search(p["name"]):
                continue
            k = (s["key"], p["desc"])
            if k in seen:
                continue
            seen.add(k)
            sugg.append((s, p))
    sugg.sort(key=lambda x: (-x[1]["pct"], -(x[1]["regular"] - x[1]["unit"])))
    return stores, basket_lines, sugg[:12], totals, missing


def render(cfg, today, fmt):
    stores, basket_lines, sugg, totals, missing = build(cfg, today)
    md = fmt == "md"
    b = (lambda t: f"**{t}**") if md else (lambda t: t)
    L = []
    L.append(("## " if md else "") + f"מבצעים לשבוע · {datetime.date.fromisoformat(today).strftime('%d/%m/%Y')}")
    L.append("")
    L.append(b("על מה שאתם קונים:"))
    if not basket_lines:
        L.append("- אין השבוע מבצעים על הסל בסניפים שנבדקו.")
    for name, s, p in basket_lines:
        tag = "" if s.get("local") else " (רחוק, רק אם נוסעים)"
        L.append(f"- {name}: {s['label']}{tag}, {price_txt(p)}. {p['desc']}. {note(p)}")
    L.append("")
    L.append(b("הצעות (הנחה גדולה על מוצרים דומים, ביקנעם):"))
    if not sugg:
        L.append("- אין השבוע.")
    for s, p in sugg:
        L.append(f"- {p['name']}: {s['label']}, {price_txt(p)}. {note(p)}")
    L.append("")
    L.append(b("הסל המלא (יחידה מכל מוצר, כולל מבצעים):"))
    for s in sorted(stores, key=lambda s: totals[s["key"]] if not missing[s["key"]] else 1e9):
        miss = f" (חסרים {missing[s['key']]} מוצרים)" if missing[s["key"]] else ""
        L.append(f"- {s['label']}: {totals[s['key']]:.2f} ₪{miss}")
    L.append("")
    L.append("מחירים מקבצי שקיפות המחירים של הרשתות. מחסני השוק לא נבדק (האתר שלו חסום מחוץ לישראל).")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--format", choices=["md", "text"], default="md")
    ap.add_argument("--out")
    args = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
    today = datetime.datetime.now(ZoneInfo("Asia/Jerusalem")).date().isoformat()
    report = render(cfg, today, args.format)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(report + "\n")
    else:
        print(report)


if __name__ == "__main__":
    main()
