"""Offline tests. Add --cached to check the optional original documents."""
import hashlib
import json
import math
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
from build import profile, D, YEARS

BASE=Path(__file__).resolve().parent

def require(test, message):
    if not test:
        raise ValueError(message)

def verify():
    p=json.loads((BASE/"profile.json").read_text(encoding="utf8"))
    require(p==profile and p["id"]=="ISR","Offline reconstruction differs")
    require([i["domain"] for i in p["sections"]]==list(range(1,16)),"Missing or duplicate domain")
    ids={s["id"] for s in p["sources"]}
    used=set()
    require(len(ids)==len(p["sources"]),"Duplicate source")
    for s in p["sources"]:
        require(s["url"].startswith("https://") and all(s[k] for k in ("org","title","released","terms")),s)
        require(s["sha256"] is None or re.fullmatch("[a-f0-9]{64}",s["sha256"]),s["id"])
    for x in p["sections"]+p["cases"]:
        require(x["sources"] and x["text"] and x["limit"],x)
        used.update(x["sources"])
    series=p["series"]
    require({s["domain"] for s in series}==set(range(1,16)),"Missing data")
    v={s["name"]:s["values"] for s in series}
    require(len(v)==len(series),"Duplicate indicator name")
    window=set(map(str,YEARS))
    for s in series:
        used.add(s["source"])
        require(all(s[k] for k in ("name","unit","locator","period","kind","values")),s)
        require(set(s["values"]) <= window | {"2026"},s["name"])
        require(all(type(x) in (float,int) and math.isfinite(x) for x in s["values"].values()),s["name"])
        for year,ref in s.get("refs",{}).items():
            require(year in s["values"],s["name"])
            used.add(ref.get("source",s["source"]))
    require(used==ids, f"Undefined or unused source {used^ids}")
    for period,allowed in [("annual",window),("q1",{"2025","2026"})]:
        t=D[period]
        for tab,rows in t.items():
            require(set(rows)==allowed,"Year mismatch "+period+tab)
        for y in allowed:
            load,unload,total=t["19"][y]
            require(abs(load+unload-total)<=1,"Port cargo totals "+y)
            air=t["33"][y]
            require(abs(air[1]+air[3]-air[5])<=1,"Air cargo totals "+y)
            require(abs(air[0]+air[2]-air[4])<=1,"Air mail totals "+y)
            units,teu,weight=t["20"][y]
            require(0<units<teu<2*units and weight<total,"Container units "+y)
            require(0<t["27"][y][0]<t["27"][y][1],"Domestic carrier share "+y)
            if period=="annual":
                require(sum(t["38"][y][1:-1])==t["38"][y][-1],"Registered vehicles "+y)
                require(abs(1000*t["10"][y][1]/t["10"][y][0]-v["铁路旅客平均乘距"][y])<=.0051,"Passenger distance "+y)
                require(abs(1000*t["9"][y][0]/t["8"][y][0]-v["铁路货物平均运距"][y])<=.0051,"Freight distance "+y)
                require(abs(v["广义政府总收入占国内生产总值比重"][y]-v["公共支出占国内生产总值比重"][y]-v["广义政府财政余额占国内生产总值比重"][y])<.016,"Balance "+y)
                require(abs(v["男性失业人数"][y]+v["女性失业人数"][y]-v["失业总人数"][y])<.11,"Unemployment "+y)
                require(v["小客车行驶总里程"][y]+v["货车行驶总里程"][y]<v["机动车行驶总里程"][y],"Motor vehicles "+y)
                require(v["全国国防净消费占国内生产总值比重"][y]==round(D["bank"]["f10"]["I"][YEARS.index(int(y))],2),"National accounts column")
    for y,a in D["aid"].items():
        require(abs(a[2]+a[3]-a[4])<=.101,"ODA rounding "+y)
    require(v["港口货物吞吐量"]["2022"]==60707,"Keep the consistent Table 19 series")
    require(v["对外官方发展援助总额"]["2025"]==355.2,"CBS estimate selected")
    require(v["铁路旅客发送量"]["2025"]==71846.3 and v["国际航空旅客吞吐量"]["2025"]==18444.8,"National totals")
    n=sum(window<=s["values"].keys() for s in series)
    print(f"ISR OK | 15 domains | {len(series)} series | {n} covering 2021-25 | {sum(len(s['values']) for s in series)} observations | {len(ids)} sources | {len(p['cases'])} cases")
    if "--cached" in sys.argv:
        from extract import CACHE,extract
        for name,digest in D["hashes"].items():
            require(hashlib.sha256((CACHE/name).read_bytes()).hexdigest()==digest,"Document changed "+name)
        require(extract()==D,"Re-extraction differs from facts.json")
        print("Source re-extraction OK |",len(D["hashes"]),"matched files")

if __name__=="__main__":
    verify()
