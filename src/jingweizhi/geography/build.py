from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys,sqlite3,json,zipfile,shutil,hashlib
from pathlib import Path
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
import shapely as sh
from shapely.geometry import shape,mapping
from pyproj import Transformer
from src.jingweizhi.sources.fetch import p,urls
from src.jingweizhi.geography.geonames_local import names

def build(output=None):
 out=Path(output) if output is not None else WORKSPACE_ROOT/'atlas'
 out.mkdir(exist_ok=True)
 def dump(a):return json.dumps(a,ensure_ascii=False,separators=(',',':'))
 def read(k):return json.loads((p/k).read_bytes())
 meta={k:read(k+'.meta') for k in urls}
 for k in meta:assert hashlib.sha256((p/k).read_bytes()).hexdigest()==meta[k]['sha256']
 for a,b in [('three','three.js'),('three_license','THREE-LICENSE.txt'),('d3','d3.js'),('license','D3-LICENSE.txt')]:shutil.copy(p/a,out/b)
 tmp=out/'tmp.db'
 tmp.unlink(missing_ok=True)
 db=sqlite3.connect(tmp)
 db.executescript("""
 create table entity(id text primary key,zh,en,local,admin);
 create table source(id text primary key,url,fetched,sha256);
 create table metric(id text primary key,label,unit,source_name,release);
 create table observation(entity TEXT REFERENCES entity(id),metric TEXT REFERENCES metric(id),year integer,value real,primary key(entity,metric,year)) WITHOUT ROWID;
 create table station(year integer,code,group_id,name,operator,line,lon real,lat real);
 create table feature(layer TEXT,entity TEXT REFERENCES entity(id),geometry TEXT,properties TEXT);
 """)
 db.executemany('insert into source values(?,?,?,?)',[(k,v['url'],v['time'],v['sha256']) for k,v in meta.items()])
 ban={'CHN','HKG','MAC','TWN'}
 ent = {}
 world = []
 mask = []
 wb={a['id']:a for a in read('countries')[1] if a['region']['id']!='NA' and a['id'] not in ban}
 for f in read('50m_admin_0_map_units')['features']:
  a=f['properties'];g=shape(f['geometry']);i=a['ISO_A3']
  if i=='-99' or i in ('GBR','FRA'):i=a['ADM0_A3']
  i={'KOS':'XKX','PSX':'PSE','FXX':'FRA'}.get(i,i)
  if i in ban or a['SOV_A3']=='CH1':mask.append(g);continue
  zh,en=a['NAME_ZH'],a['NAME_EN']
  if i in ('GBR','SRB','PRT','PNG','PSE','GEO','BIH','BEL','ATG','FRA','TZA','NOR'):
   zh=dict(GBR='英国',SRB='塞尔维亚',PRT='葡萄牙',PNG='巴布亚新几内亚',PSE='巴勒斯坦',GEO='格鲁吉亚',BIH='波黑',BEL='比利时',ATG='安提瓜和巴布达',FRA='法国',TZA='坦桑尼亚',NOR='挪威')[i]
   en=wb[i]['name']
  ent[i]=[zh or en or a['NAME'],en or a['NAME'],a.get('NAME_'+dict(JPN='JA',KOR='KO',ISR='HE',DEU='DE',FRA='FR',RUS='RU',ESP='ES',ITA='IT',BRA='PT').get(i,'EN')),a['ADMIN']]
  world.append(dict(type='Feature',properties=dict(id=i,unit=a['GEOUNIT'],sov=a['SOVEREIGNT'],kind=a['TYPE']),geometry=mapping(sh.orient_polygons(g,exterior_cw=True))))
 print('no geometry',set(wb)-set(ent))
 for i,a in wb.items():ent.setdefault(i,[a['name'],a['name'],'',a['name']])
 for i,name in dict(CHI='海峡群岛',GIB='直布罗陀',KOR='韩国',PRK='朝鲜').items():ent[i][0]=name
 names(ent,wb)
 db.executemany('insert into entity values(?,?,?,?,?)',[(i,*v) for i,v in ent.items()])
 def layer(key,features):
  db.executemany('insert into feature values(?,?,?,?)',((key,f['properties'].get('id'),dump(f['geometry']),dump(f['properties'])) for f in features))
  data=dump(dict(type='FeatureCollection',features=features))
  (out/(key+'.geojson')).write_text(data,encoding='utf8')
  print(key,len(features),len(data),flush=True)
  return data
 def script(layername,features):
  data=layer(layername,features)
  (out/(layername+'.js')).write_text('const '+layername+'='+data+';',encoding='utf8')
 script('world',world)
 mask=sh.union_all([sh.make_valid(x) for x in mask]).buffer(.035)
 sh.prepare(mask)
 for key in ['roads','railroads']:
  fs=[]
  for f in read('10m_'+key)['features']:
   a=f['properties']
   if a.get('sov_a3') in ban|{'CH1'}:continue
   g=shape(f['geometry'])
   if sh.intersects(mask,g):g=g.difference(mask)
   if g.is_empty:continue
   converted=sh.set_precision(g.simplify(.009),.0001)
   # Preserve tiny source segments whose endpoints coincide on the overview grid.
   if converted.is_empty:converted=sh.set_precision(g,.0000001)
   if converted.is_empty:converted=g
   if not converted.is_valid or converted.length==0:
    print("omitted source line without extent",key,a.get('scalerank'));continue
   fs.append(dict(type='Feature',geometry=mapping(converted),properties={'kind':a.get('type') or a['featurecla']}))
  script(key,fs)
 tr=Transformer.from_crs(6668,4326,always_xy=True)
 stations={}
 for y in range(2021,2026):
  z=zipfile.ZipFile(p/f'N02-{y%100}')
  def records(s):return json.loads(z.read(next(n for n in z.namelist() if 'UTF-8' in n and n.endswith('_'+s+'.geojson'))))['features']
  fs=[];stations[y]=[]
  for f in records('Station'):
   a=f['properties'];pt=shape(f['geometry']).interpolate(.5,normalized=True)
   x,t=tr.transform(pt.x,pt.y)
   v=[a.get('N02_'+k) for k in ['005c','005g','005','004','003']]+[round(x,6),round(t,6)]
   stations[y].append(v)
   db.execute('insert into station values(?,?,?,?,?,?,?,?)',[y,*v])
   fs.append(dict(type='Feature',properties=dict(zip(['code','group','name','operator','line'],v)),geometry=dict(type='Point',coordinates=v[-2:])))
  layer('stations'+str(y),fs)
  if y>=2021:
   fs=records('RailroadSection')
   for f in fs:
    g=sh.transform(shape(f['geometry']),tr.transform,interleaved=False)
    f['geometry']=mapping(sh.set_precision(g.simplify(.0003),.00001))
   layer('jp' if y==2025 else 'jp'+str(y),fs)
 print('entities',len(ent))
 db.commit()
 db.close()
 tmp.replace(out / 'atlas.sqlite')

if __name__ == '__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--output',type=Path,default=WORKSPACE_ROOT/'atlas')
 build(parser.parse_args().output)
