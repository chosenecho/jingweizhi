"""Build the USA snapshot offline, using only Python 3.12 standard library."""
import json
from pathlib import Path
from statistics import mean

from extract import URLS, YEARS

BASE = Path(__file__).resolve().parent
D = json.loads((BASE / "facts.json").read_text(encoding="utf-8"))
sources, series = [], []
FY = "联邦财年（上年10月至当年9月）"
ANNUAL = "自然年"
PUBLIC = "仅摘录公开统计事实，保留来源和口径。第三方资料及标识另依原权利声明。"
CENSUS = "美国人口普查局（Census Bureau）"
BTS = "美国交通统计局（BTS）"
FHWA = "美国联邦公路局（FHWA）"
OMB = "美国行政管理和预算局（OMB）"
NOAA = "美国国家海洋和大气管理局（NOAA / NCEI）"
EIA = "美国能源信息署（EIA）"

def source(sid, org, title, link, date, terms=PUBLIC):
    sources.append(dict(id=sid, org=org, title=title, url=URLS.get(link, link),
                        released=date, terms=terms, sha256=D["hashes"].get(link)))

def add(domain, name, unit, values, src, locator, note="", kind="公布值", period=ANNUAL, refs=None):
    if not isinstance(values, dict):
        values = dict(zip(YEARS, values, strict=True))
    v = {str(k): int(n) if int(n) == n else n for k,n in sorted(values.items())}
    s = dict(domain=domain, name=name, unit=unit, period=period, kind=kind, source=src,
             locator=locator, values=v, note=note)
    if refs:
        s["refs"] = {str(k):x for k,x in refs.items()}
    series.append(s)

source("temp", NOAA, "Climate at a Glance · Contiguous U.S. January–December Average Temperature", "noaa.csv", "2026-12-14 查询版")
source("rain", NOAA, "Climate at a Glance · Contiguous U.S. January–December Precipitation", "noaa2.csv", "2026-12-14 查询版")
source("pop", CENSUS, "NST-EST2025-ALLDATA · Annual Population Estimates and Components of Resident Population Change", "pop3.csv", "2026-01-27 · Vintage 2025")
source("metro", CENSUS, "CBSA-MET-EST2025-POP · Annual Estimates of the Resident Population for Metropolitan Statistical Areas", "metro.xlsx", "2026-03-26 · Vintage 2025")
source("bts", BTS, "Monthly Transportation Statistics · crem-w557", "bts.csv", "2026-12-11", "BTS 数据集标注 Public Domain U.S. Government。仅使用全国统计事实和自行汇总的指标，行业原始资料权利另计。")
source("btsmeta", BTS, "Monthly Transportation Statistics · data dictionary", "https://data.bts.gov/Research-and-Statistics/Monthly-Transportation-Statistics/crem-w557", "2026-12-11")
for sid,code,title in [
    ("railp","n8yb-nfqs","Intercity Passenger Rail Travel – Passengers"),
    ("railm","mmn6-892i","Intercity Passenger Rail Travel – Passenger-Miles"),
    ("truck","fdsx-2s48","Truck Tonnage Index – Seasonally Adjusted"),
    ("water","36vv-umxp","U.S. Waterway Tonnage"),
    ("airi","kzni-a7vm","Air Cargo – International"),
    ("aird","u8i5-iu8e","Air Cargo – Domestic"),
]:
    source(sid, BTS, title, f"https://data.bts.gov/api/views/{code}.json", "2026-12-14 核对字段定义")
source("tsar", BTS, "Transportation Statistics Annual Report 2025", "https://www.bts.gov/sites/bts.dot.gov/files/2026-05/BTS_TSAR-2025_Annual-Report.pdf", "2026-05 站点文件版本")
source("hm", FHWA, "Highway Statistics 2024 · HM-220 Public Road and Street Length, 1980–2024", "https://highways.fhwa.dot.gov/sites/fhwa.dot.gov/files/highway_statistics_2024_hm220.pdf", "2025-11")
for y in [2022,2023,2024]:
    tail = "policy/policyinformation/statistics/2022/pdf/vm1.pdf" if y==2022 else f"highway_statistics_{y}_vm1.pdf"
    source(f"vm{y}", FHWA, f"Highway Statistics {y} · VM-1 Annual Vehicle Distance Traveled in Miles and Related Data", "https://highways.fhwa.dot.gov/sites/fhwa.dot.gov/files/"+tail, "2026-02" if y==2024 else "2025-03")
source("en", EIA, "Monthly Energy Review · Table 1.1 Primary Energy Overview", "eia.csv", "2026-11-24")
source("gen", EIA, "Monthly Energy Review · Table 7.2a Electricity Net Generation, Total (All Sectors)", "eia2.csv", "2026-11-24")
source("fed", "美联储理事会（FRB）", "G.17 · Industrial Production, Seasonally Adjusted · 2026 Annual Revision", "fedrev.txt", "2026-11-24 · 2022=100")
source("fedrev", "美联储理事会（FRB）", "Industrial Production and Capacity Utilization · 2026 Annual Revision", "https://www.federalreserve.gov/releases/g17/revisions/20261124/defaultrev.htm", "2026-11-24")
for y,date in zip(range(2022,2026), ["2023-01-12","2024-01-12","2025-01-10","2026-01-12"]):
    source(f"ag{y}", "美国农业部国家农业统计局（USDA NASS）", f"Crop Production {y} Summary", f"agr{y%100}.pdf", date)
source("ft", CENSUS + "、经济分析局（BEA）", "U.S. International Trade in Goods and Services, 1992–Present", "trade_latest.xlsx", "2026-12-08 · 含2026年10月")
for k,t in [(1,"1.1 Summary of Receipts, Outlays, and Surpluses or Deficits"),(3,"3.2 Outlays by Function and Subfunction"),(9,"9.7 Summary of Outlays for the Conduct of Research and Development")]:
    source(f"omb{k}", OMB, "FY 2027 Historical Tables · "+t, f"omb{k}.xlsx", "2026-04-03")
source("mts", "美国财政部财政服务局", "Final Monthly Treasury Statement · FY 2026 Through September 30", "treasury3.pdf", "2026-10 · 2026财年终报")
for y in YEARS:
    source(f"acs{y}", CENSUS, f"American Community Survey {y} · 1-Year Table B28002 · Presence and Types of Internet Subscriptions in Household", f"acs{y}.dat", f"{y} 年单年估计版")
source("fires", "美国国家跨部门消防中心（NIFC）", "Wildfires and Acres · Total Wildland Fires and Acres (1983–2025)", "fires.html", "截至2025年度，2026-12-14 核对")
source("ian", "美国联邦紧急事务管理局（FEMA）", "Hurricane Ian: Two Years into Recovery", "https://www.fema.gov/print/pdf/node/684913", "2024-09-19")
source("balt", "马里兰州政府、港务局", "Governor Moore Announces New Port of Baltimore Records, Continuing Historic Recovery Following Key Bridge Collapse", "https://mpa.maryland.gov/Press%20Releases/Press01292026.pdf", "2026-01-29")
source("amtrak", "美国国家铁路客运公司（Amtrak）", "Amtrak FY26 Ridership", "https://media.amtrak.com/wp-content/uploads/2026/11/FY26-Year-End-Ridership-Fact-Sheet.pdf", "2026-11 · FY2026")

# The climate product covers the contiguous United States, not all states.
add(1,"美国本土相连地区年平均气温","℃",{y:round((v-32)*5/9,2) for y,v in D["noaa"].items()},"temp","110/tavg · 12月结束的12个月，Value 列","相连48州及哥伦比亚特区。华氏度减32后乘5/9。","换算值")
add(1,"美国本土相连地区年降水量","毫米",{y:round(v*25.4,2) for y,v in D["noaa2"].items()},"rain","110/pcp · 12月结束的12个月，Value 列","区域平均年累计降水，英寸乘25.4。","换算值")
for tag, title in [("POPESTIMATE","常住人口"),("NPOPCHG_","常住人口净增量"),("BIRTHS","出生人数"),("DEATHS","死亡人数"),("NATURALCHG","人口自然增长量"),("INTERNATIONALMIG","国际净迁入人数")]:
    add(2,title,"人",D["pop"][tag],"pop",f"SUMLEV=010 · {tag}YYYY","统一使用2025版基准和回溯修订。","估计值","7月1日" if tag=="POPESTIMATE" else "上年7月1日至当年7月1日")
add(2,"都会统计区常住人口","人",D["metro"],"metro","CBSA-MET-EST2025-POP · 第6行 D:H","按2023年7月划定的都会统计区，包含区内非建成区居民。","估计值","7月1日")
add(2,"都会统计区常住人口占比","%",[round(100*m/n,2) for m,n in zip(D["metro"],D["pop"]["POPESTIMATE"])],"metro","第6行 ÷ 第5行 × 100","都会统计区与城市建成区的范围不同。","复算值","7月1日")

def bts(code, y, end=12):
    pos = list(D["fields"]).index(str(code))
    v = [D["bts"][f"{y}-{m:02}"][pos] for m in range(1,end+1)]
    if any(n is None for n in v):
        raise ValueError(f"Missing monthly data {code} / {y}")
    return sum(v)

def field(code):
    return D["fields"][str(code)]

def flow(domain, code, title, unit, note, end=None, scale=1):
    def total(y, m):
        return round(bts(code, y, m)/scale, 3)
    add(domain,title,unit,[total(y,12) for y in YEARS],"bts",field(code)+" · 逐月求和",note,"月度汇总")
    if end:
        add(domain,title+f"（1至{end}月）",unit,{y:total(y,end) for y in (2025,2026)},"bts",field(code)+f" · 前{end}个月求和",note,"同期汇总",f"自然年1至{end}月")

railnote="Amtrak 与阿拉斯加铁路运营统计，排除通勤和观光铁路。"
flow(3,100,"城际铁路旅客发送量","人次",railnote,9)
flow(3,101,"城际铁路旅客周转量","人英里",railnote)
flow(3,102,"城际客运列车运行里程","列车英里","BTS 运营统计，列车运行距离与线路里程不同。")
add(3,"城际铁路旅客平均乘距","英里/人次",[round(bts(101,y)/bts(100,y),2) for y in YEARS],"bts","Passenger Rail Passenger Miles ÷ Passenger Rail Passengers · 先分别求全年合计",railnote,"复算值")
flow(3,10,"城市轨道及通勤铁路上车量","人次","按统计范围变化调整。含地铁、通勤铁路、轻轨、有轨电车等，换乘可重复计次。")
flow(3,12,"铁路发送整车货物车数","车","BTS按美国铁路协会（AAR）周报分配到各月，可能与协会按整周汇总的总量不同。",10)
flow(3,11,"铁路联运发送箱及挂车数","个","每个联运集装箱或挂车计一个单位，不能直接换算为标准箱或吨。",10)
add(3,"Amtrak 财年旅客量","人次",{2025:34528695,2026:37067685},"amtrak","第1页 · Amtrak Total，FY25、FY26","仅此运营商，与BTS城际铁路自然年统计范围不同。",period="运营财年（上年10月至当年9月）")
for label,vals,tag in [("一级货运铁路系统里程",[91285,91089],"Class I rail"),("Amtrak 系统里程",[21220,21383],"Amtrak")]:
    add(3,label,"英里",dict(zip([2022,2023],vals)),"tsar","表1 · "+tag,"按报告所列美国境内系统里程，各系统可共线，不能相加。",period="报告所列年度")

# FHWA VM-1: the year before the title year is also included in each source table.
road = [
    # year, all, rural, urban, light, bus, single-unit truck, combination truck, all person-miles
    (2021,3132411,984281,2148130,2768999,16744,131637,195389,5344984),
    (2022,3196191,1025711,2170481,2822664,18490,136224,195049,5039542),
    (2023,3246817,1008560,2238257,2879076,17701,134101,195758,5103815),
    (2024,3294031,1024845,2269186,2924107,18083,137080,192520,5183762),
]
for idx,(name,col) in enumerate([
        ("公路机动车行驶总里程","Total Rural and Urban · All Motor Vehicles"),
        ("乡村道路机动车行驶里程","All Rural · All Motor Vehicles"),
        ("城市道路机动车行驶里程","All Urban · All Motor Vehicles"),
        ("公路轻型车辆行驶里程","Total Rural and Urban · All Light Duty Vehicles"),
        ("公路巴士行驶里程","Total Rural and Urban · Buses"),
        ("公路单体货车行驶里程","Total Rural and Urban · Single-Unit Trucks"),
        ("公路组合货车行驶里程","Total Rural and Urban · Combination Trucks"),
        ("公路机动车人员出行周转量","Person-miles of travel · All Motor Vehicles")], 1):
    vals = {r[0]:r[idx] for r in road}
    refs = {2021:{"source":"vm2022"},2022:{"source":"vm2023"}}
    note = "FHWA 年表估计，类别分项存在舍入差。"
    if idx in [1,2,3]:
        a,r = bts(13,2025), bts(14,2025)
        vals[2025] = [a,r,a-r][idx-1] / 1e6
        refs[2025] = dict(source="bts", locator="Highway Vehicle Miles Traveled · "+["All Systems","Total Rural","All Systems − Total Rural"][idx-1]+" · 月合计÷100万",kind="月度估计汇总")
        note += "2025年改用BTS月度序列，城市里程由总量减去乡村量，后续或有修订。"
    elif idx == 8:
        note += "载客率估计方法可能变化，单体与组合货车每车英里按1人英里计。"
    add(4,name,"百万人英里" if idx==8 else "百万车英里",vals,"vm2024","VM-1 · "+col,note,"年度估计",refs=refs)
for title,k,v in [
    ("公共道路及街道总长度","Total",[4187440,4197446,4199209,4208454]),
    ("乡村公共道路长度","Rural Total",[2935666,2944672,2944124,2956618]),
    ("城市公共道路长度","Urban Total",[1251773,1252774,1255085,1251836]),
    ("州际公路长度","Rural Interstate + Urban Interstate",[29367+19152,29382+19223,29109+19306,29462+19368])]:
    add(4,title,"英里",dict(zip(range(2021,2025),v)),"hm","HM-220 · "+k,"道路长度按线路计，不按车道数量加权。原表取整会使分项和相差1英里。","复算值" if "+" in k else "公布值")
flow(4,9,"固定线路公交上车量","人次","含通勤巴士、一般公交、快速公交与无轨电车，已调整统计范围，换乘可重复计次。")
for code,title in [(115,"加拿大方向入境货车通行量"),(119,"墨西哥方向入境货车通行量")]:
    flow(4,code,title,"车次","入境次数，含同车多次通行，不等于车辆数、货物票数或运输重量。")
add(4,"公路货运吨位相对指数","2021年均=100",[round(100*bts(124,y)/bts(124,2021),2) for y in YEARS],"bts","Truck tonnage index · 各年月均÷2021年月均×100","BTS 根据美国卡车运输协会样本编制的季调指数，本专题重新定基。","复算值")
add(4,"公路机动车行驶总里程（1至8月）","百万车英里",{y:bts(13,y,8)/1e6 for y in (2025,2026)},"bts",field(13)+" · 前8个月合计÷100万","按同期月度估计比较。","同期汇总","自然年1至8月")
flow(5,106,"美国内河水道货运量估计","百万短吨","依据船闸运行等资料估计，可修订。不含五大湖、沿海和远洋水运。",10,1e6)
for code,title in [(127,"美国航空公司客运总量"),(131,"美国航空公司国内线客运量"),(129,"美国航空公司国际线客运量")]:
    flow(6,code,title,"人次","BTS 航空公司客流，未经季节调整。只计美国承运人，分项按月取整。",8 if code==127 else None)
for code,tag in [(125,"国内线"),(123,"国际线")]:
    add(6,"美国航空公司"+tag+"货邮周转相对指数","2021年=100",[round(100*bts(code,y)/bts(code,2021),2) for y in YEARS],"bts",field(code)+" · 年合计÷2021年合计×100","含定期及非定期货运与邮件。原表列名标注的数量级与原始数值不一致，仅比较同列相对变化。","复算值")
for dom,code,title in [(4,36,"公路与街道"),(5,39,"水运"),(6,45,"航空运输"),(9,24,"供水"),(9,27,"废水处理")]:
    flow(dom,code,"州及地方政府"+title+"建设完成额","百万美元","人口普查局建设工程完成额调查，按当期价格计算，限州和地方政府。",scale=1e6)
for code,tag in [(132,"美加墨跨境货物贸易总额（美国一侧）"),(133,"美墨双边跨境货物贸易额"),(135,"美加双边跨境货物贸易额")]:
    flow(10,code,tag,"百万美元","按BTS跨境货物流统计，进出口双向合计。不可直接与国际收支口径的货物净出口比较。",scale=1e6)
# The official framework was revised. Keep the cross-section separate from earlier editions.
for domain,mode,tag,weight,value in [(10,"所有方式","Total",19895,24908),(4,"卡车","Truck",12844,18079),(3,"铁路","Rail",1533,752),(5,"水运","Water",772,363),(6,"航空及航空联运卡车","Air, air and truck",7,809),(10,"多式联运和邮递","Multiple modes and mail",634,3333)]:
    for what,x,unit,c in [("货物重量",weight,"百万短吨","Tons"),("货物价值",value,"十亿美元","Value")]:
        add(domain,"货运分析框架 · "+mode+what,unit,{2024:x},"tsar",f"表12 · {tag} · {c} / Total","含国内及进出口运输，剔除境外起讫的过境货物。多种方式运输单列，跨版本不宜比较。货值以当年价格计算。","模型估计")


for code, title in [("TEPRBUS","一次能源总产量"),("FFPRBUS","化石能源产量"),("REPRBUS","可再生能源产量"),("TETCBUS","一次能源总消费量"),("TEIMBUS","一次能源进口量"),("TEEXBUS","一次能源出口量"),("TENIBUS","一次能源净进口量")]:
    add(7,title,"千万亿英热单位",D["eia"][code],"en","表1.1 · "+code+" · YYYY13","1单位为10¹⁵ Btu。净进口量等于进口减出口，负值表示净出口，生产与消费间还有库存和其他调整。")
for code, title in [("ELETPUS","合计"),("CLETPUS","煤炭"),("NGETPUS","天然气"),("NUETPUS","核能"),("HVETPUS","常规水电"),("SOETPUS","太阳能"),("WYETPUS","风能")]:
    add(7,"全行业净发电量 · "+title,"吉瓦时",D["eia"][code],"gen","表7.2a · "+code+" · YYYY13","原单位百万千瓦时，数值等于吉瓦时。未含小型光伏，展示的分项未穷尽全部电源。")
for code,name in [("B50001","工业生产总指数"),("GMF","制造业生产指数"),("GMFD","耐用品制造业生产指数"),("GMFN","非耐用品制造业生产指数"),("G334","计算机及电子产品生产指数"),("G3342","通信设备生产指数"),("G3344","半导体及其他电子元件生产指数"),("G3361T3","机动车及零部件生产指数"),("G311A2","食品饮料及烟草生产指数")]:
    v = D["fed"][code]
    add(8,name,"2022年=100",{str(y):round(mean(v[str(y)]),2) for y in YEARS},"fed","ip_sa · "+code+" · 季调月指数算术平均","使用2026年11月修订版。生产指数反映实际产出变化，制造业按 NAICS 划分。","月均复算")
    if code in ["GMF","G3344"]:
        add(8,name+"（1至10月）","2022年=100",{str(y):round(mean(v[str(y)][:10]),2) for y in [2025,2026]},"fed","ip_sa · "+code+" · 前10个月季调指数算术平均","采用同版修订序列。","同期复算","自然年1至10月")
for key,name,label in [("Corn","籽粒玉米","Corn for grain"),("Soybeans","大豆","Soybeans for beans"),("Wheat","小麦","Wheat, all"),("Rice","稻谷","Rice")]:
    for fieldname,title,unit,tag in [("output","产量","公吨","Production"),("harvest","收获面积","公顷","Area harvested"),("yield","单位面积产量","公吨/公顷","Yield")]:
        def where(page):
            return f"第{page+int(fieldname!='harvest')}页 · Metric Units · {label} · {tag}"
        refs = {y:dict(source=f"ag{y+1}",locator=where(page)) for y,page in zip([2021,2022,2023],[94,95,96])}
        add(9,name+title,unit,D["agr"][key][fieldname],"ag2025",where(96),"公制表。2021至2024年取次年摘要的回溯列，2025年取当年摘要，单产按原表保留两位小数。","农业部估计","作物年度",refs)
for i,tag in enumerate(["货物与服务贸易差额","货物贸易差额","服务贸易差额","货物与服务出口额","货物出口额","服务出口额","货物与服务进口额","货物进口额","服务进口额"]):
    col = "BCDEFGHIJ"[i]
    add(10,tag,"百万美元",{y:v[i] for y,v in D["trade"].items()},"ft",f"exhibit_history · 各年 Jan. - Dec. 行 · {col} 列","国际收支口径，季调后当期美元。差额为出口减进口，分项可有舍入差。")
    if i==0:
        add(10,tag+"（1至10月）","百万美元",{y:v[i] for y,v in D["trade_ytd"].items()},"ft","exhibit_history · B列 · 各年前10个月加总","同为国际收支口径，逐月加总与已公布的同期小计可能因舍入略有差异。","同期汇总","自然年1至10月")
def fiscal(domain, name, vals, src, locator, note, mts=None):
    v = dict(zip(YEARS,vals,strict=True))
    refs = {}
    if mts:
        if isinstance(mts,int):
            v[2026] = D["mts"]["balance"][mts-1] * (-1 if mts==3 else 1)
            loc = "表1 · FY 2026 Year-to-Date · "+["Receipts","Outlays","Deficit/Surplus，符号反转"][mts-1]
        else:
            v[2026] = D["mts"][mts][0]
            loc = "表9 · Fiscal Year to Date · "+mts
        refs[2026] = dict(source="mts",locator=loc,kind="财年终报")
        note += "2026年接财政部年终报，往年沿用OMB版本。"
    add(domain,name,"百万美元",v,src,locator,note,"财年实绩",FY,refs)
for i,title in enumerate(["联邦财政收入","联邦财政支出","联邦财政收支差额"]):
    fiscal(11,title,[v[i] for v in D["omb1"]],"omb1","表1.1 · Total · "+"BCD"[i]+"列","名义金额，收支差额为收入减支出。",i+1)
for row,domain,title,tag,mts in [
    (16,13,"联邦国防职能净支出","050 · Total, National Defense","National Defense"),
    (18,15,"国际发展及人道主义援助净支出","151",None),
    (19,15,"国际安全援助净支出","152",None),
    (20,15,"外交事务执行净支出","153",None),
    (21,15,"国际信息与交流活动净支出","154",None),
    (22,15,"国际金融项目净支出","155",None),
    (23,15,"联邦国际事务净支出","150 · Total, International Affairs","International Affairs"),
    (56,4,"联邦地面运输职能净支出","401",None),
    (57,6,"联邦航空运输职能净支出","402",None),
    (58,5,"联邦水运职能净支出","403",None),
    (60,11,"联邦交通运输职能净支出","400 · Total, Transportation","Transportation"),
    (64,14,"联邦灾害救济与保险净支出","453",None),
    (124,11,"联邦净利息支出","900 · Total, Net Interest","Net Interest")]:
    fiscal(domain,title,D["omb3"][str(row)],"omb3",f"表3.2 · 第{row}行 · {tag}","按联邦预算职能分类，负值表示该项净收入。",mts)
for j,title in [(0,"非国防研发"),(1,"研发")]:
    add(12,"联邦"+title+"支出（当年价）","百万美元",[v[j] for v in D["omb9"]],"omb9","表9.7 · "+"CD"[j]+"列","联邦开展研发活动的支出，不含全部企业和地方研发经费。","财年实绩",FY)
    add(12,"联邦"+title+"支出（不变价）","十亿美元（2017财年价）",[v[j+3] for v in D["omb9"]],"omb9","表9.7 · "+"FG"[j]+"列","以2017财年不变价计量。","财年实绩",FY)
for k,title in [("E001","全国家庭户总量"),("E004","订阅任一种宽带的家庭户数"),("E006","仅订阅移动数据的家庭户数"),("E007","订阅有线宽带的家庭户数"),("E013","没有互联网接入的家庭户数")]:
    refs = {y:{"source":f"acs{y}"} for y in range(2021,2025)}
    add(12,title,"户",[r[k] for r in D["acs"]],"acs2025","B28002 · 0100000US · B28002_"+k,"美国社区调查全国估计。任一种宽带包括移动数据，有线宽带含有线电视网络、光纤或DSL，多项订阅可以重叠。","抽样估计","自然年单年调查",refs)
add(12,"家庭户宽带订阅率","%",[round(r["E004"]/r["E001"]*100,2) for r in D["acs"]],"acs2025","B28002 · 0100000US · E004 ÷ E001 × 100","家庭订阅率与可提供服务的地址覆盖率不同。","复算估计","自然年单年调查",refs)
for i,name,unit in [(0,"野火发生起数","起"),(1,"野火过火面积","英亩")]:
    add(14,name,unit,{y:v[i] for y,v in D["fires"].items()},"fires","Total Wildland Fires and Acres · "+["Fires","Acres"][i],"全国野火统计，未由过火面积推断经济损失。")


source("tsi", BTS, "Methodology for the Transportation Services Index · Freight: Rail and Waterborne Trade", "https://www.bts.gov/learn-about-bts-and-our-work/statistical-methods-and-policies/technical-note-tsi-documentation", "2026-12-14 核对方法说明")
source("helene","美国能源部（DOE）","Hurricane Helene · Situation Report 8","https://www.energy.gov/sites/default/files/2024-10/Hurricane%20Helene%20Situation%20Report%208.pdf","2024-10-04")
sections = []
def section(domain, text, limit, refs):
    sections.append(dict(domain=domain, text=text, limit=limit, sources=refs.split()))

section(1,
    "2021至2025年，美国本土相连地区最暖和降水最多的年份都是2024年。按气候序列换算，2025年平均气温为12.56℃，比上年低约0.48℃，降水量为745.49毫米，比上年少58.17毫米。五年中降水最少的年份是2022年，只有722.63毫米。",
    "区域平均值掩盖了各流域及季节差异。范围不含阿拉斯加和夏威夷，五年窗口也不足以判别长期气候趋势。","temp rain")
section(2,
    "截至2025年7月1日，美国常住人口约3.418亿，过去一年净增178.1万。与上一统计年度相比，国际净迁入由273.4万降至126.2万，自然增长却从51.4万略升至51.9万。人口增量收窄主要来自净迁入回落。按统一边界估计，都会统计区容纳了86.44%的常住人口。",
    "人口变动采用年中到年中的区间。都会统计区按县及县级等同区域划分，包含周边乡村，不能直接当作建成区城市化率。","pop metro")
section(3,
    "2021至2025年，城际铁路年客流从1,591万升至3,482万人次，客运周转量从36.24亿增至70.24亿人英里。人次增长快于周转量，平均乘距从228英里降至202英里。货运恢复较慢，2025年联运箱及挂车数回到1,408万个，较2021年仅多约3.1万个。2026年前10个月，联运量同比增长4.7%，整车车数增长2.7%。",
    "BTS的城际铁路包括Amtrak与阿拉斯加铁路。运营商财年、自然年及城市轨道上车次数各自单列。整车与联运箱挂车按不同单位计量，均不能直接换为吨数。","bts btsmeta railp railm tsi amtrak tsar")
section(4,
    "2024年城市道路占公共道路总长度的29.7%，却承担68.9%的机动车行驶里程。单体和组合货车共行驶3,296亿车英里，占全部行驶里程约10%。同年货运分析框架按单一方式归类，卡车承担64.6%的货物重量、72.6%的货值。2025年全路网月度行驶量合计3.324万亿车英里。",
    "一辆车行驶一英里计一车英里，不能代替客货周转量。2025年采用月度序列，车型和路网长度明细仅列到核实的2024年。多式联运中的卡车接驳单列。","hm vm2022 vm2023 vm2024 bts btsmeta truck tsar omb3")
section(5,
    "美国内河水道估计货量从2021年的4.675亿短吨逐年降至2025年的4.133亿短吨。2026年前10个月为3.457亿短吨，较上年同期增加80万短吨，降势在这段时间内趋缓。2024年货运分析框架列出7.72亿短吨水运货物，范围与内河月报不同。",
    "内河估计不含五大湖、沿海和远洋，最近月份可修订。货运分析框架把部分水陆联运单列，两个总数不能直接相减推算海运量。","bts water tsi tsar omb3")
section(6,
    "2025年美国航空公司承运旅客约9.72亿人次，比2024年少1,079.4万人次。其中国内线减少1,075.2万人次，国际线仅减少4.2万人次。以2021年货邮周转量为100，2025年国内线降到88.25，国际线为95.03，国内线降幅更大。2026年前8个月总客流同比再降0.9%。",
    "客运按美国承运人统计，不能等同于美国机场全部旅客。货邮列的单位标注与原始数量级不一致，只列同列变化指数，且含非定期航班。","bts btsmeta aird airi tsar omb3")
section(7,
    "2025年一次能源产量增长3.4%，消费增长2.0%，净出口由9.15增至11.10千万亿英热单位。发电结构也在变化，太阳能净发电量增长34.5%，煤电增长13.0%，天然气发电量下降3.3%。尽管如此，天然气仍占表内总净发电量约40.8%。",
    "能源平衡包含库存及其他调整。发电表的太阳能不含小型光伏，不宜把这一列直接当作全部光伏发电量。","en gen")
section(8,
    "按美联储2026年11月重定基后的数据，制造业生产指数2025年平均为100.03，接近2022年水平。同期半导体及其他电子元件达到118.23，机动车及零部件为97.18。2026年前10个月，半导体及其他电子元件指数同比增加约8.5%，制造业整体仅增加约0.9%。",
    "按季调后的月度实际生产指数取算术平均，行业权重不同，不能把子行业指数相加推算制造业总量或名义销售额。","fed fedrev")
section(9,
    "2025年籽粒玉米产量达4.323亿公吨，同比增加14.3%。收获面积扩大9.9%，每公顷产量提高4.0%，两项变化共同推高总产。大豆单产虽提高4.4%，收获面积却减少6.7%，总产反降2.6%。同年州与地方政府供水建设完成额约338亿美元，废水处理建设完成额约308亿美元。",
    "产量采用各年度摘要的公制回溯数据，随后仍可能修订。供水工程的名义完成额覆盖多种用户，不能据此推算农业灌溉用水。","ag2022 ag2023 ag2024 ag2025 bts btsmeta")
section(10,
    "2025年美国货物逆差为1.260万亿美元，服务顺差为3,276.6亿美元，抵消约26.0%的货物逆差。货物和服务合计逆差为9,319.6亿美元。2026年前10个月合计逆差较上年同期收窄约103亿美元。另按BTS跨境货运统计，2025年美墨双向货值增长3.9%，美加货值下降6.4%。",
    "国际收支统计与跨境运输统计的覆盖范围和计价规则不同。货运分析框架更新后，各运输方式的重量及货值只作同版2024年横向比较。","ft bts tsar")
section(11,
    "从2021至2025财年，联邦净利息支出由3,523亿美元增至9,701亿美元。2026财年终报显示净利息已超过1万亿美元，约占全部联邦支出的14.2%。当年收入5.40万亿美元、支出7.40万亿美元，两项相减后赤字约1.99万亿美元。",
    "联邦财年截至9月底。2021至2025年沿用OMB历史表，2026年接财政部终报，后者对上年数字有追溯调整。所有金额均为当年价。","omb1 omb3 mts")
section(12,
    "2021至2025年家庭户宽带订阅率从90.14%升至93.96%。2025年仍有约1,759万户只订阅移动数据，占全国家庭户的13.1%。联邦非国防研发支出在2025财年按当年价上升0.4%，按2017财年价格则由701亿美元降至686亿美元。",
    "美国社区调查的宽带包括移动数据，订阅率不反映网速、价格或地理覆盖。调查为年度抽样估计，金额按联邦财年列示。","acs2021 acs2022 acs2023 acs2024 acs2025 omb9")
section(13,
    "按联邦预算职能分类，2025财年国防净支出为9,161.4亿美元，占联邦支出约13.07%。2026财年终报列9,651.6亿美元，占比约13.05%。按该终报同表回列的2025年比较数9,166.49亿美元计算，同比名义增长5.3%。",
    "仅列全国年度财政支出。国防职能包括多个机构的相关支出，不能替代单一部门的拨款、预算授权额或实际购买力。","omb1 omb3 mts")
section(14,
    "2025年记录野火77,850起，比上年增加20.0%，过火面积却从892万英亩降至513万英亩。总面积除以起数，平均每起由138英亩降至66英亩。单看起数会遗漏火灾规模的变化。同期联邦灾害救济与保险职能支出为628亿美元。",
    "平均面积不能代表典型火灾规模，极端事件可能显著影响均值。联邦支出还涉及其他灾种和往年事件，不是当年野火损失。","fires omb3")
section(15,
    "2025财年国际发展与人道主义援助净支出约300亿美元，比上年减少19.6%。同期国际金融项目为负149亿美元，使国际事务职能净支出低于部分正支出的简单合计。2026财年该职能总额回升至480亿美元，尚不能从总数判断人道主义援助是否同步回升。",
    "按美国联邦预算职能记录净支出，不等同于国际发展援助统计中的承诺额或受援方到账额。终报仅用到职能总项，分项止于2025财年。","omb3 mts")


cases = [
    dict(name="飓风伊恩后的家庭援助",date="2022年9月至2024年9月",
         text="飓风伊恩于2022年9月登陆佛罗里达。至两周年前，FEMA记录约11.5亿美元援助覆盖387,139户家庭，用于房屋维修、住宿、租房等。另有约23亿美元用于向地方政府等报销应急、清运和基础设施修复费用。",
         limit="按2024年9月19日披露的累计援助口径，受助户数不能代表全部受灾户或已完成重建的家庭。",sources=["ian"]),
    dict(name="飓风海伦过后一周的电力恢复",date="2024年9月27日至10月4日",
         text="美国能源部报告显示，受灾地区停电用户在9月27日达到约460万户，到10月4日上午约有74万户仍处于停电状态。与高峰相比，停电用户数减少约84%。",
         limit="区域同一时点的停电账户数会随抢修和新增停电变化，无法由此推算逐户停电时长或全部恢复日期。",sources=["helene"]),
    dict(name="巴尔的摩港货轮到访量恢复",date="2023至2025年",
         text="2024年大桥事故影响港口运营。马里兰州政府统计显示，2025年公营和私营码头合计接待货船2,223艘次，超过2023年创下的2,137艘次，增加86艘次，约4.0%。",
         limit="比较的是货船到访次数。到访次数创新高，不能据此断定吞吐吨数、港区营业收入和周边陆路出行均已恢复。",sources=["balt"]),
]

profile = dict(id="USA",title="美国",local="United States",
               lead="2021至2025年，美国城际铁路客流翻了一倍多，铁路联运箱及挂车数却只略高于起点。2024年，城市道路占公共道路总长度不到三成，承担了近七成机动车行驶里程。按同一年的货运分析框架，卡车运送的货物按重量占近三分之二，按价值占七成以上。",
               sources=sources,sections=sections,series=sorted(series,key=lambda s:s["domain"]),cases=cases)

if __name__ == "__main__":
    (BASE / "profile.json").write_text(json.dumps(profile, indent=2, ensure_ascii=False, allow_nan=False) + "\n",encoding="utf-8")
    print(f"USA · {len(sources)} sources · {len(series)} series · {sum(len(s['values']) for s in series)} observations")

