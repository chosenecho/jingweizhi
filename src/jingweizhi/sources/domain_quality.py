"""Inspect raw encoding fallbacks and enrich a local source catalogue."""
import argparse
import codecs
import hashlib
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'.deps/domain-ingest'))
import duckdb
from .domain_pilot import build, BATCH

SOURCES={
 'population/WPP2024_CSV_files_update.zip':('UN DESA Population Division','WPP 2024 Togo update','https://population.un.org/wpp/','https://population.un.org/wpp/assets/Excel%20Files/1_Indicator%20(Standard)/WPP2024_CSV_files_update.zip','Unresolved for dataset','https://population.un.org/wpp/','1950–2100, estimates and projections','Togo only'),
 'science/innovation-trade/UNCTAD_US_IctGoods.csv.7z':('UN Trade and Development','ICT goods trade','https://unctadstat.unctad.org/EN/About.html','https://unctadstat-api.unctad.org/bulkdownload/US.IctGoods/US_IctGoods','CC BY 3.0 IGO','https://unctadstat.unctad.org/EN/About.html','Annual; inspect data for coverage','Reporter and partner economies'),
 'energy/power-emissions/ember/release_generation_monthly_global.csv':('Ember','Monthly Electricity Data','https://ember-energy.org/data/monthly-electricity-data/','https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_monthly_global.csv','CC BY 4.0','https://ember-energy.org/data/electricity-data-explorer/','Monthly; 1998–2026 according to supplied manifest','Multiple areas; 84 target countries according to supplied manifest'),
}
def encoding_report(stream):
 decoders={enc:codecs.getincrementaldecoder(enc)('strict') for enc in ('utf-8-sig','cp1252')}
 failures={}; total=0; h=hashlib.sha256(); nonascii=0
 while chunk:=stream.read(1024*1024):
  h.update(chunk);nonascii+=sum(b>=128 for b in chunk)
  for enc,decoder in list(decoders.items()):
   try:decoder.decode(chunk)
   except UnicodeDecodeError as e:failures[enc]=total+e.start;del decoders[enc]
  total+=len(chunk)
 for enc,decoder in list(decoders.items()):
  try:decoder.decode(b'',final=True)
  except UnicodeDecodeError:failures[enc]=total
 return {'bytes':total,'sha256':h.hexdigest(),'non_ascii_bytes':nonascii,'utf8_error_offset':failures.get('utf-8-sig'),'cp1252_error_offset':failures.get('cp1252'),'assessment':'UTF-8 invalid' if 'utf-8-sig' in failures else 'UTF-8 decodes; encoding not proven','correct_encoding':'unconfirmed'}

def run(output):
 report=build(output); output=Path(output);cat=sqlite3.connect(output/'catalog.sqlite')
 cat.executescript('''CREATE TABLE dataset_profile(asset_id TEXT PRIMARY KEY,publisher TEXT,title TEXT,source_page TEXT,claimed_download_url TEXT,license TEXT,license_evidence TEXT,time_coverage TEXT,geographic_coverage TEXT,verification TEXT);
 CREATE TABLE encoding_review(item_id TEXT PRIMARY KEY,report_json TEXT);
 CREATE TABLE dataset_coverage(asset_id TEXT,scope TEXT,records INTEGER,time_start TEXT,time_end TEXT,notes TEXT);
 CREATE TABLE source_file_review(asset_id TEXT,member TEXT,sha256 TEXT,encoding TEXT,note TEXT);''')
 for asset,fields in SOURCES.items():
  cat.execute('INSERT INTO dataset_profile VALUES(?,?,?,?,?,?,?,?,?,?)',(asset,*fields,'Official terms page reviewed; original download equivalence not established'))
 cat.executemany('INSERT INTO dataset_coverage VALUES(?,?,?,?,?,?)',[
  ('population/WPP2024_CSV_files_update.zip','TGO medium variant',151,'1950','2100','includes projections; one country update'),
  ('science/innovation-trade/UNCTAD_US_IctGoods.csv.7z','China reporter pilot',8867,'2020','2022','291 partner codes, including aggregates; missing values retained'),
  ('energy/power-emissions/ember/release_generation_monthly_global.csv','France total generation',36,'2020-01','2022-12','chosen published sample; TWh'),
 ])
 cat.executemany('INSERT INTO source_file_review VALUES(?,?,?,?,?)',[
  ('population/WPP2024_CSV_files_update.zip','WPP2024_TotalPopulationBySex_Medium_Update.csv','7d29b91fdee9f126160a511214def3828dc8c012017eedd447fecf18ce2f7ab6','UTF-8 BOM','Complete strict UTF-8 decode'),
  ('science/innovation-trade/UNCTAD_US_IctGoods.csv.7z','US_IctGoods.csv','8d1f1fc59db362ff52fe3b55e548105d9b7c13c3b8744aea3e4cd3965a28f62e','UTF-8','Complete strict UTF-8 decode'),
  ('energy/power-emissions/ember/release_generation_monthly_global.csv',None,'bd3648ef53097f5eb0c0a1e69856826de994c9717ae35d233e24b37ab3115685','UTF-8','Complete strict UTF-8 decode'),
 ])
 raw=duckdb.connect(str(BATCH/'data.duckdb'),read_only=True)
 rows=raw.execute("select id,asset_id,member from item where status='raw_rows_imported' or member like '%WTO_services_annual_dataset.zip!/services_annual_dataset.csv'").fetchall()
 for ident,asset,member in rows:
  path=ROOT/'research/domain-collect'/asset
  if '!/' in member:
   inner=member.split('!/',1)[1]
   with zipfile.ZipFile(path) as z,z.open(inner) as stream: info=encoding_report(stream)
  else:
   with path.open('rb') as stream:info=encoding_report(stream)
  cat.execute('INSERT INTO encoding_review VALUES (?,?)',(ident,json.dumps(info)))
  print(member,info,flush=True)
 cat.commit();cat.close();raw.close()
 report['reviewed_source_profiles']=len(SOURCES);report['encoding_reviews']=len(rows)
 (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 return report

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();run(a.output)
