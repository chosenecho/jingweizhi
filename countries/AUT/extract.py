"""Extract aggregate Austria observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="AUT","AT"

from xml.etree import ElementTree as ET
from zipfile import ZipFile


def worksheets(file,names=None):
    table="{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
    doc="{urn:oasis:names:tc:opendocument:xmlns:office:1.0}"
    result={}
    with ZipFile(file) as z:
        root=ET.fromstring(z.read("content.xml"))
        for sheet in root.findall(".//"+table+"table"):
            name=sheet.get(table+"name")
            if names is not None and name not in names:
                continue
            rownum=0
            cells={}
            for current in sheet.iter(table+"table-row"):
                mult=int(current.get(table+"number-rows-repeated",1))
                col=0
                for c in current:
                    if c.tag not in (table+"table-cell",table+"covered-table-cell"):
                        continue
                    span=int(c.get(table+"number-columns-repeated",1))
                    v=c.get(doc+"value")
                    if v is None:
                        v=" ".join("".join(p.itertext()) for p in c.findall("{*}p")).strip()
                    else:
                        v=float(v)
                        if v.is_integer():
                            v=int(v)
                    if v!="":
                        check(mult*span<=4000,"unexpected repeated cell")
                        for j in range(rownum+1,rownum+mult+1):
                            for i in range(col+1,col+span+1):
                                cells[j,i]=v
                    col+=span
                rownum+=mult
            result[name]=cells
    return result


def national(folder):
    rail=worksheets(folder/"rail0",["Güterverkehr_n_Verkehrsbereich_"])["Güterverkehr_n_Verkehrsbereich_"]
    for i,title in enumerate(("国内","跨境运入","跨境运出","过境","全部"),2):
        for start,suffix,unit in [(5,"货运量","吨"),(6,"货运周转量","千吨公里")]:
            vals={}
            for j,y in enumerate(YEARS[:5]):
                n=start+3*(4-j)
                check(y in rail[4+3*(4-j),1],y)
                vals[y]=rail[n,i]
            loc=f"Güterverkehr_n_Verkehrsbereich_ · {chr(64+i)} · rows {start}, {start+3}, {start+6}, {start+9}, {start+12}"
            ref={y:dict(kind="含统计局补估" if y=="2023" else "修订") for y in YEARS[:4]}
            yield row(3,"奥地利铁路"+title+suffix,unit,"rail0",loc,vals,
                      "按奥地利境内铁路统计。跨境收发与过境分别列出，周转量只取境内运输距离。",refs=ref)
    d=worksheets(folder/"road0",["T1","T10","T11"])
    for t,suffix,unit in [(0,"伤亡事故","起"),(1,"受伤人数","人"),(2,"死亡人数","人")]:
        first=10+t*11
        for j,kind in enumerate(("全部道路","高速公路","快速公路","B类州道","一般州道","其他道路"),2):
            vals={str(d["T10"][i,1]):d["T10"][i,j] for i in range(first,first+5)}
            check(list(vals)==list(YEARS[:5]),kind)
            col=chr(64+j)
            yield row(4,"奥地利"+kind+suffix,unit,"road0",f"T10 · {col}{first}:{col}{first+4}",vals,
                      "按道路类别统计有人身伤害的事故及其受伤和死亡人数。")
        for i,kind in [(5+12*t,"建成区"),(9+12*t,"建成区外")]:
            vals={str(d["T11"][2,j]):d["T11"][i,j] for j in range(7,12)}
            check(list(vals)==list(YEARS[:5]),kind)
            yield row(4,"奥地利"+kind+suffix,unit,"road0",f"T11 · G{i}:K{i}",vals,
                      "按官方Ortsgebiet和Freiland划分，地点分类与道路类型可交叉。")
    for j,name,unit in [(3,"仅财损道路事故","起"),(4,"道路伤亡人数合计","人"),(8,"年末机动车保有量","辆")]:
        vals={str(d["T1"][i,1]):d["T1"][i,j] for i in range(64,69)}
        col=chr(64+j)
        yield row(4,name,unit,"road0",f"T1 · {col}64:{col}68",vals,
                  "统计局年度道路事故背景表。仅财损事故与伤亡事故分开列示。","年末" if j==8 else "自然年")
    inland=worksheets(folder/"ships0",["Tabelle1"])["Tabelle1"]
    check("2025" in inland[1,1],"Danube year")
    for j,title,unit in [(2,"运输次数","次"),(3,"货运量","吨"),(4,"全程货运周转量","千吨公里"),
                         (5,"境内货运周转量","千吨公里"),(6,"境外货运周转量","千吨公里")]:
        yield row(5,"多瑙河统计"+title,unit,"ships0",f"Tabelle1 · {chr(64+j)}11",{"2025":round(inland[11,j])},
                  "含国际及过境运输，按表中总计行取整至原单位，过境数据必要时由统计局推算。")
        yield row(5,"多瑙河统计"+title+"同比变化","%","ships0",f"Tabelle1 · {chr(64+j)}12",{"2025":inland[12,j]},
                  "主管机构公布的2025年相对2024年变化，取至一位小数。")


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

