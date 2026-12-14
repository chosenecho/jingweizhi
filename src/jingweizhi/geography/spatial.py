"""OGC GeoPackage with R-tree, exchange GeoJSON and identifiable country overlays."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys,sqlite3,json,shutil,math,time,os
from pathlib import Path
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
import shapely as sh,numpy as np
from shapely.geometry import shape,mapping
from pyproj import Geod
import pyogrio as pg
from src.jingweizhi.world.global_build import writejs,dump,OUT,table

LAYERS={'world':'world_units','roads':'road_overview','railroads':'rail_overview','jp':'jp_rail_2025','jp_highways':'jp_expressway_2025','jp_municipal':'jp_area','jp_pref':'jp_prefecture','jp_geo-hydro':'jp_river','jp_lakes':'jp_lake','jp_seismic':'jp_earthquake'}
LAYERS.update({f'jp{year}':f'jp_rail_{year}' for year in range(2021,2025)})
LAYERS.update({f'stations{year}':f'jp_station_{year}' for year in range(2021,2026)})
AUX={'districts':'subnational','country_map':'country_indicators','road_by_area':'road_by_area','rail_by_area':'rail_by_area'}
GEOD=Geod(ellps='WGS84')
def write_geo(k,fs):
 (OUT/(k+'.geojson')).write_text(dump(dict(type='FeatureCollection',features=fs)),encoding='utf8')
def fix_polygons(db):
 # Keep d3 display content clockwise, emit exchange and SQLite polygon rings counterclockwise.
 for k in ['world','jp_pref','jp_municipal','jp_lakes']:
  path=OUT/(k+'.geojson')
  fs=json.loads(path.read_bytes())['features']
  ids=[t[0] for t in db.execute('select rowid from feature where layer=? order by rowid',(k,))]
  updates=[]
  assert len(fs)==len(ids)
  for f,rid in zip(fs,ids):
   g=shape(f['geometry'])
   assert g.is_valid and g.geom_type in ('Polygon','MultiPolygon') and not g.is_empty,(k,rid,sh.is_valid_reason(g))
   f['geometry']=mapping(sh.orient_polygons(g));data=dump(f['geometry'])
   updates.append((data,rid))
   if k=='jp_pref':db.execute("UPDATE jp_pref SET geometry=? WHERE code=?",(data,f['properties']['code']))
  db.executemany('update feature set geometry=? where rowid=?',updates)
  write_geo(k,fs)
def line_parts(geometry):
 if geometry.is_empty or geometry.length==0:return
 if geometry.geom_type=='LineString':yield geometry
 elif geometry.geom_type in ('MultiLineString','GeometryCollection'):
  for g in geometry.geoms:yield from line_parts(g)
def partition(entities,places,layer,output):
 # Clip only to map units. Margins, coastlines and fragmented islands make this approximate.
 dataset=json.loads((OUT/(layer+'.geojson')).read_bytes())['features']
 pieces=sh.from_geojson([dump(f['geometry']) for f in dataset])
 tree=sh.STRtree(pieces);records=[];summary={};unmatched=set(range(len(pieces)))
 for k,area in zip(entities,places):
  ids=np.sort(tree.query(area,predicate='intersects'))
  hits=pieces[ids]
  inside=sh.covers(area,hits);rest=~inside
  # GEOS polygon/line overlay is needed only at a boundary.
  if rest.any():hits[rest]=sh.intersection(hits[rest],area)
  lengths=[]
  for seq,part in zip(ids,hits):
   for line in line_parts(part):
    meters=abs(GEOD.geometry_length(line))
    if meters<=.01:continue
    unmatched.discard(int(seq))
    props={'entity':k,'kind':dataset[seq]['properties']['kind'],'source_row':int(seq)+1,'map_km':round(meters/1000,6)}
    records.append(dict(type='Feature',properties=props,geometry=mapping(line)));lengths.append(meters/1000)
  summary[k]=(len(lengths),round(math.fsum(lengths),3) if lengths else None)
 print(layer,'clipped parts',len(records),'source features unassigned',len(unmatched),flush=True)
 write_geo(output,records)
 return summary,len(unmatched)
def area_summary(db):
 groups={}
 for f in json.loads((OUT/'world.geojson').read_bytes())['features']:
  groups.setdefault(f['properties']['id'],[]).append(shape(f['geometry']))
 keys=sorted(groups)
 places=[sh.orient_polygons(sh.union_all(groups[i])) for i in keys]
 assert sh.is_valid(places).all()
 sh.prepare(places)
 roads,r1=partition(keys,places,'roads','road_by_area')
 rail,r2=partition(keys,places,'railroads','rail_by_area')
 labels={i:(a,b,c) for i,a,b,c in db.execute('select id,zh,en,local from entity')}
 metrics={'pop':'SP.POP.TOTL','gdp_pc':'NY.GDP.PCAP.KD','urban_pct':'SP.URB.TOTL.IN.ZS','net_pct':'IT.NET.USER.ZS'}
 observations={(i,k,y):v for i,k,y,v in db.execute('SELECT entity,metric,year,value FROM observation') if k in metrics.values()}
 db.executescript("""
 DROP TABLE IF EXISTS area_network;
 CREATE TABLE area_network(entity TEXT PRIMARY KEY REFERENCES entity(id),road_parts INTEGER,road_map_km REAL,rail_parts INTEGER,rail_map_km REAL);
 """)
 items=[];coverage={}
 for k,area in zip(keys,places):
  row=[k,*roads[k],*rail[k]];db.execute('insert into area_network values(?,?,?,?,?)',row)
  coverage[k]=row[1:]
  p=dict(entity=k,zh=labels[k][0],en=labels[k][1],local=labels[k][2],road_map_km=roads[k][1],rail_map_km=rail[k][1])
  for prefix,metric in metrics.items():
   for y in range(2021,2026):p[prefix+'_'+str(y)]=observations.get((k,metric,y))
  items.append(dict(type='Feature',properties=p,geometry=mapping(area)))
 write_geo('country_map',items)
 writejs('MAP_COVERAGE',{'variables':metrics,'unassigned':{'roads':r1,'rail':r2},'rows':coverage},'area-network')
 table(db,'SELECT a.entity,e.zh,e.en,a.road_parts,a.road_map_km,a.rail_parts,a.rail_map_km FROM area_network a JOIN entity e ON a.entity=e.id ORDER BY a.entity','area_network')
 return {'roads':r1,'railroads':r2}
def transfer(gpkg,k,layer):
 src=OUT/(k+'.geojson');meta,_,geom,data=pg.raw.read(src)
 original=sh.from_wkb(geom)
 assert (~sh.is_missing(original)).all() and sh.is_valid(original).all() and not sh.is_empty(original).any(),k
 ids=set(sh.get_type_id(original).tolist())
 kind='MultiPolygon' if ids<={3,6} else 'MultiLineString' if ids<={1,5} and 5 in ids else 'LineString' if ids=={1} else 'Point' if ids=={0} else None
 assert kind,(k,ids)
 if kind=='MultiPolygon':assert sh.is_ccw(sh.get_exterior_ring(sh.get_parts(original))).all()
 if k=='jp':
  assert len(original)>21000
 fields=list(meta['fields'])
 pg.raw.write(gpkg,geom,data,fields,layer=layer,driver='GPKG',crs='EPSG:4326',geometry_type=kind,promote_to_multi=kind.startswith('Multi'),layer_options={'SPATIAL_INDEX':'YES'})
 key,_,wkb,copy=pg.raw.read(gpkg,layer=layer)
 result=sh.from_wkb(wkb)
 assert len(wkb)==len(geom) and (~sh.is_missing(result)).all() and not sh.is_empty(result).any() and sh.is_valid(result).all(),layer
 assert np.allclose(sh.total_bounds(result),sh.total_bounds(original),rtol=0,atol=1e-9)
 assert list(key['fields'])==fields
 # WKB may differ in endian tag and single / multi representation.
 assert np.array_equal(sh.get_coordinates(original),sh.get_coordinates(result)),layer
 for name,a,b in zip(fields,data,copy):
  if a.dtype.kind in 'f':assert np.array_equal(a,b,equal_nan=True),(layer,name)
  else:assert np.array_equal(a,b),(layer,name)
 print(layer,len(geom),kind,flush=True)
 return [k,layer,len(geom),kind,src.stat().st_size,' '.join(fields)]
def build(tables_only=False):
 target=OUT/'atlas.sqlite';tmp=OUT/'spatial.tmp';shutil.copyfile(target,tmp)
 db=sqlite3.connect(tmp);db.execute('pragma foreign_keys=on')
 db.execute('CREATE INDEX IF NOT EXISTS idx_feature ON feature(layer,entity)')
 fix_polygons(db)
 report=area_summary(db)
 gpkg=OUT/'staging.gpkg'
 if gpkg.exists():gpkg.unlink()
 os.environ['OGR_CURRENT_DATE']='2026-12-14T00:00:00.000Z'
 entries=[transfer(gpkg,k,layer) for k,layer in {**LAYERS,**AUX}.items()]
 db.executescript('drop table if exists spatial_catalog;create table spatial_catalog(geojson_stem text primary key,gpkg_layer text unique,features integer,geometry_type,bytes integer,fields);')
 db.executemany('insert into spatial_catalog values(?,?,?,?,?,?)',entries)
 table(db,'select * from spatial_catalog order by gpkg_layer','spatial_catalog')
 db.commit()
 assert db.execute('pragma foreign_key_check').fetchall()==[]
 assert db.execute('pragma integrity_check').fetchone()==('ok',)
 db.close()
 geo=sqlite3.connect(gpkg)
 assert geo.execute("PRAGMA integrity_check").fetchone()[0]=='ok'
 for _,layer,n,*other in entries:
  assert geo.execute(f'select count(*) from rtree_{layer}_geom').fetchone()[0]==n
 assert len(entries)==geo.execute("select count(*) from gpkg_contents where srs_id=4326").fetchone()[0]
 geo.close();tmp.replace(target);gpkg.replace(OUT/'resilience.gpkg')
 writejs("LAYERS_INDEX",dict(columns=['key','layer','count','type','size','fields'],layers=entries,unassigned=report),'layer-index')
 print('GIS layers',len(entries),'features',sum(x[2] for x in entries))
if __name__=='__main__':build()

