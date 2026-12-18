"""Local-only annual statistics. Default invocation checks all outputs without writing."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from zipfile import ZipFile

OUT = Path("work/phase10-sources")
WDI = Path("evidence/sources/validation-wdi.zip")
ZIP_SHA = "abbe23673c4e33387e8a7bd02fe31ca26fff841377fa5ce855c18094b1ec52af"
INDEX = Path("work/phase9-world/data.js")
YEARS = [str(y) for y in range(2021, 2026)]
SPECS = {
    "MS.MIL.XPND.GD.ZS": ("军费占 GDP 比重 · SIPRI", "%", [0.5, 1, 2, 4], [153,152,151,150,148]),
    "MS.MIL.XPND.CD": ("军费 · SIPRI", "当年美元", [1e8,1e9,1e10,5e10], [153,152,151,150,148]),
    "MS.MIL.XPND.ZS": ("军费占政府支出比重 · SIPRI", "%", [2,5,10,20], [151,151,150,149,147])
}
API="https://api.worldbank.org/v2/country/USA/indicator/NV.IND.MANF.CD?date=2021:2025&format=json"
FRED="https://fred.stlouisfed.org/graph/fredgraph.csv?id=USMANNGSP"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def records(z, file):
    with io.TextIOWrapper(z.open(file), encoding="utf-8-sig", newline="") as f:
        yield from csv.reader(f)


def us(official):
    api = OUT/"usa-wdi.json"
    fred = OUT/"USMANNGSP.csv"
    assert sha(api)=="4641129c4d5b95cffb5f86c7909d5eb0018b6da20910b3716b7c483191ceec04"
    assert sha(fred)=="6aa0dde95ecb34f5bcc362a4726700dd1544b450c3ebad5f42e13eba19b4549f"
    meta, rows = json.loads(api.read_bytes())
    assert all(r["countryiso3code"]=="USA" and r["indicator"]["id"]=="NV.IND.MANF.CD" for r in rows)
    assert {r["date"]:r["value"] for r in rows} == official
    with fred.open(encoding="utf-8-sig",newline="") as f:
        values={r["observation_date"][:4]:int(r["USMANNGSP"]) for r in csv.DictReader(f)
                if r["observation_date"][:4] in YEARS}
    assert list(values)==YEARS and values["2021"]*10**6!=official["2021"]
    return dict(id="USMANNGSP",label="美国制造业增加值 · BEA 经 FRED 发布",unit="百万当年美元",
                values=values,source=dict(source="BEA / FRED",release="2026-09-30",url=FRED,
                provider="U.S. Bureau of Economic Analysis, Gross Domestic Product: Manufacturing (31-33) in the United States [USMANNGSP], retrieved from FRED, Federal Reserve Bank of St. Louis",
                doc="https://fred.stlouisfed.org/series/USMANNGSP",terms="Public Domain: Citation Requested",
                terms_url="https://fred.stlouisfed.org/series/USMANNGSP",sha=sha(fred)),
                wdi=dict(id="NV.IND.MANF.CD",release=meta["lastupdated"],unit="当年美元",values=official,url=API,sha=sha(api)),
                guide="美国 BEA 制造业（31–33）年度名义总额，单位为百万美元。2021 年换算后与 WDI 不同，单独查阅，不补入 WDI 原序列，不参与其排名。")


def extract():
    assert sha(WDI)==ZIP_SHA
    base=json.loads(INDEX.read_text("utf8").split("=",1)[1].strip().removesuffix(";"))
    ids=set(base["names"])
    assert len(ids)==194 and not ids.intersection({"CHN","HKG","MAC","TWN"})
    with ZipFile(WDI) as z:
        meta={r[0]:r for r in records(z,"WDISeries.csv") if r and r[0] in SPECS}
        flags={}
        for r in records(z,"WDIfootnote.csv"):
            if r and r[0] in ids and r[1] in SPECS and r[2][2:] in YEARS:
                flags.setdefault((r[1],r[0],r[2][2:]),[]).append(r[3])
        data={k:{} for k in SPECS}
        rows=records(z,"WDICSV.csv")
        header=next(rows)
        indices=[header.index(y) for y in YEARS]
        for r in rows:
            if not r or r[1] not in ids:
                continue
            code,k=r[1],r[3]
            if k in data:
                assert code not in data[k]
                data[k][code]=[r[i] for i in indices]
            if code=="USA" and k=="NV.IND.MANF.CD":
                official={y:float(r[i]) if r[i] else None for y,i in zip(YEARS,indices)}
    metrics, extra, missing = {}, [], {}
    for k,(label,unit,limits,expected) in SPECS.items():
        s=meta[k]
        assert s[-1]=="SIPRI terms and conditions"
        guide="SIPRI 年度军费统计，由世界银行 WDI 转载。与 Eurostat 一般政府国防支出口径不同，分列查阅。仅供本地研究，未核准再分发。"
        source=dict(source="WDI / SIPRI",url=base["metrics"]["NV.IND.MANF.CD"]["source"]["url"],
            sha=ZIP_SHA,release="2026-11-16",terms=s[-1],terms_url="https://www.sipri.org/about/terms-and-conditions",
            doc="https://databank.worldbank.org/metadataglossary/world-development-indicators/series/"+k,
            provider="Information from the Stockholm International Peace Research Institute (SIPRI) Military Expenditure Database, https://doi.org/10.55163/CQGC9685. World Bank WDI.",
            description=s[4]+" "+guide)
        years, values = {}, []
        for i,y in enumerate(YEARS):
            entries=[]
            for code in sorted(ids):
                raw=data[k].get(code,[""]*5)[i]
                note=" · ".join(flags.get((k,code,y),[]))
                if not raw:
                    if note:
                        missing.setdefault(k,{}).setdefault(code,{})[y]=note
                    continue
                v=float(raw)
                assert math.isfinite(v)
                entries.append(dict(id=code, year=int(y), value=v, flag=note))
                values.append([code,int(y),v,note])
            assert len(entries)==expected[i]
            entries.sort(key=lambda e:(-e['value'], e['id']))
            for j,entry in enumerate(entries):
                entry["rank"]=entries[j-1]["rank"] if j and entry["value"]==entries[j-1]["value"] else j+1
            years[y]=entries
        metrics[k]=dict(label=label,unit=unit,source=source,limits=limits,years=years,guide=guide,domain="military")
        extra.append(dict(id=k,domain=13,en=s[2],label=label,unit=unit,**source,file=WDI.name,doc_sha=None,
                          extracted="2026-12-15",values=values,counts={y:len(v) for y,v in years.items()},
                          obs=len(values),entities=len({r[0] for r in values})))
    return {"metrics.json":metrics,"extra.json":extra,"usa.json":us(official),"missing-notes.json":missing}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    out=extract()
    for name,value in out.items():
        path=OUT/name
        if args.write and not path.exists():
            with path.open("x",encoding="utf8",newline="\n") as f:
                json.dump(value,f,ensure_ascii=False,allow_nan=False,separators=(",",":"))
        assert json.loads(path.read_bytes())==value, name
        print(name,sha(path))
    print([(m["id"],m["counts"],m["obs"]) for m in out["extra.json"]])
    print("missing notes",sum(len(years) for group in out["missing-notes.json"].values() for years in group.values()))
