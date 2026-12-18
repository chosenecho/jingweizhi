"""Validate and export the corrected WPP 2024 Togo population sample."""
import csv
import hashlib
import io
import json
import math
import re
import zipfile
from pathlib import Path
from ..common.paths import ROOT

INPUT=ROOT/'data/curated/pilot-wpp-togo.json'
OUTPUT='pilot-wpp-togo-population.csv'
FIELDS=['year','location_id','iso3','location','variant','population_thousands','unit','statistical_status','source','source_url','license','license_url','source_sha256','citation','changes','methodology']

def build(output,source=INPUT):
    data=json.loads(Path(source).read_text(encoding='utf-8-sig'));meta=data['source']
    if data.get('schema_version')!=1 or meta.get('license')!='CC BY 3.0 IGO' or meta.get('loc_id')!='768' or meta.get('location')!='Togo' or meta.get('variant')!='Medium':raise ValueError('Invalid WPP scope or license')
    if not re.fullmatch(r'[0-9a-f]{64}',meta.get('source_sha256','')) or not meta.get('citation') or not meta.get('methodology'):raise ValueError('Incomplete WPP provenance')
    local=meta['local_file'].split('!/')[0];archive=ROOT/local
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=meta['source_sha256']:raise ValueError('WPP source checksum mismatch')
    with zipfile.ZipFile(archive) as z:
        member=meta['local_file'].split('!/',1)[1]
        with z.open(member) as raw:
            rows=list(csv.DictReader(io.TextIOWrapper(raw,encoding='utf-8-sig',newline='')))
    if len(rows)!=151:raise ValueError('Expected 151 Togo annual population observations')
    years=set();observations=[]
    if len(data.get('observations',[]))!=151:raise ValueError('Curated WPP sample row count mismatch')
    for r in rows:
        if r['LocID']!='768' or r['ISO3_code']!='TGO' or r['Location']!='Togo' or r['Variant']!='Medium' or r['VarID']!='2':raise ValueError('WPP row outside reviewed scope')
        year=int(r['Time']);status='estimate' if year<=2023 else 'medium_projection'
        value=float(r['PopTotal'])
        expected=data['observations'][year-1950]
        if any(expected.get(k)!=r[k] for k in ('Time','LocID','ISO3_code','Location','Variant','VarID','PopTotal','PopMale','PopFemale')):raise ValueError('Curated WPP observation differs from source CSV')
        if year not in range(1950,2101) or not math.isfinite(value) or value<0 or abs(value-float(r['PopMale'])-float(r['PopFemale']))>0.002:raise ValueError('Invalid WPP year or population value')
        years.add(year);observations.append(dict(year=year,location_id=r['LocID'],iso3=r['ISO3_code'],location=r['Location'],variant=r['Variant'],population_thousands=r['PopTotal'],unit=meta['unit'],statistical_status=status,source=meta['organization']+' — '+meta['dataset'],source_url=meta['data_portal_profile'],license=meta['license'],license_url=meta['license_url'],source_sha256=meta['source_sha256'],citation=meta['citation'],changes=meta['changes'],methodology=meta['methodology']))
    if years!=set(range(1950,2101)):raise ValueError('WPP annual coverage is incomplete')
    p=Path(output)/OUTPUT
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(sorted(observations,key=lambda r:r['year']))
    return len(observations)
