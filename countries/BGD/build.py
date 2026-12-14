"""Rebuild profile using the small, versioned data selection only."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parent
D=json.loads((ROOT/"values.json").read_bytes())
SRC=json.loads((ROOT/"sources.json").read_bytes())


def series():
    out=[]
    used=set()
    def data(key):
        used.add(key)
        return D[key]
    def add(d,name,u,source,loc,v,note,start=2021,p="自然年",k="公布值",refs=None):
        row=dict(domain=d,name=name,unit=u,source=source,period=p,kind=k,locator=loc,
                 values={str(i):x for i,x in enumerate(v,start) if x is not None},note=note)
        if refs:row["refs"]=refs
        out.append(row)

    fy="截至 6 月财年"
    pre={"2026":{"kind":"初步值"}}
    for line in """47 11 现价基本价格增加值
48 11 现价税收减补贴
49 11 现价国内生产总值
51 9 农林渔业
53 9 作物与园艺
54 9 畜牧业
55 1 林业及相关服务
56 9 渔业
57 8 广义工业
58 8 采矿采石
61 8 制造业
62 8 大型制造业
63 8 中小微制造业
64 8 家庭制造业
65 7 电力、燃气、蒸汽与空调供应
66 7 电力供应
67 7 燃气供应
68 9 供水、污水及废弃物处理
69 8 建筑业
70 11 服务业
71 10 批零和机动车维修
72 10 运输仓储业
73 4 陆运业（含铁路）
74 5 水运业
75 6 航空运输业
76 10 仓储及运输辅助服务
77 10 邮政快递业
78 10 住宿餐饮业
79 12 信息通信业
80 11 金融保险
88 2 教育服务
89 14 健康及社会工作
92 11 实际基本价格增加值
93 11 实际税收减补贴
94 11 实际国内生产总值
96 11 国内需求
97 11 最终消费
98 11 私人消费
99 11 政府消费
100 11 国内投资
101 11 私人投资
102 11 公共投资
103 10 货物服务净出口
104 10 货物服务出口
105 10 货物服务进口
106 11 市场价格国内总支出
108 11 支出法统计差异
109 15 境外净要素收入
110 11 国民总收入
111 15 境外经常转移净额
112 11 国民可支配总收入
113 11 国内总储蓄
114 11 国民总储蓄""".splitlines():
        r,d,n=line.split()
        real=51<=int(r)<=94
        if 51<=int(r)<92:n+="实际增加值"
        add(int(d),n,"百万塔卡","nag",f"NAG_2015-16 · G{r}:L{r}",[round(x,2) for x in data("n"+r)],
            ("2015/16 财年不变价。" if real else "当期价格。")+"BBS 国民账户，以财年结束年标记，2026 年为初步估计。",p=fy,refs=pre)
    for line in """11 公共服务 Public Services
13 国防服务 Defence Services
2 教育科技 Education and Technology
14 卫生 Health
14 社会保障及福利 Social Security & Welfare
2 住房 Housing
9 农业 Agriculture
10 运输与通信 Transport & Communication
4 道路运输公路司 Roads Transport and Highways
3 铁路部 Ministry of Railways
5 航运部 Ministry of Shipping
6 民航旅游部 Ministry of Civil Aviation
12 邮政电信司 Posts & Telecommunication
4 桥梁司 Bridges Division
11 利息 Interest
11 运营总计 Operating
11 发展总计 Development""".splitlines():
        d,n,key=line.split(" ",2)
        summed=key not in ["Operating","Development","Interest"]
        add(int(d),n+"实际支出","千万塔卡","fy25","PDF 页 14–17 附录 1、2 · "+key+" · Actual",data(key),
            ("运营与发展支出合计，" if summed else "取对应支出总额，")+"1 crore 为一千万。各部门与功能分类有重叠。以附录计，可能与正文汇总有差异。",p=fy,k="分项合计" if summed else "实际支出")
    for s,cols,names,d,table,ix,unit,note in [
        (10,"BC BD BE BF BG BH BK BM BR BS".split(),"信用卡净数 借记卡净数 预付卡净数 银行卡合计 网上银行客户 网上银行交易 移动金融交易 移动金融订阅 自动柜员机 销售终端机",12,"IIG","15–19、32","张 张 张 张 户 笔 笔 户 台 台","交易为财年累计，其他为期末记录。客户及订阅可能重复，移动金融订阅存在年间跳变。"),
        (11,"BCDEFGHIJKLMN","商品出口离岸额 商品进口离岸额 商品贸易差额 服务收入 服务支出 服务净额 初次收入流入 初次收入流出 初次收入净额 官方二次收入净额 私人二次收入净额 二次收入净额 经常账户余额",10,"III A","17、22、27、32、37、42","千万塔卡","国际收支口径，商品进出口均按离岸价。净额保留正负号。"),
        (12,"BCDEI","外资股本流入 外资收益再投资 外资公司间贷款 外商直接投资流入 外商直接投资存量",15,"IIIB","25、30、35、40、45、50","百万美元","存量取财年末，流量含正负调整，2026 财年为初值。"),
        (15,"BCHI","统计棉纱产量 统计棉布产量 统计糖产量 统计化肥产量",8,"VIA","16–20","千包 千米 吨 吨","主要工业品生产表的报告范围，各产品覆盖厂家可能不同。")]:
        for c,n,u in zip(cols,names.split(),unit.split() if " " in unit else [unit]*len(cols)):
            add(d,n,u,"et",f"Table {table} · {c} 列，行 {ix}",[round(v,2) for v in data(str(s)+c)],note,p=fy,refs=pre if s==12 else None)
    for c,n in zip("BDFHJLPRVX","奥斯稻 阿曼稻 博罗稻 小麦 甘蔗 油菜与芥菜籽 绿豆 小扁豆 茶 黄麻".split()):
        for i in range(2):
            col=chr(ord(c)+i)
            add(9,n+["产量","种植面积"][i],["千吨","千英亩"][i],"et","Table V · "+col+"33–37",data("14"+col),
                "按作物年度对应财年，稻季分别列示。复种使分季面积不能代表独立耕地。",p=fy)
    add(2,"国民账户采用人口","百万人","et","Table IXD · R50、52、54、56、58、60",[round(v*10,2) for v in data("22R")],
        "原表千万人乘十换算，服务于人均核算，2026 财年初值。",p=fy,refs=pre)
    for c,n,u in [('B','出国就业人数','人'),('C','劳动者汇款','百万美元')]:
        a=[round(x,2) for x in data('32'+c)]
        note="按出境就业记录或汇款流量计，无法将汇款与当期新出国人员一一配对。"
        add(15,n,u,"et",f"Table XVIII · {c}15–19、32",a[:6],note,p=fy)
        add(15,n+"（10 月）",u,"et",f"Table XVIII · {c}49",a[-1:],note,2026,"10 月单月")
    for key,n,u in [('60_3','铁路客运量','千人次'),('60_6','铁路旅客周转量','千人公里'),('60_9','铁路平均乘距','公里'),('71_3','铁路货运量','千吨')]:
        add(3,n,u,"train","PDF 页 60 表 18" if key.startswith("60") else "PDF 页 71 表 28",data("r"+key),"孟加拉国铁路局东西两区合计，按财年计。",p=fy)
    roads=[data(str(y)) for y in range(2021,2026)]
    for i,n in enumerate(["国道","区域公路","县级公路","公路总计"]):
        add(4,"RHD 管理"+n+"里程","公里","pock","PDF 页 62 表 11.1",[r[i] for r in roads],"道路与公路局管理范围，保留原表合计和分项的整公里取舍差。")

    for prefix,table,d,yr,p,unit,note,keys,names in [
        ("12","2.2",2,2021,"7 月 1 日","百万人","统计局 SVRS 2023 版各年估计。","Total","年中人口估计"),
        ("24","4.1",9,2021,"自然年","%","统计局 SVRS 家庭调查，部分设施类别可重叠。","Safely Managed|Improved Toilet|Open Defection|Having Both","安全管理饮水家庭比例 改良卫生间家庭比例 露天排便家庭比例 洗手处有水和肥皂的家庭比例"),
        ("58","10.1",7,2023,fy,"兆瓦 吉瓦时 吉瓦时 十亿立方英尺 十亿立方英尺","电力发展委员会 BPDB 与油气矿产公司 Petrobangla。发电总项含进口电量。","Total Generation Capacity|Total Generation (MkWh)|Total Consumption (MkWh)|Production (BCF)|Total Consumption (BCF)","发电装机容量 电力供应总量 国内用电总量 天然气产量 天然气消费量"),
        ("58","10.2",7,2023,fy,"吉瓦时","BPDB 供电来源，水电与其他可再生能源分列。","Power Import|Natural Gas|Hydro|Renewables","电力进口量 天然气发电量 水力发电量 其他可再生能源发电量"),
        ("59","10.3",7,2023,fy,"吉瓦时","BPDB 按用途列报用电量，每百万千瓦时合一吉瓦时。","Domestic Service|Agriculture|Industrial Service|Commercial Service|Others","居民用电 农业用电 工业用电 商业用电 其他用电"),
        ("62","11.2",3,2023,fy,"辆 辆 公里","孟加拉国铁路局年度报告数，线路按营业路线长度计。","Coaches|Freight Wagons|Route (Kilometers)","铁路客车 铁路货车 铁路路线长度"),
        ("62","11.3",6,2023,fy,"千人次 吨 架","仅孟加拉航空公司 Biman 的运营统计，机队取总数。","Passengers carried|Cargo carried|Total","孟加拉航空载客量 孟加拉航空货运量 孟加拉航空机队总数"),
        ("63","11.4",4,2023,"自然年","辆","公路运输管理局 BRTA 年度登记总量，分项未采用。","Total","机动车登记量"),
        ("63","11.5",12,2024,"12 月","百万户","电信监管委员会 BTRC，按订阅记录计，允许一人多户。","Mobile Subscribers|Internet Subscribers","移动通信订阅 互联网订阅"),
        ("63","11.6",12,2023,"调查年","%","统计局家庭信息通信接入调查，中间年份未补齐。","Computer|Internet|Mobile phone|Electricity connection","家庭电脑接入率 家庭互联网接入率 家庭手机接入率 家庭通电率"),
        ("68","12.2",1,2024,fy,"公顷","林业局当期造林面积，社会林业只取面积项。","Coastal forests/Mangrove|Hectare","沿海林及红树林造林 社会林业造林")]:
        for key,n,u in zip(keys.split("|"),names.split(),unit.split() if " " in unit else [unit]*len(names.split())):
            a=data(prefix+key)
            add(d,n,u,"pock",f"PDF 页 {prefix} 表 {table} · {key}",[a[0],None,a[1]] if p=="调查年" else a,note,yr,p)

    if used!=set(D):raise ValueError(used^set(D))
    return sorted(out,key=lambda s:s["domain"])


SECTIONS=[
(1,"pock nag","林业局报告的沿海林及红树林造林面积从 2024 财年 11,745 公顷降到 2025 财年 460 公顷。同期林业及相关服务实际增加值仍增长约 4.9%。前者记录一类新增种植，后者包含范围更广的林业产出。","新造林面积受项目进度影响，不能据此推算森林净损失或海岸防护效果。"),
(2,"pock et","2023 年 7 月人口抽样登记估计为 1.7292 亿人，同年 6 月结束的财年国民账户采用 1.708 亿人。到 2026 财年，后者初值达到 1.748 亿。计算人均经济量时应沿用核算表中的分母。","两套人口估计的观测时点和版本不同，差距不能解释为单月增减。"),
(3,"train pock fy25","从 2021 到 2024 财年，铁路客运由 3,689.8 万增至 7,411.4 万人次，货运却从 546.7 万降至 208.4 万吨。铁路部 2025 财年实际开支 6,855 千万塔卡，其中发展支出为 2,980 千万。","客货运序列止于 2024 财年。后续车辆数和财政支出无法补出运量。"),
(4,"pock fy25","2021 至 2025 年，公路局管理总里程净增 375 公里。其中，国道增加 459 公里，区域公路增加 257 公里，县级公路减少 342 公里。结构变化比总里程变化明显。","不含其他机构管理的乡村道路。分项取整与分类变化使其不宜用作新建里程。"),
(5,"nag fy25","航运部实际开支从 2021 财年 3,899 增至 2025 财年 7,544 千万塔卡，水运实际增加值同期从约 1,382 亿降至 1,373 亿塔卡。2026 财年初值又小幅走低。","财政数字是现价部门支出，行业增加值按不变价计。两项都不能换算成港口吞吐量。"),
(6,"pock nag","孟加拉航空 2025 财年运送 338.3 万人次，比上年增加 32.5 万人次，货运增加 4,525 吨。全国航空运输业实际增加值同期增长约 6.7%。","航空公司统计只覆盖 Biman，不能据此估计全国机场旅客和货物总量。"),
(7,"pock nag","2023 至 2025 财年，电力供应总量增加 12,737 吉瓦时，其中进口电量增加 5,982 吉瓦时。同期天然气发电量减少 1,400 吉瓦时，居民用电增加 7,809 吉瓦时。","电力发展委员会的总量表已含进口电力，避免重复加入。用电量与供应的差额不能全部计为技术损耗。"),
(8,"nag et","2021 至 2025 财年，制造业实际增加值上升约 32.4%。2026 财年初值显示家庭制造业增幅约 5.3%，大型制造业约 2%。央行主要产品表同期只提供部分实物量。","制造企业规模分组按国民账户。单项棉布产量的波动不能直接外推至整个纺织业。"),
(9,"pock et","三季稻米产量合计从 2021 财年 3,760.8 万吨增至 2025 财年 4,063 万吨。阿曼稻与博罗稻合计增加 351.3 万吨，抵消了奥斯稻的减产。2023 年安全管理饮水家庭占比为 71.22%。","农业种植按季节汇总，饮水指标来自家庭调查，无法借此估计灌溉覆盖。"),
(10,"et nag","按国际收支离岸价计，2026 财年商品进口额比上年增加约 11.9%，出口额增加约 1%。商品贸易逆差扩大到约 3.34 万亿塔卡，二次收入净流入部分抵消了商品和服务逆差。","商品贸易和国民账户货物服务出口口径不同。经常账户另计初次及二次收入。"),
(11,"nag fy25","2026 财年实际国内生产总值初步增长约 4.14%。此前的 2025 财年财政报告显示，运营支出同比增加 61,972 千万塔卡，发展支出减少 57,319 千万，两者合计只增加约 0.75%。","财政支出采用附录实际执行额。国民账户中的公共投资和政府消费另有核算范围。"),
(12,"pock et","2023 至 2025 年，家庭互联网接入率由 43.6% 升至 55.1%。电信监管部门记录的互联网订阅则从 2024 年 12 月的 1.311 亿户降至一年后的 1.2967 亿户。","家庭共用接入与订阅合同的分母不同，两段观察期也不一致。网上银行客户可能在多家银行开户。"),
(13,"fy25 early fy24","财政部国防服务类别 2023 财年实际支出为 31,789 千万塔卡，到 2025 财年为 37,576 千万。与 2021 财年 36,198 千万相比，名义增幅约 3.8%。","仅取国家年度预算执行按功能分类的合计额，未扣除通胀。"),
(14,"un pock fy25","统计局 2015 至 2020 年灾害损失调查中，洪水造成的损失占总额约 56.4%。灾后饮水与卫生恢复有单独的服务记录。2025 财年社会保障和福利实际开支合计 35,369 千万塔卡。","福利分类包含常规支出。历史损失调查和救援项目覆盖人群、时期均不同。"),
(15,"et un","2026 财年出国就业人数从上年约 101.6 万降至 96.9 万，劳动者汇款却从约 303 亿增至 356 亿美元。此后 10 月单月汇款约 28.74 亿美元。","汇款包含此前已在境外就业者的资金。私人汇款、外商直接投资与国际人道援助分别计量。")
]
CASES=[
("洪水后的社区饮水卫生服务","2024 年洪水至 2025 年 3 月","联合国儿童基金会第 71 期人道情况报告第 3 页记录，2025 年第一季度针对上年洪水的早期恢复行动向 56,446 人提供饮水、环境卫生和个人卫生支持，其中 21,723 人获得安全用水。","安全用水人数已含在服务人数内。这是项目覆盖记录，无法推定受灾家庭全面恢复。","un"),
("铁路客流的恢复程度","2018/19 至 2023/24 财年","铁路局表 18 记录，客流由 2019 财年的 9,270.5 万人次降至 2021 财年的 3,689.8 万。到 2024 财年已恢复到 2019 财年约八成，仍少 1,859.1 万人次。","历史比较以相同统计表为准，未分解班次、出行需求和票务因素。","train"),
("住房支出在两期报告中的差异","2023/24 财年","财政部该年报告第 6 页列住房实际支出为 6,543 千万塔卡。下一年报告附录中的运营 1,661 与发展 4,882 相加仍得 6,543，但该版第 6 页回列 6,929。专题统一按附录复算。","未发现足以判定差额原因的说明，保留两个出处。","fy24 fy25")
]


def render():
    doc=dict(id="BGD",title="孟加拉国",local="বাংলাদেশ",
        lead="铁路客流从低位回升，货运在同一时期减少。到 2026 财年，汇款增长与新增出国就业人数下降同时出现。各财年按结束年份标记。",
        sources=SRC,series=series(),sections=[dict(domain=d,sources=s.split(),text=t,limit=l) for d,s,t,l in SECTIONS],
        cases=[dict(name=n,date=y,text=t,limit=l,sources=s.split()) for n,y,t,l,s in CASES])
    return (json.dumps(doc,ensure_ascii=False,indent=2)+"\n").encode("utf8")


if __name__=="__main__":
    (ROOT/"profile.json").write_bytes(render())
