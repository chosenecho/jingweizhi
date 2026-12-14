"""Offline checks for the US dossier. Requires only Python's standard library."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
from build import D, YEARS, bts, profile

BASE = Path(__file__).resolve().parent

def check(condition, reason):
    if not condition:
        raise ValueError(reason)

def verify():
    p = json.loads((BASE / "profile.json").read_text(encoding="utf-8"))
    check(p == profile, "Offline reconstruction differs from profile.json")
    check(p["id"] == "USA", "Country mismatch")
    check([s["domain"] for s in p["sections"]] == list(range(1,16)), "Missing section")
    sources = {s["id"] for s in p["sources"]}
    check(len(sources) == len(p["sources"]), "Duplicate source ID")
    used = set()
    for s in p["sources"]:
        check(s["url"].startswith("https://") and all(s[k] for k in ["org","title","released","terms"]), s)
        check(s["sha256"] is None or re.fullmatch("[0-9a-f]{64}", s["sha256"]), s["id"])
    for row in p["sections"] + p["cases"]:
        check(row["text"] and row["limit"] and row["sources"], row)
        used.update(row["sources"])
    items = p["series"]
    check(set(s["domain"] for s in items) == set(range(1,16)), "Missing domain measurements")
    check(len({s["name"] for s in items}) == len(items), "Duplicate indicator")
    years = {str(y) for y in YEARS}
    for s in items:
        used.add(s["source"])
        check(all(s[k] for k in ["name","unit","period","locator","kind","values"]), s["name"])
        check(set(s["values"]) <= years | {"2026"}, s["name"])
        for v in s["values"].values():
            check(type(v) in (int,float) and math.isfinite(v), s["name"])
        for year, ref in s.get("refs",{}).items():
            check(year in s["values"], s["name"])
            used.add(ref.get("source", s["source"]))
    check(not used ^ sources, "Unresolved or unused source IDs "+str(used ^ sources))
    check(len(D["bts"]) == 72 and len(D["bts"]["2023-04"]) == len(D["fields"]), "BTS dates")
    check(bts(100,2023) == 29942814 and bts(11,2023) == 12697431, "April 2023 duplicated")
    check(D["bts"]["2023-04"][list(D["fields"]).index("13")] is None,"Preserve VMT gap")
    for code, rows in D["fed"].items():
        for year, monthly in rows.items():
            check(len(monthly)==(10 if year=="2026" else 12), "G.17 monthly coverage "+code+year)
        check(abs(sum(rows["2022"])/12-100)<0.01, "Wrong index base: "+code)
    values = {s["name"]:s["values"] for s in items}
    for i,year in enumerate(YEARS):
        y = str(year)
        v = lambda name: values[name][y]
        check(v("出生人数") - v("死亡人数") == v("人口自然增长量"), y+" natural growth")
        check(v("人口自然增长量") + v("国际净迁入人数") == v("常住人口净增量"), y+" population")
        check(0 < v("都会统计区常住人口") <= v("常住人口"), y+" metro")
        check(0 < v("家庭户宽带订阅率") < 100, y+" broadband")
        check(abs(v("公路机动车行驶总里程") - v("乡村道路机动车行驶里程") - v("城市道路机动车行驶里程")) <= 1, y+" VMT")
        check(bts(127,y)==bts(131,y)+bts(129,y), y+" air passengers")
        check(abs(bts(132,y) - bts(133,y) - bts(135,y))<1, y+" cross-border totals")
        check(abs(v("一次能源进口量")-v("一次能源出口量")-v("一次能源净进口量"))<=1.1e-6, y+" energy")
        check(abs(v("货物贸易差额")+v("服务贸易差额")-v("货物与服务贸易差额"))<=1,y+" trade")
        check(abs(sum(D["omb3"][str(k)][i] for k in range(18,23))-v("联邦国际事务净支出"))<=2,y+" foreign affairs")
        for crop in D["agr"].values():
            check(abs(crop["output"][i] / crop["harvest"][i] - crop["yield"][i]) < .0051, y+" crop yield")
        if year<=2024:
            check(abs(v("公共道路及街道总长度")-v("乡村公共道路长度")-v("城市公共道路长度"))<=1,y+" road length")
    for y in sorted(years | {"2026"}):
        check(abs(values["联邦财政收入"][y]-values["联邦财政支出"][y]-values["联邦财政收支差额"][y])<=1,y+" federal balance")
    check(values["联邦国防职能净支出"]["2026"]==965160 and D["mts"]["National Defense"][1]==916649,"Treasury annual, not projected, amounts")
    n_full = sum(years.issubset(s["values"]) for s in items)
    n_obs = sum(len(s["values"]) for s in items)
    print(f"USA OK | 15 domains | {len(items)} series | {n_full} covering 2021-25 | {n_obs} observations | {len(sources)} sources | {len(p['cases'])} cases")
    if "--cached" in sys.argv:
        from extract import CACHE, extract
        for name,digest in D["hashes"].items():
            check(hashlib.sha256((CACHE/name).read_bytes()).hexdigest() == digest, "Source changed: "+name)
        check(extract() == D, "Raw re-extraction differs from release input")
        print(f"USA source re-extraction OK | {len(D['hashes'])} matched files")

if __name__ == "__main__":
    verify()
