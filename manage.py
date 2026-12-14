"""Offline site assembly, reproducible full rebuild, verification, and a loopback preview."""
import argparse,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from library import data_files,web_files,manifest
from verify import validate,listed,sha
ROOT=Path(__file__).resolve().parent
STEPS="""build japan version_jp regions regional_stats terrain environment cartography join_japan reference_data global_build country evaluate districts spatial monthly audit library""".split()
CODE="""coverage_report monthly test_district districts official_regions accept_japan acquire audit build bulk_wdi cartography cells country environment evaluate fetch geonames_local global_build history_jp japan japan_catalog japan_extension japan_fetch japan_latest join_japan library locks manage package reference_data regional_stats regions smoke spatial supplement terrain transport transport_global verify verify_evaluation verify_japan version_jp world_series""".split()
SUPPORT="""jp-month-files.txt district-files.txt indicators.tsv extended.tsv baseline.csv countries.txt requirements.txt sources.lock.json""".split()
DOCS="""README.md LICENSE CONTRIBUTING.md METHOD.md DEPLOY.md .gitignore""".split()
def enrolled():
 ids=(ROOT/'countries.txt').read_text(encoding='utf-8-sig').split()
 assert ids[0]=='JPN' and len(set(ids))==len(ids) and all(re.fullmatch('[A-Z]{3}',k) for k in ids)
 return ids
def sources(docs=True):
 files={k+'.py' for k in CODE}|set(SUPPORT)|({'web/'+k for k in web_files()})|{'LICENSE'}
 if docs:files.update(DOCS)
 for i in enrolled()[1:]:
  prefix='countries/'+i+'/'; folder=ROOT/prefix
  assert all((folder/n).is_file() for n in ('profile.json','verify.py','NOTES.md')),i
  for p in folder.rglob('*'):
   parts=p.relative_to(folder).parts
   if any(x.startswith('.') or x in ['cache','__pycache__','work','tmp','temp'] for x in parts):continue
   if p.is_file() and p.suffix.lower() in {'.py','.json','.csv','.md','.tsv'}:
    assert p.resolve().is_relative_to(folder.resolve()) and p.stat().st_size<10_000_000,p
    files.add(prefix+'/'.join(parts))
 for k in files:assert (ROOT/k).is_file(),k
 return files
def copy(src,dst,names):
 for name in sorted(names):
  p=dst/name
  if not p.parent.exists():p.parent.mkdir(parents=True,exist_ok=True)
  if not p.resolve().is_relative_to(dst.resolve()):raise ValueError(name)
  shutil.copyfile(src/name,p)
def fresh(p):
 if p.exists():raise FileExistsError('Choose a new output directory: '+str(p))
 if any(p.resolve().is_relative_to((ROOT/k).resolve()) for k in ['web','countries','evidence','snapshot']):raise ValueError('Keep output separate from source inputs')
 p.parent.mkdir(parents=True,exist_ok=True)
def run(cwd,script,*args):
 print('Checking',script,*args,flush=True)
 env={**os.environ,'PYTHONUTF8':'1','JING_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
 subprocess.run([sys.executable,'-B','-X','utf8','-u',script,*map(str,args)],cwd=cwd,check=True,env=env)
def national_checks(cwd=ROOT):
 for i in enrolled()[1:]:run(cwd,'countries/'+i+'/verify.py')
def assemble(target,snapshot):
 fresh(target)
 ids=enrolled(); files=data_files(ids); ui=web_files()
 checks=listed(snapshot/'SHA256SUMS.txt')
 assert files<=set(checks) and not (files&ui)
 with tempfile.TemporaryDirectory(prefix='.jing-assembly-',dir=target.parent) as td:
  site=Path(td)/'site';site.mkdir()
  copy(snapshot,site,files);copy(ROOT/'web',site,ui)
  for name in files:
   if checks[name]!=sha(site/name):raise ValueError('Bad input '+name)
  manifest(site,files|ui);validate(site,full=False)
  site.rename(target)
 print('Assembled',target)
def rebuild(target,raw,previous=None):
 fresh(target)
 if not raw.is_dir():raise FileNotFoundError('Restore the locked local evidence directory first: '+str(raw))
 with tempfile.TemporaryDirectory(prefix='.jing-build-',dir=target.parent) as td:
  folder=Path(td)
  copy(ROOT,folder,sources(False))
  run(folder,'locks.py','restore','--source',raw)
  national_checks(folder)
  for step in STEPS:
   if step=='library':copy(ROOT/'web',folder/'atlas',web_files())
   args=['--previous',previous] if previous and step=='audit' else []
   run(folder,step+'.py',*args)
  run(folder,'verify.py','atlas','--raw')
  run(folder,'verify_japan.py','--raw')
  run(folder,'verify_evaluation.py','atlas')
  (folder/'atlas').rename(target)
 print('Rebuilt',target)
def preview(target,port):
 from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
 from functools import partial
 if not (target/'index.html').is_file():raise FileNotFoundError(target/'index.html')
 class Handler(SimpleHTTPRequestHandler):
  def list_directory(self,path):return self.send_error(403)
 with ThreadingHTTPServer(('127.0.0.1',port),partial(Handler,directory=str(target))) as server:
  print('http://127.0.0.1:'+str(server.server_port)+'/',flush=True)
  try:server.serve_forever()
  except KeyboardInterrupt:pass
def main():
 os.chdir(ROOT)
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
 for cmd in ('assemble','rebuild'):
  q=sub.add_parser(cmd);q.add_argument('--output',type=Path,default=Path('site' if cmd=='assemble' else 'rebuilt'))
  if cmd=='assemble':q.add_argument('--snapshot',type=Path,default=Path('snapshot'))
  else:
   q.add_argument('--raw-dir',type=Path,default=Path('evidence'))
   q.add_argument('--previous',type=Path)
 q=sub.add_parser('check');q.add_argument('dir',type=Path,nargs='?',default=Path('site'));q.add_argument('--browser',action='store_true')
 sub.add_parser('countries')
 q=sub.add_parser('serve');q.add_argument('dir',type=Path,nargs='?',default=Path('site'));q.add_argument('--port',type=int,default=8765)
 a=p.parse_args()
 if a.action=='assemble':assemble(a.output.resolve(),a.snapshot.resolve())
 elif a.action=='rebuild':rebuild(a.output.resolve(),a.raw_dir.resolve(),a.previous.resolve() if a.previous else None)
 elif a.action=='serve':preview(a.dir.resolve(),a.port)
 elif a.action=='countries':national_checks()
 else:
  validate(a.dir)
  run(ROOT,'verify_evaluation.py',a.dir)
  if a.browser:
   run(ROOT,'smoke.py',a.dir)
   run(ROOT,'accept_japan.py',a.dir)
   run(ROOT,'test_district.py',a.dir)
   run(ROOT,'verify_evaluation.py',a.dir,'--ui')
if __name__=='__main__':main()

