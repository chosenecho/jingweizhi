"""Canada primary-data audit. Recompute national totals only, using downloaded editions."""
from pathlib import Path
from decimal import Decimal
import csv, json, io, zipfile, hashlib, re

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/'cache'

def national(table):
    """Read only rows marked Canada, reporting exact Statistics Canada vectors."""
    out = {}
    with zipfile.ZipFile(CACHE/(table+'.zip')) as z:
        with z.open(table+'_MetaData.csv') as f:
            meta = list(csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig')))
        year,month,day = z.getinfo(table+'.csv').date_time[:3]
        with z.open(table+'.csv') as f:
            keys = next(csv.reader([f.readline().decode('utf-8-sig')]))
            idx = keys.index('UOM')
            for raw in f:
                if raw[1:5]<b'2021' or raw[1:5]>b'2026' or b'","Canada","' not in raw[:30]:
                    continue
                if table=='12100177' and b'"All countries","All sections"' not in raw:
                    continue
                if table=='16100047' and b'"Sales of goods manufactured (shipments)","Unadjusted"' not in raw:
                    continue
                row = next(csv.reader([raw.decode('utf8')]))
                if row[1]!='Canada':
                    continue
                vec = row[idx+4]
                if table=='12100177' and 'All countries' not in row:
                    continue
                if table=='36100434' and row[3:5]!=['Seasonally adjusted at annual rates','Chained (2017) dollars']:
                    continue
                if table=='16100048' and row[4]!='Unadjusted':
                    continue
                entry=out.setdefault(vec,dict(label=' | '.join(row[3:idx]),unit=row[idx],scale=row[idx+2],values={},status={}))
                if not row[idx+6]:
                    continue
                if row[0] in entry['values']:
                    raise ValueError((table,vec,row[0]))
                entry['values'][row[0]]=row[idx+6]
                if row[idx+7]:
                    entry['status'][row[0]]=row[idx+7]
    return dict(title=meta[1][0],url=meta[1][3],released=f'{year}-{month:02d}-{day:02d}',vectors=out)

# Stable vector IDs selected after checking the dimension labels and units.
SELECTION = [
    ('10100005', 11, 'v107022152', '一般公共服务'),
    ('10100005', 11, 'v1020141271', '公共债务交易'),
    ('10100005', 15, 'v1020141268', '对外经济援助'),
    ('10100005', 13, 'v107022153', '国防职能'),
    ('10100005', 14, 'v116700056', '消防服务'),
    ('10100005', 11, 'v1020141281', '交通'),
    ('10100005', 11, 'v107022158', '卫生'),
    ('10100005', 11, 'v107022160', '教育'),
    ('10100005', 11, 'v107022161', '社会保护'),
    ('10100005', 1, 'v107022156', '环境保护'),
    ('10100005', 2, 'v107022157', '住房及社区设施'),
    ('10100005', 9, 'v1020141284', '供水'),
    ('10100016', 11, 'v91574735', '联邦政府净营运余额'),
    ('10100016', 11, 'v91574736', '联邦政府收入'),
    ('10100016', 11, 'v91574737', '联邦政府税收'),
    ('10100016', 11, 'v91574780', '联邦政府费用'),
    ('17100005', 2, 'v466668', '年中人口'),
    ('17100005', 2, 'v466956', '0至14岁人口'),
    ('17100005', 2, 'v466971', '15至64岁人口'),
    ('17100005', 2, 'v466686', '65岁及以上人口'),
    ('17100005', 2, 'v466953', '90岁及以上人口'),
    ('17100005', 2, 'v466689', '人口年龄中位数'),
    ('17100005', 2, 'v1200123443', '人口平均年龄'),
    ('23100057', 3, 'v20681964', '铁路收费货运量'),
    ('23100057', 3, 'v20681970', '铁路收费货物周转量'),
    ('23100057', 3, 'v20681971', '各铁路企业收费货运平均运距'),
    ('23100057', 3, 'v20681975', '铁路付费旅客量'),
    ('23100057', 3, 'v20681976', '铁路付费旅客周转量'),
    ('23100057', 3, 'v20681977', '铁路每张付费客票平均里程'),
    ('23100216', 3, 'v74869', '铁路月报货运总量'),
    ('23100216', 3, 'v74804', '铁路非联运装车数'),
    ('23100216', 3, 'v74870', '铁路非联运装载量'),
    ('23100216', 3, 'v74871', '铁路小麦装载量'),
    ('23100216', 3, 'v74915', '铁路油菜籽装载量'),
    ('23100216', 3, 'v43975061', '铁路联运装载量'),
    ('23100216', 3, 'v43975064', '铁路联运装载单元数'),
    ('23100216', 3, 'v74939', '铁路跨境接入货量'),
    ('23100308', 4, 'v1446857913', '登记道路机动车总量'),
    ('23100308', 4, 'v1446857914', '登记汽油车'),
    ('23100308', 4, 'v1446857915', '登记柴油车'),
    ('23100308', 4, 'v1446857916', '登记纯电动车'),
    ('23100308', 4, 'v1446857917', '登记混合动力车'),
    ('23100308', 4, 'v1446857918', '登记插电式混合动力车'),
    ('23100308', 4, 'v1446857920', '登记轻型机动车'),
    ('23100308', 4, 'v1446857927', '登记轻型轿车'),
    ('23100308', 4, 'v1446857934', '登记轻型多用途车'),
    ('23100308', 4, 'v1446857941', '登记轻型皮卡'),
    ('23100308', 4, 'v1446857948', '登记轻型厢式车'),
    ('23100308', 4, 'v1446857962', '登记中型机动车'),
    ('23100308', 4, 'v1446858004', '登记重型机动车'),
    ('23100308', 4, 'v1446858011', '登记巴士'),
    ('23100308', 4, 'v1446858018', '登记摩托车和轻便摩托车'),
    ('23100066', 4, 'v74726', '道路机动车汽油净销量'),
    ('23100066', 4, 'v74739', '道路机动车汽油毛销量'),
    ('23100066', 4, 'v74778', '道路机动车柴油净销量'),
    ('23100066', 4, 'v74791', '道路机动车液化石油气净销量'),
    ('23100253', 6, 'v65781694', '机场旅客吞吐量'),
    ('23100253', 6, 'v65781695', '机场登机旅客量'),
    ('23100253', 6, 'v65781696', '机场下机旅客量'),
    ('23100253', 6, 'v65781698', '机场国内旅客吞吐量'),
    ('23100253', 6, 'v65781699', '机场加美跨境旅客吞吐量'),
    ('23100253', 6, 'v65781700', '机场其他国际旅客吞吐量'),
    ('23100253', 6, 'v65781701', '机场客运航班量'),
    ('23100254', 6, 'v65783358', '机场货物吞吐量'),
    ('23100254', 6, 'v65783359', '机场装货量'),
    ('23100254', 6, 'v65783360', '机场卸货量'),
    ('23100254', 6, 'v65783362', '机场国内货物吞吐量'),
    ('23100254', 6, 'v65783363', '机场加美跨境货物吞吐量'),
    ('23100254', 6, 'v65783364', '机场其他国际货物吞吐量'),
    ('23100254', 6, 'v65783365', '机场货运航班量'),
    ('25100020', 7, 'v52300346', '总发电量'),
    ('25100020', 7, 'v52300349', '水轮机发电量'),
    ('25100020', 7, 'v52300351', '风力发电量'),
    ('25100020', 7, 'v54055572', '太阳能发电量'),
    ('25100020', 7, 'v52300352', '热力发电总量'),
    ('25100020', 7, 'v52300354', '核能发电量'),
    ('25100020', 7, 'v108795615', '可燃燃料发电量'),
    ('16100047', 8, 'v800025', '制造业总销售额'),
    ('16100047', 8, 'v800027', '食品制造业销售额'),
    ('16100047', 8, 'v800049', '乳制品制造业销售额'),
    ('16100047', 8, 'v800136', '造纸业销售额'),
    ('16100047', 8, 'v800171', '化学品制造业销售额'),
    ('16100047', 8, 'v800202', '橡塑制品销售额'),
    ('16100047', 8, 'v800223', '木制品销售额'),
    ('16100047', 8, 'v800264', '基础金属制造业销售额'),
    ('16100047', 8, 'v800287', '金属制品制造业销售额'),
    ('16100047', 8, 'v800324', '机械制造业销售额'),
    ('16100047', 8, 'v800353', '计算机和电子产品制造业销售额'),
    ('16100047', 8, 'v800370', '电气设备及家电制造业销售额'),
    ('16100047', 8, 'v800390', '机动车制造业销售额'),
    ('32100359', 9, 'v114995787', '小麦收获面积'),
    ('32100359', 9, 'v114995711', '小麦单产'),
    ('32100359', 9, 'v114995749', '小麦产量'),
    ('32100359', 9, 'v114995765', '油菜籽收获面积'),
    ('32100359', 9, 'v114995689', '油菜籽单产'),
    ('32100359', 9, 'v114995727', '油菜籽产量'),
    ('32100359', 9, 'v114995758', '大麦收获面积'),
    ('32100359', 9, 'v114995682', '大麦单产'),
    ('32100359', 9, 'v114995720', '大麦产量'),
    ('32100359', 9, 'v114995769', '籽粒玉米收获面积'),
    ('32100359', 9, 'v114995693', '籽粒玉米单产'),
    ('32100359', 9, 'v114995731', '籽粒玉米产量'),
    ('32100359', 9, 'v114995773', '扁豆收获面积'),
    ('32100359', 9, 'v114995697', '扁豆单产'),
    ('32100359', 9, 'v114995735', '扁豆产量'),
    ('32100359', 9, 'v114995782', '大豆收获面积'),
    ('32100359', 9, 'v114995706', '大豆单产'),
    ('32100359', 9, 'v114995744', '大豆产量'),
    ('38100272', 9, 'v91412724', '饮用水处理厂饮用水总产量'),
    ('36100699', 11, 'v1592185733', '实际家庭最终消费'),
    ('36100699', 11, 'v1592185741', '实际固定资本形成总额'),
    ('36100699', 11, 'v1592185761', '实际国内生产总值'),
    ('36100699', 11, 'v1592185764', '现价家庭最终消费'),
    ('36100699', 11, 'v1592185771', '现价政府最终消费'),
    ('36100699', 11, 'v1592185772', '现价固定资本形成总额'),
    ('36100699', 11, 'v1592185792', '现价国内生产总值'),
    ('36100699', 10, 'v1592185754', '实际商品及服务出口'),
    ('36100699', 10, 'v1592185757', '实际商品及服务进口'),
    ('36100699', 10, 'v1592185785', '现价商品及服务出口'),
    ('36100699', 10, 'v1592185786', '现价商品出口'),
    ('36100699', 10, 'v1592185787', '现价服务出口'),
    ('36100699', 10, 'v1592185788', '现价商品及服务进口'),
    ('36100699', 10, 'v1592185789', '现价商品进口'),
    ('36100699', 10, 'v1592185790', '现价服务进口'),
    ('36100434', 12, 'v65201222', '信息通信技术产业'),
    ('36100434', 12, 'v65201223', '信息通信技术制造业'),
    ('36100434', 12, 'v65201224', '信息通信技术服务业'),
    ('36100434', 12, 'v1806917183', '软件出版业'),
    ('36100434', 12, 'v65201404', '电信业'),
    ('36100434', 12, 'v65201405', '计算基础设施与数据处理等服务业'),
    ('36100434', 12, 'v65201439', '科研开发服务业'),
    ('36100434', 12, 'v65201434', '计算机系统设计及相关服务业'),
    ('36100434', 10, 'v65201381', '运输仓储业'),
    ('36100434', 10, 'v65201397', '仓储业'),
    ('36100434', 6, 'v65201382', '航空运输业'),
    ('36100434', 3, 'v65201383', '铁路运输业'),
    ('36100434', 5, 'v65201384', '水上运输业'),
    ('36100434', 4, 'v65201385', '货车运输业'),
    ('12100177', 5, 'v1706992703', '水运进口货值'),
    ('12100177', 5, 'v1706992708', '水运出口货值'),
    ('12100177', 4, 'v1706992701', '公路进口货值'),
    ('12100177', 4, 'v1706992706', '公路出口货值'),
    ('12100177', 3, 'v1706992702', '铁路进口货值'),
    ('12100177', 3, 'v1706992707', '铁路出口货值'),
    ('12100177', 6, 'v1706992704', '航空进口货值'),
    ('12100177', 6, 'v1706992709', '航空出口货值'),
]

YEAR = '自然年'
FISCAL = '财年（上年4月至当年3月，按结束年）'
REF = '统计参考年（财年末最接近当年12月31日）'
PARA = {
    '10100005': (REF,'政府职能统计','联邦、省区与地方合并的一般政府费用，剔除非金融资产购置与固定资本消耗。2025 参考年含截至 2026 年 3 月的联邦财年。'),
    '10100016': (REF,'政府财务统计','仅联邦政府，CGFS 交易流量口径。2025 参考年对应 2025/26 联邦财年，初步数据可修订。'),
    '17100005': ('7月1日','官方估计','全性别合计。2021 至 2023 为最终估计，2024 和 2025 已更新，2026 为初估。'),
    '23100057': (YEAR,'铁路年度调查','全部报送铁路企业，按产生收入的运输业务计。2024 为本版最后年份，不能与装车月报直接拼接。'),
    '23100216': (YEAR,'逐月加总','全国铁路月报。货运总量含境内非联运、境内联运装载量与从美国铁路接入的货量。货类分项归入非联运。'),
    '23100308': (YEAR,'登记统计','统计当年登记机动车，包含既有车辆。轻型以 4,536 千克为上限，重型从 11,794 千克起。按车型和燃料的分类会重叠。'),
    '23100066': (YEAR,'燃料销售统计','按销售体积统计。净销量是适用道路燃料税口径的销售，毛销量还可含非道路用量。'),
    '23100253': (YEAR,'机场统计','按加拿大机场登机与下机记录。国内航段可能在两端各计一次，国际航段区分美国和其他市场。'),
    '23100254': (YEAR,'机场统计','按加拿大机场装卸记录。国内航段两端可能各计一次，货运航班为表中 Cargo flights。'),
    '25100020': (YEAR,'发电量统计','覆盖各类发电主体。热力发电总量已包括核能和可燃燃料，子项不可再与其相加。'),
    '16100047': (YEAR,'逐月加总','取未季调制造业销售出货额，按现价计。子行业有上下级关系，例如乳制品属于食品制造业。'),
    '32100359': ('当年收获季','官方估计','按作物、收获面积、每公顷产量和总产量分别取公制序列。2026 年使用 12 月公布的估计值，单产独立取整。'),
    '38100272': ('调查年','官方调查','仅调查覆盖的饮用水处理厂，取全年合计。两期质量均为 A，间隔年份无值。'),
    '36100699': (YEAR,'年度国民账户','支出法，现价或 2017 年参照的链式物量。进口取原表列示的正值，计算贸易差额时扣除。'),
    '36100434': (YEAR,'月度年率均值','基本价格，2017 年参照的链式物量。采用季调年率的月值平均，行业增加值不可直接相加。'),
    '12100177': (YEAR,'逐月加总','海关货物贸易，所有伙伴和商品合计。进口按进入加拿大、出口按离开加拿大时的方式划分，现价加元。'),
}
LABELS={
    'Persons':'人','Years':'岁','Kilometres':'公里','Tonnes':'吨','Metric tonnes':'吨',
    'Hectares':'公顷','Kilograms per hectare':'公斤/公顷','Megawatt hours':'兆瓦时',
    'Cubic metres':'百万立方米','Litres':'千升','Units':'单元',
}
def dimensions(table,name,row):
    if table=='23100057':
        return {'v20681964':'千吨','v20681970':'千吨公里','v20681975':'千人次','v20681976':'千人公里'}.get(row['vector'],'公里'),1
    if row['unit']=='Dollars':
        return '百万加元',1000 if row['scale']=='thousands' else 1
    if row['unit']=='Number':
        if name.endswith('航班量'):
            return '架次',1
        return {'23100253':'人次','23100308':'辆','23100216':'辆次'}[table],1
    return LABELS[row['unit']],1

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def compact(x):
    x=round(Decimal(x),3)
    return int(x) if x==x.to_integral_value() else float(x)

def stat_source(key,name,url,stamp,sha):
    return dict(id=key,org='Statistics Canada',title=name,url=url,released=stamp,sha256=sha,
        terms=f'Adapted from Statistics Canada, {name}, {stamp}. This does not constitute an endorsement by Statistics Canada of this product. Statistics Canada Open Licence.')

def grouped(row,table,divisor,partial=0):
    raw=row['values']
    out={}
    for year in range(2025 if partial else 2021,2027):
        if str(year) in raw and not partial:
            v=Decimal(raw[str(year)])
        elif str(year)+'-01' in raw:
            if year==2026 and not partial:
                continue
            months=partial or 12
            monthly=[Decimal(raw[f'{year}-{m:02d}']) for m in range(1,months+1)]
            v=sum(monthly)/(months if table=='36100434' else 1)
        else:
            continue
        out[str(year)]=compact(v/divisor)
    return out

def compile_stats(loader=national):
    refs=[]
    series=[]
    for table in sorted({s[0] for s in SELECTION}):
        d=loader(table)
        code='sc'+table
        ident=f'{table[:2]}-{table[2:4]}-{table[4:]}-01'
        title=ident+' · '+d['title']
        refs.append(stat_source(code,title,d['url'],d['released'],digest(CACHE/(table+'.zip'))))
        for tab,dom,vec,field in SELECTION:
            if tab!=table:
                continue
            row=d['vectors'][vec] | {'vector':vec}
            unit,divisor=dimensions(table,field,row)
            period,kind,note=PARA[table]
            name=field
            if field=='小麦单产':
                note+='2022 年小麦单产原值 3,448 公斤/公顷，与总产除以面积得到的 3,449.6 略有差异，保留原值。'
            if table=='10100005':
                name='加拿大一般政府'+field+'费用'
            if table=='36100434':
                name=field+'实际增加值'
            locator=f'{ident} · {vec}'
            if table=='16100047':
                locator+=' · '+row['label'].split('[')[-1].rstrip(']')
            if table=='12100177':
                locator+=' · '+row['label'].split(' | ')[-1]
            def append(period,name,partial=0):
                totals=grouped(row,table,divisor,partial)
                if not totals:
                    raise ValueError(vec)
                series.append(dict(domain=dom,name=name,unit=unit,period=period,kind=kind,source=code,
                    locator=locator,values=totals,note=note+('仅比较相同月份，未外推全年。' if partial else '')))
            append(period,name)
            if table=='12100177':
                append('1至10月','前十个月'+name,10)
            elif (table=='23100216' and field in ('铁路月报货运总量','铁路联运装载量','铁路非联运装载量','铁路跨境接入货量')) or (table=='16100047' and field in ('制造业总销售额','食品制造业销售额','机动车制造业销售额')) or (table=='36100434' and field in ('水上运输业','信息通信技术产业','运输仓储业')):
                append('1至9月','前三季度'+name,9)
    return refs,series


EC='Environment and Climate Change Canada'
EC_URL='https://www.canada.ca/en/environment-climate-change/services/environmental-indicators/'
AID='https://international.canada.ca/en/global-affairs/corporate/reports/international-assistance-data/statistical-report-'
OLD_AID='https://www.international.gc.ca/transparency-transparence/assets/pdfs/international-assistance-report-stat-rapport-aide-internationale/'
DAILY='https://www150.statcan.gc.ca/n1/daily-quotidien/'
EXTRA={
 'temp':(EC,'Temperature change in Canada','2026-10-29',EC_URL+'temperature-change.html'),
 'climate':(EC,'Precipitation change in Canada','1949–2023 年序列',EC_URL+'precipitation-change.html'),
 'forest':(EC,'Forest management and disturbances','2026 年版，林火至 2025 年',EC_URL+'forest-management-disturbances.html'),
 'metro':('Statistics Canada',"Canada’s population estimates: Subprovincial areas, 2025",'2026-01-14',DAILY+'260114/dq260114a-eng.htm'),
 'cofog':('Statistics Canada','Government spending by function, 2025','2026-11-26',DAILY+'261126/dq261126b-eng.htm'),
 'gov':('Statistics Canada','Consolidated Canadian Government Finance Statistics, 2025','2026-11-20',DAILY+'261120/dq261120b-eng.htm'),
 'air':('Statistics Canada','Airport activity changes course in 2025','2026-07-21',DAILY+'260721/dq260721a-eng.htm'),
 'port':('Transport Canada','Table M13 · Total Tonnage Handled by Canada Port Authorities, 2015-2024','2024 年运输报告附表','https://tdih-cdit.tc.canada.ca/en/addendum-tables/2024/table-m13-total-tonnage-handled-canada-port-authorities-2015-2024'),
 'jasper':('Parks Canada','Year Two Progress Report – August 2025 to July 2026','2026-07-22','https://parks.canada.ca/pn-np/ab/jasper/gestion-management/serviceimmobilier-realty/retablissement-recovery/rapport-2026-report'),
 'hfrf':('Atlantic Canada Opportunities Agency','2024-25 Departmental Results Report – Details on transfer payment programs','2025-11-10','https://www.canada.ca/en/atlantic-canada-opportunities/corporate/transparency/2024-25-departmental-results-report/2024-25-departmental-results-report-transfer-payment-programs.html'),
}
for y in range(2021,2026):
    yr=f'{y-1}-{y}'
    stamp={2023:'网页修订 2026-03-10',2024:'网页修订 2026-03-30',2025:'网页修订 2026-03-30'}.get(y,yr+' 财年报告存档')
    EXTRA['aid'+str(y)]=('Global Affairs Canada','Statistical Report on International Assistance '+yr,stamp,
                        OLD_AID+yr+'-en.pdf' if y<2023 else AID+yr)

def append_other(refs,series):
    """Manually transcribed headline statistics are limited to Canada totals."""
    for k,(org,name,stamp,url) in EXTRA.items():
        h=None if k in ('aid2021','aid2022','port') else digest(CACHE/(k+'.html'))
        if org=='Statistics Canada':
            refs.append(stat_source(k,name,url,stamp,h))
        else:
            refs.append(dict(id=k,org=org,title=name,url=url,released=stamp,sha256=h,
                             terms='仅摘录公开全国统计或少量已公布事实并作中文分析，原表、图件和报告不随包分发。'))
    def add(dom,key,n,u,locator,v,note,period=YEAR,kind='官方统计',**kw):
        series.append(dict(domain=dom,source=key,name=n,unit=u,locator=locator,
            values={str(y):x for y,x in enumerate(v,2021)},note=note,period=period,kind=kind,**kw))
    for label,p,data in [
            ('年平均',YEAR,[2.1,1.1,2.7,3.0,2.1]),
            ('冬季平均','上年12月至当年2月',[3.6,-0.3,1.9,5.3,3.4]),
            ('春季平均','3至5月',[1.5,0.6,1.7,2.5,1.5]),
            ('夏季平均','6至8月',[1.5,1.6,2.0,1.8,1.3]),
            ('秋季平均','9至11月',[3.0,2.0,3.0,3.4,3.8])]:
        add(1,'temp','加拿大全国'+label+'气温距平','℃','Annual / Seasonal average temperature departures · '+label,data,
            '各期均温相对于 1961 至 1990 年同期平均值的差，正值代表偏暖。',p,'气候距平')
    add(1,'climate','全国年降水量距平','%','Annual average precipitation departures',[-0.1,1.9,-6.8],
        '相对 1961 至 1990 年基准降水量的百分比偏差。所核版本只到 2023 年。',YEAR,'气候距平')
    add(14,'forest','加拿大全国森林火灾次数','起','Number of forest fires by region · Total',[6710,5658,6837,5844,6199],
        '取环境部门全国合计，火灾规模差异大，次数与过火面积应分别看。')
    add(14,'forest','加拿大全国林火过火面积','平方公里','Area burned by forest fires by region · Total',[38026,14575,147926,49183,73077],
        '林火所及面积，不代表永久森林损失或当地经济损失。')
    add(1,'forest','全国人工栽植林地面积','平方公里','Total area planted and seeded · Total area planted',[4597,4144,4099,4085],
        '单列人工栽植面积，不含直接播种和自然更新，也不能直接与当年过火面积抵扣。')
    add(5,'port','加拿大港务局货物吞吐量','百万吨','M13 · CPA Total Cargo Tonnage',[343.5,339.7,351.1,361],
        '覆盖 Canada Port Authorities，范围小于全部港口。2021 年修订，2024 年初步统计，暂无本表 2025 同口径数。',YEAR,'含初值')
    reports={
       2021:[8429.78,7660.85,7931.38,8294.22],
       2022:[8398.42,7207.60,7494.16,8010.24],
       2023:[16049.89,13045.12,11815.99,12325.05],
       2024:[12292.60,8821.57,9023.17,10172.96],
       2025:[13363.25,10345.29,9045.63,9928.04],
    }
    for j,(n,c) in enumerate([('国际援助总额','International assistance'),('国际援助资金池拨付项目额','Programs funded by the IAE'),('国际援助问责法口径发展援助','ODA · ODAAA'),('经合组织规则折算的财年发展援助','ODA · OECD-DAC')]):
        loc='International assistance by department or source · Total · '+c
        per_year={str(y):dict(source='aid'+str(y),locator=(f'PDF 页 {4 if y==2021 else 6} · ' if y<=2022 else '')+loc) for y in range(2021,2025)}
        add(15,'aid2025','加拿大'+n,'百万加元',loc,[v[j] for v in reports.values()],
            '原表并列口径有重叠。国内问责法按支出记，DAC 列按赠款等值口径折算为加元财年值，与正式自然年美元报告有别。',FISCAL,'财政年度报告',refs=per_year)

def results(loader=national):
    refs,series=compile_stats(loader)
    append_other(refs,series)
    return dict(sources=refs,series=sorted(series,key=lambda x:x['domain']))

if __name__=='__main__':
    archived=json.loads((ROOT/'facts.json').read_text(encoding='utf8'))
    if results()!=archived:
        raise ValueError('Primary editions or selected data changed. Review in a separate working copy.')
    print('CAN source hashes and national vectors agree with facts.json')

