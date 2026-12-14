"""Offline semantic checks, source joins and byte-identical regeneration."""
import json
import math
import re
import runpy
from pathlib import Path
from urllib.parse import urlparse

ROOT=Path(__file__).resolve().parent
BASE={str(i) for i in range(2021,2026)}
DOMAINS=set(range(1,16))
FISCAL={"opex","dev","revenue"}


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def check(doc,meta,extract):
    sources={s["id"]:s for s in doc["sources"]}
    require(doc["id"]=="SGP" and len(sources)==len(doc["sources"])==29,"SGP sources")
    require(len({s["url"] for s in sources.values()})==len(sources),"Duplicate URL")
    for key,s in sources.items():
        u=urlparse(s["url"])
        require(u.scheme=="https" and u.netloc and all(s[c].strip() for c in ["org","title","released","terms"]),key)
        if key in meta:
            require(meta[key]["id"] in u.path and re.fullmatch(r"d_[0-9a-f]{32}",meta[key]["id"]),key)
            require(re.fullmatch(r"[0-9a-f]{64}",s["sha256"]) and re.fullmatch(r"[0-9a-f]{64}",meta[key]["api_sha256"]),key)
            require("https://data.gov.sg/open-data-licence" in s["terms"],key)
    require([s["domain"] for s in doc["sections"]]==list(range(1,16)),"Section order")
    used=set()
    require(len(doc["cases"])==3,"Cases")
    for s in doc["sections"]+doc["cases"]:
        require(s["text"] and s["limit"] and s["sources"],"Evidence")
        used.update(s["sources"])
    unique=set()
    matched=set()
    complete=set()
    count=0
    for s in doc["series"]:
        k=s["source"]
        used.add(k)
        name=s["name"]
        require(name and name not in unique and s["domain"] in DOMAINS and s["unit"] and s["note"],name)
        unique.add(name)
        row_id=re.search(r"数据行 (\d+) · ",s["locator"]).group(1)
        require(meta[k]["names"][row_id] in s["locator"] and meta[k]["code"] in s["locator"],name)
        require(s["values"]==extract[k][row_id] and (k,row_id) not in matched,name)
        matched.add((k,row_id))
        years=BASE.copy()
        if k in FISCAL|{"pop","land","q3"}:
            years.add("2026")
        if (k,row_id)==("tel","10"):
            years.remove("2021")
        require(years==set(s["values"]) and set(s.get("refs",{}))<=years,name)
        if BASE<=years:
            count+=1
            complete.add(s["domain"])
        for y,v in s["values"].items():
            require(type(v) in (float,int) and math.isfinite(v),(name,y))
            kind=(s|s.get("refs",{}).get(y,{}))["kind"]
            if k in FISCAL:
                require(s["period"].startswith("财年") and kind=={"2025":"修订估计","2026":"预算"}.get(y,"审计实绩"),(name,y))
            elif k in {"factory","cluster"} and y=="2025":
                require(kind=="初步估计",name)
            elif k=="q3":
                require(s["period"]=="第三季度同比",name)
    require(used==set(sources) and complete==DOMAINS,"Source or period coverage")
    require(matched=={(k,i) for k,r in extract.items() for i in r} and count==167,"Row coverage")
    for year in sorted(BASE|{"2026"}):
        def v(k,i):
            return extract[k][str(i)][year]
        def near(a,b,tol=0):
            require(abs(a-b)<=tol+1e-8,(year,a,b,tol))
        def total(k,parent,children,tol=0):
            near(v(k,parent),sum(v(k,i) for i in children),tol)
        total("pop",1,[2,5])
        total("pop",2,[3,4])
        near(v("pop",1)/v("land",1),v("pop",8),.5)
        for k in FISCAL:
            require(v(k,1)>v(k,4),(k,year))
        if year=="2026":
            near(v("q3",1),6.1)
            near(v("opex",12)+v("dev",12),24933.9)
            continue
        total("motor",1,range(2,8))
        total("roads",1,range(2,6),1)
        total("transit",1,[2,3])
        total("air",1,[2,3])
        total("air",4,[5,6,7])
        near(v("air",8)-v("air",9)-v("air",10),-1 if year=="2023" else 0)
        total("port",1,[2,3],.1)
        total("power",2,[3,8,16,17,18],.2)
        total("water",1,[2,3],.1)
        total("farms",1,range(2,7))
        total("fire",1,[2,5])
        total("fire",2,[3,4])
        total("ems",1,[2,3,4])
        total("tel",13,[14,15],.1)
        total("tel",17,[18,19,20],.2)
        near(v("factory",7)/1000,sum(v("cluster",i) for i in [2,7,12,15,18,22]),.3)
        near(v("bop",2),v("bop",3)-v("bop",4),.1)
        near(v("bop",5),v("bop",6)-v("bop",49),.1)
        if year=="2025":
            near(v("air",4),69981737)
            near(v("port",4),44663.7)
            near(v("opex",12)+v("dev",12),23440.3)
    print(doc["id"],"OK",len(sources),"sources",len(unique),"series",count,"full windows",
          sum(len(s["values"]) for s in doc["series"]),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    module=runpy.run_path(str(ROOT/"build.py"))
    require(raw==module["render"](),"Profile differs from offline reconstruction")
    check(json.loads(raw),module["META"],module["DATA"])


