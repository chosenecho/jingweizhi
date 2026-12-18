"""Local re-extraction of the 2025 primary tables. No network during builds."""
from pathlib import Path
import csv, hashlib, json, sys
from decimal import Decimal

P=Path('work/p11-lead')
HERE=Path(__file__).parent
BASE=Path('work/phase10-world')
def readjs(path):
    return json.loads(path.read_text(encoding='utf8').split('=',1)[1].strip().rstrip(';'))
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def dump(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')

def build():
    files=json.loads((HERE/'inputs.json').read_text())
    for fn,spec in files.items():
        assert sha(P/fn)==spec['sha'],fn
    trial=readjs(BASE/'data.js')
    ranked=trial['names']
    data=[]
    def add(fn,key,base,label,unit,src,release,guide,rows,kind='原表'):
        assert base in trial['metrics'] and rows
        assert len({i for i,_,_,_ in rows})==len(rows)
        data.append(dict(**files[fn],id=key,base=base,label=label,unit=unit,source=src,release=release,
             terms='仅本地研究，引用原机构。再分发须单独核对原始资料及第三方条款。',guide=guide,
             kind=kind,values=sorted(rows)))
    # Independent check of the live WB series. No fallback to older observations.
    meta,live=json.loads((P/'wb-live.json').read_bytes())
    assert meta['pages']==1 and all(x['date']=='2025' and x['indicator']['id']=='NV.IND.MANF.CD' for x in live)
    ref={x['id'] for x in trial['metrics']['NV.IND.MANF.CD']['years']['2025']}
    assert ref=={x['countryiso3code'] for x in live if x['value']!=None and x['countryiso3code'] in ranked}
    # Table 1. Keep production and expenditure GDP denominators in their own tables.
    rows={}
    with (P/'accounts.csv').open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            iso,t,a,tx=[r[k] for k in ('REF_AREA','TABLE_IDENTIFIER','ACTIVITY','TRANSACTION')]
            if iso not in ranked or t not in ('T0101','T0102'):continue
            assert r['FREQ']=='A' and r['TIME_PERIOD']=='2025'
            growth=(r['UNIT_MEASURE'],r['PRICE_BASE'],r['TRANSFORMATION'],a)==('PC','L','G1','C')
            if not growth and (r['UNIT_MEASURE'],r['PRICE_BASE'],r['TRANSFORMATION'])!=('USD_EXC','V','N'):continue
            if a not in ('_Z','C','BTE','F','A'): continue
            assert r['CONF_STATUS']=='F' and r['UNIT_MULT']==('0' if growth else '6')
            k=t,('GROW' if growth else a if tx=='B1G' else tx)
            values=rows.setdefault(iso,{})
            assert k not in values
            values[k]=(Decimal(r['OBS_VALUE']),r['OBS_STATUS']+' '+r['Observation status'])
    for name,base,label,cols,share in [
        ('EXP','NE.EXP.GNFS.ZS','货物服务出口占 GDP',['P6'],True),
        ('IMP','NE.IMP.GNFS.ZS','货物服务进口占 GDP',['P7'],True),
        ('TRADE','NE.TRD.GNFS.ZS','货物服务进出口占 GDP',['P6','P7'],True),
        ('MFG','NV.IND.MANF.CD','制造业增加值',['C'],False),
        ('MFG.PCT','NV.IND.MANF.ZS','制造业增加值占 GDP',['C'],True),
        ('MFG.GROW','NV.IND.MANF.KD.ZG','制造业实际增加值增速',['GROW'],False),
        ('AGR','NV.AGR.TOTL.CD','农林渔业增加值',['A'],False),
        ('AGR.PCT','NV.AGR.TOTL.ZS','农林渔业增加值占 GDP',['A'],True),
        ('IND','NV.IND.TOTL.CD','工业增加值含建筑',['BTE','F'],False)]:
        tab='T0102' if cols[0].startswith('P') else 'T0101'
        derived=share or len(cols)>1
        growth=cols==['GROW']
        output=[]
        for iso,rec in rows.items():
            parts=cols+(['B1GQ'] if share else [])
            if not all((tab,c) in rec for c in parts):continue
            val=sum(rec[tab,c][0] for c in cols)
            if share:
                assert rec[tab,'B1GQ'][0]>0
                val=round(val*100/rec[tab,'B1GQ'][0],6)
            elif not growth:val*=1000000
            flag=' · '.join(c+' '+str(rec[tab,c][0])+' '+rec[tab,c][1] for c in parts)
            output.append([iso,2025,float(val),tab+' · '+flag])
        rule='按链式数量的年度增速原列。' if growth else '按当年汇率百万美元原列。'
        if share:rule+='同表 '+' + '.join(cols)+' 合计除以 GDP（B1GQ）乘 100，按百分数保留六位小数。'
        elif derived:rule+='合计 B 至 E 和建筑 F 后转美元。'
        elif not growth:rule+='乘一百万转美元。'
        add('accounts.csv','OECD.NA.'+name,base,label+' · OECD'+(' 计算值' if derived else ''),
            '%' if share or growth else '当年美元','OECD','年度国民账户 2025 · 2026-12-15 快照',
            'OECD Table 1 '+tab+'。'+rule+' E 为估计，P 为暂定。与 WDI 分列。',output,'计算' if derived else '原表')
    d=json.loads((P/'demo.json').read_bytes())
    assert d['id']==['freq','indic_de','geo','time'] and d['dimension']['time']['category']['index']=={'2025':0}
    pairs='BE:BEL BG:BGR CZ:CZE DK:DNK DE:DEU EE:EST IE:IRL EL:GRC ES:ESP FR:FRA HR:HRV IT:ITA CY:CYP LV:LVA LT:LTU LU:LUX HU:HUN MT:MLT NL:NLD AT:AUT PL:POL PT:PRT RO:ROU SI:SVN SK:SVK FI:FIN SE:SWE IS:ISL LI:LIE NO:NOR CH:CHE UK:GBR BA:BIH ME:MNE MD:MDA MK:MKD GE:GEO AL:ALB RS:SRB TR:TUR AM:ARM AZ:AZE MC:MCO'
    for code,base,label in [('GBIRTHRT','SP.DYN.CBRT.IN','粗出生率'),('GDEATHRT','SP.DYN.CDRT.IN','粗死亡率')]:
        values=[]
        for item in pairs.split():
            a,iso=item.split(':')
            i=d['dimension']['indic_de']['category']['index'][code]*d['size'][2]+d['dimension']['geo']['category']['index'][a]
            flag=d.get('status',{}).get(str(i),'')
            assert iso in ranked
            values.append([iso,2025,d['value'][str(i)],flag+' '+d['extension']['status']['label'].get(flag,'') if flag else ''])
        add('demo.json','ESTAT.'+code,base,label+' · Eurostat','‰','Eurostat',d['updated'][:10],
            '年度事件数与年平均人口之比，每千人计。p 为暂定值，e 为估计值。',values)
    for slug,key,base,label,unit,n in [
        ('primary-energy-cons','TES','EIA.ENERGY.CONS','能源供应总量','TWh',76),
        ('per-capita-energy-use','TES.PC','EG.USE.PCAP.KG.OE','人均能源供应量','千瓦时/人',76),
        ('fossil-fuels-share-energy','TES.FOSSIL','EG.USE.COMM.FO.ZS','化石燃料占能源供应量','%',71),
        ('population-density','DENSITY','EN.POP.DNST','人口密度（中方案预测）','人/km²',194)]:
        meta=json.loads((P/(slug+'.metadata.json')).read_bytes())
        col,info=next(iter(meta['columns'].items()))
        if key=='TES.PC':
            assert info['unit']=='kilowatt-hours per person'
            col='Total energy supply'  # Grapher's CSV uses the unqualified column title.
        if key=='TES.FOSSIL':
            assert info['unit']=='%'
            col='Fossil fuels'
        with (P/(slug+'.csv')).open(encoding='utf-8-sig') as f:
            vals=[[r['Code'],2025,float(r[col]),''] for r in csv.DictReader(f) if r['Year']=='2025' and r['Code'] in ranked and r[col]]
        assert len(vals)==n
        proj=key=='DENSITY'
        guide='UN WPP 2024 中方案预测人口除以 FAO 土地面积，仅供参考，不计入覆盖和排名。' if proj else '按能源供应量统计，不含传统生物质。能源供应与终端消费口径不同。化石燃料包括煤、油、气。'
        add(slug+'.csv','OWID.'+key,base,label+' · OWID',unit,'Our World in Data',info['lastUpdated'],guide,vals,'预测' if proj else '原表')
        data[-1].update(provider=info['citationShort'],doc=meta['chart']['originalChartUrl'])
    # A second official column gives totals directly, without reversing the rounded rate.
    digital=Path('work/p11-digital')
    raw=digital/'oecd-bb.csv'
    rate=next(m for m in json.loads((digital/'extra.json').read_bytes()) if m['id']=='OECD.FBB.100HB')
    assert rate['sha']==sha(raw)=='2151628e61a2aa615bbd054e0ae060e14fa6cd19520c481737f7404061c78e61'
    totals=[]
    with raw.open(encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            i=r['REF_AREA']
            dims='FREQ NETWORK_TYPE MEASURE NETWORK_ACCESS_MODE NETWORK_SPEED UNIT_MEASURE TIME_PERIOD'.split()
            if i not in ranked or [r[k] for k in dims]!=['A','FBB','SUB','_T','_Z','SB','2025']:continue
            assert r['UNIT_MULT']=='0' and r['OBS_STATUS']=='A' and r['Unit of measure']=='Subscriptions'
            totals.append([i,2025,int(r['OBS_VALUE']),'OBS_STATUS=A · Normal value'])
    assert len(totals)==44 and {r[0] for r in totals}=={r[0] for r in rate['values']}
    data.append(dict(rate,id='OECD.FBB.SB',base='IT.NET.BBND',unit='份订阅',label='固定宽带订阅总数 · OECD',
                     guide='年度原表固定宽带订阅总数，按订阅计数。一人可持有多份，不等于使用人数。',values=sorted(totals)))
    return data

if __name__=='__main__':
    v=build()
    if '--build' in sys.argv:dump(P/'extra.json',v)
    assert json.loads((P/'extra.json').read_bytes())==v
    for s in v:print(s['id'],len(s['values']))

