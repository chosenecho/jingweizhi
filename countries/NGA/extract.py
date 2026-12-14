"""Recreate the compact factual input from verified figures and national rows in the PSD archive."""
from pathlib import Path
from zipfile import ZipFile
import csv, hashlib, io, json, os

ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('COUNTRY_CACHE_DIR',ROOT/'cache'))
sources=[]
series=[]
def src(k,org,title,url,released,file=None,terms='仅摘录公开事实，原文、表格与图像不随代码转授权。'):
    digest=hashlib.sha256((CACHE/file).read_bytes()).hexdigest() if file else None
    sources.append(dict(id=k,org=org,title=title,url=url,released=released,terms=terms,sha256=digest))

def add(d,k,n,u,loc,v,note,p='自然年',kind='公开统计',start=2021,refs=None):
    if isinstance(v,list):
        v=dict(enumerate(v,start))
    values={str(y):a for y,a in v.items() if a is not None}
    record=dict(domain=d,name=n,unit=u,source=k,period=p,kind=kind,locator=loc,values=values,note=note)
    if refs:
        record['refs']={str(y):(dict(source=r,locator=loc) if isinstance(r,str) else r) for y,r in refs.items() if str(y) in values}
    series.append(record)

def population(iso):
    from xml.etree import ElementTree as ET
    import re
    src('wpp','联合国经济和社会事务部人口司（UN DESA）','World Population Prospects 2024 · Demographic Indicators, Compact',
        'https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/EXCEL_FILES/1_General/WPP2024_GEN_F01_DEMOGRAPHIC_INDICATORS_COMPACT.xlsx','2024 年修订版，2024 年起采用中方案预测','wpp.xlsx',
        '联合国人口司 WPP 2024，按版本与中方案署名，引用国家汇总估计与预测，未随附工作簿。')
    rows={}
    with ZipFile(CACHE/'wpp.xlsx') as z:
        strings=[''.join(t.itertext()) for t in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        index=str(strings.index(iso)).encode()
        marker=re.compile(rb'<c r="F\d+"[^>]*><v>'+index+rb'</v>')
        for k in (1,2):
            sheet=z.read(f'xl/worksheets/sheet{k}.xml')
            for m in marker.finditer(sheet):
                start=sheet.rfind(b'<row ',0,m.start())
                end=sheet.index(b'</row>',m.start())
                fragment=sheet[start:end]
                values=dict(re.findall(rb'<c r="([A-Z]+)\d+"[^>]*><v>([^<]*)</v>',fragment))
                if b'K' not in values:continue
                y=int(values[b'K'])
                if not 2021<=y<=2026:continue
                if (k==1)!=(y<=2023):raise ValueError((iso,k,y))
                rows[y]=values
    if set(rows)!=set(range(2021,2027)):raise ValueError(('WPP',iso,rows.keys()))
    for key,name,unit in [('M','年中总人口','千人'),('N','年中男性人口','千人'),('O','年中女性人口','千人'),
                          ('P','年中人口密度','人/平方公里'),('R','年龄中位数','岁'),('S','人口自然增长量','千人'),
                          ('U','年人口增量','千人'),('V','人口增长率','%'),('X','出生人口','千人'),('AA','总和生育率','个/妇女'),('AE','死亡人口','千人')]:
        vals={y:round(float(a[key.encode()]),3) for y,a in sorted(rows.items())}
        add(2,'wpp',name+'（联合国推计）',unit,iso+' · Estimates / Medium variant · '+key+' 列',vals,
            '联合国人口司 2024 年版本。2021 至 2023 年为估计，自 2024 年起为中方案预测。均非普查实录。','7 月 1 日' if key in ('M','N','O','P','R') else '自然年','估计与预测')

import re,sys
sys.path.insert(0,str(ROOT.parent.parent/'.deps'))
import fitz,openpyxl
population('NGA')

def book(file,title,date,i=0):
    k=file.split('.')[0]
    src(k,'尼日利亚国家统计局（NBS）',title,urls[k],date,file)
    with ZipFile(CACHE/file) as z:
        name,=[n for n in z.namelist() if n.endswith('.xlsx')]
        w=openpyxl.load_workbook(io.BytesIO(z.read(name)),data_only=True,read_only=True)
        rows=list(w.worksheets[i].values)
        w.close()
        return rows
urls={
    'gdp0':'https://microdata.nigerianstat.gov.ng/index.php/catalog/147/download/1442',
    'gdp6':'https://microdata.nigerianstat.gov.ng/index.php/catalog/147/download/1364',
    'trade0':'https://microdata.nigerianstat.gov.ng/index.php/catalog/84/download/1445',
    'rail0':'https://microdata.nigerianstat.gov.ng/index.php/catalog/150/download/1370',
    'road0':'https://microdata.nigerianstat.gov.ng/index.php/catalog/164/download/1405',
}
src('base','尼日利亚国家统计局（NBS）','Rebasing of Gross Domestic Product','https://microdata.nigerianstat.gov.ng/index.php/catalog/147/download/1256/GDP_Rebasing_2025_%20Final.pdf','2025-07 换基报告','rebasing.pdf')
g=book('gdp0.zip','Nigerian Gross Domestic Product Report Q3 2026','2026-11-30')
e=book('gdp6.zip','Nigerian Gross Domestic Product Report Q4 2025','2025 年四季度版')
with fitz.open(CACHE/'rebasing.pdf') as doc:
    data=[float(s.replace(',','')) for s in re.findall(r'\d{1,3}(?:,\d{3})*\.\d{2}\b',doc[7].get_text())]
if len(data)!=49*6:raise ValueError('rebasing annex')
for j,i,d,n in [
 (1,77,9,'种植业'),(2,78,9,'畜牧业'),(3,79,1,'林业'),(4,80,9,'渔业'),(5,82,7,'原油与天然气开采'),
 (9,87,8,'炼油业'),(10,88,8,'水泥'),(11,89,8,'食品饮料及烟草'),(12,90,8,'纺织服装和鞋类'),(13,91,8,'木材与木制品'),
 (14,92,8,'纸浆、纸和纸制品'),(15,93,8,'化学品和医药'),(16,94,8,'非金属制品'),(17,95,8,'塑料橡胶'),(18,96,8,'电气电子'),
 (19,97,8,'基本金属和钢铁'),(20,98,8,'汽车及组装'),(21,99,8,'其他制造业'),(22,100,7,'电力、燃气、蒸汽和空调供应'),
 (23,101,1,'供水、排污、废物管理和修复'),(24,102,11,'建筑业'),(25,103,11,'商业'),(26,104,11,'住宿餐饮'),
 (27,106,4,'公路运输'),(28,107,3,'铁路与管道运输合计'),(29,108,5,'水路运输'),(30,109,6,'航空运输'),(31,110,11,'运输服务'),
 (32,111,11,'邮政快递'),(33,113,12,'电信和信息服务'),(34,114,12,'出版'),(35,115,12,'影视及音乐制作'),(36,116,12,'广播'),
 (37,117,11,'文娱休闲'),(38,119,11,'金融机构'),(39,120,11,'保险'),(40,121,11,'房地产'),(41,122,12,'专业科学与技术服务'),
 (44,125,14,'教育'),(45,126,14,'卫生与社会服务'),(47,129,11,'基本价格实际国内生产总值'),
 (48,130,11,'实际产品间接税净额'),(49,131,11,'市场价格实际国内生产总值')]:
    if e[i-5][0]!=g[i-1][0]:raise ValueError(('row',i))
    old=data[(j-1)*6:j*6]
    if abs(old[4]-e[i-5][5])>.05 and j not in (48,49):raise ValueError(('bridge',j,old[4],e[i-5][5]))
    annual=[*old[2:4],e[i-5][5],g[i-1][5],g[i-1][10]]
    label=n+('实际增加值' if j<47 else '')
    early=dict(source='base',locator='第 8 页 · '+(f'行业 {j}' if j<47 else ['GDP Constant Basic Price','Net Indirect Taxes','GDP Constant Market Price'][j-47]))
    add(d,'gdp0',label,'百万奈拉',f'GDP_Curr_K_dfl_%Distrn · 行 {i} · Total',[round(v,2) for v in annual],
        '2019 年不变价。行业使用基本价格，国内生产总值单列基本价格与市场价格。跨报告修订以指定版本为准。',
        refs={2021:early,2022:early,2023:dict(source='gdp6',locator=f'第 1 表 F{i-4}')})
    if j in (1,2,4,10,11,12,22,23,27,29,30,33,44,45,47,48,49):
        add(d,'gdp0',label+'（前三季度）','百万奈拉',f'GDP_Curr_K_dfl_%Distrn · 行 {i}, Q1 至 Q3',
            [round(sum(g[i-1][o:o+3]),2) for o in [1,6,11]],'2019 年不变价。原表按季度列出，取可比的前三季之和。','1 至 9 月','季度汇总',start=2024)

r=book('rail0.zip','Rail Transport Report Q4 2025','2025 年四季度修订表')
for i,n,u in [(4,'尼日利亚铁路公司客运量','人次'),(5,'尼日利亚铁路公司货运量','吨'),(6,'铁路公司客运收入','奈拉'),(7,'铁路公司货运收入','奈拉'),(8,'铁路公司其他收入','奈拉')]:
    vals=[round(r[i-1][o],2) for o in (16,21,26,31,36)]
    add(3,'rail0',n,u,f'Sheet2 · 行 {i} · Annual',vals,'尼日利亚铁路公司（NRC）按年列报。客流按乘次，营业收入按名义金额，不外推至所有城市轨道。')
t=book('road0.zip','Road Transport Report Q1 2026','2026-05-12',0)
quarters={v:t[40][i+1:i+9] for i,v in enumerate(t[0]) if v and t[2][i]=='STATE' and t[40][i]=='TOTAL'}
for i,n in enumerate(['致命道路事故','严重道路事故','轻微道路事故','道路事故合计','道路事故受伤','道路事故死亡','道路事故伤亡合计','道路事故涉及人数']):
    for k,suffix,p in [(4,'','自然年'),(1,'（一季度）','1 至 3 月')]:
        vals={y:sum(quarters[f'Q{q} {y}'][i] for q in range(1,k+1)) for y in range(2021,2027 if k==1 else 2026)}
        add(4,'road0',n+suffix,'起' if i<4 else '人','Sheet1 · 第 41 行 TOTAL · '+str(t[2][i+1]),vals,
            '联邦道路安全机构汇总。事故起数按严重度分类，伤亡人数按人计。未纳入交通暴露量。',p,'季度汇总')
t=book('trade0.zip','Foreign Trade in Goods Statistics Q3 2026','2026 年三季度版',3)
for i,n in enumerate(['货物进口额','货物离岸出口额','货物贸易差额','货物贸易总额','原油出口额','原油以外商品出口额','非石油商品出口额','出口占贸易总额比重','原油占出口比重','非石油商品占出口比重'],3):
    note='当期奈拉。原油以外商品包括其他石油制品，非石油商品是更窄的子项。'
    add(10,'trade0',n,'百万奈拉' if i<10 else '%',f'TABLE 1 · {chr(65+i)}6:{chr(65+i)}10',[round(r[i],3) for r in t[5:10]],note)
    if i<10:
        values=[round(sum(r[i] for r in t[j:j+3]),3) for j in range(15,36,4)]
        if abs(values[-1]-t[10][i])>.01:raise ValueError(('trade',i,values[-1],t[10][i]))
        add(10,'trade0',n+'（前三季度）','百万奈拉','TABLE 1 · 16 至 38 行 · '+chr(65+i)+' 列',values,note+'按前三季度求和。','1 至 9 月','季度汇总')


src('npa24','尼日利亚港务局（NPA）','Synopsis of NPA activities','https://nigerianports.gov.ng/2025/06/18/10830/','2025-06-18')
src('npa26','尼日利亚港务局（NPA）','NPA sustains growth trajectory in Q1','https://nigerianports.gov.ng/2026/05/11/npa-sustains-growth-trajectory-in-q1-%E2%80%A8records-46-75m-grt-as-cargo-throughput-hits-32-38m-tons/','2026-05-11')
add(5,'npa24','港务局年度货物吞吐量','吨','Cargo traffic',{2023:71213197,2024:103336863},'使用 2025 年 6 月通报中的精确值，后续新闻摘要舍入或修订可能不同。')
add(5,'npa24','港务局年度集装箱吞吐量','标准箱','Container throughput',{2023:1591194,2024:1744972},'标准箱折算箱量，不能替代货物重量。')
add(5,'npa26','不含原油码头货物吞吐量（一季度）','百万吨','Total cargo throughput',{2025:29.02,2026:32.38},'剔除原油码头，按同期公布值比较。','1 至 3 月')
add(5,'npa26','出港重箱量（一季度）','标准箱','Outward laden container traffic',{2025:61332,2026:102803},'限出港有货集装箱，空箱和进港箱不计入。','1 至 3 月')
src('ncc','尼日利亚通信委员会（NCC）','2025 Year-End Performance Report','https://www.ncc.gov.ng/sites/default/files/2026-12/2025-Year-End-Performance-Report_2.pdf','2025 年年终版，2026-12 在线文件','broad.pdf')
for n,u,v in [('活跃通信订阅数','个',[164926599,179642333]),('互联网订阅数','个',[139282108,148166926]),
              ('宽带普及率','%',[44.43,51.97]),('移动通信中第五代订阅份额','%',[2.46,3.77]),
              ('全年数据用量','太字节',[9763595.18,13249628.17])]:
    add(12,'ncc',n,u,'第 4 页 Executive Summary',v,'NCC 按订阅而非独立用户统计。宽带普及率沿用监管机构原分母。','自然年' if '全年' in n else '12 月',start=2024)
src('nerc','尼日利亚电力监管委员会（NERC）','Fourth Quarter 2025 Quarterly Report','https://nerc.gov.ng/wp-content/uploads/2026/04/2025_Q4-Report.pdf','2025 年四季度版','electric.pdf')
src('nerc26','尼日利亚电力监管委员会（NERC）','NERC Q2 2026 Report Highlights','https://nerc.gov.ng/resources/nerc-q2-2026-report-highlights/','2026-10-21')
for n,v in [('活跃注册电力客户',12163412),('已安装电表的活跃注册客户',6966584),('电力客户装表率',57.27)]:
    add(7,'nerc',n,'%' if '率' in n else '个','PDF 第 63 页全国合计',{2025:v},'配电公司口径，客户账户不能等同住户。','12 月末')
for n,u,v in [('新增装表客户（二季度）','个',350270),('新增装表后的客户装表率','%',62),('配电公司电费账单金额','十亿奈拉',744.67),('配电公司实收电费','十亿奈拉',603.64)]:
    add(7,'nerc26',n,u,'Customer Metering / Billing & Collection',{2026:v},'配电公司全国合计。装表率为季末存量比例，金额按季度。','6 月末' if '率' in n else '4 至 6 月')
src('flood','尼日利亚国家应急管理署（NEMA）','Floods · Situation Report No. 4','https://nema.gov.ng/wp-content/uploads/2024/10/SitRep-No-4-221024.pdf','2024-10-22')
for n,u,v in [('洪灾波及州级单位','个',34),('受洪灾影响人口','人',1346413),('洪灾流离失所人口','人',729310),('洪灾受影响房屋','栋',119690)]:
    add(1,'flood',n,u,'第 2 页 · Key metrics at a glance',{2024:v},'据国家应急管理署情况通报，累计受影响人口包括被迫迁离者。','10 月 22 日通报','灾情快照')
src('care','世界银行（项目 P174114）','Nigeria · COVID-19 Action Recovery and Economic Stimulus · Implementation Status and Results Report','https://documents1.worldbank.org/curated/en/099081525144018921/pdf/P174114-cbe3302e-efd4-435c-af6e-3ec579358f7c.pdf','2025-08 进展报告')
for n,v in [('社会保障和基本服务项目受益人数',[5962591,13102727]),('其中女性基本服务受益人数',[2870456,6215561]),('获粮食生产支持的农民',[3329539,3788132]),('其中获支持的女性农民',[1301129,1500129])]:
    add(14,'care',n,'人','第 13 页 · Actual (Previous) / Actual (Current)',v,'项目累计人数。与其他项目可能重叠，各项不能相加。','2024 年'+('9 月 30 日' if '农民' in n else '3 月 29 日')+'和 2025 年 5 月 30 日','项目实绩',start=2024)
src('recover','世界银行（项目 P157891）','Multi-Sectoral Crisis Recovery Project for North Eastern Nigeria · Status and Results','https://documents1.worldbank.org/curated/en/099062625105058011/pdf/P157891-35214a76-a708-48df-a221-3f2380435b99.pdf','2025-06 进展报告')
for n,v in [('东北部复原项目承诺额',[365,374.3]),('东北部复原项目已使用资金',[329.9,357.9]),('东北部复原项目拨付额',[350,378.2])]:
    add(15,'recover',n,'百万美元','第 2 页 · 4.1 节',v,'项目全期累计额，拨付额受特别提款权汇率影响。承诺、拨付、使用不能加总。','2024 年 9 月和 2025 年 4 月','项目实绩',start=2024)
src('bud25','尼日利亚总统府','Remarks at the signing of the 2025 Budget','https://statehouse.gov.ng/remarks-by-president-tinubu-at-the-signing-of-the-2025-budget/','2025-02-28')
src('bud26','尼日利亚总统府','2026 Budget Speech','https://statehouse.gov.ng/2026-budget-speech/','2025-12-19')
for d,n,v in [(11,'联邦原签署预算总额',54.99),(13,'国家安全原签署预算',6.11),(11,'基础设施原签署预算',5.99)]:
    add(d,'bud25',n,'万亿奈拉','预算签署讲话 · 2025 Budget of Restoration',{2025:v},'按签署时公布的原始年度预算，后续修订和决算另计。','联邦预算年度','签署预算')
for d,n,v in [(11,'联邦支出预算提案',58.18),(13,'防务及安全预算提案',5.41),(11,'教育预算提案',3.52),(11,'卫生预算提案',2.48)]:
    add(d,'bud26',n,'万亿奈拉','Budget parameters / sectoral allocations',{2026:v},'政府提交立法机构的提案。未作为已批准预算或实际支出。','联邦预算年度','政府提案')

src('act','尼日利亚总统府','Assent to 2026 Appropriation Bill','https://statehouse.gov.ng/president-tinubu-assents-to-2026-appropriation-bill-and-2025-budget-extension/','2026-04-17')
src('ext','尼日利亚总统府','Appropriation (Amendment) (No. 4) Bill, 2025','https://statehouse.gov.ng/president-tinubu-signs-appropriation-amendment-no-4-bill-2025-extends-implementation-to-december-31-2026/','2026-09-30')
for n,v in [('联邦签署预算总额',68.32),('签署预算债务服务额',15.8),('签署预算发展基金资本支出',32.2)]:
    add(11,'act',n,'万亿奈拉','正文第 1 至 3 段',{2026:v},'签署的本年联邦预算，沿用通报精度。','联邦预算年度','签署预算')

def grains(country,crops):
    src('psd','美国农业部海外农业局（USDA FAS）','Production, Supply and Distribution · Grains and Pulses',
        'https://apps.fas.usda.gov/psdonline/downloads/psd_grains_pulses_csv.zip','2026-12 数据库快照，各项修订期不同','psd.zip',
        '美国联邦农业统计，摘取本国供需估计值，注明 USDA FAS 和版本，不转载外部附表。')
    with ZipFile(CACHE/'psd.zip') as z:
        records=csv.DictReader(io.TextIOWrapper(z.open('psd_grains_pulses.csv'),encoding='utf-8-sig'))
        fields={}
        for r in records:
            if r['Country_Name']!=country or r['Commodity_Description'] not in crops:continue
            y=int(r['Market_Year'])
            if not 2020<=y<=2025:continue
            a=fields.setdefault((r['Commodity_Description'],y+1),{})
            a[r['Attribute_Description']]=float(r['Value'])
    for crop,name in crops.items():
        rows={y:fields[(crop,y)] for y in range(2021,2027) if (crop,y) in fields}
        for y,r in rows.items():
            supply=r['Beginning Stocks']+r['Production']+r['Imports']
            use=r['Domestic Consumption']+r['Exports']+r['Ending Stocks']
            if abs(supply-use)>1 or abs(supply-r['Total Supply'])>1:raise ValueError((crop,y,supply,use))
        for key,label,unit in [('Area Harvested','收获面积','千公顷'),('Production','产量','千吨'),('Imports','进口量','千吨'),
                               ('Exports','出口量','千吨'),('Domestic Consumption','国内消费量','千吨'),('Feed Dom. Consumption','饲用及残差','千吨'),
                               ('FSI Consumption','食用、种用及工业消费量','千吨')]:
            vals={y:int(r[key]) for y,r in rows.items() if key in r}
            if not vals or not any(vals.values()) or (key=='FSI Consumption' and all(vals[y]==rows[y]['Domestic Consumption'] for y in vals)):continue
            add(10 if key in ('Exports','Imports') else 9,'psd',name+label,unit,
                'psd_grains_pulses.csv · '+country+' / '+crop+' / '+key,vals,
                'USDA 估计，按市场年度标签后一年展示，如 2024/25 记作 2025。不同作物起始月不同，最新年度可修订。'+('稻米数量折精米，面积按水稻计。' if crop=='Rice, Milled' else ''),
                '作物市场年度（标签后一年）','供需估计')

def finish():
    data=json.dumps(dict(sources=sources,series=series),ensure_ascii=False,indent=2)+'\n'
    path=ROOT/'facts.json'
    if path.is_file() and path.read_bytes()!=data.encode():
        raise ValueError('Facts differ. Review input vintage before replacing the prior snapshot.')
    path.write_bytes(data.encode())
    print(len(sources),len(series),sum(len(s['values']) for s in series))

grains('Nigeria',{'Wheat':'小麦','Corn':'玉米','Rice, Milled':'稻米','Sorghum':'高粱','Millet':'粟类'})
finish()
