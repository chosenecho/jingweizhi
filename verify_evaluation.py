"""Independent recomputation of both annual assessments and comparison to the browser."""
from pathlib import Path
import json,sys,collections,sqlite3,math,statistics,itertools

def equal(a,b):
 return a==b or a is not None and b is not None and math.isclose(a,b,rel_tol=1.e-10,abs_tol=1.e-9)
def independent(items,vals,mults):
 def scale(k,how,a,b):
  v=vals.get(k)
  if v is None:return
  z=min(1.,max(0.,(v-a)/(b-a)))
  return 100.*(1-z if how=='inverse' else z)
 groups=[[scale(*q) for q in group] for group in items]
 combined=[v for vec,w in zip(groups,mults) if w for v in vec]
 missing=len([v for v in combined if v is None])
 def average(ws,repl):
  return sum(w*statistics.mean(repl if x is None else x for x in vec) for w,vec in zip(ws,groups) if w)/sum(ws)
 if not sum(mults):return [None]*8
 lo=average(mults,0);hi=average(mults,100);band=[]
 available=sum(w*sum(t is not None for t in vec)/len(vec) for w,vec in zip(mults,groups))/sum(mults)
 if not missing:
  for j,w in enumerate(mults):
   if w:
    for q in [.8,1.2]:
     changed=list(mults);changed[j]=w*q;band.append(average(changed,0))
 return [lo if not missing else None,len(combined)-missing,len(combined),available,lo,hi,min(band,default=None),max(band,default=None)]
def verify(root,page=None):
 root=Path(root)
 conn=sqlite3.connect((root/'atlas.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
 models=json.loads((root/'models.json').read_bytes())
 dims={};vals=collections.defaultdict(dict);data={}
 for i,k,y,v in conn.execute('select * from observation where metric in (select metric from assessment_factor)'):vals[i,y][k]=v
 for m in models:
  dims[m['id']]=[[(v['id'],v['scale'],v['low'],v['high']) for v in g['factors']] for g in m['groups']]
  for k,how,a,b in itertools.chain.from_iterable(dims[m['id']]):
   sample=sorted(r[k] for (iso,y),r in vals.items() if y==2021 and k in r)
   def percentile(q):
    t=q*(len(sample)-1);j=math.floor(t);return sample[j]+(sample[j+1]-sample[j])*(t-j)
   if how=='coverage':assert a==0 and b==100
   else:assert equal(a,percentile(.05)) and equal(b,percentile(.95))
 for m,i,y,*actual in conn.execute("select * from assessment"):
  groups=dims[m];result=independent(groups,vals[i,y],[1]*len(groups))
  assert len(actual)==9 and all(equal(a,b) for a,b in zip(actual,result)),(m,i,y,result,actual)
  data[m,i,y]=result
 assert len(data)==len(dims)*conn.execute('select count(*) from entity').fetchone()[0]*5
 if page:
  rows=page.evaluate("""()=>MODELS.flatMap(m=>ids.flatMap(i=>years.map(y=>{
    const r=computeScore(i,y,m,m.groups.map(()=>5));
    return [m.id,i,y,r.value,r.observed,r.needed,r.share,r.low,r.high,r.stressLow,r.stressHigh]
   })))""")
  assert len(data)==len(rows)
  for m,i,y,*actual in rows:
   result=data.pop((m,i,y))
   assert len(actual)==8 and all(equal(a,b) for a,b in zip(actual,result)),(i,y,m,actual,result)
  assert not data
  custom=page.evaluate("""()=>MODELS.flatMap(m=>['JPN','USA','ISR','PHL','KOR','BRA','GBR','AUS','PER','GIB'].flatMap(i=>years.flatMap(y=>[m.groups.map((_,j)=>j*2),m.groups.map((_,j)=>j===4?1:0)].map(w=>{
   const r=computeScore(i,y,m,w);
   return [m.id,i,y,w,r.value,r.observed,r.needed,r.share,r.low,r.high,r.stressLow,r.stressHigh]
  }))))""")
  for m,i,y,w,*r in custom:
   expected=independent(dims[m],vals[i,y],w)
   assert all(equal(a,b) for a,b in zip(r,expected)),(m,i,y,w,r,expected)
  print('Browser and independent checks',len(rows),'default +',len(custom),'custom')
 else: print('Independent checks',len(data))
 conn.close()
if __name__=='__main__':
 dir=Path(sys.argv[1] if len(sys.argv)>1 else 'atlas')
 if '--ui' in sys.argv:
  from playwright.sync_api import sync_playwright
  with sync_playwright() as pw:
   b=pw.chromium.launch();p=b.new_page(offline=True);p.set_default_timeout(60000)
   p.goto(dir.resolve().as_uri()+'/compare.html')
   verify(dir,p)
   p.select_option('#scoreYear','2025');assert p.locator('#scores').inner_text().count('暂不评分')==5
   p.select_option('#scoreYear','2024')
   for i in range(6):p.locator('#factor'+str(i)).press('Home')
   assert p.locator('#exportScore').is_disabled() and '全部权重为零' in p.inner_text('#scoreBars')
   p.click('#resetWeights');assert p.locator('#exportScore').is_enabled()
   print('Zero weights and missing-year behavior passed')
   b.close()
 else:verify(dir)

