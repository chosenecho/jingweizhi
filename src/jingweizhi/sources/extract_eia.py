"""Extract canonical EIA annual country production series. No unit conversions or filling."""
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import json,zipfile,hashlib,math,csv
from pathlib import Path
from src.jingweizhi.indicators.build import parse
import argparse

def main():
 p = argparse.ArgumentParser()
 p.add_argument('site', type=Path)
 a = p.parse_args()
 root = PROJECT_ROOT
 raw = root / 'research/round5/eia_bulk.raw'
 meta = json.loads(raw.with_suffix('.meta.json').read_text('utf8'))
 assert hashlib.sha256(raw.read_bytes()).hexdigest() == meta['sha256']
 world = parse(a.site / 'nations.js')
 allowed = set(world['ent'])
 defs = {'57': ('EIA.OIL.PROD', '原油产量（含租赁凝析油）', '千桶/日', 'TBPD', 'thousand barrels per day', '原油及租赁凝析油，不含天然气厂液体及其他液体。年度日均量。'), '26': ('EIA.GAS.PROD', '干天然气产量', '十亿立方米', 'BCM', 'billion cubic meters', '干天然气产量，区别于毛产气、再注入、放空及燃烧量。'), '7': ('EIA.COAL.PROD', '煤炭产量', '千公吨', 'MT', '1000 metric tons', '煤炭总产量，原单位为1000 metric tons，不是百万吨。')}
 values = {k: [] for k in defs}
 seen = set()
 series = []
 for line in zipfile.ZipFile(raw).open('INTL.txt'):
  d=json.loads(line);sid=d.get('series_id','');parts=sid.split('-')
  if len(parts)!=4 or parts[0].replace('INTL.','') not in defs:continue
  key=parts[0].replace('INTL.','');spec=defs[key];iso=d.get('geography')
  if parts[1]!='1' or parts[2]!=iso or iso not in allowed or parts[3]!=spec[3]+'.A':continue
  assert d['units']==spec[4] and d['copyright']=='None' and d['f']=='A'
  for y,v in d['data']:
   if not y.isdigit() or not 2021<=int(y)<=2025 or not isinstance(v,(int,float)):continue
   assert math.isfinite(v) and v>=0 and (key,iso,y) not in seen;seen.add((key,iso,y))
   note='EIA年度序列 '+sid+'，更新于 '+d['last_updated']+'。原表数值，可能含估计及修订，未提供逐值状态。'
   values[key].append([iso,int(y),v,note])
  series.append({k:d[k] for k in ['series_id','name','geography','units','last_updated','copyright']})
 extra_path = root / 'data/curated/strength-extra.json'
 extra = json.loads(extra_path.read_text('utf8'))
 extra = [m for m in extra if not m['id'].startswith('EIA.')]
 for key,(id,label,unit,suffix,enunit,desc) in defs.items():
  vs=values[key];assert vs
  extra.append(dict(id=id,domain=5,label=label,unit=unit,en=label,release='2026-12-14获取，序列更新日随观测保留',source='EIA',description=desc+' 仅选2021—2025年年度国家及地区规范序列，排除区域汇总、预测及WP别名重复。原表零值照录，缺失不补零。',provider='U.S. Energy Information Administration, International Energy Statistics',terms='Public Domain',terms_url='https://www.eia.gov/about/copyrights_reuse.php',url=meta['url'],sha=meta['sha256'],file='INTL.zip',doc='https://www.eia.gov/international/data/world',doc_sha=None,values=vs))
  print(id,len(vs),len({v[0] for v in vs}))
 extra_path.write_text(json.dumps(extra, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
 (root / 'research/round5/eia-series.json').write_text(json.dumps(series, ensure_ascii=False, indent=2), encoding='utf8')

if __name__ == '__main__':
 main()
