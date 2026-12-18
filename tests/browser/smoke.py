"""Exercise real file URLs while offline and a static site mounted under a subpath."""
import os
import sys,json,threading,argparse,re
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from playwright.sync_api import sync_playwright
from src.jingweizhi.pipeline.verify import parse_js,sha
@contextmanager
def host(root):
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_GET(self):
   if self.path=='/favicon.ico':
    self.send_response(204);self.end_headers();return
   if not self.path.startswith('/archive/v3/'):self.send_error(404);return
   self.path=self.path[len('/archive/v3'):]
   super().do_GET()
  def list_directory(self,path):self.send_error(403)
 with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root))) as server:
  thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
  try:yield 'http://127.0.0.1:'+str(server.server_port)+'/archive/v3/'
  finally:server.shutdown();thread.join()
def run(root,browser,address,all_cases):
 offline=address.startswith('file:')
 ctx=browser.new_context(offline=offline,viewport={'width':1366,'height':850},accept_downloads=True)
 p=ctx.new_page();errors=[];pages=[]
 def track(r):
  if urlsplit(r.url).scheme in ('data','blob','about'):return
  if not r.url.startswith(address):errors.append('external '+r.url[:160])
 p.on('request',track)
 p.on('pageerror',lambda e:errors.append(str(e)[:300]))
 p.on('requestfailed',lambda r:errors.append(r.url[:160]+' '+str(r.failure)))
 p.on('response',lambda r:errors.append(str(r.status)+' '+r.url[:160]) if r.status>=400 else None)
 p.set_default_timeout(24000)
 def size(w,h=844):
  p.set_viewport_size({'width':w,'height':h})
  p.evaluate('new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(true))))')
 def fit():
  overflow=p.evaluate('document.documentElement.scrollWidth-innerWidth')
  assert overflow<=1,(p.url,overflow,p.viewport_size)
 def go(url):
  p.goto(address+url);pages.append(url)
  assert p.locator('#main').count()==1 and p.locator('nav [aria-current=page]').count()>=1
  fit();assert not errors,errors
 def download(sel):
  with p.expect_download() as dl:p.click(sel)
  path=Path(dl.value.path())
  assert path.stat().st_size>10,sel
  return path
 def proof(sel):
  p.locator(sel).first.click()
  p.wait_for_selector('dialog[open]')
  assert p.locator('dialog a').count()>0,sel
  p.keyboard.press('Escape')
 try:
  go('index.html')
  p.wait_for_selector('#mapProof')
  assert p.inner_text('#mapYear')=='2025' and 'WDI' in p.inner_text('#selectionBody')
  proof('#mapProof')
  p.fill('#worldSearchInput','대한민국');p.wait_for_selector('#worldSearchOptions [role=option]')
  p.press('#worldSearchInput','Enter');p.wait_for_function("scene.id==='KOR'")
  p.click('[data-year="2023"]');assert p.inner_text('#mapYear')=='2023'
  p.click('#chooseMetric');p.fill('#metricQuery','SP.URB.TOTL.IN.ZS')
  p.locator('button[data-metric="SP.URB.TOTL.IN.ZS"]').click()
  assert p.evaluate("scene.key==='SP.URB.TOTL.IN.ZS'")
  p.select_option('#projection','equal');p.click('#zoomIn');p.click('#fullMap')
  if all_cases:
   for key in ['railToggle','roadToggle','reliefToggle']:p.check('#'+key)
   p.wait_for_function("layers.roads && layers.railroads && relief && tasks.size===0")
   assert not p.locator('dialog[open]').count()
   p.select_option('#projection','equirect')
  size(390);fit();p.click('#menu');assert p.locator('#mainNav').is_visible();p.keyboard.press('Escape')
  assert not p.locator('#mainNav').is_visible()
  size(1220)
  go('globe.html?id=USA'+('' if all_cases else '&mode=flat'))
  p.wait_for_selector('#loading',state='hidden',timeout=60000)
  if all_cases:
   assert 'WebGL' in p.inner_text('#engine')
   p.press('#exaggeration','End');assert p.inner_text('#factor')=='55×'
   p.click('#spin');p.wait_for_timeout(120);p.click('#spin')
  else:assert '正射' in p.inner_text('#engine')
  p.click('#thematic');p.click('[data-year="2024"]');p.click('#plus');p.click('#reset');p.click('#physical')
  size(390);fit()
  print('Map, search, projection and globe OK',flush=True)
  go('guide.html#files')
  p.fill('#findFile','地震');p.wait_for_function('document.querySelectorAll("#fileTable tbody tr").length===2')
  p.locator('[data-digest]').first.click();assert 'SHA-256' in p.inner_text('dialog');p.keyboard.press('Escape')
  p.select_option('#caseEntity','JPN')
  assert '9 /' in p.inner_text('#caseCount')
  p.click('button[data-next="1"]');assert p.locator('#caseCards article').count()==3
  path=download('#casesExport');assert 'JPN' in path.read_text('utf-8-sig')
  p.fill('#findMetric','SP.POP.TOTL');p.wait_for_function('document.querySelectorAll("#glossary [data-code]").length===1')
  proof('#glossary [data-code]')
  p.locator('button[data-layer]').first.click();p.keyboard.press('Escape')
  sel='a[href="jp_seismic.csv"]'
  path=download(sel);assert sha(path)==sha(root/'jp_seismic.csv')
  # Chromium reports an aborted document navigation when it dispatches a download instead.
  # Accept only this exact URL after the saved bytes have been verified.
  success=address+'jp_seismic.csv net::ERR_ABORTED'
  if success in errors:errors.remove(success)
  fit()
  print('Guide, pagination, filtering and verified downloads OK',flush=True)

  size(1280);go('compare.html')
  assert p.locator('#chosen button').count()>=5
  download('#exportCompare')
  p.select_option('#scoreYear','2024');download('#exportScore')
  size(390);fit()
  info=parse_js(root/'profiles.js')
  targets=list(info) if all_cases else ['USA','ISR','PHL']
  for n,k in enumerate(targets):
   size(390 if n%2 else 1312)
   go('profile.html?id='+k)
   p.wait_for_selector('#subjects');fit()
   assert p.locator('#subjects button').count()==16,k
   assert p.locator('#events article').count()==info[k]['cases'],k
   assert p.locator('#publicMap a').count()>=1,k
   if all_cases:
    p.click('[data-topic="0"]')
    assert p.locator('[data-trace]').count()==info[k]['count'],k
    p.check('#fiveFilter')
    assert p.locator('[data-trace]').count()==info[k]['full'],k
    p.uncheck('#fiveFilter')
    if n<5:
     for j in range(1,16):
      p.locator(f'[data-topic="{j}"]').click()
      assert p.locator(f'#d{j}').count()==1,(k,j)
     p.click('[data-topic="0"]')
    proof('[data-proof]')
   fit()
  go('profile.html?id=CHI&view=global')
  p.wait_for_selector('#subjects')
  assert '独立边界' in p.inner_text('#publicMap')
  p.select_option('#category','map')
  one=p.locator('#directory a').first
  assert one.is_visible()
  one.click();p.wait_for_function("document.querySelector('#edition').textContent==='收录范围'")
  fit()
  print(len(targets),'dossiers, same-year comparison and geographic-only rows OK',flush=True)
  if not offline:
   for k,s in [('japan','#subjects'),('regions','#jpStage[aria-busy=false]'),('flows','#rows [data-item]')]:
    go(k+'.html');p.wait_for_selector(s);fit()
  assert not errors,errors
  print('file' if offline else 'subpath HTTP',len(pages),'navigations, zero page, resource or external request errors',flush=True)
 finally:
  if errors:print('Browser errors',errors[:8],flush=True)
  ctx.close()
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('root',type=Path,nargs='?',default=Path('atlas'))
 parser.add_argument('--mode',choices=['file','http','both'],default='both')
 a=parser.parse_args();root=a.root.resolve()
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None, args=['--enable-unsafe-swiftshader'])
  if a.mode in ('file','both'):run(root,b,root.as_uri()+'/',True)
  if a.mode in ('http','both'):
   with host(root) as url:run(root,b,url,False)
  b.close()
if __name__=='__main__':main()
