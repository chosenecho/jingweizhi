"""Run with standard Python from any directory. --cache adds private upstream replays."""
import hashlib
import json
import math
import re
import sys
import argparse
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import generate
import extract


def require(condition, detail):
    if not condition:
        raise ValueError(str(detail))


def audit(profile):
    require(profile == generate.build(), "profile differs from generation")
    sections, data = profile["sections"], profile["series"]
    require(profile["id"] == "AUS" and [s["domain"] for s in sections] == list(range(1,16)), "section order")
    ids=set()
    for src in profile["sources"]:
        require(src["id"] not in ids and src["url"].startswith("https://"),src)
        require(all(src[k] for k in ("id","title","released","org","terms")),src)
        require(src["sha256"] is None or re.fullmatch("[a-f0-9]{64}",src["sha256"]),src)
        ids.add(src["id"])
    used = set()
    for row in sections+profile["cases"]:
        require(row["text"] and row["limit"] and row["sources"] and set(row["sources"])<=ids,row)
        used.update(row["sources"])
    v={}
    counts=Counter()
    for s in data:
        require(s["name"] not in v and all(s[k] for k in ("name","period","kind","values","locator","unit","note")),s)
        years=s["values"]
        require(s["source"] in ids and set(s.get("refs",{})) <= set(years),s)
        counts[s["domain"]]+=1
        v[s["name"]]=years
        for y,n in years.items():
            require(re.fullmatch("202[1-6]",y) and type(n) in (int,float) and math.isfinite(n), (s,y,n))
            resolved={**s,**s.get("refs",{}).get(y,{})}
            require(resolved["source"] in sections[s["domain"]-1]["sources"] and resolved["kind"] and resolved["locator"],(s,y))
            used.add(resolved["source"])
    require(used==ids and set(counts)==set(range(1,16)),(used^ids,counts))
    require(len(v)==120 and sum(map(len,v.values()))==663, "changed snapshot size")
    require(sum(all(str(y) in x for y in range(2021,2026)) for x in v.values())==115,"window coverage")
    def reconcile(tol, total, *parts):
        for y,val in v[total].items():
            delta=abs(val-sum(v[item][y] for item in parts))
            require(delta <= tol+1e-7,(y,total,delta))
    for mode in ("公路","铁路","沿海水运"):
        reconcile(.1,mode+"货物周转量",mode+"散货周转量",mode+"非散货周转量")
    reconcile(.1,"铁路客运周转量","首府城市重轨客运周转量","首府城市轻轨客运周转量","其他铁路客运周转量")
    reconcile(.1,"境内货物运输总周转量","境内散货运输总周转量","境内非散货运输总周转量")
    reconcile(0,"可再生电力供应量","水力发电供应量","风力发电供应量","太阳能发电供应量")
    reconcile(0,"联邦一般政府现金收入","联邦一般政府现金支付","联邦一般政府基础现金余额")
    reconcile(.1,"出生人数","死亡人数","人口自然增加")
    reconcile(.01,"官方发展援助总额","双边发展援助","多边发展援助")
    require(round(100*v["铁路货物周转量"]["2026"]/v["境内货物运输总周转量"]["2026"],1)==56.4,"rail share")
    require(v["联邦国防功能预算决算费用"]["2026"]-v["联邦国防功能预算决算费用"]["2025"]==6345,"FBO")
    print("AUS OK",len(ids),"sources",len(sections),"domains",len(v),"series",sum(map(len,v.values())),"values",len(profile["cases"]),"cases")


def replay():
    import csv
    saved=json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))
    require(saved==extract.extract(extract.CACHE),"upstream data or extraction changed")
    indices={10:[10,1,5,9,0,4,11,2,6,13,3,8],15:[2,0,1,3],59:[-1,0,3],62:[1,2],
             63:[-1,0,2],95:[-1],97:[0,1,2],98:[-1],99:[-1],100:[0,1,2,3,4],
             101:[0,1,5,6],107:[-1],108:[-1],111:[-1],123:[-1],124:[-1],127:[-1]}
    sample=json.loads((extract.CACHE/"bitre_data.json").read_text(encoding="utf-8-sig"))
    with (ROOT/"transport.csv").open(encoding="utf-8-sig",newline="") as fp:
        for row in csv.DictReader(fp,delimiter="|"):
            page=row["page"]
            column=indices[int(page)].pop(0)
            for y,arr in sample[page].items():
                require(extract.numeric(row[y])==arr[column],(row["name"],y,row[y],arr[column]))
    require(not any(indices.values()), "transport column count")
    print("11 input files and BITRE annual transcriptions agree")


if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",action="store_true")
    args=parser.parse_args()
    audit(json.loads((ROOT/"profile.json").read_text(encoding="utf-8")))
    if args.cache:
        replay()
