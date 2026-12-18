"""Export the reviewed 2024 WDI permanent-cropland comparison sample."""
import csv
import hashlib
import io
import json
import math
import re
import zipfile
from pathlib import Path
from ..common.paths import ROOT
from ..indicators.build import COUNTRIES

INPUT = ROOT / 'data/curated/pilot-cropland.json'
OUTPUT = 'pilot-cropland.csv'
FIELDS = ['iso3', 'name', 'year', 'indicator', 'value', 'unit', 'flag', 'status',
          'source', 'source_url', 'license', 'license_url', 'source_sha256',
          'citation', 'definition', 'changes', 'scope']


def build(output, source=INPUT):
    data = json.loads(Path(source).read_text(encoding='utf-8-sig'))
    meta = data['source']
    if (data.get('schema_version') != 1 or meta.get('indicator') != 'AG.LND.CROP.ZS'
            or meta.get('year') != 2024 or meta.get('unit') != '% of land area'
            or meta.get('license') != 'CC BY 4.0'):
        raise ValueError('Invalid cropland scope or license')
    if (not re.fullmatch(r'[0-9a-f]{64}', meta.get('source_sha256', ''))
            or any(not meta.get(k) for k in ('citation', 'definition', 'changes', 'scope',
                                             'organization', 'source_url', 'license_url'))):
        raise ValueError('Incomplete cropland provenance')
    archive_name, member = meta['local_file'].split('!/', 1)
    archive = ROOT / archive_name
    with archive.open('rb') as raw:
        if hashlib.file_digest(raw, 'sha256').hexdigest() != meta['source_sha256']:
            raise ValueError('Cropland source checksum mismatch')
    with zipfile.ZipFile(archive) as z:
        rows = list(csv.reader(io.StringIO(z.read(member).decode('utf-8-sig'))))
    if rows[4][:4] != ['Country Name', 'Country Code', 'Indicator Name', 'Indicator Code']:
        raise ValueError('Unexpected WDI header')
    index = rows[4].index('2024')
    selected = {}
    for row in rows[5:]:
        if not row:
            continue
        if row[3] != meta['indicator']:
            raise ValueError('Wrong WDI indicator')
        if row[1] in COUNTRIES:
            if row[1] in selected:
                raise ValueError('Duplicate WDI entity')
            selected[row[1]] = row
    expected = []
    for code in sorted(COUNTRIES):
        row = selected.get(code)
        value = row[index] if row else ''
        if value and (not math.isfinite(float(value)) or not 0 <= float(value) <= 100):
            raise ValueError('Invalid cropland percentage')
        expected.append(dict(iso3=code, name=row[0] if row else '', value=value,
                             flag=None, status=('observed' if value else 'missing')
                             if row else 'entity_absent'))
    if data.get('observations') != expected:
        raise ValueError('Curated cropland observations differ from source')
    records = []
    for row in expected:
        record = dict(row, year=2024, indicator=meta['indicator'], unit=meta['unit'],
                      source=meta['organization'])
        record.update({k: meta[k] for k in ('source_url', 'license', 'license_url',
                                            'source_sha256', 'citation', 'definition',
                                            'changes', 'scope')})
        records.append(record)
    with (Path(output) / OUTPUT).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(records)
    return len(records)
