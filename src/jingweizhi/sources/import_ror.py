"""Import active ROR organizations, keeping organization and facility concepts separate."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import argparse,csv,json,zipfile,hashlib,collections
from pathlib import Path
from src.jingweizhi.indicators.build import parse

def run(site):
 p=(WORKSPACE_ROOT / 'research/round6');raw=p/'ror.raw';meta=json.loads((p/'ror.meta.json').read_text('utf8'));record=json.loads((p/'ror_record.raw').read_text('utf8'))
 assert record['metadata']['license']['id']=='cc-zero'
 assert hashlib.sha256(raw.read_bytes()).hexdigest()==meta['sha256']
 z=zipfile.ZipFile(raw);items=json.loads(z.read(next(n for n in z.namelist() if n.endswith('.json'))))
 world=parse(site/'nations.js');iso={r['ISO3166-1-Alpha-2']:r['ISO3166-1-Alpha-3'] for r in csv.DictReader((WORKSPACE_ROOT / 'research/expansion/iso.raw').open(encoding='utf-8-sig'))}
 source=PROJECT_ROOT/'data/curated/directory-source.json';d=json.loads(source.read_text('utf8'));d['records']=[r for r in d['records'] if r['source']!='ror']
 d['sources']['ror']=dict(title='ROR 科研组织注册表',url='https://doi.org/10.5281/zenodo.24378467',sha256=meta['sha256'],retrieved='2026-12-14',date='v2.16 · 2026-11-19',license='CC0 1.0，https://creativecommons.org/publicdomain/zero/1.0/',note='仅选active状态科研相关组织，按ROR组织ID去重。组织包含大学、政府研究组织、科研设施、公司等，不等于实验室或独立设施。多地点组织保留全部国家及城市说明，主所在地仅取首个已收录地点，不作为国别科研机构总数或实力排名。未展示坐标。')
 omitted=collections.Counter();types={'education':'教育','government':'政府','facility':'设施','company':'企业','nonprofit':'非营利','healthcare':'医疗','archive':'档案','funder':'资助','other':'其他'}
 for r in items:
  if r['status']!='active':continue
  locations=[(iso.get(a['geonames_details'].get('country_code')),a['geonames_details'].get('name','')) for a in r['locations']]
  allowed=[a for a in locations if a[0] in world['ent']]
  if not allowed:omitted['no_enrolled_location']+=1;continue
  name=next((n['value'] for n in r['names'] if 'ror_display' in n['types']),None);assert name
  host,city=allowed[0];kind='科研组织'
  detail='ROR注册组织 · '+ '、'.join(types[t] for t in r['types'])+' · active为注册表状态，非独立运营核查'
  if len(locations)>1:detail+=' · 多地点 '+ '、'.join((c or '未映射')+' '+n for c,n in locations)
  d['records'].append(dict(id='ror:'+r['id'].rsplit('/',1)[-1],category=kind,name=name,host=host,region=city or '国家尺度',user=None,arrangement=detail,source='ror',source_url=r['id']))
 source.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 count=sum(r['source']=='ror' for r in d['records']);print('ROR imported',count,'organizations',omitted)
 (p/'ror-import-summary.json').write_text(json.dumps(dict(imported=count,omitted=dict(omitted)),indent=2),encoding='utf8')
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('site',type=Path);run(a.parse_args().site)
