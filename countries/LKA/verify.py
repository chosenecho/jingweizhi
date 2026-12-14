"""No downloads. Check the frozen JSON against the curated rows and identities."""
import json
import math
import re
import runpy
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
YEARS = {str(y) for y in range(2021,2026)}
DOMAINS = set(range(1,16))


def ok(check,message):
    if not check:
        raise ValueError(message)


def check(doc):
    ok(doc["id"]=="LKA","Country code")
    sources={s["id"]:s for s in doc["sources"]}
    ok(len(sources)==len(doc["sources"])==len({s["url"] for s in sources.values()}),"Repeated source")
    for k,s in sources.items():
        u=urlsplit(s["url"])
        ok(u.scheme=="https" and u.netloc and all(s[p].strip() for p in ("released","terms","title","org")),k)
        ok(s["sha256"] is None or re.fullmatch("[0-9a-f]{64}",s["sha256"]),k)
    ok([s["domain"] for s in doc["sections"]]==list(range(1,16)),"Domain order")
    used=set()
    for item in doc["sections"]+doc["cases"]:
        ok(item["sources"] and item["text"] and item["limit"],"Commentary")
        used.update(item["sources"])
    rows={s["name"]:s for s in doc["series"]}
    ok(len(rows)==len(doc["series"]),"Repeated series")
    for name,s in rows.items():
        vals=s["values"]
        refs=s.get("refs",{})
        ok(vals and set(vals)<=YEARS|{"2026"} and set(refs)<=set(vals),name)
        ok(s["domain"] in DOMAINS and all(s[k] for k in ("note","unit","period")),name)
        ok("2026" not in vals or s["period"] in {"第二季度同比"},name)
        for y,n in vals.items():
            r=s|refs.get(y,{})
            ok(r["kind"] and r["locator"] and type(n) in (float,int) and math.isfinite(n),(name,y))
            used.add(r["source"])
    ok(used==set(sources),used^set(sources))
    complete=[s for s in rows.values() if YEARS<=set(s["values"])]
    ok({s["domain"] for s in complete}==DOMAINS,"Five-year coverage")
    for y in sorted(YEARS):
        def v(key):
            return rows[key]["values"][y]
        def near(a,b,margin):
            ok(abs(a-b)<margin+1e-8,(y,a,b))
        near(v("实际增加值合计"),v("农林渔业实际增加值")+v("工业及建筑业实际增加值")+v("服务业实际增加值"),1)
        near(v("实际国内生产总值"),v("实际增加值合计")+v("实际产品税")-v("实际产品补贴"),1)
        near(v("实际国内生产总值"),v("2015 年不变价支出法国内生产总值"),0)
        for p in ["现价","2015 年不变价"]:
            near(v(p+"支出法国内生产总值"),v(p+"最终消费")+v(p+"资本形成总额")+v(p+"货物服务外部差额"),2)
            near(v(p+"政府最终消费"),v(p+"政府集体消费")+v(p+"政府个体消费"),1)
            near(v(p+"货物服务外部差额"),v(p+"货物服务出口")-v(p+"货物服务进口"),1)
        near(v("中央国防部年度预算总额"),[307775.08,373046,409628,423725,442000][int(y)-2021],0)
        if y!="2025":
            near(v("年中人口"),[22156,22181,22037,21916][int(y)-2021],0)
    ok(rows["实际国内生产总值第二季度同比"]["values"]=={"2026":round((3029816/2908570-1)*100,1)},"quarter")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))
