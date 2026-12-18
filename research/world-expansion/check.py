"""Read-only end-to-end verification on the integrated local research candidate."""
from pathlib import Path
import csv,sys,io,json,hashlib,threading,tempfile,shutil
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import parse_qs,urlparse
from playwright.sync_api import sync_playwright
from assemble import OUT, BASE, SITE, ROOT, read_js, sha, client_bytes, read
sys.path.insert(0,str(ROOT/'research/world-audit'))
from audit import check_wdi

def census():
    trial=read_js(OUT/'data.js')
    old=read_js(BASE/'strength-data.js')
    cat=read_js(SITE/'strength-data.js')
    world=read_js(SITE/'nations.js')
    assert len(cat['metrics'])==len(trial['metrics'])==380
    assert set(cat['countries'])==set(old['countries'])==set(trial['names'])
    assert all(cat['metrics'][k]==m for k,m in old['metrics'].items())
    assert cat['extra'][:len(old['extra'])]==old['extra']
    for k,base in [('SP.DYN.LE00.FE.IN','SP.DYN.LE00.IN'),('SP.DYN.LE00.MA.IN','SP.DYN.LE00.IN'),
                   ('ITF.FREIGHT.TKM.HIRING','ITF.FREIGHT.TKM.ROAD'),('ITF.FREIGHT.TKM.OWN','ITF.FREIGHT.TKM.ROAD')]:
        assert trial['metrics'][k]['topic']==old['metrics'][base]['topic']
    assert client_bytes(cat)==(SITE/'strength-index.js').read_bytes()
    assert sha(SITE/'SHA256SUMS.txt')==trial['manifest']
    def manifest(folder):
        return {p:h for h,p in (l.split('  ',1) for l in (folder/'SHA256SUMS.txt').read_text().splitlines())}
    previous,current=manifest(BASE),manifest(SITE)
    assert set(previous)==set(current) and len(current)==4482
    assert {k for k in previous if previous[k]!=current[k]}=={'strength-data.js','strength-index.js','strength-audit.csv','library-data.js'}
    for name,h in current.items():
        assert sha(SITE/name)==h,name
    for name in ['index.html','industry.js','industry.css']:
        assert sha(OUT/name)==sha(ROOT/'research/industry'/name)
    assert sha(OUT/'coverage.html')==sha(Path(__file__).with_name('coverage.html'))
    for path in [OUT/'wdi.json',*(Path('work/phase10-'+name)/'extra.json' for name in ('sources','steel','cars','rd'))]:
        for item in read(path):
            actual=next(m for m in cat['extra'] if m['id']==item['id'])
            assert all(actual[k]==v for k,v in item.items()),item['id']
    for item in cat['extra']:
        k=item['id']
        assert k not in world['metrics']
        world['metrics'][k]=item
        for iso,y,v,n in item['values']:
            world['obs'].setdefault(iso,{}).setdefault(k,{})[str(y)]=v
            world['flags'].setdefault(iso,{}).setdefault(k,{})[str(y)]=n
    info,errors=check_wdi(world['metrics'],world['obs'],cat['countries'])
    print('WDI',info,flush=True)
    assert not errors,errors[:4]
    report={r['代码']:r for r in csv.DictReader((OUT/'report.csv').read_text('utf-8-sig').splitlines())}
    total=0
    for k,m in trial['metrics'].items():
        formal=cat['metrics'][k]
        assert m['unit']==formal['unit'] and m['source']['sha']==world['metrics'][k]['sha']
        assert formal['excluded']=={i:{y:n['reason'] for y,n in val.items()} for i,val in m['excluded'].items()}
        for y in map(str,range(2021,2026)):
            rows=m['years'].get(y,[])
            assert rows==formal['rankings'].get(y,[])
            assert len(rows)==int(report[k][y])
            vals=[]
            for iso in cat['countries']:
                v=world['obs'].get(iso,{}).get(k,{}).get(y)
                if v is None or y in formal['excluded'].get(iso,{}):continue
                vals.append((v,iso,world['flags'].get(iso,{}).get(k,{}).get(y,'')))
            vals.sort(key=lambda v:(-v[0],v[1]))
            assert len(vals)==len(rows),(k,y)
            for j,(v,i,note) in enumerate(vals):
                if not j or vals[j-1][0]!=v:rank=j+1
                assert rows[j]==dict(id=i,value=v,flag=note,year=int(y),rank=rank),(k,i,y)
            total+=len(rows)
    assert total==198453
    print('integrity 4482 files, 206 unchanged,',total,'ranks',flush=True)

class Local(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def walkthrough(browser,url,width,deep):
    p=browser.new_page(viewport=dict(width=width,height=820),offline=url.startswith('file:'))
    p.set_default_timeout(18000)
    errors=[]
    p.on('pageerror',lambda err:errors.append(str(err)))
    p.goto(url+'?m=NV.IND.MANF.CD&a=USA&view=country&y=2024')
    assert '缺测' in p.inner_text('#highlight') and '2,882,537' in p.inner_text('#supplement')
    p.click('#gaps')
    p.wait_for_selector('#rows a')
    assert p.input_value('#country')=='USA' and p.input_value('#year')=='2024'
    p.select_option('#year','2025')
    p.check('#gap')
    assert p.locator('#rows tr').count()==p.evaluate("Object.values(trial.metrics).filter(m=>!m.years[2025]?.some(r=>r.id==='USA')).length")
    p.select_option('#year','2024')
    p.select_option('#country','IND')
    p.fill('#find','EG.ELC.ACCS.ZS')
    assert '排除' in p.inner_text('#rows')
    p.click('#rows a')
    p.wait_for_selector('#countryName')
    assert '印度' in p.inner_text('#countryName') and '排除' in p.inner_text('#highlight')
    p.click('#places')
    p.locator('#heading').filter(has_text='印度').wait_for()
    assert p.input_value('#country')=='IND'
    p.goto(url+'?a=EGY&view=country')
    p.locator('#domains>details[data-domain=agriculture]>summary').click()
    p.click('[data-key="AG.YLD.CREL.KG"]')
    assert p.input_value('#domain')=='agriculture' and p.inner_text('#countryName')=='埃及'
    p.click('#back')
    p.click('#viewAll')
    p.check('#missing')
    p.uncheck('#missing')
    if deep:
        p.set_default_timeout(120000)
        checked=p.evaluate("""()=> {
          let checked=0;
          for(const k of keys){
            for(const year of Object.keys(metrics[k].years)){
              y=year; change(k);
              const items=metrics[k].years[y];
              if($('metric').value!==k||$('year').value!==year||$('domain').value!==metrics[k].domain||
                $('all').children.length!==194||!$('coverage').textContent.startsWith(items.length+' /')||
                $('top').firstChild.dataset.id!==items[0].id||$('legend').textContent.match(/undefined|NaN|Infinity/)||
                $('observation').textContent.match(/undefined|NaN|Infinity/))throw Error(k+' '+y);
              checked++;
            }
          }
          return checked
        }""")
        print('rendered',checked,flush=True)
        assert checked==1524
    cases=['MS.MIL.XPND.GD.ZS','ESTAT.COFOG2','WSA.CRUDE.STEEL','OICA.VEHICLES','UIS.EXPPPP.CONST',
           'NY.GDP.PCAP.KD','EG.ELC.ACCS.ZS','SP.URB.GROW','ITF.FREIGHT.TKM.RAIL','EIA.COAL.PROD','AG.LND.CREL.HA']
    for key in cases:
        year={'ESTAT.COFOG2':'2025','SP.URB.GROW':'2022'}.get(key,'2024')
        p.evaluate('([k,year])=>{y=year;change(k)}',[key,year])
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),key
        with p.expect_download() as download:p.click('#csv')
        exported=list(csv.DictReader(io.StringIO(download.value.path().read_text('utf-8-sig'))))
        assert len(exported)==194
        rows={r['代码']:r for r in exported}
        facts=p.evaluate('()=>metrics[key].years[y]')
        for item in facts:
            rec=rows[item['id']]
            assert float(rec['数值'])==item['value'] and rec['原表标记']==item['flag']
            assert rec['指标代码']==key and rec['年份']==year
            assert rec['样本名次']==(str(item['rank']) if len(facts)>1 else '')
        if key=='EG.ELC.ACCS.ZS':assert rows['IND']['状态']=='按口径排除' and not rows['IND']['数值']
        if key=='OICA.VEHICLES':assert 'N/A' in rows['UKR']['原表标记']
        if key=='SP.URB.GROW':assert 'break' in rows['SYC']['原表标记']
    for key in (['MS.MIL.XPND.GD.ZS','WSA.CRUDE.STEEL','OICA.VEHICLES','UIS.EXPPPP.CONST','NV.IND.MANF.KD','NY.GDP.PCAP.KD'] if deep else ['MS.MIL.XPND.GD.ZS']):
        p.goto(url+'?m='+key+'&a=DEU&b=USA&y=2024&view=country')
        p.click('#pair>summary')
        p.click('#compare')
        p.wait_for_selector('#exportCompare:enabled')
        assert p.input_value('#compareMetric')==key and p.input_value('#year')=='2024'
        p.fill('#studyName',key)
        p.click('#studySave')
        p.click('#reset')
        # Other studies may include this key in their secondary source list.
        entry=p.locator('#studyList li').filter(has=p.get_by_role('heading',name=key,exact=True))
        entry.locator('[data-action=open]').click()
        assert p.input_value('#compareMetric')==key and p.input_value('#year')=='2024',key
    assert not errors,errors[:4]
    p.context.close()
    print(browser.browser_type.name, width,'offline' if url.startswith('file:') else 'HTTP','OK',flush=True)

if __name__=='__main__':
    census()
    with ThreadingHTTPServer(('127.0.0.1',0),partial(Local,directory=str(OUT.resolve()))) as server, tempfile.TemporaryDirectory() as tmp:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            with sync_playwright() as pw:
                for engine in [pw.chromium,pw.firefox]:
                    opts={}
                    if engine==pw.firefox and not Path(engine.executable_path).exists():
                        shutil.copytree(Path('work/phase7-urban/runtime')/Path(engine.executable_path).parents[1].name,Path(tmp)/'ff')
                        opts['executable_path']=str(Path(tmp)/'ff/firefox/firefox.exe')
                    b=engine.launch(**opts)
                    walkthrough(b,(OUT/'index.html').resolve().as_uri(),1366,engine==pw.chromium)
                    walkthrough(b,f'http://127.0.0.1:{server.server_port}/index.html',360,False)
                    b.close()
        finally:
            server.shutdown()
