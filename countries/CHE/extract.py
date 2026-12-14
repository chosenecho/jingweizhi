"""Extract aggregate Switzerland observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="CHE","CH"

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
    for key, tab, h, rows in [
        ("func","Ausgaben nach Aufgabengebieten",5,[
            (6,11,"支出合计"),(7,11,"经常性支出"),(8,11,"投资支出"),(20,15,"对外关系与国际合作支出"),
            (34,12,"教育科研支出"),(39,12,"研究支出"),(48,14,"卫生支出"),(55,14,"社会福利支出"),
            (67,11,"交通支出"),(70,4,"道路交通支出"),(71,3,"铁路和公共交通支出"),(72,6,"航空支出"),
            (73,1,"环境和空间规划支出"),(80,9,"农业与食品支出"),(92,7,"能源支出")]),
        ("balance","Bilanz",4,[(5,11,"总资产"),(7,11,"金融资产"),(33,11,"行政资产"),(71,11,"负债"),(120,11,"权益")])
    ]:
        g=read_xlsx(folder/key,[tab])[tab]
        cols="PQRST"
        check([str(int(float(g[c+str(h)]))) for c in cols]==list(YEARS[:5]),tab)
        for ix,domain,label in rows:
            values={y:round(float(g[c+str(ix)]),3) for y,c in zip(YEARS,cols)}
            yield row(domain,"联邦"+label,"百万瑞士法郎",key,
                      f"{tab} · P{ix}:T{ix} · {g['A'+str(ix)]}",values,
                      "联邦层级决算，未合并州和市镇。采用财政局历史表列示口径，科目可能包含转移支付，母项与子项勿重复相加。" if key=="func" else
                      "联邦资产负债表账面存量，负债包含各类到期义务。与一般政府合并债务口径有别。",
                      "自然年" if key=="func" else "年末")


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

