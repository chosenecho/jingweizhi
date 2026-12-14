"""Rebuild the Korean national profile from compact, versioned public facts."""
from __future__ import annotations

import json
from pathlib import Path

from enara import code6, meta_url, schema, url

ROOT = Path(__file__).resolve().parent
MOLIT = "韩国国土交通部"
MOIS = "韩国行政安全部"
MOF = "韩国海洋水产部"
MSIT = "韩国科学技术信息通信部"
KMA = "韩国气象厅"
MODS = "韩国国家数据处"
ORGS = {
    "2728": MOLIT, "1400": KMA, "1401": KMA, "1402": KMA, "104102": MOIS,
    "1200": MOLIT + "、韩国国土信息公社", "1011": MODS,
    "1249": "韩国铁道公社、SR", "1250": "韩国铁道公社", "125003": "韩国铁道公社",
    "1259": MOLIT + "及城市轨道运营机构",
    "1206": MOLIT, "1212": MOLIT, "121202": MOLIT, "1213": MOLIT,
    "1614": "韩国警察厅", "1265": MOF + " PORT-MIS", "1267": MOF + " PORT-MIS",
    "1264": MOF + "、韩国海洋交通安全公团", "1255": MOLIT, "1256": MOLIT,
    "1339": "韩国电力公社、气候能源环境部", "1163": "韩国电力交易所",
    "1150": "韩国产业通商部、汽车产业协会、贸易协会",
    "1152": "韩国产业通商部、钢铁协会", "1151": "韩国产业通商部、贸易协会",
    "1287": MODS + "、韩国农村公社", "1297": "韩国农林畜产食品部、气候能源环境部",
    "2455": "韩国关税厅", "245502": "韩国关税厅",
    "274304": "韩国农水产食品流通公社 KATI", "1106": "韩国企划预算处",
    "1326": MSIT + "、韩国科学技术企划评价院", "1348": MSIT, "275504": MSIT,
    "1699": "韩国国防部、企划财政部", "1628": MOIS, "1629": MOIS,
    "1309": "韩国山林厅", "1687": "韩国外交部、OECD", "1686": "韩国外交部、联合国秘书处"
}
FACTS = "仅引公开事实并注明出处，网页、附件和第三方资料仍适用原权利条件。"
NARA = "韩国国家数据处 지표누리（index.go.kr），仅摘取注明来源的统计事实。原表与第三方资料按各自权利声明使用。"
MOIS_URL = "https://www.mois.go.kr/frt/bbs/type010/commonSelectBoardArticle.do?bbsId=BBSMSTR_000000000008&nttId="
ITF_URL = ("https://sdmx.oecd.org/public/rest/data/OECD.ITF,DSD_TRENDS@DF_TRENDS,/"
           "KOR.A.....?startPeriod=2021&endPeriod=2025&format=csvfilewithlabels")


def source(id, org, title, url, released, terms=FACTS, sha256=None):
    return dict(id=id, org=org, title=title, url=url, released=released, terms=terms, sha256=sha256)


def additional_sources():
    return [
        source("mnd", "韩国国防部", "국방예산 추이 · 연도별 국방비 배분 추이 [본예산 기준]",
               "https://www.mnd.go.kr/mnd/193/subview.do", "含2026本预算的历年表，2026-12-14查阅", FACTS,
               "f5c19950393d1c232479fd1bb57efdb8a12f9d76c67d142501778391fde33678"),
        source("airbook", MOLIT, "2023 항공안전백서 · 표 1-2, 표 1-9",
               "https://www.airportal.go.kr/file/htmlOpen/upload/library/2023%20%ED%95%AD%EA%B3%B5%EC%95%88%EC%A0%84%EB%B0%B1%EC%84%9C.pdf#page=21",
               "2023年版，表1-9采用2024-04航空统计"),
        source("rice", MODS, "2026년 쌀 생산량조사 결과",
               "https://mods.go.kr/boardDownload.es?bid=228&list_no=447924&seq=1#page=8", "2026-11-13",
               "国家数据处公报页面标注公共开放许可 KOGL 第1类。摘录第4页全国数据，表头和说明译为中文。",
               "f62452a7b7b2b31f6f3f8bd7ad8cfef9bc6f0e084a40fb88b80aa491b5094e8a"),
        source("kita", "韩国贸易协会", "K-stat 무역통계 · 수출입 총괄",
               "https://stat.kita.net/stat/kts/ktsMain.screen", "含2026年1至10月的版本，仅取完整年度，2026-12-14查阅",
               FACTS, "f8b71ddd060050c18a8c34555c751c3372730a20e9547ef5c908c6288e69d35d"),
        source("itf", "OECD / 国际运输论坛", "Annual transport trends · Korea (DSD_TRENDS@DF_TRENDS 1.0)",
               ITF_URL, "2026-12-14检索，年度表2021至2025",
               "OECD (2026), Annual transport trends, ITF, OECD Data Explorer，访问日期2026-12-14。按OECD数据条款署名并保留后续署名要求，第三方限制另计。",
               "550d9a08ea0fe2324042412c190276061e864ba5acd3664ebf2e15b4bc4d252e"),
        source("dac", "经济合作与发展组织（OECD）", "Development Co-operation Profiles · Korea",
               "https://www.oecd.org/en/publications/development-co-operation-profiles_04b376d7-en/korea_d358baed-en.html",
               "2026年版，含2025年初值"),
        source("rain23", "韩国铁道公社 KORAIL", "8일부터 수해로 중단된 영동선 전 구간 열차 운행 재개",
               "https://info.korail.com/info/selectBbsNttView.do?bbsNo=199&key=911&nttNo=20743", "2024-01-05"),
        source("homes", MOIS + "／大韩民国政策简报", "경북·경남·울산 산불 1년…“1조 8800억 원 규모 복구 집행 중”",
               "https://www.korea.kr/news/policyNewsView.do?newsId=148960951", "2026-03-17"),
        source("april", MOIS, "여름철 우기 대비 재해복구사업 추진상황 점검", MOIS_URL + "125701", "2026-05-04"),
        source("june", MOIS, "부처 장벽 허물고 현장 유공자 포상, 3개 부처 합동 수여식 개최",
               MOIS_URL + "128432", "2026-08-04"),
        source("shelter", MOIS, "추석 앞두고 경북 산불 피해지역 이재민 주거 안전 챙긴다",
               MOIS_URL + "129646", "2026-09-21"),
        source("raildef", MOLIT, "철도 여객수송 추이 · 지표설명", meta_url("1249"), "2026-02-11", NARA),
        source("safetydef", "韩国警察厅", "교통사고 현황 · 지표설명", meta_url("1614"), "2026-11-26", NARA),
        source("roaddef", MOLIT, "도로현황 · 지표설명", meta_url("1206"), "2026-05-29", NARA),
        source("trafficdef", MOLIT, "도로종류별 평균 일교통량 · 지표설명", meta_url("1212"), "2026-05-13", NARA),
        source("mobile", MSIT, "사업자별 이동전화 가입현황", url("275502"), "2026-11-13", NARA),
    ]


def years(seq, start=2021):
    return {str(y): v for y, v in enumerate(seq, start)}


def portal_series(inputs):
    for spec in schema():
        code, row = spec["code"], spec["row"]
        item = dict(domain=int(spec["domain"]), name=spec["name"], unit=spec["unit"],
                    period=spec["period"], kind="公布值", source="k" + code,
                    locator=code6(code) + " · " + row,
                    values=inputs[code]["facts"][row].copy(), note=spec["note"])
        if code == "1256" and row == "국내선 화물량":
            item["values"]["2023"] = 212436
            item["refs"] = {"2023": dict(source="airbook", locator="表1-9 · 화물 / 국내，2023列", kind="白皮书值")}
        if code == "1699":
            total = row == "국방비 / 총액"
            vals = [528401, 546112, 570143, 594244] if total else [13.9, 13.0, 12.8, 13.2]
            item["values"].update(years(vals))
            item["kind"] = "本预算"
            column = "국방비" if total else "정부재정대비"
            item["refs"] = {y: dict(source="mnd", locator="首表 본예산 기준 · " + column) for y in years(vals)}
        elif code == "1687":
            item["refs"] = {"2025": dict(kind="暂定值")}
        elif code == "1686":
            item["kind"] = "预算分摊"
        elif code == "1106":
            item["kind"] = "决算"
        item["values"] = dict(sorted(item["values"].items()))
        yield item


def extra_series():
    def add(domain, name, unit, source_id, row, seq, note, period="自然年", kind="公布值"):
        return dict(domain=domain, name=name, unit=unit, source=source_id, locator=row,
                    period=period, kind=kind, values=years(seq), note=note)
    for domain, name, unit, key, seq, note in (
        (3, "铁路轨道总长", "公里", "RAIL · INFRASTRUCTURE · KM · TRACKS", [9874, 9912, 9959, 10390],
         "ITF的Rail tracks指标。多股轨道可分开计长，不当作线路营业里程。"),
        (3, "铁路电气化里程", "公里", "RAIL · INFRASTRUCTURE · KM · ELEC", [3273.7, 3292, 3385, 3385],
         "ITF的Electrified指标。分母口径未统一，不以轨道总长相除。"),
        (3, "铁路集装箱运输重量", "千吨", "RAIL · CONTAINER · T", [9373, 8429, 7835, 8470],
         "货物重量，区别于集装箱数或货物周转量。"),
        (3, "铁路旅客周转量", "百万人公里", "RAIL · PASSENGER · PASKM · RAIL", [70335, 82900, 93530],
         "ITF旅客周转口径，与韩国国内干线客运表机构范围可能不同。"),
        (4, "公路货物周转量", "百万吨公里", "ROAD · FREIGHT · TKM", [139933, 135192, 135610, 134205],
         "ITF按公路方式统计。"),
        (4, "公路旅客周转量", "百万人公里", "ROAD · PASSENGER · PASKM · ROAD", [356652, 372447, 381416],
         "ITF公路客运，含小汽车和巴士。"),
        (4, "公路巴士旅客周转量", "百万人公里", "ROAD · PASSENGER · PASKM · BUSES", [47139, 53833, 57726],
         "公路旅客周转量中的巴士部分。"),
        (5, "沿海水运货物周转量", "百万吨公里", "COASTAL · FREIGHT · TKM", [29770, 31556, 29865, 30335],
         "沿海航运周转量，勿与港口装卸量混算。"),
        (5, "海运集装箱运输重量", "千吨", "MAR · CONTAINER · T", [531709, 503354, 517327, 552024, 552901],
         "ITF以吨计的海运集装箱运输量，与计费吨和标准箱量分别列示。"),
    ):
        yield add(domain, name, unit, "itf", "KOR.A · " + key, seq, note)
    for name, unit, column, seq, note in (
        ("水稻种植面积", "公顷", "재배면적", [732477,727054,708012,697713,677514,670047],
         "稻作种植面积，包含水田稻和旱稻。"),
        ("稻米产量", "千吨", "생산량", [3882,3764,3702,3585,3539,3508],
         "抽样估计，按糙米加工为白米的重量比92.9%折算，含水田稻和旱稻。"),
        ("水田稻单位面积稻米产量", "公斤/10公亩", "10a당 생산량", [530,518,523,514,522,524],
         "表下注明单产仅为水田稻，10公亩等于0.1公顷。按92.9%加工率折算。")
    ):
        yield add(9, name, unit, "rice", "印刷页4 · 表1 가 · " + column, seq, note, "收获年度", "调查值")
    for name, column, seq in (
        ("货物出口总额", "수출액", [644400,683585,632226,683609,709330]),
        ("货物进口总额", "수입액", [615093,731370,642572,631767,631895])
    ):
        yield add(10, name, "百万美元", "kita", "수출입 총괄 · " + column, seq,
                  "K-stat货物贸易汇总，现价美元，不含服务。取更新后的完整年份。")

# Reported numbers in the analysis below are checked independently in verify.py.
TEXT = [
    ("2025年全国平均气温13.7℃，比2024年低0.8℃，但夏季平均气温从25.6℃升至25.7℃。同期降水分布也有变化。2023年6至8月降水占全年58.3%，2025年为46.7%。年均气温和年降水量会掩盖季节差异。",
     "全国气温和降水是62个长期观测站的汇总。五年仅反映近期波动，不能用来判定长期气候趋势或地方极端值。",
     "k2728 k1400 k1401 k1402"),
    ("2021至2025年，全国居民登记人口减少52.1万。同期首尔减少20.9万，仁川与京畿道合计增加26.9万，三地合计占全国的比例由约50.4%升至51.0%。2025年出生人数连续第二年回升，但死亡仍比出生多108,627人。即使同一年，按规划用途和按行政区划统计的城市人口占比也相差0.6个百分点。",
     "登记人口与人口普查的覆盖范围不同。死亡与出生之差只反映自然变动，不能解释迁移或登记调整。",
     "k104102 k1200 k1011"),
    ("2021至2025年干线铁路客运量增长68.4%，铁路货物周转量下降28.4%。水泥减少9.40亿吨公里，约占铁路货运净降幅的49%。集装箱周转量也有所减少，但在铁路货物周转量中的份额由45.0%升至55.8%。客运总量在2024年出现落差，主要见于广域电铁，干线仍在增长。",
     "广域电铁只含韩国铁道公社运营部分，2024年落差的原因未核实。城市轨道按上车统计，分开列示。ITF的轨道总长与电气化里程口径不同，未据此推算电气化率。",
     "k1249 raildef k1259 k1250 k125003 itf"),
    ("2021至2025年高速国道里程增长16.6%，但按路段长度加权的日均交通量只增加3.7%。2025年比上年少504辆次，分项中小客车减少637辆次，巴士减少6辆次，货车增加139辆次。同期公路交通事故死亡人数从2,521人升至2,549人，受伤人数继续下降。",
     "日均交通量的调查路段会变化。2021年高速国道分车型之和比合计少90辆次，保留原表差异。铺装率仅以已通车里程为分母。缺少行驶总里程时，不推断单位里程事故风险。",
     "k1206 roaddef k1212 trafficdef k121202 k1213 k1614 safetydef itf"),
    ("2025年贸易港货物吞吐量按计费吨同比下降约0.7%，集装箱吞吐量却增加37.6万标准箱。转运箱增加52.6万，足以抵消进出口箱减少的15.3万。转运占总箱量约44.9%，港口箱量增长与本国进出口货量可以出现不同方向。",
     "计费吨按重量或体积折算取高，TEU按箱型折算，吨公里还包含运输距离。三者不相加。分项与合计保留原表取整差。",
     "k1265 k1267 k1264 itf"),
    ("2025年国际航线旅客量达9,454.8万人次，比2024年增加约562.1万人次。国内航线则从2022年的3,632.8万人次降至2025年的3,024.5万人次，连续三年下滑。同期国内航空总货运量也从229,355吨降到196,741吨。",
     "国际航线统计出发与到达，国内航线统计出发。总货运含行李与邮件，随客流变化。2023年国内货运量采用白皮书表1-9的212,436吨，保留来源差异说明。",
     "k1255 k1256 airbook"),
    ("2021至2025年营业用设施发电量增长3.3%。其中核能发电占比由27.4%升至31.0%，新能源与可再生能源合计由7.5%升至11.4%。煤电五年内总体减少，但2025年比上年回升3,668吉瓦时。",
     "按营业用设施的发电量计算，不含自用设施。韩国新能源与可再生能源合并统计。最高负荷日装机容量与全年发电量属于不同维度。",
     "k1339 k1163"),
    ("2025年汽车整车产量比2023年减少14.2万辆，同期汽车出口额却由708.6亿升至719.7亿美元。钢材表观消费量从2021年的5,600万吨降至2025年的4,360万吨，降幅22.1%，大于钢材产量的14.2%。钢材出口量同期增加110万吨。",
     "汽车出口额按MTI 741统计，不能从金额变化推断车辆出口数量或单价。钢材与粗钢口径不能互换，船舶类出口额含相关结构物及零部件。",
     "k1150 k1152 k1151"),
    ("稻作面积从2021年的73.25万公顷降到2025年的67.75万公顷，2026年又降至67.00万公顷。2026年水田稻单产略升，全国稻米产量仍降至350.8万吨。水资源保障也有不同观察尺度，2021至2024年农村面级地区自来水普及率提高2.9个百分点，同期有灌溉设施保障的水田面积减少3.7万公顷。",
     "自来水普及率衡量生活供水，不能代表农田灌溉。稻米总产量含旱稻，单产只指水田稻。耕地面积调查和设施统计各有调查基础。",
     "k1287 k1297 rice"),
    ("2025年货物出口总额比2024年增加257.21亿美元，半导体出口额同期增加314.86亿美元，意味着其他商品合计减少约57.65亿美元。半导体也占进口重要位置，2025年进口额757.87亿美元，略高于原油的753.05亿美元。",
     "金额按当期美元统计。半导体进出可以处于不同加工阶段，差额不能代表本国增加值。商品分项只取关税厅前十商品表可核对的2023至2025年。",
     "kita k2455 k245502 k274304"),
    ("2025年国家债务决算为1,305.2万亿韩元，比2024年增加130.2万亿。其中央政府债务增加126.9万亿。2024年债务余额上升而占GDP比重下降，2025年比重又从45.8%升至48.8%，说明仅看余额增量无法判断比重的方向。",
     "采用中央债务加地方净债务的国家口径。分项独立取整，GDP修订会影响比率。未把2026年追加预算和后续预测作为决算。",
     "k1106"),
    ("2024年企业执行的研发经费占全国约81.4%。相较2023年，企业执行额增加12.402万亿韩元，全国增加11.9722万亿，公共研究机构执行额下降抵消了部分增量。2021至2025年高速互联网订户增长9.9%，固定本地电话线路减少20.6%。",
     "研发按执行机构划分，未区分资金最终来源。通信线路可一人多线。移动通信采用固移合表，2024年为8,922.3万线，运营商分表为8,460.2万线，差异原因未核实。",
     "k1326 k1348 k275504 mobile"),
    ("按年初本预算，2026年韩国国防预算总额为65.8642万亿韩元，比2025年增加4.6173万亿，增幅约7.5%。同期占政府一般会计财政规模的比重从12.9%升至13.0%，仍低于2021年的13.9%。",
     "只比较全国名义本预算。一般会计分母与GDP、全口径财政支出不同，追加预算和实际支出另计。",
     "mnd k1699"),
    ("2024年自然灾害财产损失为9,107亿韩元，恢复费用为12,379亿。其中7,810亿来自国库支持，2,479亿为地方配套，另有2,090亿用于地方自行恢复。山林厅另行统计的林火在2025年共459起，少于2022年的756起，过火面积却超过后者四倍。灾害次数不足以衡量恢复工作量。",
     "自然灾害年报可核对至2024年，2023年起死亡及失踪人数纳入寒潮影响。林火金额只含立木损失，不能与行政安全部财产损失直接合并。恢复费用也不等于工程完成率。",
     "k1628 k1629 k1309 homes april june shelter"),
    ("韩国2025年官方发展援助暂定为38.75亿美元，比2024年减少1.56亿美元。双边援助增加0.22亿美元，多边援助减少1.78亿美元，后者解释了总额下行。OECD按不变价格计算的降幅为2.3%，与当期美元约3.9%的降幅有别。",
     "2018年后援助按赠款等值计算，2025年为初值。联合国经常预算分摊是另一套口径，既不直接代表缴付，也不与发展援助相加。",
     "k1687 k1686 dac")
]


def cases():
    return [
        dict(name="暴雨后铁路修复与复运公告", date="2023年7月至2024年1月",
             text="2023年7月暴雨后，韩国铁道公社与国家铁道公团共同修复受损的岭东线民用铁路。公社于2024年1月5日宣布已完成设施修复、试运行与最终安全检查，计划1月8日恢复全线服务。工程检查完成和对外公布的复运日期相隔三天。",
             limit="公告发布于预定复运日前，可确认修复和检查进度。未用公告推定首日实际客流、准点率或其他线路的恢复时间。", sources=["rain23"]),
        dict(name="山火后安置住房与长期居住", date="2025年3月至2026年8月",
             text="2025年3月大规模山火使庆北、庆南及蔚山3,358户失去住房。至次年3月通报，2,531户曾获临时组合住房，其中295户因新建、购买或租赁等搬出，仍住临时住房的有2,236户。同期1,031项公共设施恢复工程完成440项，4月底增至561项。",
             limit="工程数与安置户数的分母不同。8月底另有庆北五市郡1,898户仍住临时住房的记录，范围较窄，不能与三地3月总数直接相减。",
             sources=["homes", "april", "shelter"]),
        dict(name="同一批灾后工程的两次进度检查", date="2026年4月至6月",
             text="4月底行政安全部把2025年山火和暴雨灾后工程合并统计，共10,135项，完成6,781项。单看其中9,104项暴雨相关工程，4月底完成6,220项，6月底同规模统计为8,534项，新增2,314项，完成比例由68.3%升至93.7%。",
             limit="6月底通报涵盖暴雨、台风等，未把1,031项山火工程计入这组分母。比较依据是同一主管部门的汇总数，未逐笔核对项目清单，不能推出住房恢复或投资支付比例。",
             sources=["april", "june"])
    ]


def build():
    inputs = json.loads((ROOT / "enara.json").read_text(encoding="utf-8"))
    sources = [source("k" + code, ORGS[code], "e-나라지표 · " + v["title"],
                      url(code), v["updated"], NARA, v["sha256"]) for code, v in inputs.items()]
    series = sorted([*portal_series(inputs), *extra_series()], key=lambda x: x["domain"])
    return dict(id="KOR", title="韩国", local="대한민국",
                lead="2021至2025年，韩国干线铁路客运量增长68.4%，铁路货物周转量下降28.4%。2025年港口集装箱增量主要来自转运，国内进出口箱量反而减少。山火后的住房安置与工程复建记录，展示了两种不同的恢复进度。",
                sources=sources + additional_sources(),
                sections=[dict(domain=i, text=t, limit=l, sources=s.split()) for i, (t, l, s) in enumerate(TEXT, 1)],
                series=series, cases=cases())


if __name__ == "__main__":
    profile = build()
    (ROOT / "profile.json").write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("KOR", len(profile["series"]), "series", sum(len(s["values"]) for s in profile["series"]), "observations")

