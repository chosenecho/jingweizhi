"""Generate and verify facility catalogue. Does not fetch data during builds."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
import json,csv,collections,tempfile
from pathlib import Path
from ..indicators.build import parse
from ..common.paths import ROOT
SOURCE=ROOT/'data/curated/directory-source.json'
FILES=['directory-index.js','directory-data.js','directory-summary.js','directory-records.csv','directory-coverage.csv']
def build(root):
 root=Path(root);d=json.loads(SOURCE.read_text('utf8'));world=parse(root/'nations.js');seen=set()
 from ..sources.official import extend
 extend(d,world['ent'])
 for r in d['records']:
  assert r['id'] not in seen;seen.add(r['id'])
  assert r['host'] in world['ent'] and (r['user'] is None or r['user'] in world['ent'])
  assert r['source'] in d['sources'] and r['source_url'].startswith('https://')
  assert r['name'] and r['category'] and r['arrangement']
 supplement=json.loads(SOURCE.with_name('directory-supplement.json').read_text('utf8'))
 d['supplement']=supplement
 summary={id:{'host':{},'user':{},'related':{}} for id in world['ent']}
 rows=[(r['category'],r['host'],r['user']) for r in d['records']]+[(r[0],r[2],r[7] if len(r)>7 else None) for r in supplement]
 for category,host,user in rows:
  for id,relation in [(host,'host'),(user,'user')]:
   if id:
    assert id in summary
    group=summary[id][relation];group[category]=group.get(category,0)+1
  for id in {host,user}-{None}:
   group=summary[id]['related'];group[category]=group.get(category,0)+1
 (root/'directory-summary.js').write_text('const DIRECTORY_SUMMARY='+json.dumps(summary,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
 (root/'directory-data.js').write_text('const DIRECTORY_DATA='+json.dumps(d,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
 # Country shards preserve record order through the original position index.
 shards={}
 for position,r in enumerate(d['records']):
  shards.setdefault(r['host'],[]).append([position,r])
 index=dict(sources=d['sources'],supplement=supplement,categories=list(dict.fromkeys([r['category'] for r in d['records']]+[r[0] for r in supplement])),chunks=[])
 for host,records in sorted(shards.items()):
  name='directory-country-'+host+'.js'
  (root/name).write_text('globalThis.DIRECTORY_CHUNKS['+json.dumps(host)+']='+json.dumps(records,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
  index['chunks'].append(dict(key=host,file=name,count=len(records),countries=sorted({i for _,r in records for i in (r['host'],r['user']) if i}),sources=sorted({r['source'] for _,r in records})))
 (root/'directory-index.js').write_text('const DIRECTORY_INDEX='+json.dumps(index,ensure_ascii=False,separators=(',',':'))+';',encoding='utf8')
 with (root/'directory-records.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['ID','类别','名称','所在国代码','地区','使用国代码','用途或关系','来源','原文链接','版本','范围限制','许可','源文件SHA256'])
  for r in d['records']:
   s=d['sources'][r['source']];w.writerow([r['id'],r['category'],r['name'],r['host'],r['region'],r['user'],r['arrangement'],s['title'],r['source_url'],s['date'],s['note'],s['license'],s['sha256']])
 counts=collections.Counter((r['host'],r['category']) for r in d['records']);categories=sorted(set(r['category'] for r in d['records']))
 with (root/'directory-coverage.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['实体代码','名称',*categories,'覆盖说明'])
  for id in sorted(world['ent']):w.writerow([id,world['ent'][id][0],*[counts[id,c] for c in categories],'数量为批量源收录记录，不是总量，零表示未收录'])
 return d
def validate(root):
 import shutil
 root=Path(root)
 with tempfile.TemporaryDirectory() as td:
  dest=Path(td);shutil.copyfile(root/'nations.js',dest/'nations.js');build(dest)
  for name in FILES+sorted(p.name for p in dest.glob('directory-country-*.js')):assert (dest/name).read_bytes()==(root/name).read_bytes(),name+' is stale' 
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('root',type=Path,nargs='?',default=(WORKSPACE_ROOT / 'atlas'));p.add_argument('--check',action='store_true');a=p.parse_args()
 if a.check:validate(a.root)
 else:print('Directory records',len(build(a.root)['records']))
