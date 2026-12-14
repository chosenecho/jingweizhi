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

FY='7 月至翌年 6 月，按财年末标记'
src('mof','埃及财政部，国际收支数据来自埃及中央银行','The Financial Monthly Bulletin · November 2026','https://media.mof.gov.eg/mof-prd/The_Financial_Monthly_Report_November_2026_2cc86896a0.pdf','2026-11')
for d,n,l,v in [
    (11,'经常账户差额','Current Account',[-18436,-16551,-4711,-20807,-15425,-22455]),
    (10,'货物贸易差额','Trade Balance',[-42060,-43396,-31160,-39574,-51009,-64818]),
    (10,'货物出口收入','Export Proceeds',[28677,43906,39624,32561,40205,43915]),
    (7,'石油类出口收入','Export Proceeds / Petroleum',[8597,17977,13817,5723,5594,6605]),
    (10,'非石油出口收入','Non Oil Exports',[20079,25929,25808,26839,34611,37310]),
    (10,'货物进口付款','Import Payments',[70736,87302,70784,72135,91214,108733]),
    (7,'石油类进口付款','Import Payments / Petroleum',[8604,13545,13407,13372,19489,24870]),
    (10,'非石油进口付款','Non Oil Imports',[62132,73758,57377,58763,71726,83863]),
    (10,'服务贸易差额','Services (net)',[5119,11159,21927,14355,15126,16711]),
    (10,'服务出口收入','Services / Receipts',[15995,26926,34562,30247,32087,35385]),
    (10,'运输服务收入','Receipts / Transportation',[7528,9734,14000,10717,9376,10053]),
    (5,'苏伊士运河服务收入','Receipts / Suez Canal',[5911,6997,8760,6632,3616,4396]),
    (14,'境外来访者旅行服务收入','Receipts / Travel',[4862,10748,13629,14376,16725,18444]),
    (10,'服务进口付款','Services / Payments',[10876,15767,12636,15892,16961,18674]),
    (10,'运输服务支出','Payments / Transportation',[1812,3024,2750,3262,3555,3833]),
    (10,'境外旅行服务支出','Payments / Travel',[2708,4480,4990,5112,3885,4424]),
    (11,'投资收益净额','Investment Income (Net)',[-12399,-15763,-17318,-17537,-15846,-21196]),
    (11,'对外利息支付','Interest Paid',[2519,2778,6150,7906,7316,8093]),
    (15,'经常转移净额','Transfers (Net)',[30903,31449,21841,21949,36304,46848]),
    (15,'官方经常转移净额','Official (net)',[-277,-271,-56,37,112,-26]),
    (15,'私人经常转移净额','Private (net)',[31180,31720,21897,21912,36192,46875]),
    (15,'海外埃及雇员汇款','Remittances of Egyptians working abroad',[31425,31924,22076,21938,36460,47267])]:
    add(d,'mof',n,'百万美元','表 38 Annual Profile · '+l,v,'央行国际收支，货贸含自由区，依据银行收付款，与海关记录时点不同。支付按正额列示，差额保留正负号。',FY,'国际收支，含初值和修订')
for d,n,l,v in [
    (11,'财政利息支出','Interest',[584826,774203,1364089,1919098]),
    (11,'财政对外利息支出','Interest / Foreign',[56449,108046,187495,231435]),
    (11,'补贴、赠款及社会福利合计','Subsidies, Grants and Social Benefits',[343405,454101,573008,645499]),
    (11,'财政补贴','Subsidies',[182773,275847,356843,409091]),
    (9,'商品供应总局补贴','GASC',[96805,121810,133278,165401]),
    (7,'石油总公司补贴','EGPC',[59829,125632,165133,155573]),
    (11,'财政赠款','Grants',[9036,12852,25784,22921]),
    (15,'对外国政府赠款','To foreign governments',[245,280,357,653]),
    (15,'对国际组织赠款','To international organizations',[7.4,0.2,0.3,1.2]),
    (14,'财政社会福利支出','Social Benefits',[150515,164335,189274,212343]),
    (14,'其中社会救助福利','Social assistance benefits',[120295,127334,135258,143170])]:
    add(d,'mof',n,'百万埃镑','表 14 续表 Actuals · '+l,v,'按预算部门实际支出列示，当年价格。未混入预算数和仅覆盖第一季度的比较栏。',FY,'年度实绩',2022)
for n,l,v in [
    ('现价国内生产总值','GDP',[7842.5,10155.4,13902.6,18136.2]),
    ('现价国内需求','Domestic Demand',[8376.5,10382.7,14854.7,20257.1]),
    ('现价最终消费','Final Consumption',[7041.8,8708,13047.8,17919.2]),
    ('现价私人消费','Private Consumption',[6471.8,8018.7,12176.1,16931.6]),
    ('现价公共消费','Public Consumption',[570,689.3,871.7,987.6]),
    ('现价投资','Investment',[1334.7,1674.7,1806.9,2337.9]),
    ('现价净出口','Net Exports',[-534,-227.3,-952.1,-2120.9])]:
    add(11,'mof',n,'十亿埃镑','表 I · '+l,v,'支出法，现价市场价格口径，含间接税净额。',FY,'修订值',2022)
for n,l,v in [('实际国内生产总值增速','Real GDP',[3.3,6.7,3.8,2.4,4.4]),('实际最终消费增速','Final Consumption',[5.9,1.7,3,7.4,8.4]),('实际私人消费增速','Private Consumption',[6.2,3.8,3.6,8,9.2])]:
    add(11,'mof',n,'%','图 6 · '+l,v,'不变价同比，图中保留一位小数。',FY)


src('sum','埃及财政部','The Financial Monthly Bulletin · Executive Summary','https://media.mof.gov.eg/mof-prd/Executive_summary_0363434ccc.pdf','2026-11')
for item in series:
    if item['name'] in ('实际国内生产总值增速','现价国内生产总值'):
        item['values']['2026']=5.1 if item['unit']=='%' else 21470
        item['refs']={'2026':dict(source='sum',locator='Real Sector · Economic Growth Rate During Fiscal Year 2025/2026',kind='摘要约数')}
        item['note']+='2026 数据取自执行摘要，现价按万亿埃镑换算。'
src('mp','埃及规划、经济发展与国际合作部','The Quarterly GDP Note · Fourth Quarter & FY 2024/2025','https://mped.gov.eg/AdminPanel/sharedFiles/%5BGDP_Note_Q4_FY24-25%5D_English_version_-_30_Sept._f39.pdf','2025-09-30','cv.pdf')
for d,n,l,v in [(8,'制造业','Manufacturing Industries',11.20),(8,'石油炼制','Petroleum Refining',-1.93),(8,'非炼油制造业','Other Manufacturing',14.68),
                (7,'电力业','Electricity',5.30),(9,'农业林业渔业','Agriculture Forestry Fishing',2.76),(1,'供排水业','Water Sewerage',1.69),
                (10,'运输仓储业','Transportation and Storage',7.01),(14,'住宿餐饮业','Accommodation and Food Service Activities',17.26)]:
    add(d,'mp',n+'实际增加值增速','%','印刷页 15 表 1 财年栏 · '+l,{2025:v},'按不变价计，采用全年栏，未用第四季度代替全年。',FY)
add(8,'sum','非石油制造业实际增速','%','Annual Growth Rates · Non-Petroleum Manufacturing',{2026:9.1},'沿用财政部年度摘要术语，未强行接续规划部的非炼油口径。',FY)
add(8,'sum','非石油制造业对经济增长的贡献','百分点','Contribution of Economic Sectors · Non-Petroleum Manufacturing',{2026:1.14},'该行业拉动的增长百分点，不能读成该行业增速。',FY)
src('gov','埃及政府，财政部发布','Arab Republic of Egypt · Base Offering Circular','https://media.mof.gov.eg/mof-prd/2025_Jan_A_Ro_E_Base_Offering_Circular_c031521879.pdf','2025-01')
src('rail','埃及中央公众动员和统计局（CAPMAS），铁路数据来自 ENR','Informatics Monthly Statistical Bulletin','https://www.censusinfo.capmas.gov.eg/Metadata-en-v4.2/index.php/catalog/805/download/2382','2025-05')
for label,unit,v,ix,m1,m2 in [('客运量','百万人次',350,31,[33.9,33.6],[35.0,35.4]),('货运量','千吨',4500,32,[600,614],[536.4,609.4])]:
    add(3,'gov','财年铁路'+label,unit,'Railways and the Cairo Metro · 2022/23',{2023:v},'政府披露约数，货运量由百万吨换算。',FY,'约数')
    for month,vals in [('三月',m1),('四月',m2)]:
        add(3,'rail',month+'铁路'+label,unit,'印刷页 9 · 指标 '+str(ix)+' · '+month,vals,'国家铁路管理局月度运输量，不能外推全年。',month+'单月','月报',2024)
src('road21','Ahram Online，转引 CAPMAS 年报','Egypt’s road accident injuries up by 8.7% in 2022','https://english.ahram.org.eg/UI/Front/Inner.aspx?NewsContentID=506996','2023-08-22')
src('road23','CAPMAS，经埃及国家信息服务局发布','24.5% نسبة انخفاض فى عدد الوفيات في حوادث الطرق عام 2023','https://mediadr.sis.gov.eg/handle/123456789/60153','2024-05-18')
src('road25','Ahram Online，转引 CAPMAS 年报','Road accident deaths in Egypt rise 10.8% to 5,829 in 2025: CAPMAS','https://english.ahram.org.eg/NewsContentP/1/571613/Egypt/Road-accident-deaths-in-Egypt-rise--to-%2C-in--CAPMA.aspx','2026-06-25')
for n,v in [('死亡人数',[7326,7762,5861,5260,5829]),('受伤人数',[51511,55991,71016,76362,84553])]:
    add(4,'road25','道路事故'+n,'人','开头两段 · 2024、2025 年比较',v,'全国报告人数，缺少车辆行驶里程，不能据此计算每公里事故率。',kind='转引统计公报',start=2021,refs={2021:dict(source='road21',locator='2021、2022 年比较'),**{y:dict(source='road23',locator='2023 年道路事故通报摘要',kind='统计局公布') for y in (2022,2023)}})
for y,url in [(2022,'https://www.suezcanal.gov.eg/English/Downloads/DownloadsDocLibrary/Navigation%20Reports/Annual%20Reports%E2%80%8B%E2%80%8B%E2%80%8B/2022.pdf'),(2023,'https://www.suezcanal.gov.eg/English/Downloads/DownloadsDocLibrary/Navigation%20Reports/Annual%20Reports%E2%80%8B%E2%80%8B%E2%80%8B/2023.pdf'),(2024,'https://www.suezcanal.gov.eg/English/Downloads/DownloadsDocLibrary/Navigation%20Reports/Annual%20Reports%E2%80%8B%E2%80%8B%E2%80%8B/2024.pdf'),(2025,'https://www.suezcanal.gov.eg/English/Downloads/DownloadsDocLibrary/Navigation%20Reports/Annual%20Reports%E2%80%8B%E2%80%8B%E2%80%8B/2025.pdf')]:
    src('sca'+str(y),'苏伊士运河管理局','Suez Canal Authority Statistics for '+str(y),url,str(y)+' 年航运报告')
for n,unit,loc,v,note in [
    ('运河过境船次','艘次','Number of vessels',[20694,23851,26434,13213,12758],'按过境次数统计，同一船舶可重复经过。'),
    ('运河过境船舶净吨位','百万净吨','Net Ton',[1274.8,1409.9,1568.3,524.5,522.1],'管理局船舶净吨口径反映船舶尺度，与实际货重有别。'),
    ('运河货运量同比变化','%','Cargo Traffic',[None,8.1,12.3,-65.4,1.4],'货物吨数的同比变化，下降保留负号。')]:
    add(5,'sca2025',n,unit,'PDF 页 2 · '+loc,v,note,refs={y:'sca'+str(max(2022,y)) for y in range(2021,2025)})
src('air','埃及民航部','طفرة غير مسبوقة في معدلات التشغيل حققتها المطارات المصرية','https://www.civilaviation.gov.eg/Media/NewsDetails?NewsID=1613','2025-12-25')
for n,unit,v in [('旅客吞吐量','百万人次',[22.9,28]),('进出港航班','架次',[173800,209800])]:
    add(6,'air','埃及机场公司所辖机场'+n,unit,'年度运营比较，第 2 至 3 段',v,'仅计埃及机场公司管理的机场。12 月 25 日公布的全年约数，可能含最后几天估算。',kind='主管部门年末估计',start=2024)
src('eehc','埃及电力控股公司','Annual Report 2023/2024','https://www.eehc.gov.eg/CMSEehc/Files/AnnualReport2024En.pdf','2023/24 财年版')
add(7,'eehc','电力控股公司发电及购电合计','吉瓦时','Development in Generated and Purchased Energy · 历年柱状图',[204794,214220,216252,229284],'公司口径含购电，不等于全国净发电量或终端售电量。',FY)
for k,url,dt,file,q in [('ict22','https://mcit.gov.eg/Upcont/Documents/Publications_2482022000_ICT_Indicators_Quarterly_Bulletin_Q2_2022_24082022.pdf','2022-08-24','mcit22.pdf','Q2'),('ict23','https://mcit.gov.eg/Upcont/Documents/Publications_11122023000_ICT_Indicators_Quarterly_Bulletin_Q3_2023.pdf','2023-12-11','mcit23.pdf','Q3'),
                          ('ict24','https://mcit.gov.eg/Upcont/Documents/Publications_9122024000_ICT_Indicators_Quarterly_Bulletin_Q3_2024.pdf','2024-12-09','mcit24.pdf','Q3'),('ict26q2','https://mcit.gov.eg/Upcont/Documents/Publications_692026000_ICT_Indicators_Quarterly_Bulletin_Q2_2026.pdf','2026-09-06','mcit26q2.pdf','Q2'),
                          ('ict26','https://mcit.gov.eg/Upcont/Documents/Publications_2122026000_ICT_Indicators_Quarterly_Bulletin_Q3_2026.pdf','2026-12-02','mcit.pdf','Q3')]:
    src(k,'埃及通信和信息技术部','ICT Indicators Quarterly Bulletin · '+dt[:4]+' '+q,url,dt,file)
for name,unit,loc,v,w in [
    ('移动电话订阅数','百万户','Mobile Subscriptions',[98.60,98.34,103.64,110.41,117.52,127.89],[99.07,105.07,111.12,120.85,127.33]),
    ('移动电话普及率','每百人订阅数','Mobile Penetration',[95.96,94.01,97.35,101.92,106.66,114.15],[94.29,98.26,102.14,109.22,113.18]),
    ('固定电话订阅数','百万户','Fixed Line Subscriptions',[10.30,11.28,11.82,12.84,13.61,14.38],[11.41,12.40,12.94,13.86,14.63]),
    ('邮局数','个','Number of Post Offices',[4060,4285,4412,4643,4719,4651],[4325,4460,4668,4702,4651])]:
    for t,source,vals,start,refs in [('二季度','ict26q2',v,2021,{2021:'ict22',2022:'ict22',2023:'ict23',2024:'ict24'}),('三季度','ict26',w,2022,{2022:'ict23',2023:'ict24',2024:'ict24'})]:
        add(12,source,t+name,unit,'印刷页 1 · Indicators in Brief / '+loc,vals,'同季度存量。订阅按账户计，一人可有多个账户。',t,'季度公报',start,refs)
add(12,'ict26','三季度活跃固定宽带订阅','百万户','印刷页 1 · Active FBB Subscriptions',[10.64,11.36,12.40,13.31],'仅取第三季度。2026 年二、三季度公报对二季度值记录不同，未拼入。','三季度','季度公报',2023,{2023:'ict24',2024:'ict24'})
src('law','埃及财政部收录','The Egyptian Constitution · Article 203','https://media.mof.gov.eg/mof-prd/The_Egyptian_constitution_e071492e20.pdf','2014 年宪法英译本，第 203 条')
src('delta','联合国开发计划署','How Egypt is strengthening coastal adaptation in the Nile Delta','https://climatepromise.undp.org/news-and-stories/how-egypt-strengthening-coastal-adaptation-nile-delta','2026-08-19')
add(1,'delta','三角洲项目累计完成海岸防护工程','公里','coastal protection works · by 2025',{2025:69},'项目累计完工长度，不能代表全国海岸线长度或受保护人口。','截至年末','项目披露')
src('un','联合国驻埃及国家工作队','UN Country Team Result Report | Egypt | 2025','https://egypt.un.org/sites/default/files/2026-05/UN%20Report-2026-5-21-2.pdf','2026-05')
for d,n,unit,v,loc in [(1,'联合国支持修复的退化土地','公顷',9573,'3.1'),(14,'支持制定的减灾、预警及应急战略','项',11,'3.2'),(1,'项目支持的节能量','百万兆焦',33.7,'3.3')]:
    add(d,'un',n,unit,'印刷页 15 · Outcome 3 / Output '+loc,{2025:v},'联合国支持项目成果，限定于报告覆盖的行动。',kind='项目披露')


src('dyb','联合国统计司，埃及报送数据','Demographic Yearbook 2025 · Table 6 · Total and urban population by sex','https://unstats.un.org/unsd/demographic-social/products/dyb/documents/DYB2025/table06.pdf','2025 年鉴')
for n,l,v in [
    ('年中总人口','Total',[102060688,103605039,105174090,106556174,107868296]),
    ('年中城镇人口','Urban',[43795891,44467122,45124625,45666646,46105295]),
    ('年中城镇人口比重','Urban percent',[42.9,42.9,42.9,42.9,42.7]),
    ('年中男性人口','Male Total',[52525117,53296801,54073783,54759749,55409094]),
    ('年中女性人口','Female Total',[49535571,50308238,51100307,51796425,52459202])]:
    add(2,'dyb',n,'%' if '比重' in n else '人','PDF 页 3 · Egypt / ESDF / '+l,v,'沿用埃及报送的人口估计与城镇定义，独立于国际统一模型估计。','7 月 1 日','官方估计')
src('budget','埃及财政部','Budget Brief · Spotlight on Children in the 2025/2026 Public Budget','https://media.mof.gov.eg/mof-prd/Budget_Brief_Spotlight_on_Children_in_the_2025_2026_Puplic_Budget_3762bb585b.pdf','2025/26 预算版')
for d,n,l,v in [(11,'国家预算实际总支出','Total Expenditures',3870.2),(1,'环境保护职能支出','Environmental Protection',4.8),(2,'住房及社区设施职能支出','Housing and community facilities',205.5),(14,'卫生职能支出','Health',200.1),(14,'教育职能支出','Education',294.6),(14,'社会保护职能支出','Social Protection',548.7)]:
    add(d,'budget',n,'十亿埃镑','印刷页 8 表 3 · 2024/2025 Actual / '+l,{2025:v},'财政支出按职能分类的实绩，与经济分类交叉，不能相加。',FY,'财政实绩')
src('cap','埃及中央公众动员和统计局（CAPMAS）','Egypt in Figures 2024','https://mediadr.sis.gov.eg/bitstream/handle/123456789/58352/CAPMAS20240300_005.pdf?isAllowed=y&sequence=1','2024-03')
for n,u,v in [('全国机场旅客吞吐量','人次',[23732888,38211514]),('全国机场飞机起降量','架次',[225462,329746])]:
    add(6,'cap',n,u,'PDF 页 107 · Airport Total',v,'含国内及国际航班，统计局全国机场口径。')
src('read','联合国儿童基金会研究办公室','Lasting gains','https://www.unicef.org/innocenti/stories/lasting-gains-education-egypt','2026-03-31')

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

grains('Egypt',{'Wheat':'小麦','Corn':'玉米','Rice, Milled':'稻米','Barley':'大麦','Sorghum':'高粱'})
finish()
