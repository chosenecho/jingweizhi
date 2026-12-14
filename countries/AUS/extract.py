"""Read the Australian official series using public files. Never modify the curated snapshot."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import re
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "cache"
ABS = "澳大利亚统计局（ABS）"
AB = "https://www.abs.gov.au/statistics/"
BUDGET = "https://archive.budget.gov.au/"
ASNA = AB + "economy/national-accounts/australian-system-national-accounts/2025-26/"
FY = "财年（上年7月至当年6月）"
TOTALS = "百万澳元"
CVM = "链式物量，参考年2024–25。不同时期的分项相加可与总额有差异。"
LIC = "© Commonwealth of Australia，ABS网页通常按CC BY 4.0开放，第三方、署名例外和特别声明另计。此处摘选、计算并翻译。"
FBO = "澳大利亚联邦政府／财政决算"
FACTS = "仅引公开事实并注明出处，原表及第三方内容按各自权利声明使用。"

# Keys are also the names in the private cache. The downloader only retrieves these public files.
files = {
    "asna_zip": (ABS, "Australian System of National Accounts, 2025–26 · Time series spreadsheets",
                 ASNA + "All-time-series-spreadsheets.zip", "2026-10-23", LIC),
    "pop1": (ABS, "National, state and territory population, March 2026 · Table 1",
             AB+"people/population/national-state-and-territory-population/mar-2026/310101.xlsx", "2026-09-17", LIC),
    "city1": (ABS, "Regional population 2024–25 · Population estimates by SA2 and above, 2001 to 2025",
              AB+"people/population/regional-population/2024-25/32180DS0003_2001-25.xlsx", "2026-03-31", LIC),
    "water": (ABS, "Water Account, Australia, 2024–25", AB+"environment/environmental-accounts/water-account-australia/2024-25", "2026-11-12", LIC),
    "energy": (ABS, "Energy Account, Australia, 2024–25", AB+"industry/energy/energy-account-australia/2024-25", "2026-10-29", LIC),
    "crops": (ABS, "Australian Agriculture: Broadacre Crops, 2024–25", AB+"industry/agriculture/australian-agriculture-broadacre-crops/2024-25", "2026-03-02", LIC),
    "a22": (FBO, "Final Budget Outcome 2021–22 · Appendix A", BUDGET+"2021-22/fbo/download/05_appendix_a.pdf", "2022-09-28", FACTS),
    "a24": (FBO, "Final Budget Outcome 2023–24 · Appendix A", BUDGET+"2023-24/fbo/download/05_appendix_a.pdf", "2024-09-30", FACTS),
    "fboA": (FBO, "Final Budget Outcome 2025–26 · Appendix A", BUDGET+"2025-26/fbo/download/05_appendix_a.pdf", "2026-09-28", FACTS),
    "fboB": (FBO, "Final Budget Outcome 2025–26 · Appendix B", BUDGET+"2025-26/fbo/download/06_appendix_b.pdf", "2026-09-28", FACTS),
    "dac": ("OECD，发展援助委员会", "DAC1 · Flows by provider, Australia",
            "https://sdmx.oecd.org/public/rest/data/OECD.DCD.FSD,DSD_DAC1@DF_DAC1,/AUS......?startPeriod=2021&endPeriod=2025&format=csvfilewithlabels",
            "2026-12-14检索，SDMX 1.8", "OECD (2026), DAC1, OECD Data Explorer，2026-12-14查阅，按OECD数据条款保留署名及后续署名义务。")
}


def src(key, org, title, link, date, terms=FACTS, digest=None):
    return dict(id=key, org=org, title=title, url=link, released=date, terms=terms, sha256=digest)


def series(d, name, unit, source, location, values, note, period=FY, kind="公布值", refs=None):
    result = dict(domain=d, name=name, unit=unit, period=period, source=source,
                  locator=location, values=dict(sorted(values.items())), note=note, kind=kind)
    if refs:
        result["refs"] = refs
    return result


def numeric(value):
    clean = value.strip().replace(",", "")
    return float(clean) if "." in clean else int(clean)


def read_workbook(data, sheet="Data1"):
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    try:
        return list(book[sheet].values)
    finally:
        book.close()


def economy(directory):
    with ZipFile(directory / "asna_zip") as z:
        for table, rows in {
            1: [(1,11,"实际国内生产总值增速"), (2,11,"实际人均国内生产总值增速"),
                (14,11,"每工时实际国内生产总值增速"), (20,11,"实际国内生产总值"),
                (29,11,"名义国内生产总值"), (42,10,"贸易条件指数")],
            2: [(171,10,"货物与服务出口额"), (172,10,"货物与服务进口额")],
            5: [(1,9,"农业实际增加值"), (4,7,"煤炭开采实际增加值"), (5,7,"油气开采实际增加值"),
                (6,10,"铁矿开采实际增加值"), (10,10,"矿业实际增加值"),
                (11,8,"食品饮料及烟草制品实际增加值"), (12,8,"石油煤炭化工与橡胶制品实际增加值"),
                (13,8,"金属制品实际增加值"), (14,8,"机械设备制造实际增加值"), (16,8,"制造业实际增加值"),
                (17,7,"电力行业实际增加值"), (33,12,"电信服务实际增加值"),
                (42,12,"计算机系统设计及相关服务实际增加值"), (112,8,"制造业名义增加值")]
        }.items():
            path, = [n for n in z.namelist() if n.startswith(f"5204{table:03}_")]
            data = read_workbook(z.read(path))
            for col, d, name in rows:
                heading = " ".join(data[0][col].split())
                unit = {"$ Millions":TOTALS, "Percent":"%", "Index Numbers":"指数"}[data[1][col]]
                if data[4][col] != "Annual" or data[5][col] != 6:
                    raise ValueError(heading)
                values = {str(x[0].year): x[col] for x in data[10:] if 2021 <= x[0].year <= 2026}
                detail = CVM if "Chain volume" in heading else "现价，按国民账户口径。"
                if unit == "%":
                    detail = "与上一财年相比的实际增速。"
                if unit == "指数":
                    detail = "出口价格指数相对进口价格指数，按ABS本期参考年列示。"
                yield series(d, name, unit, "asna_zip", f"表{table} Data1 · {data[9][col]} · {heading}", values, detail)


def population(directory):
    raw = read_workbook((directory/"pop1").read_bytes())
    for idx, name in [(11, "估算常住人口"), (1, "出生人数"), (2, "死亡人数"), (3, "人口自然增加"), (10, "海外净迁移人口")]:
        vals = {}
        for year in range(2021,2027):
            rows = [x for x in raw[10:] if x[0].year == year]
            if [x[0].month for x in rows] != [3,6,9,12]:
                continue
            vals[str(year)] = rows[-1][idx] if idx==11 else round(sum(x[idx] for x in rows),1)
        yield series(2, name, "千人", "pop1", f"表1 Data1 · {raw[9][idx]} · {raw[0][idx]}", vals,
                     "采用12月季度末估计。" if idx==11 else "按四季度公布值加总，原数取至百人。",
                     "12月末" if idx==11 else "自然年", "估计值" if idx==11 else "季度合计")
    geo = read_workbook((directory/"city1").read_bytes(), "Table 4")
    for title, rows, note in [
        ("八大首府都市区常住人口", [7,9,11,13,15,17,19,21], "依ABS大首府城市统计区加总，含澳大利亚首都领地。"),
        ("区域统计版全国常住人口", [23], "与八大首府都市区采用同一版次，仅用于区域占比。")
    ]:
        vals = {str(int(geo[4][j])):sum(geo[r-1][j] for r in rows) for j in range(24,29)}
        yield series(2, title, "人", "city1", "Table 4 · 行" + ",".join(map(str, rows)), vals, note,
                     "6月30日", "区域估算", {"2025":dict(kind="初步估算")})


def html_series(directory):
    from bs4 import BeautifulSoup
    defs = {
        "water": [
            (0, 1, 1, "财年全国面平均降水量", "毫米", "澳大利亚气象局向水账户提供的财年降水量。"),
            (0, 2, 9, "全经济用水消耗量", "GL", "水账户口径。1 GL等于100万立方米。"),
            (3, 1, 9, "户均用水量", "千升/户", "1千升等于1立方米。"),
            (7, 2, 9, "住户使用的管网供水量", "GL", "住户部门的分配供水。"),
            (9, "Agriculture, forestry and fishing", 9, "农林渔业再生水使用量", "GL", "再生水部分。"),
            (9, "Households", 9, "住户再生水使用量", "GL", "按住户部门统计。"),
            (11, 2, 9, "农林渔业用水消耗量", "GL", "与全经济用水消耗量口径对应。"),
            (11, 3, 1, "主要水库可用蓄水量", "GL", "水账户列入的305座主要水库合计，取6月30日。"),
            (15, 1, 9, "供排水行业使用的地下水", "GL", "限供水、排污及排水服务业。"),
            (15, 2, 9, "供排水行业淡化用海水量", "GL", "淡化过程的海水投入量。")],
        "energy": [
            (0, 1, 7, "各行业能源净使用量", "PJ", "1 PJ等于10的15次方焦耳。"),
            (0, 2, 7, "住户能源使用量", "PJ", "按能源账户的住户部门统计。"),
            (0, 3, 7, "能源产品出口热值", "PJ", "实物能源出口，折为热值。"),
            (1, 1, 7, "黑煤自然投入量", "PJ", "从自然环境进入经济的能源量。"),
            (1, 2, 7, "天然气自然投入量", "PJ", "从自然环境进入经济的能源量。"),
            (1, 6, 7, "能源产品进口热值", "PJ", "实物能源进口，折为热值。"),
            (2, 1, 7, "可再生电力供应量", "PJ", "按能源账户可再生电力图表，含水、风、太阳能。"),
            (2, 2, 7, "水力发电供应量", "PJ", "可再生电力分项。"),
            (2, 3, 7, "风力发电供应量", "PJ", "可再生电力分项。"),
            (2, 4, 7, "太阳能发电供应量", "PJ", "可再生电力分项。"),
            (3, 3, 8, "制造业能源净使用量", "PJ", "按能源账户行业划分，与货币增加值分列。")],
        "crops": [(0, crop, 9, name+"售出产量", "千吨", "ABS冬季大田作物按售出产量统计，不含所有自留产量。")
                  for crop, name in [("Barley","大麦"),("Canola","油菜籽"),("Wheat","小麦")]]
    }
    for key, specs in defs.items():
        soup = BeautifulSoup((directory/key).read_bytes(), "html.parser")
        for idx, col, domain, name, unit, note in specs:
            table = soup.select("main table")[idx]
            rows = [[c.get_text(strip=True) for c in tr.select("th,td")] for tr in table.select("tr")]
            if isinstance(col, str):
                values, = [r for r in rows if r[0]==col]
                pairs = zip(rows[0][1:], values[1:], strict=True)
                label = col
            else:
                pairs = [(r[0],r[col]) for r in rows[1:]]
                label = rows[0][col]
            source_label = table.select_one("caption").get_text(strip=True) + " · " + label
            annual = {str(int(year[:4])+1):numeric(v) for year,v in pairs if '2020'<=year[:4]<='2024'}
            yield series(domain, name, unit, key, source_label, annual, note,
                         "6月30日" if name=="主要水库可用蓄水量" else FY)

def fiscal(directory):
    import fitz
    docs = {k:fitz.open(directory/k,filetype="pdf") for k in ("fboA","a24","a22","fboB")}
    for d,p,line,name in [
        (11,4,"Total expenses","联邦一般政府总费用"),(11,2,"Total health","联邦医疗卫生费用"),
        (11,2,"Total education","联邦教育费用"), (12,2,"General research","联邦一般研究费用"),
        (13,2,"Defence","联邦国防功能预算决算费用"),(14,4,"Natural disaster relief","联邦自然灾害救济费用"),
        (15,2,"Foreign affairs and economic aid","联邦外交与经济援助费用")]:
        vals, refs = {}, {}
        for key, year in [("a22",2022),("a24",2024),("fboA",2026)]:
            rows = docs[key][p-1].get_text(sort=True).splitlines()
            matched, = [t.strip() for t in rows if t.strip().startswith(line+" ")]
            parts = matched[len(line):].split()
            if len(parts)!=4:
                raise ValueError(matched)
            for j,idx in [(year-1,0),(year,2)]:
                vals[str(j)] = numeric(parts[idx])
                refs[str(j)] = dict(source=key, locator=f"A.1 · {line} · {j-1}–{j%100} Outcome")
        yield series(d, name, TOTALS,"fboA","A.1 · "+line,vals,
                     "联邦一般政府权责发生制功能分类，取当年决算列或次年报告同年度决算列，非初始拨款。",
                     kind="决算费用",refs=refs)
    for page, table, specs in [
        (5,"B.1",[(0,"现金收入","Receipts"),(2,"现金支付","Payments"),(6,"基础现金余额","Underlying cash balance"),
                  (7,"基础现金余额占GDP比重","Underlying cash balance / GDP")]),
        (11,"B.4",[(0,"净债务","Net debt"),(1,"净债务占GDP比重","Net debt / GDP"),(2,"净利息支付","Net interest payments")])
    ]:
        lines = docs["fboB"][page-1].get_text(sort=True).splitlines()
        for idx, name, column in specs:
            values = {str(int(line[:4])+1):numeric(line.split()[idx+1]) for line in lines
                      if re.match(r"^202[0-5]-\d\d\s",line)}
            if not len(values)==6:
                raise ValueError(name)
            yield series(11, "联邦一般政府"+name, "%" if "比重" in name else TOTALS, "fboB",
                         f"{table} · {column}",values, "联邦决算历史表，不含各州单独财政。GDP比重沿用发布时分母。",
                         "6月30日" if name.startswith("净债务") else FY, "决算")
    for doc in docs.values():
        doc.close()


def official_aid(directory):
    with (directory/"dac").open(encoding="utf-8-sig",newline="") as f:
        rows=list(csv.DictReader(f))
    for code,name in [("11010","官方发展援助总额"), ("11015","双边发展援助"), ("12000","多边发展援助"),
                      ("11002","官方发展援助占国民总收入比重")]:
        ratio = code == "11002"
        units = "PT_B5G" if ratio else "USD"
        vals = {}
        for r in rows:
            if (r["DONOR"],r["MEASURE"],r["FLOW_TYPE"],r["UNIT_MEASURE"],r["PRICE_BASE"],r["UNIT_MULT"]) == (
                    "AUS",code,"1160",units,"V","0" if ratio else "6") and r["OBS_VALUE"]:
                if r["TIME_PERIOD"] in vals:
                    raise ValueError(r)
                vals[r["TIME_PERIOD"]] = numeric(r["OBS_VALUE"])
        yield series(15,name,"%" if ratio else "百万美元","dac",f"DAC1 · AUS._Z.{code}._Z.1160.{units}.V",vals,
                     "赠款等值法，现价美元。与联邦财政的外交及经济援助功能费用分列。","自然年",
                     refs={"2025":dict(kind="暂定值")})


def extract(directory):
    sources = [src(key,*fields,hashlib.sha256((directory/key).read_bytes()).hexdigest()) for key,fields in files.items()]
    output=[]
    for f in (economy, population, html_series, fiscal, official_aid):
        output.extend(f(directory))
    return dict(sources=sources,series=output)


def read_remote(directory):
    import requests
    directory.mkdir(exist_ok=True,parents=True)
    for key,fields in files.items():
        path=directory/key
        if not path.exists():
            r=requests.get(fields[2],timeout=60)
            r.raise_for_status()
            path.write_bytes(r.content)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch", action="store_true",help="Download fresh inputs to cache/candidate")
    args=parser.parse_args()
    folder=CACHE
    if args.fetch:
        folder=CACHE/"candidate"
        read_remote(folder)
    out=extract(folder)
    (folder/"facts.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(out["sources"]), "sources",len(out["series"]),"series in",folder)
    if (ROOT/"facts.json").exists():
        frozen=json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))
        for field in out:
            print(field,"unchanged" if frozen[field]==out[field] else "review differences before publishing")
