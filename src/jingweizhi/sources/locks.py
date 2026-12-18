"""Immutable research source receipts and optional side-by-side refresh.
No API keys, credentials, uploads, background jobs or in-place replacement of verified files.
"""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import argparse,hashlib,json,re,sys,os,shutil,tempfile,time,requests
from pathlib import Path,PurePosixPath
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from datetime import datetime,timezone
LOCK=(WORKSPACE_ROOT / 'sources.lock.json')
def digest(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def safe(base,name):
 parts=PurePosixPath(name)
 if not re.fullmatch(r'[A-Za-z0-9._/-]+',name) or '..' in parts.parts or parts.is_absolute() or not parts.parts:
  raise ValueError('Invalid path '+name)
 p=Path(base).joinpath(*parts.parts)
 if not p.resolve().is_relative_to(Path(base).resolve()):raise ValueError('Path leaves cache '+name)
 return p
def save(p,obj):
 p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lock():
 obj=json.loads(LOCK.read_bytes());items=obj['files'];assert items and len(set(r['path'] for r in items))==len(items)
 for r in items:
  u=urlsplit(r['receipt']['url'])
  assert u.scheme=='https' and u.hostname and not u.username and not u.password,(r['path'],u.hostname)
  assert not re.search('(?:access_token|authorization|api[_-]?key|sig|secret|password)=',u.query,re.I),r['path']
  assert re.fullmatch('[0-9a-f]{64}',r['receipt']['sha256'])
 return items
def record():
 from src.jingweizhi.sources.fetch import urls
 from src.jingweizhi.world.world_series import ref,specs
 from src.jingweizhi.world.transport_global import ESTAT
 import sqlite3
 cache=(WORKSPACE_ROOT / 'evidence')
 facts=json.loads((WORKSPACE_ROOT / 'atlas/jp_sources.json').read_bytes())
 files={}
 def add(k,role):
  path=safe(cache,k)
  suffix='.json' if k.startswith('jp/') else '.meta'
  receipt=json.loads(Path(str(path)+suffix).read_bytes())
  assert digest(path)==receipt['sha256'],k
  files[k]=dict(path=k,role=role,size=path.stat().st_size,sidecar=suffix,receipt=receipt)
 for k in urls:add(k,'base')
 for k,r in facts.items():
  if not r.get('sha256'):continue
  filename=('jp/' if (cache/'jp'/k).is_file() else 'sources/')+k
  add(filename,'japan')
  assert files[filename]['receipt']['sha256']==r['sha256']
 for key in list(ESTAT)+['itf.csv','babel_license','unicode.txt','validation-wdi.zip']:
  add('sources/'+key,'international')
 for k in specs():add('sources/'+ref(k),'definition')
 for path in sorted((cache/'sources').glob('wbdata-*.meta')):
  if path.name[:-5] not in {'wbdata-is.rod.pave.zs','wbdata-is.rod.totl.km','wbdata-ms.mil.xpnd.gd.zs'}:
   add('sources/'+path.name[:-5],'crosscheck')
 # Explicit selection only. Unfinished and failed files are deliberately ignored.
 district=(WORKSPACE_ROOT / 'district-files.txt')
 if district.exists():
  for key in district.read_text('utf-8-sig').split():add('sources/'+key,'district')
 monthly=(WORKSPACE_ROOT / 'jp-month-files.txt')
 if monthly.exists():
  for key in monthly.read_text('utf-8-sig').split():add('sources/'+key,'japan-monthly')
 # Additional exact build dependencies found during isolated replay.
 extra=(WORKSPACE_ROOT / 'additional_inputs.txt')
 if extra.exists():
  for name in extra.read_text('utf-8-sig').split():
   if name not in files:add(name,'ancillary')
 save(LOCK,dict(schema=1,edition='2026-12-14',files=[files[k] for k in sorted(files)]))
 print('locked sources',len(lock()),sum(r['size'] for r in files.values()))
def get_record(r,root,source=None,download=False,candidate=False):
 p=safe(root,r['path']);record=r['receipt'];side=Path(str(p)+r['sidecar'])
 p.parent.mkdir(parents=True,exist_ok=True)
 if not candidate and p.is_file():
  if p.stat().st_size!=r['size'] or digest(p)!=record['sha256']:raise ValueError('Existing cache differs '+str(p))
  if side.exists() and json.loads(side.read_bytes())!=record:raise ValueError('Different receipt '+str(side))
  if not side.exists():save(side,record)
  return 'verified'
 if candidate and (p.exists() or side.exists()):raise ValueError('Candidate already exists '+str(p))
 with tempfile.NamedTemporaryFile(dir=p.parent,suffix='.part',delete=False) as tmp:t=Path(tmp.name)
 try:
  source_file=safe(source,r['path']) if source else None
  if source_file and source_file.is_file() and not candidate:
   shutil.copyfile(source_file,t)
  elif download:
   for attempt in range(3):
    try:
     with requests.get(record['url'],stream=True,timeout=(20,180)) as req:
      req.raise_for_status()
      if urlsplit(req.url).scheme!='https':raise ValueError('Unencrypted redirect')
      with t.open('wb') as f:
       for chunk in req.iter_content(262144):f.write(chunk)
     break
    except (requests.RequestException,OSError):
     if attempt==2:raise
     time.sleep(1+attempt)
  else:raise FileNotFoundError(r['path'])
  got=digest(t)
  if candidate:
   if not t.stat().st_size:raise ValueError('Empty response')
   next_record=dict(url=record['url'],sha256=got,retrieved=datetime.now(timezone.utc).isoformat(),size=t.stat().st_size,previous=record['sha256'])
   t.replace(p);save(side,next_record)
   return 'unchanged' if got==record['sha256'] else 'changed'
  if t.stat().st_size!=r['size'] or got!=record['sha256']:raise ValueError('Source version changed: '+r['path']+' '+got)
  t.replace(p);save(side,record);return 'installed'
 finally:
  if t.exists():t.unlink()
def hydrate(target,source=None,download=False,candidate=False,group=None,workers=3):
 root=Path(target)
 if candidate:
  if root.exists():raise FileExistsError('Use a new output directory')
  if root.resolve().is_relative_to((WORKSPACE_ROOT / 'evidence').resolve()):raise ValueError('Use a separate directory')
 tasks=[r for r in lock() if not group or r['role']==group]
 if not tasks:raise ValueError(group)
 # On Windows a missing root can resolve differently as another worker creates
 # it. Establish the canonical root and checked parents before starting workers.
 root.mkdir(parents=True,exist_ok=not candidate)
 root=root.resolve(strict=True)
 for folder in sorted({PurePosixPath(r['path']).parent for r in tasks}):
  if folder.parts:
   safe(root,folder.as_posix()).mkdir(parents=True,exist_ok=True)
 def one(r):
  try:return get_record(r,root,source,download,candidate)
  except Exception as e:return type(e).__name__+' '+str(e)[:230]
 with ThreadPoolExecutor(min(6,max(1,workers))) as pool:
  results={r['path']:value for r,value in zip(tasks,pool.map(one,tasks))}
 if candidate:save(root/'comparison.json',results)
 problems={k:v for k,v in results.items() if v not in ['verified','installed','unchanged','changed']}
 from collections import Counter
 print('source checks',Counter(results.values()).most_common(5))
 if problems:raise RuntimeError(str(len(problems))+' failed. '+str(list(problems.items())[:5]))
 return results
def main():
 p=argparse.ArgumentParser()
 p.add_argument("action",choices=['record','check','restore','probe'])
 p.add_argument('--source',type=Path,help='existing raw evidence directory')
 p.add_argument('--destination',type=Path,default=(WORKSPACE_ROOT / 'evidence'))
 p.add_argument('--group',default=None,help='base, japan, definition, international, crosscheck, district, japan-monthly')
 p.add_argument('--workers',default=3,type=int)
 p.add_argument('--allow-download',action='store_true',help='permit HTTP GET only')
 a=p.parse_args()
 if a.action=='record':record();return
 if a.action=='probe' and not a.allow_download:p.error('probe needs --allow-download and a separate --destination')
 hydrate(a.destination,a.source,a.action!='check' and a.allow_download,a.action=='probe',a.group,a.workers)
if __name__=='__main__':main()

