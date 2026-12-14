"""Extract published nationwide series into a review candidate. Does not overwrite the release."""
import argparse
import csv
import hashlib
import io
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parent
CACHE=ROOT / "cache"
SOURCES=json.loads((ROOT/"sources.json").read_text(encoding="utf-8-sig"))
FY="截至6月的年度（上年7月至当年6月）"
CAL="自然年"
MONEY="百万新西兰元"
YEARS=tuple(str(y) for y in range(2021,2027))


def check(condition, detail):
    if not condition:
        raise ValueError(str(detail))


def row(d,name,unit,key,where,values,note,period=FY,kind="公布值",refs=None):
    rec=dict(domain=d,name=name,unit=unit,source=key,locator=where,period=period,kind=kind,
             values=dict(sorted(values.items())),note=note)
    check(len(values)>0 and set(values)<=set(YEARS),rec)
    if refs:
        rec["refs"]=refs
    return rec


def book(folder,key):
    import openpyxl
    import warnings
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore",message="Print area cannot be set to Defined name.*",category=UserWarning)
        return openpyxl.load_workbook(io.BytesIO((folder/key).read_bytes()),read_only=True,data_only=True)


def read_csv(folder,key):
    with (folder/key).open(encoding="utf-8-sig",newline="") as stream:
        yield from csv.DictReader(stream)


def sum_quarters(entries):
    vals={}
    for y in YEARS:
        quarters=[str(int(y)-1)+m for m in (".09",".12")]+[y+".03",y+".06"]
        vals[y]=sum(entries[q] for q in quarters)
    return vals


def gdp(folder):
    # Prefix, suffix, reference periods, currency and unit scale are verified at extraction.
    subjects={}
    for d,label,code in [
        (11,"名义国内生产总值","SG00NAC00B15J"),(11,"实际国内生产总值","SG00RAC00B01J"),
        (11,"实际国内总支出","SG00RAC00B21J"),(11,"实际可支配总收入","SG00RAC00B06J")]:
        subjects["SNEA."+code]=(d,label)
    for d,k,label in [
        (9,"A01","农林渔业"),(7,"A02","采矿业"),(8,"B01","制造业"),(7,"B02","电力、燃气、供水及废物处理业"),
        (11,"B03","建筑业"),(10,"C03","运输、邮政与仓储业"),(12,"C04","信息媒体与电信业"),
        (12,"C07","专业、科学、技术、行政及辅助服务业"),(11,"C99","服务业")]:
        subjects["SNEA.SG01RAC02B01"+k+"J"]=(d,label+"实际增加值")
    for d,k,label in [
        (9,"AA1","农业"),(9,"AA2","林业与伐木业"),(8,"CC1","食品饮料及烟草制造业"),
        (8,"CC3","木材与纸制品制造业"),(8,"CC5","石油化工、聚合物及橡胶制品业"),
        (8,"CC7","金属制品业"),(8,"CC8","运输设备与机械设备制造业")]:
        subjects["SNEQ.SG01RAC04B01"+k]=(d,label+"实际增加值")
    for i,label in enumerate(["货物与服务出口额","货物出口额","服务出口额","货物与服务进口额","货物进口额","服务进口额"]):
        subjects["SNEQ.SG06NAC00P"+str([60,61,62,70,71,72][i])]=(10,label)
    values=defaultdict(dict)
    revised=defaultdict(set)
    for r in read_csv(folder,"gdpdata"):
        code,p=r["Series_reference"],r["Period"]
        if code in subjects and "2020.09"<=p<="2026.06":
            check(r["STATUS"] in ("FINAL","REVISED") and r["MAGNITUDE"]=="6" and r["UNITS"]=="Dollars",r)
            check(p not in values[code],code)
            values[code][p]=int(r["Data_value"])
            if r["STATUS"]=="REVISED" and (code.startswith("SNEQ") or p.endswith(".06")):
                revised[code].add(str(int(p[:4]) + (p[-2:]>"06")))
    for code,(d,name) in subjects.items():
        quarterly=code.startswith("SNEQ")
        obs=sum_quarters(values[code]) if quarterly else {y:values[code][y+".06"] for y in YEARS}
        note="链式物量，按2009/10年度价格计，分项不保证可加。" if "RAC" in code else "现价，支出法或对外账户口径。"
        note+=("由当年6月止未经季调的四个季度相加，可能有舍入差。" if quarterly else "取6月止十二个月累计值。")
        yield row(d,name,MONEY,"gdpdata",code+" · Actual",obs,note,kind="季度加总" if quarterly else "公布值",
                  refs={y:dict(kind="含修订季度的加总" if quarterly else "修订值") for y in sorted(revised[code]) if y in YEARS})


def environment(folder):
    import bs4
    temps={}
    for i in range(21,26):
        key="cl"+str(i) if i<25 else "climate"
        s=" ".join(bs4.BeautifulSoup((folder/key).read_bytes(),"html.parser").stripped_strings)
        m=re.search(r"seven[- ]station (?:temperature )?series.{0,66}?was (13\.\d{2})", " ".join(s.split()),re.I)
        check(m,key)
        temps["20"+str(i)]=float(m.group(1))
    yield row(1,"全国年平均气温","℃","climate","年度概述 · seven station series",temps,
              "各年气候摘要的全国七站序列。2023年起报告距平的常年基准改为1991至2020年，故这里只取实测年度均温。",
              CAL,refs={y:dict(source="cl"+y[-2:]) for y in temps if y!="2025"})
    cols={
        "ZZZ":(1,"全经济温室气体排放量"),"ZZ9":(1,"产业温室气体排放量"),"HHD":(1,"住户温室气体排放量"),
        "AA1":(9,"农业温室气体排放量"),"CCZ":(8,"制造业温室气体排放量"),
        "D11":(7,"发电与燃气供应温室气体排放量"),"II1":(10,"运输、邮政和仓储业温室气体排放量"),
        "HH1":(1,"住户交通温室气体排放量")}
    series=defaultdict(dict)
    for r in read_csv(folder,"emission"):
        k=r["Anzsic"]
        if k in cols and r["Variable"]=="Actual" and r["Gas"]=="Carbon dioxide equivalents":
            check(r["Units"]=="Kilotonnes" and r["Period"] not in series[k],r)
            series[k][r["Period"]]=int(r["Data_value"])
    for k,(d,label) in cols.items():
        yield row(d,label,"千吨二氧化碳当量","emission","Anzsic="+k+" · Actual · CO₂e",sum_quarters(series[k]),
                  "统计局产业与住户排放账户，未经季调的四季相加。统计边界与国家温室气体清单不同。",kind="季度加总")


def social(folder):
    editions={k:list(book(folder,k)["Table 3"].values) for k in ["nat25","local"]}
    ref={"2023":dict(source="nat25"),"2025":dict(kind="初步估计"),"2026":dict(kind="初步估计")}
    for col,name,unit in [(7,"估算常住人口","人"),(3,"0至14岁常住人口","人"),(6,"65岁及以上常住人口","人"),
                          (11,"65岁及以上人口占比","%"),(12,"常住人口年龄中位数","岁")]:
        vals={}
        for y in YEARS[2:]:
            rec=editions["nat25"][61] if y=="2023" else editions["local"][61+int(y)-2024]
            check(str(rec[2]).startswith(y) and str(rec[0]).startswith("New Zealand"),rec)
            vals[y]=rec[col]
        yield row(2,name,unit,"local","表3 · New Zealand · "+chr(65+col)+"列",vals,
                  "2023年人口普查基准的区域统计全国合计，保留发布精度。","6月30日","估计值",ref)
    table=list(book(folder,"mwb")["Table 2"].values)
    for idx,name in [(2,"长期移入人口"),(3,"长期移出人口"),(4,"国际净移入人口")]:
        vals={y:table[i][idx] for i,y in enumerate(YEARS,24)}
        check(all(str(table[i][0])==y for i,y in enumerate(YEARS,24)),name)
        statuses={y:dict(kind="初步估计") for i,y in enumerate(YEARS,24) if table[i][1]=="P"}
        yield row(2,name,"人","mwb","表2 · Year ended June · "+table[5][idx],vals,
                  "按出入境后16个月内累计居住12个月的结果定义，保留2026年8月发布版和原表舍入。",kind="最终估计",refs=statuses)


def primary(folder):
    b=book(folder,"agri")
    for sheet,i,title in [(9,4,"绵羊"),(9,7,"奶牛"),(10,4,"肉牛"),(10,7,"养殖鹿")]:
        w=b.worksheets[sheet]
        vals={str(r[0]):r[i] for r in w.iter_rows(min_row=53,max_row=57,values_only=True)}
        check(set(vals)==set(YEARS[:5]),vals)
        yield row(9,title+"存栏量","千只" if i==4 and sheet==9 else "千头","agri",w.title+" · Total · "+chr(65+i)+"列",
                  vals,"农业调查或普查农场全国存栏合计，按千取整。","6月30日")
    b=book(folder,"sopix")
    names=["乳制品","肉类与羊毛","园艺产品","林产品","水产品","大田作物","加工食品及其他","初级产业"]
    entries=[(0,i,t+"出口额",MONEY) for i,t in enumerate(names,5)]
    for sheet,start,label,unit in [(1,5,"全脂奶粉","吨"),(2,5,"牛及小牛肉","吨"),(2,8,"羔羊肉","吨"),
                                    (3,5,"猕猴桃","吨"),(3,8,"葡萄酒","千升"),(4,5,"原木","千立方米")]:
        entries.extend([(sheet,start,label+"出口量",unit),(sheet,start+2,label+"出口额",MONEY)])
    for si,ri,name,unit in entries:
        w=b.worksheets[si]
        data=list(w.values)
        check(tuple(map(str,data[2][20:26]))==YEARS and str(data[2][26]).endswith("F"),name)
        refs={"2025":dict(kind="修订值")} if si==0 and ri in (7,8) else None
        yield row(10 if si==0 else 9,name,unit,"sopix",f"{w.title} · 第{ri}行 · U至Z列",
                  dict(zip(YEARS,data[ri-1][20:26])),"MPI 2026年12月版，采用统计局9月贸易数据。排除标F的预测。分项与总额有舍入差。",refs=refs)

def research(folder):
    wb=book(folder,"rd")
    tables={i:list(wb.worksheets[i].values) for i in [1,2]}
    for sheet,num,label in [(1,10,"企业研发支出合计"),(2,13,"制造业企业研发支出"),(2,23,"服务业企业研发支出"),
                             (2,25,"科研与技术服务企业研发支出"),(2,26,"计算机服务企业研发支出")]:
        w=tables[sheet]
        refs={}
        obs={}
        for y,j in zip(YEARS[:5],range(8,17,2)):
            check(str(w[5][j]).startswith(y),label)
            obs[y]=w[num-1][j]
            if w[num-1][j+1]=="R":
                refs[y]=dict(kind="修订值")
        yield row(12,label,MONEY,"rd",f"Table {sheet} · Business · 第{num}行 · I至Q列",obs,
                  "仅取企业部门内部研发支出。2021、2023、2025年调查仅覆盖企业，其他部门不补零。",period="研发调查年度",kind="调查估计",refs=refs)


def fiscal(folder):
    b=book(folder,"history")
    items=[
        (3,4,11,"核心政府费用总额"),(3,5,11,"政府合并费用总额"),(3,7,11,"核心政府社会保障与福利等费用"),
        (3,8,11,"核心政府卫生费用"),(3,9,11,"核心政府教育费用"),(3,12,13,"核心政府国防功能实际费用"),
        (3,13,11,"核心政府交通与通信费用"),(3,16,11,"核心政府融资费用"),
        (4,4,11,"政府合并运营余额"),(4,5,11,"不含ACC的政府合并运营余额（OBEGALx）"),(4,6,11,"政府合并运营余额（OBEGAL）"),
        (4,7,11,"核心政府剩余现金流"),(4,10,11,"核心政府税收收入"),(4,13,11,"核心政府总收入"),(4,14,11,"政府合并总收入"),
        (5,7,11,"政府合并净资产"),(5,11,11,"核心政府净债务"),(5,12,11,"财政部净债务指标")]
    for si,n,d,label in items:
        w=b.worksheets[si]
        actual=list(w.iter_rows(min_row=54,max_row=59,values_only=True))
        check(tuple(str(r[1]).rstrip("*") for r in actual)==YEARS,label)
        vals={str(r[1]).rstrip("*"):r[n-1] for r in actual}
        note="按财政部2026年11月历史版。核心政府为Core Crown，政府合并为Total Crown。"
        if n==5 and si==4:
            note+="OBEGALx剔除收益及损失项目并排除意外伤害赔偿机构ACC。"
        if n==6 and si==4:
            note+="OBEGAL剔除收益及损失项目，保留意外伤害赔偿机构ACC。"
        if si==5:
            note+="采用期末存量。净债务第L列与核心政府净债务第K列纳入的资产、机构不同。"
        if d==13:
            note+="按功能列报的年度实际费用合计。"
        loc=f"{w.title} · {chr(64+n)}54:{chr(64+n)}59"
        yield row(d,label,MONEY,"history",loc,vals,note,"6月30日" if si==5 else FY,"决算")
    vals={str(r[1]):round(100*r[10],3) for r in b.worksheets[5].iter_rows(min_row=114,max_row=119,values_only=True)}
    yield row(11,"核心政府净债务占GDP比重","%","history","Debt, Net Worth · K114:K119",vals,
              "沿用财政部表内的名义GDP版本。","6月30日","决算")


def roads(folder):
    bycode=dict(A="小汽车",P="公共汽车及长途客车",V="货车",Z="各类车辆合计",H="拖车（含旅行拖车）",I="摩托车",B="租赁汽车")
    titles=dict(A="Cars",P="Omnibuses",V="Trucks",Z="Total All Vehicles",H="Trailers",I="Motor Cycles",B="Rental Cars")
    values=defaultdict(dict)
    with ZipFile(folder/"vehicles") as z:
        with io.TextIOWrapper(z.open(z.namelist()[0]),encoding="utf-8-sig") as stream:
            for r in csv.DictReader(stream):
                code,p=r["Series_reference"],r["Period"]
                if re.fullmatch("TPTM[.]S56[APVZHIB]Z",code) and p[-3:]==".06" and p[:4] in YEARS:
                    check(r["STATUS"]=="F" and not r["Suppressed"] and p[:4] not in values[code],r)
                    check(r["Series_title_1"].startswith(titles[code[-2]]) and r["Series_title_2"]=="Total both periods",r)
                    values[code][p[:4]]=int(r["Data_value"])
    for k,name in bycode.items():
        code="TPTM.S56"+k+"Z"
        check(len(values[code])==6,code)
        yield row(4,"持有效行驶许可的"+name,"辆","vehicles",code+" · Total both periods",values[code],
                  "6月月报有效牌照合计，含6个月及12个月两种期限。全类合计含拖车等，所列分项不穷尽所有车辆。","6月")


def air(folder):
    import fitz
    counts=[{},{}]
    for y in YEARS[:5]:
        with fitz.open(stream=(folder/("air"+y[-2:])).read_bytes(),filetype="pdf") as pdf:
            txt=" ".join(" ".join(p.get_text() for p in pdf).replace(",","").split())
        days=re.findall(r"(\d{1,2})/(\d{1,2})/"+y+r" (\d+) (\d+)",txt)
        months=re.findall(r"([A-Za-z]+) total (\d+) (\d+)",txt,re.I)
        expected=(date(int(y)+1,1,1)-date(int(y),1,1)).days
        check(len(days)==expected==len({date(int(y),int(m),int(d)) for d,m,_,_ in days}),y)
        check(len(months)==12 and "Arrival" in txt and "Departure" in txt,y)
        for idx in [0,1]:
            for i,m in enumerate(months,1):
                subtotal=sum(int(d[idx+2]) for d in days if int(d[1])==i)
                check(subtotal==int(m[idx+1]),(y,i,idx,subtotal))
            counts[idx][y]=sum(int(m[idx+1]) for m in months)
    refs={y:dict(source="air"+y[-2:]) for y in YEARS[:4]}
    for i,k in enumerate(("Arrival","Departure")):
        yield row(6,"航空旅客"+("入境" if i==0 else "出境")+"人次","人次","air25",k+" · Jan–Dec Total",counts[i],
                  "海关国际通关旅客移动记录，月计加总并核对每日数。不含国内旅客，同一人可多次通行。2022版页首日期与覆盖期矛盾，按正文中全部日期认定观察期。",
                  CAL,"月计加总",refs)


def public_transport(folder):
    tables={k:list(book(folder,k).worksheets[2].values) for k in ("public25","public")}
    for d,i,m in [(4,0,"Bus"),(3,1,"Train"),(5,2,"Ferry")]:
        vals={}
        refs={}
        for y,base in [("2024",17),("2025",29),("2026",26)]:
            num=base+i*24
            key="public" if y=="2026" else "public25"
            line=tables[key][num-1]
            check(line[0]==m and (line[1]=="Jun-"+y[-2:] or str(line[1]).startswith(y+"-06")),line)
            vals[y]=round(line[3],3)
            where=f"Table 2 · {m} · D{num} · Rolling annual"
            if key!="public":
                refs[y]=dict(source=key,locator=where)
        label=["公交巴士乘车人次","市域铁路乘车人次","公共渡轮乘船人次"][i]
        yield row(d,label,"百万人次",key,where,vals,
                  "仅取交通局公共交通统计中的全国登乘次数。换乘可重复计次，覆盖范围限于各公共交通主管机构填报的服务。",refs=refs)


def hazards(folder):
    import fitz
    rows=[("Claims settlements and handling costs","理赔结算与处理现金支出",14),
          ("Outward reinsurance","对外再保险现金支出",14),("Research grants","自然灾害研究资助现金支出",12)]
    values=defaultdict(dict)
    refs=defaultdict(dict)
    for key,pg,printed,yr in [("haz22",73,71,2022),("haz24",81,79,2024),("hazard",77,74,2026)]:
        with fitz.open(stream=(folder/key).read_bytes(),filetype="pdf") as pdf:
            s=" ".join(pdf[pg-1].get_text().split())
        check("Statement of cash flows" in s and "Actual "+str(yr) in s and "Actual "+str(yr-1) in s,s[:118])
        for label,name,_ in rows:
            match=re.search(label+3*r" \(([0-9,]+)\)",s)
            check(match,label)
            for i,y in [(1,str(yr)),(3,str(yr-1))]:
                values[name][y]=int(match[i].replace(",",""))
                if yr!=2026:
                    refs[name][y]=dict(source=key,locator=f"年报第{printed}页 · Statement of cash flows · {label} · Actual")
    for label,name,d in rows:
        yield row(d,name,"千新西兰元","hazard","年报第74页 · Statement of cash flows · "+label+" · Actual",values[name],
                  "地震委员会及其后继自然灾害委员会现金流量表，支出取绝对值，剔除预算列。理赔项含办理费用，另列的转售房屋项目未相加。",kind="决算",refs=refs[name])
    for n,a,b in [(6,89,79.9),(12,95,90.3),(24,99,97.7)]:
        yield row(14,f"坎特伯雷重启理赔{n}个月内结案比例","%","hazard",f"年报第48页 · 4.1.1 · within {n} months",
                  {"2025":a,"2026":b},"自2010至2011年坎特伯雷地震相关案件重新开启之日算起。仅限重启案件，时限彼此包含。","6月30日")

def international(folder):
    indicators=[
        (3,"铁路货物周转量","百万吨公里","FREIGHT.TKM.RAIL._T._T","6"),
        (3,"铁路客运周转量","百万人公里","PASSENGER.PASKM.RAIL.RAIL._T","6"),
        (3,"铁路轨道长度","公里","INFRASTRUCTURE.KM.RAIL._T.TRACKS","0"),
        (3,"电气化铁路长度","公里","INFRASTRUCTURE.KM.RAIL._T.ELEC","0"),
        (3,"铁路集装箱货运量","千吨","CONTAINER.T.RAIL._T._T","3"),
        (4,"公路货物周转量","百万吨公里","FREIGHT.TKM.ROAD._T._T","6"),
        (4,"公路客运周转量","百万人公里","PASSENGER.PASKM.ROAD.ROAD._T","6"),
        (4,"小汽车客运周转量","百万人公里","PASSENGER.PASKM.ROAD.CARS._T","6"),
        (4,"巴士客运周转量","百万人公里","PASSENGER.PASKM.ROAD.BUSES._T","6"),
        (4,"公路总长度","公里","INFRASTRUCTURE.KM.ROAD._T.ROAD","0"),
        (4,"高速公路长度","公里","INFRASTRUCTURE.KM.ROAD._T.MOTORWAYS","0"),
        (4,"有人员伤亡的道路交通事故","起","CRASHES.CRA.ROAD._T._T","0"),
        (4,"道路交通事故死亡人数","人","FATALITIES.PS.ROAD._T._T","0"),
        (4,"道路交通事故受伤人数","人","INJURED.PS.ROAD._T._T","0"),
        (5,"海运集装箱处理量","标准箱","CONTAINER.TEU.MAR._T._T","0"),
        (10,"内陆货物运输总周转量","百万吨公里","FREIGHT.TKM.TOT_INL._T._T","6")]
    records=list(read_csv(folder,"itf"))
    for d,label,unit,code,mult in indicators:
        vals,refs={},{}
        for r in records:
            name=".".join(r[k] for k in ("MEASURE","UNIT_MEASURE","TRANSPORT_MODE","VEHICLE_TYPE","INFRASTRUCTURE_TYPE"))
            if code==name and r["OBS_VALUE"]:
                y=r["TIME_PERIOD"]
                check(r["REF_AREA"]=="NZL" and r["FREQ"]=="A" and r["UNIT_MULT"]==mult and y not in vals,r)
                vals[y]=float(r["OBS_VALUE"])
                if r["OBS_STATUS"]!="A":
                    refs[y]=dict(kind={"P":"暂定值","E":"估计值"}[r["OBS_STATUS"]])
        note="按ITF年度序列原年标。"
        if code.startswith("PASSENGER"):
            note+="人次与旅程长度的乘积，不能当作实际乘车人数。"
        if code.startswith("FREIGHT"):
            note+="限于内陆货运统计。海运、空运不进入内陆合计。"
        if code.startswith("CONTAINER"):
            note+="当前版本数据止于2024年。TEU为20英尺标准箱，铁路以吨计，两者不能直接相加。"
        if code.endswith("TRACKS"):
            note+="表中为Rail tracks，不能直接视为线路营业里程。"
        yield row(d,label,unit,"itf","DSD_TRENDS · NZL.A."+code,vals,note,"ITF报告年度",refs=refs)
    records=list(read_csv(folder,"dac"))
    for code,label,unit,base in [
        ("11010","官方发展援助总额","USD","V"),("11015","双边发展援助","USD","V"),
        ("12000","多边发展援助","USD","V"),("11002","官方发展援助占国民总收入比重","PT_B5G","V"),
        ("11010","官方发展援助不变价金额","USD","Q"),("11010","官方发展援助本币金额","XDC","V")]:
        vals={}
        for r in records:
            if tuple(r[k] for k in ("DONOR","SECTOR","MEASURE","TYING_STATUS","FLOW_TYPE","UNIT_MEASURE","PRICE_BASE"))==(
                    "NZL","_Z",code,"_Z","1160",unit,base) and r["OBS_VALUE"]:
                y=r["TIME_PERIOD"]
                check(y not in vals and r["UNIT_MULT"]==("0" if unit=="PT_B5G" else "6"),r)
                if base=="Q":
                    check(r["BASE_PER"]=="2024",r)
                vals[y]=float(r["OBS_VALUE"])
        note="赠款等值法。"+("按2024年价格和汇率。" if base=="Q" else "金额采用当年价格。")
        yield row(15,label,{"USD":"百万美元","XDC":MONEY,"PT_B5G":"%"}[unit],"dac",f"DAC1 · NZL._Z.{code}._Z.1160.{unit}.{base}",
                  vals,note+"按OECD国别报告将2025年标为暂定。",CAL,refs={"2025":dict(kind="暂定值")})


def extract(directory):
    digests={s["id"]:hashlib.sha256((directory/s["id"]).read_bytes()).hexdigest() for s in SOURCES if s["extract"]}
    observations=[]
    for f in (gdp,environment,social,primary,research,fiscal,roads,air,public_transport,hazards,international):
        observations.extend(f(directory))
    return dict(hashes=digests,series=observations)


def fetch(directory):
    import requests
    directory.mkdir(exist_ok=True,parents=True)
    for src in SOURCES:
        f=directory/src["id"]
        if src["extract"] and not f.exists():
            r=requests.get(src["url"],timeout=90)
            r.raise_for_status()
            f.write_bytes(r.content)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--fetch",action="store_true",help="retrieve public inputs and extract in cache/candidate")
    args=parser.parse_args()
    directory=CACHE
    if args.fetch:
        directory=CACHE/"candidate"
        fetch(directory)
    out=extract(directory)
    (directory/"facts.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(len(out["hashes"]),"inputs",len(out["series"]),"series in",directory)
    released=ROOT/"facts.json"
    if released.exists():
        old=json.loads(released.read_text(encoding="utf-8"))
        for k in out:
            print(k,"unchanged" if old[k]==out[k] else "review differences before release")
