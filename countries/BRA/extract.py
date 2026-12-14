"""Brazil. Recheck archived official data, national observations and transcribed chart labels."""
from pathlib import Path
import json, hashlib, re
from decimal import Decimal
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/'cache'
YEAR = '自然年'
YEARS = range(2021,2026)
SIDRA = 'https://servicodados.ibge.gov.br/api/v3/agregados/'
IBGE = 'IBGE · Instituto Brasileiro de Geografia e Estatística'
YEARBOOK = 'https://ontl.infrasa.gov.br/wp-content/uploads/2026/09/Anuario-Estatistico-de-Transportes-2016-2025.pdf'
FACTS = '仅录公开全国统计与少量事实，原始图件、网页和报告不随包分发。'

def compact(n):
    x=round(Decimal(str(n)),3)
    return int(x) if x==x.to_integral_value() else float(x)

def datafile(name):
    return json.loads((CACHE/(name+'.json')).read_text(encoding='utf8'))

def extract():
    series=[]
    refs=[]
    def source(key,org,title,url,stamp,file=None,terms=FACTS):
        h=hashlib.sha256((CACHE/file).read_bytes()).hexdigest() if file else None
        refs.append(dict(id=key,org=org,title=title,url=url,released=stamp,sha256=h,terms=terms))
    def add(domain,key,name,unit,locator,values,note,period=YEAR,kind='官方统计'):
        if not isinstance(values,dict):
            if len(values)!=5:
                raise ValueError(name)
            values=dict(zip(YEARS,values))
        series.append(dict(domain=domain,source=key,name=name,unit=unit,locator=locator,
                           values={str(k):compact(v) for k,v in values.items()},note=note,period=period,kind=kind))
    source('year','ONTL · Infra S.A. / Ministério dos Transportes','Anuário Estatístico de Transportes 2016–2025',
           YEARBOOK,'2026-09-04','year.pdf')
    def chart(d,page,n,u,v,fig,note,p=YEAR):
        add(d,'year',n,u,f'第{page}页 · '+fig,v,note,p,'年鉴图示值')
    for n,u,v in [
        ('铁路净货运量','百万吨',[507,500.8,530.8,541.9,555.1]),
        ('铁路货物周转量','十亿净吨公里',[371.51,371.15,389.59,398.25,408.20]),
        ('铁路农产品散货占比','%',[16,18.3,18.5,18.3,18.7]),
        ('铁路铁矿石货量占比','%',[73.7,71.7,72.1,72.4,72.4]),
        ('铁路其他货物占比','%',[10.3,10,9.4,9.4,8.9])]:
        chart(3,42,n,u,v,'ANTT · Ferroviário','货重按净货吨 TU，周转量按 TKU。货类构成按货运量统计，分项取整。')
    chart(3,35,'常规铁路客运量','千人次',[610,843,1118,1259,1284],'ANTT · linhas regulares','仅计年鉴两项常规客运业务合计，不含城市轨道。原图总数独立取整。')
    add(3,'year','常规铁路旅客周转量','百万人公里','第35页 · Passageiros.km em linhas regulares',
        [a+b for a,b in zip([298.5,283.1,461.5,541.3,557.8],[95.8,166.8,197.2,211.9,212])],
        '将 ANTT 图中两项常规铁路业务的周转量相加，分项各保留一位小数。',YEAR,'图示分项合计')
    chart(3,36,'城市轨道旅客量','十亿人次',[1.82,2.34,2.48,2.57,2.59],'ANPTrilhos · Metroferroviário','全国城市轨道行业汇总，独立于常规铁路。')
    for n,v in [('联邦公路里程',74818),('联邦公路已铺装里程',66966),('联邦公路未铺装里程',7853)]:
        chart(4,16,n,'公里',{2025:v},'DNIT · SNV_202601A','仅联邦公路。铺装与未铺装里程相加比图示合计多 1 公里，三项均保留原值。','2025 年版')
    for n,v in [('登记汽车',[73.1,75.1,77.2,79.7,82]),('登记卡车',[6.9,7.2,7.5,7.9,8.2]),('登记摩托车',[30.3,31.6,33.2,35.1,37.2]),('登记巴士',[1.1,1.1,1.2,1.2,1.2])]:
        chart(4,23,n,'百万辆',v,'Senatran · Veículos rodoviários','每年最后一个月的登记存量。汽车组含皮卡、厢式及多用途车辆。','年末')
    for n,v in [('企业',[1585,1669,1794,1703,1881]),('个体',[938,996,1035,872,927]),('合作社',[34,35,35,37,39])]:
        chart(4,23,'道路货运登记车辆（'+n+'）','千辆',v,'ANTT · RNTRC','登记系统按承运人类别汇总的车辆数，与全社会车辆登记范围不同。')
    for n,v in [('公路客运调查合计',[59.8,110.3,113,105.2,101.1]),('州际长途公路客运量',[31.2,41.9,43,40.6,36.7]),('包车客运量',[7.4,11.8,12.6,13,13.4])]:
        chart(4,33,n,'百万人次',v,'ANTT · Transporte rodoviário de passageiros',
              '联邦监管的客运业务，未覆盖全部城市公交。自 2022 年起半城市客运数据收集缺乏系统性，跨期比较总数需谨慎。')
    for n,u,v in [
        ('国际水运货量','百万吨',[855.9,855.2,926.9,949.7,1006.1]),('沿海内贸运输货量','百万吨',[200.2,205.6,213.3,213.7,222.9]),
        ('内河航运货量','百万吨',[110.8,120.5,131,128.9,144.9]),('国际水运集装箱吞吐量','百万标准箱',[7.9,7.9,7.9,9.3,10.3]),
        ('沿海内贸集装箱吞吐量','百万标准箱',[3.7,3.6,3.6,4.4,4.8])]:
        chart(5,47,n,u,v,'ANTAQ · Aquaviário','运输货量取 Evolução do transporte，集装箱取 Movimentação de contêineres。吨与标准箱不能换算相加。')
    for n,u,v in [('国内民航付费旅客量','百万人次',[62.6,82.2,91.4,93.4,101.2]),('国际民航付费旅客量','百万人次',[4.8,15.7,21.4,25.5,29.2]),
                  ('国内民航航班量','千班',[547,731,789,784,796]),('国际民航航班量','千班',[53,100,128,149,170])]:
        chart(6,37,n,u,v,'ANAC · Passageiros pagos / Quantidade de voos','按航空运输市场统计，付费旅客与机场两端合计的旅客吞吐量口径不同。')
    for n,v in [('合计',[1295,1347,1298,1435,1426]),('国内',[334,363,377,423,431]),('国际',[961,984,920,1012,995])]:
        chart(6,45,'民航付费货物运输量（'+n+'）','千吨',v,'ANAC · Quantidade de carga paga transportada',
              '收费承运货物重量，不含免费货物。图中 2023 年分项合计比公布总计少 1 千吨。')


    # SIDRA national series. For high-frequency observations keep complete years separate.
    lookups={}
    tables={
        '6407':('6407','2021-2025','606','2[0]|58[all]'),
        '6731':('6731','2021-2025','162|9784','1[all]|825[all]'),
        '7307':('7307','2021-2025','162|9784','1[all]|688[all]'),
        '7315':('7315','2021-2025','162|9784','1[all]|955[all]'),
        '7331':('7331','2021-2025','10659','2[0]|58[all]'),
        '5457':('5457','2021-2025','216|214|112','782[40102,40139,40106,40112,40122,40124,40127]'),
        '6588':('6588','202510|202610','35','48[all]'),
        '8888':('8888','202101-202610','11603','544[all]'),
        '1846':('1846','202101-202603','585','11255[all]'),
        '5932':('5932','202101-202603','6563','11255[all]'),
        'ipca':('1737','202101-202611','69',''),
    }
    for suffix,(table,period,var,cat) in tables.items():
        key='a'+suffix
        url=SIDRA+table+'/periodos/'+period+'/variaveis/'+var+'?localidades=N1[all]'
        if cat:
            url+='&classificacao='+cat
        url=quote(url,safe=':/,?=&')
        obj=datafile(key)
        last=max(obj[0]['resultados'][0]['series'][0]['serie'])
        end=last[:4]+' 年'+('第 3 季' if last=='202603' else last[-2:]+' 月' if len(last)>4 else '')
        title=datafile('m'+table)['nome']
        source(key,IBGE,'SIDRA '+table+' · '+title,url,'数据至 '+end+'，2026-12-14 核对',key+'.json')
        for item in obj:
            for result in item['resultados']:
                cats=tuple(int(next(iter(c['categoria']))) for c in result['classificacoes'])
                sr=result['series'][0]
                if sr['localidade']['nivel']['id']!='N1':
                    raise ValueError('National data required')
                lookups[(table,int(item['id']),cats)]=sr['serie']
    def obs(table,var,*cats):
        return lookups[(str(table),var,cats)]
    source('pop',IBGE,'SIDRA 6579 · População residente estimada',
           SIDRA+'6579/periodos/2021%7C2022%7C2023%7C2024%7C2025%7C2026/variaveis/all?localidades=N1%5Ball%5D',
           '2026 年估计版','pop.json')
    add(2,'pop','年中常住人口估计','人','6579 · 9324',datafile('pop')[0]['resultados'][0]['series'][0]['serie'],
        '以 7 月 1 日为参考日。所核版本未提供 2022 和 2023 年，不插补。','7月1日','官方估计')
    for c,n in [(95253,'人口合计'),(1140,'0至4岁人口'),(104868,'5至13岁人口'),(114535,'14至17岁人口'),(2793,'18至19岁人口'),(1144,'20至24岁人口'),(1145,'25至29岁人口'),(3299,'30至39岁人口'),(3300,'40至49岁人口'),(3301,'50至59岁人口'),(3302,'60岁及以上人口'),(6798,'65岁及以上人口')]:
        add(2,'a6407','连续住户调查'+n,'千人',f'6407 · 606 · C58={c}',obs(6407,606,0,c),
            'PNAD Contínua 按年龄的年度估计，65 岁及以上包含在 60 岁及以上中。','年度调查','调查估计')
    for geo,scope in [(6795,'全国'),(1,'城镇'),(2,'农村')]:
        for table,leaf,n,dom in [(6731,46285,'主要依靠公共管网供水的家庭占比',9),
                                 (7307,48534,'家庭使用互联网比例',12),(7315,48575,'住宅内手机网络可用的家庭占比',12)]:
            add(dom,'a'+str(table),scope+n,'%',f'{table} · 9784 · {geo}/{leaf}',obs(table,9784,geo,leaf),
                '按该调查城乡组内的家庭数计算。'+('2021 年未列。' if table==6731 else '采用居民调查回答，无法直接衡量网络速率。'),
                '年度调查','调查估计')
        add(2,'a7307',scope+'互联网调查家庭数','千户',f'7307 · 162 · {geo}/33298',obs(7307,162,geo,33298),
            '互联网使用专题的调查总体，含未联网户。与供水调查使用的家庭总数不完全一致。','年度调查','调查估计')
    for c,n in [(95253,'10岁及以上'),(118282,'10至13岁'),(1144,'20至24岁'),(3302,'60岁及以上')]:
        add(12,'a7331',n+'人群互联网使用率','%',f'7331 · 10659 · C58={c}',obs(7331,10659,0,c),
            '自报在参考期最近三个月使用过互联网的人口比例。','年度调查','调查估计')
    for crop,n in [(40102,'稻谷'),(40139,'咖啡豆'),(40106,'甘蔗'),(40112,'菜豆'),(40122,'玉米'),(40124,'大豆'),(40127,'小麦')]:
        for var,suffix,u in [(216,'收获面积','公顷'),(214,'产量','吨'),(112,'单产','公斤/公顷')]:
            add(9,'a5457',n+suffix,u,f'PAM 5457 · {var} · C782={crop}',obs(5457,var,crop),
                '按市镇农业生产调查的全国合计列示。各类作物可能复种，收获面积不等于独立用地面积。','收获年')
    for c,n in [(39428,'谷物豆类和油料合计'),(39432,'稻谷'),(39443,'大豆'),(39445,'小麦')]:
        add(9,'a6588','10月估计全年'+n+'产量','吨',f'LSPA 6588 · 35 · C48={c}',
            {y:obs(6588,35,c)[str(y)+'10'] for y in (2025,2026)},
            '只将 LSPA 当年 10 月的估计与上年同月估计比较，不和 PAM 年度调查拼接。','10月估计全年','作物估计')
    for c,n in [(129314,'工业总体'),(129315,'采掘业'),(129316,'制造业总体'),(129317,'食品'),(129318,'饮料'),(129320,'纺织品'),
                (129324,'纸浆及纸品'),(56689,'化学品'),(129330,'医药产品'),(129331,'橡塑制品'),(129333,'冶金'),
                (129335,'计算机电子光学设备'),(129336,'电气设备'),(129337,'机械设备'),(129338,'机动车及挂车')]:
        raw=obs(8888,11603,c)
        loc=f'PIM-PF 8888 · 11603 · C544={c}'
        note='工业生产物量指数年内累计同比，行业分项按 IBGE 分类。'
        add(8,'a8888',n+'产量增速','%',loc,{y:raw[str(y)+'12'] for y in YEARS},note)
        if c in (129314,129316,129317,129338):
            add(8,'a8888','前十个月'+n+'产量增速','%',loc,{y:raw[str(y)+'10'] for y in range(2021,2027)},note,'1至10月')
    for c,n,d in [(90707,'国内生产总值',11),(90687,'农牧业增加值',9),(90691,'工业增加值',8),(90693,'制造业增加值',8),
                  (90696,'服务业增加值',11),(90698,'运输仓储及邮政增加值',10),(90699,'信息通信业增加值',12),
                  (93404,'家庭最终消费',11),(93405,'政府最终消费',11),(93406,'固定资本形成总额',11),
                  (93407,'商品和服务出口',10),(93408,'商品和服务进口',10)]:
        raw=obs(1846,585,c)
        current={y:sum(Decimal(raw[f'{y}0{q}']) for q in range(1,5)) for y in YEARS}
        add(d,'a1846','现价'+n,'百万雷亚尔',f'1846 · 585 · C11255={c}',current,
            '季度国民账户四季现价额相加。各季独立取整，后续还会修订。',YEAR,'季度加总')
        loc=f'5932 · 6563 · C11255={c}'
        rates=obs(5932,6563,c)
        note='国民账户季度物量指数年内累计同比，已剔除价格变动。'
        add(d,'a5932','实际'+n+'增速','%',loc,{y:rates[str(y)+'04'] for y in YEARS},note)
        if c in (90707,90693,90699,93407,93408):
            add(d,'a5932','前三季度实际'+n+'增速','%',loc,{y:rates[str(y)+'03'] for y in range(2021,2027)},note,'1至9月')
    raw=obs(1737,69)
    for month,name,ys,period in [('12','全年',YEARS,YEAR),('11','前十一个月',range(2021,2027),'1至11月')]:
        add(11,'aipca',name+'居民消费价格涨幅','%','IPCA 1737 · 69',{y:raw[str(y)+month] for y in ys},'IPCA 年初至期末累计涨幅，不是全年平均价格同比。',period)


    # National public expenditures only. Table 1.1 consolidates the three tiers of government.
    from openpyxl import load_workbook
    source('cofog','Secretaria do Tesouro Nacional','COFOG · Despesas por Função do Governo Geral 2024',
           'https://thot-arquivos.tesouro.gov.br/publicacao-anexo/27169','2025-12 工作簿','cofog.xlsx')
    book=load_workbook(CACHE/'cofog.xlsx',read_only=True,data_only=True)
    for sheet in ('1.1','1.1.a'):
        R=list(book[sheet].iter_rows(max_row=78,values_only=True))
        for d,line,code,n in [(11,8,7,'总支出'),(13,18,702,'国防职能支出'),(14,26,7032,'消防服务支出'),
            (11,36,7045,'交通支出'),(1,41,705,'环境保护支出'),(2,48,706,'住房与社区服务支出'),
            (9,51,7063,'供水支出'),(11,55,707,'卫生支出'),(11,69,709,'教育支出'),(11,78,710,'社会保护支出')]:
            ratio=sheet=='1.1.a'
            if ratio and code not in (7,702,707,709,710):
                continue
            if R[line-1][0]!=code:
                raise ValueError((line,code))
            vals={}
            for y in range(2021,2025):
                j=R[4].index(y)+7
                if not R[5][j].startswith('Governo Geral'):
                    raise ValueError('Consolidated series required')
                vals[y]=R[line-1][j]*(100 if ratio else 1)
            add(d,'cofog','一般政府'+n+('占GDP比重' if ratio else ''),'%' if ratio else '百万雷亚尔',
                f'Tabela {sheet} · {code} · Governo Geral',vals,
                '中央、州及市级一般政府合并口径。'+('按财政部同版 GDP 分母直接取数，未与新版 GDP 拼接。' if ratio else '名义当期价，合并时抵销政府间交易。'))
    book.close()
    # Read the official energy balances at their native units. Report pages are not distributed.
    import fitz
    source('ben','EPE · Empresa de Pesquisa Energética','Balanço Energético Nacional 2026 · ano base 2025',
        'https://www.epe.gov.br/sites-pt/publicacoes-dados-abertos/publicacoes/PublicacoesArquivos/publicacao-975/topico-850/BEN2026.pdf',
        '2026-08 报告','epe106.pdf','来源 EPE，BEN 2026。仅列少量核实的全国事实。原报告第 3 页限制复制与商用，不随代码转授权。')
    with fitz.open(CACHE/'epe106.pdf') as pdf:
        final=' '.join(pdf[24].get_text().split())
        power=' '.join(pdf[106].get_text().split())
        power=power[power.index('GERAÇÃO DE ELETRICIDADE 584.059'):]
    def ten(text,label):
        m=re.search(re.escape(label)+r'((?: [0-9.]+){10})\b',text)
        if not m:
            raise ValueError(label)
        return [int(v.replace('.','')) for v in m.group(1).split()][-5:]
    for d,row,n in [(7,'CONSUMO FINAL','终端消费总量'),(7,'TRANSPORTES - TOTAL','交通运输用能'),
            (4,'RODOVIÁRIO','公路运输用能'),(3,'FERROVIÁRIO','铁路运输用能'),(6,'AÉREO','航空运输用能'),(5,'HIDROVIÁRIO','水路运输用能')]:
        add(d,'ben',n,'千吨油当量','EPE 表1.5.a · '+row,ten(final,row),'能源平衡表的终端消费。运输分项按方式统计，不能直接换算载客或载货量。')
    for row,n in [('GERAÇÃO DE ELETRICIDADE','发电总量'),('RENOVÁVEIS','可再生能源发电量'),('HIDRÁULICA','水电发电量'),('EÓLICA','风力发电量'),('SOLAR','太阳能发电量')]:
        body=power[power.index('RENEWABLE URÂNIO'):] if row=='RENOVÁVEIS' else power
        add(7,'ben',n,'吉瓦时','EPE 表5.3 · '+row,ten(body,row),'发电总量含公用部门和自备发电。水电、风电和太阳能均为可再生能源子项。')

    source('climate','INMET · Instituto Nacional de Meteorologia','Estado do Clima no Brasil 2025',
           'https://portal.inmet.gov.br/uploads/notastecnicas/Estado-do-Clima-Brasil-2025-2.pdf','2026-03','climate.pdf')
    source('pcpr','Controladoria-Geral da União','Prestação de Contas do Presidente da República · 2025',
           'https://www.gov.br/cgu/pt-br/assuntos/auditoria-e-fiscalizacao/avaliacao-da-gestao-dos-administradores/prestacao-de-contas-do-presidente-da-republica/arquivos/2026/pcpr2025.pdf#page=264','2025 年度报告')
    source('inpe','INPE · Instituto Nacional de Pesquisas Espaciais','Novos dados do Prodes são atualizados pelo Programa BiomasBR',
           'https://www.gov.br/inpe/pt-br/assuntos/ultimas-noticias/novos-dados-do-prodes-sao-atualizados-pelo-programa-biomasbr/','2026-03-03 数据更新')
    add(1,'pcpr','法定亚马孙地区年度毁林面积','平方公里','第264页 · PRODES 历年图',[13038,11594,9064,6518,5731],
        '区域统计。2025 年用 INPE 次年 3 月核定值替代初估 5,796 平方公里。','上年8月至当年7月','卫星监测')
    series[-1]['refs']={'2025':{'source':'inpe','locator':'Amazônia Legal · taxa consolidada','kind':'核定值'}}
    add(1,'climate','巴西全国年均气温','℃','第5页 · temperatura média nacional',{2025:24.56},
        '气象站观测汇总，高于 1991 至 2020 年常年值 0.33 ℃。')
    gov='https://www.gov.br/'
    source('relief','Ministério da Integração e do Desenvolvimento Regional','MIDR atende 5,7 milhões de pessoas afetadas por desastres',
           gov+'mdr/pt-br/noticias/midr-atende-5-7-milhoes-de-pessoas-afetadas-por-desastres','2025-12-29 更新','relief.html')
    source('rs','Secretaria da Fazenda do Rio Grande do Sul','Relatório de Transparência Fiscal · 2º quadrimestre de 2026, edição 21',
           'https://www.estado.rs.gov.br/upload/arquivos/202610/rtf-2q26-relatorio-transparencia-fiscal-edicao-21.pdf','2026-10','rs.pdf')
    source('storm','Ministério da Integração e do Desenvolvimento Regional','MIDR alerta para o golpe do Auxílio',
           gov+'mdr/pt-br/noticias-midr/midr-alerta-para-o-golpe-do-auxilio','2026-08-18','storm.html')
    source('drought','SEAS · Governo do Amazonas','Governo do Amazonas divulga boletim sobre a estiagem no estado',
           'https://www.seas.am.gov.br/governo-do-amazonas-divulga-boletim-sobre-a-estiagem-no-estado/','2024-11-11')
    add(14,'relief','联邦灾害援助和修复资金承诺','百万雷亚尔','MIDR 年终回顾 · valores empenhados',{2025:886},
        '按年终通报时点记录财政承诺，覆盖救援、人道援助和恢复，未视为全额到账。','12月年终通报','承诺金额')
    source('aid','Ministério do Planejamento e Orçamento','Quitação de contribuições do Brasil a organismos internacionais em 2025',
           gov+'planejamento/pt-br/assuntos/noticias/2026/janeiro/quitacao-de-contribuicoes-do-brasil-a-organismos-internacionais-em-2025/','2026-03-05 更新','aid.html')
    source('aid24','Ministério do Planejamento e Orçamento','MPO/MRE · Quitação de contribuições do Brasil a Organismos Internacionais em 2024',
           gov+'planejamento/pt-br/assuntos/noticias/2024/dezembro/mpo-mre-quitacao-de-contribuicoes-do-brasil-a-organismos-internacionais-em-2024','2025-02-05 更新','aid24.html')
    source('abchelp','Agência Brasileira de Cooperação','Brasil envia ajuda humanitária a 22 países com apoio logístico do UNOPS',
           gov+'abc/pt-br/assuntos/noticias/unops-apoia-as-atividades-de-assistencia-humanitaria-do-governo-brasileiro','2026-03-13','abchelp.html')
    add(15,'aid','国际组织缴费及国际金融机构出资','十亿雷亚尔','首段 · contribuições financeiras',{2024:1.9,2025:2.2},
        '政府通报的近似合计，涵盖国际组织缴费和国际银行、基金等出资，范围随通报表述略有差别。',YEAR,'公告约数')
    series[-1]['refs']={'2024':{'source':'aid24','locator':'首段 · contribuições financeiras'}}
    add(15,'abchelp','国际人道援助物资重量','吨','ABC 通报 · julho a dezembro de 2025',{2025:45.5},
        '巴西合作署与联合国项目事务署协作项目的合计，只涵盖该批物资。','7至12月')
    source('caixa','Caixa Econômica Federal','Relatório de Sustentabilidade 2024','https://www.caixa.gov.br/Downloads/caixa-relatorio-sustentabilidade/relatorio-sustentabilidade-2024.pdf#page=98','2024 年度报告')
    return dict(sources=refs,series=sorted(series,key=lambda s:s['domain']))

if __name__=='__main__':
    result=extract()
    f=ROOT/'facts.json'
    if f.exists():
        if result!=json.loads(f.read_text(encoding='utf8')):
            raise ValueError('Primary data mismatch')
        print('BRA original inputs agree with facts.json')
    else:
        f.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

