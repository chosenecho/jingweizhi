"""Replay locked UIS research expenditure. Default mode verifies without writing."""
import argparse
from collections import Counter
from datetime import datetime
from decimal import Decimal
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work/phase10-rd"
SITE = ROOT / "work/phase9-world/site"
TERMS = ROOT / "evidence/sources/uis-gerd-202611/uis-terms.html"
TERMS_HASH = "5de3c84e0eaf3ecf30940bedf6f4c9b6f98aef34de538ca9bfa0b2c3d0e48a1c"
LOCK = {
    "EXPPPP.CONST": ("0ea0ea3639074b3baf51d59d8f7d13a000457a78de0b8c7e14b043c29ab0c0ec",
                     "GERD in '000 PPP$ (in constant prices - 2017)", "2017 年不变价"),
    "EXPPPP.CUR": ("33384fb2106d2f46627999da2b13aefdff2568aefd10b2365c021538a16fa602",
                   "GERD in '000 current PPP$", "当年价"),
}


def site_json(name):
    raw = (SITE / name).read_text(encoding="utf-8")
    return json.loads(raw.split("=", 1)[1].strip().removesuffix(";"))


def note(r):
    parts = [r["qualifier"]] if r["qualifier"] else []
    for entry in r["footnotes"]:
        assert set(entry) == {"type", "subtype", "value"}
        parts.append("{type} / {subtype}: {value}".format(**entry))
    return " · ".join(parts)


def series(key, entities):
    digest, title, price = LOCK[key]
    url = ("https://api.uis.unesco.org/api/public/data/indicators?indicator=" + key +
           "&geoUnitType=NATIONAL&start=2021&end=2025&footnotes=true&indicatorMetadata=true")
    p = OUT / ("uis-" + key.lower() + ".json")
    raw = p.read_bytes()
    receipt = json.loads(p.with_suffix(".json.meta").read_bytes())
    assert hashlib.sha256(raw).hexdigest() == digest == receipt["sha256"]
    assert len(raw) == receipt["size"] and receipt["url"] == receipt["final_url"] == url
    date = receipt["retrieved"][:10]
    assert date == "2026-12-15"
    source = json.loads(raw)
    meta, = source["indicatorMetadata"]
    assert not source["hints"] and meta["name"] == title and meta["indicatorCode"] == key
    release = datetime.strptime(meta["lastDataUpdate"], "%d/%m/%Y").date().isoformat()
    assert release == "2026-11-24"
    values = []
    for record in source["records"]:
        assert record["indicatorId"] == key and record["magnitude"] is None
        iso, year, val = (record[x] for x in ("geoUnit", "year", "value"))
        assert type(year) is int and 2021 <= year <= 2025
        assert type(val) in (float, int) and math.isfinite(val) and val >= 0
        if iso in entities:
            values.append([iso, year, val, note(record)])
    values.sort()
    assert len(set((r[0], r[1]) for r in values)) == len(values) == 349
    assert sum(bool(r[3]) for r in values) == 116
    counts = dict(sorted(Counter(str(r[1]) for r in values).items()))
    assert list(counts.values()) == [87, 84, 85, 69, 24]
    return dict(id="UIS." + key, source="UNESCO UIS", url=url, sha=digest,
                file=p.name, release=release, extracted=date, terms="CC BY-SA 4.0",
                terms_url="https://creativecommons.org/licenses/by-sa/4.0/",
                doc="https://databrowser.uis.unesco.org/terms-and-conditions",
                doc_sha=TERMS_HASH, label="研发支出总额 · " + price + "购买力平价",
                en=title, unit=price + "千国际元", domain=12,
                provider=f"Adapted from UNESCO Institute for Statistics (UIS), {url}, {date}",
                description=f"境内研发经费总额（GERD），按{price}购买力平价折算，原表单位为千国际元。"
                            "按收录范围筛选并添加中文说明，保留原值、估算标记与脚注。"
                            "两种价格口径分列，不能相加。部分记录的调查覆盖或方法有差异。",
                values=values, counts=counts, entities=len(set(x[0] for x in values)), obs=len(values))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", action="store_true")
    args = parser.parse_args()
    assert hashlib.sha256(TERMS.read_bytes()).hexdigest() == TERMS_HASH
    entities = site_json("nations.js")["ent"]
    strength = site_json("strength-data.js")
    template, = (x for x in strength["extra"] if x["id"] == "UIS.EXPGDP.TOT")
    assert len(entities) == 249 and len(strength["countries"]) == 194
    expected = [series(k, entities) for k in LOCK]
    out = OUT / "extra.json"
    if args.build:
        with out.open("x", encoding="utf-8") as fp:
            json.dump(expected, fp, ensure_ascii=False, allow_nan=False, indent=2)
    assert json.loads(out.read_bytes()) == expected
    for item in json.loads(out.read_bytes(), parse_float=Decimal):
        assert set(item) == set(template)
        records = json.loads((OUT/item["file"]).read_bytes(), parse_float=Decimal)["records"]
        ranked = {(r["geoUnit"],r["year"]):r["value"] for r in records
                  if r["geoUnit"] in strength["countries"]}
        assert ranked == {(row[0],row[1]):row[2] for row in item["values"]}
        print(item["id"], item["entities"], item["obs"], item["counts"], item["unit"])


if __name__ == "__main__":
    main()
