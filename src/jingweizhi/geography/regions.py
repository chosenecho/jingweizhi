"""Japan 2025 Census x N03. Non-overlapping level: wards instead of designated city totals."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
from src.jingweizhi.sources.acquire import ROOT,digest
from pathlib import Path
import json,zipfile,openpyxl,os,collections,csv,hashlib
from shapely.geometry import shape,mapping
import shapely as sh
from pyproj import Transformer
from functools import lru_cache

OUT=(WORKSPACE_ROOT / 'atlas')
CACHE=(WORKSPACE_ROOT / 'work/japan')
tr=Transformer.from_crs(6668,4326,always_xy=True)
def dump(x):
 return json.dumps(x,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def jsonfile(f,obj):
 f.write_text(dump(obj),encoding='utf8')
def writecsv(f,rows,header=None):
 with f.open('w',encoding='utf-8-sig',newline='') as out:
  wr=csv.DictWriter(out,fieldnames=header or list(rows[0]))
  wr.writeheader()
  for r in rows:wr.writerow({k:"'"+v if isinstance(v,str) and v.startswith(('=','+','-','@','\r','\t')) else v for k,v in r.items()})
def numeric(v):
 return v if type(v) in (int,float) else None
def data(k,r):
 w=openpyxl.load_workbook(ROOT/k,read_only=True,data_only=True)
 yield from enumerate(w.active.iter_rows(min_row=r,values_only=True),r)
 w.close()
def census():
 # '1' contains designated city totals and Tokyo's 23-ward total. '9' is historic crosswalk.
 pop={};aggregate={};historic=[];pref={}
 for n,r in data('pop25.xlsx',16):
  code=r[5]
  if r[0]=='9':
   historic.append(dict(code2000=r[2],code2025=code,alias=r[6].split('_',1)[-1],row=n))
   continue
  if r[0]=='1':
   aggregate[code]=[r[6].split('_',1)[-1],r[7],r[10]]
   continue
  if r[0]=='a':
   pref[code[:2]]=r[7];continue
  assert r[0] in ('0','2','3') and code not in pop
  pop[code]=dict(code=code,pref='JP-'+code[:2],pref_name=r[4].split('_',1)[1],name=r[6].split('_',1)[1],pop2025=numeric(r[7]),pop2020=numeric(r[10]),change=numeric(r[11]),change_pct=numeric(r[12]),density=numeric(r[15]),households=numeric(r[16]),area_km2=numeric(r[14]),did_population=None,did_share=None,did_row=None,pop_row=n)
 for n,r in data('did25.xlsx',16):
  code=r[2][:5]
  if code in pop and r[3].startswith('DID00_'):
   a=pop[code]
   a['did_row']=n;a['did_population']=numeric(r[4])
   if a['pop2025'] and a['did_population'] is not None:a['did_share']=round(a['did_population']/a['pop2025']*100,5)
 for n,r in data('age25.xlsx',13):
  if r[0] != '0_国籍総数' or r[1]!='0_総数':break
  if r[2]=='9' or r[7] not in pop:continue
  a=pop[r[7]]
  assert a['pop2025']==numeric(r[9])
  a.update(age_row=n,under15=numeric(r[32]),working=numeric(r[33]),elderly=numeric(r[34]),elderly_pct=numeric(r[40]),median_age=numeric(r[47]))
 assert len(pop)==1892
 for k in pref:
  if k!='00':assert sum(r['pop2025'] or 0 for c,r in pop.items() if c[:2]==k)==pref[k],k
 assert sum(r['pop2020'] or 0 for r in pop.values())==126146099
 assert sum(r['pop2025'] or 0 for r in pop.values())==122972528
 assert sum(r['did_population'] or 0 for r in pop.values())==87714264
 assert all('age_row' in r for r in pop.values())
 areas={}
 for n in range(1,48):
  code=f"JP-{n:02}";cells=[r for r in pop.values() if r["pref"]==code]
  a=areas[code]={k:sum(r[k] or 0 for r in cells) for k in ["pop2020","pop2025","did_population","households"]}
  a["change_pct"]=(a["pop2025"]/a["pop2020"]-1)*100
  a["units"]=len(cells)
 (OUT/'census-pref.js').write_text('const CENSUSPREF='+dump(areas)+';',encoding='utf8')
 writecsv(OUT/'jp_municipal.csv',list(pop.values()))
 writecsv(OUT/'jp_historical_codes.csv',historic)
 print('census',len(pop),len(historic),len(aggregate),flush=True)
 return pop
def packgeom(g):
 if not g.is_valid:g=sh.make_valid(g)
 if g.geom_type=='GeometryCollection':
  g=sh.union_all([x for x in g.geoms if x.geom_type in ('Polygon','MultiPolygon')])
 return g
def features(k):
 z=zipfile.ZipFile(ROOT/k)
 with z.open(next(v for v in z.namelist() if v.endswith('.geojson'))) as src:
  for line in src:
   if line.startswith(b'{ "type": "Feature",'):
    yield json.loads(line.rstrip(b', \r\n'))
def municipality(i,allowed):
 CACHE.mkdir(exist_ok=True,parents=True)
 code=f'{i:02}';archive=f'n03-{code}.zip'
 name=CACHE/(code+'-'+digest(ROOT/archive)[:12]+'-1.json')
 if name.exists():return json.loads(name.read_bytes())
 groups=collections.defaultdict(list);skipped=collections.Counter()
 for f in features(archive):
  c=f['properties']['N03_007']
  if c not in allowed:
   skipped[str(c)]+=1;continue
  raw=shape(f['geometry'])
  g=sh.transform(raw,tr.transform,interleaved=False)
  groups[c].append(packgeom(g))
 assert len(groups)>0
 result={}
 for c,parts in groups.items():
  union=packgeom(sh.union_all(parts)) if len(parts)>1 else parts[0]
  # cartographic simplification; area statistics always come from census
  valid=sh.set_precision(union.simplify(.00085),.00001)
  if valid.is_empty:raise ValueError(c)
  result[c]=mapping(sh.orient_polygons(valid,exterior_cw=True))
 jsonfile(name,[result,skipped])
 return result,skipped
def boundaries(rows):
 fs=[];skips={}
 for i in range(1,48):
  shapes,skipped=municipality(i,rows)
  skips.update(skipped)
  for c,g in shapes.items():
   polygon=shape(g)
   if not polygon.is_valid:
    polygon=sh.make_valid(polygon,method='structure',keep_collapsed=False)
    assert polygon.geom_type in ('Polygon','MultiPolygon') and polygon.is_valid and not polygon.is_empty,c
    g=mapping(sh.orient_polygons(polygon,exterior_cw=True))
   fs.append(dict(type='Feature',properties=rows[c],geometry=g))
  if i%10==0:print('prefectures',i,len(fs),flush=True)
 missing=set(rows)-{f['properties']['code'] for f in fs}
 print('missing',missing,'other records',len(skips),flush=True)
 jsonfile(OUT/'jp_municipal.geojson',dict(type='FeatureCollection',features=fs))
 jsonfile(OUT/'jp_boundary_qa.json',{'without_geometry':sorted(missing),'extra_map_codes':skips})
 assert not missing
 (OUT/'municipal.js').write_text('const MUNICIPAL='+dump(dict(type='FeatureCollection',features=fs))+';',encoding='utf8')
def highway():
 z=zipfile.ZipFile(ROOT/'n06.zip');fs=[]
 for f in json.loads(z.read(next(k for k in z.namelist() if 'UTF-8' in k and k.endswith('HighwaySection.geojson'))))['features']:
  a=f['properties']
  if not a['N06_002']<=2025<=a['N06_003']:continue
  g=sh.transform(shape(f['geometry']),tr.transform,interleaved=False)
  g=sh.set_precision(g.simplify(.00065),.00001)
  if not g.is_empty:fs.append(dict(type='Feature',properties=dict(name=a['N06_007'],category=a['N06_008']),geometry=mapping(g)))
 print('highway',len(fs))
 d=dict(type='FeatureCollection',features=fs)
 jsonfile(OUT/'jp_highways.geojson',d)
 (OUT/'highways.js').write_text('const EXPRESSWAYS='+dump(d)+';',encoding='utf8')
if __name__=='__main__':
 highway()
 boundaries(census())

