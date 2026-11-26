"""Compare the basket in config.json across the downloaded stores.

usage: python grocery/compare.py            -> markdown table to stdout
       python grocery/compare.py --search טסטר   -> find barcodes to add to the basket
"""
import argparse
import json
import os
import re

from prices import HERE, load_store


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--search", help="regex to look up products (to find barcodes)")
    args = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
    stores = [(s["key"], s["label"], load_store(s["key"])) for s in cfg["stores"]]
    stores = [s for s in stores if s[2]]  # skip stores whose download failed

    if args.search:
        seen = {}
        for _, label, items in stores:
            for code, it in items.items():
                if re.search(args.search, it["name"]):
                    seen.setdefault(code, [it["name"], []])[1].append(f"{label} {it['price']:.2f}")
        for code, (name, where) in sorted(seen.items(), key=lambda x: -len(x[1][1]))[:30]:
            print(f"{code} | {name} | {' ; '.join(where)}")
        return

    rows = []
    for item in cfg["basket"]:
        prices = []
        for _, _, items in stores:
            found = [items[b]["price"] for b in item["barcodes"] if b in items]
            prices.append(min(found) if found else None)
        rows.append((item["name"], prices))

    head = "| מוצר | " + " | ".join(l for _, l, _ in stores) + " |"
    print(head)
    print("|" + "---|" * (len(stores) + 1))
    for name, prices in rows:
        best = min((p for p in prices if p), default=None)
        cells = ["—" if p is None else (f"**{p:.2f}**" if p == best else f"{p:.2f}") for p in prices]
        print(f"| {name} | " + " | ".join(cells) + " |")

    # Total over the items every store carries, so the totals are comparable.
    common = [i for i, (_, ps) in enumerate(rows) if all(p is not None for p in ps)]
    totals = [sum(rows[i][1][j] for i in common) for j in range(len(stores))]
    missing = [sum(1 for _, ps in rows if ps[j] is None) for j in range(len(stores))]
    print(f"| **סה״כ ({len(common)} מוצרים שיש בכל הסניפים)** | " + " | ".join(f"{t:.2f}" for t in totals) + " |")
    print("| חסרים בסניף | " + " | ".join(str(m) for m in missing) + " |")


if __name__ == "__main__":
    main()
