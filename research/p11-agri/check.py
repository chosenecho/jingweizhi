"""Replay the 2025 official tables independently. Default mode never writes."""
import argparse
import hashlib
import json
import zipfile
from decimal import Decimal
from pathlib import Path

from bs4 import BeautifulSoup

OUT = Path("work/p11-agri")
RAW = OUT / "raw"
PIN = {
    "eu2025.json":"34ef5e56b904438760e58c3c59bb2918dedbb8e754d34957b4c2cfdd47b1d044",
    "eurocereals.json":"80c71c57475d2457cacf24dffad19e271c85932ae05cfdd2a481cdf7394e3d52",
    "eumeta.html":"964caa1f62dd6cd429b1ee2eab7c0aad34ad9464425e9a4c2622f7dfc0b55efd",
    "eureuse.html":"3836837e28ed7a98a0f7dbffb8b00faca139f65bec1a74a2fd14e4aa10bf9472",
    "faoqcl.zip":"c5835418c18f9322e7decbd6800f93a216eaae3cdfa31acb08f0518c0c6d6853",
    "ukarea.html":"53e325969ed74ce74f3051c483ee53d8b3f1a9420cd28bd8f033a369a5d06db1",
    "ukcrops.html":"7375bc8039ba968d711144befc144a0f4b562871da0c08f82a9edd780e90e641",
}
EU = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/apro_cpsh1?lang=en&time=2025"
UK = "https://www.gov.uk/government/statistics/agriculture-in-the-united-kingdom-2025/"
GEO = dict(zip("CZ DE EE IE ES FR HR IT CY LT LU MT NL AT PL PT RO SI SK".split(),
               "CZE DEU EST IRL ESP FRA HRV ITA CYP LTU LUX MLT NLD AUT POL PRT ROU SVN SVK".split(), strict=True))
PROD,AREA,YIELD = "AG.PRD.CREL.MT","AG.LND.CREL.HA","AG.YLD.CREL.KG"
EU_NOTE = "Eurostat 2025 收获年 C0000 籽粒谷物（含种用及水稻），不作精米折算。收获量依欧盟标准湿度，面积按播种口径，复种可重复计入。"
UK_NOTE = "英国 2025 年收成，小麦、大麦、燕麦和少量黑麦、小黑麦及混合谷物，未列稻谷。按 14.5% 含水率标准化，低于该标准的申报量不调整。"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def eu_values(d, crop, measure):
    result = {}
    labels = dict(freq="A",crops=crop,strucpro=measure,time="2025")
    for geo in d["dimension"]["geo"]["category"]["index"]:
        labels["geo"] = geo
        i=0
        for k,n in zip(d["id"], d["size"],strict=True):
            i=i*n+d["dimension"][k]["category"]["index"][labels[k]]
        if str(i) in d["value"]:
            flag=d.get("status",{}).get(str(i),"")
            if flag:
                require((crop,geo,flag)==("ARA","CY","p"),(crop,geo,flag))
                continue
            result[GEO[geo]]=int(Decimal(str(d["value"][str(i)]))*1000)
    return result


def uk_table(file):
    soup=BeautifulSoup((RAW/file).read_bytes(),"html.parser")
    text=soup.get_text(" ",strip=True)
    require("Updated 3 September 2026" in text and "Open Government Licence v3.0" in text,file)
    t=soup.find("table")
    heading=t.find_previous(["h3","h4"]).get_text(strip=True)
    require(heading.startswith("Table 7.1a" if file=="ukcrops.html" else "Table 2.1 "),heading)
    rows=[[v.get_text(" ",strip=True) for v in r.find_all(["td","th"])] for r in t.find_all("tr")]
    j=rows[0].index("2025")
    return {r[0]:r[j].replace(",","") for r in rows[1:] if len(r)>j}


def series(code, base, name, file, data, note, meta):
    eu=file.endswith(".json")
    label="Eurostat" if eu else "英国 Defra"
    unit=meta[base]["unit"]
    link=(EU+("&crops=C0000" if file=="eurocereals.json" else "")) if eu else UK+(
        "chapter-7-crops" if file=="ukcrops.html" else "chapter-2-structure-of-industry")
    require((RAW/(file+".url")).read_text()==link,link)
    guide=note+" 单独列示，不能填入 WDI 原列。"
    terms=("来源 Eurostat，doi.org/10.2908/APRO_CPSH1，2026-12-15 提取，单位换算及推算已标明。"
           "复用须注明来源并核对例外。https://ec.europa.eu/eurostat/help/copyright-notice" if eu
           else "© Crown copyright 2026，Open Government Licence v3.0，另有声明者除外。https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/")
    release="2026-12-11" if eu else "2026-09-03"
    return dict(id=code,base=base,label=name+" · "+label,unit=unit,source=label,release=release,url=link,
                sha=PIN[file],terms=terms,guide=guide,values=[[iso,2025,n,note] for iso,n in sorted(data.items())])


def make():
    for file,sha in PIN.items():
        require(hashlib.sha256((RAW/file).read_bytes()).hexdigest()==sha,file)
    with zipfile.ZipFile(RAW/"faoqcl.zip") as z:
        with z.open(z.namelist()[0]) as f:
            # Only the aggregate cereal rows need a calendar check.
            years={int(line.split(b'","')[9]) for line in f if b'"1717","\'F1717"' in line}
            require(max(years)==2024,years)
    atlas=json.loads(Path("work/phase10-world/data.js").read_text("utf8").split("=",1)[1].strip().rstrip(";"))
    meta=atlas["metrics"]
    major={r["id"] for r in meta["NY.GDP.MKTP.CD"]["years"]["2024"][:20]}
    cereals,all_crops=[json.loads((RAW/f).read_bytes()) for f in ["eurocereals.json","eu2025.json"]]
    for d in (cereals,all_crops):
        require(d["updated"].startswith("2026-12-11") and d["dimension"]["time"]["category"]["index"]=={"2025":0},"vintage")
    harvest=eu_values(cereals,"C0000","HPRD_HUMD_EU_THS_T")
    area=eu_values(cereals,"C0000","AR_THS_HA")
    require(harvest==eu_values(all_crops,"C0000","HPRD_HUMD_EU_THS_T"),"production mismatch")
    require(area==eu_values(all_crops,"C0000","AR_THS_HA"),"area mismatch")
    require(not eu_values(cereals,"C0000","YLD_HUMD_EU_T_HA"),"published yield now available")
    arable=eu_values(all_crops,"ARA","MAR_THS_HA")
    require(set(area)==set(harvest)==set(GEO.values()) and area["MLT"]==harvest["MLT"]==0,"MT zero")
    require(harvest["DEU"]==45319200 and area["FRA"]==8787510,"conversion")
    ratios={iso:round(1000*tonnes/area[iso],2) for iso,tonnes in harvest.items() if area[iso]>0}
    uk=uk_table("ukcrops.html")
    land=uk_table("ukarea.html")
    uk_n=int(uk["Volume of harvested production"])*1000
    uk_a=int(uk["Area (thousand hectares)"])*1000
    require(uk_a==int(land["Cereals"])*1000==3013000 and uk_n==19524000,"UK conversions")
    parts=[
        ("ESTAT.CEREAL.T",PROD,"谷物收获量","eurocereals.json",harvest,EU_NOTE+"HPRD_HUMD_EU_THS_T，千吨乘 1000 转吨。"),
        ("ESTAT.CEREAL.HA",AREA,"谷物播种面积","eurocereals.json",area,EU_NOTE+"AR_THS_HA，千公顷乘 1000 转公顷。"),
        ("ESTAT.CEREAL.RATIO",YIELD,"每播种公顷谷物产量（推算）","eurocereals.json",ratios,EU_NOTE+"原表汇总单产空缺。以收获吨数乘 1000 除以播种公顷，取两位小数，与按收获面积计算的单产有别。零分母不算。"),
        ("ESTAT.ARABLE.HA","AG.LND.ARBL.HA","耕地主要面积","eu2025.json",arable,"2025 年 Eurostat ARA / MAR_THS_HA，按土地主要用途计，千公顷乘 1000 转公顷，不把多次播种面积累加。塞浦路斯暂定值不纳入。"),
        ("DEFRA.CEREAL.T",PROD,"谷物收获量","ukcrops.html",{"GBR":uk_n},UK_NOTE+"表 7.1a，千吨乘 1000 转吨。"),
        ("DEFRA.CEREAL.HA",AREA,"谷物种植面积","ukcrops.html",{"GBR":uk_a},UK_NOTE+"表 7.1a，千公顷乘 1000 转公顷。"),
        ("DEFRA.CEREAL.RATIO",YIELD,"每公顷谷物产量（推算）","ukcrops.html",{"GBR":round(1000*uk_n/uk_a,2)},UK_NOTE+"表 7.1a 总收获吨数乘 1000 除以表列谷物公顷，取两位小数，不代表来源发布的综合单产。"),
        ("DEFRA.UAA.KM2","AG.LND.AGRI.K2","利用农业面积","ukarea.html",{"GBR":int(land["UAA (Utilised Agricultural Area)"])*10},"表 2.1，2025 年 6 月利用农业面积 UAA，包括公共粗放放牧地等，排除林地及非农业用地。千公顷乘 10 转平方公里。"),
    ]
    result=[series(*part,meta) for part in parts]
    for item in result:
        require(item["id"] not in meta and all(i in atlas["names"] and y==2025 for i,y,_,_ in item["values"]),item["id"])
    covered={i for item in result if item["base"]==PROD for i,*_ in item["values"]}
    summary=dict(major=sorted(covered&major),remaining=sorted(major-covered),count=len(result),
                 direct=sum(len(i["values"]) for i in result if not i["id"].endswith(".RATIO")),
                 calculated=sum(len(i["values"]) for i in result if i["id"].endswith(".RATIO")),
                 faostat_1717_latest=max(years),hashes=PIN)
    return {"extra.json":result,"summary.json":summary}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--create",action="store_true")
    opts=parser.parse_args()
    out=make()
    for name,obj in out.items():
        raw=(json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode()
        if opts.create:
            with (OUT/name).open("xb") as f:
                f.write(raw)
        else:
            require((OUT/name).read_bytes()==raw,name)
    print({k:v for k,v in out["summary.json"].items() if k!="hashes"})
