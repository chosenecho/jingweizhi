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
    ok(doc["id"]=="VNM","Country code")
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
        ok("2026" not in vals or s["period"] in {"1—9 月同比","第三季度同比","1—11 月"},name)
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

        for a,b in [("男性","女性"),("城镇","乡村")]:
            near(v("年平均人口"),v(a+"年平均人口")+v(b+"年平均人口"),.1)
            near(v("15岁及以上劳动力"),v(a+"劳动力")+v(b+"劳动力"),.1)
        near(v("全国就业人数"),sum(v(n+"部门就业人数") for n in ["国有","非国有","外商投资"]),.1)
        near(v("集中新造林面积"),sum(v("新增"+n+"林面积") for n in ["生产","防护","特用"]),.1)
        ok(v("医疗保险参保人数")>v("社会保险参保人数")>v("失业保险参保人数")>0,y)
        near(v("水产品总产量"),v("养殖水产品产量")+v("捕捞水产品产量"),.1)
        for n in ("客运量","客运周转量","货运量","货运周转量"):
            groups=["铁路","公路","民航"]+(["水路"] if n.startswith("客") else ["内河","海运"])
            near(v("全国"+n),sum(v(g+n) for g in groups),.1)
        for n in ["名义","实际"]:
            near(v(n+"国内生产总值"),sum(v(g+n+"增加值") for g in ["农林渔业","工业与建筑业","服务业"])+v(n+"产品税减补贴"),1)
        near(v("名义国民总收入"),v("名义国内生产总值")+v("来自境外的初次收入净额"),1)
        near(v("邮政电信业务收入"),v("邮政业务收入")+v("电信业务收入"),.1)
        for n in ["商品出口额","商品进口额"]:
            near(v("全国"+n),v("国内部门"+n)+v("外商投资部门"+n),.1)
        for n in ["产量","播种面积"]:
            diff=v("全年稻谷"+n)-sum(v(a+"稻谷"+n) for a in ("冬春季","夏秋及秋冬季","季节性稻作"))
            near(diff,[4.5,2.3,5.4,5.5,3.9][int(y)-2021] if n=="产量" else 0,.1 if n=="播种面积" else 0)
        ok(v("中央财政支出总计")>v("中央财政分领域支出")+v("中央财政对地方补助"),y)
        ok(v("中央财政分领域支出")>v("中央财政经常支出")>v("中央财政国防经常支出"),y)
    ok(rows["实际GDP增速"]["values"]["2025"]==8.02,"real GDP")
    ok(rows["前11个月商品逆差"]["values"]["2026"]==7.81,"Nov 2026")
    ok(rows["中央财政国防经常支出"]["values"]["2025"]==272566,"Annex V")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))
