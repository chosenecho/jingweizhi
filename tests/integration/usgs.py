"""Independent CSV and browser regression for USGS imports."""
import csv,json,sys,threading
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
from src.jingweizhi.indicators.build import parse
root=Path(sys.argv[1]);d=parse(root/'strength-data.js')
rows=list(csv.DictReader(Path('research/round7/commodities-retry.csv').open(encoding='cp1252')))
extra=[m for m in d['extra'] if m['source']=='USGS'];assert len(extra)==37
entities=parse(root/'nations.js')['ent']
alias={'COD':'Congo (Kinshasa)','MMR':'Burma','PRK':'Korea, North','KOR':'Korea, Republic of','TUR':'Turkey'}
for m in extra:
 for iso,y,v,note in m['values']:
  matches=[r for r in rows if r['Country']==alias.get(iso,entities[iso][1]) and r['Year']==str(y) and m['en']==r['MCS chapter']+' '+r['Statistics_detail'] and r['Section'].startswith('World')]
  assert len(matches)==1,(m['id'],iso,y)
  r=matches[0];raw=r['Value'];expected=0 if raw in ('--','—','–') else float(raw.replace(',',''))
  assert v==expected and r['Notes'] in note and r['Other notes'] in note
  assert d['metrics'][m['id']]['latest'][iso]['value']==next(x[2] for x in m['values'] if x[0]==iso and x[1]==max(a[1] for a in m['values'] if a[0]==iso))
# Cross-check against the PDF tables, values with superscript footnotes were visually/textually inspected.
def value(id,iso,y):return next(v for i,yr,v,n in next(m for m in extra if m['id']==id)['values'] if i==iso and yr==y)
assert value('USGS.LI.MINE','AUS',2025)==92000
assert value('USGS.CO.MINE','COD',2025)==230000
assert value('USGS.NI.RES','AUS',2025)==25000000
assert value('USGS.REE.MINE','CAN',2025)==0
assert value('USGS.LI.RES','AUS',2025)==8400000
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)));threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--enable-unsafe-swiftshader']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  for key in ['USGS.LI.MINE','USGS.CU.REFINE','USGS.REE.MINE','USGS.NI.RES','USGS.AL.CAP','USGS.CEMENT.PROD']:
   page.goto(f'http://127.0.0.1:{server.server_port}/rankings.html?m={key}')
   expect(page.locator('#rankTable tbody tr')).to_have_count(len(d['metrics'][key]['rankings']['latest']))
   page.click('#rankProof');expect(page.locator('dialog')).to_be_visible();assert 'USGS' in page.locator('dialog').inner_text()
  assert not errors,errors;b.close()
finally:server.shutdown()
print('USGS 674 source-row checks, 5 PDF spot checks and 6 ranking/source pages PASS')
