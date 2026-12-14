"""Acquire a bounded civilian Sentinel-2 candidate catalog, or replay it offline."""
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
import argparse
import gzip
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import requests
from shapely.geometry import box, shape

ROOT = PROJECT_ROOT / 'research/remote_sensing/catalog'
API = 'https://planetarycomputer.microsoft.com/api/stac/v1/search'
COLLECTION = 'sentinel-2-l2a'
PROVIDER = API.removesuffix('search') + 'collections/' + COLLECTION
TERMS = 'https://dataspace.copernicus.eu/terms-and-conditions'
NOTICE = 'https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice'
LICENSE = 'Copernicus Sentinel data 2025。Sentinel 数据按官方声明开放，公开修改成果须注明 Contains modified Copernicus Sentinel data 2025。微软集合标记 proprietary，托管、预览与其他衍生资产另核条款。'
AREAS = [
    ('airport-heathrow', '伦敦希思罗机场周边', 'GBR', [-0.51, 51.45, -0.42, 51.49]),
    ('airport-sydney', '悉尼金斯福德·史密斯机场周边', 'AUS', [151.15, -33.97, 151.21, -33.92]),
    ('airport-denver', '丹佛国际机场周边', 'USA', [-104.73, 39.81, -104.62, 39.91]),
    ('airport-kansai', '关西国际机场周边', 'JPN', [135.20, 34.40, 135.27, 34.46]),
    ('airport-guarulhos', '圣保罗瓜鲁柳斯机场周边', 'BRA', [-46.51, -23.46, -46.44, -23.41]),
    ('port-valencia', '瓦伦西亚港周边', 'ESP', [-0.34, 39.42, -0.29, 39.47]),
    ('port-santos', '桑托斯港周边', 'BRA', [-46.34, -23.99, -46.27, -23.92]),
    ('port-durban', '德班港周边', 'ZAF', [30.98, -29.92, 31.06, -29.86]),
    ('port-vancouver', '温哥华港布勒内湾周边', 'CAN', [-123.13, 49.28, -123.03, 49.33]),
    ('port-melbourne', '墨尔本港周边', 'AUS', [144.88, -37.86, 144.95, -37.80]),
    ('solar-bhadla', '巴德拉太阳能园区周边', 'IND', [71.88, 27.48, 72.00, 27.58]),
    ('solar-benban', '本班太阳能园区周边', 'EGY', [32.68, 24.41, 32.80, 24.50]),
    ('solar-ouarzazate', '瓦尔扎扎特努尔太阳能园区周边', 'MAR', [-6.91, 30.98, -6.82, 31.07]),
    ('solar-topaz', '托帕兹太阳能电站周边', 'USA', [-120.12, 35.34, -120.01, 35.43]),
    ('solar-cestas', '塞斯塔太阳能园区周边', 'FRA', [-0.82, 44.70, -0.75, 44.76]),
]
CATEGORIES = {'airport': '机场', 'port': '港口', 'solar': '能源设施'}
TARGETS = [dict(id=k, name=n, country=c, category=CATEGORIES[k.split('-')[0]], bbox=b)
           for k, n, c, b in AREAS]


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def query(target):
    return dict(collections=[COLLECTION], bbox=target['bbox'], limit=24,
                datetime='2025-01-01T00:00:00Z/2025-12-31T23:59:59Z',
                query={'eo:cloud_cover': {'lt': 20}},
                sortby=[dict(field='properties.datetime', direction='desc'), dict(field='id', direction='asc')])


def acquire(target):
    body = query(target)
    for attempt in range(3):
        try:
            response = requests.post(API, json=body, timeout=(10, 40))
            response.raise_for_status()
            response.json()
            break
        except requests.RequestException as exc:
            if attempt == 2 or (exc.response is not None and exc.response.status_code < 500
                                and exc.response.status_code not in (408, 429)):
                raise
            time.sleep(2 ** attempt)
    data = response.content
    sha = digest(data)
    source = 'sources/' + sha + '.json.gz'
    (ROOT / source).write_bytes(gzip.compress(data, mtime=0))
    return dict(target_id=target['id'], request=body, fetched_at=now(), source=source, source_sha256=sha)


def instant(item):
    return datetime.fromisoformat(item['properties']['datetime'].replace('Z', '+00:00')).astimezone(timezone.utc)


def select(target, search):
    data = gzip.decompress((ROOT / search['source']).read_bytes())
    if digest(data) != search['source_sha256'] or search['request'] != query(target) or search['target_id'] != target['id']:
        raise ValueError(target['id'])
    items = json.loads(data)['features']
    window = box(*target['bbox'])
    dates = set()
    for item in sorted(items, key=lambda i: (-instant(i).timestamp(), i['id'])):
        stamp = instant(item)
        props, assets = item['properties'], item['assets']
        if item['collection'] != COLLECTION or stamp.year != 2025 or not 0 <= props['eo:cloud_cover'] < 20:
            raise ValueError(item['id'])
        footprint = shape(item['geometry'])
        if stamp.date() in dates or not footprint.is_valid or not footprint.covers(window):
            continue
        dates.add(stamp.date())
        yield dict(target, target_bbox=target['bbox'], bbox=item['bbox'],
                   scene_key=target['id'] + ':' + item['id'], item_id=item['id'],
                   observed_at=props['datetime'], date=stamp.date().isoformat(),
                   cloud_cover_pct=props['eo:cloud_cover'], gsd_m=assets['B04']['gsd'],
                   visual_href=assets.get('visual', {}).get('href'), preview_href=assets.get('rendered_preview', {}).get('href'),
                   catalog_url=PROVIDER + '/items/' + item['id'], provider_url=PROVIDER, terms_url=TERMS,
                   fetched_at=search['fetched_at'], metadata_sha256=digest(encode(item)),
                   source_sha256=search['source_sha256'], location_quality='手选近似窗口，场景足迹完整覆盖，设施边界未核验',
                   measure_status='待影像测量', confidence='未评级', method='STAC 足迹覆盖查询窗口，分辨率取 B04。',
                   limitation='整景云量不代表局部云量。场景和查询窗口均不能用于推算设施面积。')
        if len(dates) == 5:
            break
    if len(dates) < 3:
        raise ValueError((target['id'], len(dates)))


def catalog(searches, retrieved_at):
    records = [row for target, search in zip(TARGETS, searches, strict=True) for row in select(target, search)]
    if len(records) < 60 or len({r['scene_key'] for r in records}) != len(records):
        raise ValueError('insufficient unique scenes')
    return dict(schema_version='0.2', retrieved_at=retrieved_at, api=API, collection=COLLECTION,
                license_note=LICENSE, notice_url=NOTICE, targets=TARGETS, records=records, searches=searches)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--verify', action='store_true', help='offline replay of stored search results')
    output = ROOT / 'scenes.json'
    if parser.parse_args().verify:
        snapshot = json.loads(output.read_bytes())
        result = catalog(snapshot['searches'], snapshot['retrieved_at'])
        if encode(result) != output.read_bytes():
            raise ValueError('offline replay mismatch')
    else:
        (ROOT / 'sources').mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(max_workers=3) as pool:
            searches = list(pool.map(acquire, TARGETS))
        result = catalog(searches, now())
        temporary = output.with_suffix('.tmp')
        temporary.write_bytes(encode(result))
        temporary.replace(output)
    print(len(result['records']), digest(output.read_bytes()))


if __name__ == '__main__':
    main()

