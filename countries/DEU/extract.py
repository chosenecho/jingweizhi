"""Convert selected official public releases to a numeric review file."""
import argparse
import csv
import hashlib
import json

from euro import CAL,CACHE,ROOT,YEARS,SOURCES,KG,TK,oecd,euro,check,row

GEO,ISO="DE","DEU"


def national(folder):
    from bs4 import BeautifulSoup
    for key,title,unit in [("dwd1","全国平均气温","℃"),("dwd2","全国平均降水量","毫米"),("dwd3","全国平均日照时数","小时")]:
        with (folder/key).open(encoding="latin-1",newline="") as f:
            data=csv.reader(f,delimiter=";")
            stamp=next(data)[0]
            i=next(data).index("Deutschland")
            vals={r[0]:float(r[i]) for r in data if r and r[0] in YEARS[:5] and r[1]=="year"}
        check(len(vals)==5 and "20261202" in stamp,key)
        yield row(1,title,unit,key,"Deutschland · year",vals,"德国气象局年度区域均值序列，提取德国全国列。")
    def table(key):
        tree=BeautifulSoup((folder/key).read_bytes(),"html.parser")
        return [[" ".join(" ".join(cell.stripped_strings).split()) for cell in r.select("th,td")] for r in tree.select("table tr")]
    goods=table("destgo")
    for i,d,label,code in [(3,4,"货车","Straßenverkehr"),(2,3,"铁路（全行业调查）","Eisenbahnverkehr"),
                              (7,6,"航空","Luftverkehr")]:
        for start,unit,field,word in [(4,KG,"货运量","Beförderungsmenge"),(27,TK,"货运周转量","Beförderungsleistung")]:
            check(word in goods[start-1][0],word)
            vals={r[0]:int(r[i].replace(" ","")) for r in goods[start:start+5] if r[i] not in ("...","X")}
            refs=None
            if d==3:
                note="德国联邦统计局年度全行业调查，发布时2025年尚空缺。与欧盟详细报表区分。"
            elif d==4:
                note="德国和外国货车，德国航空航天中心（DLR）与Intraplan测算。最近两年暂定。"
                refs={y:dict(kind="暂定值") for y in ("2024","2025")}
            else:
                note="联邦统计局跨运输方式表的航空栏，吨公里采用2010年起的距离算法。"
            yield row(d,"德国交通总表"+label+field,unit,"destgo",word+" · "+code,vals,note,refs=refs)
    sea=table("destsea")
    for i,title,field in [(1,"海运货物总量","Insgesamt"),(2,"国内海运货物量","Innerdeutscher Verkehr"),
                          (3,"跨境海运货物总量","Grenzüberschreitender Verkehr"),(4,"海运向境外发货量","Versand"),(5,"海运从境外收货量","Empfang")]:
        vals={r[0]:int(r[i].replace(" ","")) for r in sea if r[0] in YEARS}
        yield row(5,title,KG,"destsea",field,vals,"德国海运货量按运输关系计，包含内河港的海运业务。与港口装卸总吞吐量口径不同。")
    pax=table("destpa")
    for i,d,name in [(2,4,"定线巴士和有轨电车旅客量"),(3,4,"非定线巴士旅客量"),(4,3,"德国统计局铁路旅客量"),(6,4,"私人机动出行量")]:
        vals={y:int(t.replace(" ","")) for y,t in zip(pax[0][2:],pax[i][2:]) if y in YEARS}
        note="私人机动出行含小汽车和机动两轮车，DIW与DLR修订版。" if i==6 else "德国统计局按运输方式统计的年度客运量，公开表截至2024年。"
        yield row(d,name,"百万人次","destpa",pax[i][0],vals,note)

def extract(folder):
    hashes={s["id"]:hashlib.sha256((folder/s["id"]).read_bytes()).hexdigest() for s in SOURCES if s["extract"]}
    return dict(hashes=hashes,series=[*euro(folder,GEO),*oecd(folder,ISO),*national(folder)])


def fetch(folder):
    import requests
    folder.mkdir(parents=True,exist_ok=True)
    for s in SOURCES:
        f=folder/s["id"]
        if s["extract"] and not f.exists():
            r=requests.get(s["url"],timeout=80)
            r.raise_for_status()
            f.write_bytes(r.content)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--fetch",action="store_true",
                    help="retrieve outstanding input files to cache/candidate without overwriting the release")
    args=ap.parse_args()
    directory=CACHE
    if args.fetch:
        directory=CACHE/"candidate"
        fetch(directory)
    obj=extract(directory)
    out=directory/"facts.json"
    out.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(ISO,len(obj["hashes"]),"files",len(obj["series"]),"series",out)
    if (ROOT/"facts.json").exists():
        prior=json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))
        for k in obj:
            print(k,"unchanged" if prior[k]==obj[k] else "review differences before release")

