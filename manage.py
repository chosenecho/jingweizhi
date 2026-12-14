"""Offline site assembly, reproducible full rebuild, verification, and a loopback preview."""
import argparse,json,os,re,shutil,subprocess,sys,tempfile
from pathlib import Path
from src.jingweizhi.common.assets import web_sources, copy_web
from src.jingweizhi.pipeline.library import data_files,web_files,manifest
from src.jingweizhi.pipeline.verify import validate,listed,sha
ROOT=Path(__file__).resolve().parent
STEPS="""build japan version_jp regions regional_stats terrain environment cartography join_japan reference_data global_build country evaluate districts spatial monthly audit strength directory remote_sensing_data library""".split()
CODE="""collect_directory extract_eia round6_import test_country_frontend test_frontend_fixes expand_usgs test_usgs import_ror expand_eia expand_strength test_strength_expansion remote_sensing remote_sensing_measure remote_sensing_batch test_remote_sensing remote_sensing_data test_directory_integration extract_ember directory strength test_strength test_strength_browser coverage_report monthly test_district districts official_regions accept_japan acquire audit build bulk_wdi cartography cells country environment evaluate fetch geonames_local global_build history_jp japan japan_catalog japan_extension japan_fetch japan_latest join_japan library locks manage package reference_data regional_stats regions smoke spatial supplement terrain transport transport_global verify verify_evaluation verify_japan version_jp world_series""".split()
SUPPORT="""research/remote_sensing/water-pilot.json research/remote_sensing/COVERAGE.md research/remote_sensing/stac-scenes.json research/remote_sensing/catalog/scenes.json research/remote_sensing/catalog/README.md research/remote_sensing/catalog/SCIENCE_REVIEW.md research/remote_sensing/batch/estimates.json research/remote_sensing/batch/README.md research/remote_sensing/catalog/sources/*.json.gz research/remote_sensing/batch/*.tif research/remote_sensing/batch/*.stac.json research/remote_sensing/batch/*.xml jp-month-files.txt district-files.txt indicators.tsv extended.tsv baseline.csv countries.txt requirements.txt sources.lock.json""".split()
DOCS="""IMPLEMENTATION_STATUS.md COUNTRY_SPEC.md DEVELOPMENT_PLAN.md README.md LICENSE CONTRIBUTING.md METHOD.md DEPLOY.md .gitignore""".split()
def enrolled():
 ids=(ROOT/'countries.txt').read_text(encoding='utf-8-sig').split()
 assert ids[0]=='JPN' and len(set(ids))==len(ids) and all(re.fullmatch('[A-Z]{3}',k) for k in ids)
 return ids
def sources(docs=True):
 support={p.relative_to(ROOT).as_posix() for folder in ('src','config','data/curated','tests') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.json','.md')}
 support.update({'pyproject.toml','AGENTS.md','docs/history/artifact-index.json','docs/workflows/handoff.md','docs/frontend-contracts.json','docs/modules.json','docs/architecture.md','docs/workflows/maintenance.md','docs/AI_MAINTENANCE_REFACTOR_PLAN.md','docs/REFACTOR_STATUS.md','docs/ENGINEERING_GOVERNANCE_PLAN.md','docs/ENGINEERING_GOVERNANCE_RESULTS.md','docs/history/README-before-refactor.md','docs/CLOUDFLARE_DEPLOYMENT.md'})
 for pattern in SUPPORT:
  matches=[p for p in ROOT.glob(pattern) if p.is_file()]
  if not matches:raise FileNotFoundError(pattern)
  support.update(p.relative_to(ROOT).as_posix() for p in matches)
 files={k+'.py' for k in CODE}|support|({p.relative_to(ROOT).as_posix() for p in web_sources().values()})|{'LICENSE'}
 files.update({'test_remote_sensing_browser.py','research/remote_sensing/rotterdam-pixels.tif'})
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
 env={**os.environ,'PYTHONPATH':os.pathsep.join(filter(None,[str(ROOT/'.deps'),os.environ.get('PYTHONPATH','')])),'PYTHONUTF8':'1','JING_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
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
  copy(snapshot,site,files);copy_web(site)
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
   if step=='library':copy_web(folder/'atlas')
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
 q=sub.add_parser('integrate',help='Build current formal inputs over a verified base snapshot')
 q.add_argument('--base',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
 q.add_argument('--inputs',type=Path,default=ROOT/'config/releases/organized-inputs.json')
 q=sub.add_parser('history',help='Audit historical references and optionally archive unreferenced directories')
 q.add_argument('--output',type=Path,required=True);q.add_argument('--apply',action='store_true')
 q=sub.add_parser('inventory',help='Report files, imports and input/output classifications')
 q.add_argument('--output',type=Path,required=True)
 q=sub.add_parser('lock-inputs',help='Write a new formal-input hash manifest without overwriting history')
 q.add_argument('--output',type=Path,required=True)
 q=sub.add_parser('test',help='Run structural tests, optionally the full browser regression suite')
 q.add_argument('--site',type=Path);q.add_argument('--browser',action='store_true')
 q.add_argument('--handoff-base',type=Path,help='Optionally run the isolated indicator/page maintenance exercise against this base')
 sub.add_parser('countries')
 q=sub.add_parser('serve');q.add_argument('dir',type=Path,nargs='?',default=Path('site'));q.add_argument('--port',type=int,default=8765)
 a=p.parse_args()
 if a.action=='integrate':
  from src.jingweizhi.pipeline.integrate import integrate
  integrate(a.base,a.output,a.inputs)
 elif a.action=='lock-inputs':
  from src.jingweizhi.pipeline.integrate import lock_inputs
  lock_inputs(a.output)
 elif a.action=='history':
  from src.jingweizhi.pipeline.history import archive_history
  archive_history(a.output,a.apply)
 elif a.action=='inventory':
  from src.jingweizhi.pipeline.inventory import write_inventory
  write_inventory(a.output)
 elif a.action=='test':
  subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-v'],check=True)
  if a.browser:
   if not a.site:p.error('--browser requires --site')
   for script in ['test_frontend_fixes.py','test_strength_browser.py','test_country_frontend.py','test_directory_integration.py','test_remote_sensing_browser.py','tests/integration/directory_loading_browser.py']:
    run(ROOT,script,a.site.resolve())
  if a.handoff_base:run(ROOT,'tests/integration/handoff.py','--base',a.handoff_base.resolve())
 elif a.action=='assemble':assemble(a.output.resolve(),a.snapshot.resolve())
 elif a.action=='rebuild':rebuild(a.output.resolve(),a.raw_dir.resolve(),a.previous.resolve() if a.previous else None)
 elif a.action=='serve':preview(a.dir.resolve(),a.port)
 elif a.action=='countries':national_checks()
 else:
  run(ROOT,"test_strength.py",a.dir)
  run(ROOT,"strength.py",a.dir,"--check")
  validate(a.dir)
  run(ROOT,"verify_evaluation.py",a.dir)
  if a.browser:
   run(ROOT,'test_strength_browser.py',a.dir)
   run(ROOT,'test_directory_integration.py',a.dir)
   run(ROOT,'accept_japan.py',a.dir)
   run(ROOT,'test_district.py',a.dir)

if __name__=='__main__':main()

