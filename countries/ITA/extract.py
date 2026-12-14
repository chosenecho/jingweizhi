"""Extract aggregate Italian observations. Archive replay also requires xlrd."""
import argparse
import hashlib
import json
from euro import ROOT,CACHE,SOURCES,YEARS,EUR,TK,PK,row,check,euro,oecd

ISO,GEO="ITA","IT"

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




def safety(folder):
    from io import BytesIO
    import xlrd
    with ZipFile(folder/"acc") as z, ZipFile(BytesIO(z.read("2025_capitolo 1.zip"))) as p:
        def latest(name):
            return read_xlsx(BytesIO(p.read("2025_tav"+name+".xlsx")))
        d,cr=latest("1_06"),latest("1_01")
    with ZipFile(folder/"acc24") as z:
        def previous(name):
            return xlrd.open_workbook(file_contents=z.read("Capitolo1_2024/2024_tav"+name+".xls"))
        old,older=previous("1_06"),previous("1_01")

    def get_pair(sheet,field,offset,summary=False):
        new,prior=(cr[sheet],older.sheet_by_name(sheet)) if summary else (d[sheet],old.sheet_by_name(sheet))
        vals={}
        for j,y in enumerate(YEARS[:4]):
            check(prior.cell_value(offset+j-1,0)==int(y),(sheet,y))
            vals[y]=int(prior.cell_value(offset+j-1,ord(field)-65))
        for j,y in enumerate(YEARS[1:5]):
            r=str(offset+j)
            check(int(new["A"+r])==int(y),(sheet,y))
            n=new[field+r]
            if y in vals:
                check(n==vals[y],(sheet,y,field,n,vals[y]))
            vals[y]=n
        return vals

    for title,unit,sheet in [("伤亡事故","起","Tav_1.6"),("事故死亡人数","人","Tav_1.6 Segue1"),
                              ("事故受伤人数","人","Tav_1.6 Segue2")]:
        for f,label in zip("BCDE",["高速公路及连接线","其他城外道路","城市道路","全国道路"]):
            vals=get_pair(sheet,f,7)
            yield row(4,label+title,unit,"acc","2025_tav1_06 · "+sheet+f" · {f}7:{f}10",vals,
                      "意大利统计局与汽车俱乐部联合发布的人员伤亡事故。死亡按事故后30天内统计。各年按同一三类道路分组。",
                      refs={"2021":dict(source="acc24",locator="2024_tav1_06 · "+sheet+f" · {f}7")})
    vals=get_pair("Tav_1.1","F",10,True)
    yield row(4,"全国致死道路事故","起","acc","2025_tav1_01 · Tav_1.1 · F10:F13",vals,
              "至少一人死亡的事故起数。同一起事故可能有多名遇难者。",
              refs={"2021":dict(source="acc24",locator="2024_tav1_01 · Tav_1.1 · F10")})


def national(folder):
    yield from safety(folder)
    book={}
    def first(key):
        if key not in book:
            d=read_xlsx(folder/key)
            book[key]=next(iter(d.items()))
        return book[key]

    for key,r,code,name in [("a303",9,"TRN_PAS","旅客"),("a304",16,"TRN_GD","货物")]:
        sheet,t=first(key)
        train=json.loads((folder/"train").read_text(encoding="utf-8-sig"))
        from euro import unpack
        obs=unpack(train,GEO)["THS_TRKM."+code]
        for y,col in [("2023","E"),("2024","H")]:
            check(t[col+"3"].strip()==y and t[col+str(r)]==obs[y][0],(key,y,code))
        i=r-1 if key=="a303" else r+1
        vals={"2023":t["E"+str(i)],"2024":t["H"+str(i)]}
        yield row(3,"铁路"+name+"平均运距","公里",key,f"{sheet} · E{i}, H{i}",vals,
                  "年鉴铁路企业全部规模合计，采用意大利统计局直接公布的平均距离。工作簿只列2023及2024年。")

    sheet,t=first("a380")
    ix=[17,18,19,20,51]
    check([t["A"+str(j)] for j in ix[:-1]]==list(range(2021,2025)) and t["A51"].strip()=="ITALIA",sheet)
    for col,label,unit in [("B","森林火灾数量","起"),("D","森林火灾涉及的林地面积","公顷"),
                           ("E","森林火灾涉及的非林地面积","公顷"),("F","森林火灾过火总面积","公顷"),
                           ("G","森林火灾单起平均过火面积","公顷/起")]:
        vals={y:round(t[col+str(j)],3) for j,y in zip(ix,YEARS)}
        yield row(1,label,unit,"a380",f"{sheet} · {col}17:{col}20, {col}51",vals,
                  "Istat依据林业主管机构数据编表。过火区包括林地和非林地。表注说明平方公里折算公顷会引入差异，合计及平均数按原表保留。")

    for key,start,sels in [
        ("a384",16,[("B","对供电服务总体满意"),("C","对供电连续性满意"),("D","对电压稳定性满意")]),
        ("a385",19,[("E","认为居住地公共交通接驳困难"),("G","认为居住地交通拥挤"),("K","认为居住地路况差")])]:
        sheet,t=first(key)
        ix=list(range(start,start+4))+([20] if key=="a384" else [28])
        check(all(str(t["A"+str(j)]).strip()==y for y,j in zip(YEARS,ix[:-1])),sheet)
        if key=="a385":
            check(t["A28"].strip()=="Italia" and t["B25"].strip()=="2025",sheet)
        else:
            check(t["A20"].strip()=="2025",sheet)
        for col,name in sels:
            vals={y:t[col+str(j)] for y,j in zip(YEARS,ix)}
            yield row(7 if key=="a384" else 4,name+"的家庭比例","%",key,
                      sheet+" · "+", ".join(col+str(i) for i in ix),vals,
                      "全国住户调查，合并回答程度为很高和较高的两组。反映受访者主观体验，不能当作客观服务故障或道路状态记录。","调查年度")

    sheet,t=first("a275")
    check([str(t[c+"9"]) for c in "CDEFG"]==list(YEARS[:5]),sheet)
    for i,sector in [(13,"工业总体"),(15,"制造业"),(16,"食品、饮料及烟草"),(17,"纺织、服装及皮革"),
                     (20,"化工"),(21,"医药"),(23,"冶金及金属制品"),(24,"计算机电子及光学产品"),
                     (25,"电气设备"),(26,"机械设备"),(27,"运输设备")]:
        vals={y:t[col+str(i)] for y,col in zip(YEARS,"CDEFG")}
        yield row(8,sector+"生产指数","2021年=100","a275",f"{sheet} · C{i}:G{i}",vals,
                  "Istat工业生产指数原序列，未经工作日调整。运输设备还包括汽车以外的其他运输工具。指数与增加值不同。")

    sheet,t=first("a239")
    check([str(t["A"+str(i)]).strip() for i in range(39,44)]==list(YEARS[:5]),sheet)
    for col,label in [("B","疾病"),("C","残疾"),("D","家庭"),("E","老年"),("F","遗属"),
                      ("G","失业"),("H","住房"),("I","其他社会排斥")]:
        vals={y:round(t[col+str(i)]*100/t["J"+str(i)],3) for y,i in zip(YEARS,range(39,44))}
        yield row(14,label+"给付占政府社会保护给付的比重","%","a239",
                  f"{sheet} · {col}39:{col}43 ÷ J39:J43 × 100",vals,
                  "Istat 2026年4月社会保护账户，以一般政府为给付部门。分母含疾病等给付，范围不同于政府职能分类GF10。",kind="依据公报计算")

    for key,i,year,details in [
        ("a394",35,"2025",[("D","乡村和低密度市镇"),("I","中小城镇及郊区"),("N","城市和高密度市镇")]),
        ("a11",9,"2026",[("B","0至14岁"),("C","15至64岁"),("D","65岁及以上")])]:
        sheet,t=first(key)
        check(t["A"+str(i)].strip().upper()=="ITALIA",sheet)
        for col,label in details:
            yield row(2,label+"人口占比","%",key,f"{sheet} · {col}{i}",{year:round(t[col+str(i)],3)},
                      "按2025年更新的市镇城市化程度分组，依据2021年人口普查分类。" if key=="a394" else
                      "按年龄组占年初常住人口的比重计算，公报保留1位小数。",
                      "12月31日" if key=="a394" else "1月1日",kind="暂定值")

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

