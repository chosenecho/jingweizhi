from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import requests,hashlib,json,datetime,concurrent.futures,sys
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin
root=(WORKSPACE_ROOT / 'evidence/jp')
def fetch(pair):
 k,url=pair
 import os
 if os.getenv("JING_OFFLINE") and not (root/k).exists():raise FileNotFoundError(root/k)
 root.mkdir(exist_ok=True,parents=True)
 f=root/k
 if not (root/(k+'.json')).exists():
  for n in range(3):
   try:
    r=requests.get(url,timeout=35);r.raise_for_status()
    if 'xls' in url:assert r.content.startswith((b'PK',b'\xd0\xcf'))
    f.write_bytes(r.content)
    (root/(k+'.json')).write_text(json.dumps(dict(url=url,time=datetime.datetime.now(datetime.timezone.utc).isoformat(),sha256=hashlib.sha256(r.content).hexdigest())))
    break
   except Exception:
    if n==2:print('ERROR',k,url)
def pool(items):
 with concurrent.futures.ThreadPoolExecutor(4) as ex:list(ex.map(fetch,items))
def catalog():
 urls={}
 for p in sorted(root.glob('*.html')):
  base=json.loads(Path(str(p)+'.json').read_bytes())['url']
  for a in BeautifulSoup(p.read_bytes(),'html.parser').select('a[href*=xls]'):
   url=urljoin(base,a['href']);urls[url.split('/')[-1].split('.')[0]]=(url,' '.join(a.text.split()))
 return urls
if __name__=='__main__':
 pool([(f'{i:02}.html',f'https://www.stat.go.jp/english/data/nenkan/76nenkan/1431-{i:02}.html') for i in [1,2,3,5,6,8,9,11,12,13,18,24,29]])
 for k,(u,t) in catalog().items():print(k,t[:60])
keys="01010 02030 02060 0303a 05010 06010 06020 06070 0612a 08070 08080 08090 09040 09160 11010 11020 11130 11190 12060 12070 13010 13020 13030 13050 1307a 13080 13100 13110 1801a 24120 29010 29020 29070".split()
if __name__=='__main__':
 cat=catalog()
 pool([(k,cat['y76'+k+'00'][0]) for k in keys if 'y76'+k+'00' in cat]+[
 ('maff','https://www.maff.go.jp/j/press/kanbo/anpo/260807.html'),('mod','https://www.mod.go.jp/j/press/wp/wp2026/html/n220401000.html'),
 ('pref','https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson')])
if __name__=='__main__':
 pool([(str(ed)+k,f'https://www.stat.go.jp/data/nenkan/{ed}nenkan/zuhyou/y{ed}{k}00.xlsx') for ed in [74,75,73] for k in '13010 13020 06010 06020 09040 08080 12060 0612a 1801a'.split()])
extra={'customs':'https://www.customs.go.jp/toukei/suii/html/nenbet.htm','mofa':'https://www.mofa.go.jp/mofaj/press/release/pressit_000001_03607.html','census':'https://www.stat.go.jp/data/kokusei/2025/kekka.htm'}
if __name__=='__main__':pool([('customs',extra['customs'])])
extra['final']='https://www.stat.go.jp/data/kokusei/2025/kekka/pdf/outline_01.pdf'
if __name__=='__main__':fetch(('final',extra['final']))
from src.jingweizhi.sources.fetch import urls as old
wdi={}
if __name__=='__main__':pool(wdi.items())
transport={k:'https://www.mlit.go.jp/k-toukei/'+v+'.html' for k,v in [('rail','tetudouyusou'),('ship','naikouyusoutoukei'),('motor','jidousya')]}
transport['air']='https://www.mlit.go.jp/report/press/joho05_hh_000909.html'
if __name__=='__main__':pool(transport.items())
trans2={k:'https://www.mlit.go.jp/k-toukei/'+v for k,v in [('railsummary','tetsuyu-kekka.html'),('shipsummary','content/002009495.pdf'),('motorsummary','jidousya_kekka.html')]}
if __name__=='__main__':pool(trans2.items())
def estat():
 pool([(k+'list',next(a['href'] for a in BeautifulSoup((root/k).read_bytes(),'html.parser').select('a[href*=e-stat]') if 'cycle=8' in a['href'])) for k in ['rail','motor']])
if __name__=='__main__':estat()
def fy25():
 pool([(k+'25','https://www.e-stat.go.jp'+BeautifulSoup((root/(k+'list')).read_bytes(),'html.parser').select_one('a[href*="20251"]')['href']) for k in ['rail','motor']])
if __name__=='__main__':fy25()

estatfiles={k:'https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040'+i+'&fileKind=0' for k,i in [('train','543859'),('truck','511069'),('truckkm','511070')]}
if __name__=='__main__':pool(estatfiles.items())
more='01020 01070 01080 01090 01100 11030 06110 06090 29030'.split()
if __name__=='__main__':pool([(k,cat['y76'+k+'00'][0]) for k in more])
