"""Regenerate the Australian profile entirely offline, using versioned selections."""
import csv
import json
from extract import ROOT, FY, src, series, numeric

BOM = "https://www.bom.gov.au/climate/current/annual/aus/"
BITRE = "https://www.bitre.gov.au/"
DATES = ["2022-02-08","2023-02-08","2024-02-08","2025-02-06","2026-02-09"]
CLIMATE = ["2021/Annual-Statement-2021.pdf","2022/Annual-Statement-2022.pdf","2023/","2024/Annual-Statement-2024.pdf",""]
SOURCE = "澳大利亚基础设施与交通经济研究局（BITRE）"
LIC = "© Commonwealth of Australia 2026，BITRE年鉴第2页注明CC BY 4.0及第三方等例外。仅引选定年度汇总，略去原图表并翻译。"
MORE = [
    src("bitre",SOURCE,"Australian Infrastructure and Transport Statistics Yearbook 2026",
        BITRE+"sites/default/files/documents/Australian%20Infrastructure%20and%20Transport%20Statistics%20Yearbook_2026.pdf","2026-12-11",LIC),
    src("index",SOURCE,"Australian Infrastructure and Transport Statistics—Yearbook 2026 · Release",
        BITRE+"resource/infrastructure/australian-infrastructure-and-transport-statistics-yearbook-2026","2026-12-11",LIC),
    *[src("bom"+str(i),"澳大利亚气象局","Annual Climate Statement "+str(2000+i),BOM+path,day)
      for i,(day,path) in enumerate(zip(DATES,CLIMATE),21)],
    src("queensland","昆士兰州重建局","Annual Report 2024–2025 · Resilient Homes Fund",
        "https://www.qra.qld.gov.au/sites/default/files/2025-09/Annual_Report_2024-25_0.PDF#page=13","2025年9月版"),
    src("nsw","新南威尔士州重建局","Northern Rivers progress · Resilient Homes Program Update",
        "https://www.nsw.gov.au/departments-and-agencies/nsw-reconstruction-authority/northern-region/northern-rivers/our-progress","2026-11-30数据截点"),
    src("extension","新南威尔士州政府","More time for flood impacted homeowners to raise, retrofit or relocate",
        "https://www.nsw.gov.au/ministerial-releases/more-time-for-flood-impacted-homeowners-to-raise-retrofit-or-relocate","2026-06-04"),
    src("oecd","经济合作与发展组织","Development Co-operation Profiles · Australia",
        "https://www.oecd.org/en/publications/development-co-operation-profiles_04b376d7-en/australia_b4d74d53-en.html","2026年版，含2025年援助初值"),
]
METHODS = {
    "freight": ("BITRE估算", "境内运输。跨方式用表1.1，公路货运自2021年起以经济数据建模，估计不确定性增加。"),
    "travel": ("BITRE估算", "境内机动客运。铁路含轻轨，按人次乘旅行距离统计。"),
    "board": ("公布值", "首府城市主要重轨运营商的客流合计，含起讫点在城市统计区外的行程。"),
    "light": ("公布值", "表中六个城市轻轨网络合计，非仅首府都市区。"),
    "capex": ("BITRE估算", "含政府、公共非金融企业和部分多式联运项目。按消费价格指数折算为2024–25财年不变价。"),
    "traffic": ("BITRE估算", "按车辆行驶距离计。2020年后缺少同类车辆使用调查，估计不确定性较高。"),
    "stock": ("登记数", "1月31日登记车辆。"),
    "safety": ("公布值", "按道路死亡数据库自然年统计，采用BITRE 2026年鉴版。"),
    "ships": ("BITRE估算", "BITRE按Lloyd’s List Intelligence资料估算。2023–24财年起统计存在断点。"),
    "ports": ("公布值","五个入表港口合计，按20英尺标准箱折算，不代表全国所有港口。"),
    "air": ("公布值", "民航公司统计。付费旅客不含因公免费搭乘的机组人员。")
}


def transport():
    with (ROOT/"transport.csv").open(encoding="utf-8-sig",newline="") as fp:
        for r in csv.DictReader(fp,delimiter="|"):
            method=r["method"]
            kind,note=METHODS[method]
            period={"stock":"1月31日","safety":"自然年"}.get(method,FY)
            where=f"第{r['page']}页 · 表{r['table']} · {r['column']}"
            values={k:numeric(v) for k,v in r.items() if k.isdigit() and v}
            if r["name"]=="铁路货物周转量":
                note="按表1.1跨方式总表，部分年份与表5.3的非散货及货运合计不一致。"
            yield series(int(r["domain"]),r["name"],r["unit"],"bitre",where,values,note,period,kind)
    for name, val, field in [("铺装道路长度",385810,"Paved total"),("未铺装道路长度",722727,"Unpaved")]:
        yield series(4,name,"公里","bitre","第58页 · 表4.1a · Australia · "+field,{"2025":val},
                     "据OpenStreetMap 2025全国汇总。年鉴注明来源及方法已变，未向前拼接。","2025年版","BITRE估算")


def observations():
    for name,unit,label,seq,desc in [
        ("全国平均气温距平","℃","National mean temperature",[.56,.50,.98,1.46,1.23],"以1961至1990年全国均温为基准。"),
        ("全国年降水量","毫米","Nationally averaged rainfall",[509.7,587.8,473.7,596,503],"由各年气候声明取全国面积平均降水量。")
    ]:
        vals={str(y):v for y,v in enumerate(seq,2021)}
        refs={y:dict(source="bom"+y[-2:],locator="年度摘要 · "+label) for y in vals if y!="2025"}
        yield series(1,name,unit,"bom25","年度摘要 · "+label,vals,desc,"自然年",refs=refs)


TEXT = [
    ("2025年全国平均气温比1961至1990年均值高1.23℃，降水量503毫米，较2024年少93毫米。若按水账户财年统计，2024–25年度降水为513毫米，主要水库6月底可用蓄水量较上一年同期减少5,500 GL。",
     "气候声明采用自然年，水账户采用7月至次年6月。水库指标仅含气象局系统统计的305座主要水库，储量变化也受取用水和蒸发等因素影响。",
     "bom21 bom22 bom23 bom24 bom25 water"),
    ("2025年末常住人口约2,779万，较上年末增加约39.9万。全年海外净迁移约29.9万，约占增量的四分之三。采用同版6月区域估算，八大首府都市区人口占全国的比例从2021年的67.2%升到2025年的67.9%。",
     "四季加总有舍入差。区域版以6月30日为准，2025年为初步估计，未与更新的年末人口混算。",
     "pop1 city1"),
    ("2025–26财年铁路承担境内货物周转量的56.4%，其中约92.5%为散货。客运的恢复幅度更大，铁路客运周转量从2021–22财年的84亿人公里升至200亿人公里，首府城市重轨贡献其中133亿人公里。",
     "全国货运采用年鉴表1.1。2024–25年表1.1铁路合计为4,467亿吨公里，表5.3为4,477亿，差异集中在非散货。客运人次和人公里覆盖范围不同。",
     "bitre index"),
    ("2025–26财年公路货运达2,615亿吨公里，铰接式货车约占79.5%。从2020–21到2025–26财年，机动车总行驶里程增长13.4%。按自然年计，道路交通事故死亡人数从2021年的1,131人增至2025年的1,306人。",
     "2020年后行驶里程估算的不确定性增加。事故和行驶量观察窗口不同，未相除。2025年道路长度改用新数据源，单年列出。",
     "bitre"),
    ("2025–26财年五个主要港口合计装卸926.8万标准箱，较上年增加约14.9万。沿海及国际航行船舶靠港次数同期从39,533次减至37,563次。沿海水运货物周转量也从870亿降至843亿吨公里。",
     "五港箱量、全国靠港次数和境内沿海周转量的范围不同，不能据此反推单船装载量。船舶及靠港统计在2023–24年度有口径断点。",
     "bitre"),
    ("2025–26财年国际航线付费旅客量比上年增长6.1%，达到4,564.7万人次。国际航空货运量却从111.9万吨降至110.2万吨。国内航线付费旅客也增加，但客座率由82.9%回落至82.2%。",
     "付费旅客按乘机人次计，不能视为入境人数。国内航空旅客周转量采用全国机动客运估算，覆盖范围与定期航空公司统计不同。",
     "bitre"),
    ("2024–25财年能源出口热值17,363 PJ，较上年下降564 PJ。同期可再生电力供应从339升至372 PJ，其中太阳能增加19 PJ，风电增加17 PJ，水电减少3 PJ。太阳能已占这三项合计的一半以上。",
     "能源热值与发电量是不同范围的指标，1 PJ为10的15次方焦耳。开采业实际增加值按国民账户计量，不能与实物量直接比较。",
     "energy asna_zip"),
    ("2020–21至2025–26财年，制造业实际增加值增长约2.0%。其中食品饮料及烟草制品从340.51亿升到384.12亿澳元，金属制品从282.72亿降至257.31亿澳元。行业合计的温和变化掩盖了分行业的分化。",
     "链式物量以2024–25年度为参考年，其他年度分项未必可加。制造业能源账户只到2024–25年。",
     "asna_zip energy"),
    ("2024–25财年农林渔业用水消耗约占全国67.2%，比上年少226 GL。同期小麦售出产量从2,802.8万吨回升至3,477.9万吨，油菜籽却从750.5万吨降至681.3万吨。农林渔业用水与特定作物销售量不能简单对应。",
     "大田作物采用ABS售出产量，当前表始于2022–23年度。其定义与包含自留粮、饲料等的总收成不同。1 GL为100万立方米。",
     "crops water asna_zip"),
    ("国民账户显示，2024–25财年货物和服务出口超过进口12.64亿澳元。2025–26财年出口继续增加，但进口增加更快，进而出现237.69亿澳元逆差。同期境内货物周转量仍增长约0.5%。",
     "进出口取现价澳元，包含服务。境内货运按吨公里计量，包含本地运输。两者不能组成实物贸易平衡表。",
     "asna_zip bitre"),
    ("2025–26财年实际GDP增长2.3%，人均实际GDP增长0.8%。联邦一般政府基础现金赤字从99.90亿扩大至222.54亿澳元。同期净债务从5,323.46亿增至5,499.69亿澳元，占GDP比重却从19.2%降至18.8%。",
     "联邦财政数据不含各州单独财政。净债务比重沿用9月决算发布的分母，10月修订的国民账户可能使复算比例变化。",
     "fboB fboA a22 a24 asna_zip"),
    ("2020–21至2025–26财年，电信服务实际增加值增长43.4%，计算机系统设计及相关服务增长36.8%。联邦一般研究费用同期从30.69亿升至42.81亿澳元，2025–26财年比上一年回落0.65亿。",
     "增加值按链式物量统计，研究费用按当期价格统计。一般研究为联邦功能分类的一部分，不能覆盖全国研发支出或衡量网络接入质量。",
     "asna_zip a22 a24 fboA"),
    ("2025–26财年联邦决算的国防功能费用为541.30亿澳元，较上年增加63.45亿。按同表一般政府总费用作分母，比重从约6.2%升至6.7%。",
     "仅列联邦一般政府国防功能的年度决算总额。该口径按权责发生制计量，区别于初始预算、现金支付和部门总拨款。",
     "a22 a24 fboA"),
    ("联邦自然灾害救济费用从2023–24财年的19.13亿升到2024–25财年的70.71亿澳元，下一年度回落至32.45亿。州级住房项目显示，政府买下房屋、原建筑拆除或迁移、住户完成改造是不同进度。",
     "联邦救济功能费用不能代替全部经济损失或居民实际收款。个别州案例不推算全国恢复率。",
     "a22 a24 fboA queensland nsw extension"),
    ("2025年官方发展援助暂定为32.912亿美元，较上年减少约9,294万美元。其中多边援助减少5,853万美元，超过总降幅的一半。同期援助占国民总收入的比例从0.19%降至0.18%。",
     "OECD按自然年和美元赠款等值计量，双边与多边分项有取整差。联邦决算另列外交和经济援助的澳元功能费用，二者覆盖范围不同。",
     "dac oecd a22 a24 fboA")
]

CASES = [
    dict(name="昆士兰州洪灾后的自愿回购",date="2021–22至2024–25财年",
         text="昆士兰南部洪灾后，州重建局的自愿回购项目在2024–25财年办妥最后418宗交割。累计回购685套，其中629套已拆除或移走，仍有56套列入后续工作。回购交割已完成时，建筑处置约完成91.8%。",
         limit="56套的后续处置在该年报中属于计划。没有按人数追踪长期居住、社区联系或迁出地收入变化。",sources=["queensland"]),
    dict(name="新南威尔士州北河地区住房项目",date="2026年6月至11月",
         text="州政府在6月宣布延长住房加高和改造的期限。北河地区11月30日的记录显示，1,008份回购报价中912份获接受，完成888宗交割。另一类房屋加固项目完成1,500项住房评估，批准415笔补助，229项工程完工。",
         limit="数字为项目累计阶段计数。加固与回购是不同方案，未将两类项目相加，也未将批准但未完工的工程判定为失败。",sources=["extension","nsw"])
]


def build():
    data = json.loads((ROOT/"facts.json").read_text(encoding="utf-8"))
    return dict(id="AUS",title="澳大利亚",local="Australia",
                lead="2025–26财年，铁路承担澳大利亚境内货物周转量的56.4%，公路则运送了大部分非散货。水账户显示，2024–25财年农林渔业约占全国用水消耗的三分之二。两州的灾后住房记录还揭示了回购交割与房屋处置的时间差。",
                sources=data["sources"]+MORE, series=sorted([*observations(),*data["series"],*transport()],key=lambda s:s["domain"]),
                sections=[dict(domain=i,text=t,limit=l,sources=ids.split()) for i,(t,l,ids) in enumerate(TEXT,1)],cases=CASES)


if __name__=="__main__":
    p=build()
    (ROOT/"profile.json").write_text(json.dumps(p,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("AUS",len(p["series"]),sum(len(s["values"]) for s in p["series"]))

