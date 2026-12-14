"""Subnational context on a fixed cartographic partition. No routing or interpolation."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
from pathlib import Path
from collections import Counter,defaultdict
import json,csv,sqlite3,shutil,math,hashlib,re
import shapely as sh,numpy as np
from shapely.geometry import shape,mapping
from pyproj import Geod,Transformer
import rasterio as rio
from rasterio.features import rasterize
from rasterio.windows import Window
from contextlib import ExitStack
from src.jingweizhi.world.global_build import OUT,dump,table,writejs
from src.jingweizhi.pipeline.audit import sha,db_read
from src.jingweizhi.sources.acquire import ROOT
GEOD=Geod(ellps='WGS84')
CACHE=(WORKSPACE_ROOT / 'work/territory')
SHAPES=(WORKSPACE_ROOT / 'evidence/jp/pref')
def id_hash(x):return hashlib.sha256(x.encode()).hexdigest()[:24]
def files_for_edition():
 return {a['path'].split('/')[-1] for a in json.loads((WORKSPACE_ROOT / 'sources.lock.json').read_bytes())['files'] if a['path'].startswith('sources/')}
def identity(a,ids):
 adm,unit=a['adm0_a3'],a['gu_a3']
 if adm in ('CHN','MAC','TWN','HKG') or a['sov_a3']=='CH1':return None
 if adm=='NLD' and str(a['iso_3166_2']).startswith('NL-BQ'):return 'BES'
 if adm=='NOR' and unit=='BVT':return None
 if unit in {'GUF','MTQ','GLP','REU','MYT','CCK','CXR','TKL'}:return unit
 if unit=='NSV':return 'SJM'
 k={'KOS':'XKX','PSX':'PSE','ALD':'ALA','SDS':'SSD','SAH':'ESH'}.get(adm,adm)
 return k if k in ids else None
def district_data(ids):
 records=[];areas=[];skipped=Counter()
 data=json.loads(SHAPES.read_bytes())
 for f in data['features']:
  a=f['properties'];i=identity(a,ids)
  if not i or not a['name']:
   skipped['outside_scope' if not i else 'unnamed']+=1;continue
  assert i in ids
  g=shape(f['geometry'])
  if not g.is_valid:g=sh.make_valid(g)
  if g.geom_type=='GeometryCollection':
   g=sh.union_all([part for part in sh.get_parts(g) if part.geom_type in ['Polygon','MultiPolygon']])
  g=sh.orient_polygons(g)
  assert g.is_valid and not g.is_empty and g.geom_type in ('Polygon','MultiPolygon')
  land=sum(abs(GEOD.geometry_area_perimeter(p)[0]) for p in sh.get_parts(g))/1e6
  assert land>0
  lang={'JPN':'ja','ISR':'he','THA':'th','KOR':'ko','RUS':'ru','DEU':'de','FRA':'fr','BRA':'pt','MEX':'es','ESP':'es','ITA':'it','TUR':'tr','UKR':'uk','EGY':'ar','POL':'pl','SAU':'ar','VNM':'vi','IDN':'id','GRC':'el','IND':'hi','NLD':'nl'}.get(i,'en')
  local=a.get('name_local') or a.get('name_'+lang) or a['name']
  rows=dict(uid=a['adm1_code'],entity=i,source_code=a['iso_3166_2'],zh=a.get('name_zh') or a['name'],name_en=a.get('name_en') or a['name'],local=local,kind=a.get('type_en') or a.get('type') or '',map_km2=round(land,4))
  records.append(rows);areas.append(g)
 assert len(records)==len({r['uid'] for r in records})
 print('Admin1',len(records),len({r['entity'] for r in records}),dict(skipped),flush=True)
 return records,areas
def tag(path):
 return sha(path)
def cache(key,run):
 CACHE.mkdir(exist_ok=True,parents=True)
 p=CACHE/(id_hash(key)+'.json')
 if p.exists():return json.loads(p.read_bytes())
 result=run()
 p.write_text(dump(result),encoding='utf-8')
 return result
def mapped_network(items,areas,part):
 path=OUT/('roads.geojson' if part=='road' else 'railroads.geojson')
 def calculate():
  features=json.loads(path.read_bytes())['features']
  pieces=sh.from_geojson([dump(f['geometry']) for f in features])
  tree=sh.STRtree(pieces)
  results=[]
  for a in areas:
   indices=tree.query(a,predicate='intersects')
   if len(indices):
    hits=pieces[indices]
    mask=~sh.contains(a,hits)
    if mask.any():hits[mask]=sh.intersection(hits[mask],a)
    value=math.fsum(abs(GEOD.geometry_length(s)) for s in hits if s.length>0)/1000
    results.append(round(value,4) if value>.00001 else None)
   else:results.append(None)
  return results
 lengths=cache('segments3_'+tag(path)+tag(SHAPES)+id_hash(','.join(r['uid'] for r in items)),calculate)
 assert len(lengths)==len(items)
 for r,km in zip(items,lengths):r[part+'_map_km']=km
 print('mapped lines',part,sum(x is not None for x in lengths),flush=True)
def census_us(records):
 # Vintage 2025, US resident population. AS, GU etc. are not in this source.
 fn=ROOT/'us-resident-2025.csv'
 stats=list(csv.DictReader(fn.open(encoding='utf-8-sig')))
 by_code={r['iso_3166_2']:r for r in [f['properties'] for f in json.loads(SHAPES.read_bytes())['features']] if r['adm0_a3']=='USA'}
 lookup={by_code[r['source_code']]['name']:r['uid'] for r in records if r['entity']=='USA'}
 assert len(lookup)==51
 for r in records:
  if r['entity']=='PRI':lookup['Puerto Rico']=r['uid']
 base=stats[0]
 states=[s for s in stats if s['SUMLEV']=='040' and s['STATE']!='72']
 assert len(states)==51 and set(r['NAME'] for r in states)<=lookup.keys()
 components=[]
 for y in range(2020,2026):
  keys=['POPESTIMATE','BIRTHS','DEATHS','INTERNATIONALMIG','DOMESTICMIG','NETMIG','RESIDUAL']
  for k in keys:
   s=k+str(y);observed=sum(int(r[s]) for r in states)
   if base[s] not in ('','X','N'):assert observed==int(base[s]),(s,observed,base[s])
  for j,r in enumerate(stats,2):
   if r['SUMLEV']!='040':continue
   uid=lookup.get(r['NAME'])
   if not uid:continue
   vals=[int(r[k+str(y)]) if re.fullmatch('-?[0-9]+',r[k+str(y)]) else None for k in keys]
   p,b,d,ext,local,mig,res=vals
   if r['STATE']!='72':
    assert ext+local==mig
    if y>2020:assert p-int(r['POPESTIMATE'+str(y-1)])==b-d+mig+res,(r['NAME'],y)
   components.append([uid,r['STATE'],r['NAME'],y,*vals,j])
 return components
def prep():
 d=db_read(OUT/'atlas.sqlite')
 ids={k for k, in d.execute('select id from entity')}
 d.close()
 items,areas=district_data(ids)
 rows=census_us(items)
 print('Census',len(rows),flush=True)
 for k in ['road','rail']:mapped_network(items,areas,k)
 return items,areas,rows

def wp_grids(records,areas,files):
 groups=defaultdict(list)
 for r,g in zip(records,areas):groups[r['entity']].append((r['uid'],g))
 paths=defaultdict(list)
 for file in files:
  reg=re.fullmatch(r'wp-([a-z]{3})-(202[0-6])\.tif',file)
  if reg and reg[1].upper() in groups:paths[reg[1].upper()].append((int(reg[2]),file))
 paths['JPN'].append((2025,'wpjpn.tif'))
 result=[];audit=[];ver=tag(SHAPES)
 def one(k):
  order=sorted(paths[k])
  keys=[key for key,area in groups[k]]
  hashes=[(y,n,tag(ROOT/n)) for y,n in order]
  def extract():
   ids=groups[k];N=len(ids);indexed=[(g,i+1) for i,(_,g) in enumerate(ids)]
   with ExitStack() as stack:
    ds={y:stack.enter_context(rio.open(ROOT/n)) for y,n in order}
    ds0=next(iter(ds.values()))
    assert all(d.transform.almost_equals(ds0.transform,precision=1e-9) and d.crs.to_epsg()==4326 and d.shape==ds0.shape and d.count==1 and d.nodata is not None and math.isclose(d.transform.a,1/120,rel_tol=1e-6) for d in ds.values()),k
    height,width=ds0.shape
    sums={y:np.zeros(N+1,dtype=np.float64) for y in ds}
    nums={y:np.zeros(N+1,dtype=np.int64) for y in ds}
    total={y:0.0 for y in ds}
    for i in range(0,height,512):
     for j in range(0,width,4096):
      window=Window(j,i,min(4096,width-j),min(512,height-i))
      pix=None
      for y,d in ds.items():
       a=d.read(1,window=window)
       assert np.isfinite(a).all() and ((a>=0)|(a==d.nodata)).all(),(k,y)
       active=a>0
       if not active.any():continue
       if pix is None:
        pix=rasterize(indexed,out_shape=a.shape,transform=ds0.window_transform(window),dtype='uint16',fill=0)
       vals=a[active];labels=pix[active]
       total[y]+=float(vals.sum(dtype='float64'))
       sums[y]+=np.bincount(labels,weights=vals,minlength=N+1)
       nums[y]+=np.bincount(labels,minlength=N+1)
    stats=[];group=[]
    for y,f in order:
     s=sums[y];n=nums[y];full=float(total[y]);matched=float(s[1:].sum())
     assert math.isclose(float(s.sum()),full,rel_tol=2e-11,abs_tol=1e-7),(k,y)
     for no,key in enumerate(keys,1):
      if n[no]:group.append([key,y,round(float(s[no]),6),int(n[no])])
     stats.append([k,y,f,round(full,6),round(matched,6),round(float(s[0]),6),round(100*matched/full,6) if full else None,int(n[1:].sum()),int(n[0]),int((n[1:]>0).sum()),N])
    return group,stats
  return cache('pop-v2'+k+ver+dump(hashes)+dump(keys),extract)
 with rio.Env(GDAL_CACHEMAX=128*1024*1024):
  for pos,k in enumerate(sorted(paths)):
   if pos%20==0:print('WorldPop region overlays',pos,'of',len(paths),flush=True)
   data,report=one(k)
   result.extend(data);audit.extend(report)
 print('WorldPop',len(result),'area-years,',len(audit),'files;',len(paths),'economies',flush=True)
 return result,audit
def trial():
 CACHE.mkdir(exist_ok=True,parents=True)
 it,ar,us=prep()
 files={p.name[:-5] for p in ROOT.glob('wp-*.tif.meta')}
 vals,stats=wp_grids(it,ar,files)
 (CACHE/'preview.json').write_text(dump(stats),encoding='utf-8')


def build():
 from src.jingweizhi.geography.official_regions import all_official
 items,areas,us=prep()
 files=files_for_edition()
 vals,stats=wp_grids(items,areas,files)
 tmp=OUT/'district.tmp'
 shutil.copyfile(OUT/'atlas.sqlite',tmp)
 db=sqlite3.connect(tmp)
 db.execute('pragma foreign_keys=on')
 official=all_official(db,items,us)
 sources={}
 receipts=json.loads((WORKSPACE_ROOT / 'sources.lock.json').read_bytes())['files']
 for entry in receipts:
  path=entry['path']
  if entry['role']!='district' and path not in {'jp/final','jp/pref','sources/wpjpn.tif','sources/pop25.xlsx','10m_railroads','10m_roads'}:continue
  key=path if path.startswith('jp/') else path.split('/')[-1];a=entry['receipt']
  agency='WorldPop · University of Southampton' if key.startswith('wp') else '韩国行政安全部' if key.startswith('kr-') else '以色列中央统计局' if key.startswith(('il-','isr-')) else '美国人口普查局' if key.startswith('us-') else 'Natural Earth' if key in ('jp/pref','10m_roads','10m_railroads') else '日本总务省统计局'
  sources[key]=dict(org=agency,url=a['url'],sha256=a['sha256'],retrieved=a.get('time',a.get('retrieved')))
 sources['phl-popcen']=dict(org='菲律宾统计局 · 2024 POPCEN，公告 2025-258',url='https://psa.gov.ph/system/files/phcd/1_2024%20POPCEN%20Press%20Release_Declaration%20of%20Count_Revised_ONS-signed_0.pdf',sha256=None,retrieved=None)
 assert {r['source'] for r in official}<=sources.keys()
 db.executescript("""
 DROP TABLE IF EXISTS subregion_links;
 DROP TABLE IF EXISTS official_region;
 DROP TABLE IF EXISTS us_components;
 DROP TABLE IF EXISTS district_estimate;
 DROP TABLE IF EXISTS district_coverage;
 DROP TABLE IF EXISTS district;
 DROP TABLE IF EXISTS district_source;
 DELETE FROM feature WHERE layer='districts';
 CREATE TABLE district_source(id TEXT PRIMARY KEY,org,url,sha256,retrieved);
 CREATE TABLE district(uid TEXT PRIMARY KEY,entity TEXT REFERENCES entity(id),source_code,zh,name_en,local,kind,map_km2 REAL,road_map_km REAL,rail_map_km REAL);
 CREATE INDEX district_by_area ON district(entity);
 CREATE TABLE district_coverage(entity TEXT REFERENCES entity(id),year INTEGER,source TEXT REFERENCES district_source(id),grid_total REAL,matched REAL,unassigned REAL,matched_pct REAL,matched_cells INTEGER,unassigned_cells INTEGER,subregions_with_data INTEGER,subregions INTEGER,PRIMARY KEY(entity,year)) WITHOUT ROWID;
 CREATE TABLE district_estimate(uid TEXT REFERENCES district(uid),year INTEGER,estimated_people REAL,positive_cells INTEGER,PRIMARY KEY(uid,year)) WITHOUT ROWID;
 CREATE TABLE us_components(uid TEXT REFERENCES district(uid),state_code TEXT,name,year INTEGER,residents INTEGER,births INTEGER,deaths INTEGER,international_net INTEGER,domestic_net INTEGER,net_total INTEGER,residual INTEGER,source_row INTEGER,PRIMARY KEY(uid,year)) WITHOUT ROWID;
 CREATE TABLE official_region(entity TEXT REFERENCES entity(id),code TEXT,name,year INTEGER,as_of,population INTEGER,source TEXT REFERENCES district_source(id),locator,scope,note,extra_json,PRIMARY KEY(entity,code,year)) WITHOUT ROWID;
 CREATE TABLE subregion_links(uid TEXT REFERENCES district(uid),year INTEGER,entity TEXT,code TEXT,PRIMARY KEY(uid,year),FOREIGN KEY(entity,code,year) REFERENCES official_region(entity,code,year)) WITHOUT ROWID;
 """)
 db.executemany('insert into district_source values (?,?,?,?,?)',[(k,s['org'],s['url'],s['sha256'],s['retrieved']) for k,s in sorted(sources.items())])
 db.executemany('insert into district values (?,?,?,?,?,?,?,?,?,?)',[tuple(a.values()) for a in items])
 db.executemany('insert into district_coverage values(?,?,?,?,?,?,?,?,?,?,?)',stats)
 db.executemany('insert into district_estimate values (?,?,?,?)',vals)
 db.executemany('insert into us_components values(?,?,?,?,?,?,?,?,?,?,?,?)',us)
 for r in official:
  db.execute('insert into official_region values(?,?,?,?,?,?,?,?,?,?,?)',[r[k] for k in ['entity','code','name','year','as_of','population','source','locator','scope','note']]+[dump(r['extra'])])
  db.executemany('insert into subregion_links values(?,?,?,?)',[(uid,r['year'],r['entity'],r['code']) for uid in r['members']])
 for t in ['district_source','district','district_coverage','district_estimate','official_region','subregion_links','us_components']:
  table(db,'select * from '+t+' order by 1,2,3,4',t)
 estimates=defaultdict(dict);coverage=defaultdict(dict);bygroup=defaultdict(list)
 for uid,y,pop,n in vals:estimates[uid][y]=pop
 for k,y,*r in stats:coverage[k][y]=r
 for r in official:bygroup[r['entity']].append(r)
 fs=[];displays={}
 for r,g in zip(items,areas):
  uid=r['uid'];wp=estimates.get(uid,{})
  props={**r,**{'wp_'+str(y):wp.get(y) for y in range(2020,2027)}}
  geom=mapping(g)
  db.execute("insert into feature values('districts',?,?,?)",(r['entity'],dump(geom),dump(props)))
  fs.append(dict(type='Feature',properties=props,geometry=geom))
  h=sh.set_precision(g.simplify(.006),.0001)
  if h.is_empty or not h.is_valid:h=g
  displays[uid]=mapping(sh.orient_polygons(h,exterior_cw=True))
 (OUT/'districts.geojson').write_text(dump(dict(type='FeatureCollection',features=fs)),encoding='utf8')
 writejs('DISTRICT_SHAPES',displays,'district-shapes')
 writejs('DISTRICTS',dict(items=items,wp=estimates,coverage=coverage,official=bygroup,sources=sources,us=us),'district-data')
 assert not db.execute('pragma foreign_key_check').fetchall()
 db.commit();db.close();tmp.replace(OUT/'atlas.sqlite')
 print(len(items),'districts,',len(official),'published stats,',len(estimates),'with model data',flush=True)
if __name__=='__main__':
 if '--trial' in sys.argv:trial()
 else:build()

