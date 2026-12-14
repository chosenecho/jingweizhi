"""Extract aggregate Czechia observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="CZE","CZ"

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



import re
from html import unescape
def table(path):
    raw=path.read_text(encoding="utf8")
    def clean(s):
        return " ".join(unescape(re.sub(r"<[^>]*>","",s)).split())
    return [[clean(z) for z in re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>",tr,re.S|re.I)] for tr in re.findall(r"<tr\b[^>]*>(.*?)</tr>",raw,re.S|re.I)]

def national(folder):
    km="公里"
    pax="千人次"
    amt="百万捷克克朗"
    for key,d,base,note,series in [
        ("lines",3,km,"按营业线路里程计，多线区间只计一次。",[
            (1,"铁路营业线路长度"),(3,"铁路单线里程"),(4,"铁路双线及以上里程"),(12,"铁路非电气化营业里程"),(23,"铁路电气化营业里程")]),
        ("roads",4,km,"交通部分类，地方道路单列，不在高速及一至三级公路合计内。",[
            (1,"公路及高速公路合计里程"),(3,"在用高速公路里程"),(4,"一至三级公路合计里程"),(5,"一级公路里程"),(6,"二级公路里程"),(7,"三级公路里程"),(8,"地方道路里程")]),
        ("river",5,km,"按年鉴定义，含以休闲、体育航行为主的水库和湖泊水道。",[(5,"内河可通航里程")]),
        ("rr",3,pax,"交通部全国铁路客运调查，国内与国际分列。",[
            (1,"铁路旅客总量"),(3,"铁路国内旅客量"),(5,"铁路国际旅客量"),(10,"铁路客运总周转量",PK),(12,"铁路国内客运总周转量",PK),(14,"铁路国际客运总周转量",PK)]),
        ("freight",3,"千吨","年鉴排除私人所有的空车。国际运输含过境，与欧盟详细表的国际和过境分列口径有别。",[
            (1,"铁路货物总量"),(3,"铁路国内货物量"),(4,"铁路国际含过境货物量"),(7,"铁路过境货物量"),(16,"铁路货运总周转量",TK)]),
        ("bus",4,pax,"年鉴长途与区域巴士表，按定班与非定班服务分列，城市公共交通另计。",[
            (1,"巴士客运总量"),(3,"非定班巴士客运量"),(4,"定班巴士客运量"),(12,"巴士客运总周转量",PK)]),
        ("urban",4,"百万人次","全国城市公共交通客运人次汇总，换乘可形成多次记录。",[
            (1,"城市公共交通客运量"),(2,"城市无轨电车客运量"),(3,"城市有轨电车客运量"),(4,"地铁客运量"),(5,"城市公共汽车客运量")]),
        ("air",6,"人次","全国机场总计包括直接过境人次，国际和国内分项均剔除直接过境者。",[
            (1,"机场旅客总量含直接过境"),(2,"机场登机旅客量"),(3,"机场到达旅客量"),(4,"机场直接过境旅客量"),(6,"机场国际旅客量"),(10,"机场国内旅客量")]),
        ("iw",5,"千吨","仅捷克登记船舶，包括境外承运。欧盟按境内水道统计的指标另列。",[
            (1,"本国登记船舶内河货运总量"),(3,"本国登记船舶国内内河货运量"),(4,"本国登记船舶国际内河货运量"),(14,"本国登记船舶内河货运周转量",TK)]),
        ("cas",4,"人","捷克警方资料，死亡按事故发生后 30 天内统计。",[(1,"交通年鉴道路事故死亡人数"),(10,"交通年鉴道路事故受伤人数")]),
        ("sub",11,amt,"定班客运补贴，巴士部分不含城市公共交通。",[(4,"定班巴士补贴"),(8,"铁路客运补贴"),(9,"定班公共客运补贴")]),
    ]:
        yield from selected(folder,key,d,base,note,series)
    for key,name in [("invc","投资"),("mnt","维护支出")]:
        for ix,mode,d in [(2,"铁路",3),(3,"道路",4),(4,"内河",5),(5,"航空",6),(6,"管道",11),(7,"交通",11)]:
            yield from selected(folder,key,d,amt,"当年价，交通合计含管道。道路覆盖高速及一至三级公路。",
                                [(ix,mode+"基础设施"+name)])


def selected(folder,key,d,unit,note,series):
    rows=table(folder/key)
    check(rows[0][-5:]==list(YEARS[:5]),key)
    for i,name,*u in series:
        r=rows[i]
        check(len(r)==7,(key,i,r))
        vals={y:float(v.replace(" ","").replace(",",".")) for y,v in zip(YEARS,r[2:])}
        yield row(d,name,u[0] if u else unit,key,f"Transport Yearbook 2025 · tr[{i+1}] · {r[0]}",vals,note,
                  "年鉴统计年度" if unit=="公里" else "自然年")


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

