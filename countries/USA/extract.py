"""Optional refresh of the compact input from US public statistics. See NOTES.md."""
import csv
import json
import re
from hashlib import sha256
from pathlib import Path

BASE = Path(__file__).resolve().parent
CACHE = BASE / "cache"
YEARS = range(2021, 2026)
URLS = {
    "bts.csv": "https://data.bts.gov/api/views/crem-w557/rows.csv?accessType=DOWNLOAD",
    "pop3.csv": "https://www2.census.gov/programs-surveys/popest/datasets/2020-2025/state/totals/NST-EST2025-ALLDATA.csv",
    "metro.xlsx": "https://www2.census.gov/programs-surveys/popest/tables/2020-2025/metro/totals/cbsa-met-est2025-pop.xlsx",
    "noaa.csv": "https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/national/time-series/110/tavg/12/12/2021-2025.csv",
    "noaa2.csv": "https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/national/time-series/110/pcp/12/12/2021-2025.csv",
    "eia.csv": "https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T01.01",
    "eia2.csv": "https://www.eia.gov/totalenergy/data/browser/csv.php?tbl=T07.02A",
    "fires.html": "https://www.nifc.gov/fire-information/statistics/wildfires",
    "fedrev.txt": "https://www.federalreserve.gov/releases/g17/revisions/20261124/ipdisk/ip_sa.txt",
    "trade_latest.xlsx": "https://www.census.gov/foreign-trade/statistics/historical/exhibit_history.xlsx",
    "treasury3.pdf": "https://fiscaldata.treasury.gov/static-data/published-reports/mts/MonthlyTreasuryStatement_202609.pdf",
    "omb1.xlsx": "https://www.whitehouse.gov/wp-content/uploads/2026/04/hist01z1_fy2027.xlsx",
    "omb3.xlsx": "https://www.whitehouse.gov/wp-content/uploads/2026/04/hist03z2_fy2027.xlsx",
    "omb9.xlsx": "https://www.whitehouse.gov/wp-content/uploads/2026/04/hist09z7_fy2027.xlsx",
    "agr22.pdf": "https://esmis.nal.usda.gov/sites/default/release-files/k3569432s/9306v916d/wm119139b/cropan23.pdf",
    "agr23.pdf": "https://esmis.nal.usda.gov/sites/default/release-files/k3569432s/ns065v292/tm70ph00b/cropan24.pdf",
    "agr24.pdf": "https://esmis.nal.usda.gov/sites/default/release-files/k3569432s/nk324887m/qn59s0097/cropan25.pdf",
    "agr25.pdf": "https://esmis.nal.usda.gov/sites/default/release-files/795725/cropan26.pdf",
    **{f"acs{y}.dat": f"https://www2.census.gov/programs-surveys/acs/summary_file/{y}/table-based-SF/data/1YRData/acsdt1y{y}-b28002.dat" for y in YEARS},
}

def fetch():
    import requests
    CACHE.mkdir(exist_ok=True)
    for key, url in URLS.items():
        path = CACHE / key
        if path.exists():
            continue
        r = requests.get(url, timeout=90)
        r.raise_for_status()
        path.write_bytes(r.content)

def extract():
    import fitz
    import openpyxl
    from bs4 import BeautifulSoup
    def rows(name):
        w = openpyxl.load_workbook(CACHE / name, data_only=True, read_only=False)
        result = [()] + list(w.active.values)
        w.close()
        return result
    result = {"hashes": {f: sha256((CACHE / f).read_bytes()).hexdigest() for f in URLS}}
    for name in ["noaa", "noaa2"]:
        records = (CACHE / (name + ".csv")).read_text().splitlines()[3:]
        result[name] = {k[:4]: float(v) for k, v in csv.reader(records) if k.endswith("12")}
    census = next(csv.DictReader((CACHE / "pop3.csv").read_text(encoding="latin1").splitlines()))
    assert census["NAME"] == "United States" and census["SUMLEV"] == "010"
    result["pop"] = {tag: [int(census[tag + str(y)]) for y in YEARS] for tag in
                     ["POPESTIMATE", "NPOPCHG_", "BIRTHS", "DEATHS", "NATURALCHG", "INTERNATIONALMIG"]}
    m = rows("metro.xlsx")
    assert m[6][0] == ".In Metropolitan Statistical Area" and list(m[5][3:8]) == result["pop"]["POPESTIMATE"]
    result["metro"] = list(m[6][3:8])
    result["acs"] = []
    for y in YEARS:
        with (CACHE / f"acs{y}.dat").open() as f:
            us = next(csv.DictReader(f, delimiter="|"))
        assert us["GEO_ID"] == "0100000US"
        result["acs"].append({f"{tag}{n:03}": int(us[f"B28002_{tag}{n:03}"])
                              for n in [1, 4, 6, 7, 13] for tag in "EM"})

    with (CACHE / "bts.csv").open(encoding="utf-8-sig") as f:
        header, *data = csv.reader(f)
    # Select only national metrics, indexed by the published column number in this vintage.
    columns = [9, 10, 11, 12, 13, 14, 24, 27, 36, 39, 45, 100, 101, 102, 106,
               115, 119, 123, 124, 125, 127, 129, 131, 132, 133, 135]
    result["fields"] = {str(i): header[i] for i in columns}
    result["bts"] = {}
    for row in data:
        y, month = int(row[1][6:10]), int(row[1][:2])
        if y < 2021 or y > 2026:
            continue
        k = f"{y}-{month:02}"
        t = []
        for i in columns:
            value = float(row[i]) if row[i] else None
            t.append(int(value) if value is not None and value.is_integer() else value)
        if k in result["bts"] and t != result["bts"][k]:
            raise ValueError(f"Conflicting BTS observations for {k}")
        result["bts"][k] = t

    result["eia"] = {}
    for name in ["eia.csv", "eia2.csv"]:
        with (CACHE / name).open() as f:
            for r in csv.DictReader(f):
                code = r["MSN"]
                if code not in "FFPRBUS REPRBUS TEPRBUS TEIMBUS TEEXBUS TENIBUS TETCBUS CLETPUS NGETPUS NUETPUS HVETPUS SOETPUS WYETPUS ELETPUS".split():
                    continue
                if r["YYYYMM"] in [f"{y}13" for y in YEARS]:
                    result["eia"].setdefault(code, {})[r["YYYYMM"][:4]] = float(r["Value"])
    result["fed"] = {}
    for line in (CACHE / "fedrev.txt").read_text().splitlines():
        if ":" in line or not line.strip():
            continue
        code, year, *nums = line.split()
        code = code.strip('"')
        if code in "B50001 GMF GMFD GMFN G334 G3342 G3344 G3361T3 G311A2".split() and "2021" <= year <= "2026":
            result["fed"].setdefault(code, {})[year] = [float(v) for v in nums]

    result["agr"] = {}
    for y, page in zip(YEARS, [94,95,96,96,96]):
        report = min(y + 1, 2025)
        with fitz.open(CACHE / f"agr{report % 100}.pdf") as pdf:
            for offset in [0,1]:
                sheet = pdf[page - 1 + offset]
                assert "Metric Units" in sheet.get_text()
                words = sheet.get_text("words")
                for w in words:
                    if w[4] not in ["Corn", "Soybeans", "Rice", "Wheat,"]:
                        continue
                    line = [x[4] for x in words if abs(x[1] - w[1]) < 1]
                    if "silage" in line:
                        continue
                    nums = [x.replace(",", "") for x in line[-4:]]
                    key = w[4].strip(",")
                    a = result["agr"].setdefault(key, {"harvest": [], "yield": [], "output": []})
                    idx = int(y == report)
                    if offset == 0:
                        a["harvest"].append(int(nums[2 + idx]))
                    else:
                        a["yield"].append(float(nums[idx]))
                        a["output"].append(int(nums[2 + idx]))

    trade, balance, functions, rd = map(rows, ["trade_latest.xlsx", "omb1.xlsx", "omb3.xlsx", "omb9.xlsx"])
    result["trade"] = {}
    result["trade_ytd"] = {}
    for y in range(2021, 2027):
        i = 412 + 14 * (y - 2021)
        assert str(trade[i - 1][0]) == str(y)
        if y < 2026:
            assert trade[i][0] == "Jan. - Dec."
            result["trade"][str(y)] = list(trade[i][1:10])
        if y >= 2025:
            result["trade_ytd"][str(y)] = [sum(trade[i+j][k] for j in range(1,11)) for k in range(1,10)]
    result["omb1"] = [list(balance[i][1:4]) for i in range(128,133)]
    result["omb3"] = {str(i): list(functions[i][61:66]) for i in [16,18,19,20,21,22,23,56,57,58,60,64,124]}
    result["omb9"] = [list(rd[i][2:7]) for i in range(77,82)]
    assert list(map(str, functions[3][61:66])) == list(map(str, YEARS))
    assert [int(balance[i][0]) for i in range(128,133)] == list(YEARS)
    assert [int(rd[i][0]) for i in range(77,82)] == list(YEARS)
    with fitz.open(CACHE / "treasury3.pdf") as pdf:
        t = pdf[36].get_text().replace(",", "")
        result["mts"] = {}
        for name in ["National Defense", "International Affairs", "Net Interest", "Transportation"]:
            row = re.search(rf"{name}\s+[\d-]+\s+([\d-]+)\s+([\d-]+)", t)
            result["mts"][name] = list(map(int, row.groups()))
        result["mts"]["balance"] = [int(x) for x in pdf[4].get_text().split("Year-to-Date")[-1].replace(",", "").split()[:3]]
    fire = BeautifulSoup((CACHE / "fires.html").read_bytes(), "html.parser").find("table")
    result["fires"] = {}
    for tr in fire.find_all("tr"):
        r = [td.get_text(strip=True).replace(",", "") for td in tr.find_all(["th","td"])]
        if len(r) == 3 and r[0] in list(map(str,YEARS)):
            result["fires"][r[0]] = list(map(int,r[1:]))
    return result

if __name__ == "__main__":
    fetch()
    target = CACHE / "candidate.json"
    target.write_text(json.dumps(extract(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Review {target} against facts.json before updating the frozen input.")


