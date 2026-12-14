"""Optional import from selected national tables. The shipped build is offline."""
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

BASE = Path(__file__).resolve().parent
CACHE = BASE / "cache"
YEARS = list(range(2021, 2026))
CBS = "https://www.cbs.gov.il/he/publications/DocLib/"
BANK = "https://www.boi.org.il/boi_files/Statistics/"
URLS = {
    **{f"rt3{y}.pdf": CBS+f"20{y}/rt03{y}/h_print.pdf" for y in [24,25,26]},
    "km24.pdf":CBS+"2026/1984/e_print.pdf",
    "km25.pdf":"https://www.cbs.gov.il/he/mediarelease/DocLib/2026/330/27_26_330b.pdf",
    "fig22.pdf": CBS+"isr_in_n/sr_in_n22e.pdf",
    "isr23.pdf": CBS+"isr_in_n/isr_in_n23e.pdf",
    "isr24.pdf": CBS+"isr_in_n/isr_in_n24e.pdf",
    "ann25.pdf": CBS+"isr_in_n/isr_in_n25e.pdf",
    "news.pdf": "https://www.cbs.gov.il/he/mediarelease/DocLib/2026/282/11_26_282b.pdf",
    "oda.pdf": CBS+"2026/1990/e_print.pdf",
    "rd.pdf":"https://www.cbs.gov.il/he/mediarelease/DocLib/2026/357/12_26_357b.pdf",
    "it.pdf": "https://www.cbs.gov.il/he/Statistical/statistical-201.pdf",
    "a1.xlsx": BANK+"a_1_e_2025.xlsx",
    **{f"a{k}.zip":BANK+f"chapter{k}_english_2025.zip" for k in (2,5,6)},
    "boireport.pdf":"https://www.boi.org.il/media/hjeigbtl/full-report-2025-english.pdf",
}
# Printed page and column convention in the 2026 third issue.
PAGES = {8:27,9:28,10:29,14:33,19:38,20:39,23:42,25:46,27:48,33:54,38:60}
def issue(table, year):
    if table in (19,20):
        return 26
    if table in (10,38):
        return min(26, year-2000+3)
    return min(26, year-2000+4)

def fetch():
    import requests
    CACHE.mkdir(exist_ok=True)
    for f,url in URLS.items():
        out = CACHE / f
        if out.exists():
            continue
        r = requests.get(url, timeout=90)
        r.raise_for_status()
        if not r.content.startswith(b"%PDF" if f.endswith(".pdf") else b"PK"):
            raise ValueError("Expected a document: "+f)
        out.write_bytes(r.content)

def transport(page, number, year, q1=False):
    if not re.search(r"TABLE\s*"+str(number)+r"\s*\.",page.get_text()):
        raise ValueError(f"Wrong table {number}")
    words=page.get_text("words")
    # Match the year at the outer edge of the annual panel. Do not export routes or ports.
    for w in words:
        if w[4].strip("*")!=str(year) or w[1]<90 or w[0]<page.rect.width*.70:
            continue
        line=sorted(x for x in words if abs(x[1]-w[1])<1.8 and x[0]<w[0])
        if q1 and not any("I-III"==x[4] for x in line):
            continue
        if not q1 and any(re.match(r"^[IVX]+",x[4]) for x in line):
            continue
        nums = [(x[0],float(x[4].replace(",",""))) for x in line if re.fullmatch(r"[\d,]+(?:\.\d+)?",x[4])]
        if number in (19,20):
            def total(a,b):
                choices=[v for x,v in nums if a < x < b]
                if len(choices)!=1:
                    raise ValueError((number,year,a,b,choices))
                return choices[0]
            return [total(245,273),total(441,465) if number==19 else total(469,497),nums[-1][1]]
        vals = [n for _,n in nums]
        if number in (8,9,23,25):
            return vals[-1:]
        if number in (10,27):
            return vals[-2:]
        if len(vals) != {14:8,33:6,38:9}[number]:
            raise ValueError(f"Unexpected column count {number} {year}")
        return vals[-5:] if number==14 else vals
    raise ValueError(f"Missing row table={number} year={year}, q1={q1}")

def workbooks():
    import openpyxl
    def book(key):
        if key=="a1":
            file=CACHE / "a1.xlsx"
        else:
            n={"b":2,"e":5,"f":6}[key[0]]
            with zipfile.ZipFile(CACHE / f"a{n}.zip") as z:
                p=next(t for t in z.namelist() if t.endswith(f"/{key[0]}_{key[1:]}_e.xlsx"))
                file=io.BytesIO(z.read(p))
        wb=openpyxl.load_workbook(file, data_only=True)
        rows=list(wb["Table"].values)
        wb.close()
        return rows
    a=book("a1")
    if [d.year for d in a[3][12:17]]!=YEARS:
        raise ValueError("Annual report 1.A.1 dates changed")
    tables={"a1":{str(i):list(a[i-1][12:17]) for i in [5,6,7,8,9,10,11,12,15,16,17,19,22,23,24,25,26,27,28]}}
    # Some current-price summaries also have a row labelled 2025. Use the labelled time-series block.
    for key,first,cols in [
        ("b1",65,"EHIK"),("b10",67,"BCDEF"),("b19",51,"CDGHKLMQRTUX"),("b34",59,"FJ"),
        ("e9",63,"BCDIJK"),("f1b",53,"BJL"),("f2b",52,"ILMN"),("f10",54,"BEI")]:
        block=book(key)[first-1:first+4]
        if [str(r[0])[:4] for r in block]!=list(map(str,YEARS)):
            raise ValueError("Unexpected year "+key)
        tables[key]={c:[row[ord(c)-65] for row in block] for c in cols}
    return tables

def extract():
    import fitz
    data={"hashes":{f:hashlib.sha256((CACHE/f).read_bytes()).hexdigest() for f in URLS},
          "annual":{}, "q1":{}, "bank":workbooks()}
    docs={y:fitz.open(CACHE/f"rt3{y}.pdf") for y in [24,25,26]}
    for table,page in PAGES.items():
        key=str(table)
        data["annual"][key]={}
        for year in YEARS:
            y=issue(table,year)
            p=docs[y][page-1-(2 if y==25 else 0)]
            data["annual"][key][str(year)] = transport(p,table,year)
        if table in (8,9,10,14,19,20,25,27,33):
            data["q1"][key]={str(y):transport(docs[26][page-1],table,y,True) for y in [2025,2026]}
    for d in docs.values():
        d.close()
    with fitz.open(CACHE/"oda.pdf") as pdf:
        text=" ".join(pdf[26].get_text().split())
        data["aid"]={}
        for year in range(2021,2025):
            match = re.search(fr"{year} ((?:\d+\.\d+ ){{5}}){year}",text)
            data["aid"][str(year)] = list(map(float,match[1].split()))
    return data

if __name__=="__main__":
    fetch()
    out=CACHE/"candidate.json"
    out.write_text(json.dumps(extract(),indent=1,allow_nan=False)+"\n",encoding="utf8")
    print("Compare cache/candidate.json with facts.json before accepting new observations.")
