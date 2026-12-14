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
    ok(doc["id"]=="IDN","Country code")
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
        ok("2026" not in vals or s["period"] in {"1–7 月同比","第二季度","第三季度","第二季度同比","第三季度同比"},name)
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
        near(sum(v("一次能源供应中"+fuel+"占比") for fuel in ["煤炭","石油","天然气","新能源与可再生能源"]),100,.02)
        near(v("全国用电量"),v("国家电力公司总售电量")+v("国家电力公司体系外用电量"),1)
        near(v("能源部门温室气体排放"),sum(v(k+"排放") for k in ["能源工业燃烧","制造与建筑燃烧","交通燃烧","其他部门燃烧","燃料逸散"]),2)
        near(v("商品能源终端消费量")/v("全国人口"),v("人均终端商品能源消费量"),.005)
        near(v("国家预算收入"),v("税收收入")+v("非税收入")+v("国家预算接受赠款"),.2)
        near(v("国家预算支出"),v("中央政府支出")+v("对地方转移支付"),.1)
        near(v("国家预算收支差额"),v("国家预算收入")-v("国家预算支出"),10 if y=="2025" else .1)
        ok(v("折算居民食用大米产量")<v("可碾磨干稻谷产量"),y)
        ok(5.1<v("可碾磨干稻谷产量")/v("水稻收获面积")<5.5,y)
    ok(rows["中央政府国防功能支出"]["refs"]["2025"]["kind"]=="展望值","Fiscal status")
    ok(rows["能源部门温室气体排放"]["refs"]["2025"]["kind"]=="待核验初值","GHG status")
    ok(rows["全国用电量"]["values"]["2025"]==455001,"HEESI checksum")
    ok(rows["国内海运货运量"]["values"]["2024"]==379.2,"BPS release version")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))
