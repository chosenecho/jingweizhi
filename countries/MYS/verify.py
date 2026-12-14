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
    ok(doc["id"]=="MYS","Country code")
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
        ok("2026" not in vals or s["period"] in {"年中","1—11 月","上半年","1—10 月","第三季度","第三季度同比","财政年度"},name)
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

        def total(name,*parts,tol=0):
            near(v(name),sum(v(p) for p in parts),tol)
        total("全国油棕种植面积","马来半岛油棕种植面积","沙巴油棕种植面积","砂拉越油棕种植面积",tol=1)
        total("全国人口","男性人口","女性人口",tol=.1)
        total("劳动力人数","就业人数","失业人数",tol=.1)
        total("全部机动车登记量",*[k+"登记量" for k in ["汽车","摩托车","厢型车","货车","巴士","其他车辆"]])
        total("港口集装箱总吞吐量",*["港口"+k+"集装箱吞吐量" for k in ["进口","出口","转运"]],tol=1)
        near(v("港口货物总吞吐量")-sum(v("港口"+k+"货物吞吐量") for k in ["进口","出口","转运"]),
             {"2024":84,"2025":3330}.get(y,0),1)
        for m in ("机场旅客吞吐量","机场航空货运量"):
            total("全国"+m,"马来半岛"+m,"沙巴组"+m,"砂拉越组"+m,tol=1)
        total("电力总供应量","本地电力供应量","电力进口量",tol=.002)
        total("本地电力供应量","公共设施供电量","私人设施供电量",tol=.002)
        total("境内用电量","工商业等用电量","家庭用电量",tol=.002)
        total("电力总供应量","境内用电量","电力出口量","电力损耗量",tol=.002)
        total("商品出口额","本地产品出口额","再出口额",tol=.002)
        total("商品贸易总额","商品出口额","商品进口额",tol=.002)
        near(v("商品贸易余额"),v("商品出口额")-v("商品进口额"),.002)
        total("联邦财政收入","联邦直接税","联邦间接税","联邦非税收入","联邦非收入性收款",tol=2)
        near(v("联邦财政余额"),v("联邦财政收入")-v("联邦经常支出")-v("联邦发展支出净额")-v("联邦新冠基金支出"),1)
        total("实际国内生产总值","农业实际增加值","采矿采石业实际增加值","制造业实际增加值","建筑业实际增加值","服务业实际增加值","实际进口税",tol=.005)
        ok(v("联邦安全类发展支出")>v("联邦国防发展支出"),y)
        near(v("全年外来直接投资净流入额"),v("全年外来直接投资流入额")-v("全年外来直接投资流出额"),.002)
        if y!="2021":
            total("洪灾直接损失总额",*[k+"洪灾损失" for k in ("住宅","商业场所","车辆","公共资产及基础设施","农业","制造业")],tol=.2)
    ok(rows["联邦国防发展支出"]["refs"]["2026"]["kind"]=="修订估计","Status of 2026")
    ok(rows["巴士登记量"]["refs"]["2021"]["kind"]=="含差额推算","Missing row")
    ok(rows["全国机场旅客吞吐量"]["values"]["2025"]==107982367,"MOT passenger total")
    ok(rows["洪灾直接损失总额"]["values"]["2021"]==6112.5,"DOSM 2021 comparison")
    ok(len(complete)==146 and len(rows)==154 and len(sources)==36,"Unexpected row count")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))

