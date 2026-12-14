"""Acquire selected Sentinel-2 windows explicitly, or verify saved estimates offline."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import hashlib
from datetime import datetime, timezone
import xml.etree.ElementTree as ET
from shapely.geometry import shape, box
from tempfile import TemporaryDirectory

import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import bounds as window_bounds
import requests

from src.jingweizhi.remote_sensing.remote_sensing_measure import ROOT, BANDS, read_aligned, measure, sha

BATCH = ROOT/'batch'
INDEX = BATCH/'estimates.json'
PATCHES = {
    'airport-haneda': ('T54SUE', '东京多摩川与城区', [139.68, 35.54, 139.71, 35.56]),
    'port-rotterdam': ('T31UFT', '鹿特丹河道与城区', [4.60, 51.89, 4.64, 51.92]),
    'energy-phoenix': ('T12SVC', '菲尼克斯都会区坦佩镇湖与城区', [-111.96, 33.425, -111.93, 33.44]),
}
VERSION = '1.0'


def selection():
    records = json.loads((ROOT/'stac-scenes.json').read_text('utf8'))['records']
    for target, (tile, _, _) in PATCHES.items():
        candidates = [r for r in records if r['id'] == target and tile in r['item_id']]
        days = set()
        for r in sorted(candidates, key=lambda r: (r['cloud_cover_pct'], r['item_id'])):
            day = r['observed_at'][:10]
            if day not in days:
                days.add(day)
                yield r
            if len(days) == 1:
                break


def fetch(session, url, **kwargs):
    response = session.get(url, timeout=30, **kwargs)
    response.raise_for_status()
    return response.json()


def acquire(r, folder):
    _, name, bbox = PATCHES[r['id']]
    key = r['id'] + '-' + r['observed_at'][:10]
    grid, arrays, assets = None, [], []
    with requests.Session() as session, rasterio.Env(GDAL_HTTP_TIMEOUT='30', GDAL_HTTP_MAX_RETRY='1',
            GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', CPL_VSIL_CURL_ALLOWED_EXTENSIONS='.tif'):
        item = fetch(session, r['catalog_url'])
        if item['id'] != r['item_id'] or item['properties']['datetime'] != r['observed_at']:
            raise ValueError('Scene mismatch')
        if not shape(item['geometry']).covers(box(*bbox)):
            raise ValueError('Requested patch outside STAC footprint')
        snapshot = folder/(key+'.stac.json')
        snapshot.write_text(json.dumps(item, sort_keys=True, ensure_ascii=False)+'\n', 'utf8')
        mhref = item['assets']['product-metadata']['href']
        signed_metadata = fetch(session, 'https://planetarycomputer.microsoft.com/api/sas/v1/sign', params={'href': mhref})['href']
        response = session.get(signed_metadata, timeout=30)
        response.raise_for_status()
        metadata = folder/(key+'.xml')
        metadata.write_bytes(response.content)
        xml = ET.fromstring(response.content)
        quant = [e.text for e in xml.iter() if e.tag.split('}')[-1] == 'BOA_QUANTIFICATION_VALUE']
        offsets = {e.attrib['band_id']: e.text for e in xml.iter() if e.tag.split('}')[-1] == 'BOA_ADD_OFFSET'}
        if quant != ['10000'] or any(offsets.get(k) != '-1000' for k in ('2', '7')):
            raise ValueError('Unsupported product calibration')
        for band in BANDS:
            asset = item['assets'][band]
            href = asset['href']
            rb = asset.get('raster:bands', [{'nodata': 0, 'data_type': 'uint8' if band == 'SCL' else 'uint16', 'spatial_resolution': 20 if band == 'SCL' else 10, 'scale': 0.0001, 'offset': -0.1}])[0]
            if '?' in href or rb['nodata'] != 0 or (band != 'SCL' and
                    (rb['scale'], rb['offset']) != (0.0001, -0.1)):
                raise ValueError('Unexpected source metadata')
            signed = fetch(session, 'https://planetarycomputer.microsoft.com/api/sas/v1/sign',
                           params={'href': href})['href']
            with rasterio.open(signed) as src:
                if (list(src.transform)[:6] != asset['proj:transform'][:6] or
                        list(src.shape) != asset['proj:shape'] or src.dtypes[0] != rb['data_type']):
                    raise ValueError('Source grid mismatch')
                if grid is None:
                    bounds = transform_bounds('EPSG:4326', src.crs, *bbox)
                data, grid, proof = read_aligned(src, band, bounds, grid)
                if band == 'B03':
                    measured_bounds = window_bounds(rasterio.windows.Window(0, 0, grid['width'], grid['height']), grid['transform'])
                proof.update(calibration_source='STAC raster:bands and product XML' if 'raster:bands' in asset else 'product XML', unsigned_href=href, scale=rb.get('scale', 1 if band == 'SCL' else None), offset=rb.get('offset', 0 if band == 'SCL' else None), nodata=0)
                assets.append(proof)
                arrays.append(data)
    path = folder/(key+'.tif')
    with rasterio.open(path, 'w', driver='GTiff', count=3, compress='deflate', dtype='uint16', nodata=0, **grid) as dst:
        dst.scales = (0.0001, 0.0001, 1)
        dst.offsets = (-0.1, -0.1, 0)
        for i, (band, array) in enumerate(zip(BANDS, arrays), 1):
            dst.write(array, i)
            dst.set_band_description(i, band)
    result, quality = measure(path)
    print(key, quality['valid_pct'], result['water_candidate_pct'], flush=True)
    return dict(schema_version=VERSION, id=key, target_id=r['id'], name=name, country=r['country'],
                observed_at=r['observed_at'], item_id=item['id'], catalog_url=r['catalog_url'],
                requested_bbox=bbox, measured_bbox=transform_bounds(grid['crs'], 'EPSG:4326', *measured_bounds), footprint_covers_requested_bbox=True, fetched_at=datetime.now(timezone.utc).isoformat(), stac_file='batch/'+snapshot.name, stac_sha256=sha(snapshot), product_metadata_file='batch/'+metadata.name, product_metadata_sha256=sha(metadata), product_metadata_href=mhref, scene_cloud_cover_pct=r['cloud_cover_pct'], assets=assets,
                crs=str(grid['crs']), transform=list(grid['transform'])[:6], quality=quality,
                pixel_file='batch/'+path.name, pixel_sha256=sha(path), result=result,
                method='B03、B08 按 DN×0.0001−0.1 换算反射率。保留两波段 DN 非零、反射率之和为正及 SCL 属于 4、5、6、7 的像元。NDWI=(绿光−近红外)/(绿光+近红外)>0 为水体候选。负反射率可参与计算，仅要求分母为正。，占比以有效像元为分母。',
                confidence='未校准', review_status='待人工复核',
                limitation='固定民用测区，未沿设施边界裁剪。阴影、建筑、浑水和混合像元可能误分。SCL 7 为未分类像元，纳入有效像元会增加混淆风险。测区仅为目标附近任意城区/河段，不代表机场或能源设施本体。无法据此判断设施面积、运行状态或能力。')


def attempt(args):
    try:
        return acquire(*args)
    except Exception as exc:
        # Signed URLs may appear in transport exception text. Only report type and phase.
        print(args[0]['item_id'], type(exc).__name__, exc.__traceback__.tb_next.tb_lineno,
              str(exc) if type(exc) in (KeyError, ValueError) and '?' not in str(exc) else '', flush=True)
        return None


def download():
    BATCH.mkdir(exist_ok=True)
    scenes = list(selection())
    with TemporaryDirectory(dir=BATCH) as temp, ThreadPoolExecutor(max_workers=1) as pool:
        from pathlib import Path
        folder = Path(temp)
        estimates = list(pool.map(attempt, [(r, folder) for r in scenes]))
        if None in estimates or len(estimates) != 3:
            raise SystemExit('Incomplete acquisition. Previous estimates preserved.')
        index = folder/INDEX.name
        index.write_text(json.dumps(dict(schema_version=VERSION, estimates=estimates),
                                    ensure_ascii=False, indent=2)+'\n', 'utf8')
        for path in list(folder.glob('*.tif')) + list(folder.glob('*.xml')) + list(folder.glob('*.stac.json')):
            path.replace(BATCH/path.name)
        index.replace(INDEX)


def verify():
    estimates = json.loads(INDEX.read_text('utf8'))['estimates']
    if [e['item_id'] for e in estimates] != [r['item_id'] for r in selection()]:
        raise ValueError('Selection changed')
    for e in estimates:
        path = ROOT/e['pixel_file']
        for field in ('stac', 'product_metadata'):
            if sha(ROOT/e[field+'_file']) != e[field+'_sha256']:
                raise ValueError('Source snapshot changed')
        if sha(path) != e['pixel_sha256'] or measure(path) != (e['result'], e['quality']):
            raise ValueError(e['id'])
    print(len(estimates), 'pixel hashes and estimates verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--acquire', action='store_true')
    if parser.parse_args().acquire:
        download()
    verify()




