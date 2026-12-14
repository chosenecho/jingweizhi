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

import sys
from datetime import date
sys.path.insert(0,str(ROOT.parent.parent/'.deps'))
import openpyxl
def tab(k,i=0):
    f=openpyxl.load_workbook(CACHE/(k+'.xlsx'),read_only=True,data_only=True)
    rows=list(f.worksheets[i].values)
    f.close()
    return rows
for k,t,url,dt in [
    ('pop','Proyecciones de población por área geográfica 2018–2070','https://www.dane.gov.co/files/censo2018/proyecciones-de-poblacion/Nacional/PPED-AreaNac-2018-2070.xlsx','2018 普查基准，2026-12 查阅'),
    ('etup','Encuesta de Transporte Urbano de Pasajeros · III trimestre 2026','https://www.dane.gov.co/files/operaciones/ETUP/anex-ETUP-IIItrim2026.xlsx','2026-11-13'),
    ('gdp','Producto Interno Bruto · Producción a precios constantes · III trimestre 2026','https://www.dane.gov.co/files/operaciones/PIB/anex-ProduccionConstantes-IIItrim2026.xlsx','2026-11-17'),
    ('cofog','Gasto del gobierno general por finalidad 2009–2025pr','https://www.dane.gov.co/files/operaciones/GGF/anex-GGF-2025pr.xlsx','2026-07-31'),
    ('clima95','Cuenta de Flujo de Materiales de Toda la Economía · Indicadores derivados','https://www.dane.gov.co/files/operaciones/CFME/anex-CFME-2025pr.xlsx','2026-11-06'),
    ('clima3','Cuenta Ambiental y Económica de Activos de los Recursos Minerales y Energéticos','https://www.dane.gov.co/files/operaciones/CAE-ARME/anex-CAEARME-2025pr.xlsx','2026-07-17'),
    ('export3','Exportaciones de café, carbón, petróleo y sus derivados, ferroníquel y no tradicionales','https://www.dane.gov.co/files/operaciones/EXPORTACIONES/anex-EXPORTACIONES-SerieCafeCarbonPetroleoNotradicionales-oct2026.xlsx','2026-10 统计版'),
    ('export1','Exportaciones de Colombia, según países de destino · Total nacional','https://www.dane.gov.co/files/operaciones/EXPORTACIONES/anex-EXPORTACIONES-SerieHistorica1970-oct2026.xlsx','2026-10 统计版'),
    ('import1','Importaciones de Colombia, según países de origen · Total nacional','https://www.dane.gov.co/files/operaciones/IMP/anex-IMP-SerieHistoricasPais-sep2026.xlsx','2026-09 统计版')]:
    src(k,'哥伦比亚国家行政统计局（DANE）',t,url,dt,k+'.xlsx')
a=tab('pop',2)
for name,loc in [('全国人口','Total'),('市镇行政中心人口','Cabecera'),('其他聚落及分散乡村人口','Centros Poblados y Rural Disperso')]:
    add(2,'pop',name,'人','PobNacionalxÁrea · '+loc,{y:n for t,y,l,n in a[9:] if t=='Total Nacional' and l==loc and 2021<=y<=2026},'按 DANE 行政地域分类及人口推计。行政中心以外仍包括集中聚落。','年度','官方人口推计')
for i,label in [(1,'城市公共交通'),(5,'传统公交'),(9,'综合公交、地铁及缆车')]:
    a=tab('etup',i)
    for n,b,u in [('月均登记车辆',4,'辆'),('月均运营车辆',14,'辆'),('客运量',24,'千人次')]:
        if any(str(a[7][j])[:8]!='III '+str(2021+j-b+1) for j in range(b-1,b+4)):raise ValueError((i,b))
        add(4 if i==5 else 2,'etup','第三季度'+label+n,u,'Anexo '+str(i//4+1)+'.1 · 行 9 · '+str(b)+' 至 '+str(b+5)+' 列',[round(v,3) for v in a[8][b-1:b+5]],'调查覆盖的城市和都市区合计。车辆为季度内月均，客运量为季度累计。','第三季度','城市样本，含暂定值')
a=tab('cofog',1)
for i,(d,n) in enumerate([(11,'一般公共服务支出'),(13,'国防支出'),(11,'公共秩序与安全支出'),(11,'经济事务支出'),(1,'环境保护支出'),(2,'住房与相关服务支出'),(14,'卫生支出'),(11,'文体休闲等支出'),(2,'教育支出'),(14,'社会保护支出'),(11,'债务服务支出'),(11,'总支出')],9):
    add(d,'cofog','一般政府'+n,'十亿哥伦比亚比索','Cuadro 1 · 行 '+str(i),list(a[i-1][14:19]),'当年价格，一般政府按职能划分，债务服务另列。2024 年暂定，2025 年初值。',kind='财政统计，含初值')
for k,idx,first,items in [
    ('clima95',4,12,[(1,11,'国内材料提取量','吨'),(10,12,'材料进口量','吨'),(10,13,'材料出口量','吨'),(1,14,'材料直接投入量','吨'),(10,15,'材料实物贸易差额','吨'),(1,16,'国内材料消费量','吨'),(1,17,'人均材料消费量','吨/人')]),
    ('clima3',1,19,[(7,8,'煤炭开采量','百万吨'),(7,9,'原油开采量','百万桶'),(7,10,'天然气开采量','十亿立方英尺'),(8,11,'铁矿开采量','千吨'),(8,12,'铜矿开采量','千吨'),(8,13,'镍矿开采量','千吨')])]:
    a=tab(k,idx)
    for d,row,n,u in items:
        add(d,k,n,u,'Cuadro '+str(idx)+' · 行 '+str(row),[round(v,4) for v in a[row-1][first-1:first+4]],'DANE 环境经济账户，材料实物贸易按进口减出口，不能等同海关货值差额。矿物以原表计量单位为准。',kind='环境账户，含初值')
for idx,items in [
    (1,[(11,29,'国内生产总值'),(8,17,'制造业'),(11,19,'建筑业'),(11,22,'金融保险业'),(12,21,'信息通信业')]),
    (3,[(9,15,'农林牧渔业'),(9,17,'咖啡种植业'),(9,18,'畜牧业'),(9,20,'渔业与水产养殖'),(8,27,'食品饮料烟草业'),(8,30,'乳制品制造业'),(8,51,'电气电子及光学设备制造业'),(8,53,'汽车及其他运输设备制造业'),(7,58,'电力业'),(1,61,'取水净水供水业'),(1,63,'材料回收业'),(10,73,'运输仓储业'),(10,74,'陆路与管道运输业'),(5,75,'水运业'),(6,76,'航空运输业'),(10,77,'仓储及运输辅助业'),(12,78,'邮政快递业')])]:
    a=tab('gdp',idx)
    for d,row,n in items:
        for prefix,m,end in [('',4,2025),('前三季度',3,2026)]:
            vals={}
            for y in range(2021,end+1):
                off=(3 if idx==1 else 4)+(y-2005)*4
                if str(a[11][off])[:4]!=str(y) or a[12][off]!='I':raise ValueError((idx,y))
                vals[y]=round(sum(a[row-1][off:off+m]),3)
            add(d,'gdp',prefix+n+('实际总量' if row==29 else '实际增加值'),'十亿链式哥伦比亚比索','Cuadro '+str(idx)+' · Datos originales · 行 '+str(row),vals,'2015 年参照的链式物量，未季调季度加总。不同部门链式值不能直接加总。','1 至 9 月' if prefix else '自然年','季度汇总，含初值')
monthly={r[0]:r for r in tab('export3') if isinstance(r[0],date) and 2021<=r[0].year<=2026}
for col,n in [(3,'咖啡'),(6,'煤炭'),(9,'石油及制品'),(12,'镍铁'),(19,'货物合计')]:
    for prefix,m,end in [('',12,2025),('前十个月',10,2026)]:
        for ix,u,suffix in [(col,'百万美元','出口额'),(col+1,'吨','出口量')]:
            if ix==20:continue
            vals={}
            for y in range(2021,end+1):
                nums=[r[ix-1] for dt,r in monthly.items() if dt.year==y and dt.month<=m]
                if len(nums)!=m:raise ValueError((y,col,m))
                vals[y]=round(sum(nums)/(1000 if ix==col else 1),3)
            add(10,'export3',prefix+n+suffix,u,'Tra y Notra · 第 '+str(ix)+' 列月行',vals,'出口货值按 FOB，数量按公吨。仅取分品及总计原始月行。','1 至 10 月' if prefix else '自然年','月度汇总')
ex=tab('export1')[10]
im=tab('import1')[13]
for j,n in [(0,'到岸'),(2,'离岸')]:
    add(10,'import1','货物进口'+n+'货值','百万美元','1980-2026 · Total / '+('FOB' if j else 'CIF'),[round(im[147+4*k+j]/1e6,3) for k in range(5)],'按进口原产国表全国合计。FOB 和 CIF 的差额包含运费、保险等。')
add(10,'export1','海关出口净重','吨','Serie 1970-2026 · Total / Kilos Netos',[round(ex[202+4*k]/1000,3) for k in range(5)],'出口净重由千克换算公吨，与环境账户范围不同。')
totals=next(s for s in series if s['name']=='货物合计出口额')
for k in range(5):
    if abs(ex[203+4*k]/1e6-totals['values'][str(k+2021)])>.02:raise ValueError(('exports',k))


src('mode','哥伦比亚交通部','Plan Integral de Gestión del Cambio Climático Sector Transporte · PIGCCS Transporte','https://mintransporte.gov.co/info/mintransporte/media/anexos/tA1h2KJs.pdf','含 2024 年数据版本')
for d,n,l,v,w in [
    (3,'铁路','Ferroviario',[31.86,30.80,31.13,32.43],[.11,.46,.49,.59]),
    (4,'公路','Carretero',[123.71,135.63,135.97,145.05],[50.30,82.72,89.40,80.66]),
    (5,'内河','Fluvial',[4.80,5.30,5.27,4.30],[2.40,2.88,3.05,3.49]),
    (6,'航空','Aéreo',[.16,.15,.13,.14],[32.63,52.60,53.55,60.91]),
    (5,'沿海内贸','Cabotaje',[7.04,7.59,10.85,6.73],None)]:
    add(d,'mode','交通部分方式统计·'+n+'货运量','百万吨','页 15 图 2 · '+l,v,'交通部汇编的国内货物运输量，跨方式转运时可重复计重。',kind='图示约数')
    if w:add(d,'mode','交通部分方式统计·'+n+'客运量','百万人次','页 15 图 3 · '+l,w,'各方式业务范围不同。航空栏目与民航起讫点统计有差别，未拼接。',kind='图示约数')
src('truck','哥伦比亚交通部','Colombia movilizó más de 151 millones de toneladas de carga en 2025 y creció 3,7%','https://mintransporte.gov.co/publicaciones/12268/mintransporte-colombia-movilizo-mas-de-151-millones-de-toneladas-de-carga-en-2025-y-crecio-37/','2026-02-12')
add(4,'truck','全国货运派车登记运输量增速','%','RNDC · resumen 2025',{2025:3.7},'公路货运派车登记 RNDC 汇总，交通部同时报告超过 1.51 亿吨。')
src('oldports','哥伦比亚运输监管局','Histórico movimiento de carga 2017–2024','https://www.supertransporte.gov.co/documentos/2025/noviembre/Puertos_12/Historico_2017-2024.xlsx','2025-02-26 数据快照','oldports.xlsx')
src('ports','哥伦比亚运输监管局','Boletín Estadístico Tráfico Portuario en Colombia · enero–diciembre 2025','https://www.supertransporte.gov.co/documentos/2026/Febrero/Puertos_25/BOLETIN_TRAFICO_ANUAL_Rev_DELEG_250226_ok.pdf','2026-02','ports.pdf')
src('ports26','哥伦比亚运输监管局','Boletín Estadístico Tráfico Portuario en Colombia · enero–junio 2026','https://www.supertransporte.gov.co/documentos/2026/Agosto/DelegadaPuertos_31/BOLETIN_ESTADISTICO_TRAFICO_PORTUARIO_EN_COLOMBIA_I_SEMESTRE_2026.pdf','2026-08','ports26.pdf')
a=tab('oldports')[15]
vals=[round(sum(a[17+4*j:21+4*j])/1e6,1) for j in range(4)]
add(5,'ports','全国港区货物吞吐量','百万吨','PDF 页 4 §1.1',vals+[174.2],'历史表按四季度汇总至百万吨一位小数，后续公报可修订。包含多种货流。',refs={y:dict(source='oldports',locator='Tabla histórica · 行 16 TOTAL，四季度累计') for y in range(2021,2025)})
add(5,'ports26','上半年全国港区货物吞吐量','百万吨','PDF 页 4 §1.1',{2026:88.2},'仅上半年，不外推下半年。','1 至 6 月')
for n,v,w in [('集装箱',50.4,26.1),('散装煤炭',49.7,25.5),('普通货物',4.8,2.1)]:
    for k,y,x,p in [('ports',2025,v,''),('ports26',2026,w,'上半年')]:
        add(5,k,p+'港区'+n+'货重','百万吨','PDF 页 8 §1.4',{y:x},'按货物重量计。仅列所选类别，不能相加为全港总额。','1 至 6 月' if p else '自然年')
src('air','哥伦比亚国家职业培训局（SENA）转引民航局','Total de pasajeros aéreos en Colombia (2022–2025)','https://community.secop.gov.co/Public/Archive/RetrieveFile/Index?DocUniqueIdentifier=&DocumentId=892297242&InCommunity=False&InPaymentGateway=False','2025 年数据表，2026 年查阅')
add(6,'air','民航起讫点客运量','人次','页 10 · Total pasajeros',[48072802,49463122,56575554,57520767],'按航空公司报告的起讫点数据，含国内和国际，保留暂定值。',start=2022,kind='转引民航统计')
for n,v in [('国内',32864282),('国际',24656485)]:
    add(6,'air','民航起讫点客运量·'+n,'人次','页 10 · vuelos nacionales / rutas internacionales',{2025:v},'按航空公司报告的起讫点数据。',kind='转引民航统计')
src('apc','哥伦比亚总统国际合作署（APC-Colombia）','Informe de Gestión Consolidado 2025','https://www.apccolombia.gov.co/sites/default/files/2026-01/Informe_de%20_Gestio%CC%81n_Consolidado_2025%20APC-Colombia%20V1.pdf','2026-01','apc.pdf')
for n,unit,v in [('登记国际无偿合作资源','百万美元',[2016.3,1283.6,1003.8,781.2]),('国际合作登记项目数','项',[775,505,543,628])]:
    add(15,'apc',n,unit,'页 2 图 1 · Histórico de recursos',v,'APC 记录的技术与资金合作项目，登记金额不能当作当年财政实际到账。',start=2022)
src('iota','哥伦比亚总统府，转引 Findeter 进度','En 97% avanza reconstrucción de viviendas afectadas por el huracán Iota','https://petro.presidencia.gov.co/prensa/Paginas/En-97-avanza-reconstruccion-de-viviendas-afectadas-por-el-huracan-Iota-221213.aspx','2022-12-13')
for n,v in [('负责住房总数',1831),('已实施干预住房',1784),('其中已修复住房',765)]:
    add(14,'iota','飓风伊奥塔后 Findeter '+n,'套','正文 · viviendas intervenidas',{2022:v},'限定于机构在灾区两岛承担的住房项目，分项标题和正文存在出入，按正文区分干预与交付。','截至 12 月 13 日','项目进展')
src('quakes','哥伦比亚住房、城市和领土部','De la emergencia a las llaves en cuatro meses','https://minvivienda.gov.co/sala-de-prensa/de-la-emergencia-las-llaves-en-cuatro-meses-la-reconstruccion-ya-tiene-reglas-programas-y-familias-estrenando-casa','2026-12-10')
src('min','哥伦比亚信息技术和通信部','Boletín trimestral del sector TIC · cuarto trimestre de 2025','https://colombiatic.mintic.gov.co/679/articles-437023_archivo_pdf.pdf','2026-03 数据版')
for n,v in [('光纤',5.9),('有线电缆',3.9)]:
    add(12,'min','固定互联网接入·'+n,'百万个','PDF 页 16 · tecnologías de acceso fijo',{2025:v},'运营商报告的接入数量，非独立用户数。','第四季度末','公报约数')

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

grains('Colombia',{'Wheat':'小麦','Corn':'玉米','Rice, Milled':'稻米','Barley':'大麦'})
finish()
