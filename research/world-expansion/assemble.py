"""Assemble an isolated research candidate. The original site and curated release remain unchanged."""
from pathlib import Path
from collections import Counter
from statistics import quantiles
import csv, hashlib, json, math, shutil, sys
from extract import BASE, OUT, read_js

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT), str(ROOT/'research/industry')]
from src.jingweizhi.indicators.build import comparison_rows
from src.jingweizhi.indicators.client import client_bytes
from topics import TOPICS

SITE=OUT/'site'
def read(path):return json.loads(path.read_text('utf-8-sig'))
def write(path, data, var=None):
    raw=json.dumps(data,allow_nan=False,ensure_ascii=False,separators=(',',':'))
    path.write_text(('const '+var+'='+raw+';') if var else raw,encoding='utf8')
def sha(file):return hashlib.sha256(file.read_bytes()).hexdigest()

def classify(k,item):
    if k.startswith(('IT.', 'SH.H2O.', 'SH.STA.', 'LP.', 'EG.CFT.', 'ESTAT.COFOG6')):return 7
    if k.startswith(('SM.', 'VC.', 'SL.EMP.', 'SL.TLF.', 'SH.', 'ESTAT.COFOG7','ESTAT.COFOG10')):return 0
    if k.startswith(('ER.', 'EN.GHG.', 'NY.ADJ.D', 'ESTAT.COFOG5')):return 5
    if k.startswith('TM.VAL.AGRI.'):return 6
    return {1:5,2:0,3:7,4:7,5:7,6:7,7:5,8:2,9:6,10:1,11:1,12:3,13:4,14:0,15:1}[item['domain']]

def topic(k,i,cat):
    options=cat['domain_config'][i]['topics']
    if i==0: pos=1 if k.startswith(('SH.','ESTAT.','SP.DYN.LE00.')) else 2 if k.startswith(('SL.','SM.','VC.')) else 0
    elif i==1:pos=0 if k.startswith(('NE.EXP','NE.IMP','NE.RSB','TX.','TM.','BX.','BM.','DT.ODA','DC.')) else 1 if k.startswith(('FB.','FM.','DT.','NE.GDI')) else 2
    elif i==2:pos=2 if k.startswith(('WSA.','OICA.')) else 1 if 'MNF.' in k or 'MANF.ZS' in k else 0
    elif i==3:pos=0 if k.startswith(('SE.','ESTAT.')) else 2 if k.startswith(('TX.','TM.','BX.')) else 1
    elif i==4:pos=0
    elif i==5:pos=3 if k.startswith('EG.ELC.') else 1 if k.startswith('EG.') else 4 if k.startswith(('EN.','NY.')) else 0
    elif i==6:pos=0 if k.startswith('AG.') else 2 if k.startswith('NV.') else 1
    elif k.startswith('IT.'):pos=0
    elif k.startswith(('SH.','EG.','ESTAT.COFOG')):pos=2
    elif any(s in k for s in ('RAIL','ROAD','TRACKS')) or k in {'ITF.FREIGHT.TKM.HIRING','ITF.FREIGHT.TKM.OWN'}:pos=1
    else:pos=3
    return options[pos]

def extend(cat,world):
    old=set(cat['metrics'])
    entities=world['ent']
    origin={k:'原比较目录' for k in old}
    meta={**world['metrics'],**{x['id']:x for x in cat['extra']}}
    additions=[(v,'站内转入') for k,v in world['metrics'].items() if k not in old]
    for path in [OUT/'wdi.json',*(Path('work/phase10-'+name)/'extra.json' for name in ('sources','steel','cars','rd'))]:
        for v in read(path):
            assert v['id'] not in meta and len(v['sha'])==64 and v['terms'] and v['url'].startswith('https://')
            meta[v['id']]=v
            additions.append((v,'新接入原件序列'))
    for item,src in additions:
        k=item['id']
        i=classify(k,item)
        if src=='站内转入':
            by={id:world['obs'].get(id,{}).get(k,{}) for id in entities}
            flags={id:world['flags'].get(id,{}).get(k,{}) for id in entities}
        else:
            by,flags={},{}
            for iso,y,v,note in item['values']:
                assert iso in entities and 2021<=y<=2025 and math.isfinite(v) and isinstance(note,str)
                series=by.setdefault(iso,{})
                assert str(y) not in series
                series[str(y)]=v
                flags.setdefault(iso,{})[str(y)]=note
            item.update(obs=len(item['values']),entities=len(by),counts=dict(Counter(str(v[1]) for v in item['values'])))
        years=sorted({int(y) for s in by.values() for y in s})
        latest,groups,excluded=comparison_rows(by,flags,cat['countries'],years)
        if not groups['latest']:
            print('no ranked data',k)
            continue
        if src!='站内转入':cat['extra'].append(item)
        origin[k]=src
        label='人均GDP·2015年不变价' if k=='NY.GDP.PCAP.KD' else item['label']
        metric=dict(domain=i,label=label,unit=item['unit'],topic=topic(k,i,cat),years=years,core=False,
                    rankings=groups,latest=latest,excluded=excluded)
        if k=='OICA.VEHICLES':
            notes=read(Path('work/phase10-cars/missing-notes.json'))
            metric['missingNotes']={iso:{y:dict(note=t,reading='原表未报告') if isinstance(t,str) else t for y,t in vals.items()} for iso,vals in notes.items()}
        cat['metrics'][k]=metric
        cat['audit'].append(dict(domain=cat['domains'][i],id=k,label=label,decision=src,entities=len(latest),
                                 countries=len(groups['latest']),years=years))
    resolved={'WSA.CRUDE.STEEL':'粗钢产量','OICA.VEHICLES':'机动车产量','UIS.EXPPPP.CONST':'研发支出总额'}
    done={v for k,v in resolved.items() if k in cat['metrics']}
    cat['audit']=[r for r in cat['audit'] if r['id'] or r['label'] not in done]
    return origin,meta

def publish_local(c):
    write(SITE/'strength-data.js',c,'STRENGTH_DATA')
    (SITE/'strength-index.js').write_bytes(client_bytes(c))
    with (SITE/'strength-audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['领域','指标代码','指标','处理','有值实体数','有值国家数','观测年份'])
        for r in c['audit']:w.writerow([r['domain'],r['id'],r['label'],r['decision'],r['entities'],r['countries'],' '.join(map(str,r['years']))])
    lib=read_js(BASE/'library-data.js')
    for entry in lib['files']:
        if entry['file'].startswith('strength-'):
            f=SITE/entry['file']
            entry.update(bytes=f.stat().st_size,sha256=sha(f))
    write(SITE/'library-data.js',lib,'LIBRARY')
    files={p:h for h,p in (line.split('  ',1) for line in (BASE/'SHA256SUMS.txt').read_text().splitlines())}
    for p in ('strength-data.js','strength-index.js','strength-audit.csv','library-data.js'):files[p]=sha(SITE/p)
    (SITE/'SHA256SUMS.txt').write_bytes(''.join(h+'  '+p+'\n' for p,h in files.items()).encode())

def levels(rows):
    # Identical thresholds across years. Repeated quantiles are collapsed.
    numbers=sorted(r['value'] for group in rows.values() for r in group)
    unique=sorted(set(numbers))
    if len(unique)<5:return unique[1:]
    cuts=quantiles(numbers,n=5,method='inclusive')
    if len(set(cuts))<4 or cuts[0]==numbers[0]:
        cuts=quantiles(unique,n=5,method='inclusive')
    return sorted(set(float(f'{x:.4g}') for x in cuts if numbers[0]<x<numbers[-1]))

def main():
    assert sha(BASE/'SHA256SUMS.txt')=='b3753efbe09a36a92f6dd77efe7704c2bd87a5b69290b267353ead7fdc86d4b2'
    if not SITE.exists():
        shutil.copytree(BASE,SITE)
    if sha(SITE/'SHA256SUMS.txt')!=sha(BASE/'SHA256SUMS.txt'):
        assert (OUT/'data.js').exists() and read_js(OUT/'data.js')['manifest']==sha(SITE/'SHA256SUMS.txt')
    cat=read_js(BASE/'strength-data.js')
    world=read_js(BASE/'nations.js')
    origin,meta=extend(cat,world)
    publish_local(cat)
    domains=[]
    metrics={}
    picks=[
        ['EN.POP.DNST','SP.RUR.TOTL','SP.POP.DPND.OL'],
        ['NY.GDP.PCAP.KD','NY.GDP.PCAP.KD.ZG','NE.TRD.GNFS.ZS','NE.EXP.GNFS.ZS','NE.IMP.GNFS.ZS'],
        ['WSA.CRUDE.STEEL','OICA.VEHICLES','NV.IND.MANF.KD','NV.IND.TOTL.CD','NV.MNF.MTRN.ZS.UN'],
        ['UIS.EXPPPP.CONST','UIS.EXPPPP.CUR','BX.GSR.CCIS.CD','TX.MNF.TECH.ZS.UN'],
        ['MS.MIL.XPND.GD.ZS','MS.MIL.XPND.CD','MS.MIL.XPND.ZS'],
        ['EG.USE.COMM.FO.ZS','EIA.GAS.PROD','EIA.COAL.PROD'],
        ['AG.LND.CREL.HA','AG.PRD.FOOD.XD','AG.CON.FERT.ZS'],
        ['EG.ELC.ACCS.ZS','EG.CFT.ACCS.ZS','ESTAT.RAILKM','ITF.FREIGHT.TKM.RAIL','IT.NET.BBND']]
    for i,conf in enumerate(cat['domain_config']):
        title,selected=TOPICS[conf['id']]
        if i==4:title='国防支出与经济规模'
        allkeys=[k for k,m in cat['metrics'].items() if m['domain']==i]
        extra=[k for k in picks[i] if k in allkeys]
        chosen=extra+list(selected) if i==4 else list(selected)+extra
        remaining=sorted(set(allkeys)-set(chosen),key=lambda k:(cat['metrics'][k]['topic'],k))
        domains.append(dict(id=conf['id'],label=conf['label'],keys=chosen,more=remaining,title=title))
        for k in chosen+remaining:
            m=cat['metrics'][k]
            source=meta[k]
            years={str(y):m['rankings'][str(y)] for y in m['years'] if m['rankings'][str(y)]}
            limits,guide=selected.get(k,(None,None))
            if limits is None:
                limits=levels(years)
                guide=m.get('reading') or (m['label']+' · '+m['unit']+'。'+source['source']+'，'+source['release']+'。')
                if k.startswith('UIS.EXPPPP.'):guide='原表单位为千国际元，按购买力平价列示。跨年看实际变化时请选 2017 年不变价。'
                if k.startswith('MS.MIL.XPND.'):guide='SIPRI 年度军费，经世界银行收录。与欧洲政府职能分类口径不同，保留各自来源和标记。'
                if k=='EG.ELC.ACCS.ZS':guide='按服务可及人口统计。印度的预测标记按原比较规则排除。乍得 2024 年全国值低于城乡两项，需核查原表口径与时点。'
                if k=='WSA.CRUDE.STEEL':guide='按世界钢铁协会逐年公布的主要生产国表，重叠年份取后版。原表估计标记与版本信息见逐国表。'
                if k=='OICA.VEHICLES':guide='OICA 年度机动车生产表。统计范围随国家而异，部分只计乘用车或缺报，原表零值与未报告分列。'
                guide+=' 色阶按历年合并分位点固定，分界重合时参考去重值。'
            excluded={id:{y:dict(reason=t,value=world['obs'][id][k][y],flag=world['flags'][id][k][y])
                          for y,t in reasons.items()} for id,reasons in m['excluded'].items()}
            metrics[k]=dict(domain=conf['id'],label=m['label'],unit=m['unit'],topic=m['topic'],years=years,
                limits=limits,guide=guide,origin=origin[k],excluded=excluded,notes=m.get('missingNotes',{}),
                source={a:source.get(a) for a in ('source','release','provider','url','terms','terms_url','sha','doc','description')})
    assert set(metrics)==set(cat['metrics'])
    trial=dict(metrics=metrics,domains=domains,mapKeys=list(metrics),scope=cat['scope'],manifest=sha(SITE/'SHA256SUMS.txt'),
               coverage=True,spatial=True,
               usa=read(Path('work/phase10-sources/usa.json')),names={k:world['ent'][k][0] for k in cat['countries']})
    write(OUT/'data.js',trial,'trial')
    with (OUT/'report.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['领域','代码','指标','单位','批次','来源','版本',*range(2021,2026),'五年可比','其中零值','整年未收录位置','年内缺测','排除','原件摘要','原表'])
        for k,m in metrics.items():
            n=sum(map(len,m['years'].values()))
            zeros=sum(r['value']==0 for rows in m['years'].values() for r in rows)
            excluded=sum(map(len,m['excluded'].values()))
            source=m['source']
            w.writerow([cat['domains'][cat['metrics'][k]['domain']],k,m['label'],m['unit'],m['origin'],
                        source['source'],source['release'],*[len(m['years'].get(str(y),[])) for y in range(2021,2026)],
                        n,zeros,(5-len(m['years']))*194,194*len(m['years'])-n-excluded,excluded,source['sha'],source['url']])
    for name in ['index.html','industry.js','industry.css']:shutil.copyfile(ROOT/'research/industry'/name,OUT/name)
    shutil.copyfile(Path(__file__).with_name('coverage.html'),OUT/'coverage.html')
    shutil.copytree('work/phase10-spatial/view',OUT/'spatial',dirs_exist_ok=True)
    print(len(metrics),Counter(origin.values()))
    print('unusual scales',[(k,len(m['limits'])) for k,m in metrics.items() if len(m['limits'])!=4][:20])
    print('exclusions',[k for k,m in metrics.items() if m['excluded']])
    print('missing metadata',[(k,meta[k].get('terms')) for k in metrics if not meta[k].get('terms') or not meta[k].get('sha')])

if __name__=='__main__':main()
