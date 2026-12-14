"""Extract aggregate Sweden observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="SWE","SE"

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



def national(folder):
    names=[f"Tabell 1.1 ({i})" for i in (1,3,4)]
    rail=read_xlsx(folder/"railstat",names)
    def column(g,start,src,tab,cat,key,label,unit,note,year,field,places=3,changed=False):
        values={}
        for i in range(start,5):
            m=str(year+i)
            check(str(g[field+m])==YEARS[i],(src,tab,m))
            values[YEARS[i]]=round(g[key+m],places)
        ref={"2025":{"kind":"统计方法断点"}} if changed else None
        return row(cat,label,unit,src,f"{tab} · {key}{year+start}:{key}{year+4}",values,note,refs=ref)
    net="采用铁路营业线路长度口径。与有轨电车、地铁分列。"
    passengers="仅铁路客运，地区出行和长途出行按旅程分类。"
    cargo="铁路年报表1.1脚注21指出2025年改变统计方法，不能与此前各年直接比较。"
    for p,key,title,unit,note in [
        (1,"T","营业线路总长度","公里",net),(1,"W","电气化营业线路长度","公里",net),
        (1,"Z","复线及多线营业长度","公里",net),
        (3,"T","客货列车行驶总里程","百万列车公里","按旅客和货物列车合计。"),
        (3,"Z","客运席位周转能力","百万席位公里",passengers),(3,"AC","席位公里利用率","%",passengers),
        (4,"H","地区客运周转量",PK,passengers),(4,"K","长途客运周转量",PK,passengers),
        (4,"N","客运周转量",PK,passengers),
        (4,"T","联合运输货运周转量",TK,cargo),(4,"W","整车货运周转量",TK,cargo),
        (4,"Z","货运周转量",TK,cargo)]:
        tab=f"Tabell 1.1 ({p})"
        yield column(rail[tab],0,"railstat",tab,3,key,"瑞典铁路"+title,unit,note,58,"C",3,note==cargo)
    qs=read_xlsx(folder/"railqstat",["Tabell 1","Tabell 2"])
    for p,n,title,unit in [(1,10,"客运量","百万人次"),(1,22,"客运周转量",PK),
                           (2,10,"货运量","千吨"),(2,21,"货运周转量",TK)]:
        tab=f"Tabell {p}"
        cols=("AO","AQ","AS","AU","AW","AY")
        cells=qs[tab]
        v={str(cells[c+"6"]):round(cells[c+str(n)],3) for c in cols}
        check(list(v)==list(YEARS),tab)
        note="瑞典铁路季度快报，不按全年折算。"
        if p==2:
            note+="年度表提示2025年货运统计方法变化，跨年解释宜谨慎。"
        yield row(3,"瑞典铁路第二季度"+title,unit,"railqstat",f"{tab} · AO/AQ/AS/AU/AW/AY · row {n}",v,note,"4至6月","季度暂定值")
    roads=read_xlsx(folder/"roadstat",["PB Tab 1","LB Tab 1","LB Tab 2","BU Tab 1","MC Tab 1"])
    for tab,title in [("PB Tab 1","小客车"),("LB Tab 1","轻型货车"),("LB Tab 2","重型货车"),("BU Tab 1","客车"),("MC Tab 1","摩托车")]:
        for method,first,fld,col1,col2 in [("旧法",0,"A","B","D"),("新法",2,"F","G","I")]:
            for key,part in [(col1,"总行驶里程"),(col2,"年均行驶里程")]:
                yield column(roads[tab],first,"roadstat",tab,4,key,"瑞典登记"+title+part+"（"+method+"）",
                             "瑞典里（10公里）","基于车检里程表读数和车辆登记记录的估计，境内外未分。新法自2023年有数，两法不拼接。",29,fld,2)
    g=read_xlsx(folder/"accstat",["6.1"])["6.1"]
    for key,name in [("B","致死事故"),("C","非致死重伤事故"),("D","仅轻伤事故"),("E","伤亡事故"),
                     ("G","死亡人数"),("H","重伤人数"),("I","轻伤人数"),("J","伤亡人数")]:
        yield column(g,0,"accstat","6.1",4,key,"瑞典道路"+name,"起" if key in "BCDE" else "人",
                     "官方交通事故统计。事故按最高伤害程度分类，伤亡人数按每人伤害程度分类。",74,"A",0)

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

