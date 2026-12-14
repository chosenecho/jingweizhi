"""Recreate the reduced Mexican series. Original press releases stay outside the package."""
import hashlib
import json
import os
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CACHE=Path(os.environ.get('COUNTRY_CACHE_DIR',ROOT/'cache'))
YR='自然年'
YEARS=range(2021,2026)
SICT='Secretaría de Infraestructura, Comunicaciones y Transportes'
DGP='https://micrs.sct.gob.mx/images/DireccionesGrales/DGP/'
INEGI='INEGI · Instituto Nacional de Estadística y Geografía'
BO='https://www.inegi.org.mx/contenidos/saladeprensa/boletines/'
TERMS='只摘录已公开的汇总统计与事实，原表、插图和报告不随包分发。'
def extract():
    sources=[]
    series=[]
    def src(key,org,title,url,date,file=None):
        digest=hashlib.sha256((CACHE/file).read_bytes()).hexdigest() if file else None
        sources.append(dict(id=key,title=title,org=org,url=url,released=date,sha256=digest,terms=TERMS))
    def add(domain,source,name,unit,locator,v,note,period=YR,kind='官方统计'):
        if not isinstance(v,dict):
            if len(v)!=5:
                raise ValueError(name)
            v=dict(zip(YEARS,v))
        series.append(dict(domain=domain,source=source,name=name,unit=unit,locator=locator,
                      values={str(y):n for y,n in v.items()},note=note,period=period,kind=kind))
    src('an',SICT,'Anuario Estadístico SICT 2025',DGP+'PDF/DEC-PDF/Anuario_SICT_2025.pdf','2025 年鉴，2026 年发布')
    src('pe',SICT,'Principales Estadísticas SICT 2025',DGP+'estadistica/Principales-Estadisticas/PE_2025.pdf','2025 统计简报，2026 年发布')
    src('cim',SICT,'CIM-Septiembre 2026 · Movimiento mensual de pasajeros y carga por vía férrea',DGP+'estadistica/Indicador-Mensual/INDI-2026/CIM-Septiembre_2026.pdf','2026-09 期')
    for n,u,v in [
        ('客运量','千人次',[30357,41010,45839,51529,55074]),
        ('旅客周转量','百万人公里',[466,823,1015,1222,1374]),
        ('旅客平均运距','公里',[15,20,22,24,25]),
        ('客车车厢数','辆',[148,148,165,334,425])]:
        add(3,'an','铁路'+n,u,'第82页 · 表2.2.8',v,'国家铁路系统，含市郊铁路。2024 年含修订，2025 年旅客周转量以年鉴为准。客车数包括使用中与检修中的车辆。')
    for n,u,v in [
        ('净货运量','千吨',[129889,128455,131476,132776,128936]),
        ('货物周转量','百万吨公里',[92437,87071,92132,95770,94112]),
        ('货物平均运距','公里',[712,678,701,721,730]),
        ('货车车厢数','辆',[30237,30310,30586,32349,32691])]:
        add(3,'an','铁路'+n,u,'第84页 · 表2.2.11',v,'国家铁路系统，2024 年含修订。货物周转量含联运。货车包括在用及检修车辆。')
    for n,c,u,v in [('客运量','人次','百万人次',51),('货运量','吨','百万吨',99.5)]:
        add(3,'cim','前三季度铁路'+n,u,'第53页 · 表27',{2026:v},'月报公布的当年累计'+c+'，按月公布的数值有舍入。','1至9月')
    for n,u,v in [
        ('全国公路网总长','公里',405091.9),('联邦公路总长','公里',52126.1),
        ('联邦收费公路里程','公里',11561.4),('联邦免费公路里程','公里',40564.7),
        ('公路支线里程','公里',138202.9),('简易道路里程','公里',56780.2)]:
        add(4,'an',n,u,'第25页 · Red Carretera Nacional',{2025:v},'全国公路网 RCN 按路网类别划分。简易道路对应 Brechas。','年度统计')
    add(4,'an','全国公路网铺装率','%','第31页 · 图6',[44,43.9,45.4,45.6,45.9],'铺装路里程占全国公路网里程。','年度统计')
    for n,v in [('总',[161178.5,161053.9,159175.5,157486.1,157982.7]),('铺装',[3445.1,3659,4007.5,4306.1,5554.2]),
                ('砂石路面',[122576.2,122139.2,120076.9,118293.7,116639]),('土路',[35157.2,35255.7,35091.1,34886.3,35789.5])]:
        add(4,'an','农村公路'+n+'里程','公里','第34页 · 表1.1.10',v,'仅 Red Rural 子网。砂石路面对应 Revestida，土路对应 Terracería。','年度统计')
    for n,v in [('客车合计',[160633,167359,176251,186064,193041]),('普通客车',[69330,70056,71562,73453,74390]),
               ('旅游客车',[91303,97303,104689,112611,118651]),('货运车辆合计',[1201053,1253020,1331921,1435884,1514223]),
               ('货运动力车辆',[606090,632252,671002,723462,762821]),('货运拖挂车辆',[594443,620240,660365,711776,750663]),
               ('工业起重车',[520,528,554,646,739])]:
        add(4,'pe','联邦公路运输登记'+n,'辆','第27页 · 表3.1.1',v,'联邦公路运输登记车辆，货运合计包含工业起重车。','12月','2025 年初值')
    for n,u,v in [('客运量','百万人次',[3147,3674,3785,3824,4001]),('旅客周转量','百万人公里',[450376,523962,540437,546138,571505]),
                ('货运量','千吨',[534469,548159,565727,572028,577315]),('货物周转量','百万吨公里',[250350,256388,264850,267754,270377])]:
        add(4,'pe','联邦公路运输'+n,u,'第27页 · 表3.1.2',v,'特指 Autotransporte Federal 统计范围。',YR,'2025 年初值')
    for n,u,v in [('旅客量','千人次',[80003.3,106855.6,118364.1,119507.2,122444.7]),
               ('国内旅客量','千人次',[44362.5,57163.4,63626.6,61533.8,63534.5]),
               ('国际旅客量','千人次',[35640.8,49692.2,54737.4,57973.4,58910.2]),
               ('货运量','千吨',[798.1,808.5,792.9,785.2,785.8]),('国内货运量','千吨',[113.8,127.7,122,122.6,124.3]),
               ('国际货运量','千吨',[684.3,680.9,670.9,662.7,661.4])]:
        add(6,'pe','定期航班'+n,u,'第31页 · 表3.3.4',v,'AFAC 定期航空业务，按航空公司承运量统计，2022 年货运含修订。',YR,'2025 年初值')
    add(6,'pe','全国机场旅客吞吐量','千人次','第33页 · 表3.3.7 Total',[127836.4,167213.1,186603.4,186460.1,191245.3],
        '机场端统计，国内旅程可能在两端分别计数。2022、2023 年含修订。',YR,'2025 年初值')
    add(6,'pe','全国机场起降架次','架次','第33页 · 表3.3.8 Total',[1672523,1877743,1919644,1874026,1909223],
        '机场端运营总量，2022、2023 年含修订。',YR,'2025 年初值')

    add(3,'an','铁路轨道总长','公里','第79页 · Vías férreas existentes',[26914,26914,27732,28864,29042],
        '含主要、次要与专用轨道。各项分别取整，未按复线去重。','年度统计')
    gob='https://www.gob.mx/cms/uploads/attachment/file/'
    # Waterborne cargo. Keep the yearbook's annual results and label the provisional release.
    port='Unidad de Puertos y Marina Mercante · Dirección General de Puertos'
    src('hist',port,'Anuario Estadístico del Movimiento Portuario 2024 · series históricas por tipo de carga',
        gob+'1045017/NCNC08-24.pdf','2024 年鉴，2025-12 版','histport.pdf')
    for sid,key,path,period in [('dec','decport','1048960/12_DICIEMBRE_25.pdf','2025-12'),
                                ('oct','octport','1116939/10_OCT_26.pdf','2026-10')]:
        src(sid,port,'Informe estadístico mensual · movimiento de carga, buques y pasajeros en los puertos de México · '+period,
            gob+path,period+' 期',key+'.pdf')
    note='按港口装卸记吨数，沿海内贸可能在两端登记。2021 至 2024 年沿用 2024 年鉴，2025 年取当年 12 月月报累计。'
    for n,loc,v in [('货物吞吐量','TOTAL',[286802011,287690869,295329671,273442620,248665294]),
                   ('远洋货物吞吐量','ALTURA',[234740109,233434474,239446437,223475547,196764592]),
                   ('沿海内贸货物吞吐量','CABOTAJE',[52061902,54256395,55883234,49967073,51900702])]:
        add(5,'hist','全国港口'+n,'吨','第2页 · '+loc,v,note)
        series[-1]['refs']={'2025':dict(source='dec',locator='第4页 · '+loc,kind='月报初值')}
    for n,loc,x,y in [('货物','TOTAL',209048769,206202883),('远洋货物','ALTURA',165617668,160424448),
                    ('沿海内贸货物','CABOTAJE',43431101,45778435),('普通杂货','CARGA GENERAL',25163600,24776389),
                    ('集装箱货物','CARGA CONTENERIZADA',48967620,50426120),('农业散货','GRANEL AGRICOLA',15716966,16221854),
                    ('矿物散货','GRANEL MINERAL',35396083,37477407),('石油及衍生品','PETROLEO Y DERIVADOS',74600797,68692750),
                    ('其他液体','OTROS FLUIDOS',9203703,8608363)]:
        add(5,'oct','前十个月港口'+n+'吞吐量','吨','第4页 · '+loc,{2025:x,2026:y},'使用同一份月报的本期和上年同期数。','1至10月','月报初值')
    import fitz
    def page(file,p):
        with fitz.open(CACHE/(file+'.pdf')) as f:
            return re.sub(r'\s+',' ',f[p-1].get_text().replace(',','').replace('−','-').replace('–','-'))
    # The early annual releases cover a calendar year, even when published the following year.
    rev={}
    def ingest(group,name,spec):
        records={}
        for y,(key,tail,p,date) in enumerate(spec,2021):
            sid=group+str(y)
            src(sid,INEGI,name+' · '+str(y)+(' 年度数据' if y<2026 else ' 年内数据'),BO+tail+'.pdf',date,key+'.pdf')
            records[y]=page(key,p)
            rev[group,y]=sid,p
        return records
    def publish(d,group,name,unit,loc,values,note,p=YR,kind='年度首次发布'):
        yr=max(values)
        def citation(y):
            sid,pg=rev[group,y]
            return dict(source=sid,locator=f'第{pg}页 · {loc}')
        c=citation(yr)
        add(d,c['source'],name,unit,c['locator'],values,note,p,kind)
        if len(values)>1:
            series[-1]['refs']={str(y):citation(y) for y in values if y!=yr}
    t=ingest('t','Balanza Comercial de Mercancías de México · información oportuna',[
        ('balcom_o2022','2022/balcom_o/balcom_o2022_01',2,'2022-01-27'),
        ('balcom_o2023','2023/balcom_o/balcom_o2023_01',2,'2023-01-27'),
        ('balcom_o2024','2024/balcom_o/balcom_o2024_01',2,'2024-01-26'),
        ('balcom_o2025','2025/comext_o/balcom_o2025_01',1,'2025-01-27'),
        ('balcom_o2026','2026/comext_o/balcom_o2026_01',1,'2026-01-27'),
        ('balcom_op','2026/comext_o/balcom_o2026_11',1,'2026-11-27')])
    trade=[('商品出口额','Exportaciones totales'),('石油类商品出口额','Petroleras'),('非石油商品出口额','No petroleras'),
           ('农牧产品出口额','Agropecuarias'),('采掘产品出口额','Extractivas'),('制造品出口额','Manufactureras'),
           ('汽车类产品出口额','Automotr'),('商品进口额','Importaciones totales'),('消费品进口额','Bienes de consumo'),
           ('中间品进口额','Bienes intermedios'),('资本品进口额','Bienes de capital'),('商品贸易差额','Saldo de la balanza comercial')]
    def amount(row,label):
        n=r'(-? ?\d+(?: \d{3})*\.\d+)'
        hit=re.search(label+r'\w*\s+'+n+r'\s+(?:-?\s?\d+\.\d+|[A-Z.]+)\s+'+n,row,re.I)
        if not hit:
            raise ValueError((label,row[row.lower().find(label.lower()):][:180]))
        return float(hit[2].replace(' ',''))
    for n,label in trade:
        note='墨西哥商品贸易初报，金额为当期美元。各年取当年 12 月初报累计，后续会修订。'
        publish(10,'t',n,'百万美元',label,{y:amount(t[y],label) for y in YEARS},note)
        publish(10,'t','前十个月'+n,'百万美元',label,{2026:amount(t[2026],label)},'按初报年内累计值。','1至10月','月报初值')
    a=ingest('i','Indicador Mensual de la Actividad Industrial',[
        ('imai2022','2022/imai/imai2022_02',7,'2022-02-11'),
        ('imai2023','2023/imai/imai2022_02',6,'2023-02-10'),
        ('imai2024','2024/imai/imai2024_02',6,'2024-02-09'),
        ('imai2025','2025/imai/imai2025_02',4,'2025-02-11'),
        ('imai2026','2026/imai/imai2026_02',4,'2026-02-11'),
        ('imaip','2026/imai/imai2026_12',4,'2026-12-11')])
    def rate(row,label,count):
        hit=re.search(r'\b'+label+r'\s+[^0-9]*?'+(r'\s*(-?\d+\.\d+)'*count),row,re.I)
        if not hit: raise ValueError((label,row[:560]))
        return float(hit[count])
    for code,n in [('31-33','制造业总体'),('311','食品制造'),('312','饮料和烟草'),('315','服装制造'),
                  ('322','纸业'),('325','化学工业'),('326','塑料与橡胶'),('331','基本金属'),
                  ('332','金属制品'),('333','机械设备'),('334','计算机及电子产品'),
                  ('335','电气设备'),('336','运输设备'),('337','家具')]:
        note='工业活动指数原序列的年内累计实际同比。各期取初次完整披露，历史报告基年和分类可能修订。'
        publish(8,'i',n+'生产增速','%',code,{y:rate(a[y],code,2) for y in YEARS},note)
        publish(8,'i','前十个月'+n+'生产增速','%',code,{2026:rate(a[2026],code,2)},note,'1至10月','月报初值')
    g=ingest('g','Producto Interno Bruto Trimestral · precios constantes',[
        ('pib_Pconst2022','2022/pib_pconst/pib_pconst2022_02',7,'2022-02-25'),
        ('pib_Pconst2023','2023/pib_pconst/pib_pconst2023_02',7,'2023-02-24'),
        ('pib_Pconst2024','2024/pib_pconst/pib_pconst2024_02',6,'2024-02-22'),
        ('pib_Pconst2025','2025/pibt/pib_Pconst2025_02',4,'2025-02-21'),
        ('pib_Pconst2026','2026/pibt/pib_Pconst2026_02',4,'2026-02-23'),
        ('q3','2026/pibt/pib_Pconst2026_11',4,'2026-11-23')])
    for d,n,label in [(11,'国内生产总值','precios de mercado'),(9,'第一产业','Actividades primarias'),(8,'第二产业','Actividades secundarias'),
                      (11,'第三产业','Actividades terciarias'),(10,'运输邮政仓储业','48-49'),(11,'建筑业','23 Construcción'),
                      (11,'批发业','43 Comercio'),(11,'零售业','46 Comercio'),(12,'大众信息业','51 Información')]:
        note='未季调实际同比，年度数取次年 2 月第四季度公报，后续修订另记。'
        publish(d,'g','实际'+n+'增速','%',label,{y:rate(g[y],label,7) for y in YEARS},note,kind='第四季度报告版')
        publish(d,'g','前三季度实际'+n+'增速','%',label,{2026:rate(g[2026],label,7)},'取未季调前三季度累计值的同比增幅。','1至9月','季度公报')
    e=ingest('e','Encuesta Nacional de Ocupación y Empleo',[
        ('enoe2022','2022/enoe_ie/enoe_ie2022_02',6,'2022-02-17'),
        ('enoe2023','2023/enoent/enoent2023_02',5,'2023-02-20'),
        ('enoe2024','2024/enoe/enoe2024_02',5,'2024-02-26'),
        ('enoe2025','2025/enoe/enoe2025_02',3,'2025-02-25'),
        ('enoe2026','2026/enoe/enoe2026_02',3,'2026-02-24'),
        ('enoep','2026/enoe/enoe2026_11',3,'2026-11-25')])
    def population(s,y,j):
        s=s[s.index('Relativos')+9:]
        # Nation, then sexes. In some older releases the counts are comma grouped.
        parts=re.split(r'\b(Mujeres|Hombres)\b',s)
        row=parts[0] if j==0 else parts[parts.index('Mujeres' if j==1 else 'Hombres')+1]
        row=row.strip()
        out=[]
        for label in ['(?:más|Total|^)','PEA','Ocupada','Desocupada','PNEA']:
            token=r'(\d{6,9})' if y==2021 else r'((?:\d{1,3} )?\d{3} \d{3})'
            hit=re.search(r'\b'+label+r'.{0,14}?'+token+' +'+token,row)
            if not hit: raise ValueError((y,j,label,row[:260]))
            out.append(int(hit[2].replace(' ','')))
        return out
    for j,k in enumerate(['全国','女性','男性']):
        result={y:population(e[y],y,j) for y in e}
        for idx,(name,loc) in enumerate([('15岁及以上人口','15 años y más'),('劳动人口','PEA'),('就业人口','Ocupada'),('失业人口','Desocupada'),('非劳动人口','PNEA')]):
            note='ENOE 就业调查，15 岁及以上人口。2021、2022 年为新版调查 ENOEN。'
            publish(2,'e',k+name,'人',loc,{y:result[y][idx] for y in YEARS},note,'第四季度','住户调查')
            if j==0:
                publish(2,'e','第三季度'+k+name,'人',loc,{2026:result[2026][idx]},note,'第三季度','住户调查')

    for n,loc,v in [('商品出口额','Exportaciones totales',[494949,577735,593001,617771,664267]),
                       ('商品进口额','Importaciones totales',[505703,604615,605280,636218,664057]),
                       ('商品贸易差额','Balanza comercial total',[-10754,-26879,-12279,-18447,209]),
                       ('石油类商品贸易差额','Petrolera',[-24461,-35142,-25369,-21133,-25553]),
                       ('非石油商品贸易差额','No petrolera',[13707,8263,13091,2686,25762])]:
        add(10,'t2026','后续公报所列'+n,'百万美元','第2页 · '+loc,v,
            '取后续公报列示的往年修订值，以百万美元独立取整。2021 至 2022 用 2024 年 1 月版，2023 用 2026 年 1 月版，其余用 2026 年 11 月版。',YR,'后续版本')
        series[-1]['refs']={str(y):dict(source='t2023' if y<2023 else 't2025',locator=('第4页' if y<2023 else '第2页')+' · '+loc) for y in range(2021,2024)}
    add(11,'g2026','第三季度公报回列上年实际GDP增速','%','第4页 · PIB total · Anual',{2025:0.7},
        '2026 年 11 月季度公报对 2025 年实际增速的回列值，已不同于 2026 年 2 月版本。',YR,'后续版本')
    src('tech',INEGI,'ENDUTIH 2025 · reporte de resultados',BO+'2026/endutih/ENDUTIH_25_RR.pdf','2026-06-16','ics.pdf')
    src('tech4',INEGI,'ENDUTIH 2024 · reporte de resultados',BO+'2025/endutih/ENDUTIH_24_RR.pdf','2025-05-06','ics2.pdf')
    for name,unit,pg,chart,vals in [
        ('全国互联网用户数','百万人',3,1,[88.6,93.1,97,100.2,104.9]),
        ('全国互联网使用率','%',3,1,[75.6,78.6,81.2,83.1,86.1]),
        ('城镇互联网使用率','%',4,2,[81.6,83.8,85.5,86.9,88.9]),
        ('农村互联网使用率','%',4,2,[56.5,62.3,66,68.5,75.2]),
        ('女性互联网使用率','%',4,3,[74.8,78.1,81.4,82.3,85.6]),
        ('男性互联网使用率','%',4,3,[76.5,79.3,81,84.1,86.6]),
        ('家庭接入互联网比例','%',12,10,[66.4,68.5,71.7,73.6,78.3]),
        ('接入互联网家庭数','百万户',12,10,[24.3,25.8,27.7,28.8,31.1])]:
        add(12,'tech',name,unit,f'第{pg}页 · 图{chart}',vals,
            'ENDUTIH 家庭接入调查。' if pg==12 else 'ENDUTIH 调查，按各组 6 岁及以上人口统计。','年度调查','调查估计')
        if pg!=4: series[-1]['refs']={'2021':dict(source='tech4')}
    src('cen','Centro Nacional de Control de Energía','Programa Institucional del CENACE 2026–2030',
        gob+'1072635/Programa_Institucional_del_CENACE_2026-2030.pdf','2026 年版','cen.pdf')
    for n,label,v in [('联邦电力委员会净上网电量','CFE',[127961,137178,145220,192800,202532]),
                      ('清洁能源净上网电量','Energía limpia',[93125,91836,80363,82426,86730])]:
        add(7,'cen',n,'吉瓦时','第31至32页 · Generación neta inyectada al SEN · '+label,v,
            '扣除厂用电。CFE 为发电主体，2024 年起含新增收购资产。清洁能源按技术分类，两者有重叠。')
    add(7,'cen','光伏净上网电量','吉瓦时','第32页 · centrales fotovoltaicas',{2025:19238},'全国电力系统记录的净上网电量。')
    sm='https://smn.conagua.gob.mx/tools/DATA/Climatolog%C3%ADa/Sequ%C3%ADa/Monitor%20de%20sequ%C3%ADa%20en%20M%C3%A9xico/Seguimiento%20de%20Sequ%C3%ADa/MSM'
    area={}
    for y in range(2021,2027):
        file='drought' if y==2025 else 'd'+str(y)
        k='dry'+str(y)
        pg=3 if y==2026 else 2
        date=str(y)+('1130' if y==2026 else '1231')
        src(k,'CONAGUA · Servicio Meteorológico Nacional','Monitor de Sequía de México · '+date,
            sm+date+'.pdf',date[:4]+'-'+date[4:6]+'-'+date[6:]+' 监测期',file+'.pdf')
        rev['dry',y]=k,pg
        s=page(file,pg).lower()
        match=re.search(r'(?:31-dic-|30-nov-)'+str(y)+r'((?: +\d+\.\d+){10,11})',s)
        if not match: raise ValueError((k,s[-420:]))
        area[y]=list(map(float,match[1].split()))
    for i,n in enumerate(['异常干燥','中度或更重干旱','重度或更重干旱','极端或更重干旱','特大干旱']):
        v={y:area[y][-5 if i==0 else -10+i] for y in YEARS}
        loc='D0' if i==0 else f'D{i} 至 D4'
        publish(1,'dry','年末'+n+'面积占比','%',loc,v,'占国土面积的百分比。D0 与干旱区分计，D1 至 D4 为嵌套累计阈值。','12月31日','监测值')
    src('nov','CONAGUA · Servicio Meteorológico Nacional','Monitor de Sequía de México · 20251130',sm+'20251130.pdf','2025-11-30 监测期','d25n.pdf')
    add(1,'dry2026','11月末中度或更重干旱面积占比','%','第3页 · D1 a D4',{2025:10.6,2026:area[2026][-9]},
        '国土面积中达到 D1 至 D4 的比例。','11月30日','监测值')
    series[-1]['refs']={'2025':dict(source='nov',locator='第2页 · D1 a D4')}
    src('fire','Comisión Nacional Forestal','Reporte semanal de incendios forestales · 01 de enero al 26 de noviembre del 2026',
        gob+'1118419/Reporte_Semanal_de_Incendios_Forestales_del_01_de_enero_al_26_de_noviembre_del_2026.pdf','2026-11-26 截止')
    for d,n,u,v in [(1,'林火过火面积','公顷',[659561.41,734044.27,1047289.73,1660962.52,1217669.91,524858.07]),
                    (14,'林火报告数量','起',[7272,6644,7591,7864,6912,5525])]:
        add(d,'fire',n,u,'第8页 · Comparativo de datos acumulados al corte',dict(zip(range(2021,2027),v)),
            'CONAFOR 同期累计对比。过火面积并非全部为树木永久损失。','1月1日至11月26日','周报累计')
    for y,suffix in [(2022,'dc'),(2023,'06'),(2024,'06'),(2025,'06')]:
        src('fin'+str(y),'Secretaría de Hacienda y Crédito Público',
            f'Gasto Programable Presupuestario · Clasificación funcional · IV trimestre {y}',
            f'https://www.finanzaspublicas.hacienda.gob.mx/work/models/Finanzas_Publicas/docs/congreso/infotrim/{y}/ivt/02aefp/itapfp{suffix}_{y}04.pdf'+('#page=6' if y==2022 else ''),
            f'{y} 年第四季度报告')
    for d,n,loc,v in [
        (11,'预算内可规划支出合计','Total',[5125610.2,5673323.1,5903441.7,6730580.6,6907332.5]),
        (13,'国家安全职能可规划支出','Seguridad Nacional',[166539.8,160916.2,151194.0,216712.7,172126.1]),
        (15,'对外关系职能可规划支出','Relaciones Exteriores',[14906.4,12454.4,13084.7,13562.6,13954.1])]:
        add(d,'fin2025',n,'百万墨西哥比索','第1页 · '+loc,v,'全国公共部门预算的 Gasto Programable，全年名义金额。按资金职能分类。2021 至 2024 年取次年同季表内往年值。',YR,'2025 年初值')
        series[-1]['refs']={str(y):dict(source='fin'+str(y+1),locator=('第6页' if y==2021 else '第1页')+' · '+loc,kind='后续版本') for y in range(2021,2025)}
    src('cid','AMEXCID','Cuantificación de la cooperación mexicana para el desarrollo · 2023',
        'https://infoamexcid.sre.gob.mx/amexcid/ccid2023/index.html','2023 年度版','aid.html')
    add(15,'cid','墨西哥提供的国际发展合作金额','百万美元','Cuantificación 2023 · serie histórica 和说明',{2021:224,2022:130.4,2023:208.7},
        '2021 年取图示整数。其余年份取报告说明的小数。含合作项目和估算成本等。')
    src('edu','Secretaría de Educación Pública','Boletín 73 · En Acapulco y Coyuca, regresan a clases 100% de escuelas afectadas por huracán Otis',
        'https://www.gob.mx/sep/articulos/boletin-73-en-acapulco-y-coyuca-regresan-a-clases-100-de-escuelas-afectadas-por-huracan-otis-leticia-ramirez?idiom=es','2024-06-17')
    src('gro','Gobierno del Estado de Guerrero','Acapulco resurge con fuerza y se convierte en ejemplo de resiliencia y grandeza turística',
        'https://www.guerrero.gob.mx/2025/10/acapulco-resurge-con-fuerza-y-se-convierte-en-ejemplo-de-resiliencia-y-grandeza-turistica/','2025-10-24')

    # Open agricultural series: aggregate only selected crops and national totals.
    import csv
    from decimal import Decimal
    crops={'Maíz grano':'籽粒玉米','Trigo grano':'籽粒小麦','Sorgo grano':'籽粒高粱','Frijol':'菜豆','Arroz palay':'稻谷','Cebada grano':'籽粒大麦'}
    ag={}
    for year in YEARS:
        file=f'ag{year}.csv'
        src('ag'+str(year),'DGSIAP · Secretaría de Agricultura y Desarrollo Rural',f'Cierre de la Producción Agrícola {year}',
            'https://nube.agricultura.gob.mx/index.php?view=10AE434F-A2158368-A120BC5A-EDF4AFAA&ANIO='+str(year),
            str(year)+' 农业年度结算版',file)
        states=set()
        with (CACHE/file).open(encoding='cp1252',newline='') as stream:
            for row in csv.DictReader(stream):
                states.add(row['Idestado'])
                crop=row['Nomcultivo']
                if crop not in crops:
                    continue
                if row['Nomunidad']!='Tonelada' or row['Anio']!=str(year) or row['Nommodalidad'] not in ('Temporal','Riego'):
                    raise ValueError((year,crop))
                for field in ['Cosechada','Volumenproduccion']:
                    for condition in ['',row['Nommodalidad']]:
                        ag.setdefault((crop,field,condition),{}).setdefault(year,Decimal(0))
                        ag[crop,field,condition][year]+=Decimal(row[field])
        if len(states)!=32:
            raise ValueError(('states',year))
    for crop,name in crops.items():
        for field,desc,unit in [('Cosechada','收获面积','公顷'),('Volumenproduccion','产量','吨')]:
            for cond,label in ([('',''),('Temporal','雨养'),('Riego','灌溉')] if name in ('籽粒玉米','籽粒小麦') else [('','')]):
                add(9,'ag2025',label+name+desc,unit,crop+' · '+field+(' · '+cond if cond else ''),
                    {y:float(round(v,2)) for y,v in ag[crop,field,cond].items()},
                    '按 DGSIAP 作物名汇总全国各地区和农季，面积按收获口径，不作土地去重。分项区分灌溉和雨养。','农业年度','全国汇总')
                series[-1]['refs']={str(y):dict(source='ag'+str(y)) for y in range(2021,2025)}
    src('ena',INEGI,'Encuesta Nacional Agropecuaria 2025 · comunicado 96/26',
        BO+'2026/ena/ENA2025_CP.pdf','2026-10-07','ena.pdf')
    for n,v in [('灌溉农业面积',6393123),('雨养农业面积',16529668)]:
        add(9,'ena','农业调查'+n,'公顷','第1页 · superficie agrícola',{2025:v},'全国调查的农业用地面积，区别于各作物年内收获面积。','2025 年调查','调查估计')
    return dict(sources=sources,series=sorted(series,key=lambda s:s['domain']))

if __name__=='__main__':
    result=extract()
    dest=ROOT/'facts.json'
    if dest.exists():
        if result!=json.loads(dest.read_text(encoding='utf8')):
            raise ValueError('Source check failed')
        print('MEX original input check OK')
    else:
        dest.write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')

