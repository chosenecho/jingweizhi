"""Extract aggregate French observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="FRA","FR"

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



def number(x):
    if isinstance(x,str):
        return float("".join(x.split()).replace(",","."))
    check(type(x) in (float,int),x)
    return x


def series_values(cells,num,start,scale=1,precision=3,header=3):
    values={}
    for i,y in enumerate(YEARS[:5]):
        col=letters(start+i)
        check(str(cells[col+str(header)]).startswith(y),(num,col,y))
        val=round(number(cells[col+str(num)])*scale,precision)
        values[y]=int(val) if val==int(val) else val
    return values


def population_climate(folder):
    t=read_xlsx(folder/"pop")["Données"]
    for field,label in [("B","Insee法国年初人口"),("C","法国本土年初人口")]:
        obs={str(t["A"+str(i)]):t[field+str(i)] for i in range(5,11)}
        check(set(obs)==set(YEARS),obs)
        yield row(2,label,"千人","pop",f"Données · {field}5:{field}10",obs,
                  "截至2025年底编制的法国国内发布版。法国合计含马约特等海外省区，不含法属圣马丁。国内表按千人取整。",
                  "1月1日",refs={y:dict(kind="暂定值") for y in YEARS[3:]})
    t=read_xlsx(folder/"cc",["p21 "])["p21 "]
    for col,label,u in [("B","法国本土年降水量距平","%"),("C","法国本土年平均气温距平","℃")]:
        obs={str(t["A"+str(i)]):round(t[col+str(i)],3) for i in range(65,70)}
        check(set(obs)==set(YEARS[:5]),obs)
        yield row(1,label,u,"cc",f"p21 · {col}65:{col}69",obs,"以1961至1990年为基准。降水为百分比差异，气温为绝对差值。")


def expenditure(folder):
    t=read_xlsx(folder/"cofog",["T_3301"])["T_3301"]
    for i,code,d,title in [
        (6,"_Z",11,"总支出"),(16,"GF02",13,"国防功能支出"),(29,"GF04",11,"经济事务支出"),
        (39,"GF05",1,"环境保护支出"),(46,"GF06",14,"住房与社区设施支出"),(53,"GF07",11,"医疗卫生支出"),
        (67,"GF09",11,"教育支出"),(76,"GF10",14,"社会保护支出"),(78,"GF1002",14,"老年保障支出"),
        (80,"GF1004",14,"家庭与儿童保障支出"),(81,"GF1005",14,"失业保障支出"),(82,"GF1006",14,"社会保护中的住房支出")]:
        check(t[f"A{i}"]=="OTE" and t[f"C{i}"]==code,title)
        vals=series_values(t,i,31,1000,0,header=4)
        yield row(d,"Insee一般政府"+title,EUR,"cofog",f"T_3301 · OTE · {code} · AE{i}:AI{i}",vals,
                  "2026年12月Insee一般政府职能表，2020年基准。原单位十亿欧元，乘1,000。住房设施与面向家庭的住房保障分列。")


def transport(folder):
    t=read_xlsx(folder/"sdA",["cadr4-a"])["cadr4-a"]
    for i,d,title in [(4,4,"公路网总长度"),(6,4,"特许经营高速公路长度"),(7,4,"非特许经营高速公路长度"),
                       (12,3,"铁路网总长度"),(13,3,"高速铁路线路长度"),(16,3,"城市轨道交通网络长度"),(19,5,"实际有运输活动的内河航道长度")]:
        vals=series_values(t,i,29,1000,1)
        refs=None
        note="SDES交通网络表的法国合计，原单位千公里。"
        if i==4:
            refs={"2022":dict(kind="回溯估计"),"2023":dict(kind="回溯估计"),"2024":dict(kind="口径变化")}
            note+="次级道路2024年更改统计方法，2022及2023年回溯估计。2021年不含马约特市镇道路。"
        if i==19:
            note+="只统计有运输活动的航道，范围小于ITF所列航道。"
        yield row(d,title,"公里","sdA",f"cadr4-a · AC{i}:AG{i}",vals,note,refs=refs)
    t=read_xlsx(folder/"sdE",["4.6-a"])["4.6-a"]
    for i,title,unit in [(4,"法国本土有人员伤亡的道路事故","起"),(7,"法国本土道路事故30天内死亡人数","人")]:
        yield row(4,title,unit,"sdE",f"4.6-a · AU{i}:AY{i}",series_values(t,i,47),
                  "ONISR道路事故统计，法国本土范围。海外省区和海外其他区域另计。")
    t=read_xlsx(folder/"sdF",["5.1-a1","5.3-b"])
    for i,d,title in [(4,3,"铁路货运周转量"),(10,4,"公路货运周转量"),(11,4,"本国登记车辆公路货运周转量"),
                      (19,4,"外国登记车辆公路货运周转量"),(22,5,"内河货运周转量"),(35,10,"不含输油管道的陆路货运周转量")]:
        yield row(d,"法国本土"+title,TK,"sdF",f"5.1-a1 · AS{i}:AW{i}",series_values(t["5.1-a1"],i,45,1000),
                  "SDES法国本土境内统计，原单位十亿吨公里。公路含轻型商用车辆及外国车辆的境内运输。2023和2024年公路分项加总与直接合计略有差异。内河含过境和河海运输。")
    for i,label in [(4,"常规运输"),(5,"多式联运")]:
        yield row(3,"法国本土铁路"+label+"周转量",TK,"sdF",f"5.3-b1 · AQ{i}:AU{i}",series_values(t["5.3-b"],i,43),
                  "仅计法国本土铁路运输部分。多式联运按使用联运载运单元的货运统计。")
    t=read_xlsx(folder/"sdG",["6.1","6.3","6.4-a","6.5-d"])
    for i,d,title in [(4,4,"私人车辆"),(9,10,"公共客运"),(10,4,"公路公共客运（含有轨电车）"),
                      (11,4,"长途客车"),(15,4,"公交车与有轨电车"),(19,3,"轨道交通（含地铁）"),
                      (25,3,"地铁"),(28,6,"国内航空"),(29,10,"全部客运")]:
        yield row(d,"法国本土"+title+"周转量",PK,"sdG",f"6.1 · K{i}:O{i}",series_values(t["6.1"],i,11,1000),
                  "法国本土交通方式汇总。公路公共客运包括有轨电车，轨道交通项含铁路、地铁及市域快线。客车数据采用12月修订版。",
                  refs={"2025":dict(kind="暂定值")})
    for i,title in [(4,"高速列车"),(5,"城际列车"),(6,"区域协议列车"),(8,"法兰西岛列车及市域快线"),(9,"铁路客运合计")]:
        yield row(3,"法国本土"+title+"周转量",PK,"sdG",f"6.3 · AQ{i}:AU{i}",series_values(t["6.3"],i,43),
                  "SDES法国本土铁路表，高速列车含国际列车，合计含法兰西岛列车及市域快线。不包括地铁。")
    for i,title in [(4,"本土相关航线客流"),(5,"本土国际航线客流"),(12,"本土境内航线客流"),
                    (15,"本土与海外地区间客流"),(18,"海外地区相关航线客流"),(19,"全国航线客流")]:
        yield row(6,"法国民航总局"+title,"千人次","sdG",f"6.4-a · AQ{i}:AU{i}",series_values(t["6.4-a"],i,43),
                  "法国民航总局（DGAC）航线需求口径。本土至海外地区航线同时进入两地小计，计算法国合计时只计一次。")
    yield row(5,"法国港口旅客上下船总人次","千人次","sdG","6.5-d · AQ27:AU27",series_values(t["6.5-d"],27,43),
              "法国港口合计，统计登船及离船人次，不包括沿岸短途服务。",refs={"2025":dict(kind="暂定值")})


def national(folder):
    yield from population_climate(folder)
    yield from expenditure(folder)
    yield from transport(folder)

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

