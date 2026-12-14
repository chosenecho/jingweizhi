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

import re,sys
sys.path.insert(0,str(ROOT.parent.parent/'.deps'))
import fitz, openpyxl
from collections import defaultdict
def page(file,p):
    with fitz.open(CACHE/file) as f:
        return ' '.join(f[p-1].get_text().split()).replace('\xad','')
stats='阿根廷国家统计与普查局（INDEC）'
transport='国家运输监管委员会（CNRT）'
base='https://www.argentina.gob.ar/sites/default/files/'
sheets={'rail':('cargas_explotacion_oct2026.xlsx','Datos de explotación · Cargas','DATOS'),
        'pax':('pax_ldregionales_tur_oct2026.xlsx','Pasajeros de larga distancia, regionales y turísticos','DATOS'),
        'amba':('ffcc_amba_pax_metropolitanos_2026-10_0.xlsx','Pasajeros pagos transportados · AMBA','DATOS Dash. FFCC')}
rail=defaultdict(lambda:defaultdict(float))
months=defaultdict(set)
for k,(url,title,sheet) in sheets.items():
    src(k,transport,title,base+url,'2026-12-02，数据至 10 月',k+'.xlsx')
    book=openpyxl.load_workbook(CACHE/(k+'.xlsx'),read_only=True,data_only=True)
    for r in book[sheet].values:
        y,m=r[:2]
        if type(y)!=int or not 2021<=y<=2026:continue
        if k=='pax':
            if type(r[7])!=int:
                if r[7] not in ('-',None):raise ValueError('Check missing passenger codes')
                continue
            pairs=[(r[4],r[7])]
        elif k=='rail':pairs=[('ton',r[4]),('tkm',r[5]),('income',r[7])]
        else:pairs=[('amba',r[3])]
        for key,v in pairs:
            months[key,y].add(m)
            if y<2026:rail[key,''][y]+=v
            if m not in ('Noviembre','Diciembre'):rail[key,'前十个月'][y]+=v
    book.close()
for prefix in ('','前十个月'):
    for k,key,name,u,loc,scale in [
        ('rail','ton','铁路货运量','吨','E · Toneladas',1),
        ('rail','tkm','铁路货物周转量','百万吨公里','F · Toneladas Km',1e6),
        ('rail','income','铁路货运收入','百万比索','H · Ingresos',1e6),
        ('pax','Larga Distancia','长途铁路客运量','人次','Larga Distancia',1),
        ('pax','Regional','区域铁路客运量','人次','Regional',1),
        ('pax','Turístico','旅游铁路客运量','人次','Turístico',1),
        ('amba','amba','布宜诺斯艾利斯都会区铁路付费客流','人次','D · PAX',1)]:
        vals={y:round(n) if k=='amba' else round(n/scale,3) for y,n in sorted(rail[key,prefix].items())}
        if key in ('ton','tkm','amba') and any(len(months[key,y])!=(10 if y==2026 else 12) for y in vals):raise ValueError(key)
        note={'pax':'按服务类别汇总有报告的客流，空白和横线跳过，覆盖随服务变动，缺失不填零。','rail':'按运营商各月上报值加总。收入按当年价，受通货膨胀影响。','amba':'限 AMBA 都会区付费乘车次数，未计免费乘车及其他地区。源数有小数，合计取整。'}[k]
        add(3,k,prefix+name,u,sheets[k][2]+' / '+('E 分类及 H 列 · ' if k=='pax' else '')+loc,vals,note,'1 至 10 月' if prefix else '自然年','月报加总')
src('bus',transport,'Transporte automotor de pasajeros interurbano · Reporte estadístico interanual',base+'interurbano_ppt_-_interanual_2019_a_2023.pdf','2019–2023 版','bus.pdf')
src('city',transport,'Transporte urbano de pasajeros de jurisdicción nacional · Reporte estadístico interanual',base+'datos_urbanos_ppt_-_interanual_2019_a_2023.pdf','2019–2023 版','city.pdf')
for k,n,u,v in [('bus','定班城际客车客运量','百万人次',[12.5,22.2,23.7]),('bus','定班城际客车服务班次','千班',[340.8,500.9,558.6]),('city','国家管辖城市公交客运量','百万人次',[910.5,1260.1,1372.7]),('city','国家管辖城市公交行驶里程','百万公里',[567.5,604.1,620])]:
    add(4,k,n,u,'PDF 页 4 · 2019 a 2023',v,'国家监管范围，城市公交不含各省所有线路，城际定班不含旅游包车。','自然年','图示约数')
def num(s):return float(s.replace('.','').replace(',','.'))
def values(t,n):
    r=re.match(r'(\s+-?\d+,\d+){'+str(n)+'}',t)
    if not r:raise ValueError(t[:75])
    return [num(x) for x in r[0].split()]

ipi=defaultdict(list)
gdp=defaultdict(list)
trade=defaultdict(list)
groups=[('NG Nivel general','制造业综合'),('15 Alimentos y bebidas','食品饮料业'),('17 Productos textiles','纺织业'),('24 Sustancias y productos químicos','化学品业'),('27 Industrias metálicas básicas','基础金属业'),('29 Maquinaria y equipo','机械设备业'),('34 Vehículos automotores, carrocerías, remolques y autopartes','汽车及零部件业')]
sectors=[(11,'Producto interno bruto','国内生产总值'),(9,'Agricultura, ganadería, caza y silvicultura','种植畜牧狩猎林业'),(9,'Pesca','渔业'),(8,'Industria manufacturera','制造业'),(7,'Electricidad, gas y agua','电力燃气供水业'),(11,'Construcción','建筑业'),(14,'Hoteles y restaurantes','住宿餐饮业'),(10,'Transporte, almacenamiento y comunicaciones','运输仓储通信业'),(11,'Intermediación financiera','金融中介'),(2,'Enseñanza','教育'),(2,'Servicios sociales y de salud','社会与卫生服务')]
ipages=[8,8,8,8,7]
gpages=[164,168,168,174,170]
tpages=[36,37,37,37,34]
for j,y in enumerate(range(2022,2027)):
    for m,prefix in [('02','feb'),('11','nov')]:
        file=('ar' if m=='11' and y==2026 else ('ar' if m=='02' else 'nov')+str(y)[2:])+'.pdf'
        url='https://www.indec.gob.ar/ftp/cuadros/publicaciones/indecinforma/indec_informa_'+m+'_'+str(y)[2:]+'.pdf'
        src(prefix+str(y),stats,'INDEC Informa · '+str(y)+'-'+m,url,str(y)+'-'+m,file)
        if m=='02':
            t=page(file,ipages[j])
            if 'Diciembre de '+str(y-1) not in t:raise ValueError('IPI month '+str(y))
            for l,n in groups:
                ipi[l].append(values(t.split(l)[1],4)[2])
        else:
            t=page(file,gpages[j])
            if '9.5' not in t or 'Total' not in t:raise ValueError('Annual GDP')
            for _,l,n in sectors:
                gdp[l].append(values(t.split(l)[-1],6)[3])
            sums=re.findall(r'-?\d+[.]\d+',page(file,tpages[j]).split('Total anual')[1].split('Ene')[0])
            if len(sums)!=3:raise ValueError(sums)
            for l,v in zip(('出口额','进口额','贸易差额'),sums):
                trade[l].append(int(num(v)))
def historic(d,k,n,u,loc,v,note):
    add(d,k+'2026',n,u,loc,v,note,'自然年','次年定期公报所列年值',2021,{y:k+str(y+1) for y in range(2021,2025)})
for l,n in groups:
    historic(8,'feb',n+'生产指数年增速','%','表 1.1.2 · '+l+' · acumulada',ipi[l],'取次年二月刊十二月表的全年累计同比，各年均采用对应发布时点。')
for d,l,n in sectors:
    historic(d,'nov',n+'实际增速','%','表 9.5 · '+l+' · Total',gdp[l],'取次年十一月刊的上年全年同比。按发布时点保留初步核算，可能与后续修订有差别。')
for l,v in trade.items():
    historic(10,'nov','货物'+l,'百万美元','表 3.1.3 · Total anual',v,'取次年十一月公报货贸全年栏。顺差为正，修约可能使加总相差百万美元。')
for l,v in [('出口额',[63533,77267]),('进口额',[57487,56069]),('贸易差额',[6046,21198])]:
    add(10,'nov2026','前九个月货物'+l,'百万美元','表 3.1.3 · Acumulado hasta septiembre',v,'同版同期比较，未外推全年。','1 至 9 月','初值',2025)


src('pobl',stats,'Estimaciones y proyecciones de población, por sexo y edad. Total del país. Años 2022–2040','https://www.indec.gob.ar/ftp/cuadros/publicaciones/proyecciones_nacionales_2022_2040.pdf','2025-10','pobl.pdf')
pop=page('pobl.pdf',39).split('2031 Total ')[1]+' '+page('pobl.pdf',40).split('2031 ')[1]
ages={}
for a,values0 in re.findall(r' (100 y más|\d{1,2}) ((?:\d{1,3}\.\d{3} ){9}\d{1,3}\.\d{3})',pop):
    ages[int(a.split()[0])]=[int(num(b)) for b in values0.split()[:5]]
if len(ages)!=101:raise ValueError('Population age bands '+str(set(range(101))-ages.keys()))
for n,v in [('年中人口',[46135579,46214462,46301743,46387098,46466688]),('年中男性人口',[22672451,22714394,22762448,22810428,22855676]),('年中女性人口',[23463128,23500068,23539295,23576670,23611012])]:
    add(2,'pobl',n,'人','表 1 · Total del país',v,'以 2022 年人口普查为基准，含人口推计，未拼接此前普查基准。','7 月 1 日','估计或投影',2022)
for n,start,end in [('0 至 14 岁',0,15),('15 至 64 岁',15,65),('65 岁及以上',65,101)]:
    add(2,'pobl',n+'人口','人','表 2.1 · 页 39 至 40',[sum(ages[a][i] for a in range(start,end)) for i in range(5)],'按单岁人口加总，最高组为 100 岁及以上。根据 2022 年人口普查推计。','7 月 1 日','估计或投影',2022)
src('smn','阿根廷国家气象局','El clima en Argentina 2024, reporte final','https://www.argentina.gob.ar/node/461805','2025-04-07')
add(1,'smn','全国年均气温距平','℃','Algunos datos destacados · temperatura media',{2024:0.54},'采用 1991 至 2020 年平均气温为基准。')
src('farm','阿根廷经济部农业、畜牧和渔业秘书处','La campaña agrícola 2025/2026 alcanzó 171 millones de toneladas de granos','https://www.argentina.gob.ar/noticias/hito-historico-la-campana-agricola-20252026-alcanzo-171-millones-de-toneladas-de-granos-y','2026-11-25')
add(9,'farm','农业部门统计的粮油作物总产量','百万吨','Campañas 2024/2025 y 2025/2026',{2025:141,2026:171},'政府发布的 granos 广义作物总量，含油料，不与 USDA 单项加总拼接。','农业季结束年','公布约数')
add(9,'farm','农业部门统计的粮油作物播种面积','百万公顷','superficie sembrada',{2026:44.6},'播种面积可能含不同季节的复种。','农业季结束年','公布约数')
src('sea','罗萨里奥谷物交易所（BCR）','Récord de embarques de granos y aceites en 2025','https://www.bcr.com.ar/es/mercados/investigacion-y-desarrollo/informativo-semanal/noticias-informativo-semanal/record-de-9','2026-01-23')
for n,v in [('谷物和油籽',61.5),('植物油',7.8),('加工副产品',30.9),('三类农产品合计',100.2)]:
    add(5,'sea','全国港口装船量·'+n,'百万吨','第 1 节 Embarques totales',{2025:v},'按阿根廷港口装船统计，范围限 BCR 列示的三类农产品。','自然年','行业统计约数')
for yr,dt,url in [(2021,'2022-01-21','https://www.bcr.com.ar/es/mercados/investigacion-y-desarrollo/informativo-semanal/noticias-informativo-semanal/los-18'),(2022,'2023-01-20','https://www.bcr.com.ar/es/mercados/investigacion-y-desarrollo/informativo-semanal/noticias-informativo-semanal/los-21'),(2023,'2024-01-19','https://www.bcr.com.ar/es/mercados/investigacion-y-desarrollo/informativo-semanal/noticias-informativo-semanal/los-26'),(2024,'2025-01-31','https://www.bcr.com.ar/es/mercados/investigacion-y-desarrollo/informativo-semanal/noticias-informativo-semanal/los-28')]:
    src('bcr'+str(yr),'罗萨里奥谷物交易所（BCR）','Informativo Semanal · Embarques de granos, subproductos y aceites · '+str(yr),url,dt)
series[-1]['values']={str(y):v for y,v in enumerate([100.5,93.5,55.9,89.3,100.2],2021)}
series[-1]['refs']={str(y):dict(source='bcr'+str(y),locator='全国装船合计 · 年度摘要') for y in range(2021,2025)}
src('air','阿根廷国家民航管理局（ANAC）','El 2025 fue el mejor año de la historia para el sector aerocomercial','https://www.argentina.gob.ar/noticias/el-2025-fue-el-mejor-ano-de-la-historia-para-el-sector-aerocomercial','2026-01-21')
src('air26','阿根廷国家民航管理局（ANAC）','Octubre marcó un nuevo récord histórico de pasajeros en los aeropuertos argentinos','https://www.argentina.gob.ar/noticias/octubre-marco-un-nuevo-record-historico-de-pasajeros-en-los-aeropuertos-argentinos','2026-11-17')
for n,v in [('总计',[46463178,45314792,50646921]),('国内',[34687160,31849684,34735497]),('国际',[None,13465108,15911424])]:
    add(6,'air','全国机场旅客吞吐量·'+n,'人次','Récord histórico de pasajeros',v,'机场旅客使用次数，国内行程可在两端分别计入。',start=2023)
for n,v in [('总计',41529081),('国际',14298807)]:
    add(6,'air26','前十个月机场旅客吞吐量·'+n,'人次','Acumulado de enero a octubre',{2026:v},'机场端累计量，未推算全年。','1 至 10 月')
src('e24','阿根廷经济部能源秘书处','En 2024 Argentina tuvo el superávit energético más alto de los últimos 18 años','https://www.argentina.gob.ar/node/455267','2025-01-21')
add(7,'e24','燃料及润滑油进口额','百万美元','importaciones de combustible y lubricantes',{2024:4009},'与燃料及能源出口额同一公报口径。')
src('e26','阿根廷经济部能源秘书处','Argentina ya superó los USD 9.400 millones de superávit comercial energético en 2026','https://www.argentina.gob.ar/noticias/argentina-ya-supero-los-usd-9400-millones-de-superavit-comercial-energetico-en-2026','2026-10-20')
add(7,'e24','能源贸易顺差','百万美元','balanza comercial energética',{2024:5668},'能源秘书处按燃料及能源口径公布，保留发布时点值。')
add(7,'e24','燃料及能源出口额','百万美元','exportaciones de combustibles y energía',{2024:9677},'燃料和能源合计，按名义美元计。')
add(7,'e26','前九个月能源贸易顺差','百万美元','primeros 9 meses',{2026:9427},'秘书处按 INDEC 贸易公报汇总。','1 至 9 月')
src('ict','阿根廷国家通信管理局（ENACOM）','Acceso a Internet Fija · 2do Trimestre 2026','https://indicadores.enacom.gob.ar/files/informes/nacionales/2026/T2/2026T2-03%20-%20Acceso%20a%20Internet%20Fija.pdf','2026 年第二季度版')
for n,v in [('固定宽带接入数',[10476933,11195668,11535868,11913680,12979988,13757527]),('拨号上网接入数',[12861,12446,11793,11940,11064,10910]),('固定互联网接入合计',[10489794,11208114,11547661,11925620,12991052,13768437])]:
    add(12,'ict',n,'个','PDF 页 6 · Banda ancha fija vs. banda angosta',v,'接入按订阅数计，2026 为二季度值，未当作年末。','历年末，2026 年为二季度末')
src('law','阿根廷国会，国家法规库','Ley 27798 · Presupuesto Administración Nacional','https://www.argentina.gob.ar/normativa/nacional/ley-27798-2025-422000/texto','2026-01-02')
for d,n,v in [(11,'国家行政预算总支出',148069293526549),(13,'国防及安全服务合并预算',7111223342891),(13,'国防及安全服务经常预算',6822212271978),(13,'国防及安全服务资本预算',289011070913),(14,'社会服务预算',106521648374775)]:
    add(d,'law',n,'比索','第 1 条 · Finalidad',{2026:v},'依法核定的当年价预算，不代表最终支出。国防及安全服务合并列示，不能单独代指国防经费。','2026 预算年度','法定预算')
src('relief','布宜诺斯艾利斯省政府','Anuario 2025 · Temporal en el sudoeste bonaerense','https://gba.gob.ar/static/comunicacion_publica/anuarios/anuario-2025.pdf','2025 年鉴')
src('sur','阿根廷国家安全部','Suplemento Único para la Reconstrucción en Bahía Blanca · inicio del pago','https://www.argentina.gob.ar/node/464752','2025-05-09')
add(14,'relief','省西南部洪灾补助覆盖家庭','户','页 94 · Subsidios no reembolsables',{2025:33000},'仅限布宜诺斯艾利斯省项目中的低收入家庭，省政府取整公布。','灾后累计','项目约数')
add(14,'relief','省西南部洪灾每户补助额','比索','页 94 · Subsidios no reembolsables',{2025:800000},'按省政府年鉴公布，不能与联邦项目叠加推断受助户总量。','灾后补助','项目披露')
for n,v in [('出口额',[12169,13471]),('进口额',[17410,16114]),('贸易差额',[-5240,-2642])]:
    add(15,'nov2026','前九个月与南方共同市场货物'+n,'百万美元','页 47 表 3.1.9.1 · Acumulado hasta septiembre',v,'按 INDEC 列示伙伴范围计算，区域内货物进出口，非援助款。','1 至 9 月','初值',2025)
src('aid','阿根廷外交部','Cascos Blancos · ¿Quiénes somos?','https://www.cancilleria.gob.ar/es/politica-exterior/cascos-blancos/quienes-somos','2026-12 查阅的机构职责说明')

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

grains('Argentina',{'Wheat':'小麦','Corn':'玉米','Rice, Milled':'稻米','Barley':'大麦','Sorghum':'高粱'})
finish()
