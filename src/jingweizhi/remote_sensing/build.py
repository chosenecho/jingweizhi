"""Build the offline STAC observation metadata layer."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import argparse,json,tempfile,csv
from pathlib import Path
from ..common.paths import ROOT
SOURCE=ROOT/'data/curated/remote-scenes.json'
CATALOG=ROOT/'data/curated/remote-catalog.json'
MEASUREMENTS=ROOT/'data/curated/remote-estimates.json'
FILES=['remote-sensing-data.js','remote-sensing-estimates.csv','remote-sensing-scenes.csv']
def build(root):
 root=Path(root);legacy=json.loads(SOURCE.read_text('utf8'));assert legacy['schema_version']=='0.1' and legacy['records']
 added=json.loads(CATALOG.read_text('utf8'));assert added['schema_version']=='0.2' and added['records']
 scene_map={r['item_id']:r for r in added['records']}
 for r in legacy['records']:
  assert r['measure_status']=='待影像测量' and r['confidence']=='未评级';assert r['observed_at'] and r['catalog_url'].startswith('https://')
  r['target_bbox']=next(t['bbox'] for t in legacy['targets'] if t['id']==r['id'])
  r['scene_key']=r['id']+':'+r['item_id']
  r['source_group']='legacy'
  assert r['item_id'] not in scene_map
 records=[*legacy['records'],*added['records']]
 keys=[r['scene_key'] for r in records];assert len(set(keys))==len(keys)
 targets={t['id']:t for t in legacy['targets']}
 for t in added['targets']:
  if t['id'] in targets:assert targets[t['id']]==t
  else:targets[t['id']]=t
 d=dict(schema_version='0.3',retrieved_at=max(legacy['retrieved_at'],added['retrieved_at']),api=legacy['api'],collection=legacy['collection'],license_note=added['license_note'],targets=list(targets.values()),records=records,searches=added['searches'],estimates=[])
 pilot=json.loads(SOURCE.with_name('water-pilot.json').read_text('utf8'))
 assert pilot['confidence']=='未校准' and pilot['review_status']=='待人工复核'
 v=pilot['result'];assert v['valid_pixels']+v['excluded_pixels']==v['total_pixels']
 assert v['water_candidate_pixels']<=v['valid_pixels']
 assert abs(v['water_candidate_pixels']*v['pixel_area_m2']/1e6-v['water_candidate_area_km2'])<1e-6
 batch=json.loads(MEASUREMENTS.read_text('utf8'));assert batch['schema_version']=='1.0' and len(batch['estimates'])==3
 estimates=[pilot,*batch['estimates']]
 for e in estimates:
  e.setdefault('category',next((r['category'] for r in records if r['id']==e.get('target_id',e['id'])),''))
  e['name']=e.get('name',next((r['name'] for r in records if r['id']==e.get('target_id',e['id'])),e.get('id')))
  assert e['confidence']=='未校准' and e['review_status']=='待人工复核'
 d['estimates']=estimates
 keys=['id','name','country','observed_at','item_id','method','confidence','review_status','limitation', 'catalog_url','pixel_sha256']
 with (root/FILES[1]).open('w',encoding='utf-8-sig',newline='') as f:
  headers=keys+['target_id','requested_bbox','measured_bbox','crs','scene_cloud_cover_pct','pixel_sha256','quality','result']
  w=csv.writer(f);w.writerow(headers)
  for e in estimates:
   result=e.get('result',{});w.writerow([e.get(k,'') for k in keys]+[e.get('target_id',''),json.dumps(e.get('requested_bbox'),ensure_ascii=False),json.dumps(e.get('measured_bbox'),ensure_ascii=False),e.get('crs',''),e.get('scene_cloud_cover_pct',''),e.get('pixel_sha256',''),json.dumps(e.get('quality',{}),ensure_ascii=False),json.dumps(result,ensure_ascii=False)])
 with (root/'remote-sensing-scenes.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['scene_key','target_id','类别','名称','国家','观测时间','整景云量%','像元分辨率m','设施/查询窗口','整景bbox','测量状态','置信度','STAC元数据','预览图','来源组'])
  for r in records:w.writerow([r.get('scene_key'),r['id'],r['category'],r['name'],r['country'],r['observed_at'],r['cloud_cover_pct'],r.get('gsd_m',10),json.dumps(r.get('target_bbox'),ensure_ascii=False),json.dumps(r['bbox'],ensure_ascii=False),r['measure_status'],r['confidence'],r['catalog_url'],r.get('preview_href'),r.get('source_group','expanded')])
 summary={}
 for r in records:
  group=summary.setdefault(r['country'],{'scenes':0,'estimates':0,'categories':{}});group['scenes']+=1
  group['categories'][r['category']]=group['categories'].get(r['category'],0)+1
 for e in estimates:summary.setdefault(e['country'],{'scenes':0,'estimates':0,'categories':{}})['estimates']+=1
 (root/'remote-sensing-summary.js').write_text('const REMOTE_SENSING_SUMMARY='+json.dumps(summary,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
 (root/FILES[0]).write_text('const REMOTE_SENSING_DATA='+json.dumps(d,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8');return d
def validate(root):
 root=Path(root)
 with tempfile.TemporaryDirectory() as td:
  d=Path(td);build(d)
  for name in FILES+['remote-sensing-summary.js']:assert (d/name).read_bytes()==(root/name).read_bytes(),name+' is stale'
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',type=Path,nargs='?',default=(WORKSPACE_ROOT / 'atlas'));p.add_argument('--check',action='store_true');a=p.parse_args()
 if a.check:validate(a.root)
 else:print('Remote sensing records',len(build(a.root)['records']))
