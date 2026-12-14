"""Re-extract historical UK statistics from local primary files. Optional openpyxl."""
from pathlib import Path
from functools import lru_cache
from xml.etree import ElementTree as ET
import zipfile, csv, json, sys, hashlib, re

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/'cache'
T = '{urn:oasis:names:tc:opendocument:xmlns:table:1.0}'
O = '{urn:oasis:names:tc:opendocument:xmlns:office:1.0}'

@lru_cache(None)
def read(name):
    path = next(f for f in CACHE.glob(name+'.*') if f.suffix in {'.csv','.ods','.xlsx','.txt'})
    if path.suffix == '.ods':
        result = {}
        with zipfile.ZipFile(path) as z:
            root = ET.fromstring(z.read('content.xml'))
        for sheet in root.iter(T+'table'):
            rows = result[sheet.get(T+'name')] = []
            for row in sheet.iter(T+'table-row'):
                data = []
                for c in row:
                    if c.tag not in (T+'table-cell', T+'covered-table-cell'):
                        continue
                    v = c.get(O+'value')
                    val = float(v) if v is not None else ''.join(c.itertext()).strip()
                    data.extend([val]*min(300, int(c.get(T+'number-columns-repeated','1'))))
                while data and data[-1] == '':
                    data.pop()
                rows.extend([data]*min(100,int(row.get(T+'number-rows-repeated','1'))))
        return result
    if path.suffix == '.xlsx':
        from openpyxl import load_workbook
        book = load_workbook(path, read_only=True, data_only=True)
        result = {s.title:[list(row) for row in s.values] for s in book}
        book.close()
        return result
    if path.suffix == '.txt':
        return {'UK':[r.split() for r in path.read_text().splitlines()]}
    with path.open(encoding='utf-8-sig', errors='replace', newline='') as f:
        return {'CSV':list(csv.reader(f))}

YEARS = range(2021,2026)
FY = '财年（上年4月至当年3月，按结束年）'
CY = '自然年'
GB = '大不列颠'
Y = '2026-'
MET = 'https://www.metoffice.gov.uk/pub/data/weather/uk/climate/datasets/'
UK = 'https://www.gov.uk/government/'
OTHERS = {
    'temp':MET+'Tmean/date/UK.txt', 'rain':MET+'Rainfall/date/UK.txt',
    'agfund':UK+'news/government-pays-out-57-million-to-farmers-affected-by-flooding',
    'agrev':UK+'publications/rural-payments-agency-annual-report-and-accounts-2024-to-2025/rural-payments-agency-annual-report-and-accounts-2024-25',
    'water':UK+'publications/water-resources-2025-2026-analysis-of-the-water-industrys-annual-water-resources-performance/water-resources-2025-to-2026-analysis-of-the-water-industrys-annual-water-resources-performance',
    'rdf':UK+'statistics/road-freight-statistics-2025/domestic-road-freight-statistics-united-kingdom-2025',
    'ea':'https://assets.publishing.service.gov.uk/media/6a4fd7392467584757371cb7/EA-ARA-2025-26-Accessible_v2-E03579986.pdf',
    'arwen':'https://www.ofgem.gov.uk/sites/default/files/2022-02/Interim%20report%20on%20the%20review%20into%20the%20networks%27%20response%20to%20Storm%20Arwen_0.pdf',
    'arwenfin':'https://www.ofgem.gov.uk/sites/default/files/2023-07/Ofgem%20ARA%202023.pdf',
}
ONS = 'Office for National Statistics'
DFT = 'Department for Transport'
DEFRA = 'Department for Environment, Food & Rural Affairs'
ORR = 'Office of Rail and Road'
ENERGY = 'Department for Energy Security and Net Zero'
AGENCY = 'Environment Agency'
CAA = 'UK Civil Aviation Authority'
GOV = 'Contains public sector information licensed under the Open Government Licence v3.0. 仅用公开统计与事实，例外内容不转载。'
EX = '仅据公开统计摘录事实并自行汇总，不附原表、图件或正文。'

def compact(x):
    val = round(float(x), 3)
    return int(val) if val.is_integer() else val

def series_from(links):
    refs = []
    series = []
    def source(key, org, title, stamp):
        files = [p for p in CACHE.glob(key+'.*') if p.is_file()]
        if len(files)!=1:
            raise ValueError((key,files))
        refs.append(dict(id=key, org=org, title=title, released=stamp,
            terms=EX if org in (CAA, 'Met Office', ORR, 'Ofgem') else GOV,
            url=links[key],sha256=hashlib.sha256(files[0].read_bytes()).hexdigest()))
    def emit(domain,key,name,unit,locator,values,note,period=CY,kind='官方统计',**kw):
        series.append(dict(domain=domain,source=key,name=name,unit=unit,locator=locator,
                           values={str(y):compact(x) for y,x in sorted(values.items())},
                           note=note,period=period,kind=kind,**kw))
    def by_year(table, col, first=2021, last=2025):
        return {int(str(r[0])[:4]):r[col] for r in table if r and str(r[0])[:4].isdigit()
                and first <= int(str(r[0])[:4]) <= last}
    def across(table, head, line):
        fields = {int(str(c)[:4]):i for i,c in enumerate(table[head-1]) if str(c)[:4].isdigit() and int(str(c)[:4]) in YEARS}
        if set(fields)!=set(YEARS):
            raise ValueError(table[head-1])
        return {y:table[line-1][i] for y,i in fields.items()}

    for key,title,unit,annual,spring,summer in [
        ('temp','mean air temperature','℃','英国年平均气温','英国春季平均气温','英国夏季平均气温'),
        ('rain','total precipitation amount','毫米','英国全年降水量','英国春季降水量','英国夏季降水量')]:
        source(key,'Met Office','HadUK-Grid · Monthly, seasonal and annual '+title+' for UK',Y+'12-01')
        R = read(key)['UK']
        for n,col,p,label in [(annual,-1,CY,'ann'),(spring,14,'当年3至5月','spr'),(summer,15,'当年6至8月','sum')]:
            values = by_year(R,col)
            if col > 0:
                partial = next(r for r in R if r and r[0]=='2026')
                if len(partial) != 16:
                    raise ValueError('Expected values through November plus four seasons')
                values[2026] = partial[col-1]
            emit(1,key,n,unit,'UK.txt · '+label,values,'1 公里格网陆地面积统计。季节取气象季，2026 年尚无全年值。',p,'格网估计')
    key = 'ukpop58'
    source(key,ONS,'UK population estimates, 1838 to 2025',Y+'10-01')
    pop = read(key)
    def mid(sheet):
        return {int(r[0][4:]):r[1] for r in pop[sheet][2:7]}
    body = pop['Table 3']
    note = '采用 2025 年中版回溯估计，按通常居住人口计算。'
    emit(2,key,'英国年中人口','人','Table 1 · Total Population',mid('Table 1'),note,'年中','官方估计')
    emit(2,key,'大不列颠年中人口','人','Table 4 · Persons',mid('Table 4'),note+'范围不含北爱尔兰。','年中','官方估计')
    for n,a,b in [('0 至 15 岁',4,19),('16 至 64 岁',20,68),('65 岁及以上',69,94),('85 岁及以上',89,94)]:
        v = {y:sum(r[2027-y] for r in body[a-1:b]) for y in YEARS}
        emit(2,key,'英国'+n+'人口','人',f'Table 3 · Persons 第{a}至{b}行',v,note+'按单岁组加总，90 岁及以上为开口组。','年中','据官方估计加总')
    for key,table,title,stamp,kind,note,specs in [
        ('rail122072',1220,'Passenger journeys','06-18','暂定值','不含欧洲之星、地铁和轻轨。2021、2022 结束财年有统计断点，2023 结束财年部分优惠票估计偏低。',[(1,'铁路客运量','百万人次')]),
        ('rail123072',1230,'Passenger kilometres','06-18','含暂定值','不含欧洲之星、地铁和轻轨。2021、2022 结束财年有断点，2023 结束财年起为暂定值。',[(1,'铁路旅客周转量','十亿人公里')]),
        ('rail131072',1310,'Freight moved by commodity','09-22','修订值','净载货吨乘运距。总计按 ORR 表注剔除铁路工程运输，分项仅选列部分货类。',[(13,'铁路货物周转量','百万净吨公里'),(3,'铁路建筑物资周转量','百万净吨公里'),(5,'铁路海运联运周转量','百万净吨公里'),(6,'铁路非海运联运周转量','百万净吨公里')]),
        ('rail131572',1315,'Freight lifted','09-22','估计与修订','指承运货物重量。2021 至 2024 结束财年列为估计，之后为修订值。',[(3,'铁路货运量','百万吨')]),
        ('rail133072',1330,'Freight trains run','06-11','官方统计','全年开行的货运列车，列次与货重衡量不同。',[(1,'铁路货运列次','列次')]),
        ('rail134072',1340,'Rail freight impact on road haulage','09-22','等效估算','铁路货运量折算成公路运输的假设值。2022 结束财年按 2021 年 7 月至 2022 年 6 月公路调查折算，序列有断点。',[(1,'铁路货运折合卡车行程','百万车次'),(2,'铁路货运折合卡车行驶里程','十亿车公里')])]:
        source(key,ORR,f'Table {table} · {title}, Great Britain',Y+stamp)
        R = list(read(key).values())[-1]
        for col,n,unit in specs:
            vals = {int(r[0][16:20]):r[col] for r in R if r and re.match(r'Apr \d{4} to Mar 202[1-6]',str(r[0]))}
            emit(3,key,GB+n,unit,f'Table {table} 年表 · {chr(65+col)} 列',vals,note,FY,kind)
    for key,table,desc,fields in [
            ('traffic48','TRA0101','Road traffic by vehicle type in Great Britain',{9:'机动车合计',3:'轿车和出租车',4:'轻型商用车',5:'重型货车',6:'摩托车',7:'巴士及长途客车'}),
            ('traffic49','TRA0102','Motor vehicle traffic by road class in Great Britain',{3:'高速公路',6:' A 级道路',7:'主要道路',8:'乡村次要道路',9:'城镇次要道路',10:'次要道路'})]:
        source(key,DFT,table+' · '+desc,Y+'05-20')
        R = read(key)[table]
        for i,n in fields.items():
            emit(4,key,GB+n+'行驶里程','十亿车英里',f'{table} · {chr(65+i)} 列',by_year(R,i),
                 '全年车辆行驶距离，保留原表英里。分项独立取整，按车型与道路等级是同一总体的两种分类。',CY,'交通量估计')
    key='rfs48'
    source(key,DFT,'RFS0101 · Goods moved, goods lifted and vehicle distance',Y+'11-04')
    source('rdf',DFT,'Domestic road freight statistics, United Kingdom: 2025',Y+'05-27')
    for col,n,u in [(1,'货物周转量','十亿吨公里'),(2,'货运量','百万吨'),(3,'车辆里程','百万车公里')]:
        note = '仅含大不列颠注册重型货车在英国境内的运输，2021 年调查从纸本过渡到线上。'
        emit(4,key,'英国境内货运调查'+n,u,f'RFS0101_Annual · {chr(65+col)} 列',by_year(read(key)['RFS0101_Annual'],col),note,CY,'调查估计')
        emit(4,key,'截至6月英国境内货运调查'+n,u,f'RFS0101_Quarterly · 末两行 {chr(65+col)} 列',
             dict(zip([2025,2026],[r[col] for r in read(key)['RFS0101_Quarterly'] if r and str(r[0]).startswith('Total over')])),
             note+'滚动十二个月值与自然年重叠。','上年7月至当年6月','调查估计')
    for key,table,title,head,unit,fields in [
        ('marine48','PORT0102','All UK major and minor port freight tonnage traffic',5,'百万吨',{18:'吞吐量',6:'国际进口量',7:'国际出口量',8:'国际吞吐量',15:'国内吞吐量',11:'沿海运输吞吐量',14:'单港运输吞吐量'}),
        ('marine49','PORT0103','All UK major and minor unitised port freight traffic',9,'千吨',{10:'吊装及常规运输集装箱货重',13:'无人随行拖车货重',15:'主要单元货物重量',18:'单元货物总重'})]:
        source(key,DFT,table+' · '+title,'2026-07 年表')
        for i,n in fields.items():
            emit(5,key,'英国港口'+n,unit,f'{table} 第{i}行',across(read(key)[table.lower()],head,i),
                 '含主要及小型港口，沿海运输在两端可能分别记录。' + ('提取 Tonnage 重量字段，不是箱数。' if key=='marine49' else '采用当版回溯修订。'))



    # Use each year's own current reporting group. Do not reconstruct it from later airport panels.
    for k,table,fields in [('48','09 · Terminal and Transit Passengers',[
            ('total_pax_tp','旅客总吞吐量','人次'),('term_pax_tp','到离港旅客量','人次'),('tran_pax_tp','过境旅客量','人次')]),
            ('64','13.2 · Freight',[('yr11','货物吞吐量（不含邮件）','吨')])]:
        keys = {y:'caa'+(str(y) if y<2025 else '')+k for y in YEARS}
        filtered = {}
        for y,code in keys.items():
            R = read(code)['CSV']
            group = 5 if k=='48' else 2
            assert set(r[group] for r in R[1:] if r) == {'London Area Airports','Other UK Airports','Non UK Reporting Airports'}
            filtered[y]=[r for r in R[1:] if r and r[group]!='Non UK Reporting Airports']
            assert all(r[1].endswith(str(y)) for r in filtered[y])
            source(code,CAA,f'Annual airport data {y} · Table {table}','CSV 生成于 '+R[1][0].split()[0]+('（月/日/年）' if k=='48' else '（日/月/年）'))
        for field,name,u in fields:
            val={}
            for y,code in keys.items():
                c=read(code)['CSV'][0].index(field)
                val[y]=sum(float(r[c]) for r in filtered[y])
            emit(6,keys[2025],'英国报送机场'+name,u,f'Table {table.split()[0]} · {field}',val,
                 '按各年当期报送名单合计，排除 Non UK Reporting Airports。国内段两端均可计入。'+('货物不含邮件。' if k=='64' else '过境与到离港在原表分列。'),
                 CY,'当期英国组加总', refs={str(y):{'source':code} for y,code in keys.items() if y<2025})
    source('energy56',ENERGY,'DUKES 1.1.3 · Comparison of net imports of fuel with total consumption',Y+'07-30')
    source('energy62',ENERGY,'DUKES 1.1.5 · Energy consumption by final user',Y+'07-30')
    source('power38',ENERGY,'DUKES 5.1 · Electricity commodity balance',Y+'07-30')
    for i,n in [(1,'一次能源内陆总消费加船用燃料'),(2,'燃料净进口量'),(3,'燃料进口依赖度')]:
        emit(7,'energy56','英国'+n,'%' if i==3 else '百万吨油当量',f'1.1.3 · {chr(65+i)} 列',by_year(read('energy56')['1.1.3'],i),
             '按能源当量计，依赖度采用原表净进口占内陆总消费与船用燃料合计的百分比。')
    for i,n in [(6,'天然气'),(7,'电力'),(9,'生物能源及废物'),(10,'石油'),(11,'全部能源')]:
        emit(7,'energy62',f'英国终端消费量（{n}）','千吨油当量',f'1.1.5 All Final Users · {chr(65+i)} 列',by_year(read('energy62')['1.1.5 All Final Users'],i),
             '最终用户能源供应口径，仅选部分品类，不能与一次能源量相加。')
    for i,n in [(6,'发电量'),(8,'电力进口量'),(9,'电力出口量'),(15,'用电总需求'),(27,'终端用电量'),(28,'工业用电量'),(42,'交通用电量'),(49,'居民用电量'),(50,'公共行政用电量'),(51,'商业用电量'),(52,'农业用电量')]:
        vals=across(read('power38')['5.1'],5,i)
        emit(7,'power38','英国'+n,'吉瓦时',f'5.1 第{i}行', {k:abs(v) if i==9 else v for k,v in vals.items()},
             '电量平衡表。'+('出口在原表为负项，此处取正数表示流出量。' if i==9 else '终端用电不含能源行业自用及损耗。'))
    source('ukmfg56',ONS,'Index of Production time series · DIOP',Y+'12-11')
    source('uksvc56',ONS,'Index of Services time series · IOS1',Y+'12-11')
    source('uknat55',ONS,'Quarterly national accounts time series · QNA',Y+'09-30')
    def ons(domain,key,pairs,u,note):
        R=read(key)['CSV']
        for cdid,name in pairs.items():
            i=R[1].index(cdid)
            values={y:next(v[i] for v in R if v[0]==str(y)) for y in YEARS}
            if u=='2024=100' and float(values[2024])!=100:
                raise ValueError(cdid)
            emit(domain,key,name,u,'CDID '+cdid+' · 年度行',values,note,CY,'官方年度统计')
    volume = '英国经季节调整的产出数量指数，2024 年为基期。行业分项有交叉，不能相加。'
    ons(8,'ukmfg56',{'K222':'工业产出指数','K22A':'制造业产出指数','K22C':'食品制造业产出指数','K22P':'纺织服装皮革产出指数','K22V':'纸张及纸制品产出指数','K22Z':'化工产品产出指数','K239':'制药业产出指数','K23C':'橡塑制品产出指数','K23G':'金属及金属制品产出指数','K23N':'计算机电子光学制品产出指数','K23P':'电气设备产出指数','K23R':'机械设备产出指数','K23U':'汽车及挂车产出指数'},'2024=100',volume)
    ons(8,'ukmfg56',{'CSYB':'英国制造业出口营业额','CSYC':'英国制造业内销营业额'},'百万英镑','按英国制造业企业营业额统计，现价，覆盖行业 10 至 33。与国际收支货物贸易口径不同。')
    ons(10,'uksvc56',{'S2KZ':'运输仓储业产出指数','S2L6':'仓储及运输辅助活动产出指数','S2L7':'邮政快递业产出指数'},'2024=100',volume)
    ons(12,'uksvc56',{'S2LB':'信息通信业产出指数','S2LE':'电信业产出指数','S2LF':'软件编程及咨询产出指数','S2LG':'信息服务产出指数','S2LV':'科研开发服务产出指数'},'2024=100',volume)
    ons(12,'uksvc56',{'JQ3E':'大不列颠电信服务营业额','JQ3I':'大不列颠编程咨询及相关服务营业额'},'百万英镑','GBServTO 现价营业额，地域不含北爱尔兰。与全英国服务产出指数范围有别。')
    ons(10,'uknat55',{'BOKG':'英国货物出口','BOKH':'英国货物进口','BOKI':'英国货物贸易差额','IKBB':'英国服务出口','IKBC':'英国服务进口','IKBD':'英国服务贸易差额','IKBH':'英国商品及服务出口','IKBI':'英国商品及服务进口','IKBJ':'英国商品及服务贸易差额'},'百万英镑','国际收支口径，全球现价、季调，货物含贵金属。差额按出口减进口。')
    for u,fields in [('百万英镑',{'YBHA':'英国现价国内生产总值','ABMI':'英国实际国内生产总值','NPQT':'英国实际固定资本形成总额','NPEL':'英国实际企业投资'}),('英镑/人',{'IHXT':'英国现价人均国内生产总值','IHXW':'英国实际人均国内生产总值'})]:
        ons(11,'uknat55',fields,u,'ONS 季度国民账户提供的年度值，季调。实际量以 2024 年为参照年，采用链式物量法。')
    source('agdata34',DEFRA,'Agriculture in the United Kingdom 2025 · Chapter 2 Structure of industry',Y+'07-09')
    source('agdata39',DEFRA,'Agriculture in the United Kingdom 2025 · Chapter 7 Crops',Y+'07-09')
    source('agdata40',DEFRA,'Agriculture in the United Kingdom 2025 · Chapter 8 Livestock',Y+'09-03')
    for i,n in [(4,'已利用农业面积'),(12,'谷物种植面积'),(19,'永久草地面积')]:
        emit(9,'agdata34','英国'+n,'千公顷',f'Table 2.1 第{i}行',across(read('agdata34')['Table_2_1'],3,i),'全国农业结构统计。谷物与永久草地为已利用农业面积中的分项。','农业年度调查')
    for j,crop in [(2,'小麦'),(3,'大麦'),(4,'燕麦'),(5,'油菜籽')]:
        for i,n,u in [(5,'面积','千公顷'),(6,'单产','吨/公顷'),(7,'收获量','千吨')]:
            emit(9,'agdata39','英国'+crop+n,u,f'Table 7.{j}a 第{i}行',across(read('agdata39')[f'Table_7_{j}'],4,i),
                 '按作物收获年份列示，2025 年为暂定值。原表面积和产量分别取整。','收获年','含暂定值')
    for i,n in [(5,'牛肉'),(6,'猪肉'),(7,'羊肉'),(8,'禽肉'),(9,'肉类合计')]:
        emit(9,'agdata40','英国本土饲养'+n+'产量','千吨',f'Table 8.1a 第{i}行',across(read('agdata40')['Table_8_1'],4,i),
             '采用英国本土饲养产量（home-fed production），与国内肉类消费量不同。')


    source('pesa51','HM Treasury','Public Expenditure Statistical Analyses 2026 · Chapter 5',Y+'07-16')
    for i,d,n in [(14,11,'债务交易支出'),(27,13,'国防职能总支出'),(32,14,'消防服务支出'),(46,11,'交通支出'),(47,4,'国家道路支出'),(48,4,'地方道路支出'),(49,4,'地方公共交通支出'),(50,3,'铁路支出'),(64,1,'环境保护支出'),(70,9,'供水支出'),(74,2,'住房与社区设施支出'),(79,11,'卫生支出'),(99,11,'教育支出'),(121,11,'社会保护支出'),(131,11,'服务支出合计'),(133,11,'总管理支出')]:
        note='全英国公共部门财年实支，现价。'
        if d==13:
            note+='按联合国政府职能分类（COFOG），与其他国际组织国防支出定义有别，见表注 4。'
        elif i in (131,133):
            note+='总管理支出包含服务支出与会计调整。'
        elif i in (47,48,49,50):
            note+='该项为交通职能支出的子集，含经常与资本支出。'
        emit(d,'pesa51','英国公共部门'+n,'百万英镑',f'Table 5.2 第{i}行',dict(zip(range(2022,2027),read('pesa51')['5_2'][i-1][2:7])),note,FY,'财政实支')
    source('aid42','Foreign, Commonwealth & Development Office','Statistics on International Development · Final UK ODA Spend 2025, Chart Tables',Y+'10-28 修订')
    for s,col,n,u in [('C1',1,'官方发展援助总额','百万英镑'),('C1',2,'官方发展援助占国民总收入比重','%'),('C11',1,'境内难民费用计入援助金额','百万英镑'),('C11',2,'境内难民费用占援助比重','%')]:
        emit(15,'aid42','英国'+n,u,f'{s} · {chr(65+col)} 列',by_year(read('aid42')[s],col),
            '当年金额和统计方法。符合条件的境内难民费用包括在官方发展援助总额中。',CY,'修订终值')
    for i,n in [(4,'双边'),(5,'多边')]:
        emit(15,'aid42','英国'+n+'官方发展援助','百万英镑',f'C3 第{i}行',dict(zip(YEARS,read('aid42')['C3'][i-1][1:6])),
            '按援助渠道归类。通过多边机构实施的指定用途双边援助仍计入双边，采用 10 月更正版。',CY,'修订终值')
    source('water',AGENCY,'Water resources 2025 to 2026: analysis of the water industry’s annual water resources performance',Y+'10-29')
    source('ea',AGENCY,'Annual report and accounts for the financial year 2025 to 2026 · HC 257',Y+'07-09')
    source('agfund',DEFRA,'Government pays out £57 million to farmers affected by flooding','2024-11-28')
    source('agrev','Rural Payments Agency','Rural Payments Agency annual report and accounts 2024-25','2025-08-05')
    source('arwen','Ofgem','Interim report on the review into the networks’ response to Storm Arwen','2022-02-17')
    source('arwenfin','Ofgem','Office of Gas and Electricity Markets Annual Report and Accounts 2022-23 · HC 1471','2023-07-13')
    emit(9,'water','英格兰供水需求','百万升/日','摘要 · national demand for water',{2025:13946,2026:14110},
        '环境署的英格兰供水企业报告范围。需求量采用实际报告值，未用规划预测。',FY)
    emit(9,'water','英格兰家庭人均日用水量','升/人/日','摘要 · household consumption',{2025:136.5,2026:136.9},
        '英格兰供水企业的家庭用水估计，不含非家庭用水。',FY,'官方估计')
    emit(14,'ea','英格兰防洪保护改善的物业数量','处','第15页 · Number of properties better protected from flooding',{2025:27543,2026:34355},
        '环境署报告期内获得更好防洪保护的物业，含住宅和其他物业。与受灾户数、修复房屋数量分开。',FY,'项目实绩')
    return dict(sources=refs,series=sorted(series,key=lambda row:row['domain']))

if __name__=='__main__':
    snapshot=ROOT/'facts.json'
    # Asset IDs used for the first extraction. Subsequent runs use the embedded source URLs.
    if snapshot.exists():
        saved=json.loads(snapshot.read_text(encoding='utf8'))
        links={s['id']:s['url'] for s in saved['sources']}
        for s in saved['sources']:
            f=next(CACHE.glob(s['id']+'.*'),None)
            if not f or hashlib.sha256(f.read_bytes()).hexdigest()!=s['sha256']:
                raise ValueError('Missing or changed primary file: '+s['id'])
    else:
        links=json.loads((CACHE/'links.json').read_text(encoding='utf8'))|OTHERS
    result=series_from(links)
    if snapshot.exists():
        if saved!=result:
            raise ValueError('Extraction differs from facts.json')
        print('GBR: primary files, hashes and extraction match')
    else:
        snapshot.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

