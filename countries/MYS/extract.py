"""Compact Malaysian government series from documented selectors and dates."""
import argparse
import csv
import hashlib
import io
import json
from decimal import Decimal
from pathlib import Path
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parent
META=json.loads((ROOT/"catalogue.json").read_bytes())
M="百万林吉特"
R="百万林吉特（2015 年价）"
Y="自然年"
Q="第三季度"
CY=tuple(range(1,13))
CQ=(1,4,7,10)
G="按生产法、2015 年不变价计。行业编号依据统计局 gdp_lookup，2024 和 2025 年可能修订。"
T="只含商品贸易。金额按月累加后换算为百万林吉特。"
P="按月汇总，含马来半岛、沙巴和砂拉越数据。百万千瓦时与吉瓦时等值。"


def plan():
    rows=[]
    def add(s,d,name,unit,col,note,*,months=(1,),period=Y,end=2025,scale=1,digits=3,kind="公布值",refs=None,**filters):
        loc="、".join([f"{k}={v}" for k,v in filters.items()]+[col])
        if len(months)>1:
            loc+=f" · 每年 {len(months)} 期"+("均值" if kind=="月均值的算术平均" else "合计")
        item=dict(domain=d,source=s,name=name,unit=unit,locator=loc,period=period,note=note,kind=kind)
        if refs:
            item["refs"]={str(y):{"kind":v} for y,v in refs.items()}
        rows.append((item,filters,col,months,end,scale,digits))

    add("forest_reserve",1,"永久森林保留区面积","公顷","area","只含已刊宪的永久森林保留区，未覆盖所有森林。",period="年末",end=2024)
    for p in ("PM 2.5","PM 10"):
        add("air_pollution",1,p.replace(" ","")+"月均浓度年平均","微克/立方米","concentration","取环境局发布的 12 个全国月均浓度作等权平均，未按天数或人口加权。",months=CY,kind="月均值的算术平均",scale=12,pollutant=p,end=2024)
    for p,t in [("bod5","五日生化需氧量"),("nh3n","氨氮"),("ss","悬浮物")]:
        add("water_pollution_basin",1,"按"+t+"判为污染的流域占比","%","proportion","分母为当年受监测的流域，不包括轻度污染组。",end=2024,measure=p,status="polluted")
    for sex,eth,n in [("both","overall","全国人口"),("male","overall","男性人口"),("female","overall","女性人口"),("both","other_noncitizen","非公民人口")]:
        add("population_malaysia",2,n,"千人","population","全国年中估计，原表记录日期 1 月 1 日代表统计年份。",kind="年中估计",period="年中",end=2026,sex=sex,age="overall",ethnicity=eth)
    for col,name in zip("lf lf_employed lf_unemployed lf_outside p_rate ep_ratio u_rate".split(),"劳动力人数 就业人数 失业人数 非劳动力人数 劳动参与率 就业人口比 失业率".split()):
        add("lfs_year",2,name,"千人" if col.startswith("lf") else "%",col,"统计局劳动力调查，劳动年龄为 15 至 64 岁。失业率以劳动力为分母。")
    for t,f,n in [("all_types","all_fuels","全部机动车"),("motorcycle","all_fuels","摩托车"),("car","all_fuels","汽车"),("van","all_fuels","厢型车"),("lorry","all_fuels","货车"),("bus","all_fuels","巴士"),("other","all_fuels","其他车辆"),("all_types","electric","纯电动车"),("all_types","hybrid","混合动力车")]:
        for m in (12,11) if n in ["全部机动车","纯电动车"] else (12,):
            add("registrations_type_fuel",4,("前十一月" if m==11 else "")+n+"登记量","辆","registrations","陆路交通局新登记记录。交易和保有量与登记量的定义不同。",type=t,fuel=f,months=CY[:m],end=2026 if m==11 else 2025,period="1—11 月" if m==11 else Y,kind="逐月合计")
            if t=="bus":
                rows[-1][0]["refs"]={"2021":{"kind":"含差额推算","locator":"2021 年 6 月无巴士行，全部 11,219 辆减其余五类之和得 0，其余月份直接合计。"}}
    for col,fields in [
        ("supply",{"total":"电力总供应量","local":"本地电力供应量","local_public":"公共设施供电量","local_private":"私人设施供电量","imports":"电力进口量"}),
        ("consumption",{"local":"境内用电量","local_commercial":"工商业等用电量","local_domestic":"家庭用电量","exports":"电力出口量","losses":"电力损耗量"})]:
        for sec,n in fields.items():
            note=P+("工商业口径包括采矿与工业。" if sec=="local_commercial" else "")
            add("electricity_"+col,7,n,"吉瓦时",col,note,months=CY,sector=sec,kind="逐月合计")
            if n in ["电力总供应量","境内用电量"]:
                add("electricity_"+col,7,"上半年"+n,"吉瓦时",col,note,period="上半年",months=CY[:6],sector=sec,kind="逐月合计",end=2026,refs={2026:"初步月值合计"})
    for sector,n in [("p3.1","油脂食品饮料烟草"),("p3.2","纺织服装皮革"),("p3.3","木材家具纸制品与印刷"),("p3.4","石化橡胶与塑料"),("p3.5","非金属矿物与金属制品"),("p3.6","电气电子与光学产品"),("p3.6.2","计算机与外围设备"),("p3.6.4","电子元件通信设备与消费电子"),("p3.7","运输设备等制造与维修"),("p1.1.2","油棕种植"),("p1.1.3","稻谷种植")]:
        add("gdp_annual_real_supply_granular",8 if sector.startswith("p3") else 9,n+"实际增加值",R,"value",G+"细分项可包含在上一级行业中。",series="abs",sector=sector)
    for env,n in [("freshwater","淡水"),("brackishwater","半咸水与海水")]:
        note="渔业局按养殖水体分类，直接使用全品种合计。海藻按湿重统计。"
        add("aquaculture_production_species",9,n+"养殖产量","吨","production",note,environment=env,species="total")
        add("aquaculture_production_species",9,n+"养殖批发产值",M,"wholesale_value",note,environment=env,species="total",scale=10**6)
    for sector,n in [("domestic","家庭日均用水量"),("nondomestic","非家庭日均用水量")]:
        add("water_consumption",9,n,"百万升/日","value","全国日均消费量，最后一年为初步统计。",state="Malaysia",sector=sector,refs={2024:"初步统计"},end=2024)

    for col,n in zip("exports exports_domestic re_exports imports imports_retained total balance".split(),"商品出口额 本地产品出口额 再出口额 商品进口额 留用进口额 商品贸易总额 商品贸易余额".split()):
        for m in (12,10) if col in ("exports","imports","balance") else (12,):
            add("trade_headline",10,("前十月" if m==10 else "")+n,M,col,T,series="abs",scale=10**6,period="1—10 月" if m==10 else Y,kind="逐月合计",end=2026 if m==10 else 2025,months=CY[:m],refs={2026:"含初步月值"} if m==10 else None)
    for i,t in [("0","食品与活畜"),("3","矿物燃料与润滑油等"),("7","机械与运输设备")]:
        for c,n in [("exports","出口额"),("imports","进口额")]:
            add("trade_sitc_1d",10,t+n,M,c,"SITC 第 "+i+" 类。原表字段说明与数值量级不同，已逐月与贸易总表核对后按林吉特换算。",scale=10**6,months=CY,section=i,kind="逐月合计")
    for k,t in enumerate("实际国内生产总值 农业实际增加值 采矿采石业实际增加值 制造业实际增加值 建筑业实际增加值 服务业实际增加值 实际进口税".split()):
        add("gdp_annual_real_supply",8 if k==3 else 11,t,R,"value",G,sector="p"+str(k),series="abs")
    add("gdp_annual_real_supply",11,"实际GDP同比增速","%","value",G,sector="p0",series="growth_yoy")
    add("gdp_annual_nominal_supply",11,"名义国内生产总值",M,"value","统计局生产法现价国内生产总值，2024 和 2025 年可能修订。",sector="p0",series="abs")
    add("gdp_qtr_real",11,"第三季度实际GDP同比增速","%","value","原表 7 月 1 日表示该年第三季度，取同比列。",months=(7,),period="第三季度同比",series="growth_yoy",end=2026)
    add("cpi_annual_inflation",11,"全年居民消费价格涨幅","%","inflation","全国消费价格总指数年度涨幅。",division="overall")
    for v,n in zip("balance revenue spending_oe spending_de_gross spending_de_net spending_covid19".split(),"联邦财政余额 联邦财政收入 联邦经常支出 联邦发展支出总额 联邦发展支出净额 联邦新冠基金支出".split()):
        add("federal_finance_year",11,n,M,"value","联邦政府财政年度数据。复算余额时扣除经常支出、发展净支出和新冠基金支出。",category="budget",variable=v)
    for k,n in zip(["tax_direct","tax_indirect","non_tax","non_revenue"],["直接税","间接税","非税收入","非收入性收款"]):
        add("federal_finance_year_revenue",11,"联邦"+n,M,"value","联邦政府年度收入分项。",category=k,variable="total")
    for cat,f,n in [("social","health","卫生"),("social","education","教育"),("economy","transport","交通"),("economy","agriculture","农业"),("defence","total","安全类")]:
        add("federal_finance_year_de",11,"联邦"+n+"发展支出",M,"value","联邦发展支出分项，安全类合计含国防与国内安全两项。",category=cat,function=f)
    for k,n in [("hh_access_internet","家庭互联网接入率"),("icths_internet_strata","个人互联网使用率")]:
        for loc,t in [("overall","全国"),("urban","城市"),("rural","农村")]:
            add(k,12,t+n,"%","proportion","按全国城乡分组，家庭接入与个人使用有不同分母。",state="Malaysia",strata=loc)
    for q in (False,True):
        add("services_ecommerce",12,("第三季度" if q else "全年")+"电子商务收入",M,"income","统计局机构调查口径，覆盖企业交易，不能直接用作居民网络零售额。",scale=10**6,months=(7,) if q else CQ,period=Q if q else Y,kind="公布值" if q else "四季合计",end=2026 if q else 2025)
    for c,t in [("inflow","流入额"),("outflow","流出额"),("net","净流入额")]:
        for h in (False,True):
            add("fdi_flows",15,("上半年" if h else "全年")+"外来直接投资"+t,"十亿林吉特",c,"按对马直接投资统计，流出指外来直接投资项下反向流量。最近八个季度可修订，与援助分列。",months=CQ[:2] if h else CQ,period="上半年" if h else Y,kind="前两季合计" if h else "四季合计",end=2026 if h else 2025)
    return rows


def process(live=False):
    src={}
    for k,m in META.items():
        if live:
            with urlopen(m["csv"],timeout=50) as response:
                raw=response.read()
        else:
            raw=(ROOT/"cache"/(k+".csv")).read_bytes()
            page=(ROOT/"cache"/(k+".html")).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=m["csv_sha256"] or hashlib.sha256(page).hexdigest()!=m["sha256"]:
                raise ValueError("Stored file differs from catalogue: "+k)
        src[k]=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    # The section table's units are inconsistent with its column labels.
    # Test each period against both the explicit total and all ten commodity sections.
    for headline in src["trade_headline"]:
        date=headline["date"]
        if headline["series"]!="abs" or not "2021-01-01"<=date<="2026-10-01":
            continue
        rows={r["section"]:r for r in src["trade_sitc_1d"] if r["date"]==date}
        for c in ("exports","imports"):
            amount=Decimal(headline[c])
            if Decimal(rows["overall"][c])!=amount or sum(Decimal(rows[str(i)][c]) for i in range(10))!=amount:
                raise ValueError((date,c,"unreconciled merchandise totals"))
    result={}
    for item,filters,col,months,end,scale,digits in plan():
        table=src[item["source"]]
        matching=[r for r in table if all(r[k].strip()==v for k,v in filters.items())]
        keyed={r["date"]:r for r in matching}
        if len(matching)!=len(keyed):
            raise ValueError("Duplicate date "+item["name"])
        if item["name"]=="巴士登记量" and "2021-06-01" not in keyed:
            known={r["type"]:int(r[col]) for r in table if r["date"]=="2021-06-01" and r["fuel"]=="all_fuels"}
            diff=known.pop("all_types")-sum(known.values())
            if set(known)!={"car","motorcycle","van","lorry","other"} or diff!=0:
                raise ValueError("Recheck the missing June 2021 bus count")
            keyed["2021-06-01"]={col:"0"}
        vals={}
        for y in range(2021,end+1):
            selected=[f"{y}-{m:02d}-01" for m in months]
            if not all(k in keyed and keyed[k][col] for k in selected):
                raise ValueError((item["name"],y,"incomplete period"))
            value=round(sum(Decimal(keyed[k][col]) for k in selected)/scale,digits)
            vals[str(y)]=int(value) if value==int(value) else float(value)
        result[item["name"]]=vals
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--live",action="store_true",help="Compare against official public CSVs")
    group.add_argument("--init",action="store_true",help="Create missing values.json from original local files")
    args=parser.parse_args()
    rows=process(live=args.live)
    path=ROOT/"values.json"
    if args.init:
        with path.open("xb") as f:
            f.write((json.dumps(rows,ensure_ascii=False,indent=2)+"\n").encode())
    if json.loads(path.read_bytes())!=rows:
        raise ValueError("Data revision detected, check the original releases and footnotes")
    print(len(META),"tables",len(rows),"series checked")


