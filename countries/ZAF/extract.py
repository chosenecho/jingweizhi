"""Compile the South African statistical release from public national records."""
from pathlib import Path
from zipfile import ZipFile
import os, json, hashlib, re
from decimal import Decimal
from openpyxl import load_workbook
import fitz

ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('COUNTRY_CACHE_DIR',ROOT/'cache'))
SSA='Statistics South Africa'
SITE='https://www.statssa.gov.za/'
YEAR='自然年'
FY='截至该年3月的财年'
YEARS=range(2021,2026)
ALL=range(2021,2027)

def extract():
    sources=[]
    series=[]
    def src(key,title,url,stamp,file=None,org=SSA):
        digest=hashlib.sha256((CACHE/file).read_bytes()).hexdigest() if file else None
        sources.append(dict(id=key,org=org,title=title,url=url,released=stamp,sha256=digest,
             terms='据公开资料整理全国统计和少量历史事实，计算结果由本专题负责。保留原机构署名，不随代码分发或转授原表、网页和图件。'))
    def add(d,key,n,u,loc,v,note,p=YEAR,kind='官方统计'):
        if not isinstance(v,dict):
            if len(v) not in (5,6): raise ValueError(n)
            v=dict(zip(ALL,v))
        def number(x):
            y=round(Decimal(str(x)),3)
            return int(y) if y==int(y) else float(y)
        series.append(dict(domain=d,source=key,name=n,unit=u,locator=loc,note=note,period=p,kind=kind,
                           values={str(y):number(x) for y,x in v.items()}))
    def book(k):return load_workbook(CACHE/(k+'.xlsx'),read_only=True,data_only=True)
    def page(k,p):
        with fitz.open(CACHE/(k+'.pdf')) as pdf: return ' '.join(pdf[p-1].get_text().split())
    def monthly(key,title,path,date):
        src(key,title,SITE+'timeseriesdata/Ascii/'+path+'.zip',date,{'land':'rail','power':'elec','ind':'man'}.get(key,key)+'.zip')
        with ZipFile(CACHE/({'land':'rail','power':'elec','ind':'man'}.get(key,key)+'.zip')) as z:
            file,=[s for s in z.namelist() if s.lower().endswith('.txt')]
            raw=z.read(file).decode('cp1252').replace('\r','')
        out={}
        for block in raw.split('H01: ')[1:]:
            header,sep,tail=block.partition('H25: ')
            h=dict(re.findall(r'H(\d+): (.*)',header))
            y,m=map(int,h['24'].split(':')[-1].split())
            data=tail.splitlines()[1:]
            out[h['03']]=dict(start=y*12+m-1,values=data)
        return out
    def total(data,k,y,end,avg):
        series=data[k]
        idx=y*12-series['start']
        if idx<0 or idx+end>len(series['values']):raise ValueError((k,y,end))
        return sum(Decimal(x.strip()) for x in series['values'][idx:idx+end]) / (end if avg else 1)
    def make(data,d,key,n,u,k,note,end=0,avg=False):
        kind='月平均' if avg else '月度加总'
        add(d,key,n,u,'H03 '+k,{y:total(data,k,y,12,avg) for y in YEARS},note,YEAR,kind)
        if end:
            add(d,key,('前九个月' if end==9 else '前十个月')+n,u,'H03 '+k,
                 {y:total(data,k,y,end,avg) for y in [2025,2026]},note,f'1至{end}月',kind)
    t=monthly('land','P7162 · Land transport survey','P7162%20Land%20transport%20survey(202609)','2026-11-26')
    src('scope','P7162 · Land transport · September 2026',SITE+'publications/P7162/P7162September2026.pdf','2026-11-26','P7162September2026.pdf')
    for d,n,keys in [(3,'铁路',['railpayl','railincf','railnops','inc_rail']),
                     (4,'公路',['roadpayl','roadincf','roadnops','inc_road']),
                     (10,'陆运合计',['payl_totl','incf_totl','nops_totl','incp_totl'])]:
        for k,label,u in zip(keys,['货运量','货运收入','旅客出行量','客运收入'],['千吨','百万兰特','千人次','百万兰特']):
            make(t,d,'land',n+label,u,k,'P7162 企业调查，收入不含增值税。客运不含小巴出租车、都市公交及无司机租车，货运不含企业自运或无司机租赁。未季调，最新月初值。',9)
    for k,n in [('agri','农林初级产品'),('ming','矿业初级产品等'),('food','加工食品等'),('cont','集装箱'),('parc','包裹')]:
        make(t,10,'land','陆运'+n+'货运收入','百万兰特','inc_'+k,'按货类报告的名义收入，货类范围沿用 P7162。未扣除运价变化。')
    power=monthly('power','P4141 · Electricity generated and available for distribution','P4141%20Electricity%20generated%20and%20available%20for%20distribution(202610)','2026-12-03')
    src('scopep','P4141 · Electricity generated and available for distribution, October 2026',SITE+'publications/P4141/P4141October2026.pdf','2026-12-03','P4141October2026.pdf')
    for code,name in [(11,'发电量'),(12,'电厂及辅助系统用电量'),(13,'进口电量'),(14,'出口电量'),(10,'国内可供配电量')]:
        make(power,7,'power',name,'吉瓦时','ELEKTR'+str(code),'P4141 所有受调查发电企业的未季调数。可供配电量为发电加进口，减厂用电和出口。',10)
    ind=monthly('ind','P3041.2 · Manufacturing production and sales','P3041.2%20Manufacturing:%20Production%20and%20sales(202610)','2026-12-10')
    for code,name in [(300,'制造业总体'),(302,'乳制品'),(303,'谷物磨制品'),(305,'饮料'),(311,'纺织品'),(314,'服装'),
                      (323,'纸及纸制品'),(334,'基础化学品'),(337,'橡胶制品'),(338,'塑料制品'),(351,'基础钢铁'),
                      (352,'有色金属'),(356,'通用机械'),(358,'家用电器'),(381,'机动车'),(391,'家具')]:
        make(ind,8,'ind',name+'产量指数','2019年=100','MPI'+str(code)+'00','制造业实物产量月度指数，按未季调月值取算术平均。',10 if code in (300,303,351,381) else 0,True)
    prices=monthly('cpi','P0141 · CPI (COICOP) from January 2008','P0141%20-%20CPI(COICOP)%20from%20Jan%202008%20(202610)','2026-11-18')
    for d,code,name in [(11,'00000','全国居民消费'),(9,'01100','食品'),(7,'04500','电力燃气及其他燃料'),(10,'07000','交通'),
                         (12,'08000','信息通信'),(11,'06000','医疗'),(11,'10000','教育')]:
        make(prices,d,'cpi',name+'价格指数','2024年12月=100','CPT'+code,'按 Total country 月度指数取算术平均。南非常用的城镇居民通胀指标覆盖面有别。',10 if d==9 or code=='00000' else 0,True)
    src('pop','P0302 · Country projection by population group, sex and age, 2002–2026',
        SITE+'publications/P0302/Country%20projection%20by%20population%20group,%20sex%20and%20age%20(2002-2026).xlsx','2026-07-30','pop.xlsx')
    p=list(book('pop').active.values)
    if p[4][-6:]!=tuple(ALL) or p[21][-26]!='80+':raise ValueError('age headers')
    for name,first,last in [('0至14岁人口',6,8),('15至64岁人口',9,18),('65岁及以上人口',19,22),('年中总人口',23,23)]:
        add(2,'pop',name,'人',f'Sheet1 · 全国年龄合计区第{first}至{last}行',
            [sum(row[j] for row in p[first-1:last]) for j in range(-6,0)],'按末列全国五岁组汇总，沿用 2026 版估计，总量以原表为准。','年中','人口估计')
    src('ghs','P0318 · General Household Survey 2025 · time series of selected variables, 2002–2025',
        SITE+'publications/P0318/GHS%202025%20Time%20Series%20Of%20Selected%20Variables,%202002%20-%202025.xlsx','2026-05-26','ghs.xlsx')
    src('ghsr','P0318 · General Household Survey 2025',SITE+'publications/P0318/P03182025.pdf','2026-05-26','ghs.pdf')
    ghs=book('ghs')
    for tab,d,items in [(21,14,{8:'领取社会补助的人口比例'}),(22,14,{9:'有成员领取社会补助的家庭比例'}),
        (25,9,{20:'住宅内自来水为主要饮水来源的家庭比例'}),(26,9,{8:'可用市政供水的家庭比例'}),
        (27,14,{9:'市政供水家庭报告过去一年停水的比例'}),(31,7,{9:'有电可用的家庭比例'}),
        (37,1,{17:'报告垃圾和清运问题的家庭比例',20:'报告水污染问题的家庭比例',23:'报告空气污染问题的家庭比例',26:'报告土地退化和水土流失的家庭比例'}),
        (38,12,{10:'无可用电话的家庭比例',11:'仅有固定电话的家庭比例',12:'仅有手机的家庭比例',13:'兼有手机和固定电话的家庭比例'}),
        (39,12,{9:'有成员可从任何地点上网的家庭比例'}),(40,12,{8:'家中可用固定互联网的家庭比例'}),
        (45,14,{9:'报告饥饿经历的家庭比例'}),(47,9,{9:'食物获取不足的家庭比例'})]:
        sheet=ghs.worksheets[tab]
        rows=list(sheet.iter_rows(max_row=max(items),values_only=True))
        for idx,n in items.items():
            vals={y:v for y,v in zip(rows[3],rows[idx-1]) if y in YEARS and type(v) in (int,float)}
            add(d,'ghs',n,'%',sheet.title+f' · 第{idx}行',vals,'GHS 全国估计。环境问题按受访户回答，可多选，2021 年该组未调查。' if d==1 else
                'GHS 的全国估计，按题目对应的人口或住户作分母。','年度调查','住户调查')
    src('gdp','P0441 · GDP time series Q3 2026',SITE+'publications/P0441/GDP%20P0441%20-%20GDP%20Time%20series%20Q3%202026.xlsx','2026-12-01','gdp.xlsx')
    b=book('gdp')
    annual={r[2]:r[-5:] for r in b['Annual'].values if r[2]}
    q={r[2]:r[-8:] for r in b['Quarterly'].values if r[2]}
    for d,code,name in [(11,'1000','GDP'),(9,'1001','农林渔业增加值'),(11,'1002','采矿业增加值'),(8,'1003','制造业增加值'),
                        (7,'1004','电力燃气供水业增加值'),(11,'1005','建筑业增加值'),(10,'1007','运输仓储通信业增加值'),
                        (11,'2011','家庭最终消费'),(11,'2012','政府最终消费'),(11,'2021','固定资本形成总额'),
                        (10,'2040','商品服务出口'),(10,'2050','商品服务进口')]:
        for suffix,prefix,unit in [('N','现价','百万兰特'),('R','实际','百万兰特（2022年价）')]:
            k='A'+suffix+code
            add(d,'gdp',prefix+name,unit,'Annual · '+k,annual[k],'国民账户年度序列。GDP 采用市场价，各行业增加值采用基本价。')
            if code in ('1000','1001','1003','2040','2050'):
                k='Q'+suffix+'U'+code
                vals=q[k]
                add(d,'gdp','前三季度'+prefix+name,unit,'Quarterly · '+k,{2025:sum(vals[-7:-4]),2026:sum(vals[-3:])},
                    '按未季调季度额加总，不作年化。','1至9月','季度加总')

    p9119={}
    for y,stamp in zip(range(2022,2026),['2023-11-30','2024-11-28','2025-11-27','2026-11-26']):
        k='fis'+str(y)
        src(k,'P9119.4 · Financial statistics of consolidated general government · '+str(y-1)+'/'+str(y),
            SITE+'publications/P91194/P91194'+str(y)+'.pdf',stamp,k+'.pdf')
        with fitz.open(CACHE/(k+'.pdf')) as pdf:
            p9119[y]=[s.strip() for s in pdf[11].get_text().splitlines() if s.strip()]
    def cash(year,code):
        lines=p9119[min(year+1,2025)]
        i=lines.index(code)+1
        while not re.fullmatch(r'[0-9 ]+',lines[i]):i+=1
        return int(lines[i+(year==2025)].replace(' ',''))
    for d,code,n in [(11,'70','现金支出合计'),(11,'7017','公共债务交易支出'),(15,'7012','对外经济援助支出'),
            (13,'702','国防职能支出'),(14,'7032','消防支出'),(9,'7042','农林渔猎支出'),(7,'7043','燃料能源支出'),
            (10,'7045','交通支出'),(12,'7046','通信支出'),(1,'705','环境保护支出'),(2,'706','住房与社区支出'),
            (11,'707','医疗支出'),(11,'709','教育支出'),(14,'710','社会保护支出')]:
        add(d,'fis2025','一般政府'+n,'百万兰特','表C · GFS '+code,[cash(y,code) for y in YEARS],
            '合并一般政府经营活动与购入非金融资产的现金支付。2021 至 2024 年取后一年度报告回列数，按财年末年标记。',FY,'财政统计')
        series[-1]['refs']={str(y):dict(source='fis'+str(y+1)) for y in [2021,2022,2023]}
    src('air','Integrated annual report 2025/6 · Key statistics',
        'https://iar2026.airports.co.za/wp-content/uploads/2026/09/ACSA-IAR-2026C-Financial-Reporting-115.pdf',
        '2026-09','pass115.pdf','Airports Company South Africa')
    with fitz.open(CACHE/'pass115.pdf') as f:
        lines=[s.strip() for s in f[0].get_text().splitlines() if s.strip()]
    for i,(name,u) in enumerate([('飞机降落架次','架次'),('离港旅客量','人次')]):
        for k,label in [('TOTAL','合计'),('International','国际'),('Domestic','国内'),('Regional','区域'),('Unscheduled','非定期')]:
            index=[j for j,s in enumerate(lines) if s==k][i]
            vals=[int(x.replace(' ','')) for x in lines[index+1:index+7]][::-1]
            add(6,'air','ACSA'+label+name,u,'第155页 · '+['Aircraft landings','Departing passengers'][i]+' · '+k,
                vals,'仅机场公司南非业务网络。区域类别按原表另列，旅客统计只计离港。',FY,'企业年报')
    for key,year,file,num in [('pt22',2022,'trans22',703),('pt24',2024,'trans25',3868),('pt26',2026,'trans26',27947)]:
        src(key,'Transnet Integrated Report '+str(year),'https://www.transnet.net/getFile.ashx?id='+str(num),
             str(year)+' 年截至 3 月的财年',file+'.pdf','Transnet SOC Ltd')
    add(5,'pt26','Transnet集装箱处理量','千标准箱','PDF第26至27页 · Container volumes',[3916,4131,4034,4152,4092,4048],
        '仅为 Transnet 报告的业务量。2025/26 财年最后三个月未纳入 DGT，跨年同比受统计范围变动影响。',FY,'企业年报')
    series[-1]['refs']={str(y):dict(source='pt22' if y<=2022 else 'pt24',locator='PDF第80页 · port containers handled' if y<=2022 else '印刷第125页 · Container volume performance') for y in range(2021,2025)}
    add(3,'pt26','Transnet铁路货量','百万吨','PDF第26页 · Highlights',{2025:160.1,2026:167.9},
        '截至 3 月财年，范围为 Transnet 企业。与自然年陆运调查存在覆盖重合。',FY,'企业年报')
    src('crops','Trends in the Agricultural Sector 2025',
        'https://nda.gov.za/images/Branches/Economica%20Development%20Trade%20and%20Marketing/Statistc%20and%20%20Economic%20Analysis/statistical-information/trends-in-the-agricultural-sector-2025.pdf',
        '2025 年度版','' ,'Department of Agriculture')
    for crop,pg,a,w,r in [
        ('商业玉米',13,[2755400,2623000,2586100,2636250,2596700],[16315000,15470000,16430000,12850000,16178500],[5.92,5.90,6.35,4.87,6.23]),
        ('小麦',22,[523500,566800,537950,505300,517300],[2285000,2110000,2050000,1930000,2034380],[4.36,3.72,3.81,3.82,3.93]),
        ('大豆',32,[827100,925300,1148300,1150500,1151000],[1897000,2230000,2770000,1848000,2753125],[2.29,2.41,2.41,1.61,2.39])]:
        for n,u,v in [('播种面积','公顷',a),('产量','吨',w),('单产','吨/公顷',r)]:
            add(9,'crops',crop+n,u,f'PDF第{pg}页 · Plantings, production and yields',v,
                '面积按播种口径，单产取报告舍入值，年度报告含估计。玉米仅含商业种植。','作季末年' if pg==13 else '报告所列生产年','农业部年度估计')
    for k,y,file,link in [('arf24',2024,'aid24','2024/10/Final-Submitted-Annual-Report-for-the-2023-2024-Financial-Year-ARF.pdf'),
                          ('arf26',2026,'aid26','2026/11/ARF-Annual-Report-2025-2026.pdf')]:
        src(k,f'Annual Report for the {y-1}/{y} Financial Year','https://dirco.gov.za/wp-content/uploads/'+link,
            str(y)+' 年度版',file+'.pdf','African Renaissance and International Cooperation Fund')
    for n,loc,v in [('拨款收入','Appropriated funds',[49699,49890,52131,54466]),('投资收入','Investment income',[46561,64853,71645,69404]),
                    ('本国与对外援助支出','Local and foreign aid assistance',[34274,139200,47661,412000])]:
        add(15,'arf26','非洲复兴与国际合作基金'+n,'千兰特','第85页 · '+loc,dict(zip(range(2023,2027),v)),
            '基金财务业绩表，以权责发生制列报。支出取正值，2024/25 财年按后续报告重述。',FY,'基金年报')
        series[-1]['refs']={str(y):dict(source='arf24',locator='第66页 · '+loc) for y in [2023,2024]}
    src('flood','1 238 temporary residential units completed in KZN',
        'https://www.kzndhs.gov.za/images/2022MR/12%20September%202022%20-%20Progress%20on%20rehabilitation%20of%20families%20affected%20by%20the%20April%202022%20floods.pdf',
        '2022-09-12','kzn2.pdf','KwaZulu-Natal Department of Human Settlements')
    src('homes','National Assembly · reply to written question 5143 (NW5751E)',
        'https://www.dhs.gov.za/sites/default/files/Parliament/RNW5143-2025-11-19.pdf',
        '2025-11 答复文件','kzn.pdf','Department of Human Settlements')
    return dict(sources=sources,series=sorted(series,key=lambda s:s['domain']))

if __name__=='__main__':
    result=extract()
    dest=ROOT/'facts.json'
    if dest.exists():
        if result!=json.loads(dest.read_text(encoding='utf8')):
            raise ValueError('Source check failed')
        print('ZAF original input check OK')
    else:
        dest.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

