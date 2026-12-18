"""Offline and local-HTTP acceptance for the remote-sensing browser experience."""
from pathlib import Path
import os
import argparse, json, re, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from playwright.sync_api import expect, sync_playwright


def load_data(root):
    text=(root/'remote-sensing-data.js').read_text('utf8').strip()
    match=re.fullmatch(r'const REMOTE_SENSING_DATA=(.*);',text,re.S)
    if not match: raise AssertionError('Unexpected remote-sensing-data.js wrapper')
    return json.loads(match.group(1))


def run(path):
    root=Path(path).resolve(); data=load_data(root); records=data['records']; checks=[]; errors=[]
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None, args=['--enable-unsafe-swiftshader'])
            for mode,base in [('offline',root.as_uri()+'/'),('http',f'http://127.0.0.1:{server.server_port}/')]:
                context=browser.new_context(); page=context.new_page(); page.on('pageerror',lambda e:errors.append(str(e)))
                externals=[]; page.on('request',lambda req: externals.append(req.url) if not req.url.startswith(('file:','http://127.0.0.1')) else None)
                country=max({r['country'] for r in records},key=lambda c:sum(r['country']==c for r in records))
                page.goto(base+'profile.html?id='+country)
                entry=page.locator('#countryConnections a[href*="remote-sensing.html"]')
                expect(entry).to_have_count(1); entry.click()
                expect(page.locator('#rsCountry')).to_have_value(country)
                page.select_option('#rsPageSize','12')
                if sum(r['country']==country for r in records)>12:
                    page.click('#rsNext'); page.reload()
                    expect(page.locator('#rsPage')).to_contain_text('第 2 /')
                    expect(page.locator('#rsCountry')).to_have_value(country)
                page.goto(base+'remote-sensing.html?cloud=7&size=bogus&page=-2')
                expect(page.locator('#rsCloud')).to_have_value('100')
                expect(page.locator('#rsPageSize')).to_have_value('12')
                page.goto(base+'profile.html?id=ALA')
                expect(page.locator('#countryConnections a[href*="remote-sensing.html"]')).to_have_count(0)
                page.goto(base+'remote-sensing.html'); expect(page.locator('.remote-card')).to_have_count(min(12,len(records)))
                expect(page.locator('#rsCount')).to_contain_text(f'{len(records)}')
                page.select_option('#rsCategory','港口'); expect(page.locator('#rsCount')).to_contain_text(str(sum(r['category']=='港口' for r in records)))
                page.select_option('#rsCountry','JPN'); expect(page.locator('#rsCount')).to_contain_text('找到 0 /')
                expect(page.locator('#rsTable .rs-empty')).to_be_visible(); page.click('[data-rs-reset]')
                page.select_option('#rsPageSize','48'); page.select_option('#rsSort','cloud')
                expect(page.locator('.remote-card')).to_have_count(min(48,len(records)))
                if len(records)>48:
                    page.click('#rsNext'); expect(page.locator('#rsPage')).to_contain_text('第 2 /')
                    page.click('#rsPrev')
                page.select_option('#rsCloud','5'); expect(page.locator('#rsCount')).to_contain_text('找到 ')
                with page.expect_download() as dl: page.click('#rsSaveScenes')
                exported=Path(dl.value.path()).read_text('utf-8-sig')
                assert len(exported.splitlines())==int(re.search(r'找到 (\d+)',page.locator('#rsCount').inner_text()).group(1))+1
                page.select_option('#rsCloud','100'); page.click('.remote-card button[data-rs-scene]')
                assert page.locator('#rsMap svg').count()==1
                assert '整景范围' in page.locator('#rsMapInfo').inner_text()
                page.click('#rsMapScale'); expect(page.locator('#rsMapScale')).to_have_attribute('aria-pressed','true')
                page.locator('.remote-card').first.locator('details summary').click()
                assert '场景编号' in page.locator('.remote-card').first.inner_text()
                assert page.locator('#rsEstimates .rs-threshold').count()==len(data['estimates'])
                if data['estimates']:
                    body=page.locator('#rsEstimates').inner_text()
                    for value in ['> -0.1','> 0','> 0.1','有效覆盖','SCL 第 7 类','并非设施边界']: assert value in body,value
                    with page.expect_download() as dl: page.click('#rsSaveEstimates')
                    assert 'threshold_sensitivity_pct' in Path(dl.value.path()).read_text('utf-8-sig')
                page.set_viewport_size({'width':360,'height':780}); page.wait_for_timeout(100)
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), 'mobile horizontal overflow'
                assert not externals, f'unexpected external request {externals}'
                checks.append(f'{mode}: dynamic cards, search filters, pagination, map, exports, estimate warnings, mobile, no external requests')
                context.close()
            browser.close()
    finally:
        server.shutdown(); thread.join(); server.server_close()
    assert not errors, errors
    print('\n'.join(checks)); print('Remote sensing browser acceptance passed; no page errors')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('root',nargs='?',default='candidate-strength-v5');run(parser.parse_args().root)

