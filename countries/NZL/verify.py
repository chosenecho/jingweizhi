"""Verify the local release. Optional --cache replays original published inputs."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from collections import Counter
from urllib.parse import urlsplit

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import extract
import generate
from extract import check, YEARS, SOURCES


def audit(code,nobs,nrows,nfull):
    profile=json.loads((ROOT/"profile.json").read_text(encoding="utf-8"))
    check(profile==generate.build(),"published snapshot differs from offline reconstruction")
    check(profile["id"]==code and all(profile[k] for k in ("local","lead","title")),"profile")
    ids=set()
    for s in profile["sources"]:
        check(s["id"] not in ids and all(s[k] for k in ("id","title","org","url","released","terms")),s)
        ids.add(s["id"])
        parsed=urlsplit(s["url"])
        check(parsed.scheme=="https" and parsed.netloc,s)
        check(s["sha256"] is None or re.fullmatch("[a-f0-9]{64}",s["sha256"]),s)
    hashes=json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))["hashes"]
    check(set(hashes)=={s["id"] for s in SOURCES if s["extract"]},"hash coverage")
    sections=profile["sections"]
    check([s["domain"] for s in sections]==list(range(1,16)), "domain order")
    coverage=set()
    for s in sections+profile["cases"]:
        check(s["text"] and s["limit"] and s["sources"] and set(s["sources"])<=ids,s)
        coverage.update(s["sources"])
    check(coverage==ids,ids-coverage)
    values={}
    groups=Counter()
    for s in profile["series"]:
        check(all(s[k] for k in ("name","period","values","note","locator","kind","unit","source")),s)
        check(s["name"] not in values and s["source"] in ids,s)
        v=s["values"]
        values[s["name"]]=v
        groups[s["domain"]]+=1
        check(set(s.get("refs",{}))<=set(v)<=set(YEARS),s)
        for y,num in v.items():
            check(type(num) in (float,int) and math.isfinite(num),(s,y))
            point={**s,**s.get("refs",{}).get(y,{})}
            check(point["source"] in sections[s["domain"]-1]["sources"] and point["locator"] and point["kind"],(s,y))
    check(set(groups)==set(range(1,16)),groups)
    check(len(values)==nrows and sum(map(len,values.values()))==nobs,"size mismatch")
    check(sum(set(YEARS[:5])<=set(v) for v in values.values())==nfull,"five-year coverage")
    print(code,len(ids),"sources",len(hashes),"hashed files",len(profile["cases"]),"cases",
          len(groups),"domains",nrows,"series",nobs,"observations",nfull,"complete",
          sum("2026" in v for v in values.values()),"reaching 2026")
    return values


def replay():
    frozen=json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))
    check(extract.extract(extract.CACHE)==frozen,"raw input or extraction mismatch")
    print("Original source hashes and re-extracted data agree")


def reconcile(v,tolerance,total,*parts):
    for y,a in v[total].items():
        delta=abs(a-sum(v[k][y] for k in parts))
        check(delta<=tolerance+1e-7,(total,y,delta))


def validate():
    v=audit("NZL",760,140,125)
    reconcile(v,0,"内陆货物运输总周转量","铁路货物周转量","公路货物周转量")
    reconcile(v,1,"公路客运周转量","小汽车客运周转量","巴士客运周转量")
    reconcile(v,1,"全经济温室气体排放量","产业温室气体排放量","住户温室气体排放量")
    reconcile(v,2,"货物与服务进口额","货物进口额","服务进口额")
    reconcile(v,2,"货物与服务出口额","货物出口额","服务出口额")
    reconcile(v,1,"初级产业出口额","乳制品出口额","肉类与羊毛出口额","园艺产品出口额","林产品出口额","水产品出口额","大田作物出口额","加工食品及其他出口额")
    reconcile(v,.01,"官方发展援助总额","双边发展援助","多边发展援助")
    reconcile(v,1,"长期移入人口","长期移出人口","国际净移入人口")
    reconcile(v,0,"按七类能源加总的发电量",*[s[0] for s in generate.MBIE])
    check(v["按七类能源加总的发电量"]["2025"]==44140,"MBIE published total")
    check(round(100*v["铁路货物周转量"]["2025"]/v["内陆货物运输总周转量"]["2025"],1)==12.2,"rail share")
    check(v["货物与服务进口额"]["2026"]-v["货物与服务出口额"]["2026"]==2947,"trade")
    check(v["核心政府国防功能实际费用"]["2026"]-v["核心政府国防功能实际费用"]["2025"]==254,"fiscal")
    for y in ("2025","2026"):
        rates=[v[f"坎特伯雷重启理赔{n}个月内结案比例"][y] for n in (6,12,24)]
        check(rates==sorted(rates) and 0<=min(rates)<=max(rates)<=100,rates)
    print("NZL checks passed")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",action="store_true")
    args=parser.parse_args()
    validate()
    if args.cache:
        replay()

