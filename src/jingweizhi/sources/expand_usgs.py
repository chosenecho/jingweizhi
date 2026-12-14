"""Import explicitly selected USGS MCS 2026 world-table series."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import csv,hashlib,json,math,re,argparse
from pathlib import Path
from src.jingweizhi.indicators.build import parse
URL='https://pubs.usgs.gov/periodicals/mcs2026/mcs2026.pdf'
CHAPTERS={'ANTIMONY':('SB','锑'),'COBALT':('CO','钴'),'GOLD':('AU','金'),'GRAPHITE (NATURAL)':('GRAPHITE','天然石墨'),'LEAD':('PB','铅'),'LITHIUM':('LI','锂'),'MOLYBDENUM':('MO','钼'),'NICKEL':('NI','镍'),'RARE EARTHS':('REE','稀土'),'SILVER':('AG','银'),'TIN':('SN','锡'),'TUNGSTEN':('W','钨'),'VANADIUM':('V','钒'),'ZINC':('ZN','锌'),'COPPER':('CU','铜'),'ALUMINUM':('AL','铝'),'CEMENT':('CEMENT','水泥'),'CHROMIUM':('CR','铬'),'TANTALUM':('TA','钽')}
DETAILS={('Production','Mine production'):('MINE','矿山产量',5),('Production','Smelter production'):('SMELT','冶炼产量',2),('Production','Cement production'):('PROD','产量',2),('Production','Refinery production'):('REFINE','精炼产量',2),('Capacity','Clinker capacity'):('CLINKER.CAP','熟料产能',2),('Capacity','Yearend capacity'):('CAP','年末产能',2),('Reserves','Reserves'):('RES','储量',5)}
def extract(site):
 raw=(WORKSPACE_ROOT / 'research/round7/commodities-retry.csv');digest=hashlib.sha256(raw.read_bytes()).hexdigest()
 record=json.loads((WORKSPACE_ROOT / 'research/round7/usgsjson').read_text());download=next(f['downloadUri'] for f in record['files'] if 'Commodities_Data' in f['name'])
 world=parse(site/'nations.js');names={v[1]:k for k,v in world['ent'].items()}
 names.update({'Congo (Kinshasa)':'COD','Burma':'MMR','Korea, North':'PRK','Korea, Republic of':'KOR','Turkey':'TUR'})
 rows=list(csv.DictReader(raw.open(encoding='cp1252')));groups={};audit=[];seen=set()
 for r in rows:
  ch=r['MCS chapter'];spec=DETAILS.get((r['Statistics'],r['Statistics_detail']))
  if ch not in CHAPTERS or not spec or not r['Section'].startswith('World') or r['Year'] not in ('2024','2025'):continue
  code,zh=CHAPTERS[ch];suffix,label,domain=spec;id='USGS.'+code+'.'+suffix;iso=names.get(r['Country']);v=r['Value'].strip()
  if iso not in world['ent']:
   audit.append([id,r['Country'],'未映射或不在既有实体范围']);continue
  if v in ('W','NA','N/A',''):continue
  if v in ('--','—','–'):value=0
  elif re.fullmatch(r'[\d,]+(?:\.\d+)?',v):value=float(v.replace(',',''))
  else:
   audit.append([id,r['Country'],'非精确数值，未纳入排名',v]);continue
  assert math.isfinite(value)
  assert (id,iso,r['Year']) not in seen,(id,iso,r['Year']);seen.add((id,iso,r['Year']))
  if id not in groups:
   unit={'metric tons':'公吨','thousand metric tons':'千公吨'}[r['Unit']]
   groups[id]=dict(id=id,domain=domain,label=zh+label,unit=unit,en=ch+' '+r['Statistics_detail'],release='USGS MCS February 2026',source='USGS',description='所列国家表，覆盖并非全球全部生产国。保持原单位与表内含量口径。储量不等于资源量。估计、保密及修订说明见逐值注释。来源 CSV 与 PDF 配套，缺失未补零。',provider='U.S. Geological Survey',terms='Public Domain',terms_url='https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits',url=URL,sha=digest,file='MCS2026_Commodities_Data.csv',doc=download,doc_sha=digest,values=[])
  assert groups[id]['unit']=={'metric tons':'公吨','thousand metric tons':'千公吨'}[r['Unit']]
  note='USGS MCS 2026。原表 '+r['Section']+' / '+r['Statistics_detail']+'。原值 '+v+'。'+r['Notes']+' '+r['Other notes']
  groups[id]['values'].append([iso,int(r['Year']),value,note])
 return list(groups.values()),audit

def run(site):
 incoming,audit=extract(site);path=PROJECT_ROOT/'data/curated/strength-extra.json';data=json.loads(path.read_text('utf8'));ids={m['id'] for m in incoming}
 path.write_text(json.dumps([m for m in data if m['id'] not in ids]+incoming,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 ep=PROJECT_ROOT/'data/curated/strength-extensions.json';ex=json.loads(ep.read_text('utf8'));ex=[r for r in ex if r[1] not in ids]+[[m['domain'],m['id'],m['label']] for m in incoming];ep.write_text(json.dumps(ex,ensure_ascii=False,indent=2),encoding='utf8')
 (WORKSPACE_ROOT / 'research/round7/usgs-import-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf8')
 raw=(WORKSPACE_ROOT / 'research/round7/commodities-retry.csv');(WORKSPACE_ROOT / 'research/round7/commodities-retry.meta.json').write_text(json.dumps(dict(url=incoming[0]['doc'],sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),date='2026-12-14',status=200)))
 print('USGS',len(incoming),'metrics',sum(len(m['values']) for m in incoming),'observations')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('site',type=Path);run(p.parse_args().site)
