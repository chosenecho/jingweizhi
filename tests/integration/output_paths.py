"""Rebuild national and evaluation outputs against a supplied real snapshot."""
import sys,shutil,tempfile,subprocess,os,hashlib,json
from contextlib import closing
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.jingweizhi.common.paths import ROOT

def main(site):
 with tempfile.TemporaryDirectory() as td:
  workspace=Path(td);target=workspace/'result';target.mkdir();elsewhere=workspace/'cwd';elsewhere.mkdir()
  for name in ['atlas.sqlite','jp_cases.json','jp_sources.json']:shutil.copyfile(site/name,target/name)
  env={**os.environ,'JING_OFFLINE':'1','PYTHONDONTWRITEBYTECODE':'1'}
  for entry in ['country.py','evaluate.py']:
   subprocess.run([sys.executable,'-X','utf8',str(ROOT/entry),'--output',str(target)],cwd=elsewhere,env=env,check=True)
  expected=[p for p in target.iterdir() if p.suffix!='.sqlite']
  for path in expected:
   assert path.read_bytes()==(site/path.name).read_bytes(),path.name
  import sqlite3
  with closing(sqlite3.connect(target/'atlas.sqlite')) as actual,closing(sqlite3.connect(site/'atlas.sqlite')) as baseline:
   tables=['national_source','national_section','national_case','national_profile','national_series','national_value','assessment','assessment_factor']
   for table in tables:
    assert sorted(actual.execute('select * from '+table).fetchall(),key=repr)==sorted(baseline.execute('select * from '+table).fetchall(),key=repr),table
   assert actual.execute('pragma integrity_check').fetchone()[0]=='ok'
   assert not actual.execute('pragma foreign_key_check').fetchall()
  # Audit should also keep its files in the requested output directory.
  with closing(sqlite3.connect(site/'atlas.sqlite')) as db:
   for stem, in db.execute('select geojson_stem from spatial_catalog'):
    shutil.copyfile(site/(stem+'.geojson'),target/(stem+'.geojson'))
  subprocess.run([sys.executable,'-X','utf8',str(ROOT/'audit.py'),'--output',str(target)],cwd=elsewhere,env=env,check=True)
  for name in ['sources.json','inputs.csv','changes.csv']:
   assert (target/name).read_bytes()==(site/name).read_bytes(),name
  actual=json.loads((target/'snapshot.json').read_bytes());baseline=json.loads((site/'snapshot.json').read_bytes())
  # Rewriting SQLite can change its physical bytes while preserving every row.
  actual.pop('sha256');baseline.pop('sha256')
  assert actual==baseline
  assert not list(elsewhere.iterdir())
  print(json.dumps(dict(files=len(expected),tables=len(tables),byte_equal=True,semantic_equal=True,outside_cwd=True)))
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
