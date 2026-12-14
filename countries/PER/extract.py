"""Recreate the compact factual input from verified figures and national INEI workbooks."""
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
sys.path.insert(0,str(ROOT.parent.parent/'.deps'))
import openpyxl
book_urls={
    'inei9':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/proy_02_4.xlsx',
    'inei14':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/e-vitales-01_-2024.xlsx',
    'inei17':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/e-vitales-04_-2024.xlsx',
    'inei18':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/e-vitales-05_-2024_2.xlsx',
    'nat3':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/4_pbi_tip_gasto_kte_1950-2025_1.xlsx',
    'nat7':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/8_pbi_act_econ_n54_kte_2007-2025_1.xlsx',
    'sec30':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/iet020602.xlsx',
    'sec46':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/ieit020807.xlsx',
    'agr2':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/iet-020203_1.xlsx',
    'tic6':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/c7_1_2.xlsx',
    'tic7':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/c8_1_1.xlsx',
    'ext1':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/cap27002_7.xlsx',
    'ext3':'https://www.inei.gob.pe/media/MenuRecursivo/indices_tematicos/cap27004_7.xlsx',
}
def book(k,title,version):
    src(k,'秘鲁国家统计与信息局（INEI）',title,book_urls[k],version,k+'.xlsx',
        '注明 INEI、原统计机构及表名，只摘取全国或城乡合计事实，不附工作簿。')
    f=openpyxl.load_workbook(CACHE/(k+'.xlsx'),read_only=True,data_only=True)
    rows=list(f.worksheets[0].values)
    f.close()
    return rows

def vec(row,i,n=5):
    return [round(a,3) for a in row[i-1:i+n-1]]
a=book('inei9','Población al 30 de junio por sexo y grupo de edad','2000–2026 年中推计表')
for label,r,s in [('总人口',7,7),('男性人口',26,26),('女性人口',45,45),('0至14岁人口',8,10),('15至64岁人口',11,20),('65岁及以上人口',21,24)]:
    add(2,'inei9','年中推计'+label,'人',f'H{r}:M{s}',[sum(a[j-1][i] for j in range(r,s+1)) for i in range(7,13)],
        'INEI 既有推计序列，沿用原表年龄分组求和；2025 年普查单独列示。','6 月 30 日','人口推计')
for k,t,n,r in [('inei14','Nacimientos registrados','出生登记',7),('inei17','Defunciones inscritas','死亡登记',6),('inei18','Matrimonios inscritos','结婚登记',6)]:
    a=book(k,t,'2015–2024 登记汇总')
    add(2,k,n,'件',f'H{r}:K{r}',vec(a[r-1],8,4),'原表按登记口径全国合计，登记时点可能晚于事件发生。')
src('census','INEI','Censos Nacionales 2025 · Resultados','https://censos2025.inei.gob.pe/','2025 年普查结果页，2026-12 查阅')
for n,u,t,v in [('普查总人口','人','Población total',34157732),('普查实际登记人口','人','Población censada',32706028),('普查漏登估计人口','人','Población omitida',1451704),('普查登记私人住宅','套','Viviendas particulares censadas',13762606),('普查登记家庭户','户','Hogares censados',10570171)]:
    add(2,'census',n,u,t,{2025:v},'普查结果页。总人口由实际登记与推算漏登两部分组成，住宅数和家庭户数分别计数。','普查时点','普查结果')
a=book('nat3','Producto bruto interno por tipo de gasto · precios de 2007','1950–2025 表')
b=book('nat7','Producto bruto interno según actividad económica · nivel 54','2007–2025 表')
note='按 2007 年价格，2025 年为估计值，近期数据可能修订。'
for i,n in enumerate(['实际国内生产总值','私人最终消费','政府消费','资本形成总额','货物和服务出口','货物和服务进口'],1):
    vals=[r[i] for r in a[77:82]]
    if i==1 and vals!=vec(b[5],18):raise ValueError('GDP mismatch')
    add(11,'nat3',n,'百万索尔',chr(65+i)+'78:'+chr(65+i)+'82',vals,note+'进口按正值列报，计算国内生产总值时扣除。')
for r,d,n in [(10,11,'全行业'),(11,9,'农牧狩猎及林业'),(12,9,'捕捞与水产养殖'),(16,8,'制造业'),(17,8,'肉类加工保藏'),
              (19,8,'鱼粉鱼油生产'),(20,8,'果蔬加工保藏'),(22,8,'乳制品制造'),(23,8,'碾磨、面食、烘焙等'),(24,8,'制糖精炼'),
              (28,8,'纺织'),(29,8,'服装'),(31,8,'木材及木制品'),(32,8,'纸及纸制品'),(34,8,'炼油'),(40,8,'基础钢铁'),
              (44,8,'机械设备制造'),(46,8,'家具制造'),(48,7,'电力、燃气和供水'),(49,8,'建筑业'),(51,11,'运输、仓储、邮政和快递'),
              (52,11,'住宿和餐饮'),(54,12,'电信业'),(55,12,'其他信息通信服务'),(58,11,'保险和养老金服务'),(62,11,'旅行社及旅游运营')]:
    add(d,'nat7',n+'实际增加值','百万索尔',f'R{r}:V{r}',vec(b[r-1],18),note+'选取部分行业及其子项，层级重叠。')
for key,label,rows in [
 ('tic6','家庭互联网接入率',[8,11,12]),('tic7','6岁及以上人口互联网使用率',[9,12,13])]:
    a=book(key,label,'2014–2024 表')
    for r,scope in zip(rows,['全国','城镇','乡村']):
        add(12,key,scope+label,'%',f'L{r}:O{r}',vec(a[r-1],12,4),'按所列地区的相应家庭或个人总数计算，个人可在家庭以外使用互联网。')
for key,col,entries in [
 ('ext1',11,[(5,'经常项目差额'),(6,'货物贸易差额'),(7,'货物离岸出口额'),(8,'货物离岸进口额'),(9,'服务贸易差额'),(10,'服务出口额'),(11,'服务进口额'),(12,'初次收入净额'),(15,'二次收入净额'),(16,'境外汇入侨汇')]),
 ('ext3',21,[(6,'传统产品'),(7,'传统渔产品'),(14,'传统农产品'),(21,'咖啡'),(25,'矿产品'),(26,'铜'),(35,'黄金'),(44,'锌'),(51,'石油与天然气'),(58,'非传统产品')])]:
    a=book(key,('27.2 Balanza de pagos' if key=='ext1' else '27.4 Exportación FOB por producto'),'2020–2024 表')
    for r,n in entries:
        add(10,key,n+('离岸出口额' if key=='ext3' else ''),'百万美元',f'第 {r} 行，2021–24 年列',vec(a[r-1],col,4),
            '国际收支统计，按当期美元计，进口以正值列报。分商品类别有包含关系，近期值为暂定。')

src('cropunit','INEI','Producción nacional · Diciembre 2025, anexo 1','https://www.inei.gob.pe/media/MenuRecursivo/boletines/02-informe-tecnico-produccion-nacional-diciembre-2025.pdf','2025-12 生产指标，附表 1')
for k,d,title,components,base,note in [
 ('sec30',7,'2.6.02 Producción de energía eléctrica',[(2,'总发电量'),(3,'公共供电发电量'),(4,'公共供电水力发电量'),(5,'公共供电火力发电量'),(6,'公共供电风力发电量'),(7,'公共供电太阳能发电量'),(9,'自备发电量'),(10,'自备水力发电量'),(11,'自备火力发电量'),(12,'自备其他发电量')],216,
        '能源矿业部。按发电用途统计，公共供电与自备发电分列。'),
 ('sec46',4,'2.8.07 Inmatriculación de vehículos',[(6,'车辆首次登记总数'),(7,'轻型车首次登记'),(8,'轿车首次登记'),(9,'运动型及越野车首次登记'),(11,'皮卡及厢式车首次登记'),(13,'重型车首次登记'),(14,'货车首次登记'),(15,'小巴及客车首次登记'),(16,'牵引车首次登记'),(17,'二三轮车首次登记'),(18,'两轮摩托车首次登记'),(19,'三轮摩托车首次登记')],119,
        '首次注册车辆，按原表轻型、重型及二三轮等分类。只反映新增登记。'),
 ('agr2',9,'2.2.03 Volumen mensual de la producción agropecuaria',[(8,'甘蔗'),(9,'咖啡'),(11,'葡萄'),(14,'带壳稻谷'),(15,'硬粒黄玉米'),(16,'淀粉玉米'),(18,'大麦'),(20,'马铃薯'),(21,'木薯'),(22,'甘薯'),(50,'蛋类'),(51,'鲜奶')],223,
        '按农产品月度实物产量汇总，稻谷按未碾磨口径。单位另与《全国生产》月报附表 1 核对。')]:
    a=book(k,title,'月度表，截至 2026-06')
    for months,years,suffix,p in [(12,5,'','自然年'),(6,6,'（上半年）','1 至 6 月')]:
        for j,n in components:
            vals=[]
            for z in range(years):
                i=base-1+13*z
                if d==7:
                    if int(a[i-1][0])!=2021+z:raise ValueError(k)
                    data=[r[j-1] for r in a[i:i+months]]
                else:
                    if int(str(a[2][i]).strip()[:4])!=2021+z:raise ValueError(k)
                    data=a[j-1][i:i+months]
                if len(data)!=months:raise ValueError((n,z))
                vals.append(round(sum(data),3))
            loc=(f'第 {j} 列' if d==7 else f'第 {j} 行')+f'，每年首 {months} 个月'
            add(d,k,n+('产量' if d==9 else '')+suffix,{7:'吉瓦时',4:'辆',9:'千吨'}[d],loc,vals,note+'逐月求和，近期数可能修订。',p,'按月汇总')

src('fisc','秘鲁经济财政部（MEF）','Cuenta General de la República 2025','https://www.mef.gob.pe/contenidos/conta_publ/Cuenta_General_Republica_2025.pdf','2025 年国家总决算')
for d,c,n,v in [
    (11,'合计','总支出',[206889,218831,228783,250407,261279]),
    (13,702,'防务职能支出',[6699,6760,10320,10829,9483]),
    (1,705,'环境保护支出',[3817,4305,4743,5264,5637]),
    (14,706,'住房和社区服务支出',[8752,8475,9326,8958,10246]),
    (14,707,'卫生支出',[43535,42698,41003,44902,47695]),
    (14,709,'教育支出',[34617,37123,42972,47834,49830]),
    (14,710,'社会保护支出',[30381,24993,26504,26749,28740])]:
    add(d,'fisc','一般政府'+n,'百万索尔','第 100 页 · Erogaciones por funciones · CFG '+str(c),v,
        '一般政府按职能分类的当期金额，反映支出记录。未按价格或人口变动调整。')

for k,t,url,fn in [
    ('r22','2023-02','https://www.ositran.gob.pe/anterior/wp-content/uploads/2023/03/boletin-estadistico-feb-2023.pdf','rail2022.pdf'),
    ('r23','2024-02','https://www.ositran.gob.pe/anterior/wp-content/uploads/2024/03/boletin-estadistico-febrero-2024.pdf','rail2023.pdf'),
    ('r24','2025-02','https://www.ositran.gob.pe/anterior/wp-content/uploads/2025/03/boletin-estadistico-febrero-2025.pdf','rail2024.pdf'),
    ('r25','2026-02','https://www.ositran.gob.pe/anterior/wp-content/uploads/2026/02/boletin-estadistico-febrero-2026.pdf','rail2025.pdf'),
    ('r26','2026-08','https://www.ositran.gob.pe/anterior/wp-content/uploads/2026/08/Boletin-GRE_-Agosto_2026-1.pdf','rail26.pdf')]:
    src(k,'秘鲁公共交通基础设施监管机构（Ositrán）','Boletín Estadístico · '+t,url,t+' 期',fn)
for d,n,u,old,table,ann,half in [
    (3,'受监管区域铁路客运量','人次',13,11,[1262864,2233120,2031209,3136583,3458646],[1571304,1486683]),
    (3,'受监管区域铁路货运量','吨',13,11,[5622195,5411268,5514371,5518866,5441601],[2709289,2650059]),
    (4,'特许经营公路通行量','车次',6,5,[82801000,84377190,75266219,80641524,89139452],[42893578,48088366]),
    (5,'受监管港口集装箱吞吐量','标准箱',15,9,[2781276,2747444,3102730,3017132,3324543],[1766007,1759181]),
    (5,'受监管港口货物吞吐量','吨',15,10,[55347000,53559227,55137063,58148715,59447195],[32138182,31659405]),
    (6,'受监管机场旅客吞吐量','人次',1,1,[19100819,31510747,35675994,40938673,42968833],[20801340,21072526]),
    (6,'受监管机场货物吞吐量','吨',1,2,[242034,244008,240314,255750,296109],[139338,146051])]:
    loc=f'Cuadro {table} · Enero–Diciembre'
    older=dict(source='r22',locator=f'Cuadro {old} · Enero–Diciembre')
    note='按当期监管统计范围汇总。覆盖面及数据修订可能变动。'+{
        3:'区域铁路，不含城市地铁。',4:'同一车辆可以多次计入。',5:'不覆盖所有公用与专用码头。',6:'与全国民航统计覆盖范围有别。'}[d]
    add(d,'r25',n,u,loc,ann,note+('2021 年原表以千为单位，乘千还原。' if table in (5,10) else ''),
        refs={2021:older,2022:older if d==6 else 'r23',2023:'r24' if d==6 else 'r23'})
    add(d,'r26',n+'（上半年）',u,f'Cuadro {table} · Enero–Junio',half,note,'1 至 6 月',start=2025)
src('road','秘鲁道路运输监管局（SUTRAN）','Transporte terrestre de ámbito nacional en 2024','https://www.gob.pe/institucion/sutran/noticias/1087273-sutran-mtc-transporte-terrestre-movilizo-mas-de-96-millones-de-pasajeros-a-nivel-nacional-en-2024','2025-01-07')
add(4,'road','全国性公路客运服务客流','人次','正文首段',{2024:96405120},'全国性道路运输服务口径，未合并城市公共汽车。')
src('port','秘鲁国家港务局（APN）','Ranking Portuario Nacional 2025 · 总量摘要','https://www.gob.pe/institucion/apn/noticias/1359228-mas-de-132-millones-de-toneladas-movilizadas-en-el-2025-apn-presenta-el-ranking-portuario-nacional','2026-02-26')
src('air','秘鲁机场与民航公司（CORPAC）','Tráfico aéreo del Perú en 2025','https://www.gob.pe/institucion/corpac/noticias/1361308-corpac-confirma-que-el-peru-batio-record-en-numero-de-pasajeros-que-viajaron-por-via-aerea-en-el-2025','2026-03-04')
for n,v in [('合计',[42.4,44.7]),('国内航班',[31.1,32.6]),('国际航班',[11.3,12.1])]:
    add(6,'air','民航旅客吞吐量'+n,'百万人次','正文第 1 至 2 段',v,'全国民航统计，按公布精度列示。机场旅客人次可重复。',start=2024)
src('fiber','秘鲁电信监管机构（OSIPTEL）','Fibra óptica en el mercado de internet fijo','https://www.osiptel.gob.pe/portal-del-usuario/noticias/fibra-optica-se-consolida-como-el-motor-del-internet-fijo-en-el-peru-y-alcanza-el-83-25-del-total-de-conexiones/','2026-10-15')
for n,v in [('光纤固定互联网连接',{2025:3.32,2026:3.41}),('固定互联网连接总数',{2026:4.10}),('光纤占固定互联网连接比重',{2026:83.25})]:
    add(12,'fiber',n,'%' if '比重' in n else '百万条','PUNKU · 2026 年二季度末正文第 1 至 2 段',v,'按连接计，可能一户多线或非家庭用户。原始占比采用未取整连接数。','6 月末')
src('aid','秘鲁国际合作署（APCI）','Situación y tendencias de la cooperación técnica internacional en el Perú 2024','https://cdn.www.gob.pe/uploads/document/file/9972750/8133991-situacion-y-tendencias-de-la-cooperacion-tecnica-internacional-en-el-peru-2024.pdf','2024 年报告')
for n,u,v in [('境内执行国际技术合作额','百万美元',495),('技术合作官方来源占比','%',72),('技术合作非政府来源占比','%',28)]:
    add(15,'aid',n,u,'第 21 页，2.1 节及图 1',{2024:v},'APCI 按当年在境内执行的国际技术合作统计。口径含非政府资源。')
src('rent','秘鲁住房、建设与卫生部（MVCS）','Bonos de alquiler para familias damnificadas por lluvias','https://www.gob.pe/institucion/vivienda/noticias/1382834-170-familias-damnificadas-por-lluvias-durante-el-2026-fueron-habilitadas-para-recibir-bonos-de-alquiler-del-ministerio-de-vivienda','2026-04-23')
src('home','秘鲁住房、建设与卫生部（MVCS）','Módulos temporales tras el sismo en Junín','https://www.gob.pe/institucion/vivienda/noticias/1423309-ministerio-de-vivienda-entrega-20-modulos-temporales-de-vivienda-para-damnificados-de-junin','2026-07-26')
for n,v in [('取得应急租金补助资格的家庭',170),('已开始领取应急租金补助的家庭',69)]:
    add(14,'rent',n,'户','正文首两段',{2026:v},'该轮强降雨受灾家庭，限 2 至 3 月三批申请。','截至 4 月 23 日','行政记录')
add(14,'home','胡宁震后该批临时住房交付量','套','正文首段',{2026:20},'7 月 18 日地震后住房部通报的本批交付，不代表全年重建。','7 月 26 日通报','行政记录')

src('ice','秘鲁国家冰川与山地生态系统研究所（INAIGEM）','Inventario Nacional de Glaciares y Lagunas de Origen Glaciar 2023','https://repositorio.inaigem.gob.pe/items/7029db53-5118-4e93-8b2a-71e6e26db5f6','2023 年清查报告')
def finish():
    data=json.dumps(dict(sources=sources,series=series),ensure_ascii=False,indent=2)+'\n'
    path=ROOT/'facts.json'
    if path.is_file() and path.read_bytes()!=data.encode():
        raise ValueError('Facts differ. Review input vintage before replacing the prior snapshot.')
    path.write_bytes(data.encode())
    print(len(sources),len(series),sum(len(s['values']) for s in series))

finish()
