"""Recheck selected, public Thai table cells against locally archived originals."""
import argparse
import io
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
CACHE=ROOT/"cache"
EP={2:[13],24:list(range(1,10)),45:[13],47:[13],101:[1,2,3,4],104:[1,2,3,4,5]}
BOT={638:[1,2,3,5,7,9,12,13,14,15,16,29,30,32,34],875:[1],949:[2,3,4,6,7,8,9,10,11,12],
     973:list(range(1,12)),978:[1,2,3,4,5,6,7,12,24,26,27,43,51,52,53,54,57,70,77,80,87,89,90]}
GDP={"1":[2,3,4,5,6,7,8,9,10,11,13,14],"3":[2,5,6,7,10,11,12,13,14,15,16,27,28],
     "4":[2,7,10,13,14,15,29],"4.1":[2,7,10,13,14,15,26]}


def number(x):
    n=round(float(str(x).replace(",","").strip()),3)
    return int(n) if n.is_integer() else n


def compact(bot_dir):
    # Optional original-workbook audit only. Offline builds need neither library.
    sys.path.append(str(ROOT.parents[1]/".deps"))
    import xlrd
    import openpyxl
    data={}
    for key,idx in BOT.items():
        raw=(bot_dir/f"{key}.rows").read_text(encoding="utf8").splitlines()
        if raw[0].replace(" p","")!="||2025|2024|2023|2022|2021":
            raise ValueError((key,"Expected five published annual columns"))
        label="bot"+str(key)
        data[label]={}
        for ln in raw[1:]:
            columns=ln.split("|")
            if not columns[0].isdigit() or int(columns[0]) not in idx:
                continue
            if len(columns)!=7:
                raise ValueError((key,columns[0]))
            data[label][columns[0]]=[" ".join(columns[1].split()),list(map(number,columns[2:]))[::-1]]
        if len(data[label])!=len(idx):
            raise ValueError(label)
    for key,idx in EP.items():
        b=xlrd.open_workbook(str(CACHE/f"e{key}.xls"))
        tab=b.sheet_by_index(0)
        label=f"e{key}"
        start={2:5,24:9,45:40,47:40,101:10,104:10}[key]
        years=[int(float(tab.cell_value(start+j,0))) for j in range(5)]
        if years!=list(range(2021,2026)):
            raise ValueError((key,"Unexpected dates"))
        data[label]={str(c):[tab.name+" · "+chr(c+65)+f"{start+1}:{chr(c+65)}{start+5}",
                            [number(tab.cell_value(start+j,c)) for j in range(5)]] for c in idx}
        if key in (2,24,104):
            for line in range(start+5,start+9):
                y=str(tab.cell_value(line,0)).replace(" ","")
                if y in ("2025(9MTHS)","2026(9MTHS)"):
                    data[label][y[:4]]=[tab.name+" · "+chr(idx[-1]+65)+str(line+1),number(tab.cell_value(line,idx[-1]))]
    book=openpyxl.load_workbook(io.BytesIO((CACHE/"qgdp.xls").read_bytes()),read_only=True,data_only=True)
    for tab_no,columns in GDP.items():
        table=list(book["Table "+tab_no].values)
        if [table[i][0] for i in range(145,170,5)]!=["2021r","2022r","2023r","2024p","2025p1"]:
            raise ValueError("Review national-account year keys")
        name="g"+tab_no
        data[name]={}
        for c in columns:
            label=" ".join(table[4][c-1].split())
            data[name][str(c)]=[label,[number(table[i][c-1]) for i in range(145,170,5)]]
            if tab_no=="4.1":
                if not all(str(table[i][0]).startswith("Q3") for i in range(148,174,5)):
                    raise ValueError("Review Q3 columns")
                data[name]["q"+str(c)]=[label,[number(table[i][c-1]) for i in range(148,174,5)]]
    return data


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bot_dir",type=Path,help="Path to the five annual BOT data extracts")
    p.add_argument("--init",action="store_true",help="Create missing values.json from local originals")
    args=p.parse_args()
    data=compact(args.bot_dir)
    path=ROOT/"values.json"
    if args.init:
        with path.open("xb") as fp:
            fp.write((json.dumps(data,indent=2,ensure_ascii=False)+"\n").encode())
    if json.loads(path.read_bytes())!=data:
        raise ValueError("Selected source cells differ")
    print(len(data),"extracted table blocks matched")

