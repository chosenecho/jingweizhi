"""Compare selected Economic Survey 2025-26 observations to local official PDFs."""
from pathlib import Path
from decimal import Decimal
import argparse
import json
import re

ROOT=Path(__file__).resolve().parent


def table(pdf,rotate=False):
    import fitz
    lines=[]
    with fitz.open(pdf) as doc:
        for page in doc:
            rows={}
            for x,y,_,bottom,s,*_ in sorted(page.get_text("words"),key=lambda t:-t[3] if rotate else t[0]):
                axis=x if rotate else y
                key=next((i for i in rows if abs(i-axis)<2.3),axis)
                rows.setdefault(key,[]).append(s)
            lines.extend(" ".join(rows[k]) for k in sorted(rows))
    return lines


def compact(directory):
    def read(id,rotate=False):
        return table(directory/("t"+id+".pdf"),rotate)
    def nums(row):
        return [float(n) if "." in n else int(n) for n in re.findall(r"(?<!\S)-?\d+(?:\.\d+)?(?=\s|$|[*$])",row)]
    def pick(lines,name):
        return next(x for x in lines if x.startswith(name))
    out={}
    for key in ("1.15","1.16","1.17"):
        rows=read(key)
        labels=["Foodgrains","Cereals","Nutri","Pulses","Rice","Wheat","Maize","Oilseeds","Groundnut","Rapeseed","Sugarcane"]
        out[key]={}
        for lb in labels:
            a=nums(pick(rows,lb))
            if len(a)!=10: raise ValueError((key,lb,a))
            out[key][lb]=a[-5:]
    for key in ("1.23","1.25a","1.25b","6.1b","7.1b"):
        rows=read(key)
        for i,sub in enumerate([rows] if key!="7.1b" else [rows[:rows.index("B. Utilization")],rows[rows.index("B. Utilization"):]]):
            data=[nums(pick(sub,f"{y}-{str(y+1)[2:]}")) for y in range(2020,2025)]
            out[key+("-AB"[i+1] if key=="7.1b" else "")]=[list(row) for row in zip(*data,strict=True)]
    rows=read("1.26")
    out["1.26"]=[nums(x)[:5] for x in rows if x.startswith(("Electrified ","Total ","Revenue Earning ","4. ","5. ","7. ","8. ","9. ","10. "))]
    rows=read("1.29",True)
    out["1.29"]=[nums(x)[-6:-1] for x in rows if x.startswith(("2. Revenue","3. Number","Total at Indian"))]
    rows=read("1.31")
    out["1.31"]={}
    for part in ["Mining","Manufacturing","Electricity","General Index","Primary goods","Capital goods","Intermediate","Infrastructure/","Consumer durables","Consumer non-durables"]+[str(k) for k in (10,13,14,21,24,26,27,28,29)]:
        a=nums(pick(rows,part+" " if part.isdigit() else part))
        out["1.31"][part]=a[-5:]
    rows=read("2.3",True)
    out["2.3"]=[nums(x)[-5:] for x in rows if len(nums(x))>=8]
    rows=read("9.2",True)
    m={}
    for line in rows:
        if re.match(r"^[A-Z][a-z]{2}-\d\d ",line):
            ident=line.split()[0]
            if ident in m: raise ValueError(ident)
            a=nums(line)
            m[ident]=a[0] if ident=="Dec-25" else a[1]
    names="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
    out["9.2"]=[float(sum(Decimal(str(m[f"{month}-{y}"])) for month in names)) for y in range(21,26)]
    return out


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("pdf_dir",type=Path)
    p.add_argument("--init",action="store_true",help="Create missing values.json from selected cells")
    args=p.parse_args()
    data=compact(args.pdf_dir)
    path=ROOT/"values.json"
    if args.init:
        with path.open("xb") as fp:
            fp.write((json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())
    if json.loads(path.read_bytes())!=data:
        raise ValueError("Selected source cells differ")
    print(len(data),"extracted table blocks matched")
