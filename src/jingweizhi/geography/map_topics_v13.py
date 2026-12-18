"""Rebuild the regional statistics and trade subset from reviewed local API responses."""
import hashlib
import json
import math
import re
import sqlite3
from collections import defaultdict
from contextlib import closing
from pathlib import Path
from xml.etree import ElementTree

EU = 'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/'
TERMS = 'https://ec.europa.eu/eurostat/help/copyright-notice'
TRADE = 'https://data.imf.org/en/datasets/IMF.STA:IMTS'
NUTS = dict(zip('AT BE BG CH CY CZ DE DK EE EL ES FI FR HR HU IE IS IT LT LU LV ME MK MT NL NO PL PT RO RS SE SI SK TR'.split(),
                'AUT BEL BGR CHE CYP CZE DEU DNK EST GRC ESP FIN FRA HRV HUN IRL ISL ITA LTU LUX LVA MNE MKD MLT NLD NOR POL PRT ROU SRB SWE SVN SVK TUR'.split(), strict=True))
OVERSEAS = {'FRY1': 'GLP', 'FRY2': 'MTQ', 'FRY3': 'GUF', 'FRY4': 'REU', 'FRY5': 'MYT', 'FI20': 'ALA'}
LAND = dict(TOTAL='总面积', U110='农业', U120='林业', U130='渔业和水产养殖', HENVI='高环境影响用途',
            U140='采矿采石', U150='其他第一产业', U210='能源生产', U220='工业和制造',
            U310='交通通信能源配送仓储防护工程', U320='水和废弃物处理', U330='建筑',
            U340='商业金融专业和信息服务', U350='社区服务', U360='文化娱乐休闲', U364='自然保护区',
            U370='居住', U400='闲置和废弃地')
LAND['U340-370'] = '服务和居住'
FLAGS = {'d': '定义有别', 'u': '可靠性低', 'du': '定义有别且可靠性低'}


def regional(filename, digest, category, label, query, updated, **extra):
    return dict(files={filename: digest}, sha256=digest, category=category, title='Eurostat · ' + label,
                url=EU + query, license='Eurostat reuse', license_url=TERMS, version=query.split('?')[0] + ' · ' + updated,
                retrieved='2026-12-15', date=query.split('time=')[1][:4], updated=updated,
                precision='NUTS 2 及同级统计区，无设施坐标。', note='本项目按地区代码摘编并翻译，Eurostat 不对整理结果负责。空值不计零。', **extra)


SOURCES = {
    'technology': regional('technology', '920af4d90d4bd77ad6565ccea172dd6e8c53f0a49e934497709b640b048d207c',
        '科技产业统计', '高技术制造业及知识密集型高技术服务业就业',
        'htec_emp_reg2?lang=en&time=2025&sex=T&unit=THS_PER&nace_r2=HTC', '2026-12-10',
        measure='HTEC_EMP_REG2.HTC', unit='千人'),
    'digital': regional('digital2', 'c0d1b9516e6b2f1a6a9c7913493d9fe83c6625ce2c66d14dd92f53aba835a76d',
        '数字通信统计', '家中可上网的家庭占比', 'isoc_r_iacc_h?lang=en&time=2025', '2026-06-25',
        measure='ISOC_R_IACC_H.PC_HH', unit='%'),
    'landuse': regional('land2022', '61980fb4f50296662a3916072fdf3584ffa4ee88685c5189486922415f57436a',
        '土地利用统计', '分用途面积', 'lan_use_ovw?lang=en&time=2022&unit=KM2', '2025-07-25',
        unit='km²', codes=LAND),
    'exports': dict(files={'exports': 'b9b1d9def3cce1ff203cf504dbfaf74972677d58ce65469670dbd65423ed9a87'},
        sha256='b9b1d9def3cce1ff203cf504dbfaf74972677d58ce65469670dbd65423ed9a87',
        category='双边货物贸易', title='International Monetary Fund · International Trade in Goods (by partner country)',
        url=TRADE, query='https://api.imf.org/external/sdmx/2.1/data/IMF.STA,IMTS/.XG_FOB_USD..A?startPeriod=2025&endPeriod=2025',
        retrieved='2026-12-15', date='2025', published='2026-12-04', version='IMTS 1.0.0 · 2026-12-04',
        license='© International Monetary Fund · Statistical Data', license_url='https://www.imf.org/en/about/copyright-and-terms',
        precision='经济体间货物出口统计，无实际路线或设施坐标。', unit='USD',
        note='按目的地整理项目内出口方的 XG_FOB_USD。原值与状态保留，不用镜像进口替代。')
}


def host_for(code):
    return OVERSEAS.get(code, NUTS.get(code[:2]))


def regions(key, raw):
    src = SOURCES[key]
    data = json.loads(raw)
    dims = data['dimension']
    geo = dims['geo']['category']
    if (data['updated'][:10] != src['updated'] or data['id'][-2:] != ['geo', 'time']
            or list(dims['time']['category']['index']) != [src['date']]):
        raise ValueError('Unexpected Eurostat version')
    for code, index in geo['index'].items():
        if len(code) != 4 or code[:2] in ('EA', 'EU'):
            continue
        props = dict(地区代码=code)
        record = dict(source=key, host=host_for(code), key=code, attributes=props,
                      name=geo['label'][code] + ' · ' + src['title'].split(' · ')[1])
        if key == 'landuse':
            cells = {}
            for use, offset in dims['landuse']['category']['index'].items():
                pos = str(offset * len(geo['index']) + index)
                if pos in data['value']:
                    flag = data['status'].get(pos)
                    cells[use] = [data['value'][pos], flag]
            if not cells:
                continue
            props.update(用途面积=cells, 单位='km²', 说明='各项为面积与原标记，u 表示可靠性低。类别有重叠，勿相加。',
                         用途名称={i: LAND[i] for i in cells})
        else:
            if str(index) not in data['value']:
                continue
            flag = data['status'].get(str(index))
            props.update(原标记=flag, 标记解释=FLAGS[flag] if flag else '未标')
            record['value'] = data['value'][str(index)]
        yield record


def export_records(raw, entities):
    destinations = defaultdict(dict)
    for series in ElementTree.fromstring(raw).iter('Series'):
        origin, dest = series.get('COUNTRY'), series.get('COUNTERPART_COUNTRY')
        if origin not in entities or dest not in entities or not len(series):
            continue
        cell = series[0]
        if (len(series) != 1 or cell.get('TIME_PERIOD') != '2025' or series.get('SCALE') != '6'
                or cell.get('DERIVATION_TYPE') != 'M' or series.get('INDICATOR') != 'XG_FOB_USD'
                or series.get('FREQUENCY') != 'A' or origin in destinations[dest]):
            raise ValueError('Unexpected trade series')
        destinations[dest][origin] = [cell.get('OBS_VALUE'), cell.get('STATUS')]
    for dest, entries in destinations.items():
        yield dict(source='exports', key=dest, host=dest, name='各方出口至' + entities[dest] + ' · 货物离岸价',
                   attributes=dict(出口方明细=entries, 目的地=dest, 单位='USD', 指标='XG_FOB_USD',
                                   说明='按出口方列原值与原状态。空值未列金额，不计为零。DERIVATION_TYPE=M，SCALE=6。'))


def extend(data, site, evidence):
    with closing(sqlite3.connect((site / 'atlas.sqlite').resolve().as_uri() + '?mode=ro', uri=True)) as db:
        entities = dict(db.execute('SELECT id,zh FROM entity'))
    if len(entities) != 249:
        raise ValueError('Changed scope')
    for key, src in SOURCES.items():
        raw = (evidence / next(iter(src['files']))).read_bytes()
        if hashlib.sha256(raw).hexdigest() != src['sha256']:
            raise ValueError('Snapshot mismatch: ' + key)
        rows = list(export_records(raw, entities) if key == 'exports' else regions(key, raw))
        for row in rows:
            validate(row, entities)
        data['records'].extend(rows)
        data['counts'][key] = len(rows)
        data['hashes'][key] = src['sha256']
    data['records'].sort(key=lambda r: (r['source'], r['key']))
    return data


def validate(row, entities):
    key, code, props = row['source'], row['key'], row['attributes']
    if row['host'] not in entities or 'geometry' in row or 'xy' in row:
        raise ValueError('Invalid statistical scope')
    if key == 'exports':
        if code != row['host'] or props['目的地'] != code or props['单位'] != 'USD' or props['指标'] != 'XG_FOB_USD':
            raise ValueError('Invalid destination')
        for origin, (value, flag) in props['出口方明细'].items():
            if (origin not in entities or origin == code or flag not in (None, 'e')
                    or (value is None and flag is None)
                    or (value is not None and not re.fullmatch(r'[0-9]+(?:\.[0-9]+)?', value))):
                raise ValueError('Invalid export value or direction')
        return
    if code != props['地区代码'] or host_for(code) != row['host'] or not re.fullmatch('[A-Z]{2}[A-Z0-9]{2}', code):
        raise ValueError('Invalid regional join')
    if key == 'landuse':
        cells = props['用途面积']
        if not cells or props['单位'] != 'km²' or props['用途名称'] != {i: LAND[i] for i in cells}:
            raise ValueError('Invalid land use')
        values = cells.values()
    else:
        values = [(row['value'], props['原标记'])]
    for value, flag in values:
        if (type(value) not in (float, int) or not math.isfinite(value) or value < 0
                or (key == 'digital' and value > 100) or (flag is not None and flag not in FLAGS)):
            raise ValueError('Invalid regional statistic')


def trade_relations(topics, entities):
    edges = []
    sid = 'topic:exports'
    src = SOURCES['exports']
    for row in topics['records']:
        if row['source'] != 'exports':
            continue
        validate(row, entities)
        dest = row['host']
        for origin, (value, flag) in row['attributes']['出口方明细'].items():
            if value is None:
                continue
            edges.append(dict(id=f'trade:{origin}:{dest}:2025', type='货物出口', object_id=f'{sid}:{dest}',
                              country=origin, host=dest, name=f'{origin} → {dest}', source_id=sid,
                              date=src['date'], source_url=TRADE, retrieved=src['retrieved'], historical=True,
                              value=value, unit='USD', status=flag, detail=f'FOB {value} USD' + (' · e' if flag else '')))
    return edges, {sid: src}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Extend an audited v12 topic input using local v13 evidence')
    for arg in ('base', 'site', 'evidence', 'output'):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    base = args.base.read_bytes()
    if hashlib.sha256(base).hexdigest() != '876d7e0bec6e9e9c1ce7aaa96cde3a21200782ea81248d8392915a7c319d86a8':
        parser.error('Expected the verified v12 topic file')
    result = extend(json.loads(base), args.site, args.evidence)
    with args.output.open('xb') as stream:
        stream.write(json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(',', ':'), allow_nan=False).encode())
    print(result['counts'])
