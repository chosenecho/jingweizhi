"""Independent publication checks. Pass --raw when original agency workbooks are available."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.geography.regions import *
import math,re,sqlite3,io
from openpyxl.utils.cell import coordinate_to_tuple
def table(k):
 with (OUT/(k+'.csv')).open(encoding='utf-8-sig',newline='') as f:yield from csv.DictReader(f)
def js(k):
 return json.loads((OUT/(k+'.js')).read_text(encoding='utf-8-sig').split('=',1)[1].rstrip(';\n\r '))
def same(a,b):
 if a in (None,'') and b in (None,''):return True
 if isinstance(a,(int,float)) or isinstance(b,(int,float)):
  try:return math.isclose(float(a),float(b),rel_tol=1e-12,abs_tol=1e-8)
  except (TypeError,ValueError):return False
 return a==b
def audit_japan(raw=False):
 conn=sqlite3.connect((OUT/'atlas.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
 conn.row_factory=sqlite3.Row
 def q(s):return conn.execute(s).fetchone()[0]
 def allrows(s):return [tuple(r) for r in conn.execute(s)]
 counts={}
 assert q("pragma integrity_check")=='ok'
 assert not allrows('pragma foreign_key_check')
 assert not allrows("select name,year from jp_value group by name,year having sum(preferred)!=1 or count(distinct unit)>1 or count(distinct period)>1")
 assert not allrows("select name from jp_value group by name having count(distinct domain)>1 or count(distinct unit)>1 or count(distinct period)>1")
 assert q("select count(distinct domain) from jp_current")==15
 assert q('select sum(population2025) from jp_pref')==q("select value from jp_current where name='普查人口'")==122972528
 assert q('select sum(affected2024) from jp_pref')==q("select value from jp_current where name='受灾人数' and year=2024")
 assert q("select count(distinct name) from jp_current")>=457
 assert q("select count(*) from jp_current where year<2021 or year>2026")==0
 for name in ['铁路客运量','铁路货运量','铁路货运周转量','铁路旅客周转量','ODA赠款等值','定期票旅客量','新干线客运量','公路货运量','粮食自给率·供给热量','沿海货运周转量']:
  assert list(range(2021,2026))==[a[0] for a in conn.execute('select year from jp_current where name=? order by year',(name,))],name
 for f in ['jp_pref','jp_municipal']:
  file=json.loads((OUT/(f+'.geojson')).read_bytes())
  cs={r['code']:r for r in table(f)}
  db={r['code']:dict(r) for r in conn.execute('select * from '+f)}
  assert len(cs)==len(db)==len(file['features'])==(47 if f=='jp_pref' else 1892)
  for ft in file['features']:
   p=ft['properties'];code=p['code']
   for k,v in p.items():
    assert same(v,cs[code][k]) and same(v,db[code][k]),(k,code,v,cs[code][k],db[code][k])
   g=shape(ft['geometry']);assert not g.is_empty and g.is_valid,(code,sh.is_valid_reason(g))
 assert q("select sum(pop2020) from jp_municipal")==126146099
 assert q("select sum(did_population) from jp_municipal")==87714264
 assert q("select count(*) from jp_municipal where change>0")==234
 assert q("select count(*) from jp_municipal where pop2025-pop2020!=change")==0
 assert not allrows('select pref from jp_municipal join jp_pref on pref=jp_pref.code group by pref having sum(pop2025)!=max(population2025)')
 for k in ['jp_truck_goods','jp_motor_pref','jp_motor_total','jp_food_balance','jp_manufacturing','jp_ports','jp_airports','jp_regional_dictionary','jp_regional_values','jp_climate','jp_station_locality','jp_rail_summary','jp_roads_by_pref','jp_noto_rehousing','jp_trade_goods','jp_trade_monthly','jp_trade_partners']:
  n=0
  for a,b in zip(table(k),conn.execute('select * from '+k+' order by rowid'),strict=True):
   assert all(same(v,b[c]) for c,v in a.items()),(k,a,dict(b))
   n+=1
  counts[k]=n
 assert q('select count(value) from jp_regional_values')==181087
 assert q("select count(*) from jp_regional_values where flag is null and value is null")==0
 assert not allrows("select m.code from jp_regional_dictionary m join jp_regional_values v on m.level=v.level and m.code=v.indicator group by m.level,m.code having count(v.value)!=max(m.available)")
 assert not allrows('select p.name from jp_ports p where tonnes!=coalesce(export_t,0)+coalesce(import_t,0)+coalesce(domestic_in,0)+coalesce(domestic_out,0)')
 assert q("select count(*) from jp_airports where passengers!=domestic+international")==0
 assert q('select sum(tonnes) from jp_ports where year=2024')==2453609969
 assert q('select count(*) from jp_station_locality')==q('select count(*) from station')==51151
 assert q('select count(*) from jp_station_locality where municipality is null')==5
 assert q("select count(*) from jp_truck_goods")==205
 assert q("select count(*) from jp_motor_pref")==235
 assert q("select count(*) from jp_motor_total")==5
 for x in ['truck_kt','truck_ktkm','bus_thousand','bus_kpkm','charter_thousand','charter_kpkm']:
  assert q(f"select max(abs(u-t.{x})) from (select year,sum({x}) u from jp_motor_pref group by year) s join jp_motor_total t using(year)")<=9
 assert q("select count(*) from jp_food_balance")==70
 assert q("select count(*) from jp_manufacturing")==150
 assert q("select count(*) from jp_manufacturing where establishment_year<>account_year+1")==0
 assert q("select count(*) from jp_food_balance where balance_gap_kt<>output_kt+imports_kt-exports_kt-stock_delta_kt-domestic_kt")==0
 assert q("select count(*) from jp_food_balance where commodity not in ('谷物','大米') and abs(balance_gap_kt)>2")==0
 assert q("select count(*) from jp_trade_partners where partner in ('105','106','108','129')")==0
 assert q("select count(*) from jp_trade_monthly where year=2026")==10
 for direction,col in [('出口','exports_kJPY'),('进口','imports_kJPY')]:
  a=allrows(f"select year,sum({col}) from jp_trade_monthly where year<2026 group by year order by year")
  b=allrows(f"select year,sum(value_kJPY) from jp_trade_goods where partner='世界' and direction='{direction}' group by year order by year")
  assert a==b==allrows(f"select year,value from jp_current where name='海关{direction}' order by year")
 assert not allrows('select * from jp_noto_rehousing where people!=built_people+leased_people+public_people')
 assert q("select month from jp_noto_rehousing order by people desc limit 1")=='2024-11'
 assert q("select month from jp_noto_rehousing order by homes desc limit 1")=='2025-01'
 assert q("select count(*) from jp_rail_summary where year=2021 and groups is null")==1
 assert q("select count(*) from jp_climate where flag is not null")==4
 assert q('select sum(events) from jp_seismic')==396
 pref=js('census-pref')
 for k,d in pref.items():
  assert d['pop2025']==conn.execute("select population2025 from jp_pref where code=?",(k,)).fetchone()[0]
 national=js('japan-data')
 assert len(national['rows'])==q('select count(*) from jp_value')
 assert len(national['sources'])==q('select count(*) from jp_source')
 assert not allrows("select * from jp_source where sha256 is null and id not in ('mofa','oda-history','oda-ratio','epa','treaty')")
 if raw:raw_checks(conn,counts)
 counts.update(national=q('select count(distinct name) from jp_current'),preferred=q('select count(*) from jp_current'),versions=q('select count(*) from jp_value'),sources=q('select count(*) from jp_source'),complete_five_years=q('select count(*) from (select name from jp_current where year between 2021 and 2025 group by name having count(*)=5)'))
 conn.close()
 return counts
def raw_checks(conn,counts):
 import xlrd
 for k,h in conn.execute("select id,sha256 from jp_source where sha256 is not null"):
  p=(WORKSPACE_ROOT / 'evidence/jp')/k
  if not p.exists():p=ROOT/k
  assert digest(p)==h,k
 n=0
 for source, in conn.execute('select distinct source from jp_regional_values'):
  w=xlrd.open_workbook(file_contents=(ROOT/source).read_bytes()).sheet_by_index(0)
  for r in conn.execute('select * from jp_regional_values where source=?',(source,)):
   if not r['cell']:assert r['value']==None;continue
   i,j=coordinate_to_tuple(r['cell'])
   assert same(w.cell_value(i-1,j-1) if r['value']!=None else numeric(w.cell_value(i-1,j-1)),r['value']),(source,r['cell'])
   assert str(w.cell_value(7 if r['level']=='city' else 8,j-1)).strip()==r['indicator']
   n+=1
 counts['regional_cells_checked']=n
 n=0
 for k, in conn.execute('select distinct source from jp_value'):
  cells=[(loc,v) for loc,v in conn.execute('select locator,value from jp_value where source=?',(k,)) if re.fullmatch(r'[A-Z]{1,3}[0-9]+',loc) or k.startswith(('mfg','food2')) and re.fullmatch(r'[^!]+![A-Z]{1,3}[0-9]+',loc)]
  if not cells:continue
  p=ROOT/k
  if not p.exists():p=(WORKSPACE_ROOT / 'evidence/jp')/k
  if k.endswith('.csv'):
   data=list(csv.reader(p.read_text('cp932').splitlines()))
   def value(c):
    r,col=coordinate_to_tuple(c);return float(data[r-1][col-1].replace(',',''))
  elif p.read_bytes().startswith(b'PK'):
   work=openpyxl.load_workbook(io.BytesIO(p.read_bytes()),data_only=True)
   def value(c):
    if '!' not in c:return work.active[c].value
    name,addr=c.split('!',1)
    return next(s for s in work if s.title.strip()==name.strip())[addr].value
  else:
   w=xlrd.open_workbook(file_contents=p.read_bytes()).sheet_by_index(0)
   def value(c):
    r,col=coordinate_to_tuple(c);return w.cell_value(r-1,col-1)
  for c,v in cells:
   raw=value(c)
   if k.startswith('road'):raw=raw/1000
   assert same(raw,v),(k,c,v,raw)
   n+=1
 counts['national_direct_cells_checked']=n
if __name__=='__main__':print(audit_japan('--raw' in sys.argv))
