"""Build the Israeli national statistical profile without network or packages."""
import json
from pathlib import Path
from extract import URLS, YEARS, issue

BASE = Path(__file__).resolve().parent
D = json.loads((BASE / "facts.json").read_text(encoding="utf8"))
sources, series, sections = [], [], []
CBS = "以色列中央统计局（CBS）"
BOI = "以色列银行（Bank of Israel）"
TERMS = "仅摘录少量全国统计事实及自行计算的指标，保留机构和原表出处。原报告、表格及图像权利归各自权利人。"
def source(sid,org,title,key,date):
    sources.append(dict(id=sid,org=org,title=title,url=URLS.get(key,key),
                        released=date,terms=TERMS,sha256=D["hashes"].get(key)))
def add(d,name,unit,v,src,loc,note,period="自然年",kind="公布值",refs=None):
    if not isinstance(v,dict):
        v=dict(zip(YEARS,v,strict=True))
    obj = dict(domain=d,name=name,unit=unit,period=period,kind=kind,source=src,locator=loc,
               values={str(k):int(n) if n==int(n) else n for k,n in sorted(v.items())},note=note)
    if refs: obj["refs"]={str(k):val for k,val in refs.items()}
    series.append(obj)

for year in [24,25,26]:
    source(f"t{year}",CBS,f"Transport Statistics Quarterly No. 3, 20{year} · רבעון לסטטיסטיקה של תחבורה",f"rt3{year}.pdf",f"20{year}-09 · 第3期")
for year,key in zip([22,23,24,25],["fig22","isr23","isr24","ann25"]):
    source(f"c{year}",CBS,f"Israel in Figures 20{year}",key+".pdf",f"20{year} 年版，主要数据为20{year-1}年")
source("c26",CBS,"ישראל במספרים ערב ראש השנה · Selected Annual Data 2026 · 282/2026","news.pdf","2026-09-09")
source("oda",CBS,"Official Development Assistance (ODA) From Israel 2024 · No. 1990","oda.pdf","2026-11")
source("dac","经济合作与发展组织（OECD）","Development Co-operation Profiles · Israel","https://www.oecd.org/en/publications/development-co-operation-profiles_04b376d7-en/israel_be801ea8-en.html","2026 版，2025 年为初步数")
source("it",CBS,"מדדי איכות חיים, קיימות וחוסן לאומי 2024 · Statistical 201","it.pdf","2026-06 文件版本")
source("rd",CBS,"The National Expenditure on R&D in 2025 · 357/2026","rd.pdf","2026-11-12")
for c,title in [(1,"The Economy and Economic Policy"),(2,"GDP and Employment"),(5,"The Labor Market"),(6,"The Public Sector and Its Financing")]:
    source(f"boi{c}",BOI,f"2025 Statistical Appendix and Complementary Data · Chapter {c} · {title}", "a1.xlsx" if c==1 else f"a{c}.zip","2026-03-23")
source("report",BOI,"Bank of Israel Annual Report 2025","boireport.pdf","2025 年报，2026-07 英文文件")

def annual(d,title,unit,values,locators,note,period="自然年",editions=(22,23,24,25,26),kind="公布值",start=2021):
    # Link each observation to the edition which supplied it, including revised comparative cells.
    years=range(start,start+len(values))
    cells={y:dict(source=f"c{e}",locator=l) for y,e,l in zip(years,editions,locators,strict=True)}
    default=cells.pop(max(cells))
    add(d,title,unit,dict(zip(years,values)),default["source"],default["locator"],note,period,kind,cells)

def chapter(ch,label):
    return [f"第{ch}章 · {label}"]*5

annual(1,"全国雨年降水总体积","十亿立方米",[5.76,6.34,5.82,6.99,3.33],
       ["第23章 · Water Sources · 2020/21 对照列","第23章 · Water Sources","第23章 · Water Sources","第23章 · Water Sources","第4页 · פרק 1 · נפח המשקעים"],
       "按雨年结束年份登记，指降水总体积，不等于可供使用的水量。","跨年雨季，按结束年", (23,23,24,25,26))
for label,tag,v in [
    ("一氧化碳","CO",[131.1,132.6,125.7,124.8,121.9]),
    ("二氧化硫","SO₂",[23.1,22.0,18.1,16.5,6.8]),
    ("氮氧化物","NOₓ",[68.5,69.8,66.3,59.4,48.9]),
    ("悬浮颗粒物","SPM",[3.5,3.5,3,2.8,2.3])]:
    annual(1,label+"排放量","千吨",v,chapter(22,"Air Pollutant Emissions · "+tag),
           "2021至2024年优先采用后一版年报中的上年比较数，英文版按吨除以一千。排放量与环境浓度不同。",
           editions=(23,24,25,26,26))
annual(1,"地方政府辖区废物量","百万吨",[6.1,6.2,6.3,6.4,6.5],chapter(22,"Waste in the local authorities") ,
       "包括地方当局统计的废物，不等于工业和全国所有废弃物。",editions=(23,23,25,25,26))
annual(2,"年末人口估计（2022年人口普查后口径）","千人",[9915,10065,10203],
       ["第2章 · Population of Israel","第2章 · Population of Israel","第5页 · פרק 2 · אוכלוסייה"],"2023年起的新版年末估计，含外籍人口。", "年末",(24,25,26),"估计值",start=2023)

def trans(d,table,pos,title,unit,label,note,q1=False,period="自然年"):
    key=str(table)
    default=f"表{table} · {label}"
    refs={y:{"source":f"t{issue(table,y)}"} for y in YEARS if issue(table,y)!=26}
    data={year:row[pos] for year,row in D["annual"][key].items()}
    add(d,title,unit,data,"t26",default+" · 年度行",note,period,refs=refs)
    if q1:
        add(d,title+"（第一季度）",unit,{y:r[pos] for y,r in D["q1"][key].items()},
            "t26",default+" · I–III 行",note+" 与上年同季比较，不能直接折算全年。",
            "1至3月月均" if table==14 else "自然年1至3月","同期统计")
rail="以色列铁路全国总量，不含城市轻轨，各年取季报年度行。"
trans(3,10,0,"铁路旅客发送量","千人次","Passengers / Total",rail,True)
trans(3,10,1,"铁路旅客周转量","百万人公里","Passenger-km",rail,True)
trans(3,8,0,"铁路货物运输量","千吨","Total",rail,True)
trans(3,9,0,"铁路货物周转量","百万吨公里","Total",rail,True)
for name,table_a,table_b,a,b,first in [("铁路旅客平均乘距",10,10,1,0,2023),("铁路货物平均运距",9,8,0,0,2022)]:
    rows=D["annual"]
    vals={y:round(1000*row[a]/rows[str(table_b)][y][b],2) for y,row in rows[str(table_a)].items()}
    loc="表10 · 百万人公里÷千人次×1000" if table_a==10 else "表9百万吨公里÷表8千吨×1000"
    add(3,name,"公里",vals,"t26",loc,"使用全年周转量与客货运输量之比。","自然年","复算值",
        {y:dict(source=f"t{issue(table_a,y)}") for y in YEARS if y<first})
bus="固定线路巴士调查月均数，统计范围按季报表注，与年末全部登记巴士不同。"
for pos,title,unit,tag in [(0,"巴士单车月均行驶距离","公里/辆","Kilometers travelled / Average per bus"),
    (1,"固定线路巴士月均行驶里程","千公里","Kilometers travelled / Total"),
    (3,"固定线路巴士月均座位数","千座","Seats"),(4,"固定线路巴士月均车辆数","辆","Buses")]:
    trans(4,14,pos,title,unit,tag,bus,pos==1,"全年各月平均")
for pos,title,label in [(8,"机动车保有量","Total"),(7,"小客车保有量","Private cars"),(6,"货车保有量","Trucks"),
                        (4,"巴士保有量","Buses"),(3,"出租车保有量","Taxis"),(1,"摩托车保有量","Motorcycles")]:
    trans(4,38,pos,title,"辆",label,"期末车辆存量，各类车型按CBS登记口径。",period="年末")
annual(4,"小客车年均行驶距离","公里/辆",[15300,15200,14700,14700,14700],chapter(19,"Vehicle Kilometers Travelled · Private cars"),
       "每辆小客车年均里程。2024年数值亦由2026版第31页对照行确认。")
annual(4,"有人员伤亡的道路事故数","起",[11554,10404,8832,8315,7717],chapter(19,"Road Accidents With Casualties"),
       "CBS扩展事故统计，按原表合计及其地理范围保留。")
annual(4,"道路总长度","公里",[20400,20500,21100],["第19章 · Length of Roads"]*3,
       "年册所列道路长度，原表约至百公里。",editions=(22,23,24))
for pos,name,label in [(0,"港口货物装船量","Loaded"),(1,"港口货物卸船量","Unloaded"),(2,"港口货物吞吐量","Loaded and unloaded")]:
    trans(5,19,pos,name,"千吨",label+" / Total","统一使用按货类汇总的表19，含离岸装卸。另一张分港表合计有差异，未混用。",pos==2)
for pos,name,unit,label in [(0,"港口集装箱装卸自然箱量","千箱","Containers"),(1,"港口集装箱装卸标准箱量","千TEU","TEU"),(2,"港口集装箱装卸货重","千吨","Tons")]:
    trans(5,20,pos,name,unit,label+" / Total","自然箱按箱数，标准箱按二十英尺当量计。集装箱重量是货运量的组成部分。",pos==1)
trans(5,23,0,"商港客流量","人次","Total","出入商港的旅客合计。")
trans(6,25,0,"国际航班起降架次","架次","Aircraft movements / Total","起飞与降落分别计次。",True)
trans(6,27,1,"国际航空旅客吞吐量","千人次","Passengers / Total","到达和离境相加，不含过境旅客。",True)
trans(6,27,0,"本国航司承运国际旅客量","千人次","Passengers / Israel","按航空公司所属国分类，旅客国籍不限。")
for pos,name,label in [(1,"国际航空货物装载量","Loaded / Freight"),(3,"国际航空货物卸载量","Unloaded / Freight"),(5,"国际航空货物吞吐量","Total / Freight"),(4,"国际航空邮件吞吐量","Total / Mail")]:
    trans(6,33,pos,name,"吨",label,"货物与邮件分列，分项取整后可能相差一吨。",pos==5)

annual(7,"一次能源供应总量","百万吨油当量",[23.1,23.9,24.2,24.4,24.2],chapter(24,"Total Primary Energy Supply"),
       "优先使用后续年鉴中列出的修订数，2024年取2026版第38页比较列。",editions=(23,24,25,26,26))
for label,unit,vals,tag in [
    ("终端能源消费量","百万吨油当量",[15.1,15.7,15.7,16.0,15.6],"Final Consumption of Energy"),
    ("终端用电量","十亿千瓦时",[61.6,64.5,64.5,66.9,67.1],"Final consumption of electricity"),
    ("发电投入中天然气占比","%",[66.3,67.1,70.4,72.9,77.9],"Natural gas"),
    ("发电投入中煤炭占比","%",[28.3,27,22.2,18.8,13],"Coal"),
    ("发电投入中可再生能源占比","%",[4.7,5.1,6.6,7.5,8.3],"Renewable energy")]:
    annual(7,label,unit,vals,chapter(24,tag),"按发电投入的能量折算，占比与上网电量构成不同。" if unit=="%" else "采用终端用户的消费口径，不含中间转换。")
for label,unit,vals,tag in [
    ("农业总产出价值","十亿新谢克尔",[32.2,34.9,37.7,37.9,39],"Agricultural Output Value"),
    ("农业总投入价值（含折旧）","十亿新谢克尔",[19.4,22.1,22.2,22.8,22.3],"Agricultural Input Value"),
    ("农业增加值","十亿新谢克尔",[15.3,15.1,17.9,17.6,19.3],"Gross Domestic Product"),
    ("马铃薯产量","千吨",[523,488,505,512,564],"Potatoes"),
    ("番茄产量","千吨",[379,294,325,316,350],"Tomatoes"),
    ("牛油果产量","千吨",[165,190,177,247,270],"Avocados"),
    ("香蕉产量","千吨",[173,183,192,197,148],"Bananas"),
    ("肉鸡产量","千吨",[541,553,581,600,630],"Broilers")]:
    annual(9,label,unit,vals,chapter(21,tag),"按各版年册主要农产品产量，肉鸡按吨数换算成千吨。" if unit=="千吨" else "当年价格。总投入含折旧，产出扣除此项所得与毛增加值不同。")
for title,tag,vals in [
    ("海水淡化量","Desalination of sea water",[533,540,587,560]),
    ("污水处理厂原污水量","Raw sewage in treatment plants",[570,589,594,620]),
    ("再生污水量","Reclaimed sewage (effluents)",[557,562,595,596])]:
    annual(9,title,"百万立方米",vals,[f"第23章 · {tag}"]*4,"2026版列的是2024年数据。不同处理阶段的统计边界可有差异，不依此计算污水回用率。",editions=(23,24,25,26))

banknote="采用以色列银行2025年报同版时间序列，后续国民账户修订可能改变历史值。"
def bank(d,name,unit,table,col,loc,note=banknote,n=2,period="自然年"):
    chapter_num={"a":1,"b":2,"e":5,"f":6}[table[0]]
    code=table[1:]
    num=code.strip("b")
    label=f"表 {chapter_num}.A.{num}"+(" (2)" if code.endswith("b") else "")
    position=f"第{col}行 M:Q" if table=="a1" else f"{table[0]}_{code}_e.xlsx · {col}列 · 2021至2025年度行"
    values=[round(x,n) for x in D["bank"][table][str(col)]]
    add(d,name,unit,values,f"boi{chapter_num}",f"{label} · {position} · {loc}",note,period,"年报统计")
for row,d,name,unit,tag in [
 (5,2,"年平均人口","千人","Mean population"),
 (6,2,"以色列就业人数","千人","Israelis employed"),
 (7,11,"名义国内生产总值","十亿新谢克尔","Nominal GDP"),
 (8,11,"实际国内生产总值增速","%","Real GDP growth"),
 (9,11,"名义人均国内生产总值","千新谢克尔","Per capita GDP"),
 (10,14,"失业率","%","Unemployment rate"),
 (11,14,"每个雇员岗位月均名义工资","新谢克尔","Nominal wage per employee post"),
 (12,14,"以色列雇员岗位实际工资增速","%","Real wage per employee post held by Israeli worker"),
 (15,14,"25至64岁人口就业率","%","Employment rate, ages 25–64"),
 (16,11,"居民消费价格年末同比增幅","%","Inflation rate · December / December"),
 (17,10,"新谢克尔兑美元报价变动率","%","NIS/$ exchange rate · December / December"),
 (19,11,"以色列银行年均利率","%","Bank of Israel interest rate"),
 (22,11,"公共支出占国内生产总值比重","%","Public expenditure"),
 (23,11,"税收占国内生产总值比重","%","Tax revenues"),
 (24,11,"广义政府财政余额占国内生产总值比重","%","Total deficit (−)"),
 (25,11,"公共债务总额占国内生产总值比重","%","Gross public debt"),
 (26,10,"货物与服务出口额","十亿美元","Goods and services exports"),
 (27,10,"货物与服务进口额","十亿美元","Goods and services imports"),
 (28,10,"经常账户余额占国内生产总值比重","%","Current account")]:
    remark={5:"年度平均人口与年末估计的时点不同。",6:"按年报的以色列人就业统计，不含全部外来劳工。",10:"常规失业率，年度平均与事件期的广义失业率口径不同。",17:"每美元所需的新谢克尔数量，负值表示新谢克尔对美元升值。",24:"正数为盈余，负数为赤字。",26:"当年价格。",27:"当年价格。"}.get(row,"")
    bank(d,name,unit,"a1",row,tag,remark+banknote,period="12月比上年12月" if row in (16,17) else "年末" if row==25 else "自然年")
for col,d,name in [("E",10,"货物与服务实际进口增速"),("H",14,"私人消费实际增速"),("I",11,"公共消费实际增速"),("K",11,"国内总投资实际增速")]:
    bank(d,name,"%","b1",col,"Sources and Uses · volume change","按可比价格计算年度增速。")
for col,d,name in [("B",8,"工业"),("C",9,"农业"),("D",10,"运输与通信业"),("E",14,"建筑业"),("F",7,"电力与水务业")]:
    bank(d,name+"企业部门实际增加值增速","%","b10",col,"Domestic Business Sector Product","年报企业部门按行业划分的实际产出，比上年变动。")
for col,name,code in [("X","工业生产（不含钻石）","B+C"),("C","食品饮料及烟草制造","10–12"),("D","纺织服装与皮革制造","13–15"),
   ("H","纸及纸制品制造","17"),("K","化学和石油产品制造","19–21"),("L","塑料与橡胶制品制造","22"),
   ("Q","电子元件及设备制造","261,265–267"),("R","通信设备制造","263"),("T","机械设备制造","28"),("U","运输工具制造","29–30")]:
    bank(8,name+"生产指数同比增速","%","b19",col,"Manufacturing Production Index · "+code,
         "原表采用2011年行业分类。B+C合计含采矿和制造，不含钻石，行业指数不能等权相加。")
for col,label in [("F","竣工"),("J","开工")]:
    bank(2,"住宅"+label+"套数","千套","b34",col,"Residential "+("completions" if col=="F" else "starts"),"当年竣工与开工可对应不同项目，不直接相减估算未完工量。",3)
for col,name in [("B","失业总人数"),("C","男性失业人数"),("D","女性失业人数")]:
    bank(14,name,"千人","e9",col,"Number of unemployed","劳动力调查的年度口径，数据分项有舍入。",1)
for col,d,title in [("B",11,"广义政府总收入"),("J",15,"广义政府外部收入"),("L",15,"来自境外的政府间转移收入")]:
    bank(d,title+"占国内生产总值比重","%","f1b",col,"General Government Receipts","政府部门收入统计。跨境转移收入与本国对外发展援助分列。")
for col,d,title in [("I",11,"广义政府投资"),("L",14,"政府国内转移支付"),("M",11,"政府国内名义利息支付"),("N",11,"政府国内直接补贴")]:
    bank(d,title+"占国内生产总值比重","%","f2b",col,"General Government Expenditure","广义政府国内支出，按当年价格占比计算。")
bank(14,"公共民用消费占国内生产总值比重","%","f10","B","Public civilian consumption","民用公共消费的当年价格占比。")
bank(14,"民用公共服务就业占民用就业比重","%","f10","E","Employment in civilian public services","分母为总民用就业。")
bank(13,"全国国防净消费占国内生产总值比重","%","f10","I","Total defense consumption (net)","全国国民账户年度净消费指标，按当年价格计算。与预算授权、拨款及全部国防支出范围不同。")

for title,unit,values,where in [
    ("全国研发支出占国内生产总值比重","%",[6.4,6.8,7.1,7,6.6],"第2页表א · תוצר מקומי גולמי"),
    ("全国研发支出实际增速","%",[11.9,11.5,2.8,-2.4,-3.3],"第2页表א · שינוי שנתי במחירים קבועים"),
    ("政府部委研发支出","百万新谢克尔",[8818.5,9395.4,9868.6,10290.2,9848.6],"第5页表ב · 总额"),
    ("部委研发支出中工业技术推广占比","%",[30.4,32.6,32.1,32.4,28],"第5页表ב · קידום טכנולוגיה תעשייתית")]:
    add(12,title,unit,values,"rd",where,"使用2026年11月发布的最新修订组，政府部委含高等教育规划及预算委员会。",refs={2025:{"kind":"初步估计"}})
add(12,"20岁及以上人口互联网使用率","%",[90.3,91.9,87,88.2,89.1],"c26","第29页 · ICT 使用情况","社会调查自报。后期明确按访谈前3个月衡量，跨年度比较需考虑问卷和抽样变化。","调查年度","抽样估计",
    {2021:dict(source="c22",locator="第17章 · Use of ICT"),2022:dict(source="c23",locator="第17章 · Use of ICT"),
     2023:dict(source="c24",locator="第17章 · Use of ICT"),2024:dict(source="it",locator="第30页 · 88.2%")})
for d,name,unit,vals,tag in [
    (14,"旅游酒店总住宿量","百万人夜",[15.5,23.1,26.1,22.5,21],"Person-nights"),
    (14,"旅游酒店客房入住率","%",[39.2,60.1,63.8,60.1,53],"Room occupancy"),
    (14,"旅游酒店营业收入","十亿新谢克尔",[8.1,13.2,14.2,13.5,13.7],"Revenue"),
    (15,"入境游客及当日往返访客量","千人次",[402.3,2900,3200,974.4,1300],"Arrivals of tourists and day visitors"),
    (15,"本国居民出境量","百万人次",[3,8.4,9.1,7.1,9.4],"Departures of Israelis abroad")]:
    annual(d,name,unit,vals,chapter(18,tag),
           "2023年10月起含疏散居民住宿及其相关付款，旅游酒店数据同时反映接待安置需求。" if d==14 else "按出入境次数，部分年份原值以百万人次取整至一位小数。",
           editions=(22,23,25 if tag.startswith("Departures") else 24,25,26))
annual(14,"旅游酒店安置疏散居民住宿量","千人夜",[4700,7500,731],["第18章 · Person-nights of evacuated residents","第18章 · Nights of residents evacuated","第30页 · לינות של מפונים"],
       "2023年10月起列入旅游酒店资料。人夜数不等于疏散人数。",editions=(24,25,26),start=2023)
for idx,label,unit in [(4,"对外官方发展援助总额","百万美元"),(3,"双边官方发展援助","百万美元"),(2,"多边官方发展援助","百万美元"),(1,"官方发展援助占国民总收入比重","%")]:
    values={y:r[idx] for y,r in D["aid"].items()}
    refs={}
    if idx in (4,1):
        values["2025"]=355.2 if idx==4 else 0.06
        refs[2025]={"source":"c26","locator":"第40页 · סיוע רשמי לפיתוח (ODA)","kind":"年册公布值"}
    add(15,label,unit,values,"oda","第1表 · "+["ODA / Government expenditure","ODA / GNI","Multilateral","Bilateral","Total ODA"][idx],
        "按以色列统计局官方口径，金额为当年价格，双边与多边合计有舍入差。2025年与OECD初值有差异。" if refs else "以色列统计局按援助渠道划分，金额为当年价格。",refs=refs)


source("km24",CBS,"Vehicle Kilometers Travelled 2024 · No. 1984","km24.pdf","2026-02")
source("km25",CBS,"נסועה בשנת 2025 · Vehicle Kilometers Travelled 2025 · 330/2026","km25.pdf","2026-10-18")
for label,tag,data in [
    ("机动车行驶总里程","Grand total",[64001,65900,65945,67538,69314]),
    ("小客车行驶总里程","Private car",[50595,52205,52572,54216,55776]),
    ("货车行驶总里程","Truck",[8619,8684,8420,8358,8513]),
    ("出租车行驶总里程","Taxi",[1497,1596,1555,1507,1519]),
    ("巴士行驶总里程","Bus",[1277,1318,1318,1335,1353]),
    ("小型巴士行驶总里程","Minibus",[722,757,700,648,643]),
    ("摩托车行驶总里程","Motorcycle",[1174,1220,1254,1345,1375])]:
    add(4,label,"百万车公里",data,"km25","第5页 · 表ג · "+tag,"按车型累计的行驶距离。含固定线路以外车辆，货车里程包含空车行驶。",
        refs={y:dict(source="km24",locator=f"表1 · {tag} / Total · Million km") for y in (2021,2022)})
annual(2,"私人家庭户数","户",[2766800,2857300,2920300,2979400,3029300],chapter(2,"Private households"),"私人住户调查口径，集体居住人口另计。")
annual(2,"私人家庭户均人数","人/户",[3.23,3.19,3.19,3.18,3.17],chapter(2,"Average number of persons per household"),"家庭户成员均值，不能直接用全国总人口除以私人户数替代。")
add(5,"港口货物吞吐量（上半年）","千吨",{2025:14216+14014,2026:14527+14993},"t26","表19 · Total · I–III + IV–VI","全国按货类汇总的港口装卸量。","自然年1至6月","季度加总")
add(5,"港口集装箱装卸标准箱量（上半年）","千TEU",{2025:824+840,2026:890+920},"t26","表20 · TEU Total · I–III + IV–VI","按二十英尺当量。各季已按千标准箱取整。","自然年1至6月","季度加总")
# Keep the national accounts vintages identifiable when CBS revisions differ from the March tables.
for title,unit,val,where in [
    ("实际国内生产总值增速","%",3.5,"第23页 GDP"),
    ("名义国内生产总值","十亿新谢克尔",2128.3,"第23页 GDP"),
    ("广义政府财政余额占国内生产总值比重","%",-5.1,"第40页 · 政府部门赤字取负号"),
    ("广义政府总收入占国内生产总值比重","%",38.7,"第39页 · 政府部门收入"),
    ("广义政府总支出占国内生产总值比重","%",43.9,"第39页 · 政府部门支出")]:
    add(11,title+"（CBS九月版）",unit,{2025:val},"c26",where,"单列统计局2026年9月年册的2025年数值，与央行3月版保留可识别的版本差异。",kind="年册公布值")


def section(d,text,limit,sids):
    sections.append(dict(domain=d,text=text,limit=limit,sources=sids.split()))

section(1,
 "2024/25雨年全国降水总体积为33.3亿立方米，比上一雨年的69.9亿立方米少一半以上，也比统计局给出的1991至2020年平均值低45.7%。同期年度空气污染统计中，二氧化硫排放量由2024年的1.65万吨降至2025年的0.68万吨。",
 "雨年按结束年份归类，与日历年排放统计的起止时间不同。全国降水总体积不能说明各地供水量，也不代表地下水补给。","c23 c24 c25 c26")
section(2,
 "2021至2025年，私人家庭户从276.7万户增至302.9万户，增长9.5%，户均人数从3.23人降至3.17人。2025年住宅开工约8万套，竣工约5.97万套。住宅供给与家庭户变化比较时，竣工量比开工量更接近当年可新增的住房。",
 "住宅竣工不等于净新增可入住房，也不反映城市之间的供需差异。2022年人口普查调整了外籍人口等统计定义，因此年末人口只列新版年份，央行的年平均人口单列。","c22 c23 c24 c25 c26 boi1 boi2")
section(3,
 "2025年铁路旅客达7,184.6万人次，比2021年多105.2%，两年平均乘距都接近56公里。相比之下，2025年铁路货运虽同比回升7.3%至659.7万吨，仍比2021年少10.3%。2026年一季度，铁路旅客同比减少20.1%，货运吨数下降2.7%。",
 "旅客人次按以色列铁路口径统计，不含城市轻轨。平均乘距以全年旅客周转量除以人次计算。单季对比不能推算全年变化。","t24 t25 t26")
section(4,
 "2025年全国机动车行驶693.14亿车公里，比2024年增长2.6%。小客车贡献80.5%的行驶量，单车年均约1.47万公里，近三年按年册精度看基本持平。货车行驶85.13亿车公里，占全部里程12.3%。同期固定线路巴士月均行驶量从6,835万降至6,336万公里。",
 "固定线路服务调查覆盖的车辆与全部登记巴士不同。货车行驶里程包含空驶，不能据此折算载重或货物周转量。道路长度仅列已核实的2021至2023年。","t24 t25 t26 km24 km25 c22 c23 c24 c25 c26")
section(5,
 "2025年港口合计装卸约5,657万吨货物，较上年增长4.1%。其中卸船量增加约330万吨，装船量减少约105万吨。同期集装箱装卸量增至344.6万标准箱，增幅12.7%。2026年上半年，货物吞吐量比上年同期增加4.6%。",
 "货物总量统一取按货类统计的表19。按港口统计的表18在2022年的装船与卸船小计之和，比表列总计高30.1万吨。标准箱、自然箱和吨位计量不同。","t25 t26")
section(6,
 "2025年国际航空旅客吞吐量由上年的1,385.4万回升至1,844.5万人次，仍比2023年低12.6%。国际货物吞吐量达到37.31万吨，反而超过2023年的33.58万吨。2026年一季度，国际航空旅客与货物吞吐量分别同比下降21.3%和11.6%。",
 "旅客包括出发和到达，不含过境。国际航班起飞和落地分别计次。货物与邮件单列，航空客流不能直接换算成入境旅游人数。","t25 t26")
section(7,
 "按发电投入的能量计算，2021至2025年天然气占比从66.3%升到77.9%，煤炭占比从28.3%降到13.0%，可再生能源从4.7%升到8.3%。终端用电量在这五个观测年间由616亿增至671亿千瓦时。",
 "发电燃料投入份额与发电量份额的区别来自转换效率和能源折算方法。一次能源供应优先采用后续年册的修订值。","c22 c23 c24 c25 c26")
section(8,
 "央行年报显示，2025年不含钻石的工业生产指数同比上升8.3%，行业差异较大。电子元件及设备在2024年回落13.9%后增长6.7%，还没有回到2023年的水平。食品饮料及烟草增长3.3%，化学和石油产品则下降11.7%。",
 "合计项含采矿业，制造业各分项按2011年行业分类独立列示。增速没有行业权重信息，不能从增速大小推断对总量的贡献。","boi2")
section(9,
 "2025年农业总产出按当年价格增长2.9%，实际农业企业部门增加值增长约0.8%。同期番茄产量由31.6万增至35万吨，香蕉由19.7万降至14.8万吨。最近核实的2024年海水淡化量为5.60亿立方米，再生污水为5.96亿立方米。",
 "名义总产出与按不变价计的增加值概念不同。水务指标滞后一年，且覆盖农业以外的用水，不以两项合计估算灌溉供水。","c22 c23 c24 c25 c26 boi2")
section(10,
 "按央行年报，2025年货物和服务出口额为1,662.9亿美元，进口额为1,533.1亿美元，分别比上年增长9.7%和10.6%。两者差额约130亿美元，与2024年接近。按可比价格计算，进口量增长8.2%，低于当年美元金额的增幅。",
 "货物与服务贸易包含无法按实物运输量计量的服务。汇率、价格与贸易构成都会影响名义金额，不能从差额直接判断运输需求。","boi1 boi2")
section(11,
 "以色列银行2026年3月公布的年报附表中，2025年实际GDP增速为2.93%，广义政府赤字相当于GDP的6.54%。中央统计局同年9月年册分别列3.5%与5.1%。两套资料都显示经济增速较2024年回升，赤字占比下降。",
 "央行附表用于五年比较，另列CBS九月版对应数。资料的编制时间和口径可能不同，不能混用两套数值计算增长率。赤字在收支余额指标中以负数表示。","boi1 boi2 boi6 c26")
section(12,
 "统计局2026年11月专项报告给出的2025年全国研发支出为1,412亿新谢克尔，占GDP的6.6%，比2024年低0.4个百分点。按不变价计算，2024和2025年分别下降2.4%与3.3%。社会调查显示，2025年20岁及以上人口中89.1%在访谈前3个月使用过互联网。",
 "研发支出采用专项报告的回溯修订版，2025年为初值。互联网使用来自受访者自报，跨年需注意调查设计和回忆期，不能等同于家庭网络覆盖率。","rd it c22 c23 c24 c26")
section(13,
 "按以色列银行统一的国民账户口径，国防净消费占GDP比重从2022年的4.15%升到2024年的7.74%，2025年回落至7.37%，仍高于2022年3.22个百分点。同期民用公共消费占比从2024年的17.47%升至17.60%。",
 "这里只比较全国年度净消费比重。预算授权、现金支出和国民账户消费的确认时间及范围不同，两项比重的变化也不能直接证明资金挤占。","boi6")
section(14,
 "2024至2025年，旅游酒店总住宿量从2,250万降至2,100万人夜，其中疏散居民住宿量从750万降至73.1万人夜。剔除这部分后，其他住宿量反而由约1,500万升至2,027万人夜。同期民用公共服务就业占民用就业的比重从37.85%升至38.48%。",
 "2023年10月起酒店统计包含安置活动。其他住宿量按已取整的总数相减，包含本国居民及外国旅客。人夜数不能推算返家人数。","boi1 boi2 boi5 boi6 report c22 c23 c24 c25 c26")
section(15,
 "中央统计局将2024年3.169亿美元官方发展援助拆分为2.834亿美元双边援助和3,350万美元多边援助。其2026年9月年册列2025年援助为3.552亿美元，高于2024年。OECD较早公布的2025年初值为3.088亿美元，两版相差4,640万美元，连同比方向也不同。",
 "主序列采用本国统计局口径。两机构资料未提供完整的差异对照表，因此不推定差异成因。来自境外的政府间转移收入按相反的资金流向单列。","oda c26 dac boi6 c22 c23 c24 c25")

cases=[
    dict(name="旅游酒店承担临时安置",date="2023年10月至2025年",
         text="统计局自2023年10月起将酒店接待疏散居民的住宿和相关支付计入旅游酒店数据。该类住宿在2023年约470万人夜，2024年750万人夜，2025年约73.1万人夜。2025年客房入住率为53.0%，比2024年低7.1个百分点。",
         limit="安置住宿与普通住宿的变化并不同步。统计没有按家庭追踪迁居、返家或独立租房。",sources=["c24","c25","c26"]),
    dict(name="住房重新投入使用与就业恢复",date="2025年1月至10月",
         text="央行估计，年初至少有1.5万套住宅无法提供正常居住服务，到10月仍有约7,400套。年报另估算，受疏散影响地区的居民即使返家，劳动参与也未同步恢复，相比冲突前约少6,000名劳动者。",
         limit="住房数字衡量有效住房存量，不能视为损毁住宅清单。就业差额为估计量，两个总量无法逐户对应。",sources=["report"]),
    dict(name="短期停工与劳动市场恢复",date="2025年5月至7月",
         text="央行记录，2025年6月经济活动短期受阻，广义失业率升至9.2%。7月失业率、就业率和劳动参与率恢复至5月水平。信用卡支出也在不到一个月内超过冲击前的水平。",
         limit="广义失业率涵盖的短期停工与常规年度失业率不同。支出恢复不能证明每个行业或家庭都已弥补损失。",sources=["report"])
]
profile=dict(id="ISR",title="以色列",local="ישראל · Israel",
             lead="2021至2025年，以色列铁路客流翻了一倍多，铁路货物运输量却仍低于起点。2025年国际航空旅客吞吐量同比回升33%，但低于2023年。旅游酒店的总住宿量掩盖了临时安置需求下降和其他住宿需求回升这两种变化。",
             sources=sources,sections=sections,series=sorted(series,key=lambda s:s["domain"]),cases=cases)
if __name__=="__main__":
    (BASE / "profile.json").write_text(json.dumps(profile,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf8")
    print("ISR",len(series),"series",sum(len(s["values"]) for s in series),"observations")

