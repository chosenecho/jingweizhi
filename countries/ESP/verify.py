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
    v=audit("ESP",1064,213,194)
    reconcile(v,1,"欧盟口径人口总变动","欧盟口径人口自然变动","欧盟口径净迁移及统计调整")
    reconcile(v,1,"一般政府总收入","一般政府净借出或净借入","一般政府总支出")
    reconcile(v,1,"货物和服务进口额","货物进口额","服务进口额")
    reconcile(v,1,"货物和服务出口额","货物出口额","服务出口额")
    reconcile(v,1,"海港货物总吞吐量","海港进港货物吞吐量","海港出港货物吞吐量")
    reconcile(v,.01,"官方发展援助总额","双边发展援助","多边发展援助")
    reconcile(v,1,"铁路全部货运周转量（详细报表）","铁路国内货运周转量（详细报表）","铁路国际货运周转量（详细报表）","铁路过境货运周转量（详细报表）")
    reconcile(v,1,"铁路全部客运周转量（详细报表）","铁路国内客运周转量（详细报表）","铁路国际客运周转量（详细报表）")
    reconcile(v,1,"民航全部旅客量","民航国内旅客量","民航国际旅客量")
    reconcile(v,1,"民航全部货邮装卸量","民航国内货邮装卸量","民航国际货邮装卸量")
    reconcile(v,0,"铁路全部列车运行里程","铁路客运列车运行里程","铁路货运列车运行里程")
    reconcile(v,1,"本国登记货车全部货运周转量","本国登记货车国内货运周转量","本国登记货车国际货运周转量")
    reconcile(v,0,"公共城市供水网络供入量","公共城市供水网络登记水量","公共城市供水网络未登记水量")
    reconcile(v,0,"公共城市供水网络未登记水量","公共城市供水网络实际损失量","公共城市供水网络表观损失量")
    for title in ["伤亡事故","事故死亡人数","事故住院受伤人数","事故未住院或短时治疗受伤人数"]:
        reconcile(v,0,"全国道路"+title,"城市道路"+title,"城际道路"+title)
    reconcile(v,0,"全国道路事故伤亡合计人数","全国道路事故死亡人数",
              "全国道路事故住院受伤人数","全国道路事故未住院或短时治疗受伤人数")
    for prefix in ("INE","INE前十个月"):
        reconcile(v,3,prefix+"公共客运总量",prefix+"城市公共客运量",prefix+"城际定班客运量",prefix+"专用及非定班客运量")
        reconcile(v,3,prefix+"城市公共客运量",prefix+"地铁客运量",prefix+"城市定班公交客运量")
        reconcile(v,3,prefix+"城际定班客运量",prefix+"城际定班客车客运量",prefix+"城际铁路客运量",
                  prefix+"沿海国内航运客运量",prefix+"国内航空客运量")
        for y,n in v[prefix+"城际铁路客运量"].items():
            delta=n-sum(v[prefix+k+"铁路客运量"][y] for k in ("市郊","中途","长途"))
            check(abs(delta)<=4 if y!="2023" else delta==(-2000 if prefix=="INE" else -2001),(prefix,y,delta))
    for y in YEARS[:5]:
        check(v["欧盟口径年初常住人口"][str(int(y)+1)]-v["欧盟口径年初常住人口"][y]
              ==v["欧盟口径人口总变动"][y],("population",y))
        check(v["IGAE一般政府总支出"][y]==v["一般政府总支出"][y],("government",y))
    print("Reconciled modes, road deaths, population, water, aid, public accounts and trade")



if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",action="store_true")
    args=parser.parse_args()
    validate()
    if args.cache:
        replay()

