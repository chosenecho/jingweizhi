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
    ok(doc["id"]=="THA","Country code")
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
        ok("2026" not in vals or s["period"] in {"1—9 月","第三季度","第三季度同比"},name)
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

        near(v("全国登记人口"),v("男性登记人口")+v("女性登记人口"),0)
        near(v("劳动力调查中年满15岁人口"),v("劳动力总数")+v("非劳动力人数"),.02)
        near(v("劳动力总数"),v("就业人数")+v("失业人数")+v("季节性未活动劳动力"),.02)
        near(v("就业人数"),v("农业就业人数")+v("非农业就业人数"),.02)
        near(v("能源消费二氧化碳排放总量"),v("按部门合计的能源消费二氧化碳排放"),.02)
        near(v("能源消费二氧化碳排放总量"),sum(v(k+"消费二氧化碳排放") for k in ["石油","天然气","煤炭与褐煤"]),.02)
        near(v("能源消费二氧化碳排放总量"),sum(v(k+"部门二氧化碳排放") for k in ["发电","运输","工业","其他"]),.02)
        near(v("国内水运货运量"),v("国内内河货运量")+v("国内沿海货运量"),0)
        near(v("国内四种方式货运总量"),sum(v("国内"+k+"货运量") for k in ["铁路","道路","水运","航空"]),1 if y=="2025" else 0)
        near(v("物流总成本"),v("货物运输总成本")+v("库存持有与仓储成本")+v("物流管理成本"),.1)
        near(v("全国航空旅客量"),v("国内航空旅客量")+v("国际航空旅客量"),0)
        near(v("全国用电量"),v("不含免费电的用电量")+v("免费供电量"),.002)
        near(v("不含免费电的用电量"),sum(v(k+"用电量") for k in ["住宅","商业","工业","政府与非营利","农业","其他"]),.003)
        near(v("名义国内生产总值"),v("私人最终消费支出")+v("政府最终消费支出")+v("固定资本形成总额")+v("存货变化")+v("货物与服务出口额")-v("货物与服务进口额")+v("支出法统计差额"),1)
        near(v("名义国民总收入"),v("名义国内生产总值")+v("境外要素收入净额"),1)
        near(v("政府费用总额"),sum(v("政府"+k+"费用") for k in ["一般公共服务","国防","公共秩序与安全","经济事务","环境保护","住房与社区","卫生","文娱文化与宗教","教育","社会保护"]),2)
        near(v("手机银行交易笔数")-v("手机银行转账及支付笔数")-v("手机银行取现笔数"),[1,0,-3,1,-1][int(y)-2021],0)
        near(v("手机银行交易金额")-v("手机银行转账及支付金额")-v("手机银行取现金额"),[1,-1,-1,-2,1][int(y)-2021],0)
    ok(rows["第三季度实际GDP同比增速"]["values"]["2026"]==2.9,"Q3 release")
    ok(rows["全国用电量"]["values"]["2025"]==208428.348,"EPPO release")
    print(doc["id"],"OK",len(sources),"sources",len(rows),"series",len(complete),"full windows",
          sum(len(s["values"]) for s in rows.values()),"values",len(doc["cases"]),"cases")


if __name__=="__main__":
    raw=(ROOT/"profile.json").read_bytes()
    ok(runpy.run_path(str(ROOT/"build.py"))["render"]()==raw,"Snapshot mismatch")
    check(json.loads(raw))

