"""Audited map topic adoption and offline expansion. Raw snapshots never enter the site."""
import csv
import hashlib
import io
import json
import math
import re
import sqlite3
import zipfile
from collections import Counter
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from ..common.paths import ROOT
from . import map_topics_v13
from .map_vectors import geometry_info

CONFIG = ROOT / 'config/map-topics.json'
INPUT = ROOT / 'data/curated/map-topics.json'
STATES = set('AL AK AZ AR CA CO CT DE DC FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV '
             'NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY'.split())
REGIONS = dict(PR='PRI', GU='GUM', VI='VIR', MP='MNP', AS='ASM', FM='FSM')
LICENSES = dict(water='Public Domain US', mines='Public Domain US', banks='Public Domain US',
                refining='Public Domain US', crops='PDL1.0', climate='e-Stat · Government Standard Terms of Use 2.0', forest='e-Stat · Government Standard Terms of Use 2.0',
                income='e-Stat · Government Standard Terms of Use 2.0', deposits='e-Stat · Government Standard Terms of Use 2.0', defence='Eurostat reuse',
                reserve='facts_only', academies='facts_only',
                **{k: s['license'] for k, s in map_topics_v13.SOURCES.items()})


def region(state):
    return 'USA' if state in STATES else REGIONS[state]


def adopt(site, evidence, output):
    """Explicit re-adoption only. Inputs are the verified v11 base and the documented snapshots."""
    import openpyxl
    from shapely.geometry import shape, mapping, Point
    from shapely.prepared import prep

    config = json.loads(CONFIG.read_bytes())
    sources = config['sources']
    for key, src in sources.items():
        for filename, digest in src.get('files', {}).items():
            if hashlib.sha256((evidence / filename).read_bytes()).hexdigest() != digest:
                raise ValueError('Evidence mismatch: ' + key)
    records = []

    def add(src, key, host, name, props, **extra):
        records.append(dict(source=src, key=str(key), host=host, name=name, attributes=props, **extra))

    # A loose geographic sanity check detects sign and field errors. Never snap to the polygon.
    borders = json.loads((site / 'country_map.geojson').read_bytes())
    masks = {f['properties']['entity']: prep(shape(f['geometry']).buffer(.15)) for f in borders['features']
             if f['properties']['entity'] in {'USA', *REGIONS.values()}}

    def position(host, x, y, props):
        if not x or not y:
            props['位置复核'] = '坐标不全'
            return None
        xy = [float(x), float(y)]
        if not masks[host].covers(Point(xy)):
            props['位置复核'] = '与所在地区明显不符，未采用'
            return None
        return xy

    with zipfile.ZipFile(evidence / 'mines') as z:
        with io.TextIOWrapper(z.open('Mines.txt'), encoding='latin-1') as f:
            for r in csv.DictReader(f, delimiter='|'):
                if (r['CURRENT_MINE_STATUS'] != 'Active' or r['PORTABLE_OPERATION'] != 'N'
                        or r['CURRENT_MINE_TYPE'] not in {'Surface', 'Underground'}):
                    continue
                host = region(r['STATE'])
                props = dict(州=r['STATE'], 矿种原分类=r['PRIMARY_SIC'], 类型=r['CURRENT_MINE_TYPE'],
                             记录状态起始日=datetime.strptime(r['CURRENT_STATUS_DT'], '%m/%d/%Y').date().isoformat())
                add('mines', r['MINE_ID'], host, r['CURRENT_MINE_NAME'], props,
                    xy=position(host, r['LONGITUDE'], r['LATITUDE'], props))
    banks = json.loads((evidence / 'fdic').read_bytes())
    if len(banks['data']) != banks['meta']['total']:
        raise ValueError('Truncated bank snapshot')
    for item in banks['data']:
        r = item['data']
        host = region(r['STALP'])
        props = dict(州=r['STALP'], 城市=r['CITY'])
        add('banks', r['CERT'], host, r['NAME'], props,
            xy=position(host, r['LONGITUDE'], r['LATITUDE'], props))
    workbook = openpyxl.load_workbook(io.BytesIO((evidence / 'ref').read_bytes()), read_only=True, data_only=True)
    sites = {}
    for n, r in enumerate(workbook['refcap26'].values, 1):
        if n == 1:
            continue
        site_id = (r[3], r[5], r[6])
        sites.setdefault(site_id, (f'refcap26!D{n}:G{n}', None))
        if r[8:10] == ('TOTAL OPERABLE CAPACITY', 'Atmospheric Crude Distillation Capacity (barrels per calendar day)'):
            if sites[site_id][1] is not None:
                raise ValueError('Duplicate distillation capacity')
            sites[site_id] = (f'refcap26!K{n}', r[10])
    for (company, state, city), (locator, value) in sites.items():
        key = hashlib.sha256('|'.join([company, state, city]).encode()).hexdigest()[:24]
        props = dict(州=state, 城市=city, locator=locator)
        if value is None:
            props['缺失'] = '原表无该厂常压蒸馏可运行能力行，不计为零。'
        add('refining', key, 'USA', f'{company} · {city}', props, value=value)
    workbook.close()

    ids = set()
    for n in range(4):
        page = json.loads((evidence / f'water{n}.json').read_bytes())
        for feature in page['features']:
            r = feature['properties']
            ids.add(r['KEY_ID'])
            if r['NON_US'] != ' ' or r['STATE'] in {'XX', 'UM'}:
                continue
            geometry = feature['geometry']
            if geometry:
                simplified = shape(geometry).simplify(.0003)
                geometry = json.loads(json.dumps(mapping(simplified)), parse_float=lambda x: round(float(x), 6))
            add('water', r['KEY_ID'], region(r['STATE']), (r['LINKNAME'] or '').strip() or r['KEY_ID'],
                dict(州=r['STATE'], 水系=r['RIVERNAME'], LINKTYPE=r['LINKTYPE'], DATE_MOD=r['DATE_MOD']),
                geometry=geometry)
    if len(ids) != 6859:
        raise ValueError('Incomplete waterway pages')

    with closing(sqlite3.connect((site / 'atlas.sqlite').resolve().as_uri() + '?mode=ro', uri=True)) as db:
        q = db.execute
        for key in ('crops', 'climate', 'forest', 'income', 'deposits'):
            src = sources[key]
            url, digest = q('SELECT url,sha256 FROM jp_source WHERE id=?', (src['table'],)).fetchone()
            if (url, digest) != (src['url'], src['sha256']):
                raise ValueError('Changed Japanese source: ' + key)
            for code, zh, crops in q('SELECT code,zh,cropsHa2024 FROM jp_pref ORDER BY code'):
                props = {}
                if key == 'crops':
                    props['locator'] = 'C' + str(10 + int(code[-2:]))
                    value = crops
                else:
                    for label, indicator in src['indicators'].items():
                        year, value, flag, cell = q("""SELECT year,value,flag,cell FROM jp_regional_values
                            WHERE level='pref' AND id=? AND indicator=? AND source=?""",
                            (code[-2:], indicator, src['table'])).fetchone()
                        if year != src['date'] or flag:
                            raise ValueError('Review period or status: ' + indicator)
                        props[label] = value
                        props[indicator] = cell
                    value = None
                add(key, code, 'JPN', zh + ' · ' + src['category'], props, value=value)
        src = sources['defence']
        if q("SELECT url,sha256 FROM source WHERE id='ESTAT.COFOG2'").fetchone() != (src['url'], src['sha256']):
            raise ValueError('Changed defence expenditure source')
        for code, zh in q('SELECT id,zh FROM entity ORDER BY id'):
            series = list(q("""SELECT year,value,flag FROM observation LEFT JOIN observation_status
                USING(entity,metric,year) WHERE entity=? AND metric='ESTAT.COFOG2' ORDER BY year""", (code,)))
            if series:
                add('defence', code, code, zh + ' · 一般政府国防支出占 GDP',
                    dict(指标='ESTAT.COFOG2', 单位='%', 年度值与原标记=series, 口径='政府职能分类，不等于国防预算'))
    result = dict(records=sorted(records, key=lambda r: (r['source'], r['key'])),
                  counts=Counter(r['source'] for r in records),
                  hashes={k: s['sha256'] for k, s in sources.items()})
    output.write_bytes(json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                                 allow_nan=False).encode())


def check_sources(data, sources):
    if any(sources.get(k) != s for k, s in map_topics_v13.SOURCES.items()):
        raise ValueError('Regional or trade source changed')
    if set(sources) != set(LICENSES) or data['hashes'] != {k: s['sha256'] for k, s in sources.items()}:
        raise ValueError('Topic sources changed')
    actual = Counter(r['source'] for r in data['records'])
    if actual != data['counts'] or set(actual) != set(sources) - {'reserve', 'academies'}:
        raise ValueError('Topic coverage mismatch')
    for key, src in sources.items():
        if (src['license'] != LICENSES[key] or not src['url'].startswith('https://')
                or not src['license_url'].startswith('https://') or not re.fullmatch('[0-9a-f]{64}', src['sha256'])):
            raise ValueError('Unreviewed topic source: ' + key)
        files = src.get('files', {})
        if files:
            hashes = [files[name] for name in sorted(files)]
            digest = hashes[0] if len(hashes) == 1 else hashlib.sha256(''.join(hashes).encode()).hexdigest()
            if src['sha256'] != digest:
                raise ValueError('Topic file hash mismatch: ' + key)
        date.fromisoformat(src['retrieved'])
        if src['date']:
            date.fromisoformat(src['date'] + ('-01-01' if len(src['date']) == 4 else ''))


def tag_institutions(organizations, sources):
    """Only enrich reviewed ROR records. Keep their original categories, IDs and coordinates."""
    by_name = {}
    for obj in organizations:
        if obj['id'].startswith('ror:'):
            by_name.setdefault(obj['name'], []).append(obj)
    for key in ('reserve', 'academies'):
        src = sources[key]
        for name in src['names']:
            matches = by_name.get(name, [])
            if len(matches) != 1:
                raise ValueError('Recheck institution identity: ' + name)
            obj = matches[0]
            if obj['id'] != src['ror_ids'][name] or obj['country'] != 'USA':
                raise ValueError('Institution ID mismatch: ' + name)
            obj['properties']['topic_tags'] = dict(label=src['label'], source=src['title'], url=src['url'],
                sha256=src['sha256'], retrieved=src['retrieved'], license=src['license'])


def expand_topics(data, sources, entities, districts, admin_source):
    check_sources(data, sources)
    by_code = {o['properties']['code']: o for o in districts}
    seen = set()
    for r in data['records']:
        key, local, host = r['source'], r['key'], r['host']
        source = sources[key]
        identity = f'topic:{key}:{local}'
        if (identity in seen or not re.fullmatch(r'[\w-]+', local, re.ASCII)
                or not r['name'].strip() or host not in entities):
            raise ValueError('Invalid topic identity: ' + identity)
        seen.add(identity)
        props = dict(r['attributes'], source_id='topic:' + key, source_record_id=local,
                     source_sha256=source['sha256'], license=source['license'], license_url=source['license_url'],
                     version=source['version'], retrieved=source['retrieved'])
        obj = dict(id=identity, name=r['name'], category=source['category'], country=host,
                   coordinates=None, precision=source['precision'], source=source['title'],
                   source_url=source['url'], date=source['date'], properties=props)
        if source.get('status'):
            obj['status'] = source['status']
        if '州' in props and key != 'refining' and region(props['州']) != host:
            raise ValueError('Topic region mismatch')
        if 'table' in source:
            area = by_code[local]
            if area['country'] != host or host != 'JPN':
                raise ValueError('District join mismatch: ' + identity)
            props.update(district_id=area['id'], geometry_source=admin_source)
            obj.update({k: area[k] for k in ('geometry', 'coordinates', 'bounds')})
        elif key == 'water':
            if r['geometry']:
                xy, bounds = geometry_info(r['geometry'], 'LineString')
                obj.update(geometry=r['geometry'], coordinates=xy, bounds=bounds)
        elif key in ('mines', 'banks'):
            xy = r['xy']
            if xy is None:
                if not props.get('位置复核'):
                    raise ValueError('Missing coordinate review')
            elif (len(xy) != 2 or not all(type(v) in (float, int) and math.isfinite(v) for v in xy)
                  or abs(xy[0]) > 180 or abs(xy[1]) > 90):
                raise ValueError('Invalid topic position: ' + identity)
            obj['coordinates'] = xy
        elif key == 'defence':
            if host != local or not props['年度值与原标记'] or props['单位'] != '%':
                raise ValueError('Invalid national series')
        elif key in map_topics_v13.SOURCES:
            map_topics_v13.validate(r, entities)
        elif key != 'refining' or host != 'USA':
            raise ValueError('Invalid refinery scope')
        if obj['coordinates'] is None and key in ('mines', 'banks', 'water'):
            obj['precision'] = '无可用坐标。' + obj['precision']
        if key == 'refining' and r['value'] is None and props.get('缺失'):
            yield obj
            continue
        if source.get('measure'):
            value = r['value']
            if type(value) not in (float, int) or not math.isfinite(value) or value < 0:
                raise ValueError('Invalid measurement: ' + identity)
            obj['observations'] = [dict(key=source['measure'], value=value, unit=source['unit'],
                date=source['date'], source=dict(id=props['source_id'], url=source['url']),
                notes='整条记录的数值，不根据相交面积分摊。')]
        yield obj


def load_topics():
    config = json.loads(CONFIG.read_bytes())
    if config['version'] != 1:
        raise ValueError('Unsupported topic version')
    from copy import deepcopy
    return json.loads(INPUT.read_bytes()), config['sources'] | deepcopy(map_topics_v13.SOURCES)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Replay topic adoption from audited local snapshots')
    for argument in ('site', 'evidence', 'output'):
        parser.add_argument(argument, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a fresh output file')
    adopt(args.site, args.evidence, args.output)

