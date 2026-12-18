"""Validate and export reviewed Ember annual total-generation data."""
import csv
import json
import math
import re
from pathlib import Path
from ..common.paths import ROOT

INPUT = ROOT / 'data/curated/pilot-ember-yearly.json'
OUTPUT = 'pilot-ember-yearly.csv'
SOURCE_URL = 'https://ember-energy.org/data/yearly-electricity-data/'
DOWNLOAD_URL = 'https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_yearly_global.csv'
TERMS_URL = 'https://ember-energy.org/creative-commons/'
LICENSE_URL = 'https://creativecommons.org/licenses/by/4.0/'


def build(output, source=INPUT, entities=None):
    """Export enrolled countries with original numeric strings and dimensions."""
    if entities is None:
        from ..indicators.build import COUNTRIES
        entities = COUNTRIES
    allowed = set(entities)
    if not allowed or allowed & {'CHN', 'HKG', 'MAC', 'TWN'}:
        raise ValueError('Invalid enrolled entity scope')
    data = json.loads(Path(source).read_text(encoding='utf-8-sig'))
    meta = data['source']
    expected = {'organization': 'Ember', 'title': 'Yearly Electricity Data', 'license': 'CC BY 4.0', 'url': SOURCE_URL, 'download_url': DOWNLOAD_URL, 'license_url': LICENSE_URL, 'terms_url': TERMS_URL}
    if data.get('schema_version') != 1 or any(meta.get(k) != v for k, v in expected.items()):
        raise ValueError('Invalid annual source or license metadata')
    if not re.fullmatch(r'[0-9a-f]{64}', meta.get('sha256', '')) or any(not meta.get(k) for k in ['version', 'changes', 'limitations']):
        raise ValueError('Missing checksum, version or modification notice')
    if set(data.get('entities', [])) != allowed or len(data['entities']) != len(allowed):
        raise ValueError('Annual dataset entity scope changed')
    seen = set()
    rows = data['observations']
    for row in rows:
        key = (row['entity'], row['year'])
        if row['entity'] not in allowed or not re.fullmatch(r'[0-9]{4}', row['year']) or not 1985 <= int(row['year']) <= 2025:
            raise ValueError('Invalid annual entity or year')
        dimensions = {'unit': 'TWh', 'electricity_source': 'Total generation', 'aggregated': 'True', 'area_type': 'Country or economy'}
        if key in seen or any(row.get(k) != v for k, v in dimensions.items()):
            raise ValueError('Invalid annual dimensions or duplicate')
        if not isinstance(row['value'], str) or not row['value'] or not math.isfinite(float(row['value'])) or float(row['value']) < 0:
            raise ValueError('Invalid annual generation value')
        seen.add(key)
    if not rows or len(rows) != data.get('observation_count') or set(data.get('missing_entities', [])) != allowed - {r['entity'] for r in rows}:
        raise ValueError('Incomplete annual subset')
    fields = ['entity', 'year', 'value', 'unit', 'electricity_source', 'aggregated', 'area_type', 'source', 'source_url', 'download_url', 'license', 'license_url', 'terms_url', 'source_sha256', 'source_version', 'changes', 'limitations']
    with (Path(output) / OUTPUT).open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in sorted(rows, key=lambda r: (r['entity'], r['year'])):
            writer.writerow({**row, 'source': 'Ember, Yearly Electricity Data', 'source_url': meta['url'], 'download_url': meta['download_url'], 'license': meta['license'], 'license_url': meta['license_url'], 'terms_url': meta['terms_url'], 'source_sha256': meta['sha256'], 'source_version': meta['version'], 'changes': meta['changes'], 'limitations': meta['limitations']})
    return len(rows)
