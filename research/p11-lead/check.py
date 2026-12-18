"""Read-only verification of the isolated 2025 build, including fixed-denominator counts."""
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
import csv,io,threading,sys,json,shutil,tempfile,gc
from pathlib import Path
from build import BASE,OUT,SITE,HERE,verify_base,packages,readjs,sha,prior

def verify():
    verify_base()
    before=readjs(BASE/'data.js')
    d=readjs(OUT/'data.js')
    ms=d['metrics']
    orig=before['metrics']
    assert len(orig)==380 and all(ms[k]==v for k,v in orig.items())
    assert d['names']==before['names'] and d['usa']==before['usa']
    assert len(d['mapKeys'])==len(set(d['mapKeys']))==len(ms)==413
    assert [k for t in d['domains'] for k in t['keys']]==[k for t in before['domains'] for k in t['keys']]
    added=set(ms)-set(orig)
    report={r['代码']:r for r in csv.DictReader((OUT/'report.csv').read_text('utf-8-sig').splitlines())}
    assert report.keys()==ms.keys()
    for k,m in ms.items():
        assert all(len(m['years'].get(str(y),[]))==int(report[k][str(y)]) for y in range(2021,2026))
    total=0
    for x in packages():
        k=x['id']
        if k=='OWID.DENSITY':
            assert d['projection']==x and k not in ms
            continue
        added.remove(k)
        m=ms[k]
        assert m['base']==x['base'] and m['source']['sha']==x['sha'] and m['unit']==x['unit']
        assert m['guide']==x['guide'] and m['source']['url']==x['url']
        rows=m['years']['2025']
        assert len(rows)==len(x['values'])
        total+=len(rows)
        for j,(i,y,v,n) in enumerate(sorted(x['values'],key=lambda t:(-t[2],t[0]))):
            assert i in d['names'] and y==2025
            assert rows[j]==dict(id=i,year=y,value=v,flag=n,rank=1+sum(r['value']>v for r in rows))
    assert not added and total==1233
    assert sum(len(m['years'].get('2025',[])) for m in ms.values())==22599
    major=[r['id'] for r in orig['NY.GDP.MKTP.CD']['years']['2024'][:20]]
    assert major==d['major']
    scores=list(csv.reader((OUT/'countries-2025.csv').read_text('utf-8-sig').splitlines()))[1:]
    assert len(scores)==194 and [r[0] for r in scores[:20]]==major
    for group,expected in [(scores[:20],[3075,113,12,91,1,4308,767,74,12,64,1,542]),(scores,[21366,504,17,316,1,51516,5792,289,17,221,1,7842])]:
        assert list(map(sum,zip(*[list(map(int,r[3:])) for r in group])))==expected
    main=set(k for t in d['domains'] for k in t['keys'])
    for allowed,expected in [(main,150),(set(orig),216)]:
        gaps={(k,i) for k in allowed for i in major if not any(r['id']==i for r in orig[k]['years'].get('2025',[]))}
        refs={(m['base'],r['id']) for m in ms.values() if 'base' in m for r in m['years']['2025']}
        assert len((gaps & refs)-{('NV.IND.MANF.CD','USA')})==expected
    assert all(sha(OUT/f)==sha(HERE.parent/'industry'/f) for f in ('index.html','industry.js','industry.css'))
    assert sha(OUT/'coverage.html')==sha(HERE/'coverage.html')
    for f in (BASE/'spatial').iterdir():
        if f.is_file():assert sha(f)==sha(OUT/'spatial'/f.name)
    assert sha(SITE/'SHA256SUMS.txt')==d['manifest']
    print('380 unchanged, 33 series / 1233 source rows, 20-country unique gaps, year counts OK',flush=True)

def site():
    def manifest(p):
        return {n:h for h,n in [s.split('  ',1) for s in (p/'SHA256SUMS.txt').read_text().splitlines()]}
    old,current=manifest(BASE/'site'),manifest(SITE)
    assert old.keys()==current.keys() and len(current)==4482
    assert {k for k in old if old[k]!=current[k]}=={'strength-audit.csv','strength-data.js','strength-index.js','library-data.js'}
    for f,h in current.items():assert sha(SITE/f)==h,f
    cat=readjs(SITE/'strength-data.js')
    assert prior.client_bytes(cat)==(SITE/'strength-index.js').read_bytes()
    d=readjs(OUT/'data.js')
    assert cat['metrics'].keys()==d['metrics'].keys()
    for k,m in d['metrics'].items():
        assert all(v==cat['metrics'][k]['rankings'][year] for year,v in m['years'].items())
    for x in packages():
        if x['id']!='OWID.DENSITY':
            item=next(s for s in cat['extra'] if s['id']==x['id'])
            assert item['values']==x['values'] and item['sha']==x['sha']
    print('4482 site files and detailed versus thin index verified',flush=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def browser(name):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(OUT.resolve()))) as srv:
        threading.Thread(target=srv.serve_forever,daemon=True).start()
        engine=getattr(pw,name)
        opts={}
        if name=='firefox' and not Path(engine.executable_path).exists():
            shutil.copytree(Path('work/phase7-urban/runtime')/Path(engine.executable_path).parents[1].name,Path(tmp)/'ff')
            opts['executable_path']=str(Path(tmp)/'ff/firefox/firefox.exe')
        b=engine.launch(**opts)
        for width,url in [(1366,(OUT/'index.html').resolve().as_uri()),(360,f'http://127.0.0.1:{srv.server_port}/index.html')]:
            p=b.new_page(offline=width==1366,viewport=dict(width=width,height=840))
            p.set_default_timeout(20000)
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.goto(url+'?a=JPN&y=2025&view=country')
            p.click('#gaps')
            p.wait_for_selector('#major a')
            assert p.input_value('#country')=='JPN' and p.input_value('#year')=='2025'
            assert p.locator('#major a').count()==20
            p.check('#gap')
            p.fill('#find','NV.IND.MANF.CD')
            assert '121800' in p.inner_text('#rows') and '缺测' in p.inner_text('#rows')
            p.locator('#major a').filter(has_text='日本').click()
            p.wait_for_selector('[data-ref="ESRI.MANF.ZS"]')
            assert '121.8 万亿日元' in p.inner_text('#parallel')
            p.click('[data-ref="ESRI.MANF.ZS"]')
            assert '18.28%' in p.inner_text('#highlight') and '唯一观测' in p.inner_text('#rankTitle')
            p.click('#back')
            p.click('#viewAll')
            deep=width==1366 and name=='chromium'
            count=p.evaluate("""deep=>{
              let n=0;
              for (const k of keys){
                if(!deep&&!metrics[k].base)continue;
                for(const t of Object.keys(metrics[k].years)){
                  y=t;change(k);
                  if($('metric').value!==k||$('year').value!==t||$('all').children.length!==194||
                     $('top').firstChild.dataset.id!==metrics[k].years[t][0].id||
                     /undefined|NaN|Infinity/.test($('observation').textContent+$('legend').textContent))throw Error(k);
                  if(metrics[k].base&&document.documentElement.scrollWidth>innerWidth)throw Error('overflow '+k);
                  n++;
                }
              }
              return n
            }""",deep)
            assert count==(1557 if deep else 33)
            for x in packages():
                k=x['id']
                if k=='OWID.DENSITY' or not deep and k not in ('WIPO.PAT.RESD','ESRI.MANF.ZS','FAO.GIEWS.CEREALS'):continue
                p.evaluate('k=>{y="2025";change(k)}',k)
                with p.expect_download() as file:p.click('#csv')
                export=list(csv.DictReader(io.StringIO(file.value.path().read_text('utf-8-sig'))))
                assert len(export)==194
                rows={r['代码']:r for r in export}
                assert sum(bool(r['数值']) for r in export)==len(x['values'])
                if k.startswith('WIPO.PAT.'):
                    assert '不适用' in rows['BEN']['原表标记'] and not rows['BEN']['数值']
                    assert '未提供' in rows['AFG']['原表标记'] and not rows['AFG']['数值']
                for i,year,value,note in x['values']:
                    r=rows[i]
                    assert r['指标代码']==k and r['年份']=='2025' and r['原表标记']==note
                    assert r['来源摘要']==x['sha'] and float(r['数值'])==value
                    if len(x['values'])==1:assert not r['样本名次']
            p.goto(url+'?m=WIPO.PAT.RESD&y=2025&a=USA&b=JPN&view=country')
            assert '269,583' in p.inner_text('#highlight')
            p.click('#pair>summary')
            p.click('#compare')
            p.wait_for_selector('#exportCompare:enabled')
            assert p.input_value('#compareMetric')=='WIPO.PAT.RESD'
            p.fill('#studyName','WIPO 2025')
            p.click('#studySave')
            p.click('#reset')
            p.locator('#studyList [data-action=open]').click()
            assert p.input_value('#compareMetric')=='WIPO.PAT.RESD' and p.input_value('#year')=='2025'
            assert not errors,errors[:2]
            p.context.close()
            print(name,width,count,'map, CSV, drilldown and saved comparison OK',flush=True)
        b.close()
        srv.shutdown()
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='verify':verify()
    elif mode=='site':site()
    else:browser(mode)
