"""Validate the independent trial against local WDI records and the frozen release."""
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
import threading
import zipfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(sys.argv[1]).resolve()
data = json.loads((root / 'data.js').read_text('utf-8').removeprefix('const trial=')[:-1])
ids = set(data['names'])
metrics = data['metrics']
assert len(ids) == 194 and len(data['mapKeys']) == 42 and len(data['domains']) == 8
assert set(metrics)==set(data['mapKeys'])=={k for d in data['domains'] for k in d['keys']}
original = json.loads((root/'site/strength-data.js').read_text('utf-8').split('=',1)[1].strip().removesuffix(';'))
for domain in data['domains']:
    for key in domain['keys']:
        raw=original['metrics'][key]
        assert metrics[key]['domain']==domain['id'] and not raw['excluded']
        assert metrics[key]['unit']==raw['unit'] and metrics[key]['label']==raw['label']
        assert original['domains'][raw['domain']]==domain['label']
        assert metrics[key]['years']=={str(y):raw['rankings'][str(y)] for y in raw['years']}
wdi = Path('evidence/sources/validation-wdi.zip')
with wdi.open('rb') as f:
    digest = hashlib.file_digest(f, 'sha256').hexdigest()
observed = {}
with zipfile.ZipFile(wdi) as z, z.open('WDICSV.csv') as f:
    reader = csv.reader(io.TextIOWrapper(f, encoding='utf-8-sig', newline=''))
    header = next(reader)
    for rec in reader:
        if rec and rec[1] in ids and rec[3] in metrics:
            for year in metrics[rec[3]]['years']:
                raw = rec[header.index(year)]
                if raw:
                    observed[rec[3], year, rec[1]] = float(raw)
checked = 0
for k,m in metrics.items():
    if m['source']['source'] != 'WDI':
        continue
    assert m['source']['sha'] == digest
    for y, rows in m['years'].items():
        actual = {r['id']:r['value'] for r in rows}
        for code in ids:
            assert actual.get(code) == observed.get((k,y,code)), (k,y,code)
            checked += 1
print('WDI slots',checked,'observed',len(observed),flush=True)


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def session(browser, url, width, full):
    page = browser.new_page(viewport={'width':width,'height':840}, offline=url.startswith('file:'))
    errors = []
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(9000)
    page.goto(url)
    page.wait_for_selector('#top .rank')
    assert page.input_value('#domain')=='population'
    for domain in data['domains']:
        page.select_option('#domain',domain['id'])
        primary=domain['keys'][0]
        assert page.input_value('#metric')==primary and page.input_value('#year')=='2024'
        assert page.inner_text('#topic')==domain['title']
        assert page.locator('#metric option').count()==len(domain['keys'])
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert page.locator('#top .rank').first.get_attribute('data-id')==metrics[primary]['years']['2024'][0]['id']
        if domain['id']=='military':
            page.select_option('#year','2025')
            assert page.inner_text('#rankTitle')=='唯一观测' and page.inner_text('#top small')=='—'
            page.select_option('#year','2024')
    page.select_option('#domain','industry')
    assert '35.1%' in page.inner_text('#observation')
    assert '美国' in page.inner_text('#caution')
    assert '正好相反' in page.text_content('#difference')
    assert not page.locator('.fold[open]').count()
    assert page.locator('.controls :is(button, select)').count()==2
    page.select_option('#metric','TX.VAL.MANF.ZS.UN')
    page.locator('path[data-id="EGY"]').first.click()
    assert page.inner_text('#countryName')=='埃及'
    assert '51.91%' in page.inner_text('#highlight')
    assert page.locator('#domains>details>summary').count()==8
    assert page.locator('#countryName').bounding_box()['y']<840
    page.locator('#domains>details>summary').nth(1).click()
    assert '人均GDP' in page.inner_text('#domains details[open]')
    assert '389059910593.0999' in page.inner_text('#domains details[open]')
    page.locator('#domains>details>summary').nth(6).click()
    page.locator('[data-key="AG.YLD.CREL.KG"]').click()
    assert page.input_value('#domain')=='agriculture' and page.input_value('#metric')=='AG.YLD.CREL.KG'
    assert page.inner_text('#countryName')=='埃及' and page.input_value('#year')=='2024'
    page.select_option('#domain','industry')
    page.select_option('#metric','TX.VAL.MANF.ZS.UN')
    page.select_option('#year','2025')
    assert page.inner_text('#countryName')=='埃及'
    page.locator('#domains>details>summary').nth(3).click()
    assert '本年未收录' in page.inner_text('#domains>details[open]')
    page.reload()
    assert '2025' in page.inner_text('#highlight') and page.inner_text('#countryName')=='埃及'
    page.click('#back')
    assert page.input_value('#metric')=='TX.VAL.MANF.ZS.UN' and page.input_value('#year')=='2025'
    page.select_option('#metric','NV.IND.MANF.CD')
    page.select_option('#year','2024')
    page.locator('#top .rank').nth(2).click()
    assert page.input_value('#left')=='KOR'
    assert page.inner_text('#countryName')=='韩国'
    page.click('#back')
    page.click('#viewAll')
    page.check('#missing')
    assert page.locator('#all tr').count()==27
    page.fill('#find','USA')
    assert page.locator('#all tr').count()==1
    page.locator('#all button').click()
    assert '缺测' in page.inner_text('#highlight')
    page.select_option('#year','2021')
    assert page.locator('#all tr').count()==0
    page.uncheck('#missing')
    page.fill('#find','')
    page.select_option('#metric','USGS.AL.SMELT')
    assert page.input_value('#year')=='2024'
    exports = slots = 0
    for k in data['mapKeys']:
        m=metrics[k]
        if not full and k not in [d['keys'][0] for d in data['domains']]:
            continue
        if page.input_value('#domain')!=m['domain']:
            page.select_option('#domain',m['domain'])
        page.select_option('#metric',k)
        for y,rows in m['years'].items():
            if not full and y!='2024':
                continue
            page.select_option('#year',y)
            assert page.inner_text('#coverage').startswith(str(len(rows))+' /')
            assert not any(x in page.inner_text('#observation') for x in ['undefined','NaN','Infinity'])
            assert page.inner_text('#reading')==m['guide']
            assert page.locator('#legend span').count()==7
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert page.locator('#all tr').count()==194
            with page.expect_download() as evt:
                page.click('#csv')
            with evt.value.path().open(encoding='utf-8-sig',newline='') as f:
                exported=list(csv.DictReader(f))
            expected={r['id']:r for r in rows}
            assert len(exported)==194 and {r['代码'] for r in exported}==ids
            for r in exported:
                item=expected.get(r['代码'])
                assert r['年份']==y and r['指标代码']==k
                assert r['来源摘要']==m['source']['sha']
                if item:
                    assert float(r['数值'])==item['value']
                    assert r['样本名次']==(str(item['rank']) if len(rows)>1 else '')
                    assert r['原表标记']==item['flag']
                else:
                    assert r['数值']==r['样本名次']=='' and r['状态']=='缺测'
            exports+=1
            slots+=len(exported)
    k='NV.IND.MANF.KD.ZG'
    page.select_option('#domain','industry')
    page.select_option('#metric',k)
    page.select_option('#year','2023')
    page.click('#pair>summary')
    page.select_option('#left','IND')
    page.select_option('#right','KOR')
    page.reload()
    assert [page.input_value('#'+i) for i in ('metric','year','left','right')]==[k,'2023','IND','KOR']
    trial=page.url
    for link,sel in [('profile','#profileNav a'),('directory','#countryFilter'),('spatial','#metricName')]:
        if link!='profile':
            page.locator('#pair').evaluate('el=>el.open=true')
        page.click('#'+link)
        page.wait_for_load_state('load')
        page.wait_for_selector(sel)
        assert 'id=IND' in page.url
        if link=='directory':
            page.wait_for_selector('#dirResults tbody tr')
            assert page.input_value(sel)=='IND'
        elif link=='profile':
            assert 'y=2023' in page.locator(sel).first.get_attribute('href')
        else:
            page.wait_for_function("document.querySelector('#mapYear').textContent==='2023'")
            assert '实际增速' in page.inner_text(sel)
        page.goto(trial)
    page.locator('#pair').evaluate('el=>el.open=true')
    page.click('#compare')
    page.wait_for_selector('#exportCompare:enabled')
    assert page.input_value('#compareMetric')==k and page.input_value('#year')=='2023'
    assert '印度' in page.inner_text('#chosen') and '韩国' in page.inner_text('#chosen')
    page.fill('#studyName','工业格局核验')
    page.click('#studySave')
    page.click('#reset')
    page.click('#studyList [data-action=open]')
    assert page.input_value('#compareMetric')==k and page.input_value('#year')=='2023'
    assert '印度' in page.inner_text('#chosen') and '韩国' in page.inner_text('#chosen')
    assert not errors,errors
    page.context.close()
    print(browser.browser_type.name,url.split(':')[0],width,exports,'downloads',slots,'rows, reopen OK',flush=True)


with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root))) as server, tempfile.TemporaryDirectory() as tmp:
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as w:
            for engine in (w.chromium,w.firefox):
                exe = Path(engine.executable_path)
                if engine==w.firefox and not exe.exists():
                    runtime=Path('work/phase7-urban/runtime')/exe.parents[1].name
                    shutil.copytree(runtime,Path(tmp)/'ff')
                    exe=Path(tmp)/'ff/firefox/firefox.exe'
                browser=engine.launch(executable_path=str(exe) if engine==w.firefox else None)
                session(browser,(root/'index.html').as_uri(),1366,engine==w.chromium)
                session(browser,f'http://127.0.0.1:{server.server_port}/index.html',360,False)
                browser.close()
    finally:
        server.shutdown()
