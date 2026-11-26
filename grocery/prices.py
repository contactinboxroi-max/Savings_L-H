"""Read the downloaded price files (any chain's format) into simple dicts."""
import glob
import gzip
import io
import os
import re
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, "raw")


def read_text(path):
    raw = open(path, "rb").read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    elif raw[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(raw))
        raw = z.read(z.namelist()[0])
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    for enc in ("utf-8-sig", "cp1255"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode("utf-8", "replace")


def load_store(key):
    """Return {barcode: {"name", "price", "updated"}} for one store key."""
    items = {}
    for f in glob.glob(os.path.join(RAW, key, "PriceFull*")):
        if os.path.isdir(f):
            continue
        for block in re.findall(r"<Item>(.*?)</Item>", read_text(f), re.S | re.I):
            g = {k.lower(): v.strip() for k, v in re.findall(r"<(\w+)>([^<]*)</\1>", block)}
            try:
                price = float(g.get("itemprice") or 0)
            except ValueError:
                continue
            code = g.get("itemcode")
            if code and price > 0:
                items[code] = {"name": g.get("itemname", ""), "price": price,
                               "weighted": g.get("bisweighted") in ("1", "true"),
                               "updated": g.get("priceupdatedate", "")}
    return items
