"""Load comparison series without merging sources, silent unit changes or imputation."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import sys,sqlite3,shutil
from collections import defaultdict,Counter
from pathlib import Path
import csv,json,math
from src.jingweizhi.world.world_series import ROOT,fields,specs,ref,vals
from src.jingweizhi.world.transport_global import filemeta,international
OUT=(WORKSPACE_ROOT / 'atlas')
from ..common.output import dump, table as write_table, writejs as write_script

def table(conn, sql, name, root=None):
 return write_table(OUT if root is None else root, conn, sql, name)

def writejs(key, obj, file=None, root=None):
 return write_script(OUT if root is None else root, key, obj, file)
from src.jingweizhi.world.bulk_wdi import wdi
def build(partial=False, root=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 dest=OUT/'atlas.sqlite'
 tmp=OUT/'global.tmp';shutil.copyfile(dest,tmp)
 db=sqlite3.connect(tmp);db.execute('PRAGMA foreign_keys=ON')
 ent={i:list(r) for i,*r in db.execute('SELECT * FROM entity ORDER BY id')}
 mapped={i for i, in db.execute("SELECT DISTINCT entity FROM feature WHERE layer='world'")}
 wb={a['id']:a for a in json.loads((WORKSPACE_ROOT / 'evidence/countries').read_bytes())[1] if a['region']['id']!='NA' and a['id'] in ent}
 db.executescript("""
 DROP VIEW IF EXISTS observation_detail;
 DROP TABLE IF EXISTS assessment_factor;
 DROP TABLE IF EXISTS assessment;
 DROP TABLE IF EXISTS observation_status;
 DROP TABLE IF EXISTS global_metric;
 DROP TABLE IF EXISTS indicator_audit;
 DROP TABLE IF EXISTS entity_profile;
 DELETE FROM source WHERE id IN (SELECT id FROM metric);
 DELETE FROM observation;
 DELETE FROM metric;
 DELETE FROM metadata;
 CREATE TABLE observation_status(entity TEXT,metric TEXT,year INTEGER,flag TEXT, PRIMARY KEY(entity,metric,year),
 FOREIGN KEY(entity,metric,year) REFERENCES observation(entity,metric,year)) WITHOUT ROWID;
 CREATE TABLE global_metric(metric TEXT PRIMARY KEY REFERENCES metric(id),domain INTEGER NOT NULL CHECK(domain BETWEEN 1 AND 15),
 family TEXT,source_file TEXT,terms_url TEXT,doc_url TEXT,doc_sha256 TEXT);
 CREATE TABLE indicator_audit(metric TEXT PRIMARY KEY,domain INTEGER,label,unit,license,release,decision,observations INTEGER,entities INTEGER,last_year INTEGER,url,sha256,license_url);
 CREATE TABLE entity_profile(entity TEXT PRIMARY KEY REFERENCES entity(id),mapped INTEGER,wb_region TEXT,wb_income_group TEXT);
 CREATE VIEW observation_detail AS SELECT o.entity,e.zh,e.en,m.domain,o.metric,c.label,c.unit,o.year,o.value,coalesce(s.flag,'') AS flag,
 m.family,c.release,p.url,p.sha256 FROM observation o JOIN entity e ON e.id=o.entity JOIN global_metric m USING(metric)
 JOIN metric c ON c.id=o.metric JOIN source p ON p.id=o.metric LEFT JOIN observation_status s USING(entity,metric,year);
 """)
 audit=[];metrics={};obs=defaultdict(dict);flags=defaultdict(dict);geo={}
 for iso in ent:
  b=wb.get(iso,{})
  geo[iso]=[int(iso in mapped),b.get('region',{}).get('value'),b.get('incomeLevel',{}).get('value')]
  db.execute('INSERT INTO entity_profile VALUES(?,?,?,?)',[iso,*geo[iso]])
 for series in (wdi(wb,audit,partial),international(ent)):
  for item in series:
   k=item['id'];raw=item.pop('values')
   if not raw:raise ValueError(k+' produced no data')
   if item['source']!='WDI':
    audit.append((k,item['domain'],item['label'],item['unit'],item['terms'],item['release'],'收录',len(raw),len({r[0] for r in raw}),max(r[1] for r in raw),item['url'],item['sha'],item['terms_url']))
   sm=filemeta(item['file'])
   db.execute('INSERT INTO source VALUES (?,?,?,?)',(k,item['url'],sm['retrieved'],sm['sha256']))
   db.execute('INSERT INTO metric VALUES(?,?,?,?,?)',(k,item['label'],item['unit'],item['en'],item['release']))
   db.execute('INSERT INTO metadata VALUES(?,?,?,?,?,?)',(k,item['description'],item['provider'],item['terms'],item['url'],item['sha']))
   db.execute('INSERT INTO global_metric VALUES(?,?,?,?,?,?,?)',(k,item['domain'],item['source'],item['file'],item['terms_url'],item.get('doc'),item.get('doc_sha')))
   db.executemany('INSERT INTO observation VALUES(?,?,?,?)',[(iso,k,y,v) for iso,y,v,f in raw])
   db.executemany('INSERT INTO observation_status VALUES(?,?,?,?)',[(iso,k,y,f) for iso,y,v,f in raw if f])
   item['obs']=len(raw);item['entities']=len({r[0] for r in raw});item['counts']=dict(Counter(r[1] for r in raw))
   metrics[k]=item
   for iso,y,v,flag in raw:
    obs[iso].setdefault(k,{})[y]=v
    if flag:flags[iso].setdefault(k,{})[y]=flag
 db.executemany('INSERT INTO indicator_audit VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',audit)
 db.execute('CREATE INDEX IF NOT EXISTS obs_metric ON observation(metric,year,entity)')
 assert not db.execute('pragma foreign_key_check').fetchall()
 db.commit()
 table(db,'SELECT * FROM indicator_audit ORDER BY domain,metric','indicator_audit',root=OUT)
 table(db,'SELECT e.*,p.mapped,p.wb_region,p.wb_income_group FROM entity e JOIN entity_profile p ON e.id=p.entity ORDER BY e.id','entities',root=OUT)
 table(db,'SELECT * FROM observation_detail ORDER BY entity,metric,year','international',root=OUT)
 table(db,'SELECT m.id,g.domain,m.label,m.source_name AS title_en,m.unit,g.family,m.release,b.definition,b.provider,b.terms,g.terms_url,b.url,b.sha256,g.doc_url,g.doc_sha256 FROM metric m JOIN metadata b ON m.id=b.metric JOIN global_metric g ON m.id=g.metric ORDER BY g.domain,m.id','metadata',root=OUT)
 table(db,'SELECT entity,scheme,alias FROM alias ORDER BY entity,scheme,alias','alias',root=OUT)
 aliases=list(db.execute('SELECT DISTINCT entity,alias FROM alias ORDER BY entity,alias'))
 with (OUT/'coverage.csv').open('w',encoding='utf-8-sig',newline='') as out:
  w=csv.writer(out);w.writerow('entity zh domain metric label family unit valid_years first_year last_year latest_value'.split())
  for i in ent:
   for k,m in metrics.items():
    a=obs.get(i,{}).get(k,{});last=max(a,default=None)
    w.writerow([i,ent[i][0],m['domain'],k,m['label'],m['source'],m['unit'],len(a),min(a,default=None),last,a.get(last)])
 totals=dict(db.execute('select year,count(*) from observation group by year'))
 print('Global',len(ent),len(mapped),len(obs),len(metrics),sum(totals.values()),totals,Counter(r[6] for r in audit),Counter(r[1] for r in audit if r[7]))
 writejs('atlasAliases',aliases,'aliases',root=OUT)
 writejs('WORLD_DATA',dict(ent=ent,metrics=metrics,obs=obs,flags=flags,geo=geo,totals=totals),'nations',root=OUT)
 for k,fn in [('babel_license','BABEL-LICENSE.txt'),('unicode.txt','UNICODE-LICENSE.txt')]:
  filemeta(k);shutil.copyfile(ROOT/k,OUT/fn)
 db.close();tmp.replace(dest)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--partial',action='store_true')
 parser.add_argument('--output',type=Path,default=OUT)
 args=parser.parse_args()
 build(args.partial,args.output)

