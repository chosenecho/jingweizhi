"""Produce a usable offline transport layer and import all Japanese tables into SQLite."""
from src.jingweizhi.geography.regions import *
from collections import Counter,defaultdict
import sqlite3,shutil,re
def original_areas(accepted):
 stationfiles=sorted(OUT.glob('stations20??.geojson'))
 key=hashlib.sha256(('v1'+''.join(digest(f) for f in stationfiles+sorted(ROOT.glob('n03-??.zip')))).encode()).hexdigest()[:20]
 cached=CACHE/(key+'-joins.json')
 if cached.exists():return json.loads(cached.read_bytes())
 points=sorted({tuple(f['geometry']['coordinates']) for file in stationfiles for f in json.loads(file.read_bytes())['features']})
 back=Transformer.from_crs(4326,6668,always_xy=True)
 tree=sh.STRtree([sh.Point(*back.transform(*pt)) for pt in points])
 result=defaultdict(set)
 for i in range(1,48):
  for f in features(f'n03-{i:02}.zip'):
   c=f['properties']['N03_007']
   if c not in accepted:continue
   g=shape(f['geometry'])
   for idx in tree.query(g,predicate='intersects'):
    result[dump(points[idx])].add(c)
 data={k:sorted(v) for k,v in result.items()}
 jsonfile(cached,data)
 return data
def station_series():
 yearly=[];deltas=[];previous=Counter();lines=[];coverage=[]
 fc=json.loads((OUT/'jp_municipal.geojson').read_bytes())
 regions=[f['properties']['code'] for f in fc['features']]
 regions_by_point=original_areas(set(regions))
 for year in range(2021,2026):
  lookup=Counter()
  src='jp' if year==2025 else 'jp'+str(year)
  rail=json.loads((OUT/(src+'.geojson')).read_bytes())['features']
  byline=defaultdict(list)
  for f in rail:
   p=f['properties'];g=f['geometry'];parts=g['coordinates']
   if g['type']=='LineString':parts=[parts]
   assert g['type'] in ['LineString','MultiLineString']
   byline[(p['N02_004'],p['N02_003'])].extend(parts)
  stations=[];counts=Counter()
  for f in json.loads((OUT/f'stations{year}.geojson').read_bytes())['features']:
   s=f['properties'];a=s['operator'],s['line'],s['name']
   lookup[a]+=1
   lon,lat=f['geometry']['coordinates']
   codes=regions_by_point.get(dump([lon,lat]),[])
   city=codes[0] if len(codes)==1 else None
   counts[city]+=1
   stations.append([s['name'],s['operator'],s['line'],lon,lat,s['code'],s['group'],city])
   coverage.append(dict(year=year,station_code=s['code'],group_id=s['group'],name=s['name'],operator=s['operator'],line=s['line'],lon=lon,lat=lat,municipality=city,join_status='唯一匹配' if city else '多区重合' if codes else '未落入已匹配的原始行政区'))
  for a in sorted(byline):
   lines.append(dict(year=year,operator=a[0],line=a[1],station_records=sum(v for k,v in lookup.items() if k[:2]==a),parts=len(byline[a])))
  yearly.append(dict(year=year,station_records=len(stations),station_codes=len({s[5] for s in stations if s[5]}) or None,groups=len({s[6] for s in stations if s[6]}) or None,operators=len({s[1] for s in stations}),lines=len(byline),sections=len(rail),unassigned=counts[None]))
  if previous:
   for key in sorted(previous.keys()|lookup.keys()):
    if previous[key]==lookup[key]:continue
    deltas.append(dict(year=year,operator=key[0],line=key[1],name=key[2],previous=previous[key],current=lookup[key],delta=lookup[key]-previous[key]))
  previous=lookup
  # Preserve all branches; only omit non-display columns from the on-screen layer.
  a={'stations':stations,'lines':[[k[0],k[1],v] for k,v in byline.items()]}
  (OUT/f'rail{year}.js').write_text(f'globalThis["TRAIN{year}"]='+dump(a)+';',encoding='utf8')
  print('N02',year,len(byline),len(stations),'unassigned',counts[None],flush=True)
 writecsv(OUT/'jp_station_locality.csv',coverage)
 writecsv(OUT/'jp_rail_operators.csv',lines)
 writecsv(OUT/'jp_rail_summary.csv',yearly)
 writecsv(OUT/'jp_station_changes.csv',deltas)
 (OUT/'rail-history.js').write_text('const RAILHISTORY='+dump(dict(years=yearly,changes=deltas))+';',encoding='utf8')
def import_table(db,name,fields,pk,refs=''):
 file=OUT/(name+'.csv')
 with file.open(encoding='utf-8-sig',newline='') as f:
  reader=csv.reader(f);header=next(reader)
  assert all(re.fullmatch('[a-zA-Z_0-9]+',x) for x in header)
  lookup=set(fields.split())
  assert lookup<=set(header),lookup-set(header)
  db.execute('drop table if exists '+name)
  cols=','.join('"'+k+'" '+('TEXT' if k in lookup else 'NUMERIC') for k in header)
  keys=',primary key('+pk+')' if pk else ''
  if 'source' in header:refs+=',foreign key (source) references jp_source(id)'
  db.execute('create table '+name+'('+cols+keys+refs+')')
  rows=([v or None for v in row] for row in reader)
  db.executemany('insert into '+name+' values('+','.join('?'*len(header))+')',rows)
def database():
 dbfile=OUT/'atlas.sqlite';temp=OUT/'merge.tmp';shutil.copyfile(dbfile,temp)
 db=sqlite3.connect(temp)
 db.execute('pragma temp_store=MEMORY')
 for (k,text,pk) in [
  ('truck_goods','commodity ja tonnes_source tkm_source cell','year,commodity'),
  ('motor_pref','code tonnes_source tkm_source bus_source truck_rows bus_rows','code,year'),
  ('motor_total','','year'),
  ('food_balance','commodity local status source gap_note','year,commodity'),
  ('manufacturing','code name local kind source locator','code,source,account_year'),
  ('airports','name category source locator','name,year'),
  ('ports','pref name source locator','pref,name,year'),
  ('municipal','code pref pref_name name','code'),
  ('historical_codes','code2000 code2025 alias','row'),
  ('regional_dictionary','code name ja en year unit group source column level','level,code'),
  ('regional_values','level id indicator year flag source cell','level,id,indicator'),
  ('roads_by_pref','code source rows','code,year'),
  ('seismic','','year'),('land_use','category','id'),('physical','category ja en source','category,row'),
  ('climate','code station source flag','code,year'),
  ('noto_rehousing','month source','month'),('evacuation','month source note','month'),
  ('trade_goods','partner direction category source cell','partner,direction,category,year'),
  ('trade_partners','partner label source column','partner,year'),
  ('trade_monthly','status source','year,month'),('rail_summary','','year'),
  ('rail_operators','operator line','operator,line,year'),
  ('station_changes','operator line name','year,operator,line,name'),
  ('station_locality','station_code group_id name operator line municipality join_status','')]:
  ref={'regional_values':',foreign key(level,indicator) references jp_regional_dictionary(level,code)','municipal':',foreign key(pref) references jp_pref(code)','climate':',foreign key(code) references jp_pref(code)','station_locality':',foreign key(municipality) references jp_municipal(code)'}.get(k,'')
  import_table(db,'jp_'+k,text,pk,ref)
 db.executescript("""
 DROP TABLE IF EXISTS jp_case;
 CREATE TABLE jp_case(date TEXT,title TEXT PRIMARY KEY,text TEXT,sources_json TEXT);
 CREATE INDEX idx_jp_series ON jp_value(domain,preferred,name,year);
 CREATE INDEX idx_jp_locality ON jp_station_locality(municipality,year);
 CREATE INDEX idx_jp_regional ON jp_regional_values(level,indicator,id);
 CREATE INDEX IF NOT EXISTS idx_station_name ON station(name,year);
 CREATE INDEX IF NOT EXISTS idx_obs_time ON observation(metric,year);
 CREATE INDEX IF NOT EXISTS idx_feature_layer ON feature(layer);
 """.replace('CREATE INDEX idx_jp_series','CREATE INDEX IF NOT EXISTS idx_jp_series'))
 for case in json.loads((OUT/'jp_cases.json').read_bytes()):db.execute('insert into jp_case values(?,?,?,?)',(case['date'],case['title'],case['text'],dump(case['sources'])))
 for k in ['jp_municipal','jp_highways','jp_geo-hydro','jp_lakes','jp_seismic','jp_pref']:
  db.execute('delete from feature where layer=?',(k,))
  fc=json.loads((OUT/(k+'.geojson')).read_bytes())
  db.executemany('insert into feature values(?,?,?,?)',((k,'JPN',dump(f['geometry']),dump(f['properties'])) for f in fc['features']))
 db.execute("update feature set entity='JPN' where layer like 'jp%' or layer like 'stations%'")
 bad=db.execute('pragma foreign_key_check').fetchall();assert not bad,bad[:5]
 assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
 print('SQLite',db.execute("select count(*) from jp_regional_values where value is not null").fetchone(),db.execute('select count(*) from feature').fetchone())
 db.commit();db.close();temp.replace(dbfile)
if __name__=='__main__':
 if '--tables-only' not in sys.argv:station_series()
 database()

