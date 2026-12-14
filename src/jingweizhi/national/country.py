"""Consolidate national open-source studies. Keep original periods and per-year references."""
from pathlib import Path
import json,sqlite3,shutil,math
from ..common.output import table,writejs,dump
from ..common.paths import ROOT
OUT=ROOT/"atlas"
import re,hashlib
from urllib.parse import urlsplit

def enrolled():
 ids=(ROOT/'countries.txt').read_text('utf-8-sig').split()
 assert set(ids).isdisjoint({'CHN','MAC','TWN','HKG'}) and len(ids)==len(set(ids))
 assert ids[0]=='JPN' and all(re.fullmatch('[A-Z]{3}',k) for k in ids)
 return ids

def japan(db, root=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 from ..common.assets import web_sources
 notes=json.loads(web_sources()['japan-ui.js'].read_text('utf-8-sig').split('const notesJP=')[1].split(';\nconst japanRecords')[0])
 sections=[dict(domain=i+1,text=a[0],limit=a[1],primary=a[2],sources=a[3].split()) for i,a in enumerate(notes)]
 cases=[dict(name=a['title'],date=a['date'],text=a['text'],limit='',sources=a['sources']) for a in json.loads((OUT/'jp_cases.json').read_bytes())]
 sources=[dict(id=i,org=s['org'],title=s['title'],url=s['url'],released=(s['time'] or '')[:10]+' 查阅',sha256=s['sha256'] or None,terms=s['license']) for i,s in json.loads((OUT/'jp_sources.json').read_bytes()).items()]
 series={}
 for d,n,u,y,per,val,k,loc,kind,pr in db.execute("SELECT * FROM jp_value ORDER BY domain,name,preferred DESC,year,source"):
  e=dict(source=k,locator=loc,period=per,kind=kind)
  m=series.setdefault(n,dict(domain=d,name=n,unit=u,values={},refs={},versions={},**e))
  if pr:
   m['values'][str(y)]=val;m['refs'][str(y)]=e
  else:m['versions'].setdefault(str(y),[]).append(dict(value=val,**e))
 return dict(id='JPN',title='日本',local='日本',initial=3,lead='全国人口在两次普查之间下降，铁路客流量则从 2021 年低位回升。可在日本研究中结合 47 个都道府县和 1,892 个地方统计单元，进一步查看交通、人口与灾后安置变化。',series=list(series.values()),sections=sections,cases=cases,sources=sources)
def inspect(p,i):
 assert i==p['id'] and p['lead'] and p['local'] and p['title']
 assert sorted(t['domain'] for t in p['sections'])==list(range(1,16))
 lookup={s['id'] for s in p['sources']};assert len(lookup)==len(p['sources'])
 for s in p['sources']:
  assert all(s.get(q) for q in ('id','url','title','org','released','terms')),(i,s.get('id'))
  u=urlsplit(s['url']);assert u.scheme in ('http','https') and u.hostname and not u.username
  if s.get('sha256'):assert re.fullmatch('[0-9a-f]{64}',s['sha256']),(i,s['id'])
 for item in p['sections']+p['cases']:
  assert item['text'] and item['sources'] and set(item['sources'])<=lookup,(i,item.get('domain'),set(item['sources'])-lookup)
 names=set();obs=[]
 for m in p['series']:
  assert m['name'] and m['name'] not in names and m['unit'] and m['values'] and m['source'] in lookup and m['domain'] in range(1,16),(i,m['name'])
  assert set(m.get('refs',{}))<=set(m['values']),(i,m['name'])
  names.add(m['name'])
  for y,v in m['values'].items():
   assert str(int(y))==y and 2021<=int(y)<=2026 and type(v) in (int,float) and math.isfinite(v),(i,y,m['name'],v)
   a={**m,**m.get('refs',{}).get(y,{})}
   assert a['source'] in lookup and a['locator'] and a['period'] and a['kind'],(i,m['name'],y)
   obs.append((i,m['name'],int(y),v,a['source'],a['locator'],a['period'],a['kind']))
 return obs
def build(root=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 dest=OUT/'atlas.sqlite';stage=OUT/'country.tmp';shutil.copyfile(dest,stage)
 db=sqlite3.connect(stage);db.execute('pragma foreign_keys=on')
 db.executescript("""
 DROP VIEW IF EXISTS national_detail;
 DROP TABLE IF EXISTS national_value;
 DROP TABLE IF EXISTS national_series;
 DROP TABLE IF EXISTS national_section;
 DROP TABLE IF EXISTS national_case;
 DROP TABLE IF EXISTS national_source;
 DROP TABLE IF EXISTS national_profile;
 CREATE TABLE national_profile(entity TEXT PRIMARY KEY REFERENCES entity(id),title,local,lead,series_count INTEGER,full_5y INTEGER,observations INTEGER,case_count INTEGER,sources INTEGER,sha256);
 CREATE TABLE national_source(entity TEXT REFERENCES national_profile(entity),id TEXT,org,title,url,released,terms,sha256,PRIMARY KEY(entity,id)) WITHOUT ROWID;
 CREATE TABLE national_section(entity TEXT REFERENCES national_profile(entity),domain INTEGER,text,limitations,sources_json,PRIMARY KEY(entity,domain)) WITHOUT ROWID;
 CREATE TABLE national_case(entity TEXT REFERENCES national_profile(entity),name,date,text,limitations,sources_json,PRIMARY KEY(entity,name)) WITHOUT ROWID;
 CREATE TABLE national_series(entity TEXT REFERENCES national_profile(entity),domain INTEGER,name TEXT,unit,note,PRIMARY KEY(entity,name)) WITHOUT ROWID;
 CREATE TABLE national_value(entity TEXT,name TEXT,year INTEGER,value NUMERIC,source TEXT,locator,period,kind,PRIMARY KEY(entity,name,year),
 FOREIGN KEY(entity,name) REFERENCES national_series(entity,name), FOREIGN KEY(entity,source) REFERENCES national_source(entity,id)) WITHOUT ROWID;
 CREATE VIEW national_detail AS SELECT n.entity,p.title,s.domain,n.name,s.unit,n.year,n.value,n.period,n.kind,n.source,n.locator,r.org,r.title AS document,r.url,r.released,s.note
 FROM national_value n JOIN national_series s USING(entity,name) JOIN national_profile p USING(entity) JOIN national_source r ON r.entity=n.entity AND r.id=n.source;
 """)
 index={}
 for i in enrolled():
  p=japan(db,OUT) if i=='JPN' else json.loads((ROOT/'countries'/i/'profile.json').read_bytes())
  obs=inspect(p,i)
  data=dump(p).encode('utf-8')
  tag=hashlib.sha256(data).hexdigest()
  summary=dict(title=p['title'],local=p['local'],lead=p['lead'],count=len(p['series']),full=sum(all(str(y) in m['values'] for y in range(2021,2026)) for m in p['series']),observations=len(obs),cases=len(p['cases']),sources=len(p['sources']),sha256=tag)
  db.execute('INSERT INTO national_profile VALUES(?,?,?,?,?,?,?,?,?,?)',[i,*summary.values()])
  for r in p['sources']:db.execute('INSERT INTO national_source VALUES(?,?,?,?,?,?,?,?)',[i]+[r.get(k) for k in ('id','org','title','url','released','terms','sha256')])
  for s in p['sections']:db.execute('INSERT INTO national_section VALUES(?,?,?,?,?)',(i,s['domain'],s['text'],s['limit'],dump(s['sources'])))
  for s in p['cases']:db.execute('INSERT INTO national_case VALUES(?,?,?,?,?,?)',(i,s['name'],s['date'],s['text'],s.get('limit',''),dump(s['sources'])))
  for m in p['series']:db.execute('INSERT INTO national_series VALUES(?,?,?,?,?)',(i,m['domain'],m['name'],m['unit'],m.get('note','')))
  db.executemany('INSERT INTO national_value VALUES(?,?,?,?,?,?,?,?)',obs)
  index[i]=summary
  (OUT/('profile-'+i+'.js')).write_text('window.nationalStudy='+data.decode('utf-8')+';',encoding='utf8')
  (OUT/('profile-'+i+'.json')).write_bytes(data)
  print(i,len(p['series']),summary['full'],len(obs))
 writejs(OUT,'PROFILES',index,'profiles')
 for t in ['national_source','national_section','national_case','national_profile','national_series','national_detail']:
  table(OUT,db,'SELECT * FROM '+t+' ORDER BY 1,2,3'+(',4,6' if t=='national_detail' else ''),t)
 assert not db.execute('pragma foreign_key_check').fetchall()
 db.commit();db.close();stage.replace(dest)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--output',type=Path,default=OUT)
 build(parser.parse_args().output)

