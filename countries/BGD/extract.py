"""Audit selected public aggregates using the original government publications."""
from pathlib import Path
import re
import argparse
import json
import hashlib
ROOT=Path(__file__).resolve().parent


def compact(folder):
    import fitz
    import openpyxl
    def lines(key,n):
        rows={}
        with fitz.open(folder/(key+".pdf")) as doc:
            for x,y,_,__,s,*_ in sorted(doc[n-1].get_text('words'),key=lambda w:w[0]):
                height=next((a for a in rows if abs(a-y)<2.3),y)
                rows.setdefault(height,[]).append(s)
        return [' '.join(rows[h]) for h in sorted(rows)]
    data={}
    def read(k,sheet=0):
        f=openpyxl.load_workbook(folder/(k+".xlsx"),read_only=True,data_only=True)
        a=list(f.worksheets[sheet].values)
        f.close()
        return a

    from openpyxl.utils import column_index_from_string
    def num(x):
        a=float(str(x).replace(",","").strip())
        return int(a) if a.is_integer() else round(a,4)
    nag=read("nag")
    for r in [47,48,49,51,*range(53,59),*range(61,81),88,89,*range(92,95),*range(96,107),108,109,110,111,112,113,114]:
        data[f'n{r}']=[num(c) for c in nag[r-1][6:12]]
    for s,cols,rows in [
      (10,'BC BD BE BF BG BH BK BM BR BS'.split(),[15,16,17,18,19,32]),
      (11,'BCDEFGHIJKLMN',range(17,43,5)),(12,'BCDEI',range(25,51,5)),
      (14,'BCDEFGHIJKLMPQRSVWXY',range(33,38)),(15,'BCHI',range(16,21)),
      (22,'R',range(50,61,2)),(32,'BC',[15,16,17,18,19,32,49])]:
        a=read('et',s)
        for c in cols:data[str(s)+c]=[num(a[i-1][column_index_from_string(c)-1]) for i in rows]
    for pg,cols in [(60,[3,6,9]),(71,[3])]:
        table=[l.split() for l in lines('train',pg) if re.match('202[0-3]-202[1-4] ',l)]
        if len(table)!=4:raise ValueError(table)
        for c in cols:data[f"r{pg}_{c}"]=[num(row[c]) for row in table]
    for pg,prefix in [(14,"Public Services|Defence Services|Education and Technology|Health|Social Security & Welfare|Housing"),
                       (15,"Agriculture|Transport & Communication|Roads Transport and Highways|Ministry of Railways|Ministry of Shipping|Ministry of Civil Aviation|Posts & Telecommunication|Bridges Division|Interest")]:
        for k in prefix.split("|"):
            totals=[]
            for n in [pg,pg+2] if k!="Interest" else [pg]:
                a=lines("fy25",n)
                i=next(i for i,l in enumerate(a) if re.match(k+r'(\s*\d|$)',l))
                vals=(a[i][len(k):].strip() or a[i+1]).split()
                if len(vals)!=15:raise ValueError(vals)
                totals.append([num(c) for c in vals[2::3]])
            data[k]=[sum(v) for v in zip(*totals)]
    for n,cat in [(15,'Operating'),(17,'Development')]:
        data[cat]=[num(c) for c in next(l for l in lines("fy25",n) if l.startswith("Total "+cat)).split()[-15:][2::3]]
    for yr,k in [(23,"early"),(24,"fy24"),(25,"fy25")]:
        row=next(l for l in lines(k,6) if l.startswith('Defence Services (Defe'))
        if [num(row.split()[-6]),num(row.split()[-3])]!=data['Defence Services'][yr-22:yr-20]:raise ValueError(row)
    for pg,prefix,count in [(12,'Total',3),(24,'Safely Managed|Improved Toilet|Open Defection|Having Both',3),
        (58,'Total Generation Capacity|Total Generation (MkWh)|Total Consumption (MkWh)|Production (BCF)|Total Consumption (BCF)|Power Import|Natural Gas|Hydro|Renewables',3),
        (59,'Domestic Service|Agriculture|Industrial Service|Commercial Service|Others',3),
        (62,'Coaches|Freight Wagons|Route (Kilometers)|Passengers carried|Cargo carried|Total',3),
        (63,'Total',3),(63,'Mobile Subscribers|Internet Subscribers|Computer|Internet |Mobile phone|Electricity connection',2),
        (68,'Coastal forests/Mangrove|Hectare',2)]:
        a=lines("pock",pg)
        for k in prefix.split('|'):
            row=next(l for l in a if l.startswith(k) and (k!="Internet " or l[9].isdigit()))
            data[str(pg)+k.strip()]=list(map(num,row.split()[-count:]))
    for yr in range(2021,2026):
        v=next(l for l in lines('pock',62) if l.startswith(str(yr)))
        data[str(yr)]=list(map(num,v.split()[1:]))
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--init",action="store_true")
    args=parser.parse_args()
    if (ROOT/"sources.json").exists():
        for s in json.loads((ROOT/"sources.json").read_bytes()):
            if s["sha256"]:
                f=args.folder/(s["id"]+"."+s["url"].split(".")[-1])
                if hashlib.sha256(f.read_bytes()).hexdigest()!=s["sha256"]:
                    raise ValueError(("Review changed source",s["id"]))
    d=compact(args.folder)
    path=ROOT/"values.json"
    if args.init:
        with path.open("xb") as fp:fp.write((json.dumps(d,indent=2,ensure_ascii=False)+"\n").encode())
    if json.loads(path.read_bytes())!=d:raise ValueError("Source cells differ")
    print(len(d),"cell groups match")


