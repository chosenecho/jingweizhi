"""Offline checks for the Korean release. Optional source replay never calls the web."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import enara
import generate

WINDOW = {str(y) for y in range(2021, 2026)}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def check_release(p):
    require(p["id"] == "KOR" and p == generate.build(), "offline rebuild differs")
    require([s["domain"] for s in p["sections"]] == list(range(1, 16)), "domain order")
    names = {s["name"]: s for s in p["series"]}
    sources = {s["id"]: s for s in p["sources"]}
    require(len(names) == len(p["series"]) == 127, "series count or duplicate name")
    require(len(sources) == len(p["sources"]) == 57, "source count or duplicate code")
    used = set()
    for s in sources.values():
        require(all(s[field] for field in ("org", "title", "released", "terms")), s)
        require(s["url"].startswith("https://"), s)
        require(s["sha256"] is None or re.fullmatch("[a-f0-9]{64}", s["sha256"]), s)
    domains = set()
    for s in p["sections"] + p["cases"]:
        require(s["text"] and s["limit"] and s["sources"], s)
        used.update(s["sources"])
    for s in names.values():
        domains.add(s["domain"])
        used.add(s["source"])
        require(s["values"] and all(s[k] for k in ("note", "kind", "locator", "period", "unit")), s)
        require(set(s.get("refs", {})) <= set(s["values"]), s)
        for y, number in s["values"].items():
            require(y in WINDOW | {"2026"} and type(number) in (int, float) and math.isfinite(number), s)
            effective = {**s, **s.get("refs", {}).get(y, {})}
            require(effective["locator"] and effective["kind"], s)
            used.add(effective["source"])
            if s["unit"] == "%":
                require(0 <= number <= 100, s)
            if s["source"] == "k1687" and y == "2025":
                require(effective["kind"] == "暂定值", s)
            if y == "2026":
                require(s["source"] in {"rice", "k1686", "k1699"}, s)
    require(domains == set(range(1, 16)) and used == set(sources), used ^ set(sources))
    require(sum(WINDOW <= set(s["values"]) for s in names.values()) == 102, "five-year coverage")
    require(sum(len(s["values"]) for s in names.values()) == 604, "observation count")
    require(len(p["cases"]) == 3, "case coverage")
    require({s["code"] for s in enara.schema()} == generate.ORGS.keys(), "portal source list")
    return {name: s["values"] for name, s in names.items()}


def check_arithmetic(v):
    def reconcile(total, parts, tolerance=0, exceptions=None):
        for y, value in v[total].items():
            delta = value - sum(v[name][y] for name in parts.split())
            expected = (exceptions or {}).get(y, 0)
            require(abs(delta-expected) <= tolerance + 1e-8, (total, y, delta))
    reconcile("铁路客运量合计", "干线铁路客运量 广域电铁客运量")
    reconcile("高速国道平均日交通量", "高速国道小客车平均日交通量 高速国道巴士平均日交通量 高速国道货车平均日交通量",
              exceptions={"2021": 90})
    reconcile("贸易港货物总吞吐量", "贸易港进出口货物吞吐量 贸易港转运货物吞吐量 贸易港沿海货物吞吐量", 1)
    reconcile("港口集装箱总吞吐量", "港口进出口集装箱吞吐量 港口转运集装箱吞吐量 港口沿海集装箱吞吐量", 1)
    reconcile("国家债务总额", "中央政府债务 地方政府净债务", .1)
    reconcile("耕地面积", "水田面积 旱地面积", 1)
    reconcile("研究与试验发展经费", "企业执行的研发经费 大学执行的研发经费 公共研究机构执行的研发经费")
    reconcile("自然灾害恢复费用", "恢复费用中的国库支持 恢复费用中的地方配套 地方自行恢复费用")
    reconcile("官方发展援助总额", "双边官方发展援助 多边官方发展援助", 1)
    reconcile("双边官方发展援助", "双边无偿援助 双边有偿援助的赠款等值额")
    for name, increase in (("干线铁路客运量", 68.4), ("铁路货物周转量", -28.4),
                           ("高速国道里程", 16.6), ("高速国道平均日交通量", 3.7),
                           ("营业用设施发电量", 3.3), ("高速互联网订户", 9.9),
                           ("固定本地电话线路", -20.6)):
        row = v[name]
        require(round(100*(row["2025"]/row["2021"]-1), 1) == increase, name)
    for name, year, expected in (("夏季平均降水量", "2023", 58.3), ("夏季平均降水量", "2025", 46.7)):
        require(round(v[name][year]*100/v["全国平均年降水量"][year], 1) == expected, year)
    for y, expected in (("2021", 50.4), ("2025", 51.0)):
        capital = sum(v[city+"居民登记人口"][y] for city in ["首尔", "仁川", "京畿道"])
        require(round(100*capital/v["全国居民登记人口"][y], 1) == expected, y)
    require(v["死亡人数"]["2025"] - v["出生人数"]["2025"] == 108627, "natural decrease")
    air = v["国内航线货运量"]
    require(air["2023"] == 212436 and round(100*(air["2023"]/air["2022"]-1),1) == -7.4, "aviation")
    def diff(name, last="2025", first="2024"):
        return v[name][last]-v[name][first]
    require(diff("港口转运集装箱吞吐量") == 526 and diff("港口进出口集装箱吞吐量") == -153, "port mix")
    require(diff("货物出口总额") - diff("半导体出口额") == -5765, "export residual")
    require(diff("国防本预算总额", "2026", "2025") == 46173, "initial budget")
    require(diff("官方发展援助总额") == diff("双边官方发展援助") + diff("多边官方发展援助") == -156, "ODA")
    require(diff("企业执行的研发经费", "2024", "2023") == 124020, "company R&D")
    require(diff("稻米产量", "2026", "2025") == -31, "harvest")
    # Additional ITF observations, in the same sequence as the CSV below.
    for name, seq, scale, rounding in [
        ("铁路货物周转量", [6757,6054,5528,5284], 1, 0),
        ("法定公路总里程", [113404.825,114314.392,115878,116012,116775], 1, .5),
        ("高速国道里程", [4865.82,4939.04,4973,5151,5673], 1, .5),
        ("港口集装箱总吞吐量", [30038303,28822371,30147240,31735108,32110522], 1000, .5),
        ("有人身伤害的道路交通事故", [203130,196836,198296,196349,193889], 1, 0),
        ("道路交通事故死亡人数", [2916,2735,2551,2521,2549], 1, 0),
        ("道路交通事故受伤人数", [291608,281803,283799,278482,271751], 1, 0)
    ]:
        for year, obs in generate.years(seq).items():
            require(abs(v[name][year] - obs/scale) <= rounding, (name, year, obs))
    require(2531-295 == 2236 and 1031+9104 == 10135 and 561+6220 == 6781, "case denominators")
    require(8534-6220 == 2314 and round(8534/9104*100,1)==93.7 and round(6220/9104*100,1)==68.3,
            "project completion")


def replay(p, v):
    """Optional comparison against raw files in the private cache, including non-portal facts."""
    import fitz
    from bs4 import BeautifulSoup
    cache = enara.CACHE
    raw = json.loads((ROOT / "enara.json").read_text(encoding="utf-8"))
    require(enara.extract(cache) == raw, "e-Nara extraction")
    hashes = {s["id"]: s["sha256"] for s in p["sources"]}
    itf = cache / "DSD_TRENDS@DF_TRENDS.csv"
    for code, file in (("itf", itf), ("kita", cache/"kita.html"), ("mnd", cache/"mnd.html"), ("rice", cache/"rice26.pdf")):
        require(hashlib.sha256(file.read_bytes()).hexdigest() == hashes[code], code)
    with itf.open(encoding="utf-8-sig", newline="") as f:
        records = [row for row in csv.DictReader(f) if row["OBS_VALUE"] and row["OBS_STATUS"] == "A"]
    for s in p["series"]:
        if s["source"] != "itf":
            continue
        found = {}
        for r in records:
            key = " · ".join(["KOR.A",r["TRANSPORT_MODE"],r["MEASURE"],r["UNIT_MEASURE"]] +
                             [r[x] for x in ("VEHICLE_TYPE", "INFRASTRUCTURE_TYPE") if r[x] != "_T"])
            if key == s["locator"]:
                require(r["REF_AREA"]=="KOR" and r["FREQ"]=="A", key)
                require(int(r["UNIT_MULT"])=={"KM":0, "T":3, "PASKM":6, "TKM":6}[r["UNIT_MEASURE"]], key)
                found[r["TIME_PERIOD"]] = float(r["OBS_VALUE"])
        require(found == s["values"], (s["name"], found))
    for file, selector, fields in [
        ("mnd.html", "table", [(1,"国防本预算总额"),(3,"国防本预算占政府财政比重")]),
        ("kita.html", None, [(1,"货物出口总额"),(3,"货物进口总额")])
    ]:
        soup = BeautifulSoup((cache / file).read_bytes(), "html.parser")
        rows = (soup.select_one(selector) if selector else soup).select("tr")
        hits = set()
        for row in rows:
            cells = [enara.compact(x) for x in row.select("td,th")]
            if not cells or not re.fullmatch("202[1-6]년?", cells[0]):
                continue
            y = cells[0][:4]
            if y not in v[fields[0][1]]:
                continue
            hits.add(y)
            for idx, name in fields:
                require(enara.number(cells[idx]) == v[name][y], (file, y, cells))
        require(hits == v[fields[0][1]].keys(), (file, hits))
    with fitz.open(cache / "rice26.pdf") as report:
        text = " ".join(report[7].get_text().split())
    for y, area in v["水稻种植面积"].items():
        yield_ = v["水田稻单位面积稻米产量"][y]
        total = v["稻米产量"][y]
        require(re.search(rf"{y} {area:,} \S+ {yield_} \S+ {total:,} ", text), y)
    print("Local source replay OK: 41 portal tables, ITF, customs totals, budgets, rice survey")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", action="store_true", help="Also verify original private downloads if present")
    args = parser.parse_args()
    profile = json.loads((ROOT / "profile.json").read_text(encoding="utf-8-sig"))
    values = check_release(profile)
    check_arithmetic(values)
    if args.cache:
        replay(profile, values)
    print("KOR OK: 15 domains, 57 sources, 127 series (102 with 2021-2025), 604 observations, 3 cases")
