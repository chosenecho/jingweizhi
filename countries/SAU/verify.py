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
    ok(doc["id"]=="SAU","Country code")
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
        ok("2026" not in vals or s["period"] in {"第三季度同比","1—9 月","年度调查"},name)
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

        for total,parts in [
          ("财政总收入","财政石油收入 财政非石油收入"),
          ("生产法国内生产总值","产品税净额 行业增加值合计"),
          ("支出法国内生产总值","最终消费 资本形成总额 货物与服务净出口"),
          ("国内最终需求","最终消费 资本形成总额"),
          ("固定资本形成总额","政府固定资本形成 非政府固定资本形成"),
          ("资本形成总额","固定资本形成总额 存货变动"),
          ("最终消费","政府最终消费 私人最终消费"),
          ("农林渔业增加值","种养业、狩猎及相关服务增加值 林业与采伐增加值 渔业与水产养殖增加值"),
          ("供水、排污、废物管理与环境修复业增加值","集水、处理与供应业增加值 污水处理业增加值 废物收集、处理与资源回收业增加值 环境修复及其他废物管理服务业增加值")]:
            residual=-3 if (total,y)==("支出法国内生产总值","2023") else 0
            near(v(total),sum(v(p) for p in parts.split())+residual,0 if residual else 2)
        near(v("财政总支出"),sum(v("财政"+n+"支出") for n in "公共行政 军事 安全与地区行政 市政服务 教育 卫生和社会发展 经济资源 基础设施与运输 一般项目".split()),3)
        near(v("货物与服务净出口"),v("货物与服务出口")-v("货物与服务进口"),1)
        near(v("生产法国内生产总值"),v("支出法国内生产总值"),0)
        near(v("外商直接投资净流入"),v("外商直接投资流入")-v("外商直接投资流出"),.002)
        near(v("全国铺装道路里程"),v("市内铺装道路里程")+v("城际铺装道路里程"),.002)
        ok(v("全国轨道交通客运量")>=v("城际铁路客运量"),y)
        if y in ("2023","2024"): near(v("全国人口估计"),v("本国籍人口估计")+v("外籍人口估计"),0)
        if y=="2025": near(v("全国机场旅客吞吐量"),v("国内航班到发旅客")+v("国际航班到发旅客"),0)
    y="2026"
    near(v("前三季财政总收入"),v("前三季财政石油收入")+v("前三季财政非石油收入"),1)
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))

