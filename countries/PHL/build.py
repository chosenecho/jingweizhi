"""Build the Philippine country snapshot from checked aggregate observations.

The input consists of the rows below and the URL / file-digest register. No
external package, cache, network connection or current working directory needed.
"""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
REGISTER = json.loads((HERE / "files.json").read_text(encoding="utf-8"))
SOURCES, SERIES, SECTIONS, CASES = [], [], [], []
FACTS = "仅摘录公开统计事实并作中文说明。原表及图文未转载。"
PSA = "菲律宾统计局（PSA）"
CC = "菲律宾统计局 CC BY 4.0，另有说明者除外。摘录、翻译并重排。"
PHP = "百万菲律宾比索"
USD = "百万美元"


def source(key, org, title, released, url=None, terms=FACTS):
    if url is None:
        url, digest = REGISTER[key]
    else:
        digest = None
    SOURCES.append(dict(id=key, org=org, title=title, url=url,
                        released=released, terms=terms, sha256=digest))


def add(domain, name, unit, src, locator, numbers, note="", *,
        start=2021, period="自然年", kind="公布值", refs=None):
    values = {str(year): n for year, n in enumerate(numbers, start) if n is not None}
    row = dict(domain=domain, name=name, unit=unit, period=period, kind=kind,
               source=src, locator=locator, values=values, note=note)
    if refs:
        row["refs"] = {str(y): ({"source": r} if isinstance(r, str) else r)
                       for y, r in refs.items()}
    SERIES.append(row)


def section(domain, text, limit, sources):
    SECTIONS.append(dict(domain=domain, text=text, limit=limit, sources=sources.split()))


def case(name, date, text, limit, sources):
    CASES.append(dict(name=name, date=date, text=text, limit=limit, sources=sources.split()))


# Each edition supplies the first year (two fiscal years before its cover date).
DBM = "菲律宾预算与管理部（DBM）"
for edition in range(2023, 2028):
    source(f"b{edition}", DBM,
           f"Budget of Expenditures and Sources of Financing FY {edition} · Table B.5",
           f"FY {edition} 预算文件，覆盖 {edition - 2}–{edition} 财年")
for domain, name, label, values in [
    (1, "自然资源与环境支出", "Natural Resources and Environment", [27042,26026,24314,26687,28536]),
    (2, "教育、文化与人力发展支出", "Education, Culture and Manpower Development", [777497,778744,861181,957946,1029032]),
    (2, "卫生支出", "Health", [316565,283152,345049,349568,263202]),
    (4, "通信、公路与其他运输合计支出", "Communications, Roads and Other Transport", [682577,914880,1054772,1280041,1115894]),
    (7, "电力与能源支出", "Power and Energy", [14851,17737,15542,27922,19929]),
    (9, "农业与土地改革支出", "Agriculture and Agrarian Reform", [138882,149649,193693,254034,242170]),
    (11,"支出总额", "Grand Total", [4600787,5175215,5472628,6273082,6392668]),
    (11,"债务利息支出", "Debt-Service-Interest Payments", [429432,502858,628333,763313,864139]),
    (11,"社会服务支出", "Social Services", [1816584,1885049,1815335,2001860,2018203]),
    (13,"国防类支出", "Defense", [212437,239000,310423,338882,398746]),
    (13,"国防类支出占总支出比重", "Defense · Percent distribution", [4.62,4.62,5.67,5.40,6.24]),
    (14,"水资源开发与防洪支出", "Water Resources Development and Flood Control", [87154,112229,126323,162187,140250]),
    (14,"社会保障、福利与就业支出", "Social Security, Welfare and Employment", [425943,455808,296983,360902,328833]),
]:
    add(domain,"中央政府"+name,"%" if "比重" in name else PHP,
        "b2027", f"B.5 · {label}，对应组首列",
        values, "DBM 按部门功能归类的现金制支出。逐年取两年后预算文件中的历史栏。各分项不可与所属大类重复加总。",
        refs={y:f"b{y+2}" for y in range(2021,2025)}, period="财年",kind="预算文件历史值")
for name, label, value in [
    ("总支出", "Grand Total", 6793162),
    ("国防类支出", "Defense", 423748),
    ("水资源开发与防洪支出", "Water Resources Development and Flood Control", 157925),
]:
    add({"总支出":11,"国防类支出":13,"水资源开发与防洪支出":14}[name],
        "中央政府"+name+"计划额",PHP,"b2027",f"B.5 · {label}，FY 2026 Program",
        [value], "财政年度计划，年终执行数可能不同。",start=2026, period="财年",kind="计划值")

# BSP monthly digests: PSA national accounts, trade, labour, and BSP external accounts.
BSP = "菲律宾中央银行（BSP）"
for key, month, released in [("sp24","October 2024","2024-10 月报"),("sp26","October 2026","2026-10 月报")]:
    source(key, BSP, "Selected Philippine Economic Indicators · "+month, released)
EARLY = {2021:"sp24",2022:"sp24"}
PROV = {**EARLY,2025:{"kind":"暂定值"}}
for domain, name, label, values in [
    (8,"制造业增加值","Manufacturing",[3556426,3729157,3780868,3920535,4019777]),
    (8,"建筑业增加值","Construction",[1235106,1385186,1507364,1660532,1662025]),
    (9,"农林渔业增加值","Agriculture, Forestry, and Fishing",[1775210,1783735,1805217,1777999,1832888]),
    (10,"运输与仓储业增加值","Transportation and Storage",[547807,679371,767806,835322,890921]),
    (10,"住宿餐饮业增加值","Accommodation and Food Service Activities",[248404,329124,404674,447812,473995]),
    (11,"国内生产总值","Gross Domestic Product",[18540084,19945605,21046393,22249140,23228637]),
    (11,"服务业增加值","Services Sector",[11213252,12248122,13112940,13997909,14812061]),
    (11,"国民总收入","Gross National Income",[19179406,21075715,23267658,25050400,26581353]),
    (12,"信息与通信业增加值","Information and Communication",[638971,690072,718703,752429,782460]),
]:
    add(domain, name+"（2018 年不变价）", PHP,"sp26", f"表 31 · Level · {label}",values,
        "PSA 国民账户。2021、2022 年取 2024 年 10 月版，其余取 2026 年 10 月版，跨版本增速可能受修订影响。", refs=EARLY)
for d, name, label, values in [
    (8,"制造业增加值","Manufacturing",[3424049,3795335,3946171,4145218,4294019]),
    (11,"国内生产总值","Gross Domestic Product",[19410614,22028276,24313563,26449443,28009935]),
]:
    add(d, name+"（当年价）", PHP,"sp26",f"表 29 · Level · {label}",values,
        "PSA 国民账户。包含价格变化，适用于计算当年价产业占比。",refs=EARLY)
for d, name, label, values in [
    (8,"制造业增加值","Manufacturing",[2863167,2901366]),
    (9,"农林渔业增加值","Agriculture, Forestry, and Fishing",[1304079,1295577]),
    (11,"国内生产总值","Gross Domestic Product",[16846380,17259653]),
    (12,"信息与通信业增加值","Information and Communication",[566094,585593]),
]:
    add(d, "前三季度"+name+"（2018 年不变价）",PHP,"sp26",f"表 31 · Level · {label} · Q1–Q3",values,
        "PSA 同期累计，限同一时段比较。",start=2025,period="1–9 月")
for name,label,values in [
    ("劳动参与率","Labor Force Participation Rate",[63.3,64.7,64.9,64.4,64.1]),
    ("失业率","Unemployment Rate",[7.8,5.4,4.4,3.8,4.2]),
]:
    add(2,name,"%","sp26","表 41 · "+label+" · Ave./Total",values,
        "PSA 劳动力调查年均值。劳动参与率以 15 岁及以上人口为分母，失业率以劳动力为分母。",
        period="年均",refs={2021:"sp24",2022:{"source":"sp24","kind":"暂定值"},2025:{"kind":"暂定值"}})
for name,label,values,part in [
    ("出口额","Exports",[74693,79574,73617,73269,84480],[63078,73948]),
    ("进口额","Imports",[116885,137221,126209,127597,134201],[100646,121106]),
    ("贸易差额","Balance of Trade",[-42192,-57647,-52592,-54328,-49722],[-37568,-47158]),
]:
    add(10,"货物"+name+"（FOB）",USD,"sp26","表 3 · "+label,values,
        "PSA 国际商品贸易统计，进出口均按离岸价。差额直接取原表，受舍入影响可能相差 100 万美元。",refs=PROV)
    add(10,"前三季度货物"+name+"（FOB）",USD,"sp26","表 3 · "+label+" · Jan–Sep",part,
        "PSA 统计，2026 年 10 月 30 日版本。",start=2025,period="1–9 月",kind="暂定值")
for d,name,label,values in [
    (11,"经常账户差额","Current Account",[-5943,-18261,-12387,-18565,-16851]),
    (10,"服务贸易差额","Services",[14039,15895,18183,13872,13404]),
    (10,"跨境运输服务差额","Transport",[-3493,-3967,-4380,-4500,-4621]),
    (10,"旅行服务差额","Travel",[-2661,-744,2465,-3465,-6330]),
    (12,"电信、计算机和信息服务差额","Telecommunications, Computer, and Information Services",[4179,4591,5163,5931,6641]),
    (12,"计算机服务差额","Computer Services",[5011,5335,5608,6402,6950]),
    (15,"个人转移净收入","Secondary Income · Personal Transfers",[27767,28873,29716,30685,31647]),
    (15,"一般政府二次收入净额","Secondary Income · General Government",[720,550,597,516,415]),
]:
    add(d,name+"（国际收支）",USD,"sp26","表 1 · "+label,values,
        "国际收支口径，负数表示付出大于收入。部门转移包含多类经常转移，不能直接解释为官方发展援助。"
        if d==15 else "国际收支口径，负数表示付出大于收入。各级服务分项存在包含关系。",refs=PROV)
for name,label,values in [
    ("合计","Total",[31417614,32539430,33490930,34492616,35633784]),
    ("陆上工作者","Land-based",[24872612,25823550,26638568,27551532,28494756]),
    ("海上工作者","Sea-based",[6545002,6715880,6852362,6941085,7139028]),
]:
    add(15,"海外菲律宾人现金汇款"+name,"千美元","sp26","表 11 · 全国 "+label,values,
        "经银行渠道的现金汇款，按工作类型分组，不包含全部实物或非正规渠道转移。",refs=PROV)
add(15,"前三季度海外菲律宾人现金汇款","千美元","sp26","表 11 · Total · Jan–Sep",[26030328,26625688],
    "银行渠道，同期累计。",start=2025,period="1–9 月",kind="暂定值")

# Transport. The annual reports cover PPA's own reporting scope.
PPA = "菲律宾港务局（PPA）"
for i, version in zip(range(21,25), ["2024-11-06 修订文件","2022 年报卷一","2025-06-02 版","2025-06-18 版"]):
    source(f"ppa{i}",PPA,f"Annual Statistical Report 20{i} · Volume 1",version)
source("ppa25",PPA,"Quarterly Statistical Report · CY 2025 Q4","2026-10-15 版")
source("ppa26",PPA,"Quarterly Statistical Report · CY 2026 Q3","2026-10-26 版")
source("ar25",PPA,"2025 PPA Annual Report · Port Statistics","2026-06 版")
PORT = "PPA 报告范围，不能外推为菲律宾所有港口。货量以公吨计，独立四舍五入到整吨。"
for name,unit,book,cell,row,values,note in [
    ("船舶靠港量","艘次",1,"B",9,[379226,476156,562888,621374,665917],"同一船舶多次靠港可重复计入。"),
    ("货物吞吐量","吨",2,"B",13,[262050892,259135491,272439866,289407155,308153124],PORT),
    ("国内货物吞吐量","吨",2,"C",15,[96509473,98322486,99518746,104826841,114626911],PORT),
    ("外贸货物吞吐量","吨",2,"F",20,[165541418,160813006,172921121,184580314,193526214],PORT),
    ("进口货物吞吐量","吨",2,"G",22,[94639394,97816939,101510840,108251095,111656085],PORT),
    ("出口货物吞吐量","吨",2,"H",23,[70902025,62996066,71410281,76329218,81870128],PORT),
    ("旅客吞吐量","人次",2,"I",37,[23076974,59192976,73636783,78805808,82315761],"上下船均可能记录。含邮轮旅客，不能当作独立旅客数。"),
    ("集装箱吞吐量","TEU",3,"F9",25,[7373515.5,7904421.75,7508123.25,7842069.25,8584400.75],"按标准箱折算，保留表中小数。"),
    ("国内集装箱吞吐量","TEU",3,"F11",27,[2869282,3016783.5,2567626.75,2708065.25,3038271.25],"仅计国内箱量，按标准箱折算。"),
    ("滚装车辆吞吐量","辆次",4,"B",42,[6934106,10051925,10784735,11306823,13107802],"按滚装船载运车辆进、出港合计，车辆可多次计入。"),
]:
    prefix = {1:"Ship-Nationwide",2:"Cargo.Pass-Nationwide",3:"PMO SUMMARY",4:"PMO"}[book]
    annual = f"卷一工作簿 {book} · {prefix} · "+(cell if book==3 else f"TOTAL 行 {cell} 列")
    add(5,"PPA 港口"+name,unit,"ppa25",f"summary · AC{row}（全年）",values,note,
        refs={y:{"source":f"ppa{y-2000}","locator":annual} for y in range(2021,2025)})
for name,unit,r25,r26,values in [
    ("货物吞吐量","吨",13,13,[233465999,239906423]),
    ("旅客吞吐量","人次",37,31,[63138090,63746966]),
    ("集装箱吞吐量","TEU",25,22,[6400674.75,6481626.64]),
    ("滚装车辆吞吐量","辆次",42,37,[9769845,10206010]),
    ("船舶靠港量","艘次",9,9,[503126,485472])
]:
    add(5,"PPA 港口前三季度"+name,unit,"ppa26",f"summary · AC{r26}",values,
        "两年均为 1–9 月。2025 年取三个季度相加，货物按相加后取整。",start=2025,period="1–9 月",
        refs={2025:{"source":"ppa25","locator":f"summary · E{r25} + K{r25} + Q{r25}","kind":"复算值"}})
LRTA = "菲律宾轻轨运输管理局（LRTA）"
for key,year,ver in [("lr21",2021,"2022-03"),("lr23",2023,"2024-02"),("lr24",2024,"2025-03")]:
    source(key,LRTA,f"Accomplishment Report CY {year}",ver+" 归档版本")
source("lr25",LRTA,"LRT Line 2 Serves Over 58 Million Passengers in 2025","2026-01-15",
       "https://www.lrta.gov.ph/lrt-line-2-serves-over-58-million-passengers-in-2025/")
LRT = {2021:{"source":"lr21","locator":"PDF 第 9 页 · Actual 2021"},
       **{y:{"source":"lr23","locator":"PDF 第 6 页 · 表 1 · Actual"} for y in [2022,2023]},
       2024:{"source":"lr24","locator":"PDF 第 17 页 · 表 1 · Actual"}}
add(3,"马尼拉轻轨 2 号线年客运量","百万人次","lr25","第 1 段",[11.84,31.64,49.43,53.29,58.754981],
    "2021–2024 年报精确到 0.01 百万人次，2025 年按公布的精确人次换算，含免费乘车。",refs=LRT)
add(3,"马尼拉轻轨 2 号线最高单日客运量","人次","lr24","PDF 第 17 页 · 表 1 · Highest Daily Ridership",
    [72872,159382,191154,206817],"年度单日峰值，缺少同口径的 2025 年确值。",refs={k:v for k,v in LRT.items() if k<2024})
add(3,"马尼拉轻轨 2 号线免费乘车人次","人次","lr25","第 2 段",[3007722],
    "全年开展免费乘车活动 130 天，受益人次包含在全年客运量内。",start=2025)
source("road","菲律宾公共工程与公路部（DPWH）","2024 DPWH Atlas · Philippine National Road Network","2024-10 路网数据库",
       "https://www.dpwh.gov.ph/dpwh/DPWH_ATLAS_2024/06%20Road%20Atlas%20WriteUp%202024%20Final.pdf")
source("env5",PSA,"2026 Compendium of Philippine Environment Statistics · Component 5","2026-11 版",
       "https://psa.gov.ph/system/files/enrad/5.2%202026%20CPES%20Component%205%20Highlights_0.pdf",CC)
for label,field,values in [
    ("国道总里程","Total",[34250.97,34352.40,35164.13,35526.36,35660]),
    ("铺装国道里程","Paved",[33795.72,33997.19,34797.22,35211,35420]),
    ("未铺装国道里程","Unpaved",[455.25,355.21,366.91,315.36,247.28]),
]:
    add(4,label,"公里","road",f"表 F · {field}",values,
        "按国道分类统计，含地方道路转列。2025 年按 PSA 正文的千公里取值换算，总长与铺装各保留到约 10 公里，未铺装保留原精度。",
        period="年度路网清查",refs={2025:{"source":"env5","locator":"图 5.5–5.6 相邻正文，引用表 5.9",
                                "kind":"公布值" if field=="Unpaved" else "约数"}})
CAB = "菲律宾民航委员会（CAB）"
for key,ident,token,tag,day in [
    ("cabd",3844,"f0c2afd9aa899a63c704d14ba062cec7","Domestic Scheduled Passenger Traffic","2026-11-03"),
    ("cabi",3530,"1578ef6f74ded145f18d5c4ee407b907","International Scheduled Passenger Traffic","2026-01-28"),
    ("cabc",3845,"a1f4d5d5bd5782fb8fc395006d2dd5ce","Domestic Scheduled Cargo Traffic","2026-08-12"),
]:
    source(key,CAB,tag,day,f"https://www.cab.gov.ph/statistics?args%5B0%5D={token}&element=f85c494b-2b32-4109-b8c1-083cca2b7db6&format=raw&item_id={ident}&method=download&task=callelement")
for key,label,name,values in [
    ("cabd","TOTAL","国内定期航班客运量",[5530596,22503092,28965043,32130322,33244455]),
    ("cabi","TOTAL","国际定期航班客运量",[2211239,9834510,24814969,27779758,29097980]),
    ("cabi","Domestic Carriers","菲律宾承运人国际定期航班客运量",[925007,3994236,11265405,13200303,14085799]),
    ("cabi","Foreign Carriers","外国承运人国际定期航班客运量",[1286232,5840274,13549564,14579455,15012181]),
    ("cabc","TOTAL","国内定期航班货运量",[165872074,195181090,237533804,261504743,288406815]),
]:
    add(6,name,"千克" if key=="cabc" else "人次",key,"第 1 页 · "+label,values,
        "航空公司定期航班承运量，机场进出港吞吐量另有统计。国际航班按承运人所属地分组。")
add(6,"前三季度国内定期航班客运量","人次","cabd","TOTAL · 2026 Jan–Sep",[24626243],
    "年内累计，不能直接与全年比较。",start=2026,period="1–9 月")
add(6,"上半年国内定期航班货运量","千克","cabc","TOTAL · 2026 Jan–Jun",[139781927],
    "年内累计，不能直接与全年比较。",start=2026,period="1–6 月")

DOE = "菲律宾能源部（DOE）"
source("doeg", DOE,"2025 Power Statistics · Gross Power Generation per Grid, by Plant Type","2026-06-27")
source("doee", DOE,"2025 Power Statistics · Electricity Sales and Consumption per Grid, by Sector","2026-06-27")
for name,field,values in [
    ("全国并网和离网总发电量","Total Grid and Offgrid Generation",[107769204,113284634,119938897,129053823,128833419]),
    ("离网总发电量","Total Offgrid Generation",[1654491,1768966,1934988,2112996,2455854]),
    ("并网总发电量","Total Grid Generation",[106114713,111515669,118003909,126940827,126377566]),
    ("并网燃煤发电量","Coal",[62052246,66429544,73753848,79359333,72303371]),
    ("并网燃油发电量","Oil-based",[1616378,2518500,1303644,1341663,705989]),
    ("并网天然气发电量","Natural Gas",[19059682,17884120,16668066,18046729,21721004]),
    ("并网可再生能源发电量","Renewable Energy (RE)",[23386408,24683504,26278351,28193102,31647201]),
    ("并网地热发电量","Geothermal",[10016478,10424518,10730183,10789220,10457467]),
    ("并网水电发电量","Hydro",[9185324,10084592,10287161,10908597,13629212]),
    ("并网生物质发电量","Biomass",[1445395,1322130,1408863,1445921,1527371]),
    ("并网太阳能发电量","Solar",[1469550,1822396,2544005,3810693,4785214]),
    ("并网风力发电量","Wind",[1269662,1029869,1308138,1238671,1247938]),
]:
    add(7,name,"兆瓦时","doeg","PHILIPPINES by Plant Type · "+field,values,
        "发电端毛发电量。分能源数据仅涵盖并网发电，离网发电从 2021 年起另列。原表合计可能存在取整差异。")
for d,name,field,values in [
    (7,"并网售电量","Electricity Sales",[87417408,91332592,95807853,103908135,105741386]),
    (7,"并网居民售电量","Residential",[34980664,35324454,36967945,41205378,41919528]),
    (7,"并网商业售电量","Commercial",[21118783,24293918,26235632,28032923,28749814]),
    (8,"并网工业售电量","Industrial",[27623284,28843671,29492598,31073893,31375484]),
]:
    add(d,name,"兆瓦时","doee","Philippines · "+field,values,
        "自 2021 年起不含离网用电。工业用户的范围大于制造业。")

# PSA surveys, natural resources, water accounts and disaster reporting.
source("pop",PSA,"2024 Census of Population · Official Count (2025-258)","2025-07-17",
       "https://psa.gov.ph/system/files/phcd/1_2024%20POPCEN%20Press%20Release_Declaration%20of%20Count_Revised_ONS-signed_0.pdf",CC)
source("net",PSA,"2024 National Information and Communications Technology Household Survey · 2025-263","2025-07-21",
       "https://psa.gov.ph/system/files/lsredsd/1_Press%20Release_NICTHS_rev1_19July2025_MLB-signed.pdf",CC)
source("env2",PSA,"2026 Compendium of Philippine Environment Statistics · Component 2","2026-11-19",
       "https://psa.gov.ph/system/files/enrad/2.2%202026%20CPES%20Component%202%20Highlights.pdf",CC)
source("water",PSA,"Highlights of the Water Accounts of the Philippines, 2016 to 2025","2026-09-03",
       "https://psa.gov.ph/system/files/enrad/FINAL%20-%2026ENREAS01-114%20-%20%5B2025%20Water%20Accounts%5D%20Highlights.pdf",CC)
source("rice23",PSA,"Palay Situation Report, January to December 2023","2024-03-07",
       "https://psa.gov.ph/sites/default/files/csd/Palay%20Situation%20Report%2C%20January%20to%20December%202023.pdf",CC)
source("rice25",PSA,"Palay Situation Report, October to December 2025 and January to December 2025","2026-01-28",
       "https://psa.gov.ph/content/palay-situation-report-october-december-2025-and-january-december-2025",CC)
source("haz",PSA,"Compendium of Philippine Environment Statistics · Component 4 (2026-SSO-055)","2026-04-23",
       "https://psa.gov.ph/content/over-28-million-filipinos-affected-medium-scale-natural-hazards-based-situational-reports",CC)
source("env4",PSA,"Compendium of Philippine Environment Statistics 2016–2025 · Component 4, Extreme Events and Disasters","2026-04-23",
       "https://psa.gov.ph/system/files/enrad/2%20Highlights%20-%20CPES%202016-2025%20Component%204%20.pdf",CC)
add(2,"人口普查总人口","人","pop","首段和历次普查表",[112729484],"2024 年 7 月 1 日普查时点人口。",start=2024,period="7 月 1 日",kind="普查值")
add(2,"城镇人口占普查总人口比重","%","env5","图 5.1 相邻正文及表 5.1–5.2",[55.2],
    "PSA 以当地城乡分类汇总人口。按比率原值摘录，未采用同页正文中有冲突的乡村人数。",start=2024,period="人口普查")
for name,value in [("家庭使用安全管理供水的比例",53.1),("家庭使用基本供水的比例",44.4)]:
    add(2,name,"%","env5","表 5.3.1 相关说明 · 2024 APIS",[value],
        "年度贫困指标调查的互斥服务等级，分母为住户。",start=2024,period="调查年")
for name,value,locator,note in [
    ("家中可接入互联网的家庭比例",48.8,"图 1、表 1","分母为所有家庭。"),
    ("已联网家庭中可使用固定有线宽带的比例",58.8,"图 2","以家中可上网的家庭为分母，可多选。"),
    ("已联网家庭中可使用移动宽带的比例",39.3,"图 2","以家中可上网的家庭为分母，可多选。"),
    ("10 岁及以上人口上网率",67.3,"图 3 相关说明","按个人统计，地点不限。"),
]:
    add(12,name,"%","net",locator,[value],note,start=2024,period="调查年",kind="初步结果")
for name,unit,fig,values,note in [
    ("重新造林面积","千公顷","2.4",[95.67,46,17.16,18.98,18.86],"年度重新造林面积，不能直接折算为森林净增面积。"),
    ("原木产量","千立方米","2.5",[827,797,634,825,823],"林业管理局的 logs 分类，另列薪材。"),
    ("薪材产量","千立方米","2.5",[745,600,1346,1220,644],"林业管理局的 fuelwood/firewood 分类。"),
]:
    add(1,name,unit,"env2","图 "+fig,values,note)
for d,name,fig,unit,vals,note in [
    (1,"水资源压力水平",9,"%",[27.2,27.8,27.9,28.5,31.1],"SDG 6.4.2，淡水取用量与扣除生态需水后可再生淡水资源之比。"),
    (9,"水账户取水总量",1,"十亿立方米",[221.34,226.03,226.33,227.37,247.01],"包括临时从环境中取出的水。其范围大于水压力指标中的淡水取用量。"),
    (9,"自行使用目的取水量",2,"十亿立方米",[217.83,222.31,222.19,223.04,242.08],"供取水单位自身使用，包含电力和蒸汽部门。"),
    (9,"用于分配的取水量",4,"十亿立方米",[3.51,3.72,4.14,4.33,4.93],"供分配而提取的水量，终端实际收到的水量另计。"),
    (9,"水账户用水支出",6,"十亿菲律宾比索",[143.86,152.20,178.15,203.65,221.68],"货币流量账户，各部门和住户用水支出。"),
]:
    add(d,name,unit,"water",f"图 {fig}",vals,note)
add(1,"水压力核算中的淡水取用量","十亿立方米","water","图 9 上方正文",[93.08,101.61],
    "SDG 6.4.2 的分子。",start=2024)
add(9,"全国用水效率","菲律宾比索/立方米","water","图 8 上方正文",[231.42,221.48],
    "统计局水账户按单位用水创造的增加值核算。",start=2024)
for name,unit,field,values,old in [
    ("稻谷产量","百万吨","图 4、表 6",[19.96017019,19.75639226,20.05956197,19.09,19.67],"表 2 · Philippines，全国吨数除以一百万"),
    ("稻谷收获面积","百万公顷","图 5、表 8",[4.80507746,4.80459058,4.81581275,4.65,4.75],"表 1 · Area Harvested，公顷除以一百万"),
    ("稻谷单产","吨/公顷","图 6、表 9",[4.15,4.11,4.17,4.11,4.14],"表 1 · Yield per Hectare"),
]:
    add(9,name,unit,"rice25","C 节 · "+field,values,
        "稻谷为未去壳的 palay。2024、2025 年按新闻稿原有精度，面积按收获计次。",refs={
            y:{"source":"rice23","locator":old,"kind":"暂定值" if y==2023 else "公布值"}
            for y in range(2021,2024)})
for d,name,unit,loc,values,note in [
    (7,"一次能源供应总量","百万吨油当量","表 2.7",[70.18,68.29],"能源部能源平衡表，覆盖电力以外的能源。"),
    (9,"捕捞渔业产量","百万吨","图 2.6、表 2.15",[1.85,1.82],"含商业捕捞、地方海洋及内陆捕捞。"),
    (9,"水产养殖产量","百万吨","图 2.7、表 2.16",[2.22,2.18],"包含海藻，不能等同于养殖鱼类产量。"),
    (9,"水资源许可分配量","十亿立方米","图 2.11、表 2.32",[227.27,246.91],"国家水资源委员会许可分配口径，实际取水由水账户另计。"),
    (9,"水资源许可证数量","张","图 2.11、表 2.32",[24408,24854],"按国家水资源委员会公布的许可数量统计。"),
]:
    add(d,name,unit,"env2",loc,values,note,start=2024)
for name,table,values in [
    ("事件报告记录的小型自然灾害", "4.19",[220,139]),
    ("事件报告记录的中型自然灾害", "4.20",[20,34]),
    ("灾情通报记录的中型自然灾害", "4.21",[13,15]),
]:
    add(14,name,"起","haz","表 "+table+" 相关说明",values,
        "只取 2024 年起采用的新规模分级。事件报告与灾情通报统计渠道不同，不合并累加。",start=2024)
for name,unit,value in [
    ("中型自然灾害影响家庭数","百万户",7.73),
    ("中型自然灾害影响人口","百万人",28.15),
    ("中型自然灾害死亡人数","人",221),
    ("中型自然灾害财产损失","十亿菲律宾比索",39.34),
    ("中型自然灾害基础设施损失","十亿菲律宾比索",27.75),
]:
    add(14,"灾情通报所列"+name,unit,"env4" if "损失" in name else "haz",
        "表 4.21 相关说明",[value],"限 15 起中型事件，受影响人口和家庭可能跨事件重复计入。",start=2025)

NEDA = "菲律宾国家经济发展署（NEDA，后改组为 DEPDev）"
source("oda21",NEDA,"2021 Official Development Assistance Portfolio Review Report","2022-11 归档",
       "https://depdev.gov.ph/wp-content/uploads/2022/11/110922_ODA-Report-2021.pdf")
source("oda22",NEDA,"2022 Official Development Assistance Portfolio Review Report","2023-10 归档",
       "https://depdev.gov.ph/wp-content/uploads/2023/10/2022-ODA-Portfolio-Review-Report.pdf")
source("oda23",NEDA,"CY 2023 ODA Portfolio Review · Annex 2-C","2024-08 归档",
       "https://depdev.gov.ph/wp-content/uploads/2024/08/Annex-2-C-Tables-of-Section-2.-The-Annual-ODA-Portfolio-Review.pdf")
source("oda24","菲律宾经济、规划与发展部（DEPDev）","2024 Official Development Assistance Portfolio Review Report","2025-08 归档",
       "https://www.depdev.gov.ph/wp-content/uploads/2025/08/0812025_2024-ODA-Report.pdf")
source("oda25","BusinessMirror（引述 DEPDev 年报）","ODA-funded projects in PHL up by $2B to $41.8B","2026-07-13",
       "https://businessmirror.com.ph/2026/07/13/oda-funded-projects-in-phl-up-by-2b-to-41-8b/",
       "仅取报道转述的 2025 年公开统计数，未转载原文。")
for label,unit,values in [
    ("总承诺额","十亿美元",[32.24,32.40,37.29045,39.61,41.8]),
    ("赠款承诺额","十亿美元",[2.09,2.20,2.22285,2.39,2.1]),
    ("赠款笔数","笔",[297,320,325,315,340]),
    ("贷款笔数","笔",[107,106,113,111,112]),
]:
    add(15,"年度活跃官方发展援助组合"+label,unit,"oda24","执行摘要及 §2.1 Magnitude",values,
        "涵盖当年新签、生效、持续执行或结束的贷款和赠款，跨年有重叠。2023 年金额由百万美元换算，2025 年贷款数为 95 笔项目贷款加 17 笔计划贷款。",
        refs={2021:{"source":"oda21","locator":"PDF 第 10 页 · ODA Portfolio Profile"},
              2022:{"source":"oda22","locator":"第 2 章 · 图 2.1 相邻正文"},
              2023:{"source":"oda23","locator":"表 2.8 · TOTAL"},
              2025:{"source":"oda25","locator":"第 2–5 段","kind":"转引复算值" if label=="贷款笔数" else "转引值"}})
source("icr","世界银行","Philippines National Community Driven Development Program · P127741, ICR00534","2025-06-30")
source("cat","世界银行独立评价局（IEG）","Fourth DRM DPL with a CATDDO · P177125, ICR Review","2025 年评审版",
       "https://documents1.worldbank.org/curated/en/099091725124033734/pdf/P177125-641b5ff4-ff19-426d-a7d0-6002f7a7f192.pdf")
source("rai","世界银行","World Bank Support for the Impacts of Typhoon Rai in the Philippines (Odette)","2021-12-28 简报",
       "https://www.worldbank.org/en/brief/2021/12/28/world-bank-support-for-the-impacts-of-typhoon-rai-in-the-philippines-odette")

section(1,"2021 至 2025 年，重新造林面积从 9.567 万公顷降到 1.886 万公顷，下降主要发生在前两年。水资源压力在五年间从 27.2% 上升到 31.1%，其中 2.6 个百分点的增幅发生在 2025 年。两组指标分别记录林业活动和用水压力，不能据此认定两者存在因果关系。",
        "全国水压力以扣除生态需水后的资源量为分母，无法反映各岛的枯水期供水情况。重新造林面积未扣除毁林或造林失败。","env2 water")
section(2,"2024 年 7 月普查人口为 112,729,484 人，55.2% 居住在城镇。同年住户调查中，53.1% 的家庭使用安全管理供水，另有 44.4% 使用基本供水。合并两档后的 97.5% 会掩盖两者在服务质量上的区别。",
        "普查按人统计，供水调查按户统计。PSA 环境汇编的乡村人数正文与图示不一致，这里只取可核对的城镇比例。","pop env5")
section(3,"马尼拉轻轨 2 号线在防疫限载的 2021 年载客 1,184 万人次，2025 年达到 5,875.5 万人次，较 2024 年约增 10.3%。全年免费乘车约 301 万人次，占客运量的 5.1%。票价优惠和运量变化需要一起看。",
        "单条城市轨道线不能代表全国铁路。2023 年日均量在相邻两份年报中不同，因此只保留可核对的全年量和最高单日量。","lr21 lr23 lr24 lr25")
section(4,"国道网从 2021 年约 3.43 万公里增至 2025 年约 3.57 万公里，期间未铺装路段由 455.25 公里缩短至 247.28 公里。公路部指出，2024 年部分增长来自地方道路转为国道，因而里程增量不能全部算作新建。",
        "不含地方道路。2025 年图 5.5 中的长度标签与正文冲突，总长与铺装长均采用正文约数。铺装分类也不衡量路况。","road env5")
section(5,"PPA 港口 2025 年货物吞吐量约 3.082 亿吨，其中国内货物占 37.2%。滚装车辆达到 1,311 万辆次，比上年增长 15.9%，快于旅客吞吐量的 4.5%。2026 年前三季度，滚装量同比再增 4.5%，同期靠港艘次却下降 3.5%。",
        "港口装卸可重复计入同一次国内运输。采用 2026 年 10 月版季度汇总，取代较早年报的 2025 年初值。PPA 辖区不覆盖全部港口。","ppa21 ppa22 ppa23 ppa24 ppa25 ppa26 ar25")
section(6,"2025 年国内定期航班承运 3,324 万人次，比 2019 年高 12.6%。同期国际定期航班承运 2,910 万人次，仍比 2019 年低 4.7%。两类客流恢复速度不同，单看合计会掩盖跨境市场的缺口。",
        "2019 年基准取自同表，国内 29,535,606 人次、国际 30,528,392 人次。只含定期航班，跨方式换乘的旅客可在多套统计中出现。","cabd cabi cabc")
section(7,"2025 年全国并网毛发电量同比下降 0.4%，离网发电量却上升 16.2%，达到 245.6 万兆瓦时。并网可再生能源发电占比从 22.2% 增至 25.0%，其中水电多发约 272 万兆瓦时，贡献了可再生能源发电净增量的大部分。",
        "技术构成只计算并网部分。离网电量来自能源部单列的供电项目，不能据此估计离网家庭数或停电时长。","doeg doee")
section(8,"2025 年制造业不变价增加值增长 2.5%，当年价增加值占国内生产总值的比重却由 15.7% 降至 15.3%。同期并网工业售电量增长约 1.0%。行业实际产出、名义占比和用电量回答的是三个不同的问题。",
        "工业用电还包括制造业以外的用户，无法用这两组总量直接推断工厂能效。","sp24 sp26 doee")
section(9,"2025 年稻谷收获面积由约 465 万公顷扩大到 475 万公顷，单产从每公顷 4.11 吨升至 4.14 吨，产量恢复到 1,967 万吨。水账户中自用取水的 60.1% 用于电力和蒸汽部门，农林渔业占 27.8%，全国取水量变化不能单归于灌溉。",
        "收获面积按季次累计。取水、许可分配和消耗的定义不同，例如水电用水仍可回流。养殖量包含海藻。","rice23 rice25 water env2")
section(10,"按离岸价统计，2025 年货物出口比上年增加 112.11 亿美元，超过进口增量，全年逆差收窄至 497.22 亿美元。2026 年前三季度出口继续增长，但进口增量更大，逆差由上年同期的 375.68 亿扩大至 471.58 亿美元。",
        "商品贸易按 PSA 口径，和央行国际收支中的货物科目有调整差异。港口按重量统计，也无法直接倒推出贸易金额。","sp24 sp26 ppa25")
section(11,"2025 年实际国内生产总值增长约 4.4%，2026 年前三季度同比增幅约 2.5%。财政方面，2025 年政府利息支出达到 8,641.39 亿比索，占中央政府现金制总支出的 13.5%，高于 2021 年的 9.3%。",
        "国民账户按自然年或标明的累计期统计。财政表用现金制历史栏，2026 年计划可能因后续执行而改变。","sp26 b2023 b2027")
section(12,"2024 年家中可上网的住户占 48.8%，而 10 岁及以上人口中有 67.3% 曾在任意地点使用互联网。同期计算机服务的跨境净收入为 64.02 亿美元，2025 年升至 69.50 亿美元。服务出口表现和住户联网条件需要分别衡量。",
        "住户与个人的调查分母不同，不能相减估算在家外上网的人数。接入类型允许多选，服务贸易差额也不等于营业收入。","net sp24 sp26")
section(13,"按中央政府现金制功能分类，国防支出占总支出的比重在 2021、2022 年均为 4.62%，2023 年升至 5.67%，2024 年回落至 5.40%，2025 年为 6.24%。2026 年计划额为 4,237.48 亿比索，仍占计划总支出的约 6.24%。",
        "只看全国财政功能大类。该定义与部门拨款、以 GDP 为分母的国际军费统计不同，计划不代表实际执行。","b2023 b2024 b2025 b2026 b2027")
section(14,"2025 年灾情通报记载 15 起中型自然灾害，财产损失 393.4 亿比索，基础设施约占 70.5%。同期另一个事件报告渠道记录了 34 起中型自然灾害。若混用两种件数计算平均损失，结论会明显偏低。",
        "2024 年起采用小、中、大三级分类。不同报告渠道不直接相加，财产损失和水资源开发与防洪支出也没有逐项对应关系。","haz env4 b2027")
section(15,"年度活跃官方发展援助组合从 2021 年的 322.4 亿美元升至 2024 年的 396.1 亿美元。2025 年援引主管部门年报的报道给出约 418 亿美元，其中赠款约 21 亿美元。另据央行，海上工作者约占 2025 年银行渠道海外现金汇款的五分之一。",
        "援助组合列的是当年涉及项目的承诺额，跨年可重叠，侨汇则是私人资金流量。2025 年援助数据为二手转引，待核主管部门原表。","oda21 oda22 oda23 oda24 oda25 sp26")

case("海燕台风后的社区恢复机制","2013–2024",
     "2013 年海燕台风（当地名 Yolanda）后，菲律宾将国家社区发展计划扩大到受灾社区。世界银行完工报告第 52 段记载，2014–2015 年有 547 个受灾市镇采用简化的灾害响应程序。该程序在 2020 年疫情期间再次启用。",
     "第 28 段统计的 54,834 个完工子项目覆盖 2015–2024 年的整个计划，包括其他地区和疫情响应，不能全部归为台风重建。","icr")
case("台风与风暴后动用灾害备用融资","2021–2023",
     "2021 年 11 月世界银行批准 5 亿美元的第四期灾害风险管理备用贷款。台风雷伊（Odette）之后，世行简报披露已拨付其中 8,000 万美元。独立评价报告第 2 节记录，雷伊和强热带风暴尼格（Paeng）影响下，该额度到 2023 年 1 月已全部提取。",
     "首批资金已包含在累计提款内，不能重复相加。该工具提供政府流动性，资金到账不代表住房已经修复。","rai cat")
case("地方恢复计划能否转化为资金申请","2021–2024",
     "独立评价报告第 10–11 页追踪了台风、地震等灾害后的 18 个受评省份，其中 11 个提交了恢复与重建计划，以申请国家减灾和管理基金支持。按省份计约为 61%，高于项目设定的 50% 目标。",
     "申请比例衡量的是程序使用情况。评审也指出部分地方无需追加资金，未申请不能简单归因为治理能力不足。","cat")
case("台风蒂诺造成的住房损害","2025-11",
     "菲律宾统计局在表 4.22 中将蒂诺单列为大型事件，记录约 165 万户、596 万人受影响。汇编列出约 5.1 万栋房屋全毁、41.6 万栋部分受损。财产损失为 33 亿比索，其中约 26.4 亿为基础设施损失。",
     "该口径反映灾情通报中的受损存量，没有逐户跟踪复建进度。与中型事件合计分开。","haz env4")
case("客运与滚装车辆恢复速度不同","2021–2025",
     "2021 至 2025 年，PPA 旅客吞吐量增至原来的约 3.57 倍，滚装车辆则增至约 1.89 倍。若只看 2024 至 2025 年，滚装量增速反而较快。起始年份选在疫情低谷，会显著影响对两类交通恢复的判断。",
     "2025 年报第 24 页列出货量 307,644,944 吨、旅客 82,421,165 人次。后续 10 月版季度汇总分别为 308,153,124 吨和 82,315,761 人次，本专题采用后者。","ppa21 ppa24 ppa25 ar25")

PROFILE = {
    "id":"PHL", "title":"菲律宾", "local":"Republika ng Pilipinas",
    "lead":("2025 年菲律宾港务局统计的滚装车辆超过 1,310 万辆次，增长快于客流。"
            "同年离网发电量增长 16.2%，并网发电量却略有下降。"
            "分开看港口运输、电力供应和灾后恢复，能更清楚地理解群岛间的民生联系。"),
    "sources":SOURCES, "sections":SECTIONS,
    "series":sorted(SERIES,key=lambda row:row["domain"]), "cases":CASES,
}


def render():
    return (json.dumps(PROFILE, ensure_ascii=False, allow_nan=False, indent=2)+"\n").encode("utf-8")


if __name__ == "__main__":
    (HERE / "profile.json").write_bytes(render())
