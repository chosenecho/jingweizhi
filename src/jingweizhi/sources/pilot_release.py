"""Validate and export the reviewed Ember monthly sample."""
import csv
import json
import math
import re
from pathlib import Path
from ..common.paths import ROOT

INPUT = ROOT / 'data/curated/pilot-ember-monthly.json'
OUTPUT = 'pilot-ember-monthly.csv'

def build(output, source=INPUT):
    data = json.loads(Path(source).read_text(encoding='utf-8-sig'))
    meta = data['source']
    if data.get('schema_version') != 1 or meta.get('organization') != 'Ember' or meta.get('license') != 'CC BY 4.0':
        raise ValueError('Invalid Ember dataset metadata')
    if meta.get('url') != 'https://ember-energy.org/data/monthly-electricity-data/' or meta.get('license_url') != 'https://creativecommons.org/licenses/by/4.0/':
        raise ValueError('Invalid Ember source or license URL')
    if not re.fullmatch(r'[0-9a-f]{64}', meta.get('sha256','')) or not meta.get('changes'):
        raise ValueError('Missing source checksum or modification notice')
    seen=set()
    for row in data['observations']:
        date=row['date']
        if row['entity'] != 'FRA' or not re.fullmatch(r'202[0-2]-(0[1-9]|1[0-2])-01',date): raise ValueError('Invalid sample scope')
        if date in seen or row['unit'] != 'TWh' or row['electricity_source'] != 'Total generation' or row['aggregated'] != 'True': raise ValueError('Invalid sample dimensions')
        seen.add(date)
        if not math.isfinite(float(row['value'])): raise ValueError('Invalid value')
    if len(seen)!=36: raise ValueError('Incomplete monthly sample')
    p=Path(output)/OUTPUT
    fields=['entity','date','value','unit','electricity_source','aggregated','source','source_url','license','license_url','source_sha256','source_version','changes']
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in sorted(data['observations'],key=lambda r:r['date']):
            w.writerow({**row,'source':'Ember, Monthly Electricity Data','source_url':meta['url'],'license':meta['license'],'license_url':meta['license_url'],'source_sha256':meta['sha256'],'source_version':meta['version'],'changes':meta['changes']})
    return len(seen)
