"""Extract aggregate Belgium observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="BEL","BE"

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
    def data(k):
        return json.loads((folder/k).read_text(encoding="utf-8-sig"))

    for key,category,measure,tag,unit,factor in [
        ("trainkm","Effective","trein_km","实际运行里程","千列车公里",1e3),
        ("trainkm","Non-effective","trein_km","计划未运行里程","千列车公里",1e3),
        ("gross",None,"effectieve_ton_km","运行毛重周转量","百万毛吨公里",1e6)]:
        items=data(key)
        for typ,name in [("Freight","货运列车"),("Passengers","客运列车")]:
            for end,part in [(4,""),(3,"前三季度")]:
                vals={}
                for y in YEARS[:5] if end==4 else YEARS:
                    quarters=[f"{y} - Q{q}" for q in range(1,end+1)]
                    rows=[r for r in items if r["trimester"] in quarters and r["treintype_en"]==typ and r.get("effective_")==category]
                    check(sorted(r["trimester"] for r in rows)==quarters,(key,typ,y,part))
                    vals[y]=round(sum(r[measure] for r in rows)/factor,4)
                yield row(3,part+name+tag,unit,key,
                          f"{typ} · {category or 'Gross'} · Σ {measure} Q1–Q{end} ÷ {factor:g}",vals,
                          "按 Infrabel 网络运行统计。毛重含车辆自重及装载重量，不能与净货物吨公里或旅客人公里混用。" if key=="gross" else
                          "按 Infrabel 网络的列车种类分别汇总实际使用和未使用的计划列车公里，未用计划里程不能直接解释为取消班次数。",
                          "自然年" if end==4 else "1 至 9 月",kind="计算值")
    items=data("punct")
    for m,prefix in [(12,""),(11,"前十一个月")]:
        rows={y:next(r for r in items if r["maand"]==f"{y}-{m}") for y in (YEARS[:5] if m==12 else YEARS)}
        for y,r in rows.items():
            check(abs(r["regelmaat_ytd"]-100*r["reg_ytd"]/r["tel_ytd"])<1e-6,(y,m))
        for field,name,unit in [("tel_ytd","观测记录","次"),("reg_ytd","准点记录","次"),("regelmaat_ytd","准点率","%")]:
            yield row(3,prefix+"全国列车"+name,unit,"punct",f"{m} 月 · {field}",
                      {y:round(r[field],4) for y,r in rows.items()},
                      "累计到站观察记录，按晚点不足 6 分钟判定，取未扣除特定延误原因的比率。观察次数不能当作独立车次数。",
                      "自然年" if m==12 else "1 至 11 月")
    items=data("net")
    for typ,name in [("Single track","单线"),("Double tracks","双线")]:
        values={r["jaar"]:r["kilometer"] for r in items if r["jaar"] in YEARS[:5] and r["line_type"]==typ}
        check(len(values)==5,typ)
        yield row(3,"铁路"+name+"线路长度","公里","net",typ+" · kilometer",values,
                  "Infrabel 线路长度。双线按线路里程只计一次，ITF 轨道总长另计。")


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

