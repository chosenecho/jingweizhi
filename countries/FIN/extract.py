"""Extract aggregate Finland observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="FIN","FI"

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



from itertools import product


def request_body(code,variables):
    query=[]
    for i in variables:
        field=i["code"]
        values=i["values"]
        if field=="timeperiod_y":
            values=[y for y in values if y in YEARS[:5]]
        elif field=="timeperiod_q":
            values=[y for y in values if y[:4] in YEARS and y.endswith("Q3" if code=="157u" else "Q2")]
        elif field=="contentscode" and code=="12md":
            values=["ratapituus","raidepituus"]
        elif field=="contentscode" and code=="157u":
            values=["tona","tonr","tons","toka","tkmr","tkms"]
        query.append(dict(code=field,selection=dict(filter="item",values=values)))
    return {"query":query,"response":{"format":"json-stat2"}}


def national(folder):
    def table(code):
        d=json.loads((folder/("fi"+code)).read_text(encoding="utf-8-sig"))
        check(d["source"].startswith("Statistics Finland") and d["class"]=="dataset",code)
        axes=[]
        for name in d["id"]:
            mapping=d["dimension"][name]["category"]["index"]
            axes.append(sorted(mapping,key=mapping.get) if isinstance(mapping,dict) else mapping)
        check(d["size"]==list(map(len,axes)),(code,"dimensions"))
        t={}
        for path,x in zip(product(*axes),d["value"],strict=True):
            if x is None:
                continue
            c=tuple(a for a,n in zip(path,d["id"]) if not n.startswith("timeperiod"))
            y=next(a for a,n in zip(path,d["id"]) if n.startswith("timeperiod"))
            t.setdefault(c,{})[y[:4]]=x
        return t
    def line(d,title,unit,k,selector,detail,period="自然年",kind="公布值"):
        return row(d,title,unit,"fi"+k,k+" · "+" · ".join(selector),tables[k][selector],detail,period,kind)
    tables={s["id"][2:]:table(s["id"][2:]) for s in SOURCES if s["id"].startswith("fi") and s["extract"]}
    for key,label in [("ratapituus","线路长"),("raidepituus","轨道长")]:
        yield line(3,"芬兰铁路"+label,"公里","12md",(key,),"线路长和按轨道累计的长度分列。")
    for k,vals,measures in [
        ("12m5",[("SSS","全部"),("112","长途"),("111","通勤")],
         [("hliiklkm","客运量","千人次"),("hliikkm","客运周转量",PK),("matkpit","平均出行距离","公里")]),
        ("12m6",[("SSS","全部"),("100","国内"),("102","国际")],
         [("tliikpaino","货运量","千吨"),("tliiktonni","货运周转量",TK),("matkpit","货物平均运距","公里")])]:
        for flag,mode in vals:
            for key,label,unit in measures:
                if (flag,key) not in tables[k]:
                    continue
                yield line(3,"芬兰铁路"+mode+label,unit,k,(flag,key),
                           "铁路年报按运输类别拆分。客运量按指标标签的千人次列示，平均距离为统计局另报数。")
    for k,key,label,unit in [("12ra","hliiklkm","客运量","千人次"),("12ra","hliikkm","客运周转量",PK),
                            ("12rb","tliikpaino","货运量","千吨"),("12rb","tliiktonni","货运周转量",TK)]:
        for half in (False,True):
            col=(("tk"+key[1:]+"_vuosikum") if k=="12rb" else key+"_vuosikum") if half else key
            note="取第二季度表中的"+("年初累计数。" if half else "本季数。")
            if k=="12ra":
                note+="按2026年11月5日更正版，2023年第四季度至2026年第二季度的客运量和周转量经更正。"
            yield line(3,"芬兰铁路"+("上半年" if half else "第二季度")+label,unit,k,(col,),note,
                       "1至6月" if half else "4至6月","更正版" if k=="12ra" else "季度公布值")
    for vehicle,kind in [("00","各类汽车"),("01","小客车"),("02","厢式车"),("03","3.5吨以上货车"),("04","巴士")]:
        for road,route in [("YH","全部道路"),("9","公路"),("10","街道及私人道路")]:
            yield line(4,kind+"在"+route+"的行驶量","百万车公里","12jx",(vehicle,road,"lsuorite"),
                       "按车辆类别、道路类型分列。公路指表中Highway，与高速公路有别。")
    for key,name in [("YH","合计"),("01","小客车"),("04","巴士")]:
        yield line(4,"道路客运周转量（"+name+"）","十亿人公里","12jy",(key,"hlsuorite"),"含小客车和巴士。人员出行里程与车辆行驶里程量纲不同。")
    for code,prefix,period in [("12iq","全年","自然年"),("157u","第三季度","7至9月")]:
        for word,nm,a,b in [("全部水运","含漂木","toyh","kmyh"),("船舶合计","不含漂木","tona","toka"),
                            ("沿海船舶","不含漂木","tonr","tkmr"),("内河船舶","不含漂木","tons","tkms"),
                            ("漂木","以木材漂运统计","uitt","uikm")]:
            for indicator,label,unit in [(a,"运量","吨"),(b,"周转量","吨公里")]:
                if (indicator,) in tables[code]:
                    yield line(5,"国内"+prefix+word+label,unit,code,(indicator,),
                               "仅芬兰国内运输，"+nm+"。沿海与内河按航行水域分类。",period)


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
            if s["id"].startswith("fi"):
                payload=request_body(s["id"][2:],r.json()["variables"])
                r=requests.post(s["url"],json=payload,timeout=80)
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

