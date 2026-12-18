"""Deterministic offline, source and deployable bundles. Never uploads files."""
from pathlib import Path
from datetime import datetime
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import argparse,hashlib,shutil,os,tempfile
from manage import ROOT,sources,copy,enrolled,fresh,MAP_DOCS
from src.jingweizhi.pipeline.verify import listed,validate,sha
from src.jingweizhi.pipeline.library import data_files,web_files,manifest
from src.jingweizhi.pipeline.audit import EDITION
from src.jingweizhi.pipeline.coverage_report import coverage
from io import BytesIO
def archive(destination,entries,expected=None):
 with ZipFile(destination,'w',compression=ZIP_DEFLATED,allowZip64=True) as z:
  for name,f in sorted(entries.items()):
   assert name[0]!='/' and '..' not in name.split('/') and '\\' not in name
   info=ZipInfo(name,datetime.fromisoformat(EDITION).timetuple()[:6])
   info.create_system=3;info.external_attr=0o100644<<16;info.compress_type=ZIP_DEFLATED
   with (BytesIO(f) if isinstance(f,bytes) else f.open('rb')) as inp,z.open(info,'w') as out:
    if expected and name in expected:
     digest=hashlib.sha256()
     while chunk:=inp.read(1024*1024):
      digest.update(chunk);out.write(chunk)
     if digest.hexdigest()!=expected[name]:raise ValueError('Changed during packaging: '+name)
    else:shutil.copyfileobj(inp,out,1024*1024)
 with ZipFile(destination) as z:assert z.testzip() is None and len(entries)==len(z.namelist())
 print(destination.name,round(destination.stat().st_size/2**20,1),'MiB',len(entries),'files',flush=True)
def compress(site,target,staging,archives_only=False):
 if archives_only and target.resolve().is_relative_to(site.resolve()):
  raise ValueError('Keep output outside the input site')
 fresh(target)
 if archives_only:manifest_hash=sha(site/'SHA256SUMS.txt')
 validate(site,full=True,strict=not staging)
 raw=listed(site/'SHA256SUMS.txt');ids=enrolled()
 keys=data_files(ids,site);ui=web_files()
 assert keys|ui==set(raw),(set(raw)-keys-ui,(keys|ui)-set(raw))
 from ..common.assets import web_sources
 assets=web_sources()
 for n in ui:assert sha(assets[n])==raw[n],('stale UI',n)
 for i in ids[1:]:
  import json
  assert json.loads((site/('profile-'+i+'.json')).read_bytes())==json.loads((ROOT/'countries'/i/'profile.json').read_bytes()),i
 with tempfile.TemporaryDirectory(prefix='.jing-release-',dir=target.parent) as td:
  rel=Path(td)/'release';rel.mkdir()
  docs={k:ROOT/k for k in ('README.md','LICENSE','METHOD.md','DEPLOY.md','IMPLEMENTATION_STATUS.md','DEVELOPMENT_PLAN.md')}
  for k,p in docs.items():shutil.copyfile(p,rel/k)
  coverage(site,rel/'COVERAGE.md')
  docs['COVERAGE.md']=rel/'COVERAGE.md'
  deliver=sorted([*raw,'SHA256SUMS.txt'])
  expected=None
  if archives_only:
   # Each archive reads the live site separately. Check the exact bytes written.
   expected={**raw,'SHA256SUMS.txt':manifest_hash}
   served={k:site/k for k in deliver}
  else:
   copy(site,rel/'site',deliver)
   copy(site,rel/'atlas',deliver)
   served={k:rel/'site'/k for k in deliver}
  archive(rel/'site.zip',served,expected)
  jump='''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="refresh" content="0; url=atlas/index.html"><title>打开经纬志</title></head><body><p><a href="atlas/index.html">打开经纬志</a>　<a href="atlas/guide.html">前往资料库</a></p></body></html>'''.encode()
  (rel/'START.html').write_bytes(jump)
  offline={'atlas/'+k:v for k,v in served.items()}
  offline.update(docs);offline['START.html']=jump
  offline.update({name:ROOT/name for name in MAP_DOCS})
  archive(rel/'offline.zip',offline,{'atlas/'+k:v for k,v in expected.items()} if expected else None)
  code={k:ROOT/k for k in sources()}
  code['COVERAGE.md']=docs['COVERAGE.md']
  archive(rel/'code.zip',code)
  snapshot={'snapshot/'+k:served[k] for k in keys}
  snapshot['snapshot/SHA256SUMS.txt']=''.join(raw[k]+'  '+k+'\n' for k in sorted(keys)).encode('utf-8')
  archive(rel/'source.zip',{**code,**snapshot},{'snapshot/'+k:raw[k] for k in keys} if archives_only else None)
  if not archives_only:
   from src.jingweizhi.pipeline.verify import checksums
   for k in ('atlas','site'):assert checksums(rel/k)==raw
  manifest(rel,{p.name for p in rel.iterdir() if p.is_file()})
  rel.rename(target)
 print('Ready',target)
if __name__=='__main__':
 os.chdir(ROOT)
 parser=argparse.ArgumentParser()
 parser.add_argument('--site',type=Path,default=Path('site'))
 parser.add_argument('--output',type=Path,default=Path('release'))
 parser.add_argument('--staging',action='store_true',help='ignore working files absent from the allowlist')
 parser.add_argument('--archives-only',action='store_true',help='skip unpacked site and atlas copies; extract offline.zip before opening START.html')
 a=parser.parse_args()
 compress(a.site.resolve(),a.output.resolve(),a.staging,a.archives_only)

