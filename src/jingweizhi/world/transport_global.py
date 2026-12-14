"""National aggregates only. Unit multipliers, per-observation flags and source series stay separate."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import csv,json,collections,math
from src.jingweizhi.sources.acquire import ROOT,digest
import sys
sys.path.insert(0,str(WORKSPACE_ROOT/'.deps'))
import pycountry
ITF_KEYS={
('INFRASTRUCTURE','KM','RAIL','_T','ELEC'):(3,'电气化铁路长度','km',0),
('INFRASTRUCTURE','KM','RAIL','_T','TRACKS'):(3,'铁路轨道长度','km',0),
('INFRASTRUCTURE','KM','ROAD','_T','ROAD'):(4,'公路网长度','km',0),
('INFRASTRUCTURE','KM','ROAD','_T','MOTORWAYS'):(4,'高速公路长度','km',0),
('INFRASTRUCTURE','KM','IWW','_T','IWW'):(5,'内河通航里程','km',0),
('PASSENGER','PASKM','RAIL','RAIL','_T'):(3,'铁路客运周转量','百万人公里',6),
('CONTAINER','T','RAIL','_T','_T'):(3,'铁路集装箱货重','千吨',3),
('CONTAINER','TEU','RAIL','_T','_T'):(3,'铁路集装箱运输量','TEU',0),
('CONTAINER','TEU','MAR','_T','_T'):(5,'海运集装箱运输量','TEU',0),
('CONTAINER','T','MAR','_T','_T'):(5,'海运集装箱货重','千吨',3),
('FREIGHT','TKM','RAIL','_T','_T'):(3,'铁路货运周转量','百万吨公里',6),
('FREIGHT','TKM','COASTAL','_T','_T'):(5,'沿海货运周转量','百万吨公里',6),
('FREIGHT','TKM','HIRING','_T','_T'):(4,'营业公路货运周转量','百万吨公里',6),
('FREIGHT','TKM','OWN','_T','_T'):(4,'自用公路货运周转量','百万吨公里',6),
('FREIGHT','TKM','TOT_INL','_T','_T'):(4,'内陆货运周转量合计','百万吨公里',6),
('FATALITIES','PS','ROAD','_T','_T'):(4,'道路交通死亡人数','人',0),
('CRASHES','CRA','ROAD','_T','_T'):(4,'道路交通事故','起',0),
('INJURED','PS','ROAD','_T','_T'):(4,'道路交通受伤人数','人',0),
('PASSENGER','PASKM','ROAD','CARS','_T'):(4,'乘用车旅客周转量','百万人公里',6),
('PASSENGER','PASKM','ROAD','BUSES','_T'):(4,'巴士旅客周转量','百万人公里',6),
('PASSENGER','PASKM','ROAD','ROAD','_T'):(4,'道路旅客周转量','百万人公里',6),
('FREIGHT','TKM','ROAD','_T','_T'):(4,'公路货运周转量','百万吨公里',6),
('FREIGHT','TKM','IWW','_T','_T'):(5,'内河货运周转量','百万吨公里',6),
('FREIGHT','TKM','PIPE','_T','_T'):(7,'管道货运周转量','百万吨公里',6)}
ESTAT={
'eumotor':{'MOTORWAY':(4,'高速公路里程','km',dict(tra_infr='MWAY',unit='KM'))},
'eurail':{'RAILKM':(3,'铁路线路里程','km',dict(tra_infr='TOTAL',unit='KM',n_tracks='TOTAL')),
'RAILELEC':(3,'电气化铁路线路里程','km',dict(tra_infr='RL_ELC',unit='KM',n_tracks='TOTAL')),
'RAILMULTI':(3,'复线及以上铁路里程','km',dict(tra_infr='TOTAL',unit='KM',n_tracks='GE2'))},
'eu-road_go_ta_tott':{'ROADTKM':(4,'公路货运周转量','百万吨公里',dict(unit='MIO_TKM',tra_type='TOTAL',tra_oper='TOTAL')),
'ROADT':(4,'公路货运量','千吨',dict(unit='THS_T',tra_type='TOTAL',tra_oper='TOTAL'))},
'eu-rail_go_total':{'RAILTKM':(3,'铁路货运周转量','百万吨公里',dict(unit='MIO_TKM')),
'RAILT':(3,'铁路货运量','千吨',dict(unit='THS_T'))},
'eu-rail_pa_total':{'RAILPASS':(3,'铁路旅客人次','千人次',dict(unit='THS_PAS')),
'RAILPKM':(3,'铁路旅客周转量','百万人公里',dict(unit='MIO_PKM'))},
'eu-iww_go_atygo':{'IWWTKM':(5,'内河货运周转量','百万吨公里',dict(unit='MIO_TKM',tra_cov='TOTAL',nst07='TOTAL',typpack='TOTAL'))},
'eu-mar_go_aa':{'PORT':(5,'海港装卸货物毛重','千吨',dict(unit='THS_T',direct='TOTAL'))},
'eu-avia_paoc':{'AIRPASS':(6,'民航旅客运输量','人次',dict(unit='PAS',tra_meas='PAS_CRD',tra_cov='TOTAL',schedule='TOTAL'))},
'eu-avia_gooc':{'AIRGO':(6,'空运货物和邮件装卸量','吨',dict(unit='T',tra_meas='FRM_LD_NLD',tra_cov='TOTAL',schedule='TOTAL'))},
'eucofog':{'COFOG'+str(i):(d,'一般政府'+l+'支出占GDP','%',dict(unit='PC_GDP',sector='S13',na_item='TE',cofog99=f'GF{i:02d}')) for i,d,l in [(2,13,'国防'),(4,11,'经济事务'),(5,1,'环境保护'),(6,2,'住房与社区'),(7,14,'卫生'),(9,12,'教育'),(10,14,'社会保障')]}}
EU_SET='AT BE BG CY CZ DE DK EE EL ES FI FR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK IS LI NO CH'.split()
from functools import lru_cache
@lru_cache(None)
def filemeta(k):
 m=json.loads((ROOT/(k+'.meta')).read_bytes());assert m['sha256']==digest(ROOT/k)
 return m
def international(entities):
 m=filemeta('itf.csv');records=collections.defaultdict(list);labels={}
 for row in csv.DictReader((ROOT/'itf.csv').open(encoding='utf-8-sig')):
  iso=row['REF_AREA'];year=int(row['TIME_PERIOD'])
  if iso not in entities or not row['OBS_VALUE'] or year not in range(2021,2026):continue
  key=tuple(row[k] for k in ['MEASURE','UNIT_MEASURE','TRANSPORT_MODE','VEHICLE_TYPE','INFRASTRUCTURE_TYPE'])
  domain,label,u,scale=ITF_KEYS[key]
  assert int(row['UNIT_MULT'])==scale and row['FREQ']=='A'
  label2=' · '.join(row[e] for e in ['Measure','Transport mode','Vehicle type','Infrastructure type','Unit of measure'] if row[e]!='Total')
  labels[key]=(domain,label,u,label2)
  status={'A':'','P':'暂定','B':'序列断点','E':'估计'}[row['OBS_STATUS']]
  records[key].append([iso,year,float(row['OBS_VALUE']),status])
 for key in sorted(records):
  d,label,u,en=labels[key]
  mid='ITF.'+'.'.join(x for x in key if x!='_T')
  yield dict(id=mid,domain=d,label=label+' · ITF',unit=u,en=en,release=m['retrieved'][:10]+' 取数',source='ITF',description='OECD/ITF · Annual transport trends · '+en+' · 单位倍率 '+str(ITF_KEYS[key][-1])+' 为 10 的指数，按原表显示。各国调查的覆盖范围可能不同。',provider='International Transport Forum, OECD',terms='OECD Terms and Conditions',terms_url='https://www.oecd.org/en/about/terms-conditions.html',url=m['url'],sha=m['sha256'],file='itf.csv',values=records[key])
 for filename,measures in ESTAT.items():
  m=filemeta(filename);r=json.loads((ROOT/filename).read_bytes())
  dimensions=r['id'];fields=r['dimension'];assert len(dimensions)==len(r['size'])
  code=m['url'].split('/data/')[-1].split('?')[0]
  for k,(d,lab,u,filt) in measures.items():
   values=[];geo='geo' if 'geo' in dimensions else 'rep_mar'
   assert set(dimensions)=={'freq','time',geo,*filt}
   for a2 in EU_SET:
    if a2 not in fields[geo]['category']['index']:continue
    iso=pycountry.countries.get(alpha_2='GR' if a2=='EL' else a2).alpha_3
    if iso not in entities:continue
    for y in range(2021,2026):
     if str(y) not in fields['time']['category']['index']:continue
     selector={'freq':'A','time':str(y),geo:a2,**filt};position=0
     for dim,length in zip(dimensions,r['size']):
      position=position*length+fields[dim]['category']['index'][selector[dim]]
     v=r['value'].get(str(position));flag=r.get('status',{}).get(str(position),'')
     if v is None:continue
     assert type(v) in (int,float) and math.isfinite(v)
     values.append([iso,y,v,'Eurostat '+flag if flag else ''])
   en=r['label']+' / '+str(filt)
   yield dict(id='ESTAT.'+k,domain=d,label=lab+' · Eurostat',unit=u,en=r['label'],release=r['updated'][:10],source='Eurostat',description=en,provider='Eurostat · '+code,terms='Eurostat reuse policy · EU & EFTA',terms_url='https://ec.europa.eu/eurostat/help/copyright-notice',url=m['url'],sha=m['sha256'],file=filename,values=values)

