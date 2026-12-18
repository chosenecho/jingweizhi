"""Standalone UIS release. Never overwrite the World Bank series."""
import hashlib
import json
import math

from ..common.paths import ROOT

CODE = 'UIS.EXPGDP.TOT'
URL = ('https://api.uis.unesco.org/api/public/data/indicators?indicator=EXPGDP.TOT'
       '&geoUnitType=NATIONAL&start=2021&end=2025&footnotes=true&indicatorMetadata=true')
SHA = 'cdb040278e35e682a2f555974b85bd1c38a2744d0c5139cdb2e67533d1ddeecd'
RELEASE = '2026-11-24'
EXTRACTED = '2026-12-15'
TERMS = 'https://databrowser.uis.unesco.org/terms-and-conditions'
CURATED = ROOT / 'data/curated/uis-gerd.json'


def extract(payload, entities):
    """Reproduce the checked subset from the original API response."""
    if hashlib.sha256(payload).hexdigest() != SHA:
        raise ValueError('UIS response hash mismatch')
    source = json.loads(payload)
    meta, = source['indicatorMetadata']
    if (meta['indicatorCode'], meta['lastDataUpdate']) != ('EXPGDP.TOT', '24/11/2026'):
        raise ValueError('Unexpected UIS release')
    values = []
    for record in source['records']:
        if record['indicatorId'] != meta['indicatorCode'] or record['magnitude'] is not None:
            raise ValueError('Unexpected UIS indicator or scaling')
        iso = record['geoUnit']
        if iso not in entities:
            continue
        notes = []
        if record['qualifier']:
            notes.append(record['qualifier'])
        for note in record['footnotes']:
            notes.append('{type} / {subtype}: {value}'.format(**note))
        values.append([iso, record['year'], record['value'], ' · '.join(notes)])
    return dict(id=CODE, source='UNESCO UIS', url=URL, sha=SHA, file='uis-gerd.json',
                release=RELEASE, extracted=EXTRACTED, terms='CC BY-SA 4.0',
                terms_url='https://creativecommons.org/licenses/by-sa/4.0/',
                doc=TERMS, doc_sha='5de3c84e0eaf3ecf30940bedf6f4c9b6f98aef34de538ca9bfa0b2c3d0e48a1c',
                label='研发支出占 GDP 比重 · UIS', en=meta['name'], unit='%', domain=12,
                provider=f'Adapted from UNESCO Institute for Statistics (UIS), {URL}, {EXTRACTED}',
                description='境内研发经费总额占 GDP 比重。按收录范围筛选，中文标注，保留原始精度、限定符和脚注。'
                            '部分记录为估算、暂定或仅覆盖部分部门。与世界银行 WDI 分列，不能互相回填。',
                values=sorted(values))


def load():
    metric = json.loads(CURATED.read_bytes())
    required = dict(id=CODE, source='UNESCO UIS', url=URL, sha=SHA, release=RELEASE,
                    extracted=EXTRACTED, terms='CC BY-SA 4.0', doc=TERMS, unit='%',
                    provider=f'Adapted from UNESCO Institute for Statistics (UIS), {URL}, {EXTRACTED}',
                    terms_url='https://creativecommons.org/licenses/by-sa/4.0/')
    if any(metric.get(k) != v for k, v in required.items()):
        raise ValueError('Unexpected UIS provenance or unit')
    for _, year, value, note in metric['values']:
        if (type(year) is not int or type(value) not in (float, int)
                or not math.isfinite(value) or value < 0 or not isinstance(note, str)):
            raise ValueError('Invalid UIS observation')
    return metric
