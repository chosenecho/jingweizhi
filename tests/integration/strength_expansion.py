"""Check expanded country metrics against raw snapshots and browser views."""
import csv,json,sys,collections,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from src.jingweizhi.indicators.build import parse
from playwright.sync_api import sync_playwright,expect

root=Path(sys.argv[1]).resolve();d=parse(root/'strength-data.js')
assert len(d['metrics'])>=140
assert len({k for k in d['metrics']})==len(d['metrics'])
assert 'MS.MIL.TOTL.P1' not in d['metrics'], 'No personnel observations in this release window'
raw={}
for r in csv.DictReader(Path('research/expansion/ember_gen.raw').open(encoding='utf-8-sig')):
 if r['Area type']=='Country or economy' and r['Generation (TWh)']:raw[r['ISO 3 code'],int(r['Year']),r['Electricity source']]=float(r['Generation (TWh)'])
for m in d['extra']:
 if m['id'].startswith('EMBER.GEN.') and m['id']!='EMBER.GEN.TWH':
  fuel=m['en'].removesuffix(' electricity generation')
  for iso,y,v,n in m['values']:assert raw[iso,y,fuel]==v
class Handler(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
s=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)));threading.Thread(target=s.serve_forever,daemon=True).start()
try:
 with sync_playwright() as p:
  b=p.chromium.launch(args=['--enable-unsafe-swiftshader']);page=b.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  for key in ['NV.IND.TOTL.CD','TX.VAL.TECH.CD','BX.KLT.DINV.CD.WD','AG.LND.ARBL.HA','EMBER.GEN.SOLAR','EMBER.GEN.NUCLEAR','IS.SHP.GOOD.TU','IP.JRN.ARTC.SC']:
   page.goto(f'http://127.0.0.1:{s.server_port}/rankings.html?m={key}')
   expect(page.locator('#rankTable tbody tr')).to_have_count(len(d['metrics'][key]['rankings']['latest']))
   page.click('#rankProof');expect(page.locator('dialog')).to_be_visible();assert page.locator('dialog').inner_text().strip()
  assert not errors,errors;b.close()
finally:s.shutdown()
print('Expansion raw-data checks and 8 ranking/source browser checks PASS')
