"""Portable offline QA for a candidate static tree, including original-source checks."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import argparse,csv,hashlib,html.parser,itertools,json,math,os,re,sqlite3,sys
from pathlib import Path
from urllib.parse import urlsplit,unquote
from src.jingweizhi.pipeline.audit import db_read,sha
if not __debug__:raise SystemExit('Run without -O. Verification depends on assertions.')
OMIT={'CHN','HKG','MAC','TWN'}
def parse_js(p):
 return json.loads(p.read_text(encoding='utf-8-sig').split('=',1)[1].rstrip('\r\n; '))
def listed(file):
 files={}
 for row in file.read_text('utf-8').splitlines():
  h,sep,k=row.partition('  ')
  assert sep and re.fullmatch('[0-9a-f]{64}',h) and re.fullmatch('[A-Za-z0-9_.-]+',k) and k not in ('.','..') and k not in files,k
  files[k]=h
 assert files
 return files
def checksums(root,strict=True):
 files=listed(root/'SHA256SUMS.txt')
 for k,h in files.items():
  p=root/k
  assert p.is_file() and not p.is_symlink() and sha(p)==h,'missing or changed file '+k
 extra={p.name for p in root.iterdir()}-set(files)-{'SHA256SUMS.txt'}
 if strict:assert not extra,('unexpected items',extra)
 assert 'data.js' not in files
 return files
class Links(html.parser.HTMLParser):
 def __init__(self):
  super().__init__();self.links=[];self.ids=set()
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if a.get('id'):
   assert a['id'] not in self.ids,('duplicated id',a['id'])
   self.ids.add(a['id'])
  for v in ('href','src','action','poster'):
   if not a.get(v):continue
   u=urlsplit(a[v])
   if u.scheme or u.netloc:
    assert (tag=='a' and u.scheme in ('https','http')) or u.scheme=='data',a[v]
   elif u.path:self.links.append(unquote(u.path))
def compare_csv(d,root,k,query):
 cursor=d.execute(query)
 with (root/(k+'.csv')).open(encoding='utf-8-sig',newline='') as f:
  rows=csv.reader(f)
  assert next(rows)==[r[0] for r in cursor.description],k
  n=0
  for n,(a,b) in enumerate(itertools.zip_longest(rows,cursor),1):
   assert a is not None and b is not None and a==['' if x is None else str(x) for x in b],(k,n)
  assert n
def source_check(d):
 from src.jingweizhi.sources.locks import hydrate,lock
 hydrate('evidence')
 obs={(i,k,y):v for i,k,y,v in d.execute('select * from observation')}
 entities={r[0] for r in d.execute('select id from entity')}
 checked=set()
 for record in lock():
  if record['role']!='crosscheck':continue
  p=(WORKSPACE_ROOT / 'evidence')/record['path']
  for r in json.loads(p.read_bytes())[1]:
   iso=r['countryiso3code'];k=r['indicator']['id'];y=int(r['date'])
   if iso not in entities or r['value'] is None:continue
   key=(iso,k,y)
   assert key in obs and math.isclose(obs[key],r['value'],rel_tol=1e-10,abs_tol=1e-12),key
   assert key not in checked,key
   checked.add(key)
 assert checked
 print('Cross-source API vs bulk',len(checked),'values across',len({k[1] for k in checked}),'series',flush=True)
def verify_districts(d,root):
 expected={(k,y):n for k,y,n in d.execute("select entity,year,sum(population) from official_region group by entity,year")}
 assert expected['PHL',2024]+1708==112729484
 assert expected['USA',2025]==341784857 and expected['KOR',2026]==51064455
 assert expected['JPN',2020]==126146099 and expected['JPN',2025]==122972528
 assert d.execute("select count(*) from subregion_links where entity='KOR' and code='12' and year=2026").fetchone()==(2,)
 assert not d.execute('select * from subregion_links join district using(uid) where subregion_links.entity!=district.entity').fetchall()
 assert not d.execute("select * from official_region a where not exists (select 1 from subregion_links l where l.entity=a.entity and l.code=a.code and l.year=a.year)").fetchall()
 assert not d.execute("select * from district_estimate e join district d using(uid) left join district_coverage c on d.entity=c.entity and c.year=e.year where c.source is null").fetchall()
 for i,y,total,n,u,p,c,k,agg,ng,count in d.execute("""select c.entity,c.year,c.grid_total,c.matched,c.unassigned,c.matched_pct,c.matched_cells,c.subregions_with_data,
  coalesce(sum(estimated_people),0),coalesce(sum(positive_cells),0),count(e.uid) from district_coverage c join district d using(entity)
  left join district_estimate e on e.uid=d.uid and c.year=e.year group by c.entity,c.year"""):
  assert math.isclose(total,n+u,abs_tol=.00001) and math.isclose(n,agg,abs_tol=.001) and ng==c and k==count,(i,y)
  if total:assert math.isclose(p,n/total*100,abs_tol=.0001)
 info=parse_js(root/'district-data.js')
 assert len(info['items'])==d.execute('select count(*) from district').fetchone()[0]
 assert len(info['sources'])==d.execute('select count(*) from district_source').fetchone()[0]
 assert set(parse_js(root/'district-shapes.js'))=={r['uid'] for r in info['items']}
 assert sum(len(v) for v in info['wp'].values())==d.execute('select count(*) from district_estimate').fetchone()[0]
 compare_csv(d,root,'official_region','select * from official_region order by 1,2,3,4')
def verify_months(d,root,raw=False):
 data=parse_js(root/'monthly-data.js')
 assert sorted(map(tuple,data['items']))==d.execute('select * from jp_month_metric order by id').fetchall()
 assert len(data['items'])==144 and len(data['sources'])==398
 assert {r[0]:list(r[1:]) for r in d.execute('select * from jp_month_source')}==data['sources']
 compare_csv(d,root,'jp_month_detail','select * from jp_month_detail order by metric,month,issued desc')
 compare_csv(d,root,'jp_month_source','select * from jp_month_source order by id')
 compare_csv(d,root,'jp_month_metric','select * from jp_month_metric order by id')
 vals={}
 for code,a in data['values'].items():
  for ym,v,status,change,unit,src,tab,loc,preferred,scale in a:
   assert (code,ym,src) not in vals
   vals[code,ym,src]=(v,status,tab,loc,change,unit,scale,preferred)
 assert len(vals)==15579
 for code,ym,src,*row in d.execute('select * from jp_month'):
  assert vals.pop((code,ym,src))==tuple(row),(code,ym,src)
 assert not vals
 assert not d.execute("""select metric,month from jp_month group by metric,month
 having sum(preferred)<>1 or max(status='月报')>max(status='月报' and preferred)""").fetchall()
 assert d.execute("select count(*) from jp_month where preferred").fetchone()[0]==9183
 assert d.execute("select count(*) from jp_month where preferred and metric like 'e%'").fetchone()[0]==80*69
 checks={('e0_100','2026-09'):2987242,('e0_001','2024-07'):36527494,('e1_0C1','2026-05'):18169000,('e3_7G','2023-11'):13052798,('e2_D7','2026-09'):9690497}
 primary={(c,y):v for c,y,v in d.execute("select metric,month,value from jp_month where preferred")}
 for k,v in checks.items():assert primary[k]==v,k
 # A sudden ratio of 1000 would suggest a lost unit conversion. This is checked against the full record.
 assert not d.execute("""select metric,month from jp_month where value>0 and metric like 'e%'
 group by metric,month having max(value)>2*min(value)""").fetchall()
 for y in range(2021,2027):
  for m in range(1,13):
   ym='%04d-%02d'%(y,m)
   if ym>'2026-09':break
   for t in [0,1]:
    for z in [0,1]:
     a,b,c=[primary[f'e0_{t}{i}{z}',ym] for i in range(3)]
     assert abs(a-b-c)<=1,(ym,a,b,c)
   for z in ('E','G'):
    a,b,c,e=[primary['e3_'+str(i)+z,ym] for i in (7,11,12,13)]
    assert abs(a-b-c-e)<=2,(ym,a,b,c,e)
 if not raw:return
 if (WORKSPACE_ROOT/'.deps').is_dir():sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
 import unicodedata
 from openpyxl import load_workbook
 from openpyxl.utils.cell import coordinate_to_tuple
 import xlrd
 import pymupdf
 count=0
 for k,_,_,_,_,h,*_ in d.execute('select * from jp_month_source'):
  p=(WORKSPACE_ROOT / 'evidence/sources')/k
  assert sha(p)==h
  src_rows=d.execute("select metric,month,source_value,source_multiplier,sheet,cell from jp_month_detail where source=?",(k,)).fetchall()
  assert src_rows
  if k.endswith('.pdf'):
   with pymupdf.open(p) as doc:
    text=unicodedata.normalize('NFKC',doc[7].get_text(sort=True)).replace(',','')
    for code,ym,v,scale,tab,cell in src_rows:
     title=cell.split(' / ')[0]
     assert ym=='2023-11' and any(''.join(line.split()).startswith(title) and str(int(v)) in line.split() for line in text.splitlines())
     count+=1
   continue
  with p.open('rb') as f:modern=f.read(2)==b'PK'
  w=load_workbook(p,data_only=True) if modern else xlrd.open_workbook(p)
  for code,ym,v,scale,sheet,cell in src_rows:
   r,c=coordinate_to_tuple(cell)
   actual=w[sheet][cell].value if modern else w.sheet_by_name(sheet).cell_value(r-1,c-1)
   assert math.isclose(float(actual),v,rel_tol=1e-13,abs_tol=1e-12),(k,sheet,cell,v,actual)
   if code.startswith('e0_') and k.startswith('transport-0-'):
    assert w[sheet].cell(4,c).value in ('千人','トン','千人キロ','千トンキロ')
   if code.startswith('e1_'):
    hdr=w[sheet].cell(r,2).value if k.startswith('transport-1-') else w[sheet].cell(8-int(code[3]),c).value
    assert hdr in ('千トン','千人','千人キロ','千トンキロ','百万トンキロ','百万人キロ'),(k,hdr)
    assert scale==(1000 if hdr.startswith('百万') else 1)
   count+=1
  if modern:w.close()
  else:w.release_resources()
 print('Monthly source cells checked',count)



def verified_database(path, expected):
 """Read a closed release DB sequentially on slow disks. Never write the source."""
 if not hasattr(sqlite3.Connection,'deserialize') or path.stat().st_size > 192*1024**2:
  return db_read(path)
 if any(path.with_name(path.name+s).exists() for s in ('-wal','-shm','-journal')):
  return db_read(path)
 try:
  data=path.read_bytes()
 except MemoryError:
  return db_read(path)
 if hashlib.sha256(data).hexdigest()!=expected:
  raise ValueError('Database changed during verification: '+path.name)
 # WAL-mode images cannot be used with sqlite3_deserialize.
 if data[18:20]!=b'\x01\x01':
  return db_read(path)
 db=sqlite3.connect(':memory:')
 try:
  db.deserialize(data)
  db.execute('PRAGMA query_only=ON')
 except (MemoryError,sqlite3.Error):
  db.close()
  return db_read(path)
 return db


def validate(root,full=True,raw=False,strict=True):
 root=Path(root);files=checksums(root,strict)
 if "strength-data.js" in files:
  from src.jingweizhi.indicators.build import validate as validate_strength
  validate_strength(root)
 if "remote-sensing-data.js" in files:
  from src.jingweizhi.remote_sensing.build import validate as validate_remote
  validate_remote(root)
 if "directory-data.js" in files:
  from src.jingweizhi.directory.build import validate as validate_directory
  validate_directory(root)
 if "map-platform-index.js" in files:
  from src.jingweizhi.geography.map_platform import validate as validate_map
  validate_map(root)
 for name in files:
  if not name.endswith('.html'):continue
  p=Links();p.feed((root/name).read_text('utf-8-sig'))
  assert 'main' in p.ids and all(k in files or k=='SHA256SUMS.txt' for k in p.links),(name,[k for k in p.links if k not in files])
 meta=json.loads((root/'snapshot.json').read_bytes())
 d=verified_database(root/'atlas.sqlite',files['atlas.sqlite'])
 g=verified_database(root/'resilience.gpkg',files['resilience.gpkg'])
 def scalar(q):return d.execute(q).fetchone()[0]
 assert files['atlas.sqlite']==meta['sha256'] and files['sources.json']==meta['input_sha256']
 for db in (d,g):
  assert db.execute('pragma '+('integrity_check' if full else 'quick_check')).fetchall()==[('ok',)]
  assert not db.execute('pragma foreign_key_check').fetchall()
 for t,n in meta['tables'].items():
  assert re.fullmatch(r'\w+',t) and scalar('select count(*) from "'+t+'"')==n,t
  assert not scalar("select count(*) from observation where year not between 2021 and 2026 or value is null")
 assert not scalar("select count(*) from metric left join metadata on metric.id=metadata.metric where metadata.metric is null")
 assert scalar('select count(distinct entity) from alias')==scalar('select count(*) from entity')
 assert scalar('select count(*) from observation')==sum(meta['global_by_year'].values())
 assert scalar("select count(*) from global_metric where family='WDI' and metric in (select metric from metadata where terms not in ('CC BY-4.0','CC BY 4.0'))")==0
 assert not scalar("select count(*) from indicator_audit a join metric m on a.metric=m.id where decision!='收录'")
 assert scalar('select count(distinct domain) from global_metric')==15
 assert not scalar("select count(*) from observation o left join global_metric g on g.metric=o.metric left join entity e on o.entity=e.id where g.metric is null or e.id is null")
 assert not scalar("select count(*) from (select 1 from jp_value group by name,year having sum(preferred)<>1 or count(distinct unit)>1 or count(distinct period)>1)")
 assert scalar('select count(*) from jp_pref')==47
 assert scalar('select sum(population2025) from jp_pref')==scalar('select sum(pop2025) from jp_municipal')==scalar("select value from jp_current where name='普查人口' and year=2025")
 assert scalar('select count(*) from jp_current')==scalar("select count(*) from national_value where entity='JPN'")
 all_ids={r[0] for r in d.execute('select id from entity')};assert not (all_ids&OMIT)
 index=parse_js(root/'profiles.js')
 assert set(index)=={r[0] for r in d.execute('select entity from national_profile')}
 assert set(index)<=(all_ids-OMIT) and set(index)>={'JPN','KOR','USA','PHL','ISR'}
 assert set(index)=={k[8:-5] for k in files if re.fullmatch('profile-[A-Z]{3}.json',k)}
 for k,r in index.items():
  f='profile-'+k
  assert r['sha256']==files[f+'.json']==d.execute("select sha256 from national_profile where entity=?",(k,)).fetchone()[0]
  obj=json.loads((root/(f+'.json')).read_bytes())
  assert obj==parse_js(root/(f+'.js')) and obj['id']==k
  assert sorted(s['domain'] for s in obj['sections'])==list(range(1,16))
  refs={s['id'] for s in obj['sources']}
  assert len(refs)==len(obj['sources'])==r['sources'] and len(obj['series'])==r['count']
  for s in obj['sections']+obj['cases']:assert set(s['sources'])<=refs and s['sources']
  vals={(name,y):(v,source,period,kind,locator) for name,y,v,source,period,kind,locator in d.execute('select name,year,value,source,period,kind,locator from national_value where entity=?',(k,))}
  assert len(vals)==r['observations']
  for series in obj['series']:
   for year,v in series['values'].items():
    ref={**series,**series.get('refs',{}).get(year,{})}
    assert vals.pop((series['name'],int(year)))==(v,ref['source'],ref['period'],ref['kind'],ref['locator'])
  assert not vals
 for stem,name,n in d.execute('select geojson_stem,gpkg_layer,features from spatial_catalog'):
  assert re.fullmatch(r'\w+',name)
  assert n==meta['layers'][stem]['rows'] and files[stem+'.geojson']==meta['layers'][stem]['sha256']
  assert g.execute("select srs_id from gpkg_contents where table_name=?",(name,)).fetchone()==(4326,)
  assert n==g.execute('select count(*) from '+name).fetchone()[0]==g.execute('select count(*) from rtree_'+name+'_geom').fetchone()[0]
  if full:
   xs=json.loads((root/(stem+'.geojson')).read_bytes())['features']
   assert len(xs)==n and all(x['geometry'] for x in xs)
   if stem in ('world','country_map','road_by_area','rail_by_area'):assert all(x['properties'].get('entity',x['properties'].get('id')) in all_ids for x in xs)
   del xs
 assert len(meta['layers'])==g.execute("select count(*) from gpkg_contents").fetchone()[0]
 lib=parse_js(root/'library-data.js')
 assert lib['summary']==meta and len(lib['cases'])==meta['tables']['national_case']
 assert all(files[row['file']]==row['sha256'] and (root/row['file']).stat().st_size==row['bytes'] for row in lib['files'])
 if full:
  compare_csv(d,root,'national_detail','select * from national_detail order by 1,2,3,4,6')
  compare_csv(d,root,'international','select * from observation_detail order by entity,metric,year')
  obj=parse_js(root/'nations.js')
  assert set(obj['ent'])==all_ids and set(obj['metrics'])=={r[0] for r in d.execute('select id from metric')}
  assert sum(len(z) for x in obj['obs'].values() for z in x.values())==meta['tables']['observation']
  for i,k,y,v in d.execute('select * from observation'):assert obj['obs'][i][k][str(y)]==v
  for i,k,y,v in d.execute('select * from observation_status'):assert obj['flags'][i][k][str(y)]==v
 if full:
  verify_districts(d,root)
  verify_months(d,root,raw)
 if raw:source_check(d)
 d.close();g.close()
 print('Verified',len(files),'files,',len(index),'national profiles,',len(all_ids),'entities,',len(meta['layers']),'GIS layers',flush=True)
 return meta
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('root',type=Path,nargs='?',default=(WORKSPACE_ROOT / 'atlas'))
 p.add_argument('--lite',action='store_true',help='skip full CSV, JS and geometry scans')
 p.add_argument('--raw',action='store_true',help='check original inputs under evidence/')
 p.add_argument('--staging',action='store_true',help='allow unrelated local working files not listed in the release')
 a=p.parse_args();validate(a.root,not a.lite,a.raw,not a.staging)
