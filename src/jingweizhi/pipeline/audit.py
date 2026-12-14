"""Changes against a compact public baseline. No source binaries are distributed."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from pathlib import Path
from collections import Counter
import json,hashlib,sqlite3,csv,math,re,argparse
from datetime import date
EDITION='2026-12-14'
OUT=(WORKSPACE_ROOT / 'atlas')
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db_read(p):
 return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
def data(x):
 return json.dumps(x,ensure_ascii=False,allow_nan=False,separators=(',',':'))
def fp(v):
 return hashlib.sha256(data(v).encode()).hexdigest()
def facts(db):
 def has(t):return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name=?",(t,)).fetchone())
 for i,k,y,v in db.execute("select entity,metric,year,value from observation where metric!='MS.MIL.XPND.GD.ZS'"):
  yield ('global',i,k,y),[v]
 for n,y,p,v,k,u in db.execute('select name,year,period,value,source,unit from jp_current'):
  yield ('national','JPN',n,y),[float(v),u,p,k]
 if has('national_value'):
  for i,n,y,v,u,p,s in db.execute("select entity,name,year,value,unit,period,source from national_detail where entity!='JPN'"):
   yield ('national',i,n,y),[float(v),u,p,s]
 if has('jp_month_detail'):
  for code,month,v,u,s,kind in db.execute("select metric,month,value,unit,source,status from jp_month_detail where preferred"):
   yield ('jp_month','JPN',code,month),[float(v),u,s,kind]
 for row in db.execute('select * from jp_pref'):
  for field,v in zip(['population2025','over65pct2025','area2026','cropsHa2024','affected2024','station','meanC','rainMM','sunHours'],row[4:-1]):
   yield ('jp_pref',row[0],field,''),[v]
def signature(db):
 return {k:(fp(v),v[0]) for k,v in facts(db)}
def freeze(dbfile,target):
 d=db_read(dbfile)
 with Path(target).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['group','entity','indicator','year','sha256','value_json'])
  for k,(h,v) in sorted(signature(d).items()):w.writerow([*k,h,data(v)])
 d.close()
def changes(d,previous=None,root=None,baseline=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 baseline=Path(baseline) if baseline is not None else WORKSPACE_ROOT/"baseline.csv"
 if previous:
  old=db_read(previous);before=signature(old);old.close()
 else:
  with baseline.open(encoding='utf-8-sig',newline='') as f:
   rows=csv.reader(f);next(rows)
   before={(g,i,k,int(y) if y.isdecimal() else y):(h,json.loads(v)) for g,i,k,y,h,v in rows}
 now=signature(d);counts=Counter()
 with (OUT/'changes.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(['scope','entity','metric','year','status','before_sha256','after_sha256','before','after'])
  for key in sorted(set(before)|set(now)):
   a=before.get(key);b=now.get(key)
   status='unchanged' if a==b else 'added' if not a else 'removed' if not b else 'revision'
   if status=='revision':
    if a[1]==b[1]:status='reference_or_unit'
    elif all(type(v) in (float,int) for v in (a[1],b[1])) and math.isclose(a[1],b[1],rel_tol=1e-10,abs_tol=1e-12):status='precision'
   counts[status]+=1
   if status!='unchanged':w.writerow([*key,status,a[0] if a else '',b[0] if b else '',a[1] if a else '',b[1] if b else ''])
 return dict(counts)
def main(previous=None,root=None,baseline=None,lockfile=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 baseline=Path(baseline) if baseline is not None else WORKSPACE_ROOT/"baseline.csv"
 lockfile=Path(lockfile) if lockfile is not None else WORKSPACE_ROOT/"sources.lock.json"
 d=db_read(OUT/'atlas.sqlite')
 def q(sql):return d.execute(sql).fetchone()[0]
 assert q('pragma integrity_check')=='ok' and not d.execute('pragma foreign_key_check').fetchall()
 lock=json.loads(lockfile.read_bytes())
 assert lock['edition']==EDITION
 hashes={r['receipt']['sha256'] for r in lock['files']}
 for key,h in d.execute('select id,sha256 from jp_source union all select id,sha256 from jp_month_source union all select id,sha256 from source union all select metric,sha256 from metadata'):
  if h:assert h in hashes,(key,h)
 sources=[]
 for f in lock['files']:
  r=f['receipt']
  sources.append(dict(path=f['path'],role=f['role'],bytes=f['size'],sha256=r['sha256'],url=r['url'],retrieved=r.get('time',r.get('retrieved'))))
 (OUT/'sources.json').write_text(data(sources),encoding='utf8')
 with (OUT/'inputs.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(sources[0]));w.writeheader();w.writerows(sources)
 tables={t:q('select count(*) from "'+t+'"') for t, in d.execute("select name from sqlite_master where type in ('table','view') and name not like 'sqlite_%' order by name")}
 info=dict(edition=EDITION,schema=3,sha256=sha(OUT/'atlas.sqlite'),inputs=len(sources),input_sha256=sha(OUT/'sources.json'),tables=tables,
  baseline=sha(previous or baseline),changes=changes(d,previous,OUT,baseline),
  domains=q('select count(distinct domain) from global_metric'),map_units=q('select sum(mapped) from entity_profile'),
  statistical_units=q('select count(distinct entity) from observation'),
  global_by_year=dict(d.execute('select year,count(*) from observation group by year order by year')),
  national_full=q('select sum(full_5y) from national_profile'),
  national_latest=q('select count(*) from national_value where year=2026'),
  with_hash=q('select count(sha256) from national_source'),
  layers={stem:dict(rows=n,sha256=sha(OUT/(stem+'.geojson'))) for stem,n in d.execute("select geojson_stem,features from spatial_catalog order by geojson_stem")})
 (OUT/'snapshot.json').write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 print('Publication audit',info['changes'],info['inputs'],'inputs,',tables['national_profile'],'national profiles')
 d.close()
if __name__=='__main__':
 parser=argparse.ArgumentParser()
 parser.add_argument('--output',type=Path,default=OUT)
 parser.add_argument('--baseline',type=Path)
 parser.add_argument('--lockfile',type=Path)
 parser.add_argument('--previous',type=Path,help='earlier atlas.sqlite in place of baseline.csv')
 parser.add_argument('--freeze',type=Path,help='export signatures of the --previous database to this CSV')
 a=parser.parse_args()
 if a.freeze:
  if not a.previous:parser.error('provide --previous with --freeze')
  freeze(a.previous,a.freeze)
 else:main(a.previous,a.output,a.baseline,a.lockfile)
