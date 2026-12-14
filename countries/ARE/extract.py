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
    for y in range(21,27):
        k=f"g{y}"
        codes="1 11 12 14 2 21 22 23 24 25 26 27 28 GOB NOB 31 311 312 314 2M NLB".split() if y<26 else "1 11 2 31 2M NLB".split()
        if y<=23:
            rows=lines(k,1)
            d={c:float(next(l for l in rows if l.startswith(c+" ")).split()[-1].replace(",","").replace("(","-").rstrip(")")) for c in codes}
        else:
            tab=read(k,1)
            d={c:round(float(next(l for l in tab if str(l[0])==c)[6 if y<26 else 4]),3) for c in codes}
        data[k]=d
    for y,pg in [(21,173),(22,170),(23,168),(24,170)]:
        rows=lines(f"a{y}",pg)
        vals=[int(l.split()[1].replace(",","")) for l in rows if re.match(r"^\d{1,3}\.\d% [\d,]+ [\d,]+ ",l)]
        if len(vals)!=11 or sum(vals[:10])!=vals[-1]:
            raise ValueError((y,vals))
        data[f"a{y}"]=[x/1e6 for x in vals]
    rows=lines("f26",23)
    vals=[list(map(lambda t:int(t.replace(",","")),l.split()[-3:])) for l in rows if re.match(r"^\d{1,2} .*[\d,]+ [\d,]+ [\d,]+$",l) or re.match(r"^61,792 ",l)]
    if len(vals)<11:raise ValueError(vals)
    if any(abs(x[0]-y)>.51 for x,y in zip(vals,data["a24"])):raise ValueError(vals)
    data["f26"]=[v[1:] for v in vals[:11]]
    for j in [0,1]:
        if abs(sum(row[j] for row in data["f26"][:10])-data["f26"][10][j])>3:raise ValueError(vals)
    text=lines("cred",37)
    credit=[]
    for l in text:
        v=re.findall(r'(?<![\d,.])\d{1,3}(?:,\d{3})+(?![\d,.])',l)
        if len(v)==13:credit.append([int(v[i].replace(',','')) for i in (1,4,8,12)])
    if len(credit)!=25:raise ValueError((len(credit),credit))
    x=read("bullet",25)
    for i,vals in zip(list(range(8,32))+[33],credit):
        data[f"credit{i}"]=vals+[round(x[i-1][c],3) for c in (5,8)]
    x=read("sound")
    for i in (5,8,17,20,23,38):
        data[f"sound{i}"]=[round(x[i-1][c-1],3) for c in (14,18,22,26,30,33)]
    x=read("bank")
    for i in (5,8,9,10,11,12):
        seq=[]
        for y in range(21,27):
            a=32+14*(y-21)
            rr=x[a:a+(10 if y==26 else 12)]
            if len(rr)!=(10 if y==26 else 12):raise ValueError(y)
            if y<26 and abs(sum(r[i-1] for r in rr)-x[a+12][i-1])>.03:raise ValueError((i,y))
            seq.append(round(sum(r[i-1] for r in rr)/(1 if i==9 else 1e9),3))
        data[f"bank{i}"]=seq
    for y,page in zip(range(21,26),(56,59,59,60,59)):
        for step in (0,2,5):
            raw=lines(f"ins{y}",page+step)
            values=[]
            for rex in ("^Marine","^Motor","^Engineering","^Total .+Property","^Total .+Health","^Total .+Insurance of Persons","^Total .+All Types"):
                line=next((l for l in raw if re.search(rex,l,re.I)),None)
                if not line:raise ValueError((y,step,rex,[l[:36] for l in raw if "Total" in l.title()]))
                rr=[int(t.replace(",","").strip("()")) for t in re.findall(r"\(?[\d,]+\)?",line) if re.search(r"\d",t)]
                if abs(rr[0]-rr[1]-rr[2])>1:raise ValueError((y,step,line[:75]))
                values.append(rr[2])
            if abs(sum(values[3:6])-values[6])>2:raise ValueError((y,step,values))
            data[f"ins{y}_{step}"]=values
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
