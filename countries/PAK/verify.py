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
    ok(doc["id"]=="PAK","Country code")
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
        ok("2026" not in vals or s["period"] in {"截至 6 月财年","上年 7 月至 3 月","3 月报告期","3 月末"},name)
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

        near(v("注册机动车总数"),sum(v("注册"+n) for n in "两轮摩托车 三轮摩托车 轿车及越野车等 出租车等 巴士 货车 其他机动车".split()),0)
        near(v("商品进口额修订值"),v("修订前商品进口额")+v("进口额修订增量"),0)
        near(v("商品贸易差额修订值"),v("商品出口额")-v("商品进口额修订值"),0)
        near(v("电信订阅合计"),v("固定电话订阅")+v("移动电话订阅"),.01)
        near(v("数据使用总量"),v("移动数据使用量")+v("固定数据使用量"),0)
        near(v("邮局总数"),v("城镇邮局")+v("农村邮局"),0)
        near(v("两类转移项目合计"),v("有条件转移项目额")+v("无条件转移项目额"),.01)
        near(v("两季地表水供应合计"),v("夏季作物季地表水供应")+v("冬季作物季地表水供应"),.01)
        near(v("发电总装机"),sum(v(n+"装机") for n in "水电 火电 核电 其他可再生能源".split()),1)
        near(v("年表所列发电总量")-sum(v(n+"发电量") for n in "水电 火电 核电 其他可再生能源".split()),
             v("进口电量") if y in ("2024","2025") else 0,1)
    for y in sorted(YEARS|{"2026"}):
        near(v("基本价格增加值总计"),sum(v(n+"现价增加值") for n in "农林牧渔业 工业 服务业".split()),1)
        near(v("市场价格国内生产总值"),v("基本价格增加值总计")+v("间接税")-v("补贴"),1)
        near(v("制造业现价增加值"),sum(v(n+"现价增加值") for n in "大规模制造业 小规模制造业 屠宰业".split()),1)
        near(v("农林牧渔业现价增加值"),sum(v(n+"现价增加值") for n in "种植业 畜牧业 林业 渔业".split()),1)
        def g(n):
            return v("合并财政"+n)
        near(g("总收入"),g("税收")+g("非税收入"),1)
        near(g("总支出"),g("经常支出")+g("发展支出与净贷款")+g("统计差额"),1)
        near(g("预算余额"),g("总收入")-g("总支出"),0)
        near(g("初级余额"),g("预算余额")+g("利息支出"),0)
        near(-g("预算余额"),g("国内净融资")+g("国外净融资"),0)
    near(v("商品出口快报值")-v("商品进口快报值"),v("商品贸易差额快报值"),0)
    near(v("商品进口快报值")-v("商品进口额央行年报值"),33,0)
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))
