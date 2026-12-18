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
MAP_DOCS = tuple('docs/MAP_'+name+'.md' for name in """
 PLATFORM_DEVELOPMENT_PLAN PLATFORM_IMPLEMENTATION PLATFORM_V9_ACCEPTANCE PLATFORM_V11_ACCEPTANCE
 DATA_SOURCES CITY_DATA PORTS RASTER MILITARY_SOURCES SCOPE_ACCEPTANCE RENDERING_DECISION
 DATA_V12 GEOMETRY_V12 POPULATION_V12 RENDER_V12 UI_V12 VIEWS_V12 TOPICS_V12
 NIGHT_V12 LICENSE_V12 COVERAGE_V12 DELIVERY_V12
 TOPICS_V13 IDENTITY_V13 LICENSE_V13 COVERAGE_V13 DELIVERY_V13""".split())
DOCS="""IMPLEMENTATION_STATUS.md COUNTRY_SPEC.md DEVELOPMENT_PLAN.md README.md LICENSE CONTRIBUTING.md METHOD.md DEPLOY.md .gitignore""".split() + list(MAP_DOCS)
MAP_BROWSERS = ('map_platform_browser.py','map_online_browser.py','globe_facilities_browser.py',
                'map_extra_directory_browser.py','map_raster_observation_browser.py',
                'map_geometry_browser.py','map_layers_browser.py','map_population_browser.py',
                'map_views_browser.py','map_topics_browser.py','map_night_browser.py','map_v13_browser.py')
def enrolled():
 ids=(ROOT/'countries.txt').read_text(encoding='utf-8-sig').split()
 assert ids[0]=='JPN' and len(set(ids))==len(ids) and all(re.fullmatch('[A-Z]{3}',k) for k in ids)
 return ids
def sources(docs=True):
 support={p.relative_to(ROOT).as_posix() for folder in ('src','config','data/curated','tests') for p in (ROOT/folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix in ('.py','.json','.md','.cjs')}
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
def assemble(target,snapshot,inputs=None):
 fresh(target)
 ids=enrolled(); files=data_files(ids,snapshot); ui=web_files()
 if (snapshot/'map-raster-index.js').is_file():
  from src.jingweizhi.geography.map_platform import parse
  raster_index=parse(snapshot/'map-raster-index.js')
  files.update({'map-raster-index.js',*(chunk['file'] for dataset in raster_index['datasets'] for chunk in dataset['chunks'])})
 checks=listed(snapshot/'SHA256SUMS.txt')
 if 'strength-index.js' not in checks:
  files.discard('strength-index.js')
 assert files<=set(checks) and not (files&ui)
 with tempfile.TemporaryDirectory(prefix='.jing-assembly-',dir=target.parent) as td:
  site=Path(td)/'site';site.mkdir()
  copy(snapshot,site,files);copy_web(site)
  if 'strength-index.js' not in files:
   # A snapshot made before the browser index still has the canonical download.
   from src.jingweizhi.indicators.build import parse
   from src.jingweizhi.indicators.client import client_bytes
   (site/'strength-index.js').write_bytes(client_bytes(parse(site/'strength-data.js')))
   files.add('strength-index.js')
  # Assembly preserves checked snapshot tiles without GeoTIFF dependencies.
  if 'map-raster-index.js' not in files:
   (site/'map-raster-index.js').write_text('globalThis.MAP_RASTER_INDEX={"version":1,"datasets":[]};\n',encoding='utf8')
   files.add('map-raster-index.js')
  for name in sorted(files):
   if name in checks and checks[name]!=sha(site/name):raise ValueError('Bad input '+name)
  manifest(site,files|ui)
  if 'map-platform-index.js' in files:
   from src.jingweizhi.pipeline.integrate import CURRENT_INPUTS,validate_inputs
   from src.jingweizhi.geography.map_vectors import replay_shapes
   locked=validate_inputs(inputs or CURRENT_INPUTS)
   with replay_shapes(locked['geometry']):
    validate(site,full=False)
  else:
   validate(site,full=False)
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
   if step=='library':
    run(folder,'-c',"from src.jingweizhi.geography.map_platform import build; build('atlas'); from src.jingweizhi.geography.map_raster_tiles import build_raster_tiles; build_raster_tiles('atlas')")
    copy_web(folder/'atlas')
   args=['--previous',previous] if previous and step=='audit' else []
   run(folder,step+'.py',*args)
  run(folder,'verify.py','atlas','--raw')
  run(folder,'verify_japan.py','--raw')
  run(folder,'verify_evaluation.py','atlas')
  (folder/'atlas').rename(target)
 print('Rebuilt',target)
def preview(target,port):
 from http.server import ThreadingHTTPServer
 from src.jingweizhi.common.preview import PreviewHandler
 from functools import partial
 if not (target/'index.html').is_file():raise FileNotFoundError(target/'index.html')
 with ThreadingHTTPServer(('127.0.0.1',port),partial(PreviewHandler,directory=str(target))) as server:
  print('http://127.0.0.1:'+str(server.server_port)+'/',flush=True)
  try:server.serve_forever()
  except KeyboardInterrupt:pass
def main():
 os.chdir(ROOT)
 p=argparse.ArgumentParser();sub=p.add_subparsers(dest='action',required=True)
 for cmd in ('assemble','rebuild'):
  q=sub.add_parser(cmd);q.add_argument('--output',type=Path,default=Path('site' if cmd=='assemble' else 'rebuilt'))
  if cmd=='assemble':
   q.add_argument('--snapshot',type=Path,default=Path('snapshot'))
   q.add_argument('--inputs',type=Path,help='Formal input lock with checked map anchors (default: current)')
  else:
   q.add_argument('--raw-dir',type=Path,default=Path('evidence'))
   q.add_argument('--previous',type=Path)
 q=sub.add_parser('check');q.add_argument('dir',type=Path,nargs='?',default=Path('site'));q.add_argument('--browser',action='store_true')
 q=sub.add_parser('integrate',help='Build current formal inputs over a verified base snapshot')
 q.add_argument('--base',type=Path,required=True);q.add_argument('--output',type=Path,required=True)
 from src.jingweizhi.pipeline.integrate import CURRENT_INPUTS
 q.add_argument('--inputs',type=Path,default=CURRENT_INPUTS)
 q=sub.add_parser('history',help='Audit historical references and optionally archive unreferenced directories')
 q.add_argument('--output',type=Path,required=True);q.add_argument('--apply',action='store_true')
 q=sub.add_parser('inventory',help='Report files, imports and input/output classifications')
 q.add_argument('--output',type=Path,required=True)
 q=sub.add_parser('lock-inputs',help='Write a new formal-input hash manifest without overwriting history')
 q.add_argument('--output',type=Path,required=True)
 q=sub.add_parser('raster-stats',help='Summarize a local WGS84 GeoTIFF within a GeoJSON polygon')
 q.add_argument('--raster',type=Path,required=True);q.add_argument('--geometry',type=Path,required=True)
 q.add_argument('--quantity',choices=['elevation','population_per_cell'],required=True)
 q.add_argument('--unit',required=True);q.add_argument('--source',required=True);q.add_argument('--date',required=True);q.add_argument('--license',required=True)
 q=sub.add_parser('test',help='Run Python tests, optionally Node and browser regressions')
 q.add_argument('--node',action='store_true',help='Also run tests/map-*.test.cjs with node --test')
 q.add_argument('--site',type=Path);q.add_argument('--browser',action='store_true',help='Run browser regressions against --site')
 q.add_argument('--executable',type=Path,help='Chromium executable for browser regressions')
 q.add_argument('--handoff-base',type=Path,help='Optionally run the isolated indicator/page maintenance exercise against this base')
 q.add_argument('--archives',type=Path,help='Verify local archives against --site and replay the extracted offline and source bundles')
 q.add_argument('--unpack',type=Path,help='Fresh output directory required with --archives')
 for command,help_text in (
   ('map-benchmark','Run serial local render and capacity budgets, preserving every result'),
   ('map-inventory','Audit map coverage and sources against a built site'),
   ('map-service','Explicit live third-party tile requests; never part of test or build')):
  q=sub.add_parser(command,help=help_text)
  q.add_argument('--site',type=Path,required=True)
  if command!='map-service':q.add_argument('--output',type=Path,required=True)
  if command!='map-inventory':q.add_argument('--executable',type=Path)
  if command=='map-service':q.add_argument('--live',choices=['osm','gibs','both'],required=True)
 sub.add_parser('countries')
 q=sub.add_parser('serve');q.add_argument('dir',type=Path,nargs='?',default=Path('site'));q.add_argument('--port',type=int,default=8765)
 a=p.parse_args()
 if a.action=='integrate':
  from src.jingweizhi.pipeline.integrate import integrate
  integrate(a.base,a.output,a.inputs)
 elif a.action=='raster-stats':
  from src.jingweizhi.geography.map_raster import summarize
  geometry=json.loads(a.geometry.read_text(encoding='utf8'))
  if geometry.get('type')=='Feature':geometry=geometry.get('geometry')
  print(json.dumps(summarize(a.raster,geometry,quantity=a.quantity,unit=a.unit,source=a.source,date=a.date,license=a.license),ensure_ascii=False))
 elif a.action=='lock-inputs':
  from src.jingweizhi.pipeline.integrate import lock_inputs
  lock_inputs(a.output)
 elif a.action=='history':
  from src.jingweizhi.pipeline.history import archive_history
  archive_history(a.output,a.apply)
 elif a.action=='inventory':
  from src.jingweizhi.pipeline.inventory import write_inventory
  write_inventory(a.output)
 elif a.action in ('map-benchmark','map-service','map-inventory'):
  if getattr(a,'executable',None):os.environ['MAP_BROWSER_EXECUTABLE']=str(a.executable.resolve())
  site=a.site.resolve()
  if not (site/'map-platform-index.js').is_file():p.error('Missing map site')
  if a.action=='map-service':
   run(ROOT,'tests/integration/map_real_service.py',site,'--live',a.live)
  else:
   output=a.output.resolve()
   if output.is_relative_to(site):p.error('Keep reports outside the input site')
   fresh(output)
   if a.action=='map-inventory':
    run(ROOT,'tests/integration/map_inventory.py',site,'--output',output)
   else:
    from src.jingweizhi.pipeline.map_benchmark import benchmark
    benchmark(site,output,run)
 elif a.action=='test':
  if a.browser and not a.site:p.error('--browser requires --site')
  if a.executable and not (a.browser or a.archives):p.error('--executable requires --browser or --archives')
  if a.archives and not (a.site and a.unpack):p.error('--archives requires --site and --unpack')
  if a.unpack and not a.archives:p.error('--unpack requires --archives')
  if a.node:
   node=shutil.which('node')
   if not node:p.error('--node requires Node.js on PATH')
   suites=sorted((ROOT/'tests').glob('map-*.test.cjs'))
   if not suites:p.error('No tests/map-*.test.cjs found')
  subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-v'],check=True)
  if a.node:subprocess.run([node,'--test',*suites],check=True)
  if a.executable:os.environ['MAP_BROWSER_EXECUTABLE']=str(a.executable.resolve())
  if a.browser:
   for script in ['test_frontend_fixes.py','test_strength_browser.py','test_country_frontend.py','test_directory_integration.py','test_remote_sensing_browser.py','tests/integration/directory_loading_browser.py','tests/integration/urban_browser.py']:
    run(ROOT,script,a.site.resolve())
   for script in MAP_BROWSERS:
    run(ROOT,'tests/integration/'+script,a.site.resolve())
  if a.handoff_base:run(ROOT,'tests/integration/handoff.py','--base',a.handoff_base.resolve())
  if a.archives:run(ROOT,'tests/integration/map_archives.py',a.site.resolve(),a.archives.resolve(),a.unpack.resolve())
 elif a.action=='assemble':assemble(a.output.resolve(),a.snapshot.resolve(),a.inputs)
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
