"""Extract aggregate Poland observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="POL","PL"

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



from io import BytesIO


def national(folder):
    with ZipFile(folder/"gus25") as archive:
        tables=read_xlsx(BytesIO(archive.read("Podstawowe informacje o transporcie.xlsx")))
    for i in "123":
        check([tables[i][c+"2"] for c in "JKLMN"]==[2021,2022,2023,2024,2025],"header "+i)
    rail="持照铁路运输企业合计。货运量及周转量均选用不含调车的上行数据。"
    road="道路运输总量按营业性与自营运输拆分。全国年报与欧盟登记货车调查覆盖范围不同。"
    bus="统计从业超过9人的企业，不含城市公交企业。"
    net="年报列出的全国长度。铁路按营业线路统计，与按单轨累计的轨道长区分。"
    ship="统计局按运输企业汇总，与按境内运输区段或港口装卸统计的序列分列。"
    ports="全国商业海港统计，货物按装卸计。"
    intl="国际旅客流量，按入境与出境分别列示。"
    air="航空运输企业承运旅客，不等同于所有机场客流。"
    safety="全国道路事故表，按有人员伤亡事故口径，与ITF年度数核对。"
    for tab,i,domain,name,unit,note in [
        (1,3,3,"营业铁路线路长度","公里",net),
        (1,5,3,"电气化铁路营业长度","公里",net),
        (1,6,4,"硬质路面公共道路长度","公里",net),
        (1,7,4,"高速公路长度","公里",net),
        (1,8,4,"快速公路长度","公里",net),
        (1,9,4,"改良路面道路长度","公里",net),
        (1,11,5,"法定可通航内河航道长度","公里",net),
        (2,6,3,"铁路货运量","千吨",rail),
        (2,17,3,"铁路货运周转量",TK,rail),
        (2,32,3,"铁路客运量","千人次",rail),
        (2,37,3,"铁路客运周转量",PK,rail),
        (2,8,4,"公路货运量","千吨",road),
        (2,9,4,"营业性公路货运量","千吨",road),
        (2,10,4,"自营公路货运量","千吨",road),
        (2,19,4,"公路货运周转量",TK,road),
        (2,20,4,"营业性公路货运周转量",TK,road),
        (2,21,4,"自营公路货运周转量",TK,road),
        (2,33,4,"公路企业客运量","千人次",bus),
        (2,38,4,"公路企业客运周转量",PK,bus),
        (2,12,5,"内河企业货运量","千吨",ship),
        (2,23,5,"内河企业货运周转量",TK,ship),
        (2,13,5,"海运企业货运量","千吨",ship),
        (2,24,5,"海运企业货运周转量",TK,ship),
        (2,25,5,"商业海港吞吐量","千吨",ports),
        (2,28,5,"进入商业海港的船舶","艘次",ports),
        (2,34,6,"航空企业客运量","千人次",air),
        (2,39,6,"航空企业客运周转量",PK,air),
        (3,5,6,"机场入境旅客量","人次",intl),
        (3,6,6,"机场出境旅客量","人次",intl),
        (3,8,5,"商业海港入境旅客量","人次",intl),
        (3,9,5,"商业海港出境旅客量","人次",intl),
        (3,11,4,"伤亡交通事故","起",safety),
        (3,12,4,"交通事故死亡人数","人",safety),
        (3,13,4,"交通事故受伤人数","人",safety)]:
        v={y:tables[str(tab)][c+str(i)] for c,y in zip("JKLMN",YEARS)}
        yield row(domain,"波兰统计局"+name,unit,"gus25",f"Podstawowe informacje o transporcie.xlsx · {tab}!J{i}:N{i}",
                  v,note,"年度存量" if tab==1 else "自然年")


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

