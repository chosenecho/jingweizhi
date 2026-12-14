"""Audit selected public aggregates using the original government publications."""
from pathlib import Path
import re
import argparse
import json
import hashlib
ROOT=Path(__file__).resolve().parent


def compact(folder):
    import fitz
    def lines(key,n):
        rows={}
        with fitz.open(folder/(key+".pdf")) as doc:
            for x,y,_,__,s,*_ in sorted(doc[n-1].get_text('words'),key=lambda w:w[0]):
                height=next((a for a in rows if abs(a-y)<2.3),y)
                rows.setdefault(height,[]).append(s)
        return [' '.join(rows[h]) for h in sorted(rows)]
    data={}

    def val(x):
        return int(x.rstrip(")").replace("(","-").replace(",",""))
    def tail(l,n=5):
        return [val(x) for x in l.split()[-n:]]
    def take(seq,pre):
        return next(l for l in seq if l.startswith(pre))
    g=lines("gd",19)
    for i in [1,2,3,5,6,7,9,10,12,15,16,17,*range(18,46),47,48]:
        data[f"g{i}"]=tail(take(g,str(i)+" "))
    for i,k in enumerate(["Agriculture,","Industries","Services","Equals Gross Value","(+) Taxes","(-) Subsidies","Equals Gross Domestic"]):
        data[f"z{i}"]=tail(take(g,k))
    data["pop"]=[val(x) for x in take(lines("gd",4),"K. Mid Year").split()[-10::2]]
    for j in [1,2]:
        a=[l for l in lines("ed",j+1) if len(re.findall(r'\d,\d\d\d',l))>=8]
        if len(a)!=17:raise ValueError([l[:20] for l in a])
        for i,l in enumerate(a):
            if i==16:
                if j==2 and tail(l)!=data['z6']:raise ValueError(l)
            data[f"e{j}_{i}"]=tail(l)
    for i in [1,4,5,6,7,8,9,10]:
        data[f"c{i}"]=tail(next(l for l in lines("cv",1) if l.startswith(str(i)+" ") and len(l.split())>11))
    for k,keys in {"rail":["Goods Conveyed"],"health":["Hospitals (1)","Beds ","Doctors ","Nurses "],
                   "en":["Installed capacity (MW)","Units generated (GWh)"],
                   "tele":["Fixed access services","Cellular phones (No."],"carg":["Total cargo handled"]}.items():
        for i,key in enumerate(keys):
            data[f"{k}{i}"]=tail(next(l for l in lines(k,1) if key in l and 'Table ' not in l).replace("(b)",""),4)
    for k in ["b2022","b2023","b2024","bud"]:
        total=sum(tail(next(l for l in lines(k,1) if "Ministry of Defence " in l),2))
        if k=="b2022":
            if total!=373046:raise ValueError(k)
        else:data[k]=total
    q=" ".join(lines('q2',1))
    for n in ["3,029,816","2,908,570","4.2","2.3","7.3","2.7"]:
        if n not in q:raise ValueError(n)
    return data


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--init",action="store_true")
    args=parser.parse_args()
    if (ROOT/"sources.json").exists():
        for s in json.loads((ROOT/"sources.json").read_bytes()):
            if s["sha256"]:
                f=args.folder/(s["id"]+"."+"pdf")
                if hashlib.sha256(f.read_bytes()).hexdigest()!=s["sha256"]:
                    raise ValueError(("Review changed source",s["id"]))
    d=compact(args.folder)
    path=ROOT/"values.json"
    if args.init:
        with path.open("xb") as fp:fp.write((json.dumps(d,indent=2,ensure_ascii=False)+"\n").encode())
    if json.loads(path.read_bytes())!=d:raise ValueError("Source cells differ")
    print(len(d),"cell groups match")


