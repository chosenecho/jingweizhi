"""Extract aggregate Portugal observations. All parsers use standard Python."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="PRT","PT"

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
    g=read_xlsx(folder/"re",["Quadros"])["Quadros"]
    check("novembro de 2025 a outubro de 2026" in g["B388"],"rolling year changed")
    names=["合计","水电","风电","生物质","城市固废","沼气","地热","光伏"]
    for tag,head,rows,test,unit in [
        ("发电量",8,[9,10,15,16,20,21,22,23],35,"吉瓦时"),
        ("装机容量",71,[72,73,78,79,82,83,84,85],95,"兆瓦")]:
        check([str(int(g[c+str(head)])) for c in "IJKLM"]==list(YEARS[:5]),head)
        for c in "IJKLMN":
            check(g[c+str(rows[0])]==g[c+str(test)],c)
        for i,(label,r) in enumerate(zip(names,rows)):
            gen=unit=="吉瓦时"
            label="可再生能源" if i==0 else label
            name="能源总局"+({"水电":"水力","风电":"风力"}.get(label,label) if gen else label)+tag
            note="葡萄牙全国，含两个自治地区。"+("按该表列示的水电含抽水蓄能，城市固废计可再生部分。" if gen else "采用该表可再生装机分类，单位为兆瓦，与年发电量分开。")
            addr=f"Quadros · {g['B'+str(r)]}"
            yield row(7,name,unit,"re",f"{addr} · I{r}:M{r}",
                      {y:g[c+str(r)] for y,c in zip(YEARS,"IJKLM")},note,"自然年" if gen else "年末")
            if i in (0,1,2,7):
                p="截至10月的12个月" if gen else "10月底"
                yield row(7,p+name,unit,"re",f"{addr} · N{r}",{"2026":g["N"+str(r)]},note,p)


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

