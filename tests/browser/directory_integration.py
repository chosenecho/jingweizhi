"""Directory summary, routing and CSV acceptance against an assembled site."""
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from collections import Counter
import os
import csv, sys
from playwright.sync_api import sync_playwright, expect
from src.jingweizhi.pipeline.verify import parse_js as parse

def run(root):
 root=Path(root).resolve()
 data=parse(root/'directory-data.js'); summary=parse(root/'directory-summary.js')
 tuples=[(r['category'],r['host'],r['user']) for r in data['records']]+[(r[0],r[2],r[7] if len(r)>7 else None) for r in data['supplement']]
 for id,groups in summary.items():
  for relation in ['host','user','related']:
   counts=Counter(k for k,h,u in tuples if (id==h if relation=='host' else id==u if relation=='user' else id in (h,u)))
   assert dict(counts)==groups[relation],(id,relation)
 assert (root/'directory-summary.js').stat().st_size<150_000
 print('All entity/relationship summary counts PASS',flush=True)
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
 with ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root))) as server:
  Thread(target=server.serve_forever,daemon=True).start()
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
   for offline,base in [(True,root.as_uri()+'/'),(False,f'http://127.0.0.1:{server.server_port}/')]:
    context=browser.new_context(offline=offline,accept_downloads=True);page=context.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    for id in ['JPN','USA','DEU','CAN','ALA']:
     page.goto(base+'profile.html?id='+id)
     expect(page.locator('#countryConnections')).to_contain_text('国际组织联系')
     assert not page.locator('script[src="directory-data.js"]').count()
     for category,count in summary[id]['related'].items():
      if category!='国际组织':expect(page.locator('#countryConnections')).to_contain_text(f'{category} · {count} 条来源记录')
    page.goto(base+'directory.html?id=USA&kind=军事基地&relation=user&source=supplement')
    expect(page.locator('#dirResults tbody tr')).to_have_count(2)
    with page.expect_download() as dl:page.click('#dirSave')
    rows=list(csv.DictReader(dl.value.path().open(encoding='utf-8-sig')));assert len(rows)==2 and all(r['使用国代码']=='USA' for r in rows)
    page.locator('#dirResults tbody a[href^="profile"]').first.click();page.go_back()
    expect(page.locator('#dirResults tbody tr')).to_have_count(2);expect(page.locator('#relationFilter')).to_have_value('user');expect(page.locator('#sourceFilter')).to_have_value('supplement')
    page.reload();expect(page.locator('#dirResults tbody tr')).to_have_count(2)
    page.select_option('#relationFilter','host');expect(page.locator('#dirSave')).to_be_disabled()
    page.click('#dirClear');page.select_option('#countryFilter','USA');page.select_option('#kindFilter','能源设施');page.click('#dirNext');expect(page.locator('#dirPage')).to_contain_text('第 2 /');page.reload();expect(page.locator('#dirPage')).to_contain_text('第 2 /')
    page.fill('#dirSearch','definitely-no-such-record');expect(page.locator('#dirSave')).to_be_disabled();assert 'q=' in page.url
    for name in ['profile.html?id=JPN','directory.html']:
     page.set_viewport_size({'width':320,'height':844});page.goto(base+name);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    assert not errors,errors
    print(('offline' if offline else 'HTTP')+' summaries, CSV, relationships, history, reload, paging, empty, 320px PASS',flush=True)
    context.close()
   browser.close()
  server.shutdown()

if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'work/frontend-data-v1')
