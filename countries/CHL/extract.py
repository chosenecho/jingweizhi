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

from datetime import date
import sys,re
sys.path.insert(0,str(ROOT.parent.parent/'.deps'))
import fitz,openpyxl
def xlsx(k,sheet,n=17):
    book=openpyxl.load_workbook(CACHE/(k+'.xlsx'),read_only=True,data_only=True)
    data=list(book.worksheets[sheet].iter_rows(max_col=n,values_only=True))
    book.close()
    return data
def page(k,i):
    with fitz.open(CACHE/(k+'.pdf')) as f:return ' '.join(f[i-1].get_text().split())
ine='智利国家统计局（INE）'
for k,t,url,dt in [
    ('mo','Transporte de pasajeros y carga en ferrocarriles','https://www.ine.gob.cl/docs/default-source/transporte-y-comunicaciones/cuadros-estadisticos/ferrocarriles/ferrocarriles-mensual/transporte-de-pasajeros-y-carga-en-ferrocarriles.xlsx?sfvrsn=7f21dc13_202','2026-10 月度版'),
    ('metro','Transporte de pasajeros en Metro','https://www.ine.gob.cl/docs/default-source/transporte-y-comunicaciones/cuadros-estadisticos/metro/transporte-metro-2019.xlsx?sfvrsn=913cfd27_191','2026-10 月度版'),
    ('toll','Plazas de peaje nacional y pórticos de autopistas urbanas','https://www.ine.gob.cl/docs/default-source/transporte-y-comunicaciones/cuadros-estadisticos/documentos/plazas-de-peaje-nacional-y-p%C3%B3rticos-de-autopistas-urbanas.xlsx?sfvrsn=8db59d31_204','2026-10 月度版'),
    ('trav','Movimiento internacional de pasajeros','https://www.ine.gob.cl/docs/default-source/transporte-y-comunicaciones/cuadros-estadisticos/movimiento-internacional-de-pasajeros/movimiento-internacional-de-pasajeros.xlsx?sfvrsn=cae75862_184','2026-08 月度版'),
    ('pop','Estimaciones y proyecciones de población 1992–2070 · Tabulados','https://www.ine.gob.cl/docs/default-source/proyecciones-de-poblacion/cuadros-estadisticos/proyecci%C3%B3n-base-2024/estimaciones-y-proyecciones-de-poblaci%C3%B3n-1992-2070_base-2024_tabulados.xlsx?sfvrsn=2508a40e_13','2024 普查基准，2026 年版')]:
    src(k,ine,t,url,dt,k+'.xlsx')
def monthly(k,d,indices,last,loc,items,note):
    months={}
    for i in indices:
        for row in xlsx(k,i):
            for col,dt in enumerate(row[:2]):
                if isinstance(dt,date) and 2021<=dt.year<=2026:
                    item=(dt.year,dt.month)
                    if item in months:raise ValueError((k,item))
                    months[item]=row[col+1:]
    for prefix,m,ymax in [('',12,2025),('前十个月' if last==10 else '前八个月',last,2026)]:
        for name,unit,a,b in items:
            vals={}
            for y in range(2021,ymax+1):
                vs=[months[y,mm][a if y<2025 else b] for mm in range(1,m+1)]
                if any(type(v) not in (int,float) for v in vs):raise ValueError((k,name,y,vs))
                vals[y]=sum(vs)
            add(d,k,prefix+name,unit,loc+' · 按日期列后第 '+str(a+1)+(' 列' if a==b else ' 列，2025 起第 '+str(b+1)+' 列'),vals,note,
                '自然年' if not prefix else '1 至 '+str(m)+' 月','月度汇总，含暂定值')
monthly('mo',3,[1,2],10,'Transporte-Ferroviario 及 2010–2024 历史表',[
    ('铁路客运量','人次',0,0),('铁路旅客周转量','人公里',1,1),('铁路货运量','吨',2,2),('铁路货物周转量','吨公里',3,3)],
    '国营及私营铁路。客运周转量不含只登记上车的服务，同一批货物跨企业转运时可能重复计吨。')
monthly('metro',3,[0,1],10,'Metro 及 Mensual_2010-2024',[
    ('圣地亚哥地铁客运量','人次',0,0),('圣地亚哥地铁普通票类客流','人次',1,1),('圣地亚哥地铁学生及合并优惠票客流','人次',2,2)],
    '只计圣地亚哥地铁网络。原学生票项含合并统计的老年优惠票。')
monthly('toll',4,[1,8],10,'CUADRO1 和 CUADRO8',[
    ('城际公路收费通行总量','车次',0,0),('小汽车及轻型货车收费通行量','车次',1,1),('带挂车小汽车及轻型货车通行量','车次',2,2),
    ('双轴卡车及客车收费通行量','车次',3,3),('三轴及以上卡车与客车收费通行量','车次',4,4),('摩托车等收费通行量','车次',6,5)],
    '国营及特许收费站和城际电子收费点的通过次数，排除首都大区城市高速电子收费点。客货大车按轴数合并。')
monthly('trav',15,[0,1],8,'MOV. INT. PASAJEROS 及 Series Historicas 2005–2024',[
    ('国际入境总量','人次',0,0),('外国人入境总量','人次',2,2),('国际出境总量','人次',6,6),('外国人出境总量','人次',8,8)],
    '国际出入境事件计数，含不同旅行方式及身份。同一人可能多次往返，不能视作常住移民。')
p=xlsx('pop',1,80)
for n,rows in [('年中总人口',[9]),('年中男性人口',[113]),('年中女性人口',[217]),('0 至 14 岁人口',range(10,25)),('15 至 64 岁人口',range(25,75)),('65 岁及以上人口',range(75,111))]:
    add(2,'pop',n,'人','Población al 30 de junio · 行 '+str(rows[0])+' 至 '+str(rows[-1]),[sum(p[i-1][list(map(str,p[6])).index(str(y))] for i in rows) for y in range(2021,2027)],'2024 年普查基准，年龄组由单岁数据加总，最新年为推计。','6 月 30 日','官方估计或投影')

src('budget','智利财政部预算局（DIPRES）','Estadísticas de las Finanzas Públicas 2016–2025','https://www.dipres.gob.cl/598/articles-416513_doc_pdf.pdf','2026-05','budget.pdf')
items=[(11,7,'总支出'),(11,701,'一般公共服务'),(15,7012,'对外经济援助'),(12,7014,'基础研究'),(11,7017,'公共债务交易'),(13,702,'国防'),(14,7032,'消防服务'),(11,704,'经济事务'),(9,7042,'农林渔猎'),(7,7043,'燃料与能源'),(8,7044,'采矿制造与建筑'),(10,7045,'运输'),(12,7046,'通信'),(1,705,'环境保护'),(1,7053,'减少污染'),(1,7054,'生物多样性及景观保护'),(2,706,'住房与社区服务'),(14,707,'卫生'),(2,709,'教育'),(14,710,'社会保护'),(2,7102,'老年保障')]
for d,code,n in items:
    for pref,start,unit in [('现价',38,'百万智利比索'),('不变价',40,'百万 2025 年智利比索')]:
        if pref=='不变价' and code not in (7,7012,702,7045,705,707,709,710):continue
        num=start+int(706<=code<=710 or code>=7060)
        entry=re.search(r' '+str(code)+r' [^\d]+?((?:[0-9.]+ ){9}[0-9.]+)',page('budget',num))
        if not entry:raise ValueError((pref,code))
        v=[int(x.replace('.','')) for x in entry[1].split()][-5:]
        add(d,'budget',pref+'中央政府'+n,unit,'PDF 页 '+str(num)+' · Gobierno Central Total · '+str(code),v,
            '中央政府合计，按支出职能分类，内含项目不得与上级分类相加。'+('按 2025 年价格。' if pref=='不变价' else '按当年价格。'))
for k,idx,t,url in [('ict',5,'Series conexiones Internet fija','https://www.subtel.gob.cl/wp-content/uploads/2026/12/1_SERIES_CONEXIONES_INTERNET_FIJA_SEP26_091126.xlsx'),
                    ('mob',1,'Series conexiones Internet móvil','https://www.subtel.gob.cl/wp-content/uploads/2026/12/2_SERIES_CONEXIONES_INTERNET_MOVIL_SEP26_091126.xlsx')]:
    src(k,'智利电信副部长办公室（SUBTEL）',t,url,'2026-12，数据至 9 月',k+'.xlsx')
    a=xlsx(k,idx)
    sep=[r for r in a if r[2]=='Sep'][-6:]
    cols={'ict':[(3,'固定互联网接入'),(4,'ADSL 接入'),(5,'有线电视网宽带接入'),(7,'光纤接入')],'mob':[(3,'2G 移动接入'),(4,'3G 移动接入'),(5,'4G 移动接入'),(7,'移动互联网接入')]}
    for col,n in cols[k]:
        add(12,k,n,'个',('7.7.CO_TEC_FIJAS' if k=='ict' else '8.1.CO_TEC_MOVIL')+' · Sep 列序 '+str(col+1),[r[col] for r in sep],'每年 9 月末连接数，按连接而非独立自然人计。','9 月末')
    if k=='mob':add(12,k,'5G 移动接入','个','8.1.CO_TEC_MOVIL · Sep / G',[r[6] for r in sep[1:]],'每年 9 月末连接数，不以缺报代替零值。','9 月末',start=2022)


src('mar','智利海事主管部门 DIRECTEMAR','Boletín Estadístico Marítimo 2025','https://www.directemar.cl/directemar/site/docs/20250626/20250626151340/bem2025_baja.pdf','2025 年版','sea.pdf')
add(5,'mar','港口外贸货物吞吐量','吨','PDF 页 49 图 12 · COMEX',[115802102,125423615,108633006,112803391],'进出口货物合计，不含沿海内贸及国际转运。')
for n,v in [('出口',63567013),('进口',49236378),('国际过境',9049797)]:
    add(5,'mar','全国港口'+n+'货物量','吨','页 49 表 2.10 · TOTAL',{2024:v},'全国港口总计，外贸货物统计来自海关，国际过境量来自港口企业。')
src('log','智利交通和电信部物流观察站','Perspectivas del transporte ferroviario de carga','https://filesprod.observatoriologistico.cl/assets/publicados/advance_charts/perspectivas_transporte_ferroviario/','2025 年数据版')
add(5,'log','以港口为起点或终点的铁路货运量','百万吨','Indicadores generales · Desde y hacia puertos',{2025:14.1},'按铁路区段起点或终点是否为港口界定。','自然年','概数')
src('road','智利国家交通安全委员会（CONASET）','Observatorio de Seguridad Vial','https://www.conaset.cl/programa/observatorio-datos-estadistica/index.html','2025 年度摘要')
for n,v,u in [('道路交通事故',73081,'起'),('道路事故死亡人数',1507,'人')]:
    add(4,'road',n,u,'2025 年全国概要',{2025:v},'交通警务登记，死亡统计按事故发生后 48 小时口径。')
src('clima','智利气象局','Reporte de la Evolución del Clima en Chile 2024','https://climatologia.meteochile.gob.cl/publicaciones/reporteEvolucionClima/reporteEvolucionClima2024.pdf','2024 年度报告')
add(1,'clima','大陆部分年平均降水量','毫米','页 30 §3.1 图 17a',{2024:622.7},'智利大陆区域统计，基准期为 1961 至 1990 年。')
add(1,'clima','大陆部分年降水量距平百分率','%','页 30 §3.1',{2024:-12},'全年降水量较 1961 至 1990 年平均值偏低，按负号列出。')
src('sen','智利国家电力协调机构','Resumen Ejecutivo de Operación · 31-12-2025','https://www.coordinador.cl/wp-content/uploads/2026/01/Resumen-Ejecutivo-de-Operacion-31-12-2025-V1.pdf','2025-12-31 全年累计版')
for n,l,v in [('统计合计','Total',[86.24,87.38]),('风电','Eólica',[11.15,12.19]),('水电','Hidráulica',[27.09,20.78]),('太阳能','Solar',[18.56,20.74]),('热电','Térmica',[28.36,31.57]),('地热','Geotérmica',[0.31,0.12]),('电池储能放电','Bess',[0.77,1.98])]:
    add(7,'sen','国家电力系统电量·'+n,'太瓦时','页 2 · Generación por Fuente Total del SEN / Acumulado Anual · '+l,v,'SEN 全年累计。合计含储能放电，不能理解为全部来自一次能源的净发电量。',start=2024)
src('bc','智利中央银行','Boletín Estadístico · 7 de agosto 2026','https://www.bcentral.cl/documents/33528/0/Bolet%C3%ADn%2BEstad%C3%ADstico%2B7%2Bde%2Bagosto%2B2026.pdf/5a604eec-248a-8d23-603f-69c867f2fc46?t=1786116794183','2026-08-07')
src('bc21','智利中央银行','Boletín Estadístico · Cuadro 2.26, 2021–2024','https://www.bcentral.cl/documents/33528/2573800/BE20240423.pdf/2dff3fb2-d5fa-62d8-00f1-947d67085110?t=1713965477936','2021–2024 年度表版本')
for d,n,l,v in [
    (11,'国内生产总值','PIB',[11.3,2.1,0.7,2.8,2.5]),
    (9,'农牧林业','Agropecuario-silvícola',[3.7,-0.4,-0.8,9.3,6.3]),
    (9,'渔业','Pesca',[4.5,1.4,5.2,0.3,15.8]),
    (8,'采矿业','Minería',[-4.5,-7.1,0.8,5.9,-1.3]),
    (8,'铜矿开采','Minería del cobre',[-6.1,-9.2,-3.6,5.8,-2.9]),
    (8,'制造业','Industria manufacturera',[5.7,-2.4,2.9,2.5,3.1]),
    (8,'食品制造业','Alimentos',[-0.3,2,2.9,1.3,6.7]),
    (8,'纺织服装皮革鞋业','Textil, prendas de vestir, cuero y calzado',[20.7,1.4,7.9,-0.6,6]),
    (8,'木材家具业','Maderas y muebles',[2.2,-6.7,-11.1,5.5,0.3]),
    (8,'纸浆造纸与印刷业','Celulosa, papel e imprentas',[0.6,-13,2.3,10.8,1.5]),
    (7,'电力燃气供水与废物管理','Electricidad, gas, agua y gestión de desechos',[0.6,7.5,14.3,7,-2.7]),
    (11,'建筑业','Construcción',[5.7,2.4,1,0.7,0.9]),
    (14,'餐饮住宿业','Restaurantes y hoteles',[35.4,18.5,4.7,1.2,4]),
    (10,'运输业','Transporte',[14.5,10.1,9.7,8.1,3.4]),
    (12,'通信与信息服务业','Comunicaciones y servicios de información',[11,10.4,-0.4,1.2,2.2])]:
    add(d,'bc',n+'实际增速','%','表 2.26 · '+l,v,'按上年价格链式衔接的实际同比。2021 年采用上一版年度表，2022 年起采用 2026 年 8 月刊。',refs={2021:'bc21'})
src('trade','智利国际经济关系副部长办公室（SUBREI）','Informe Comercial · enero–diciembre 2025','https://www.subrei.gob.cl/docs/default-source/estudios-y-documentos/fichas/informe-comercial_enero_diciembre_2025.pdf','2025 年全年版')
add(10,'trade','货物出口额','百万美元','页 13 · Exportaciones de Chile',[94604,98475,92973,99165,107004],'按该年度公报时点列示的现价出口金额。')
for n,l,v in [('铜','Cobre',[49708,55188]),('碳酸锂','Carbonato de litio',[2493,1903]),('纸浆','Celulosa',[3043,2869])]:
    add(10,'trade',n+'出口额','百万美元','页 16 · '+l,v,'按货值计，既受成交价格影响也受数量影响。',start=2024)
src('fire','智利住房和城市规划部（MINVU）','Balance del Plan de Reconstrucción · megaincendio de 2024','https://www.minvu.gob.cl/noticia/ministros-montes-y-toro-encabezan-dialogo-con-dirigencias-de-barrios-afectados-por-megaincendio-de-2024-para-proyectar-desafios-de-la-reconstruccion/','2026-01-31','fire.html')
for n,v,u in [('住房补助已分配家庭',2716,'户'),('完工或已交付住房方案',452,'项'),('在建住房方案',781,'项')]:
    add(14,'fire','瓦尔帕莱索大火重建·'+n,u,'2026 年 1 月进展通报',{2026:v},'区域项目时点快照。进度口径包括在建，不能当作交付率。','截至 1 月','项目披露')

for y,url in [(2021,'https://www.jac.gob.cl/wp-content/uploads/2022/01/INFORME-Diciembre-2021.pdf'),(2022,'https://www.jac.gob.cl/wp-content/uploads/2023/01/INFORME-Diciembre-2022.pdf'),(2023,'https://www.jac.gob.cl/wp-content/uploads/2024/01/INFORME-Diciembre-2023.pdf'),(2024,'https://www.jac.gob.cl/wp-content/uploads/2025/01/202412-Informe.pdf'),(2025,'https://www.jac.gob.cl/wp-content/uploads/2026/01/202512-Informe.pdf')]:
    src('jac'+str(y),'智利民航委员会（JAC）','Informe Mensual de Tráfico Aéreo en Chile · diciembre '+str(y),url,str(y)+' 年 12 月版')
for n,v in [('总计',[11201843,20343476,24925660,28169121,28386490]),('国内',[9114243,13337785,15186047,16350408,16108293]),('国际',[2087600,7005691,9739613,11818713,12278197])]:
    add(6,'jac2025','航空客运量·'+n,'人次','页 1 · Acumulado',v,'按民航委员会十二月报告的年累计运输人次。',refs={y:dict(source='jac'+str(y),locator='enero–diciembre · pasajeros domésticos e internacionales') for y in (2021,2022,2023,2024)})
add(6,'jac2025','航空客运量全年同比','%','页 1 · Transporte de pasajeros',{2025:0.8},'国内与国际航班总计，按报告所列累计同比，未倒算绝对量。')
add(6,'jac2025','十二月航空客运量','人次','页 1 · dic-24 及正文',[2549311,2545841],'十二月单月，与全年累计另列。','12 月','月报',2024)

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

grains('Chile',{'Wheat':'小麦','Corn':'玉米','Rice, Milled':'稻米','Barley':'大麦','Oats':'燕麦'})
finish()
