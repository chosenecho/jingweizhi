"""Browser acceptance for the eight-domain browsing workflow, offline and HTTP."""
from pathlib import Path
import argparse,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import expect, sync_playwright
from src.jingweizhi.indicators.build import parse

def run(root):
 root=Path(root).resolve();errors=[];checks=[]
 scenes=parse(root/'remote-sensing-data.js')['records']
 data=parse(root/'directory-data.js');org_count=sum(r['category']=='国际组织' for r in data['records'])+sum(r[0]=='国际组织' for r in data['supplement'])
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
 t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(args=['--enable-unsafe-swiftshader'])
   for mode,base in [('offline',root.as_uri()+'/'),('http','http://127.0.0.1:'+str(server.server_port)+'/')]:
    context=browser.new_context(offline=mode=='offline');page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    for id in ['JPN','USA','DEU','SOM','ABW']:
     page.goto(base+'profile.html?id='+id);page.wait_for_selector('.strength-domain');assert page.locator('.strength-domain').count()==8
     checks.append(mode+' profile '+id)
    page.goto(base+'directory.html?id=JPN&kind=军事基地');rows=page.locator('#dirResults tbody tr');expect(rows).to_have_count(100)
    page.click('#dirNext');assert '第 2 /' in page.locator('#dirPage').inner_text()
    directory=parse(root/'directory-data.js')
    us=sum(r['category']=='军事基地' and 'USA' in (r['host'],r['user']) for r in directory['records'])+sum(r[0]=='军事基地' and 'USA' in (r[2],r[7] if len(r)>7 else None) for r in directory['supplement'])
    page.select_option('#countryFilter','USA');expect(rows).to_have_count(min(100,us))
    assert page.locator('#dirMap path[fill="#126b65"]').count()>0
    page.fill('#dirSearch','横田');page.wait_for_timeout(300);expect(rows).to_have_count(1)
    with page.expect_download() as export:page.click('#dirSave')
    assert '横田' in export.value.path().read_text('utf-8-sig')
    orgs=[(r['host'],r['user']) for r in directory['records'] if r['category']=='国际组织']+[(r[2],r[7] if len(r)>7 else None) for r in directory['supplement'] if r[0]=='国际组织']
    page.click('#dirClear');page.select_option('#kindFilter','国际组织');expect(rows).to_have_count(min(100,len(orgs)))
    page.select_option('#countryFilter','JPN');expect(rows).to_have_count(min(100,sum('JPN' in r for r in orgs)))
    page.select_option('#countryFilter','VAT');expect(rows).to_have_count(min(100,sum('VAT' in r for r in orgs)));page.fill('#dirSearch','__no_matching_directory_record__');expect(rows).to_have_count(0);assert page.is_disabled('#dirSave')
    page.click('#dirClear');page.select_option('#kindFilter','能源设施');page.fill('#dirSearch','');page.wait_for_timeout(300);page.locator('[data-source="power"]').first.click();assert '历史' in page.locator('dialog').inner_text()
    checks.append(mode+' bulk directory country/map/search/export/EU/NATO/pagination/proof')
    page.goto(base+'remote-sensing.html');expect(page.locator('.remote-card')).to_have_count(12);expect(page.locator('#rsCount')).to_contain_text(f' / {len(scenes)} 个场景')
    page.select_option('#rsCategory','港口');expect(page.locator('.remote-card')).to_have_count(12);expect(page.locator('#rsCount')).to_contain_text(f"找到 {sum(r['category']=='港口' for r in scenes)} /")
    page.select_option('#rsCountry','JPN');expect(page.locator('.remote-card')).to_have_count(0)
    page.select_option('#rsCategory','');page.select_option('#rsCountry','');page.fill('#rsQuery','haneda');expect(page.locator('.remote-card')).to_have_count(min(12,sum('haneda' in (r['name']+' '+r['id']).lower() for r in scenes)))
    page.fill('#rsQuery','')
    assert '东京多摩川与城区' in page.locator('#rsEstimates').inner_text() and '0.214' in page.locator('#rsEstimates').inner_text() and '待人工复核' in page.locator('#rsEstimates').inner_text()
    page.locator('#rsEstimates details').first.evaluate("e=>e.open=true")
    with page.expect_download() as rsExport:page.locator('#rsEstimates a[href="remote-sensing-estimates.csv"]').first.click()
    assert '未校准' in rsExport.value.path().read_text('utf-8-sig')
    page.set_viewport_size({'width':320,'height':800});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.set_viewport_size({'width':1280,'height':900})
    checks.append(mode+' remote sensing metadata/filter/estimate/export/mobile')
    page.goto(base+'rankings.html?m=EMBER.GEN.TWH');page.wait_for_function("document.querySelectorAll('#rankTable tbody tr').length===184")
    page.click('#rankProof');assert 'Ember' in page.locator('dialog').inner_text() and 'CC BY' in page.locator('dialog').inner_text()
    checks.append(mode+' Ember generation ranks and source')
    page.goto(base+'rankings.html?m=NY.GDP.MKTP.PP.CD');page.wait_for_function("document.querySelectorAll('#rankTable tbody tr').length===185");assert page.locator('#rankTable tbody tr').count()==185
    page.click('#rankProof');assert 'international dollars' in page.locator('dialog').inner_text()
    checks.append(mode+' PPP and source')
    page.goto(base+'rankings.html');page.wait_for_selector('#rankTable tbody tr');assert page.locator('#rankTable tbody tr').count()>150
    page.locator('#rankSearch').fill('美国');assert page.locator('#rankTable tbody tr').count()==1
    with page.expect_download() as info:page.locator('#rankExport').click()
    assert info.value.suggested_filename=='ranking.csv'
    page.locator('#rankSearch').fill('');page.select_option('#strengthYear','2023');assert page.locator('#rankTable tbody tr').first.locator('td').nth(4).inner_text()=='2023'
    checks.append(mode+' rankings filter/year/export')
    page.goto(base+'compare.html?ids=JPN,USA& m=SP.POP.TOTL'.replace('& ','&'));page.wait_for_selector('#strengthCompareResult tbody tr');assert page.locator('#year').input_value()
    page.goto(base+'compare.html?ids=USA,ABW&m=ESTAT.COFOG2');page.wait_for_selector('#strengthCompareResult tbody tr');assert page.locator('#year').input_value()=='';assert '没有共同' in page.locator('#barNote').inner_text()
    checks.append(mode+' compare common/missing')
    page.goto(base+'index.html');page.wait_for_selector('#mapRanking li');assert page.locator('#mapYear').inner_text()=='最新可得'
    page.locator('#yearBar button[data-year="2023"]').click();assert page.locator('#mapYear').inner_text()=='2023'
    page.locator('#chooseMetric').click();page.locator('#strengthQuery').fill('国防');page.locator('[data-metric="ESTAT.COFOG2"]').click();assert '国防' in page.locator('#metricName').inner_text()
    checks.append(mode+' map latest/year/metric')
    page.set_viewport_size({'width':390,'height':844});page.goto(base+'profile.html?id=JPN');page.wait_for_selector('.strength-domain');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    context.close()
   browser.close()
 finally:server.shutdown();t.join();server.server_close()
 assert not errors,errors
 print('\n'.join(checks));print('Browser acceptance passed',len(checks),'checks; no page errors')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',nargs='?',default='candidate-strength-v1');run(p.parse_args().root)
