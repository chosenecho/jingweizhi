"""Reproducible selectors for nationwide Eurostat, ITF and DAC annual aggregates."""
from collections import defaultdict
import csv
from decimal import Decimal
import json
from pathlib import Path

import os
ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get("JINGWEIZHI_CACHE",ROOT/"cache"))
SOURCES=json.loads((ROOT/"sources.json").read_text(encoding="utf-8-sig"))
YEARS=tuple(str(i) for i in range(2021,2027))
CAL="自然年"
EUR="百万欧元"
KG="千吨"
TK="百万吨公里"
PK="百万人公里"
GWH="吉瓦时"
FLAG={"p":"暂定","e":"估计","i":"统计机构插补","b":"序列断点","d":"定义有差异","u":"可靠度较低","r":"修订","n":"不显著","s":"欧盟统计局估计"}


def check(condition,detail):
    if not condition:
        raise ValueError(str(detail))


def row(domain,name,unit,src,locator,vals,note,period=CAL,kind="公布值",refs=None):
    check(bool(vals) and set(vals)<=set(YEARS),name)
    out=dict(domain=domain,name=name,unit=unit,source=src,locator=locator,values=dict(sorted(vals.items())),
             note=note,period=period,kind=kind)
    if refs:
        out["refs"]=refs
    return out


def selections(geo):
    specs=[]
    def add(key,d,name,unit,pattern,note,period=CAL,mode="year"):
        specs.append((key,d,name,unit,pattern,note,period,mode))
    for key,name,unit in [("TOTXMEMO","境内温室气体净排放量","百万吨二氧化碳当量"),
                          ("TOTX4_MEMO","不计土地利用的温室气体排放量","百万吨二氧化碳当量"),
                          ("TOTXMEMO","人均温室气体净排放量","吨二氧化碳当量/人")]:
        add("sdg_13_10",1,name,unit,key+(".T_HAB" if name.startswith("人均") else ".MTCO2E"),
            "均剔除备忘项目。净排放含土地利用、土地利用变化及林业的排放和碳汇，另一口径排除该部门。")
    for key,name in [("JAN","年初常住人口"),("LBIRTH","活产人数"),("DEATH","死亡人数"),("NATGROW","人口自然变动"),
                     ("CNMIGRAT","净迁移及统计调整"),("GROW","人口总变动")]:
        add("demo_gind",2,"欧盟口径"+name,"人",key,"欧盟人口平衡口径。净迁移及统计调整是总变动与自然变动之差，可能包括普查重估。","1月1日" if key=="JAN" else CAL)
    for key,label in [("TOTAL","全部"),("NAT","国内"),("INTL","国际"),("TRS","过境")]:
        note="欧盟铁路详细报表覆盖主要运输企业，也可含低于报告门槛的企业。"
        for unit,code,k in [(KG,"THS_T","货运量"),(TK,"MIO_TKM","货运周转量")]:
            add("rail_go_typepas",3,"铁路"+label+k+"（详细报表）",unit,code+"."+key,note+"国际和过境分列，总数有舍入。")
        if key!="TRS":
            for unit,code,k in [("千人次","THS_PAS","客运量"),(PK,"MIO_PKM","客运周转量")]:
                add("rail_pa_typepas",3,"铁路"+label+k+"（详细报表）",unit,code+"."+key,note+"人次按行程计算，非独立人数。")
    for k,code,label,unit in [("rail_go_quartal","MIO_TKM","货运周转量",TK),("rail_go_quartal","THS_T","货运量",KG),
                               ("rail_pa_quartal","MIO_PKM","客运周转量",PK),("rail_pa_quartal","THS_PAS","客运量","千人次")]:
        add(k,3,"上半年铁路"+label+"（详细报表）",unit,code,
            "每年采用同一季度报表首两季合计，不能视为全年或与年度序列相加。","1至6月","h1")
    for code,label in [("TOTAL","全部"),("TRN_PAS","客运"),("TRN_GD","货运")]:
        add("train",3,"铁路"+label+"列车运行里程","千列车公里","THS_TRKM."+code,
            "Eurostat 表 rail_tf_trainmv，列车在统计期实际行驶的距离，不能与网络长度或旅客周转量混用。")
    for code,label in [("TOTAL","全部"),("LNAT","国内"),("LINTL","国际")]:
        add("road_go_ta_tott",4,"本国登记货车"+label+"货运周转量",TK,"TOTAL."+code+".MIO_TKM",
            "按车辆登记国统计调查范围内的货运，包含在境外产生的周转量。国内与国际按装卸地分类。")
    for code,label in [("TOTAL","海港货物总吞吐量"),("IN","海港进港货物吞吐量"),("OUT","海港出港货物吞吐量")]:
        add("mar_go_aa",5,label,KG,code+".THS_T","按港口装卸统计，国内两港之间的运输可能在两端分别计算。")
    for code,label in [("TOTAL","全部"),("NAT","国内"),("INTL","国际"),("TRS","过境")]:
        add("iww_go_atygo",5,"内河"+label+"货运周转量",TK,code+".TOTAL.TOTAL.MIO_TKM",
            "欧盟内河运输表，国际和过境分列。独立年度版本可能与较早国内公报略有不同。")
    add("iww_go_atygo",5,"内河货运总量",KG,"TOTAL.TOTAL.TOTAL.THS_T","欧盟内河货运统计，所有货类、所有包装。")
    for code,label in [("TOTAL","全部"),("NAT","国内"),("INTL","国际")]:
        add("avia_paoc",6,"民航"+label+"旅客量","人次","PAS.PAS_CRD."+code+".TOTAL",
            "商业航空实际承运旅客，排除直接过境者。国内航段在国家汇总时去重。")
        add("avia_gooc",6,"民航"+label+"货邮装卸量","吨","T.FRM_LD_NLD.TOTAL."+code,
            "商业航班装卸的货物及邮件，按实际装卸计量，直接过境货物不计。")
    add("avia_paoc",6,"商业客运航班量","架次","FLIGHT.CAF_PAS.TOTAL.TOTAL","商业客运航班，包括定期及非定期。")
    for k,label in [("TOTAL","全国毛发电量"),("RA100","水电毛发电量"),("RA300","风电毛发电量"),("RA420","光伏毛发电量"),
                    ("N900H","核能毛发电量"),("G3000","天然气毛发电量"),("C0000X0350-0370","固体化石燃料毛发电量")]:
        add("nrg_bal_peh",7,label,GWH,"GEP."+k+".GWH","电厂总发电量，未扣厂用电。部分能源未分列，不能将选列项加总替代官方总量。")
    for k,label in [("TOTAL","能源"),("G3000","天然气"),("O4000XBIO","石油及油品")]:
        add("nrg_ind_id",7,label+"进口依存度","%",k+".PC","净进口量占可用能源总量的比例。库存变化等可能使比值超过100%。")
    for k,label in [("C1100","小麦和斯佩耳特小麦"),("C1300","大麦"),("C1500","籽粒玉米及穗轴混合物"),
                    ("R1000","马铃薯"),("R2000","甜菜"),("I1110","油菜籽和芜菁油菜籽")]:
        for field,unit,suffix in [("HPRD_HUMD_EU_THS_T",KG,"收获量"),("AR_THS_HA","千公顷","面积"),
                                  ("YLD_HUMD_EU_T_HA","吨/公顷","单产")]:
            if field=="HPRD_HUMD_EU_THS_T" or k in ("C1100","C1300","I1110"):
                add("apro_cpsh1",9,label+suffix,unit,k+"."+field,"欧盟标准含水率口径。最新作物年度为当期报送版，后续仍可修订。","作物年度")
    for k,label in [("D1110D","向乳品厂交付的生牛乳"),("D2100","饮用奶产量"),("D7121","纯牛奶奶酪产量")]:
        add("apro_mk_cola",9,label,KG,"PRD."+k+".THS_T","乳品厂年度统计，交付量不覆盖所有农场产奶。")
    for k,label in [("ABST","淡水取用总量"),("ABS_PWS","公共供水淡水取用量"),("ABS_AGR","农业淡水取用量")]:
        add("env_wat_abs",9,label,"百万立方米",k+".FRW.MIO_M3","从地表水和地下水获取的淡水。取水与消耗量不同，缺报年份不补值。")
    for k,label in [("P6","货物和服务出口额"),("P61","货物出口额"),("P62","服务出口额"),
                    ("P7","货物和服务进口额"),("P71","货物进口额"),("P72","服务进口额"),
                    ("B1GQ","名义国内生产总值"),("P51G","固定资本形成总额")]:
        add("nama_10_gdp",11 if k in ("B1GQ","P51G") else 10,label,EUR,"CP_MEUR."+k,"国民账户当年价格，交易按经济所有权变动核算。")
    add("nama_10_gdp",11,"实际GDP增长率","%","CLV_PCH_PRE.B1GQ","链式物量较上年增速。")
    add("nama_10_pc",11,"实际人均GDP增长率","%","CLV_PCH_PRE_HAB.B1GQ","人均链式物量较上年增速。")
    for k,d,label in [("A",9,"农林渔业"),("B",7,"采矿业"),("C",8,"制造业"),("C10-C12",8,"食品饮料与烟草制造业"),
                       ("C20",8,"化学品制造业"),("C28",8,"机械设备制造业"),("C29",8,"汽车、挂车及半挂车制造业"),
                       ("D",7,"电力、燃气与供热业"),("F",11,"建筑业"),("H",10,"运输仓储业"),
                       ("J",12,"信息通信业"),("J61",12,"电信业")]:
        add("nama_10_a64",d,label+"实际增加值",EUR,"CLV20_MEUR."+k+".B1G","链式物量，2020年参考价。分类之间的金额一般不可直接相加。")
    for k,label in [("TE","总支出"),("TR","总收入"),("D2REC","生产与进口税收入"),("D5REC","所得及财产等经常税收入")]:
        add("gov_10a_main",11,"一般政府"+label,EUR,"MIO_EUR.S13."+k,"国民账户一般政府口径，覆盖中央及地方等政府分部门，按权责发生制。")
    for k,label in [("B9","净借出或净借入"),("GD","合并总债务"),("D41PAY","应付利息"),("P51G","固定资本形成总额")]:
        for un,c,suffix in [(EUR,"MIO_EUR",""),("%","PC_GDP","占GDP比重")]:
            if suffix and k not in ("B9","GD"):
                continue
            if k=="GD":
                add("gov_10q_ggdebt",11,"一般政府"+label+suffix,un,"GD.S13."+c,
                    "年末债务取第四季度末一般政府合并毛额。","12月底","q4")
            else:
                add("gov_10a_main",11,"一般政府"+label+suffix,un,c+".S13."+k,
                    "欧盟年度一般政府账户，净借入为负，净借出为正。",CAL)
    add("gov_10q_ggdebt",11,"年中一般政府合并总债务占GDP比重","%","GD.S13.PC_GDP",
        "二季度末债务除以截至该季度的四季度名义GDP，与年末比重区分。","6月底","q2")
    for d,k,name in [(11,"GF07","医疗卫生"),(11,"GF09","教育"),(13,"GF02","国防"),(11,"GF10","社会保护")]:
        add("gov_10a_exp",d,"一般政府"+name+"功能支出",EUR,"MIO_EUR.S13."+k+".TE",
            "政府职能分类COFOG的S13一般政府实际支出合计，与中央财政单独列支的口径不同。")
    for k,name in [("TOTAL","国内研发经费总额"),("BES","企业部门执行研发经费"),("HES","高等教育部门执行研发经费")]:
        add("rd_e_gerdtot",12,name,EUR,k+".MIO_EUR","按执行部门统计境内研发活动，现价。")
    add("rd_e_gerdtot",12,"国内研发经费占GDP比重","%","TOTAL.PC_GDP","以相同研发统计版本所列的比重为准。")
    for k,label in [("TOTAL","全国家庭"),("HH_DEG1","城市家庭"),("HH_DEG3","乡村家庭")]:
        add("isoc_ci_in_h",12,label+"互联网接入率","%","PC_HH."+k,"调查对象为至少一名成员年龄在16至74岁之间的住户，按城市化程度分类。")
    for k,label in [("TOTAL","全体人口"),("Y_LT18","未满18岁人口")]:
        add("sdg_01_10",14,label+"面临贫困或社会排斥风险的比例","%",k+".PC",
            "EU-SILC调查中符合收入贫困、严重物质和社会匮乏或家庭工作强度极低至少一项的比例。仅作社会状况背景。","调查年度")
    return specs


def unpack(payload,geo):
    axes=[sorted(payload["dimension"][key]["category"]["index"],key=payload["dimension"][key]["category"]["index"].get)
          for key in payload["id"]]
    bycode=defaultdict(dict)
    for k,value in payload["value"].items():
        idx=int(k)
        rec={}
        for key,axis in zip(payload["id"][::-1],axes[::-1]):
            idx,pos=divmod(idx,len(axis))
            rec[key]=axis[pos]
        if rec.get("geo",rec.get("rep_mar"))!=geo or rec["freq"] not in ("A","Q"):
            continue
        code=".".join(rec[key] for key in payload["id"] if key not in ("freq","geo","time","rep_mar"))
        flag=payload.get("status",{}).get(k,"")
        if "|" in flag or value is None:
            continue
        t=rec["time"]
        check(t not in bycode[code],(code,t))
        bycode[code][t]=(value,flag)
    return bycode


def euro(folder,geo):
    bykey=defaultdict(list)
    for key,*spec in selections(geo):
        bykey[key].append(spec)
    for key,lines in bykey.items():
        if key not in {s["id"] for s in SOURCES}:
            continue
        data=json.loads((folder/key).read_text(encoding="utf-8-sig"))
        check(data["source"]=="ESTAT" and data["class"]=="dataset",key)
        source=unpack(data,geo)
        for d,name,unit,pattern,note,period,mode in lines:
            s=source[pattern]
            values,refs={},{}
            default="季度加总" if mode=="h1" else "公布值"
            for y in YEARS:
                items={"year":[y],"q2":[y+"-Q2"],"q4":[y+"-Q4"],"h1":[y+"-Q1",y+"-Q2"]}[mode]
                if any(i not in s for i in items):
                    continue
                flags=sorted(set("".join(s[i][1] for i in items)))
                val=sum(Decimal(str(s[i][0])) for i in items)
                values[y]=int(val) if val==int(val) else float(val)
                if flags:
                    refs[y]=dict(kind="、".join(FLAG[f] for f in flags)+("（季度加总）" if mode=="h1" else ""))
                elif key=="apro_cpsh1" and y=="2026":
                    refs[y]=dict(kind="当期报送")
            if not values:
                continue
            dims=[a for a in data["id"] if a not in ("freq","geo","rep_mar","time")]
            where=key+" · "+geo+" · "+" · ".join(a+"="+b for a,b in zip(dims,pattern.split(".")))
            yield row(d,name,unit,key,where,values,note,period,default,refs)


def oecd(folder,code):
    with (folder/"dac").open(encoding="utf-8-sig",newline="") as stream:
        data=list(csv.DictReader(stream))
    for k,label,unit,base in [
        ("11010","官方发展援助总额","USD","V"),("11015","双边发展援助","USD","V"),
        ("12000","多边发展援助","USD","V"),("11002","官方发展援助占国民总收入比重","PT_B5G","V"),
        ("11010","官方发展援助不变价金额","USD","Q"),("11010","官方发展援助挪威克朗金额","XDC","V")]:
        vals={}
        for r in data:
            if tuple(r[key] for key in ("DONOR","SECTOR","MEASURE","TYING_STATUS","FLOW_TYPE","UNIT_MEASURE","PRICE_BASE"))==(
                    code,"_Z",k,"_Z","1160",unit,base) and r["OBS_VALUE"]:
                y=r["TIME_PERIOD"]
                check(y not in vals and r["UNIT_MULT"]==("0" if unit=="PT_B5G" else "6"),r)
                if base=="Q":
                    check(r["BASE_PER"]=="2024",r)
                vals[y]=float(r["OBS_VALUE"])
        note="赠款等值法。"+("按2024年价格和汇率。" if base=="Q" else "金额采用当年价格。")
        yield row(15,label,{"USD":"百万美元","XDC":"百万挪威克朗","PT_B5G":"%"}[unit],"dac",f"DAC1 · {code}._Z.{k}._Z.1160.{unit}.{base}",
                  vals,note+"按OECD国别报告将2025年标为暂定。",refs={"2025":dict(kind="暂定值")})
    with (folder/"itf").open(encoding="utf-8-sig",newline="") as stream:
        data=list(csv.DictReader(stream))
    for d,label,unit,pattern,mult in [
        (3,"铁路集装箱货运量",KG,"CONTAINER.T.RAIL._T._T","3"),
        (3,"铁路集装箱运量（标准箱）","标准箱","CONTAINER.TEU.RAIL._T._T","0"),
        (4,"公路网长度（ITF）","公里","INFRASTRUCTURE.KM.ROAD._T.ROAD","0"),
        (4,"道路旅客周转量（ITF）",PK,"PASSENGER.PASKM.ROAD.ROAD._T","6"),
        (4,"道路货物周转量（ITF）",TK,"FREIGHT.TKM.ROAD._T._T","6"),
        (4,"道路伤亡事故（ITF）","起","CRASHES.CRA.ROAD._T._T","0"),
        (4,"道路事故死亡人数（ITF）","人","FATALITIES.PS.ROAD._T._T","0"),
        (4,"道路事故受伤人数（ITF）","人","INJURED.PS.ROAD._T._T","0"),
        (5,"国内沿海航运货物周转量（ITF）",TK,"FREIGHT.TKM.COASTAL._T._T","6"),
        (4,"高速公路长度","公里","INFRASTRUCTURE.KM.ROAD._T.MOTORWAYS","0"),
        (3,"铁路轨道长度","公里","INFRASTRUCTURE.KM.RAIL._T.TRACKS","0"),
        (3,"铁路电气化轨道长度","公里","INFRASTRUCTURE.KM.RAIL._T.ELEC","0"),
        (5,"海港集装箱货物重量",KG,"CONTAINER.T.MAR._T._T","3"),
        (5,"海港集装箱处理量","标准箱","CONTAINER.TEU.MAR._T._T","0"),
        (5,"内河航道长度","公里","INFRASTRUCTURE.KM.IWW._T.IWW","0")]:
        vals,refs={},{}
        for r in data:
            name=".".join(r[k] for k in ("MEASURE","UNIT_MEASURE","TRANSPORT_MODE","VEHICLE_TYPE","INFRASTRUCTURE_TYPE"))
            if pattern==name and r["OBS_VALUE"]:
                y=r["TIME_PERIOD"]
                check(r["REF_AREA"]==code and r["FREQ"]=="A" and r["UNIT_MULT"]==mult and y not in vals,r)
                vals[y]=float(r["OBS_VALUE"])
                if r["OBS_STATUS"]!="A":
                    refs[y]=dict(kind={"P":"暂定值","E":"估计值","B":"序列断点","D":"定义有差异"}[r["OBS_STATUS"]])
        if vals:
            note="ITF年度统计。"+("标准箱为20英尺等值单位。箱量、吨数及吨公里不能互相替代。" if pattern.startswith("CONTAINER") else "按ITF原始口径，保留各年发布状态。")
            if pattern.endswith(("TRACKS","ELEC")):
                note="轨道长度逐轨累计，多轨线路会重复计入。轨道公里与线路公里不能混用。"
            yield row(d,label,unit,"itf","DSD_TRENDS · "+code+".A."+pattern,vals,note,"ITF报告年度",kind="公布值",refs=refs)

