"""Fetch immutable snapshots into a local content-verified cache.
Only HTTP GET, no credentials. All scientific transformations run without network access.
"""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
from datetime import datetime, timezone
import hashlib,requests,json,time,re,os,sys
from bs4 import BeautifulSoup
ROOT=(WORKSPACE_ROOT / 'evidence/sources')
def digest(f):
 with open(f,'rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def get(k,url,timeout=100):
 if not re.fullmatch(r'[0-9a-z_.-]+',k) or k.startswith('.'):raise ValueError(k)
 file=ROOT/k;rec=ROOT/(k+'.meta')
 if rec.exists() and file.exists():
  a=json.loads(rec.read_bytes())
  if a['url']!=url:raise ValueError((k,url,a['url']))
  if digest(file)!=a['sha256']:raise ValueError(f'{k} cached content changed')
  return file
 if os.getenv("JING_OFFLINE"):raise FileNotFoundError(k)
 ROOT.mkdir(exist_ok=True,parents=True)
 part=file.with_suffix(file.suffix+'.part')
 for n in range(3):
  try:
   with requests.get(url,timeout=(12,timeout),stream=True) as r:
    r.raise_for_status()
    with part.open('wb') as out:
     for chunk in r.iter_content(256*1024):out.write(chunk)
    if not part.stat().st_size:raise IOError('no data')
    meta={'id':k,'url':url,'sha256':digest(part),'size':part.stat().st_size,'retrieved':datetime.now(timezone.utc).isoformat(),'modified':r.headers.get('Last-Modified'),'type':r.headers.get('Content-Type')}
    part.replace(file)
    rec.write_text(json.dumps(meta,indent=2),encoding='utf8')
    print(k,meta['size'],flush=True)
    return file
  except requests.HTTPError as e:
   if e.response.status_code in (403,404,410):raise
   if n==2:raise
  except (IOError,requests.RequestException):
   if n==2:raise
  time.sleep(1+n*2)
def batch(urls,workers=4,strict=True):
 def task(k):
  try:return get(k,urls[k])
  except Exception as e:
   print(k,str(e)[:180],flush=True)
   if strict:raise
 with ThreadPoolExecutor(workers) as pool:return dict(zip(urls,pool.map(task,urls)))
def soup(k,encoding=None):
 return BeautifulSoup((ROOT/k).read_bytes(),'html.parser',from_encoding=encoding)
def estats(k):
 for a in soup(k).select('a[href*=file-download]'):
  if 'fileKind=4' not in a['href']:print(a['href'].split('=')[1].split('&')[0],a['href'][-1], ' '.join(a.parent.parent.parent.stripped_strings)[:97])
def estat(id,kind=0):return f'https://www.e-stat.go.jp/stat-search/file-download?statInfId={id}&fileKind={kind}'

