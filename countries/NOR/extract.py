"""Extract aggregate Norway observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="NOR","NO"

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
    from itertools import product
    def table(k,columns):
        d=json.loads((folder/k).read_text(encoding="utf8"))
        check(d["source"]=="Statistics Norway" and d["id"]==columns and d["class"]=="dataset",k)
        axes=[]
        for col in columns:
            codes=d["dimension"][col]["category"]["index"]
            axes.append(sorted(codes,key=codes.get) if isinstance(codes,dict) else codes)
        check(d["size"]==list(map(len,axes)),(k,"axes"))
        result={}
        for path,val in zip(product(*axes),d["value"],strict=True):
            if val is None:
                continue
            key=path[:-1]
            result.setdefault(key,{})[path[-1][:4]]=val
        return result

    pop=table("popQ",["Region","ContentsCode","Tid"])
    for key,name in [("Folketallet1","期初人口"),("Folketallet11","期末人口"),("Fodte2","出生人数"),
                     ("Dode3","死亡人数"),("Fodselsoverskudd4","人口自然变动"),("Innvandring5","移入人数"),
                     ("Utvandring6","移出人数"),("Nettoinnflytting9","净移入人数"),("Folketilvekst10","人口净增")]:
        yield row(2,"第三季度"+name,"人","popQ","01222 · Region=0 · "+key+" · K3",pop["0",key],
                  "全国季度人口表。净增还可能含统计调整。","7至9月")
    passenger=table("pass",["PersonTrans","ContentsCode","Tid"])
    for code,domain,title in [("01",5,"水路"),("02",5,"渡轮"),("03",5,"其他定期水运"),
                              ("04",3,"轨道交通"),("20",3,"铁路"),("07",3,"市郊及有轨电车"),
                              ("08",4,"道路"),("09",4,"定期巴士"),("10",4,"出租车"),
                              ("12",4,"私人汽车"),("14",6,"航空"),("18",6,"纯国内航空"),
                              ("19",6,"衔接国际旅行的国内航段")]:
        for c,label,unit in [("Passasjerer","客运量","百万人次"),("PassasjerKm","客运周转量",PK)]:
            note="仅限上下交通工具均在挪威境内的旅程，估计包含司机。同一运输方式的总类和子类不可重复相加。"
            if code in ("10","03"):
                note+="2026年6月版修订历史数据。"
            yield row(domain,"本国境内"+title+label,unit,"pass","03982 · PersonTrans="+code+" · "+c,
                      passenger[code,c],note)
    cargo=table("cargo",["Godstransport","ContentsCode","Tid"])
    for code,d,title in [("07",3,"铁路"),("10",4,"公路"),("02",5,"水路"),("03",5,"渡轮"),("05",5,"其他海运"),("13",6,"民航")]:
        for f,mode in [(False,"不含外国承运"),(True,"含外国承运")]:
            if not f and code in ("03","13"):
                continue
            for field,suffix,unit in [("GodsmInklKabotasje" if f else "Godsmengde","货运量","百万吨"),
                                      ("TransInklKabotasje" if f else "TransportArbeid","周转量",TK)]:
                if unit=="百万吨" and code=="13":
                    continue
                yield row(d,"挪威境内"+title+suffix+"（"+mode+"）",unit,"cargo","11403 · Godstransport="+code+" · "+field,
                          cargo[code,field],"装卸均在境内，只计含包装的货重。外国承运按运输工具登记地划分。含与不含两种口径不得相加。")
    road=table("cars",["Kjoretoytype","DrivstoffType","Alder","ContentsCode","Tid"])
    for code,title in [("0","车辆"),("15","小客车"),("16","客车"),("00","厢式车及小货车"),("17","重型货车及公路牵引车")]:
        for f,energy in [("0","各动力"),("18","电动")]:
            for field,label,unit in [("Kjorelengde","行驶总里程","百万车公里"),("GjsnittKjorelengde","车均行驶里程","公里/辆")]:
                yield row(4,"挪威登记"+energy+title+label,unit,"cars",f"12578 · {code}.{f}.Ialt.{field}",
                          road[code,f,"Ialt",field],"按登记车辆和动力类型统计，不限车龄。电动类不含混合动力汽车，已含在各动力合计。")
    water=table("waterNat",["KOKkommuneregion0000","ContentsCode","Tid"])
    for code,title in [("Antperson0000","覆盖人口"),("Totalvann0000","总量"),("HusVannm30000","住宅分配量"),
                       ("HytteVann0001","度假住所分配量"),("IndVannm30000","制造业分配量"),("TjenesteV0000","服务业分配量"),
                       ("PrimaerVa0001","农林渔等初级产业分配量")]:
        field="KOSVREG"+code
        yield row(9,"市政供水"+title,"人" if title=="覆盖人口" else "立方米","waterNat","11787 · EAK · "+field,
                  water["EAK",field],"全国市政系统口径。所列分项不穷尽总量，未包括自行取水。")
    elec=table("elec",["ContentsCode","Tid"])
    for code,label in [("ProdTotal","总发电量"),("VannKraft","水电发电量"),("VindKraft","风电发电量"),("Solkraft","太阳能发电量"),
                       ("VarmeKraft","热力发电量"),("Import","进口电量"),("Eksport","出口电量"),("Bruttoforbruk","总用电量"),
                       ("Pumpekraftforbruk","抽水蓄能耗电"),("TapStatistDiff","输配损耗及统计差异"),("Nettoforbruk","净用电量")]:
        yield row(7,"本国统计"+label,"吉瓦时","elec","08307 · "+code,elec[code,],
                  "挪威统计局年度电力表。与欧盟毛发电量另列，能源平衡表的覆盖与修订可能不同。")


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

