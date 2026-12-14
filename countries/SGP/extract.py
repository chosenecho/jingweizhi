"""Check archived public JSON, or compare with a fresh copy without overwriting releases."""
import argparse
import hashlib
import json
import math
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
TABLES = json.loads((ROOT / "tables.json").read_bytes())


def unpack(meta, raw, suffix):
    result = json.loads(raw)["result"]
    if result["resource_id"] != meta["id"]:
        raise ValueError("Dataset changed")
    rows = {}
    for row_id, expected in meta["names"].items():
        record = result["records"][int(row_id)-1]
        if " ".join(record["DataSeries"].split()) != expected:
            raise ValueError(f"Row changed: {meta['id']} #{row_id}")
        cell = {}
        for year in range(2021, 2027):
            year_key = str(year) + suffix
            value = record.get(year_key)
            if value is None or value in ("na","-",""):
                continue
            n = float(value)
            if not math.isfinite(n):
                raise ValueError((year_key, value))
            cell[str(year)] = int(n) if n.is_integer() else n
        rows[row_id] = cell
    return rows


def extract(live=False):
    data = {}
    for name, meta in TABLES.items():
        if live:
            url = "https://data.gov.sg/api/action/datastore_search?resource_id=" + meta["id"] + "&limit=1000"
            with urlopen(url, timeout=40) as response:
                raw = response.read()
            time.sleep(5)
        else:
            base = ROOT / "cache" / str(meta["file"])
            for ext, field in ((".html","page_sha256"),(".json","api_sha256")):
                raw = base.with_suffix(ext).read_bytes()
                if hashlib.sha256(raw).hexdigest() != meta[field]:
                    raise ValueError((name,ext,"archive changed"))
        data[name] = unpack(meta, raw, "3Q" if name == "q3" else "")
    return data


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--live",action="store_true",help="compare current API with published cells")
    group.add_argument("--init",action="store_true",help="create missing selected.json from the checked local cache")
    args=parser.parse_args()
    result=extract(args.live)
    path=ROOT/"selected.json"
    if args.init:
        with path.open("xb") as file:
            file.write((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    saved=json.loads(path.read_bytes())
    difference=[k for k in TABLES if saved[k]!=result[k]]
    if difference:
        raise ValueError(f"Selected rows differ: {difference}. Review revisions and metadata manually.")
    print("Matched",len(result),"datasets.")

