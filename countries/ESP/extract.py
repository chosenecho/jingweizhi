"""Extract aggregate Spanish observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="ESP","ES"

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




def road_safety(folder):
    s=read_xlsx(folder/"table")
    note="DGT全国道路人员伤亡事故终表。死亡按事故后30天内计，住院受伤为住院超过24小时。"
    def select(sheet,col,label,unit,desc=note):
        t=s[sheet]
        vals={str(t["A"+str(i)]):t[col+str(i)] for i in range(32,37)}
        check(set(vals)==set(YEARS[:5]),sheet)
        return row(4,label,unit,"table",f"{sheet} · {col}32:{col}36",vals,desc)
    for col,label in zip("BDF",["全国","城际","城市"]):
        yield select("Acc_Vict",col,label+"道路伤亡事故","起")
    for col,label in zip("BCDE",["伤亡合计","死亡","住院受伤","未住院或短时治疗受伤"]):
        yield select("Vict_I-U",col,"全国道路事故"+label+"人数","人")
    for area,name in [("I","城际"),("U","城市")]:
        for code,title in [("M","死亡"),("HG","住院受伤"),("HL","未住院或短时治疗受伤")]:
            yield select(f"{code}_{area}_Meses","N",name+"道路事故"+title+"人数","人")
    for col,label in zip("BCD",["伤亡合计","死亡","住院受伤"]):
        yield select("Pea_Vic_I-U",col,"全国道路事故行人"+label+"人数","人")
    yield select("Tasas_Acc_Vic","B","DGT事故率统计使用的车辆总量","辆",
                 "DGT表16计算每万辆车事故率时使用的车辆保有量，不能用作行驶里程。")
    yield select("Tasas_Acc_Vic","E","每千起伤亡事故的死亡人数","人/千起",note+"按发布方取整。")


def public_spending(folder):
    tables=read_xlsx(folder/"cofog",YEARS[:5])
    for col,code,d,name in [
        ("CD","",11,"总"),("Q","Total 02",13,"国防功能"),("AH","Total 04",11,"经济事务"),
        ("F","01.4",12,"基础研究"),("Z","04.2",9,"农林渔猎"),("AA","04.3",7,"燃料与能源"),
        ("AC","04.5",10,"交通运输"),("AD","04.6",12,"通信"),("AO","Total 05",1,"环境保护"),
        ("AJ","05.2",9,"污水管理"),("AV","Total 06",14,"住房与社区设施"),("AR","06.3",9,"供水"),
        ("BC","Total 07",11,"医疗卫生"),("BS","Total 09",11,"教育"),("CC","Total 10",14,"社会保护"),
        ("BU","10.2",14,"老年保障"),("BW","10.4",14,"家庭与儿童保障"),("BX","10.5",14,"失业保障"),
        ("BY","10.6",14,"社会保护中的住房"),("BZ","10.7",14,"其他社会排斥相关")]:
        vals={}
        for y,t in tables.items():
            check(str(t["A7"]).startswith(y) and t["B9"]=="GASTO TOTAL",(y,col))
            check(t["A4"]=="Millones de euros" and (not code or t[col+"8"]==code),code)
            vals[y]=t[col+"9"]
        yield row(d,"IGAE一般政府"+name+"支出",EUR,"cofog",f"年度表 · {code or 'S.13'} · {col}9",
                  vals,"一般政府S.13合计。IGAE按COFOG记账，采用2026年11月30日发布的同一版。类别和下属分组不得重复相加。",
                  refs={"2025":dict(kind="暂定值")})


def passengers(folder):
    import csv
    from collections import defaultdict
    lines=defaultdict(dict)
    with (folder/"trans").open(encoding="utf-8-sig",newline="") as f:
        for r in csv.reader(f,delimiter=";"):
            if r[5]!="Viajeros transportados" or not "2021M01"<=r[6]<="2026M10":
                continue
            label=next(v for v in reversed(r[:5]) if v)
            check(r[6] not in lines[label],(label,r[6]))
            lines[label][r[6]]=int(r[7].replace(".",""))
    api=json.loads((folder/"transapi").read_text(encoding="utf-8-sig"))
    groups={s["COD"]:s for s in api if "Viajeros transportados" in s["Nombre"]}
    diffs={}
    for code,d,name,current in [
        ("TV1004",10,"公共客运总量",True),("TV1003",10,"城市公共客运量",True),
        ("TV1014",3,"地铁客运量",True),("TV1013",4,"城市定班公交客运量",True),
        ("TV1002",10,"城际定班客运量",True),("TV1106",4,"城际定班客车客运量",True),
        ("TV1105",4,"城际短途定班客车客运量",False),("TV1104",4,"城际中途定班客车客运量",False),
        ("TV1103",4,"城际长途定班客车客运量",False),("TV1102",3,"城际铁路客运量",True),
        ("TV1101",3,"市郊铁路客运量",True),("TV1100",3,"中途铁路客运量",True),
        ("TV1099",3,"长途铁路客运量",True),("TV1316",3,"长途高铁客运量",True),
        ("TV1311",3,"其他长途铁路客运量",False),("TV1098",6,"国内航空客运量",True),
        ("TV1324",6,"半岛境内航线客运量",False),("TV1323",6,"半岛与其余地区间航线客运量",False),
        ("TV1322",6,"岛际航线客运量",False),("TV1097",5,"沿海国内航运客运量",True),
        ("TV1001",4,"专用及非定班客运量",True),("TV1130",4,"专用客运量",False),
        ("TV1129",4,"专用校车客运量",False),("TV1128",4,"专用通勤客运量",False),
        ("TV1127",4,"非定班客运量",False)]:
        src=groups[code]
        label=src["Nombre"].split(". Viajeros")[0]
        t=lines[label]
        alt={f"{a['Anyo']}M{a['FK_Periodo']:02d}":a["Valor"] for a in src["Data"] if a["Anyo"]>=2021}
        check(set(t)==set(alt) and len(t)==70,code)
        for m in t:
            if t[m]!=alt[m]:
                diffs[code,m]=t[m]-alt[m]
        for end,prefix,period in [(12,"","自然年"),(10,"前十个月","1至10月")]:
            if end==10 and not current:
                continue
            vals={y:sum(t[f"{y}M{i:02d}"] for i in range(1,end+1)) for y in (YEARS[:5] if end==12 else YEARS)}
            note="INE表20239按月公布千人次，按相同月份相加，总项和分项可能有舍入差异。采用2026年12月更新版。"
            if code in ("TV1316","TV1311"):
                note+="少数月份与Tempus接口相差1千人次，沿用CSV表。高铁为长途铁路分项。"
            if code=="TV1102":
                note+="含市郊、中途和长途铁路，不含地铁。2023年7月直接合计比三项之和少200万人次，保留原值。"
            yield row(d,"INE"+prefix+name,"千人次","trans",f"20239 · {label} · {code} · 01–{end}",
                      vals,note,period,kind="月度加总",refs={"2026":dict(kind="暂定值月度加总")} if end==10 else None)
    expected={("TV1316",m):1 for m in ("2021M02","2023M12","2026M04")}
    expected.update({("TV1311",m):1 for m in ("2022M01","2022M08","2022M10","2024M04","2024M10","2025M04","2025M12")})
    check(diffs==expected,diffs)


def national(folder):
    yield from road_safety(folder)
    yield from public_spending(folder)
    yield from passengers(folder)

def extract(folder):
    hashes={s["id"]:hashlib.sha256((folder/s["id"]).read_bytes()).hexdigest() for s in SOURCES if s["extract"]}
    return dict(hashes=hashes,series=[*euro(folder,GEO),*oecd(folder,ISO),*national(folder)])


def fetch(folder):
    import requests
    folder.mkdir(parents=True,exist_ok=True)
    for s in SOURCES:
        f=folder/s["id"]
        if s["extract"] and not f.exists():
            import os
            from urllib.parse import urlsplit
            host=urlsplit(s["url"]).hostname
            if os.name=="nt" and host in {"www.ine.es","servicios.ine.es","www.igae.pap.hacienda.gob.es"}:
                import subprocess,shutil
                shell=shutil.which("pwsh") or "powershell.exe"
                subprocess.run([shell,"-NoProfile","-NonInteractive","-Command",
                                "Invoke-WebRequest -Uri $env:JW_DATA_URL -UseBasicParsing -OutFile $env:JW_OUTPUT -TimeoutSec 80 -ErrorAction Stop"],
                               env={**os.environ,"JW_DATA_URL":s["url"],"JW_OUTPUT":str(f)},check=True,
                               creationflags=subprocess.CREATE_NO_WINDOW)
            else:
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

