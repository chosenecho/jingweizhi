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
    ok(doc["id"]=="IND","Country code")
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
        ok("2026" not in vals or s["period"] in {"财年（截至当年3月）","7—9 月同比","1 月 24 日"},name)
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

        near(v("规划研究推算的全国人口"),v("规划研究推算的城镇人口")+v("规划研究推算的农村人口"),0)
        near(100*v("规划研究推算的城镇人口")/v("规划研究推算的全国人口"),v("规划研究推算的城镇人口占比"),.008 if y=="2024" else .005)
        ok(v("全国年降水量")>v("全国西南季风期降水量")>0,y)
        near(v("铁路旅客周转量")*1000/v("铁路旅客发送量"),v("铁路旅客平均运距"),.16)
        near(v("铁路全部货物周转量")*1000/v("铁路全部货物发送量"),v("铁路货运平均运距"),1)
        ok(v("铁路计费货物发送量")<v("铁路全部货物发送量"),y)
        ok(v("铁路营业里程")>=v("电气化铁路营业里程"),y)
        near(v("国道工程建成里程")/365,v("国道工程日均建成里程"),.06)
        for item in ["装机容量","发电量"]:
            near(v("全国"+item),v("公用电力合计"+item)+v("非公用电力"+item),.1)
            near(v("公用电力合计"+item),sum(v("公用电力"+n+item) for n in ["水电","火电","可再生能源","核电"]),.11)
        for item in ["产量","播种面积"]:
            near(v("粮食"+item),v("谷物"+item)+v("食用豆类"+item),.1)
        for crop in ["大米","小麦","粮食","食用豆类","粗粮及营养谷物","谷物","玉米","油料作物","花生","油菜籽与芥菜籽"]:
            near(v(crop+"单位面积产量")*v(crop+"播种面积")/1000,v(crop+"产量"),.3)
        near(v("商品出口额")-v("商品进口额"),v("商品贸易差额"),1)
        for item in ["获批","实际使用"]:
            k="印度"+item+"的外部援助"
            near(v(k+"总额"),v(k+"贷款")+v(k+"赠款"),.1)
        def f(k):
            return v("中央政府"+k)
        near(f("经常收入"),f("净税收收入")+f("非税收入"),1)
        near(f("经常赤字"),f("经常支出")-f("经常收入"),1)
        near(f("非举债收入"),f("经常收入")+f("贷款回收")+f("其他资本收入"),1)
        near(f("总支出"),f("经常支出")+f("资本支出"),1)
        near(f("财政赤字"),f("总支出")-f("非举债收入"),1)
        near(f("初级赤字"),f("财政赤字")-f("利息支出"),1)
        ok(v("农村自来水计划中央已使用经费")<=v("农村自来水计划中央及各邦支出总额"),y)
    ok(rows["中央预算主要项目中的国防支出"]["refs"]["2026"]["kind"].endswith("RE"),"BE / RE")
    ok(rows["7—9 月实际GDP同比增速"]["values"]["2026"]==7.9,"National accounts")
    ok(rows["统一支付接口年度交易笔数"]["values"]["2025"]==22828.1,"Calendar-year UPI")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))

