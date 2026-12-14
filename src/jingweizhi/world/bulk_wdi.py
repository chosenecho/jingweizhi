"""Read WDI from one dated release. Import CC BY rows and observation footnotes only."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from collections import defaultdict
from pathlib import Path
import csv,io,zipfile,math
from src.jingweizhi.world.world_series import ROOT,fields,specs,ref
from src.jingweizhi.world.transport_global import filemeta
KEY='validation-wdi.zip'
CC='https://creativecommons.org/licenses/by/4.0/'
def selected():
 result=specs()
 for s in (WORKSPACE_ROOT / 'extended.tsv').read_text('utf-8-sig').splitlines():
  if not s.strip():continue
  d,k,name,u=s.split()
  assert k not in result
  result[k]=int(d),name,u
 return result
def wdi(wb,audit,partial=False,selection=None):
 source=filemeta(KEY);selection=selected() if selection is None else selection
 with zipfile.ZipFile(ROOT/KEY) as z:
  def rows(p):return csv.reader(io.TextIOWrapper(z.open(p+'.csv'),'utf-8-sig',newline=''))
  definitions={r['Series Code']:r for r in csv.DictReader(io.TextIOWrapper(z.open('WDISeries.csv'),'utf-8-sig',newline='')) if r['Series Code'] in selection}
  allow={k for k,r in definitions.items() if r['License Type'] in ('CC BY-4.0','CC BY 4.0')}
  extra={};footnotes={}
  for c,k,v in rows('WDIcountry-series'):
   if k in allow and c in wb and v:extra[c,k]=v.strip()
  for c,k,y,v in rows('WDIfootnote'):
   if k in allow and c in wb and y in ('YR2021','YR2022','YR2023','YR2024','YR2025') and v:
    footnotes[c,k,int(y[-4:])]=v.strip()
  release='%04d-%02d-%02d'%z.getinfo('WDICSV.csv').date_time[:3]
  data=rows('WDICSV');h=next(data)
  idx={int(y):pos for pos,y in enumerate(h) if y.isdigit() and 2021<=int(y)<=2025}
  assert list(idx)==list(range(2021,2026))
  values=defaultdict(list)
  # The release's data and metadata tables use two short titles on these ten keys.
  reviewed_titles=set("EG.CFT.ACCS.ZS EN.GHG.ALL.PC.CE.AR5 FI.RES.TOTL.CD FP.CPI.TOTL.ZG NV.IND.EMPL.KD NV.IND.TOTL.ZS NV.IND.TOTL.CD NY.ADJ.DCO2.GN.ZS NY.ADJ.DPEM.GN.ZS NY.GDP.MKTP.KD.ZG SM.POP.IDPC".split())
  for row in data:
   iso,k=row[1],row[3]
   if k not in allow or iso not in wb:continue
   assert row[2]==definitions[k]['Indicator Name'] or k in reviewed_titles,(k,row[2])
   for y,n in idx.items():
    if not row[n].strip():continue
    v=float(row[n]);assert math.isfinite(v)
    flag=' · '.join(i for i in (footnotes.get((iso,k,y)),extra.get((iso,k))) if i)
    values[k].append([iso,y,v,flag])
  for k,(d,title,u) in selection.items():
   f=definitions.get(k,{})
   if f:
    license=f['License Type']
    doc='https://databank.worldbank.org/metadataglossary/world-development-indicators/series/'+k
    doc_sha=None;terms=CC
    if k in specs():assert fields(k).get('IndicatorName')==f['Indicator Name'] and fields(k).get('License_Type')==license
   else:
    spec=fields(k);assert spec
    license=spec['License_Type'];terms=spec['License_URL']
    m=filemeta(ref(k));doc=m['url'];doc_sha=m['sha256']
   vs=values[k]
   decision='收录'
   if license not in ('CC BY-4.0','CC BY 4.0'):
    decision='单独再分发条款，仅列出处'
    if f:terms=fields(k)['License_URL']
   elif not f:decision='本期整库未列此代码'
   elif not vs:decision='窗口内无有效观测'
   audit.append((k,d,title,u,license,release,decision,len(vs),len({i[0] for i in vs}),max((i[1] for i in vs),default=None),doc,doc_sha,terms))
   if not vs:continue
   assert k in allow
   provider=f['Source'] or 'World Bank, World Development Indicators'
   yield dict(id=k,domain=d,label=title,unit=u,en=f['Indicator Name'],release=release,source='WDI',description=f['Long definition'] or f['Indicator Name'],provider=provider,terms=license,terms_url=terms,url=source['url'],sha=source['sha256'],file=KEY,doc=doc,doc_sha=doc_sha,values=vs)


