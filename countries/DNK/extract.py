"""Extract aggregate Denmark observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="DNK","DK"

from zipfile import ZipFile
from xml.etree import ElementTree as ET

def letters(i):
    out=""
    while i:
        i,j=divmod(i-1,26)
        out=chr(65+j)+out
    return out

def read_xlsx(path,selected=None):
    """Return sheet / cell-address matrices of the stored values, without executing formulas."""
    out={}
    with ZipFile(path) as z:
        files=set(z.namelist())
        def xml(part):
            return ET.fromstring(z.read(part))
        def text(node):
            return "".join(t.text or "" for t in node.iterfind(".//{*}t"))
        strings=[text(row) for row in xml("xl/sharedStrings.xml")] if "xl/sharedStrings.xml" in files else []
        links={r.get("Id"):r.get("Target") for r in xml("xl/_rels/workbook.xml.rels")}
        for sheet in xml("xl/workbook.xml").find("{*}sheets"):
            name=sheet.get("name")
            if selected is not None and name not in selected:
                continue
            rid=next(v for k,v in sheet.attrib.items() if k.endswith("}id"))
            target=links[rid]
            cells=out[name]={}
            data=xml(target[1:] if target.startswith("/") else "xl/"+target)
            for cell in data.findall("{*}sheetData/{*}row/{*}c"):
                t,ref=cell.get("t"),cell.get("r")
                val=cell.findtext("{*}v")
                if t=="inlineStr":
                    val=text(cell)
                elif val:
                    if t=="s":
                        val=strings[int(val)]
                    elif t in ("n",None):
                        val=float(val)
                        val=int(val) if val.is_integer() else val
                if val is not None and val!="":
                    cells[ref]=val
    return out



import csv


def national(folder):
    def add(code,d,label,unit,keys,note,period="自然年"):
        vals={}
        byyear={}
        with (folder/code).open(encoding="utf-8-sig",newline="") as source:
            records=csv.reader(source,delimiter=";")
            header=next(records)
            check(header[-2:]==["TID","INDHOLD"],code)
            for rec in records:
                if not rec or tuple(rec[:-2])!=keys:
                    continue
                tm=rec[-2]
                group=byyear.setdefault(tm[:4],{})
                check(tm not in group and rec[-1].isdigit(),(code,tm))
                group[tm]=int(rec[-1])
        for y,mp in byyear.items():
            if code=="SKIB33":
                check(set(mp)=={y+"M07",y+"M08",y+"M09"},y)
            elif code in ("BANE9A","BANE25"):
                check(list(mp)==[y+"K3"],y)
            elif code=="FOLK1A":
                check(list(mp)==[y+"K4"],y)
            else:
                check(list(mp)==[y],y)
            vals[y]=sum(mp.values())
        tag="月度值加总" if code=="SKIB33" else "公布值"
        loc=code+" · "+" · ".join(k+"="+v for k,v in zip(header[:-2],keys,strict=True))
        return row(d,label,unit,code,loc,vals,note,period,tag)

    yield add("FOLK1A",2,"第四季度初人口","人",("000","TOT","IALT","TOT"),"全国、所有性别年龄与婚姻状况合计。","10月1日")
    for code,label in [("2010","轨道交通线路长度"),("2020","复线及多线线路长度"),("2030","电气化线路长度")]:
        yield add("BANE41",3,label,"公里",("10010",code),"本国全部轨道交通网络，按线路长度计。","1月1日")
    for p,g,typ,per in [("BANE21","BANE1","全年","自然年"),("BANE25","BANE9A","第三季度","7至9月")]:
        for group,title in [("10010","全部轨道交通"),("10040","市郊列车"),("10130","地铁"),("10140","轻轨")]:
            for key,suffix,unit in [("0150","客运量","千人次"),("0160","客运周转量",PK)]:
                yield add(p,3,"丹麦"+typ+title+suffix,unit,(key,group),"国内统计表按网络划分，含地铁和轻轨。所列分项并不穷尽总量。",per)
        for group,title in [("1000","全部"),("1500","国内"),("1600","国际"),("8000","过境")]:
            for key,suffix,unit in [("0075","货运量","千吨"),("0076","货运周转量",TK)]:
                selector=(key,group)+(("10010",) if g=="BANE1" else ())
                yield add(g,3,"丹麦铁路"+typ+title+suffix,unit,selector,"本国表将过境运输单列于国际运输之外。",per)
    for key,label in [("0000","全部道路"),("0010","高速公路"),("0015","双车行道公路"),("0020","其他道路（按类别）"),
                      ("0025","国家道路"),("0065","市镇道路"),("0070","其他道路（按管理主体）")]:
        yield add("VEJ11",4,"年初"+label+"长度","公里",("000",key),"按道路类型、管理主体分组，两种划分不能重复加总。","1月1日")
    for key,label in [("0000","各类车辆"),("0005","自行车与限速30公里的轻便摩托车"),("0010","机动车"),
                      ("0015","私人汽车"),("0020","出租车"),("0025","摩托车"),("0035","厢式车")]:
        yield add("VEJ23",4,"本国"+label+"境内行驶量","百万车公里",(key,),"丹麦车辆在丹麦道路上的行驶距离。")
    for k,title,period in [("SKIB31","全年","自然年"),("SKIB33","第三季度","7至9月")]:
        for code,label,unit in [("8005","客运量","千人次"),("8010","客运周转量","千人公里"),
                                ("8015","道路车辆运量","辆次"),("8020","私人汽车运量","辆次"),("8025","巴士运量","辆次"),
                                ("8060","自行车运量","辆次"),("8065","货物运量","千吨"),("8085","货运周转量","千吨公里")]:
            yield add(k,5,"国内渡轮"+title+label,unit,("10002",code),"国内渡轮全部航线。季度按7至9月分别公布的数量求和，有舍入差。",period)
    for code,subject in [("ETOT","全国"),("EHUSHOLD","居民家庭"),("EV","全部行业"),("V01000","农业及园艺业")]:
        for group,label in [("VAFO","用水量"),("INDVA","自取水量"),("KOVA","购水量")]:
            if (code,group)==("EHUSHOLD","INDVA"):
                continue
            yield add("VANDRG2",9,"水账户"+subject+label,"千立方米",(code,group),"实物水账户，农业及园艺业为全部行业的子项。")
    with (folder/"UHELD10").open(encoding="utf-8-sig",newline="") as source:
        rows=list(csv.DictReader(source,delimiter=";"))
    for code,title in enumerate(("伤亡总人数","死亡人数","重伤人数","轻伤人数")):
        v={}
        for y in YEARS[:5]:
            part=[r for r in rows if r["TID"]==y and r["UHELD"]==str(code)]
            check(len(part)==11 and {r["UHELDSIT"] for r in part}=={f"{i}00" for i in range(10)}|{"999"},y)
            check(all((r["UHELDA"],r["TRANSMID"],r["MODPART"])==("0000","00","00") for r in part),title)
            v[y]=sum(int(r["INDHOLD"]) for r in part)
        yield row(4,"丹麦道路事故"+title,"人","UHELD10",f"UHELD={code} · UHELDSIT=000至900及999",
                  v,"按11类事故情形汇总，包括未说明类别。统计人员数，不代表事故起数。",kind="分类加总")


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

