"""Read-only replay by default. Use --write only for a new, private candidate."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

OUT = Path("work/p11-tech")
BASE = Path("work/phase10-world")
TABLE = "https://datawrapper.dwcdn.net/rXEQ6/4/dataset.csv"
WIPO = "https://www.wipo.int/web-publications/world-intellectual-property-indicators-2026/en/patent-statistics.html#ib-90"
EU = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/rd_e_gerdtot"
      "?lang=en&sectperf=TOTAL&unit=PC_GDP&time=2025")
ALIASES = {
    "Antigua and Barbuda":"ATG", "Bolivia (Plurinational State of)":"BOL",
    "Bosnia and Herzegovina":"BIH", "Brunei Darussalam":"BRN", "Cabo Verde":"CPV",
    "Congo":"COG", "Côte d'Ivoire":"CIV", "Czech Republic":"CZE",
    "Democratic People's Republic of Korea":"PRK","Democratic Republic of the Congo":"COD",
    "Holy See":"VAT", "Iran (Islamic Republic of)":"IRN","Lao People's Democratic Republic":"LAO",
    "Myanmar":"MMR","Naoero":"NRU","Netherlands (Kingdom of the)":"NLD",
    "Republic of Korea":"KOR","Republic of Moldova":"MDA","Russian Federation":"RUS",
    "Saint Kitts and Nevis":"KNA","Saint Lucia":"LCA","Saint Vincent and the Grenadines":"VCT",
    "Sao Tome and Principe":"STP","Syrian Arab Republic":"SYR","Trinidad and Tobago":"TTO",
    "United Republic of Tanzania":"TZA","United States of America":"USA",
    "Venezuela (Bolivarian Republic of)":"VEN","Viet Nam":"VNM"
}
OUTSIDE = {"China","China, Hong Kong SAR","China, Macao SAR","Curaçao",
           "African Intellectual Property Organization","African Regional Intellectual Property Organization",
           "Eurasian Patent Organization","European Patent Office",
           "Patent Office of the Cooperation Council for the Arab States of the Gulf",
           "Others/Unknown","Total (estimates)"}
EU_ISO = dict(zip("BE BG CZ DK DE EE IE EL ES FR HR IT CY LV LT LU HU MT NL AT PL PT RO SI SK FI SE IS NO".split(),
                  "BEL BGR CZE DNK DEU EST IRL GRC ESP FRA HRV ITA CYP LVA LTU LUX HUN MLT NLD AUT POL PRT ROU SVN SVK FIN SWE ISL NOR".split(), strict=True))


def js(path):
    return json.loads(path.read_text("utf-8").split("=",1)[1].strip().removesuffix(";"))


def locked(name,digest):
    assert hashlib.sha256((OUT/name).read_bytes()).hexdigest()==digest, name
    return digest


def patents(names):
    sha = locked("patent.csv","8bc8562414d591897cc078c837749694ec6afe9a418f83661f0eaf044544a77d")
    locked("wipi.html","79ffd490002b0ed4652ad80119e0b97b32ed1e7d91dd1c62568c9cd63b6db975")
    locked("patent4.html","b1ec001695459c400428e0e45bfb95884f6bb1053e6613c4812cffcc11eb4be8")
    html=(OUT/"wipi.html").read_text("utf-8")
    assert "rXEQ6" in html and "A62. Patent applications by office and origin, 2025" in html
    assert "WIPO Statistics Database, September 2026" in (OUT/"patent4.html").read_text("utf-8")
    entities=js(BASE/"site/nations.js")["ent"]
    mapping={entities[k][1]:k for k in names}
    assert len(mapping)==194
    mapping.update(ALIASES)
    columns=[[],[]]
    seen=set()
    excluded=set()
    missing={}
    with (OUT/"patent.csv").open(encoding="utf-8-sig",newline="") as file:
        rows=csv.reader(file,delimiter="\t")
        assert next(rows)[1]=="Applications by office"
        assert next(rows)[:4]==["Name","Total","Resident","Non-resident"]
        for rec in rows:
            if not rec: continue
            label=re.sub(r" \([bc,]+\)$","",rec[0])
            if label in OUTSIDE:
                excluded.add(label)
                continue
            code=mapping[label]
            assert code in names and code not in seen
            seen.add(code)
            if rec[2] in ("..","n.a."):
                assert rec[2]==rec[3]
                missing[code] = dict(row=rec[0],status=rec[2],reason="未提供" if rec[2]==".." else "不适用，OAPI 受理")
                continue
            assert int(rec[1])==int(rec[2])+int(rec[3]), label
            for i,column in enumerate(columns):
                assert rec[2+i].isdigit()
                flag="WIPO A62 · "+rec[0]+" · "+["Resident","Non-resident"][i]
                if rec[2+i]=="0": flag+=" · 原表公布零值"
                column.append([code,2025,int(rec[2+i]),flag])
    assert excluded==OUTSIDE
    for code in set(names)-seen:
        missing[code]=dict(row=None,status=None,reason="未单列受理局")
    series=[]
    for i,kind in enumerate(["RESD","NRES"]):
        suffix=["居民","非居民"][i]
        series.append(dict(id="WIPO.PAT."+kind,base="IP.PAT."+kind,
            label=suffix+"专利申请量 · WIPO",unit="件",source="WIPO",
            release="World Intellectual Property Indicators 2026 · A62 · 2026-09",
            url=TABLE,sha=sha,terms="WIPO (2026), World Intellectual Property Indicators 2026 · CC BY 4.0，保留第三方权利",
            guide="按受理局统计"+suffix+"申请，非按申请人来源国汇总。区域专利局不分摊，区分原表零值、未提供与不适用。和 WDI 分列，不拼接跨版趋势。",
            values=sorted(columns[i])))
    return series,missing


def gerd(names):
    sha=locked("eurostat.json","7cf1054978598cdc7ae6e97471e88d911f996b8d07007e255b21775e3f597263")
    d=json.loads((OUT/"eurostat.json").read_bytes())
    assert d["id"]==["freq","sectperf","unit","geo","time"] and d["size"]==[1,1,1,46,1]
    for dim,expected in (("freq","A"),("sectperf","TOTAL"),("unit","PC_GDP"),("time","2025")):
        assert d["dimension"][dim]["category"]["index"]=={expected:0}
    values=[]
    statuses={"p":"暂定","ep":"估计、暂定","dp":"定义不同、暂定"}
    assert d["extension"]["id"]=="RD_E_GERDTOT"
    for area,index in d["dimension"]["geo"]["category"]["index"].items():
        k=str(index)
        if k not in d["value"] or area in ("EU27_2020","EA20","EA21"):continue
        iso=EU_ISO[area]
        assert iso in names
        s=d["status"][k]
        values.append([iso,2025,d["value"][k],s+" · "+d["extension"]["status"]["label"][s]+" · "+statuses[s]])
    assert {v[0] for v in values}==set(EU_ISO.values())
    return dict(id="ESTAT.GERD.PT",base="UIS.EXPGDP.TOT",label="研发支出占 GDP 比重 · Eurostat",
                unit="%",source="Eurostat",release="rd_e_gerdtot · "+d["updated"],url=EU,sha=sha,
                terms="European Commission, Eurostat · 署名复用，保留来源与下载版本",
                guide="所有执行部门境内研发支出占 GDP 百分比。2025 年均为暂定值，丹麦含估计，匈牙利定义有别。与 UIS、WDI 分开核算。",
                values=sorted(values))


def main(write):
    d=js(BASE/"data.js")
    names=d["names"]
    assert len(names)==194 and not set(names).intersection({"CHN","MAC","HKG","TWN"})
    top={r["id"] for r in d["metrics"]["NY.GDP.MKTP.CD"]["years"]["2024"][:20]}
    series,missing=patents(names)
    series.append(gerd(names))
    report={}
    for m in series:
        assert m["base"] in d["metrics"] and m["id"] not in d["metrics"]
        ids={r[0] for r in m["values"]}
        original={r["id"] for r in d["metrics"][m["base"]]["years"].get("2025",[])}
        assert len(ids)==len(m["values"])
        report[m["id"]]=dict(observed=len(ids),zeros=sum(v[2]==0 for v in m["values"]),
            top20=len(ids&top),new=len(ids-original),new_top20=sorted((ids-original)&top),absent_top20=sorted(top-ids))
    report["WIPO A62"]={"source":WIPO,"missing":dict(Counter(r["reason"] for r in missing.values()))}
    print(json.dumps(report,ensure_ascii=False,indent=2))
    for name,output in (("extra.json",series),("patent_missing.json",missing),("summary.json",report)):
        file=OUT/name
        if write and not file.exists():
            with file.open("x",encoding="utf-8") as f:
                json.dump(output,f,ensure_ascii=False,allow_nan=False,indent=2)
        assert json.loads(file.read_bytes())==output


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    main(parser.parse_args().write)
