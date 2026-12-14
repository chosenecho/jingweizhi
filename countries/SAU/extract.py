"""Optional, reproducible audit of selected GASTAT and Ministry of Finance cells."""
from pathlib import Path
import hashlib
import argparse
import re
import json
import sys
ROOT=Path(__file__).resolve().parent

def compact(folder):
    import openpyxl
    import fitz
    sys.path.append(str(ROOT.parents[1]/".deps"))
    import xlrd
    data={}
    books={}
    def pages(k):
        if k not in books:
            books[k]=openpyxl.load_workbook(folder/(k+".xlsx"),data_only=True,read_only=True)
        return books[k].worksheets
    def put(k,sheet,ref,*vals):
        data["|".join((k,str(sheet).strip(),ref))]=[round(v,3) for v in vals]
    def table(k,n):
        sheet=pages(k)[n]
        values=list(sheet.iter_rows(max_row=min(sheet.max_row,125),max_col=min(sheet.max_column,68),values_only=True))
        def read(cell):
            col,row=openpyxl.utils.cell.coordinate_from_string(cell)
            return values[row-1][openpyxl.utils.column_index_from_string(col)-1]
        def add(cells,total=False):
            for cell in cells:
                bounds=cell.split(':')
                rr=[read(c.coordinate) for group in sheet[cell] for c in group] if len(bounds)==2 else [read(c) for c in cell.split('+')]
                if total or '+' in cell: rr=[sum(rr)]
                put(k,sheet.title,cell,*rr)
        return add
    for n,coords in [
        (5,["F%d:J%d"%(a,a) for a in [5,6,7,8,9,15,16,17,24,25,26,27,29,39,41,42,43,44,45,46,50,54,55,56,57,58,60,63,67,68,70,93,95,109,110,111]]),
        (11,["G%d:K%d"%(a,a) for a in [5,6,7,8,9,10,11,14,15,16,17,18,19]])]:
        table("gdp2",n)(coords)
    for n in (6,7,8,11):
        sheet=pages("gdp1")[13]
        seq=[f"{openpyxl.utils.get_column_letter(c)}{n}" for c in range(45,66,4)]
        put("gdp1",sheet.title,",".join(seq),*(sheet[c].value for c in seq))
    table("env1",4)(["N7:Q7"])
    table("env1",33)(["Q7:T7","Q8:T8"])
    for i in (40,41):table("clim1",i)(["D7:F7","D8:F8"])
    table("rails1",1)(["G14:K14","J13:K13"]+[f"{c}7+{c}8+{c}9" for c in "GHIJK"])
    for n,cells in [(5,["C7:C11","D7:D11"]),(39,["B14:B18","C14:C18"]),(45,["B10:B14"]),(67,[f"G{j}:K{j}" for j in range(7,11)])]:
        table("road1",n)(cells)
    table("solar1",1)(["D14:D18"])
    table("air1",34)(["C7:C11"])
    table("air1",40)(["D8:H8"])
    table("air1",1)(["G12","L12","H12+I12","J12+K12"])
    table("air3",1)(["D40+F40+H40+J40"])
    table("air4",1)(["D41+H41+L41+P41"])
    old=xlrd.open_workbook(str(folder/"air5.xlsx")).sheet_by_index(1)
    put("air5",old.name,"D39+H39+L39+P39",sum(old.cell_value(38,c) for c in [3,7,11,15]))
    for k,n,ref in [("sea1",8,"B18"),("sea2",8,"B19"),("sea3",8,"D14:M14"),("sea4",4,"C14:L14"),("sea5",5,"C14:L14")]:
        table(k,n)([ref],True)
    table("sea1",4)(["D18"])
    for n in (2,3,6,7,8,9,10,22):
        table("oil1",n)(["C17:C21" if n==3 else "O17:O21"])
    table("ag1",1)([f"D{j}:F{j}" for j in range(5,13)])
    table("pop1",0)(["J21","S21","D21","G21","M21","P21"])
    table("health1",1)(["D6","D7","D8"])
    for k in ("dig1","dig2"):
        for n in (1,6):table(k,n)(["C21"])
    for n in range(1,5):table("fdi1",n)(["I24:M24" if n==1 else "H24:L24"])
    for book in books.values():book.close()
    for y in range(21,27):
        k=f"fy{y}"
        from collections import defaultdict
        with fitz.open(folder/(k+".pdf")) as doc:
            seq=[]
            for page in (8 if y==23 else 7,14 if y==23 else 13):
                lines=defaultdict(list)
                for x,t,_,__,s,*_ in sorted(doc[page-1].get_text("words"),key=lambda w:w[0]):
                    key=next((a for a in lines if abs(t-a)<2.3),t)
                    lines[key].append(s)
                rows=[" ".join(lines[i]).replace("‎","") for i in sorted(lines)]
                if page<10:
                    for prefix in ("Oil Revenues ","Non-oil Revenues ","Total "):
                        line=next(l for l in rows if l.startswith(prefix) and re.search(r",\d{3}$",l))
                        seq.append(int(line.split()[-1].replace(",","")))
                else:
                    pairs=[re.findall(r"\d{1,3},\d{3}(?:,\d{3})?",l) for l in rows]
                    pairs=[p for p in pairs if len(p)>=2]
                    if len(pairs)!=10:raise ValueError((k,pairs))
                    seq.extend(int(p[1].replace(",","")) for i,p in enumerate(pairs) if y!=26 or i==9)
        put(k,"PDF","actual",*seq)
    return data

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("--init",action="store_true")
    args=parser.parse_args()
    for s in json.loads((ROOT/"sources.json").read_bytes()):
        if s["sha256"]:
            f=args.folder/(s["id"]+(".pdf" if s["id"].startswith("fy") else ".xlsx"))
            if hashlib.sha256(f.read_bytes()).hexdigest()!=s["sha256"]:
                raise ValueError(("Review changed source",s["id"]))
    d=compact(args.folder)
    path=ROOT/"values.json"
    if args.init:
        with path.open("xb") as fp:fp.write((json.dumps(d,indent=2,ensure_ascii=False)+"\n").encode())
    if json.loads(path.read_bytes())!=d:raise ValueError("Source cells differ")
    print(len(d),"cell groups match")


