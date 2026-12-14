"""Read additional canonical annual energy series from the locked EIA release."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import json,zipfile,hashlib,math,argparse
from pathlib import Path
from src.jingweizhi.indicators.build import parse

def run(site):
 raw=(WORKSPACE_ROOT / 'research/round5/eia_bulk.raw');meta=json.loads(raw.with_suffix('.meta.json').read_text('utf8'));assert hashlib.sha256(raw.read_bytes()).hexdigest()==meta['sha256']
 allowed=parse(site/'nations.js')['ent'];specs={
 ('7','2'):('EIA.COAL.CONS','煤炭消费量','MT','1000 metric tons','千公吨'),
 ('7','3'):('EIA.COAL.IMP','煤炭进口量','MT','1000 metric tons','千公吨'),
 ('7','4'):('EIA.COAL.EXP','煤炭出口量','MT','1000 metric tons','千公吨'),
 ('7','6'):('EIA.COAL.RES','煤炭储量','MST','million short tons','百万短吨'),
 ('26','2'):('EIA.GAS.CONS','干天然气消费量','BCM','billion cubic meters','十亿立方米'),
 ('26','3'):('EIA.GAS.IMP','干天然气进口量','BCM','billion cubic meters','十亿立方米'),
 ('26','4'):('EIA.GAS.EXP','干天然气出口量','BCM','billion cubic meters','十亿立方米'),
 ('57','3'):('EIA.OIL.IMP','原油进口量·含租赁凝析油','TBPD','thousand barrels per day','千桶/日'),
 ('57','4'):('EIA.OIL.EXP','原油出口量·含租赁凝析油','TBPD','thousand barrels per day','千桶/日'),
 ('44','1'):('EIA.ENERGY.PROD','能源总产量','QBTU','quadrillion Btu','10^15英热单位'),
 ('44','2'):('EIA.ENERGY.CONS','能源总消费量','QBTU','quadrillion Btu','10^15英热单位'),
 ('2','3'):('EIA.ELEC.IMP','电力进口量','BKWH','billion kilowatthours','十亿千瓦时'),
 ('2','4'):('EIA.ELEC.EXP','电力出口量','BKWH','billion kilowatthours','十亿千瓦时')}
 vals={k:[] for k in specs};seen=set()
 for line in zipfile.ZipFile(raw).open('INTL.txt'):
  d=json.loads(line);p=d.get('series_id','').split('-')
  if len(p)!=4:continue
  k=(p[0].removeprefix('INTL.'),p[1]);s=specs.get(k);iso=d.get('geography')
  if not s or p[2]!=iso or iso not in allowed or p[3]!=s[2]+'.A':continue
  assert d['units']==s[3] and d['copyright']=='None' and d['f']=='A'
  for y,v in d['data']:
   if not y.isdigit() or not 2021<=int(y)<=2025 or not isinstance(v,(int,float)) or isinstance(v,bool):continue
   assert math.isfinite(v) and (k,iso,y) not in seen;seen.add((k,iso,y))
   vals[k].append([iso,int(y),v,'EIA原始年度序列 '+d['series_id']+'，更新于 '+d['last_updated']+'。可能含估计与修订，缺失未补零。'])
 path=PROJECT_ROOT/'data/curated/strength-extra.json';extra=json.loads(path.read_text('utf8'));base=next(e for e in extra if e['id']=='EIA.OIL.PROD');ep=PROJECT_ROOT/'data/curated/strength-extensions.json';extensions=json.loads(ep.read_text('utf8'))
 for k,(id,label,suffix,unit,zhunit) in specs.items():
  if not vals[k]:continue
  extra=[e for e in extra if e['id']!=id];extra.append({**base,'id':id,'label':label,'unit':zhunit,'en':label,'description':'EIA年度国家或地区规范序列，保持原单位 '+unit+'，未转换为其他能源单位。煤炭储量区别于资源量。跨国统计与修订口径见原始系列，年份2021—2025，最新年随国家不同。','values':vals[k]})
  extensions=[e for e in extensions if e[1]!=id];extensions.append([5,id,label]);print(id,len(vals[k]))
 path.write_text(json.dumps(extra,ensure_ascii=False,separators=(',',':')),encoding='utf8');ep.write_text(json.dumps(extensions,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);run(p.parse_args().site)
