"""Country page redesign acceptance using real local data and both delivery modes."""
from pathlib import Path
import os
import argparse
from playwright.sync_api import sync_playwright

def run(root):
 root=Path(root).resolve()
 from functools import partial
 from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
 from threading import Thread
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
 thread=Thread(target=server.serve_forever,daemon=True);thread.start()
 errors=[]
 try:
  with sync_playwright() as p:
   browser=p.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
   for offline,base in [(True,root.as_uri()+'/'),(False,f'http://127.0.0.1:{server.server_port}/')]:
    context=browser.new_context(offline=offline,viewport={'width':1440,'height':1050})
    page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    for code in ['JPN','USA','DEU','SOM','ABW']:
     page.goto(base+'profile.html?id='+code)
     assert page.locator('.strength-domain').count()==8
     assert page.locator('.headline-metrics article').count()==4
     assert page.locator('.headline-metrics article h3').all_text_contents()==['总人口','名义GDP','人均GDP','研发支出占GDP比重']
     assert page.locator('.domain-trend').count()==8
     assert not page.locator('.country-directory').get_attribute('open')
     if code=='ABW':assert '未纳入国家排名' in page.locator('.headline-metrics').inner_text()
     page.set_viewport_size({'width':390,'height':844})
     assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),code
     page.set_viewport_size({'width':1440,'height':1050})
    page.goto(base+'profile.html?id=JPN')
    page.locator('.headline-value button').first.click();assert page.locator('dialog').is_visible();page.locator('dialog form button').click()
    page.locator('#countryContents a[href="#domain-2"]').click();assert page.evaluate('location.hash')=='#domain-2'
    page.locator('.country-directory summary').click();page.locator('#filterDirectory').fill('德国');page.wait_for_timeout(250);assert page.locator('#directory a').count()==1
    page.locator('#editions a').filter(has_text='本国专题').click();page.wait_for_selector('#explorer .study',timeout=20000)
    assert '本国专题' in page.locator('#edition').inner_text()
    page.goto(base+'profile.html?id=JPN&view=global');assert page.locator('#edition').inner_text()=='跨国统计'
    context.close()
   browser.close()
  assert not errors,errors
  print('Country redesign acceptance passed offline and HTTP, five profiles, mobile, source, navigation, search, legacy views')
 finally:
  server.shutdown();thread.join();server.server_close()
if __name__=='__main__':
 parser=argparse.ArgumentParser();parser.add_argument('root');run(parser.parse_args().root)


