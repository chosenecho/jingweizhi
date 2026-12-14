"""Reproducible, explicitly civilian coverage and development measures.
All weights are relative. Missing active inputs withhold the point estimate.
"""
from pathlib import Path
import json,sqlite3,math,statistics,shutil
from ..common.output import table,writejs
from ..common.paths import ROOT
OUT=ROOT/"atlas"
basic=[
 ('电力服务','EG.ELC.ACCS.ZS'),
 ('清洁烹饪','EG.CFT.ACCS.ZS'),
 ('基本饮水','SH.H2O.BASW.ZS'),
 ('基本卫生','SH.STA.BASS.ZS'),
 ('网络使用','IT.NET.USER.ZS'),
 ('儿童免疫','SH.IMM.IDPT')]
models=[
 dict(id='services',title='公共服务覆盖',summary='六个百分比等权平均。覆盖人口和受调查年龄组不同，分值是多个覆盖率的概括，不能解读为同时享有这六种服务的人口比例。',groups=[(n,[(k,'coverage')]) for n,k in basic]),
 dict(id='civil',title='民生与发展能力',summary='五个维度等权。人均产出、寿命与儿童死亡率相对固定的 2021 年样本区间换算，其余为原始百分比。反映民用发展条件，不推断突发事件后恢复速度。',groups=[
 ('经济与就业',[('NY.GDP.PCAP.KD','anchor'),('SL.EMP.TOTL.SP.ZS','coverage')]),
 ('家庭能源',[(basic[0][1],'coverage'),(basic[1][1],'coverage')]),
 ('饮水与卫生',[(basic[2][1],'coverage'),(basic[3][1],'coverage')]),
 ('数字普及',[(basic[4][1],'coverage')]),
 ('健康与免疫',[('SP.DYN.LE00.IN','anchor'),('SH.DYN.MORT','inverse'),(basic[5][1],'coverage')])])]
def clip(x):return min(100,max(0,x))
def standard(v,d):
 if v is None:return None
 score=clip(100*(v-d['low'])/(d['high']-d['low']))
 return 100-score if d['scale']=='inverse' else score
def convert(conn):
 design=[]
 for model in models:
  groups=[]
  for label,factors in model['groups']:
   details=[]
   for k,scale in factors:
    vs=[v for v, in conn.execute('SELECT value FROM observation WHERE metric=? and year=2021 ORDER BY value',(k,))]
    assert len(vs)>100
    if scale=='coverage':
     assert conn.execute('select unit from metric where id=?',(k,)).fetchone()==('%',)
     lo,hi=0.,100.
    else:
     cuts=statistics.quantiles(vs,n=20,method='inclusive');lo,hi=cuts[0],cuts[-1]
    details.append(dict(id=k,scale=scale,low=lo,high=hi,sample=len(vs)))
   groups.append(dict(label=label,factors=details))
  design.append({**model,'groups':groups})
 return design
def estimate(design,values,weights=None):
 weights=weights or [1.0]*len(design['groups'])
 assert all(math.isfinite(x) and x>=0 for x in weights) and len(weights)==len(design['groups']) and sum(weights)>0
 parts=[];numerator=0.;available=0.;used=0;total=0
 for g,w in zip(design['groups'],weights):
  vals=[standard(values.get(d['id']),d) for d in g['factors']]
  known=[v for v in vals if v is not None]
  if w>0:total+=len(vals);used+=len(known)
  numerator+=w*sum(known)/len(vals);available+=w*len(known)/len(vals)
  parts.append(sum(known)/len(vals) if len(known)==len(vals) else None)
 norm=sum(weights);minimum=numerator/norm;maximum=min(100.,minimum+100*(norm-available)/norm)
 score=minimum if used==total else None;bounds=[]
 if score is not None:
  for w,x in zip(weights,parts):
   if not w:continue
   for pct in (-.2,.2):
    bounds.append((numerator+pct*w*x)/(norm+pct*w))
 return dict(value=score,observed=used,total=total,included_weight=available/norm,low=minimum,high=maximum if score is None else score,stress_low=min(bounds) if bounds else None,stress_high=max(bounds) if bounds else None,groups=parts)
def build(root=None):
 OUT=Path(root) if root is not None else globals()["OUT"]
 dst=OUT/'atlas.sqlite';tmp=OUT/'eval.tmp';shutil.copyfile(dst,tmp)
 db=sqlite3.connect(tmp);db.execute('PRAGMA foreign_keys=ON')
 db.executescript("""
 DROP TABLE IF EXISTS assessment;
 DROP TABLE IF EXISTS assessment_factor;
 CREATE TABLE assessment(model TEXT,entity TEXT REFERENCES entity(id),year INTEGER,score REAL,observed INTEGER,needed INTEGER,weight_share REAL,lower_bound REAL,upper_bound REAL,stress_low REAL,stress_high REAL,groups_json,
 PRIMARY KEY(model,entity,year)) WITHOUT ROWID;
 CREATE TABLE assessment_factor(model TEXT,dimension TEXT,dimension_number INTEGER,metric TEXT REFERENCES metric(id),method TEXT,lower_value REAL,upper_value REAL,baseline_entities INTEGER,dimension_weight REAL,factor_weight REAL,
 PRIMARY KEY(model,dimension,metric)) WITHOUT ROWID;
 """)
 design=convert(db)
 for m in design:
  for j,g in enumerate(m['groups']):
   for d in g['factors']:
    db.execute('insert into assessment_factor values(?,?,?,?,?,?,?,?,?,?)',(m['id'],g['label'],j+1,d['id'],d['scale'],d['low'],d['high'],d['sample'],1/len(m['groups']),1/len(g['factors'])))
 obs={}
 for i,k,y,v in db.execute("select * from observation where metric in (select metric from assessment_factor)"):
  obs.setdefault((i,y),{})[k]=v
 for iso, in db.execute("SELECT id FROM entity ORDER BY id"):
  for y in range(2021,2026):
   for m in design:
    a=estimate(m,obs.get((iso,y),{}))
    db.execute('insert into assessment values(?,?,?,?,?,?,?,?,?,?,?,?)',[m['id'],iso,y,*list(a.values())[:-1],json.dumps(a['groups'],separators=(',',':'))])
 writejs(OUT,'MODELS',design,'models')
 (OUT/'models.json').write_text(json.dumps(design,ensure_ascii=False,indent=2),encoding='utf8')
 table(OUT,db,'select a.*,e.zh from assessment a join entity e on e.id=a.entity order by model,entity,year','assessment')
 table(OUT,db,'select * from assessment_factor order by model,dimension_number,metric','assessment_factor')
 print(list(db.execute('select model,year,count(score) from assessment group by model,year')))
 assert not db.execute('pragma foreign_key_check').fetchall()
 db.commit();db.close();tmp.replace(dst)
if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser()
 parser.add_argument('--output',type=Path,default=OUT)
 build(parser.parse_args().output)

