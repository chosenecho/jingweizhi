"""Restricted OICA annual survey. Run from project root. Writes only with --write."""
from pathlib import Path
from collections import Counter
import argparse
import json
import hashlib
import re
import fitz

OUT = Path("work/phase10-cars")
PDF = OUT / "prod-total-2025.pdf"
HASH = "0995d0d2f1dca412a9951eb4fd0ee056dfa6386298116b90370afea76a6fd734"
LEGAL = "eb636c78ad02a00f305e8dfdb088804d0953737ef66f89604c5e50bffad25f8a"
URL = "https://oica.net/wp-content/uploads/2025/11/prod-total-2025.pdf"
ISO = dict(zip(
    ("AUSTRIA|BELGIUM|FINLAND|FRANCE|GERMANY|ITALY|NETHERLANDS|PORTUGAL|SPAIN|SWEDEN|UNITED KINGDOM|"
     "CZECHIA|HUNGARY|POLAND|ROMANIA|SLOVAKIA|SLOVENIA|SERBIA|RUSSIA|AZERBAIJAN|BELARUS|"
     "KAZAKHSTAN|UKRAINE|UZBEKISTAN|TURKEY|CANADA|MEXICO|USA|ARGENTINA|BRAZIL|COLOMBIA|"
     "AUSTRALIA|INDIA|INDONESIA|JAPAN|MALAYSIA|PAKISTAN|SOUTH KOREA|THAILAND|ALGERIA|EGYPT|"
     "MOROCCO|SOUTH AFRICA").split("|"),
    ("AUT BEL FIN FRA DEU ITA NLD PRT ESP SWE GBR CZE HUN POL ROU SVK SVN SRB RUS AZE BLR "
     "KAZ UKR UZB TUR CAN MEX USA ARG BRA COL AUS IND IDN JPN MYS PAK KOR THA DZA EGY MAR ZAF").split(),
    strict=True))


def annual():
    assert hashlib.sha256(PDF.read_bytes()).hexdigest()==HASH
    assert hashlib.sha256((OUT/"legal.html").read_bytes()).hexdigest()==LEGAL
    base = json.loads(Path("work/phase9-world/data.js").read_text("utf8").split("=",1)[1][:-1])
    assert len(base["names"])==194 and set(ISO.values())<=set(base["names"])
    values=[]
    missing={}
    estimates=[]
    marks={"cars only":"仅乘用车", "cars and LCV only":"仅乘用车和轻型商用车", "yearly only":"仅年度报告"}
    with fitz.open(PDF) as pdf:
        page=pdf[0]
        lines=[" ".join(t.split()) for t in page.get_text(sort=True).splitlines()]
        assert lines[2].startswith("UNITS YTD 2019 YTD 2021 YTD 2022 YTD 2023 YTD 2024 YTD 2025")
        assert lines[3].startswith("ALL VEHICLES "+" ".join(["Q1-Q4"]*6))
        rects=[(a["rect"], a["fill"]) for a in page.get_drawings()
               if a["fill"] and 0<a["fill"][2]<1 and a["rect"].y0<475]
        words=page.get_text("words")
        for name,iso in ISO.items():
            line,=[t for t in lines if re.match("^"+name+r"(?:\s*,| [0-9])",t)]
            label,raw=re.split(r" (?=[0-9])",line,maxsplit=1)
            suffix=label.partition(",")[2].strip()
            tokens=raw.split()
            source=" ".join(tokens[11:])
            assert source and len(tokens)>=12
            # Check each text row against the five separate PDF column positions.
            anchor,=[w for w in words if 107<w[0]<148 and w[4]==tokens[0] and w[1]<465]
            cells=sorted([w for w in words if abs(w[1]-anchor[1])<1 and 148<w[0]<351],key=lambda w:w[0])
            assert [w[4] for w in cells]==tokens[1:6],(name,cells)
            for year,cell in enumerate(cells,2021):
                x,y,x2,y2,word=cell[:5]
                assert abs(x2-(187.53+(year-2021)*40.66))<3
                flags=["OICA · "+source]
                if suffix:
                    flags.append(marks[suffix])
                for r,fill in rects:
                    if ((x+x2)/2,(y+y2)/2) in r:
                        if fill[0]>0.8:
                            flags.append("原表估计值")
                            estimates.append((iso,year))
                        else:
                            assert iso=="IND"
                            flags.append("部分厂商未报，覆盖不全")
                if word=="N/A":
                    missing.setdefault(iso,{})[str(year)]="OICA 原表 N/A · "+source
                else:
                    assert re.fullmatch(r"[0-9]{1,3}(?:,[0-9]{3})*",word)
                    values.append([iso,year,int(word.replace(",",""))," · ".join(flags)])
    counts=Counter(str(v[1]) for v in values)
    assert list(counts.values())==[43,42,41,41,41]
    assert set(missing)=={"BLR","UKR"} and sum(map(len,missing.values()))==7
    assert {(i,y) for i,y,v,_ in values if v==0}=={("BLR",2022),("NLD",2025)}
    assert set(estimates)=={(i,y) for i in ("FIN","SVN","COL","DZA","EGY","MAR")
                            for y in range(2021,2026)}|{("THA",2024),("THA",2025)}
    assert sum("覆盖不全" in v[3] for v in values)==5
    item=dict(id="OICA.VEHICLES",domain=8,label="机动车产量 · OICA",unit="辆",
              en="World motor vehicle production, all vehicles, Q1–Q4",
              provider="Organisation Internationale des Constructeurs d'Automobiles (OICA), correspondents survey",
              source="OICA",url=URL,sha=HASH,file=PDF.name,release="2025 全年表（PDF 生成于 2026-04-22）",
              extracted="2026-12-15",terms="OICA 保留复制权，未核准电子再分发",
              terms_url="https://oica.net/legal-notice/",doc="https://oica.net/production-statistics/",doc_sha=None,
              description="原表全年产量。部分国家仅乘用车或仅乘用车及轻型商用车。印度有厂商缺报，灰色标记为估计值。保留原表零值，N/A 不作零处理。车型覆盖不一，无法推算全球份额。",
              counts=dict(counts),entities=len(ISO),obs=len(values),values=sorted(values))
    return {"extra.json":[item],"missing-notes.json":missing}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--write",action="store_true")
    args=parser.parse_args()
    result=annual()
    for name,data in result.items():
        target=OUT/name
        if args.write and not target.exists():
            with target.open("x",encoding="utf8") as f:
                json.dump(data,f,ensure_ascii=False,allow_nan=False,separators=(",",":"))
        assert data==json.loads(target.read_bytes())
        print(name,hashlib.sha256(target.read_bytes()).hexdigest())
    print(result["extra.json"][0]["counts"])
