"""Check the snapshot against the checked source rows, offline and cache-free."""
from pathlib import Path
from urllib.parse import urlsplit
from math import isfinite
import json
import re
import runpy

ROOT = Path(__file__).resolve().parent
WINDOW = {str(i) for i in range(2021, 2026)}
DOMAINS = set(range(1,16))


def require(test, detail):
    if not test:
        raise ValueError(detail)


def check(profile):
    require(profile["id"] == "PHL" and profile["title"] == "菲律宾", "Country identifier")
    sources = {s["id"]:s for s in profile["sources"]}
    require(len(sources) == len(profile["sources"]), "Duplicate source ID")
    require(len(set(s["url"] for s in sources.values())) == len(sources), "Duplicate URL")
    used = set()
    for key,src in sources.items():
        require(re.fullmatch(r"[a-z0-9_]+",key),key)
        require(all(src[k].strip() for k in ("org","title","released","terms")),key)
        u = urlsplit(src["url"])
        require(u.scheme == "https" and u.netloc and " " not in src["url"],key)
        require(src["sha256"] is None or re.fullmatch("[0-9a-f]{64}",src["sha256"]),key)
    require([s["domain"] for s in profile["sections"]] == list(range(1,16)),"Section order")
    for part in profile["sections"] + profile["cases"]:
        require(part["text"] and part["limit"] and part["sources"],"Missing commentary")
        used.update(part["sources"])
    rows = {s["name"]:s for s in profile["series"]}
    require(len(rows)==len(profile["series"]),"Duplicate name")
    require({r["domain"] for r in rows.values()} == DOMAINS,"Missing data domain")
    for name,row in rows.items():
        require(all(row[k].strip() for k in ("name","unit","period","kind","locator","note")),name)
        values,refs = row["values"],row.get("refs",{})
        require(values and set(values) <= WINDOW | {"2026"} and set(refs)<=set(values),name)
        require("2026" not in values or row["period"] in {"1–6 月","1–9 月"} or row["kind"]=="计划值",name)
        for year,value in values.items():
            effective = {**row, **refs.get(year,{})}
            used.add(effective["source"])
            require(effective["locator"] and effective["kind"] and type(value) in (int,float)
                    and isfinite(value),(name,year))
            if row["unit"] == "%":
                require(0<=value<=100,(name,year,value))
    require(set(sources)==used,("Unknown or unused sources",used ^ set(sources)))

    def v(name):
        return rows[name]["values"][y]

    def near(a,b,tolerance=0):
        require(abs(a-b)<=tolerance+1e-9,(y,a,b,tolerance))

    for y in sorted(WINDOW):
        near(v("PPA 港口货物吞吐量"),v("PPA 港口国内货物吞吐量")+v("PPA 港口外贸货物吞吐量"),1)
        near(v("PPA 港口外贸货物吞吐量"),v("PPA 港口进口货物吞吐量")+v("PPA 港口出口货物吞吐量"),1)
        near(v("国际定期航班客运量"),v("菲律宾承运人国际定期航班客运量")+v("外国承运人国际定期航班客运量"))
        near(v("货物贸易差额（FOB）"),v("货物出口额（FOB）")-v("货物进口额（FOB）"),1)
        near(v("海外菲律宾人现金汇款合计"),v("海外菲律宾人现金汇款陆上工作者")+v("海外菲律宾人现金汇款海上工作者"),1)
        near(v("中央政府国防类支出占总支出比重"),100*v("中央政府国防类支出")/v("中央政府支出总额"),0.005)
        near(v("水账户取水总量"),v("自行使用目的取水量")+v("用于分配的取水量"),0.01)
        near(v("稻谷单产"),v("稻谷产量")/v("稻谷收获面积"),0.01)
        near(v("国道总里程"),v("铺装国道里程")+v("未铺装国道里程"),10 if y=="2025" else 0.01)
        near(v("全国并网和离网总发电量"),v("并网总发电量")+v("离网总发电量"),1)
        near(v("并网总发电量"),sum(v("并网"+fuel+"发电量") for fuel in ["燃煤","燃油","天然气","可再生能源"]),2)
        near(v("并网可再生能源发电量"),sum(v("并网"+fuel+"发电量") for fuel in ["地热","水电","生物质","太阳能","风力"]),2)
    for y in ("2025","2026"):
        near(v("前三季度货物贸易差额（FOB）"),v("前三季度货物出口额（FOB）")-v("前三季度货物进口额（FOB）"),1)
    full = {name for name,r in rows.items() if WINDOW<=set(r["values"])}
    require({rows[name]["domain"] for name in full} == DOMAINS,"Five-year coverage")
    print(f"PHL OK | {len(sources)} sources | {len(rows)} series | {len(full)} full 2021-25"
          f" | {sum(len(s['values']) for s in rows.values())} observations"
          f" | {len(profile['cases'])} cases | {len(DOMAINS)} domains")


if __name__ == "__main__":
    actual = (ROOT / "profile.json").read_bytes()
    expected = runpy.run_path(str(ROOT / "build.py"))["render"]()
    require(actual == expected, "Snapshot differs from build.py or files.json")
    check(json.loads(actual))
