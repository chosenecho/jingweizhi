"""Check yearbook observations against the two Vietnamese statistical PDFs."""
from pathlib import Path
import argparse
import re
import hashlib
import json

ROOT=Path(__file__).resolve().parent
# Within each page use the first block of actual annual levels, not the subsequent index.
VERTICAL={104:(5,1),119:(3,3),129:(5,2),151:(5,1),155:(4,1),230:(5,1),231:(5,2),244:(4,1),327:(3,1),
          570:(8,1),635:(4,1),649:(3,1),796:(5,1),797:(5,1),808:(6,1),809:(6,1),828:(3,1),829:(3,1)}
# Each pair of row offsets points to pages in different editions. Indexing starts from zero.
PAIR={
    (294,311):([8,9,19,21,22,25,26],None),
    (295,312):([16,19,26,28,32],[15,18,25,27,31]),
    (303,320):([9,11,13,15],None),
    (306,323):([30,35,37,39],[25,30,32,34]),
    (307,324):([29,31,35,37],[23,25,29,31]),
    (257,267):([8,11,13,14],None),
    (694,731):([9,12,14],None),
    (704,741):([9,11,13],None),
    (712,749):([7,8,11,16,17,20],None),
    (988,1108):([7,9,13,15,19,23],None),
}


def lines(pg):
    rows={}
    for x,y,_,__,s,*_ in sorted(pg.get_text("words"),key=lambda w:w[0]):
        key=next((a for a in rows if abs(y-a)<2.3),y)
        rows.setdefault(key,[]).append(s)
    return [" ".join(rows[k]) for k in sorted(rows)]


def tail(l,n):
    return [float(t.replace(",",".")) if "," in t else int(t) for t in l.split()[-n:]]


def compact(folder):
    import fitz
    out={}
    with fitz.open(folder/"book.pdf") as b,fitz.open(folder/"prior.pdf") as p:
        for page,(width,count) in VERTICAL.items():
            rows=lines(b[page-1])
            data=[]
            for i in range(count):
                block=[]
                for year in range(2021,2026):
                    selected=[l for l in rows if re.match(r"^(?:.*?(?:Prel\.|Est\.) )?"+str(year)+r" -?\d",l)]
                    block.append(tail(selected[i],width))
                data.append([list(a) for a in zip(*block,strict=True)])
            out[str(page)]={"table":rows[0],"v":data}
        for (new,old),(i,j) in PAIR.items():
            n=lines(b[new-1])
            o=lines(p[old-1])
            if "2020 2022 2023 2024" not in " ".join(n[:10]) or "2020 2021 2022 2023" not in " ".join(o[:10]):
                raise ValueError((new,old,"edition"))
            data=[tail(o[y],5)[1:2]+tail(n[x],5)[1:] for x,y in zip(i,j or i,strict=True)]
            out[str(new)]={"table":n[0],"previous":o[0].split()[0],"previous_page":old,"v":[data]}
    return out


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--init",action="store_true")
    args=parser.parse_args()
    for s in json.loads((ROOT/"sources.json").read_bytes()):
        if s["id"] in ("book","prior"):
            if hashlib.sha256((args.folder/(s["id"]+".pdf")).read_bytes()).hexdigest()!=s["sha256"]:
                raise ValueError("Different edition. Please recheck row offsets.")
    data=compact(args.folder)
    dst=ROOT/"values.json"
    if args.init:
        with dst.open("xb") as fp:
            fp.write((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())
    if json.loads(dst.read_bytes())!=data:
        raise ValueError("Source observations differ")
    print(len(data),"table blocks matched")

