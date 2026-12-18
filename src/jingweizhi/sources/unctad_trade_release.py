"""Validate and export the reviewed UNCTADstat ICT trade sample."""
import csv
import hashlib
import json
import math
import re
from pathlib import Path
from ..common.paths import ROOT

INPUT = ROOT / 'data/curated/pilot-unctad-trade.json'
OUTPUT = 'pilot-unctad-ict-trade.csv'
FIELDS = ['year','reporter','reporter_label','partner','partner_label','flow','flow_label','category','category_label','value_million_current_usd','value_footnote','value_missing','source','source_url','license','license_url','source_sha256','changes','unit','methodology']

def build(output, source=INPUT):
    data = json.loads(Path(source).read_text(encoding='utf-8-sig'))
    meta = data['source']
    if data.get('schema_version') != 1 or meta.get('organization') != 'UN Trade and Development Data Hub (UNCTADstat)' or meta.get('license') != 'CC BY 3.0 IGO':
        raise ValueError('Invalid UNCTAD metadata or license')
    if meta.get('terms_url') != 'https://unctadstat.unctad.org/EN/About.html#TERMS_OF_USE' or not re.fullmatch(r'[0-9a-f]{64}',meta.get('source_sha256','')) or not re.fullmatch(r'[0-9a-f]{64}',meta.get('local_csv_sha256','')) or not meta.get('changes'):
        raise ValueError('Missing UNCTAD provenance, source checksum, or modifications')
    rows = data['observations']
    keys = set()
    for r in rows:
        if r['reporter'] != '250' or r['reporter_label'] != 'France' or r['partner'] != '0000' or r['partner_label'] != 'World' or r['year'] not in ('2020','2021','2022'):
            raise ValueError('UNCTAD sample outside reviewed scope')
        if r['flow'] not in ('01','02') or r['category'] not in ('ICT00','ICT01','ICT02','ICT03','ICT04','ICT05'):
            raise ValueError('Unexpected UNCTAD trade dimension')
        if r['flow_label'] != {'01':'Imports','02':'Exports'}[r['flow']]: raise ValueError('Flow label mismatch')
        key=(r['year'],r['flow'],r['category'])
        if key in keys: raise ValueError('Duplicate UNCTAD observation')
        keys.add(key)
        val=r['value_million_current_usd']
        if val is not None:
            try: number=float(val)
            except (TypeError,ValueError): raise ValueError('Invalid UNCTAD value')
            if not math.isfinite(number): raise ValueError('Invalid UNCTAD value')
        if val is not None and r['value_missing'] is not None: raise ValueError('Value cannot be numeric and marked missing')
        if val is None and not r['value_missing']: raise ValueError('Missing UNCTAD value requires its status')
    if len(keys) != 36: raise ValueError('Expected complete 2020-2022 France-World sample')
    p=Path(output)/OUTPUT
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader()
        for r in sorted(rows,key=lambda r:(r['year'],r['flow'],r['category'])):
            w.writerow({**r,'source':meta['organization']+' — '+meta['dataset'],'source_url':meta['url'],'license':meta['license'],'license_url':meta['license_url'],'source_sha256':meta['source_sha256'],'changes':meta['changes'],'unit':meta['unit'],'methodology':meta['methodology']})
    return len(keys)
