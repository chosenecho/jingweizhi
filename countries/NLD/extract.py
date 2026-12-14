"""Extract aggregate Netherlands observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="NLD","NL"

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
    def table(k):
        return json.loads((folder/k).read_text(encoding="utf-8-sig"))["value"]
    car=table("roadTypedDataSet")
    carcodes={x["Key"]:x["Title"] for x in table("carcat")}
    cols=["TotaalKilometersInNederland_1","KilometersDoorNederlandseVoertuigen_2",
          "KilometersDoorBuitenlandseVoertuigen_3","TotaalKilometersNederlandseVoertuigen_4","KilometersInHetBuitenland_6"]
    desc=["境内行驶总里程","本国车境内里程","外国车境内里程","本国车全球里程","本国车境外里程"]
    for key,name in [("A018927","各类道路车辆"),("A018943","小客车"),("A018935","轻型厢式车"),("A018936","载货汽车（不含半挂牵引车）"),
                     ("A018937","半挂牵引车"),("A069742","线路公交车"),("A069743","旅游客车"),("A069745","露营车")]:
        for col,suffix in zip(cols,desc):
            if key!="A018927" and col not in (cols[0],cols[2]):
                continue
            rows={x["Perioden"]:x for x in car if x["Voertuigsoort"]==key}
            vals={y:rows[y+"JJ00"][col] for y in YEARS[:5]}
            if any(v is None for v in vals):
                continue
            yield row(4,name+suffix,"百万车公里","roadTypedDataSet",
                      "86373NED · "+key+" "+carcodes[key]+" · "+col+" · JJ00",vals,
                      "CBS按车辆登记地和行驶地交叉估计，统计七类车辆。每车行驶一公里计一车公里。","自然年","暂定")
    ship=table("riverTypedDataSet")
    flows={x["Key"]:x["Title"] for x in table("flowcat")}
    cargo={x["Key"]:x["Title"] for x in table("shipcat")}
    month={(r["Perioden"],r["Vervoerstromen"],r["SoortLading"]):r for r in ship}
    for y in YEARS:
        for i in range(1,11):
            period=y+f"MM{i:02}"
            for col in ("VervoerdLadinggewicht_1","VervoerdeContainereenheden_3"):
                raw=month[period,"T001448","T001292"][col]
                delta=raw-sum(month[period,f,"T001292"][col] for f in flows if f!="T001448")
                check(abs(delta)<=3,(period,col,delta))
                if col=="VervoerdLadinggewicht_1":
                    remainder=raw-sum(month[period,"T001448",c][col] for c in cargo if c!="T001292")
                    check(abs(remainder)<=2,(period,remainder))
    for flow,kind,name in [
        ("T001448","T001292","全部"),
        ("A045747","T001292","国内"),
        ("A045748","T001292","入境"),
        ("A045749","T001292","出境"),
        ("A045750","T001292","过境"),
        ("T001448","A041789","干散货"),
        ("T001448","A041790","液体散货"),
        ("T001448","A041791","集装箱")]:
        rows={x["Perioden"]:x for x in ship if x["Vervoerstromen"]==flow and x["SoortLading"]==kind}
        for col,label,unit in [("VervoerdLadinggewicht_1","货物量","千吨"),("Vervoersprestatie_2","周转量",TK),
                               ("VervoerdeContainereenheden_3","标准箱运量","千标准箱")]:
            if unit=="千标准箱" and kind!="T001292":
                continue
            for partial in (False,True):
                if partial and col=="Vervoersprestatie_2" and name!="全部":
                    continue
                seq={}
                for y in YEARS if partial else YEARS[:5]:
                    fields=[y+f"MM{i:02}" for i in range(1,11)] if partial else [y+"JJ00"]
                    seq[y]=sum(rows[c][col] for c in fields)
                period,raw=("1至10月","MM01–MM10") if partial else ("自然年","JJ00")
                locator=f"85528NED · {flow} {flows[flow]} · {kind} {cargo[kind]} · {col} · {raw}"
                yield row(5,"荷兰内河"+("前十月" if partial else "全年")+name+label,unit,"riverTypedDataSet",locator,seq,
                          "按荷兰境内水路运输统计。按流向与货类两种拆分不可重复加总。月度数经取整，十个月相加可能有舍入差。",period,"暂定月报加总" if partial else "暂定")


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

