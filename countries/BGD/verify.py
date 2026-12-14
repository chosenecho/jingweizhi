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
    ok(doc["id"]=="BGD","Country code")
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
        ok("2026" not in vals or s["period"] in {"截至 6 月财年","10 月单月"},name)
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

        for name,parts in [
            ("基本价格","农林渔业 广义工业 服务业"),
            ("制造业","大型制造业 中小微制造业 家庭制造业"),
            ("运输仓储业","陆运业（含铁路） 水运业 航空运输业 仓储及运输辅助服务 邮政快递业")]:
            near(v("实际基本价格增加值" if name=="基本价格" else name+"实际增加值"),sum(v(n+"实际增加值") for n in parts.split()),3)
        near(v("实际国内生产总值"),v("实际基本价格增加值")+v("实际税收减补贴"),1.1)
        near(v("国内需求"),v("最终消费")+v("国内投资"),1.1)
        near(v("现价国内生产总值"),v("市场价格国内总支出")+v("支出法统计差异"),2)
        near(v("银行卡合计"),sum(v(x+"卡净数") for x in ["信用","借记","预付"]),0)
        near(v("商品出口离岸额")-v("商品进口离岸额"),v("商品贸易差额"),0.11)
        near(v("经常账户余额"),sum(v(k) for k in ["商品贸易差额","服务净额","初次收入净额","二次收入净额"]),0.21)
        near(v("RHD 管理公路总计里程"),sum(v("RHD 管理"+k+"里程") for k in ["国道","区域公路","县级公路"]),1)
        near(v("国防服务实际支出"),[36198,35573,31789,34848,37576][int(y)-2021],0)
        if y>="2023":
            near(v("国内用电总量"),sum(v(k+"用电") for k in ["居民","农业","工业","商业","其他"]),1)
    ok(rows["劳动者汇款（10 月）"]["values"]=={"2026":2873.63},"period")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))
