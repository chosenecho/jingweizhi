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
    ok(doc["id"]=="ARE","Country code")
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
        ok("2026" not in vals or s["period"] in {"财政年度","第三季度","9 月末","1—10 月","5 月 4 日通报","第一季度同比","上半年","上半年同比"},name)
        for y,n in vals.items():
            r=s|refs.get(y,{})
            ok(r["kind"] and r["locator"] and type(n) in (float,int) and math.isfinite(n),(name,y))
            used.add(r["source"])
    ok(used==set(sources),used^set(sources))
    complete=[s for s in rows.values() if YEARS<=set(s["values"])]
    ok({s["domain"] for s in complete}>={1,2,4,5,6,7,8,9,10,11,12,13,14},"Five-year coverage")
    for y in sorted(YEARS):
        def v(key):
            return rows[key]["values"][y]
        def near(a,b,margin):
            ok(abs(a-b)<margin+1e-8,(y,a,b))

        near(v("道路事故 · 事故合计"),sum(v("道路事故 · "+n) for n in "碰撞 撞及行人 翻车 其他".split()),0)
        near(v("机场客流 · 合计")-sum(v("机场客流 · "+n) for n in "到达 出发 过境".split()),100 if y=="2025" else 0,.11)
        if y!="2025":near(v("机场起降 · 合计"),v("机场起降 · 到达")+v("机场起降 · 出发"),0)
        for m in ["签单毛保费","已付赔款毛额","保单数"]:
            near(v("境内全险种 · "+m),sum(v("境内"+n+" · "+m) for n in ["财产及责任险合计","健康险","人身保险及资金积累险"]),2)
        for n,p in [("制造业","食品、饮料和烟草 纺织和皮革制品 家具及其他木制品 纸及纸制品 化学、石油与石化产品 基本金属制品 金属制品、机械及设备制造 其他制造"),
                    ("建筑和房地产","建筑 房地产"),("贸易","批发 零售"),
                    ("全行业合计","农业 采矿采石 制造业 电力、燃气和供水 建筑和房地产 贸易 运输、仓储与通信 金融机构 政府 个人经营贷款 个人消费贷款 其余类别")]:
            near(v("居民信贷余额 · "+n),sum(v("居民信贷余额 · "+t) for t in p.split()),.005)
        for n,p in [("收入","税收 社会缴款 其他收入"),("费用","雇员报酬 商品与服务使用 固定资本消耗 利息支出 补贴 赠款支出 社会福利支出 其他费用"),("总支出","费用 非金融资产投资"),("收入","净借出或净借入 总支出"),("总运营余额","净运营余额 固定资本消耗")]:
            near(v("合并财政 · "+n),sum(v("合并财政 · "+t) for t in p.split()),.21)
    for y in sorted(YEARS|{"2026"}):
        near(v("联邦预算 · 职能分类合计"),sum(v(n) for n in rows if n.startswith("联邦预算 · ") and "合计" not in n),2 if y>="2025" else 0)
    near(v("第三季合并财政 · 收入"),v("第三季合并财政 · 总支出")+v("第三季合并财政 · 净借出或净借入"),.002)
    ok({s["domain"] for s in rows.values()}==DOMAINS,"All 15 domains represented")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))
