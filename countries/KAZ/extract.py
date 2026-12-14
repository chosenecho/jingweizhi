"""Audit selected public aggregates using the original government publications."""
from pathlib import Path
import re
import argparse
import json
import hashlib
ROOT=Path(__file__).resolve().parent


def compact(folder):
    import fitz

    doc=fitz.open(folder/"year.pdf")
    def cells(n):
        rows={}
        for x,y,x1,_,s,*_ in sorted(doc[n-1].get_text("words"),key=lambda w:w[0]):
            h=next((a for a in rows if abs(a-y)<2.4),y)
            rows.setdefault(h,[]).append((x,x1,s))
        for h in sorted(rows):
            last=-100
            a=[]
            for x,x1,t in rows[h]:
                if x-last>5:a.append(t)
                else:a[-1]+=" "+t
                last=x1
            yield a

    data={}
    def num(t):
        s=re.sub(r'\d\)$','',t.replace(' ','').replace(',','.'))
        return float(s) if '.' in s else int(s)
    for pg,ids in {
        8:[46,48,49,52],9:[11,12,15,17,19,20,23,24,25,27,28,31,39,40],
        29:[11,13,*range(15,25),25,27,28,31,32,33,34],30:[8,10],
        72:[4,6,7,10,14,15,16,18,19,20,23],
        81:[34,35,37,38,39,40,41],
        107:[12,13,22,23,24,26,27,31,32,34,36,37,38,39,40,44,45,48],
        109:[25,31,32,33,35],131:[6,7,8,9,10,11,12,13,14,15,18,27,28,34],
        133:[5,6,7,9,33,*range(35,42),*range(43,49)],
        134:[18,20,21,22,23,24,25,28,30,32,33,34,35,36,37,40],
        198:[22,23,25,26,31,33,34,37],255:[6,8,10,12,15],256:[28,30,32,33,35,37,38,40,42]
    }.items():
        a=list(cells(pg))
        for i in ids:
            if len(a[i]) not in [6,11]:raise ValueError((pg,i,a[i]))
            data[f"{pg}.{i}"]=list(map(num,a[i][-5:]))
    a=list(cells(78))
    for i in range(3):data[f"m{i}"]=list(map(num,a[7][1+i::3]+a[40][1+i::3]))
    doc.close()
    doc=fitz.open(folder/"env.pdf")
    for pg,label,prefix in [(60,"dis","Республика Казахстан"),(61,"allot","Всего выделено"),
        (62,"local","Республика Казахстан"),(135,"power","Республика Казахстан"),
        (136,"ren","гидроэлектростанций"),(136,"small","учета крупных"),
        (136,"wind","ветровые электростанции")]:
        a=next(l for l in cells(pg) if l[0].startswith(prefix) and (label!="ren" or "всего" not in l[0]))
        if len(a)!=6:raise ValueError((pg,label,a))
        data[label]=list(map(num,a[1:]))
    doc.close()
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
    frozen=json.loads(path.read_bytes())
    pdf_cells={k:v for k,v in frozen.items() if not k.startswith('oct_')}
    if pdf_cells!=d:raise ValueError("Source cells differ")
    print(len(d),"cell groups match")


