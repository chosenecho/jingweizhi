"""Build a separate candidate and compare coverage against a frozen, fixed denominator."""
import csv,json,math,shutil,sys
from collections import Counter,defaultdict
from pathlib import Path
from sources import BASE,HERE,sha,readjs
sys.path.insert(0,str(HERE.parent/'world-expansion'))
import assemble as prior

OUT=Path('work/phase11-world')
SITE=OUT/'site'
PACKAGES=['lead','agri','tech','digital','mfg','crops']
def packages():
    for group in PACKAGES:
        yield from json.loads(Path(f'work/p11-{group}/extra.json').read_bytes())

def verify_base():
    assert sha(BASE/'data.js')=='2e84448c94c3723ce1e2b9a2b4ed6cba47b1c44b734756ea8f686382dac8098b'
    assert sha(BASE/'site/SHA256SUMS.txt')=='5a6dec46c74e768716c3ed6094ea1206be86d075196c551880700099f4eedd17'

def csvout(filename,head,rows):
    with (OUT/filename).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f)
        writer.writerow(head)
        writer.writerows(rows)

def coverage(d):
    ms=d['metrics']
    ids=list(d['names'])
    core={k for t in d['domains'] for k in t['keys']}
    seen={k:{r['id']:r for r in m['years'].get('2025',[])} for k,m in ms.items()}
    major=[r['id'] for r in ms['NY.GDP.MKTP.CD']['years']['2024'][:20]]
    d['major']=major
    links=defaultdict(list)
    for k,m in ms.items():
        if 'base' in m:links[m['base']].append(k)
    d['alternates']=dict(links)
    summary=[]
    details=[]
    for i in major+sorted(set(ids)-set(major)):
        count=Counter()
        for k,m in ms.items():
            if 'base' in m:continue
            available=i in seen[k]
            choices=[a for a in links[k] if i in seen[a]]
            position='原有' if available else '排除' if '2025' in m['excluded'].get(i,{}) else '缺测' if '2025' in m['years'] else '整年未收录'
            # A second or third source for the same gap counts once.
            method=next((s for s in ('原表','计算','相关口径') if any(ms[a]['kind']==s for a in choices)),'无补充')
            if i=='USA' and k=='NV.IND.MANF.CD':method='已有 BEA 旁证'
            if k in core:count['核心'+('原有' if available else method)]+=1
            count['原有' if available else method]+=1
            if i in major or choices:
                details.append([i,d['names'][i],int(i in major),int(k in core),m['domain'],k,m['label'],position,
                     seen[k].get(i,{}).get('value',''),'原有' if available else method,
                     ' | '.join(a+' '+str(seen[a][i]['value'])+' '+ms[a]['unit']+' '+ms[a]['kind'] for a in choices)])
        summary.append([i,d['names'][i],int(i in major),*[count[prefix+kind] for prefix in ['','核心'] for kind in ('原有','原表','计算','相关口径','已有 BEA 旁证','无补充')]])
    csvout('countries-2025.csv',['代码','国家','前20',*[p+k for p in ['全部','核心'] for k in ['原有','补充原表','独立计算','仅相关口径','原有旁证','仍无补充']]],summary)
    csvout('gaps-2025.csv',['代码','国家','前20','核心','领域','原指标代码','原指标','原状态','原值','可查资料','另列序列及值'],details)
    print('core',len(core),'major',list(map(sum,zip(*(r[3:] for r in summary[:20])))),'all',list(map(sum,zip(*(r[3:] for r in summary)))))
    print('new',Counter(m['kind'] for m in ms.values() if 'base' in m),Counter(m['kind'] for m in ms.values() if 'base' in m for _ in m['years']['2025']))

def main():
    verify_base()
    OUT.mkdir(exist_ok=True)
    if not SITE.exists():shutil.copytree(BASE/'site',SITE)
    elif sha(SITE/'SHA256SUMS.txt')!=sha(BASE/'site/SHA256SUMS.txt'):
        assert (OUT/'data.js').exists() and readjs(OUT/'data.js')['manifest']==sha(SITE/'SHA256SUMS.txt')
    d=readjs(BASE/'data.js')
    cat=readjs(BASE/'site/strength-data.js')
    assert len(cat['metrics'])==380
    for s in packages():
        k,base=s['id'],s['base']
        assert k not in d['metrics'] and base in d['metrics'] and s['values']
        assert len(s['sha'])==64 and s['url'].startswith('https://') and s['terms'] and s['guide']
        v,flags={},{}
        for i,y,num,n in s['values']:
            assert i in d['names'] and y==2025 and i not in v and math.isfinite(num) and isinstance(n,str),(i,k)
            v[i]={'2025':num}
            flags[i]={'2025':n}
        if s.get('kind')=='预测':
            d['projection']=s
            continue
        old=cat['metrics'][base]
        dom=old['domain']
        # Separate relative measures and different statistical populations.
        kind='计算' if '推算' in s['label'] or k in ('ESRI.MANF.ZS','ESRI.MANF.KD.ZG') else '原表'
        kind=s.get('kind',kind)
        if k.startswith('OWID.') or base in ('IT.NET.USER.ZS','AG.YLD.CREL.KG','AG.LND.CREL.HA','AG.LND.ARBL.HA','AG.LND.AGRI.K2') or k=='ESRI.MANF.JPY':
            kind='相关口径'
        assert kind in ('原表','计算','相关口径'),kind
        latest,ranks,excluded=prior.comparison_rows(v,flags,cat['countries'],[2025])
        assert len(ranks['2025'])==len(v) and not excluded,k
        s.update(counts={'2025':len(v)},entities=len(v),obs=len(v),description=s['guide'],kind=kind)
        for field,default in dict(en=s['label'],provider=s['source'],doc=s['url'],doc_sha=None,
             terms_url=None,domain={'population':2,'economy':11,'industry':8,'agriculture':9,'science':12,'energy':7,'infrastructure':4}[d['metrics'][base]['domain']]).items():
            s.setdefault(field,default)
        cat['extra'].append(s)
        m=dict(domain=dom,label=s['label'],unit=s['unit'],topic=old['topic'],years=[2025],core=False,
               rankings=ranks,latest=latest,excluded={},reading=s['guide'])
        if k.startswith('WIPO.PAT.'):
            missing=json.loads(Path('work/p11-tech/patent_missing.json').read_bytes())
            assert set(missing)==set(d['names'])-set(v)
            m['missingNotes']={i:{'2025':dict(reading=x['reason'],note=x['status'] or '')} for i,x in missing.items()}
        cat['metrics'][k]=m
        cat['audit'].append(dict(domain=cat['domains'][dom],id=k,label=s['label'],decision='2025 独立来源 · '+kind,entities=len(v),countries=len(v),years=[2025]))
        domain=d['domains'][dom]
        domain['more'].append(k)
        years={'2025':ranks['2025']}
        src={a:s.get(a) for a in ('source','release','provider','url','terms','terms_url','sha','doc','description')}
        d['metrics'][k]=dict(domain=domain['id'],label=s['label'],unit=s['unit'],topic='2025 补充 · '+kind,years=years,
                   limits=prior.levels(years),guide=s['guide'],origin='2025 独立来源',base=base,kind=kind,excluded={},notes=m.get('missingNotes',{}),source=src)
        d['mapKeys'].append(k)
    prior.BASE=BASE/'site'
    prior.SITE=SITE
    # Avoid multiple full Unicode copies of the catalogue during serialization.
    def stream(path, content, var):
        with path.open('w',encoding='utf8') as f:
            f.write('const '+var+'=')
            json.dump(content,f,ensure_ascii=False,allow_nan=False,separators=(',',':'))
            f.write(';')
    prior.write=stream
    prior.publish_local(cat)
    d['manifest']=sha(SITE/'SHA256SUMS.txt')
    coverage(d)
    prior.write(OUT/'data.js',d,'trial')
    for f in ['index.html','industry.css','industry.js']:shutil.copyfile(HERE.parent/'industry'/f,OUT/f)
    shutil.copyfile(HERE/'coverage.html',OUT/'coverage.html')
    shutil.copytree(BASE/'spatial',OUT/'spatial',dirs_exist_ok=True)
    with (BASE/'report.csv').open(encoding='utf-8-sig') as f:
        header,*rows=csv.reader(f)
    for k,m in d['metrics'].items():
        if 'base' not in m:continue
        values=m['years']['2025']
        src=m['source']
        rows.append([cat['domains'][cat['metrics'][k]['domain']],k,m['label'],m['unit'],m['origin'],src['source'],src['release'],
                  0,0,0,0,len(values),len(values),sum(x['value']==0 for x in values),776,194-len(values),0,src['sha'],src['url']])
    csvout('report.csv',header,rows)
    print('series',len(rows),'points',sum(int(r[12]) for r in rows))

if __name__=='__main__':main()
