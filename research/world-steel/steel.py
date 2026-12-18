"""Replay restricted local copies of World Steel in Figures 2022–2026. Never publish."""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path

from bs4 import BeautifulSoup
import pymupdf

ROOT = Path("work/phase10-steel")
EVIDENCE = ROOT / "evidence"
WWW = "https://worldsteel.org"
TERMS = WWW + "/global/terms-of-use/"
RULE = "仅限本机核对，来源权利待核准，不得外发、公开或再分发"
PIN = {
    "2022.pdf": "57da6024d732bb8b8a3ccae7a28c64eecc3009dabbf61feefa6a3ee54db3cf49",
    "2023.pdf": "022ae29f5a68903cc0a07cc92cdcbad3d4aa9acd27e6336fb21b2279a40be6df",
    "2024.html": "7e3b711a320d96138c00733ce7bd2149da1ff3a06076597d8bb1d6157ab2f53a",
    "2025.html": "ccfee3eef13de0393ee93ba0f0751ece78aef13f8bfbc66218abc29e6a69fe1a",
    "2026.html": "c70ecdf654527d4331010d80f7ef6b10571c052045094d5fd14a97a62ae99ed1",
    "terms.html": "30ed8591c4fef3fa3a207b4c454f975154e2af797a8b9df40b2f29335ae06b58",
}


def url(edition):
    if edition in (2022, 2023):
        return WWW + f"/wp-content/uploads/World-Steel-in-Figures-{edition}-{1 if edition == 2022 else 4}.pdf"
    return WWW + f"/data/world-steel-in-figures/world-steel-in-figures-{edition}/"


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read_table(edition, path):
    expected = ["Country", str(edition-1), str(edition-2)]
    if edition < 2024:
        with pymupdf.open(path) as doc:
            page = doc[4]
            rect = page.rect
            cells = [x.strip() for x in page.get_text(
                "text", clip=pymupdf.Rect(rect.width/2, 0, rect.width, rect.height)).splitlines()]
        require("million tonnes, crude steel production" in cells and "(e) = estimate" in cells, edition)
        header = cells.index("Country")
        require(cells[header:header+7] == expected + ["Rank","Tonnage"]*2, edition)
        cells = cells[header+7:cells.index("Others")]
        rows = [cells[i:i+5] for i in range(0,len(cells),5)]
    else:
        soup = BeautifulSoup(path.read_bytes(), "html.parser")
        table, = [t for t in soup.find_all("table") if t.get_text(" ",strip=True).startswith(
            " ".join(expected + ["Rank","Tonnage"]*2))]
        require("estimate" in table.find_next("p").get_text().lower(), edition)
        rows = [[c.get_text(" ",strip=True) for c in row.find_all("td")] for row in table.find_all("tr")][2:]
        require([r[0] for r in rows[-2:]] == ["Others","World"], edition)
        rows = rows[:-2]
    require(len(rows)==50 and len({r[0] for r in rows})==50, edition)
    return rows


def encoded(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode()


def parse(file):
    return json.loads((Path("work/phase9-world/site")/file).read_text("utf-8").split("=",1)[1].strip().rstrip(";"))


def build():
    for file, sha in PIN.items():
        require(hashlib.sha256((EVIDENCE/file).read_bytes()).hexdigest()==sha, file)
    atlas = parse("strength-data.js")
    entities = parse("nations.js")["ent"]
    names = {entities[iso][1]: iso for iso in atlas["countries"]}
    names.update({"Viet Nam":"VNM", "Turkey":"TUR"})
    observed, corrections, sources = {}, [], []
    for ed in range(2022,2027):
        file = f"{ed}.pdf" if ed<2024 else f"{ed}.html"
        sources.append(dict(edition=ed, url=url(ed), sha256=PIN[file], file=file,
                            location="Major steel-producing countries"+(" · printed p.9" if ed<2024 else "")))
        found = set()
        for i, (name, r1, v1, r2, v2) in enumerate(read_table(ed,EVIDENCE/file),1):
            require(int(r1)==i and int(r2)>0,(ed,name,r1,r2))
            est = name.endswith((" e"," (e)"))
            label = name.removesuffix(" e").removesuffix(" (e)").strip()
            if label in ("China","Taiwan, China"):
                continue
            iso = names[label]
            require(iso not in found and iso in atlas["countries"], (ed,iso))
            found.add(iso)
            for year, tonnage in ((ed-1,v1),(ed-2,v2)):
                if year<2021:
                    continue
                v = float("".join(tonnage.split()))
                require(0 < v < 1000,(ed,iso,v))
                key=(iso,year)
                if key in observed and observed[key][0]!=v:
                    corrections.append(dict(iso=iso,year=year,old=observed[key][0],new=v,edition=ed))
                observed[key]=(v,ed,est,file)
        require(len(found)==48, ed)
    values=[]
    for (iso,year),(v,edition,estimated,file) in sorted(observed.items()):
        state="原表国家行标 e（估计）" if estimated else "原表国家行未标 e"
        note=f"World Steel in Figures {edition}，{year} 列。{state}。{url(edition)} SHA256 {PIN[file]}。{RULE}。"
        values.append([iso,year,v,note])
    counts = Counter(str(r[1]) for r in values)
    manifest=encoded(dict(sources=sources,terms_url=TERMS,terms_sha256=PIN["terms.html"],restriction=RULE,
                          selection="按国家和年份采用最新列示版本，未列示的国家不补零。"))
    item=dict(id="WSA.CRUDE.STEEL",domain=8,label="粗钢产量",unit="百万吨",
              en="Crude steel production, major steel-producing countries",
              release="World Steel in Figures 2022–2026",source="worldsteel",
              description="世界钢铁协会历版主要生产国表。各国同一观测年选最后列示版本，国家行 e 表示估计。未列国家不得推定为零，样本之和不代表全球。摘要对应来源清单，逐值脚注含原件链接与 SHA256。",
              provider="World Steel Association",terms=RULE,terms_url=TERMS,
              url=url(2026),sha=hashlib.sha256(manifest).hexdigest(),file="worldsteel-sources.json",
              doc=url(2026),doc_sha=PIN["2026.html"],values=values,counts=dict(counts),
              entities=len(set(x[0] for x in values)),obs=len(values))
    require(set(item)==set(atlas["extra"][0]),"schema")
    require(observed["USA",2025][0]==81.9 and observed["IND",2024][0]==149.4 and
            observed["IDN",2025][2] and observed["RUS",2021][0]==77.0, "sentinels")
    require(len(counts)==5 and counts["2025"]==48,counts)
    report=dict(counts=counts,entities=item["entities"],observations=len(values),
                country_row_e=sum(pt[2] for pt in observed.values()),revisions=corrections,release_allowed=False)
    return {"worldsteel-sources.json":manifest, "summary.json":encoded(report),"extra.json":encoded([item])}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--verify",action="store_true")
    args=parser.parse_args()
    reports=build()
    for name, raw in reports.items():
        if args.verify:
            require((ROOT/name).read_bytes()==raw,name)
        else:
            with (ROOT/name).open("xb") as f:
                f.write(raw)
    summary=json.loads(reports["summary.json"])
    summary["revisions"]=len(summary["revisions"])
    print(summary)
