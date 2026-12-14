"""Offline checks against the curated extraction and source registry. Standard library only."""
import copy
import json
import math
import re
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
YEARS = [str(y) for y in range(2021, 2026)]


def load(name):
    return json.loads((ROOT / name).read_text(encoding='utf-8-sig'))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(doc):
    values = load('values.json')
    registry = {s['id']: s for s in load('sources.json')}
    mapping = load('series_map.json')
    require(doc['id'] == 'KAZ', 'Country code')
    sources = {s['id']: s for s in doc['sources']}
    require(len(sources) == len(doc['sources']), 'Duplicate source')
    for sid, source in sources.items():
        u = urlsplit(source['url'])
        require(u.scheme == 'https' and bool(u.netloc), f'HTTPS required: {sid}')
        digest = source.get('sha256')
        if digest is not None:
            require(isinstance(digest, str) and re.fullmatch(r'[0-9a-f]{64}', digest) is not None,
                    f'Invalid sha256: {sid}')
        require(all(isinstance(source.get(k),str) and source[k].strip()
                    for k in ('title','org','terms','released')), f'Source metadata: {sid}')
        require(source == registry.get(sid), f'Source registry mismatch: {sid}')
    require([x['domain'] for x in doc['sections']] == list(range(1,16)), 'Domain order')
    rows = {x['name']: x for x in doc['series']}
    require(len(rows) == len(doc['series']) and set(rows) == set(mapping), 'Series inventory mismatch')
    used = set()
    for item in doc['sections'] + doc['cases']:
        require(item['text'] and item['limit'] and item['sources'], 'Empty commentary')
        used.update(item['sources'])
    for name, row in rows.items():
        spec = mapping[name]
        for field in ('domain','unit','source','locator','period','kind'):
            require(row[field] == spec[field], f'{name}: {field} mismatch')
        require(row['domain'] in range(1,16) and row['note'], f'{name}: metadata')
        years = spec.get('years', YEARS)
        require(years in (YEARS, ['2026']), f'{name}: invalid observation years')
        if years == ['2026']:
            require(row['period'] == '1—10月累计' and row['source'] == 'oct',
                    f'{name}: incomplete-year period/source')
        else:
            require(row['period'] == '自然年', f'{name}: annual period')
        expected = dict(zip(years, values[spec['key']]))
        require(len(values[spec['key']]) == len(years) and row['values'] == expected,
                f'{name}: values differ from extraction {spec["key"]}')
        for year, n in row['values'].items():
            require(type(n) in (int,float) and math.isfinite(n), f'{name}: {year} invalid number')
        used.add(row['source'])
    require(used == set(sources), 'Source references mismatch')
    require({r['domain'] for r in rows.values()} == set(range(1,16)), 'Domain series coverage')
    require(rows['移动通信订阅数']['unit'] == '千个订阅', 'Subscription unit')
    require(len([r for r in rows.values() if set(r['values']) == {'2026'}]) == 4,
            'Four observed transport aggregates required')
    # Published rounding permits 0.1 thousand people and 0.1 million USD.
    for year in YEARS:
        v = lambda name: rows[name]['values'][year]
        require(abs(v('年末人口') - v('城市人口') - v('农村人口')) <= 0.100001,
                f'{year}: urban + rural population identity')
        require(abs(v('货物进出口总额') - v('货物出口') - v('货物进口')) <= 0.100001,
                f'{year}: exports + imports identity')
        require(abs(v('自然增长率') - v('出生率') + v('死亡率')) <= 0.010001,
                f'{year}: demographic rate identity')
    return len(sources), len(rows), sum(len(r['values']) for r in rows.values())


if __name__ == '__main__':
    doc = load('profile.json')
    counts = check(doc)
    # Prove that numerical and unsigned-source URL corruption are rejected.
    for mutation in ('value','url','sha','period'):
        bad = copy.deepcopy(doc)
        if mutation == 'value':
            bad['series'][0]['values']['2021'] += 1
        elif mutation == 'url':
            next(s for s in bad['sources'] if s['sha256'] is None)['url'] = 'http://example.com'
        elif mutation == 'sha':
            bad['sources'][0]['sha256'] = ''
        else:
            next(r for r in bad['series'] if '2026' in r['values'])['period'] = '自然年'
        try:
            check(bad)
        except ValueError:
            pass
        else:
            raise ValueError(f'Mutation escaped verification: {mutation}')
    print('KAZ OK %s sources %s series %s values; 15 identities and 4 rejection tests passed' % counts)
