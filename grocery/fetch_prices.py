"""Download today's full price and promotion files for every store in config.json.

Sources (all plain HTTPS, only `requests` needed):
  cerberus  - url.publishedprices.co.il (Rami Levy, Stop Market, Osher Ad, Yohananof,
              Tiv Taam...). The il-supermarket-scraper library reaches this portal over
              FTP, which many networks block, so we use the web login instead.
  shufersal - prices.shufersal.co.il
  lib       - optional fallback for any other chain through il-supermarket-scraper
              (pip install il-supermarket-scraper; its API changes between versions).

usage: python grocery/fetch_prices.py [--only KEY ...]
Files land in grocery/raw/<store key>/ (git-ignored).
"""
import argparse
import gzip
import json
import os
import re
import shutil
import sys

import requests

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")
CERBERUS = "https://url.publishedprices.co.il"
SHUFERSAL = "https://prices.shufersal.co.il/FileObject/UpdateCategory"
SHUFERSAL_CAT = {"PriceFull": 2, "PromoFull": 4}
KINDS = ("PriceFull", "PromoFull")


def _save(out_dir, name, data):
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    path = os.path.join(out_dir, re.sub(r"\.(gz|xml)$", "", name) + ".xml")
    with open(path, "wb") as fh:
        fh.write(data)
    return path


def fetch_cerberus(user, store_id, out_dir, kind):
    s = requests.Session()
    token = lambda html: re.search(r'name="csrftoken" content="([^"]+)"', html).group(1)
    page = s.get(CERBERUS + "/login", timeout=30)
    s.post(CERBERUS + "/login/user",
           data={"username": user, "password": "", "csrftoken": token(page.text), "r": ""}, timeout=30)
    csrf = token(s.get(CERBERUS + "/file", timeout=30).text)
    listing = s.post(CERBERUS + "/file/json/dir",
                     data={"iDisplayLength": 100000, "sSearch": kind, "cd": "/", "csrftoken": csrf},
                     timeout=60).json()
    names = sorted(f["name"] for f in listing.get("aaData", []) if f.get("ftype") != "folder")
    names = [n for n in names if re.search(rf"\d-\d+-0*{store_id}-\d{{8}}", n)]
    if not names:
        raise RuntimeError(f"no {kind} file for {user} store {store_id}")
    name = names[-1]  # newest
    return _save(out_dir, name, s.get(CERBERUS + "/file/d/" + name, timeout=180).content)


def fetch_shufersal(store_id, out_dir, kind):
    html = requests.get(SHUFERSAL, params={"catID": SHUFERSAL_CAT[kind], "storeId": store_id}, timeout=60).text
    links = [l.replace("&amp;", "&") for l in re.findall(r'href="(https://[^"]+)"', html) if kind in l]
    if not links:
        raise RuntimeError(f"no {kind} file for Shufersal store {store_id}")
    fname = lambda l: re.search(rf"{kind}[^/?]+", l).group(0)
    url = max(links, key=fname)  # names end in -YYYYMMDD-HHMMSS, so the max is the newest
    name = fname(url)
    return _save(out_dir, name, requests.get(url, timeout=180).content)


def fetch_lib(scraper, store_id, out_dir, kind):
    import asyncio
    from il_supermarket_scarper.scrappers_factory import ScraperFactory
    from il_supermarket_scarper.utils.file_output import DiskFileOutput

    types = {"PriceFull": "PRICE_FULL_FILE", "PromoFull": "PROMO_FULL_FILE"}

    async def run():
        s = ScraperFactory[scraper].value(file_output=DiskFileOutput(out_dir))
        return [getattr(r, "file_name", str(r))
                async for r in s.scrape(limit=1, files_types=[types[kind]], store_id=store_id)]

    got = asyncio.run(run())
    if not got:
        raise RuntimeError(f"no {kind} file for {scraper} store {store_id}")
    return got[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="store keys to fetch (default: all)")
    args = ap.parse_args()
    cfg = json.load(open(os.path.join(HERE, "config.json"), encoding="utf-8"))
    failed = 0
    for st in cfg["stores"]:
        if args.only and st["key"] not in args.only:
            continue
        out = os.path.join(RAW, st["key"])
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(out)
        for kind in KINDS:
            try:
                if st["source"] == "cerberus":
                    f = fetch_cerberus(st["user"], st["store_id"], out, kind)
                elif st["source"] == "shufersal":
                    f = fetch_shufersal(st["store_id"], out, kind)
                else:
                    f = fetch_lib(st["scraper"], st["store_id"], out, kind)
                print(f"OK   {st['label']} {kind}: {os.path.basename(f)}")
            except Exception as e:  # keep going; one chain being down shouldn't stop the rest
                failed += 1
                print(f"FAIL {st['label']} {kind}: {e}", file=sys.stderr)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
