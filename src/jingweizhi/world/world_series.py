"""Open WDI series acquisition, preserving licensing and empty-series diagnostics."""
from src.jingweizhi.common.paths import ROOT as WORKSPACE_ROOT
from src.jingweizhi.sources.acquire import *
from collections import Counter
import csv
def specs():
 return {k:(int(n),zh,u) for n,k,zh,u in [s.split() for s in (WORKSPACE_ROOT / 'indicators.tsv').read_text(encoding='utf-8-sig').splitlines() if s.strip()]}
def ref(code):return 'wbmeta-'+code.lower()
def vals(code):return 'wbdata-'+code.lower()
def fields(code):
 file=ROOT/ref(code)
 if not file.exists():return {}
 if file.read_bytes().lstrip().startswith(b'<?xml'):return {}
 j=json.loads(file.read_bytes())
 if not isinstance(j,dict) or not j.get('source'):return {}
 item=j['source'][0]['concept'][0]['variable'][0]
 assert item['id']==code
 return {m['id']:m['value'] for m in item['metatype']}
def fetch():
 codes=specs()
 m=batch({ref(k):'https://api.worldbank.org/v2/sources/2/series/'+k+'/metadata?format=json' for k in codes},4,False)
 print(Counter(fields(k).get('License_Type') for k in codes),flush=True)
 batch({vals(k):'https://api.worldbank.org/v2/country/all/indicator/'+k+'?format=json&date=2021:2025&source=2&per_page=3000' for k in codes if fields(k).get('License_Type') in ('CC BY-4.0','CC BY 4.0','CC0')},4,False)
if __name__=='__main__':fetch()
