"""Extract Ember annual totals from downloaded release, without filling missing years."""
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import csv,json,hashlib
from pathlib import Path
from src.jingweizhi.indicators.build import parse
import argparse

def main():
 ROOT=PROJECT_ROOT
 raw=ROOT/'research/expansion/ember_gen.raw'
 meta=json.loads(raw.with_suffix('.meta.json').read_text('utf8'))
 assert hashlib.sha256(raw.read_bytes()).hexdigest()==meta['sha256']
 parser = argparse.ArgumentParser()
 parser.add_argument('site', type=Path)
 args = parser.parse_args()
 world=parse(args.site/'nations.js')
 license_raw=ROOT/'research/expansion/ember_openapi.raw'
 license_doc=json.loads(license_raw.read_text('utf8'))
 assert license_doc['info']['license']['name']=='CC-BY-4.0 (data)'
 values = []
 seen = set()
 for r in csv.DictReader(raw.open(encoding='utf-8-sig')):
  if r['Electricity source']!='Total generation' or r['Area type']!='Country or economy':continue
  iso=r['ISO 3 code'];year=int(r['Year'])
  if iso not in world['ent'] or not 2021<=year<=2025 or not r['Generation (TWh)']:continue
  assert (iso,year) not in seen;seen.add((iso,year))
  values.append([iso,year,float(r['Generation (TWh)']),'Ember 年度总发电量，沿用发布方修订值。来源文件未逐值提供估计或暂定状态，不能据此视为最终值。'])
 p = ROOT / 'data/curated/strength-extra.json'
 extra = json.loads(p.read_text('utf8'))
 extra = [m for m in extra if m['id'] != 'EMBER.GEN.TWH']
 extra.append(dict(id='EMBER.GEN.TWH',domain=7,label='发电总量',unit='TWh',en='Total electricity generation',release='2026-12-14 获取快照，源文件未给统一发布日期',source='Ember',description='年度总发电量，不含净进口。保留原表 Total generation 汇总行，不把燃料分类与汇总重复相加。1 TWh = 10亿千瓦时。年份2021—2025，最新年份因国家而异。数据覆盖、来源口径和修订状态以 Ember 方法文件为准，缺失值不补零。',provider='Ember – Yearly Electricity Data (2026)',terms='CC BY-4.0',terms_url='https://creativecommons.org/licenses/by/4.0/',url=meta['url'],sha=meta['sha256'],file='release_generation_yearly_global.csv',doc='https://ember-energy.org/data/yearly-electricity-data/',doc_sha=None,values=values))
 p.write_text(json.dumps(extra,ensure_ascii=False,separators=(',',':')),encoding='utf8')
 print('Ember',len(values),'observations',len({v[0] for v in values}),'entities')

if __name__ == '__main__':
 main()
