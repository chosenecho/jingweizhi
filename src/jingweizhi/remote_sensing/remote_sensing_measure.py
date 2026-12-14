"""Offline NDWI measurement and conservative Sentinel-2 source window handling."""
from src.jingweizhi.common.paths import ROOT as PROJECT_ROOT
from pathlib import Path
import hashlib
import json
import math

import numpy as np
import rasterio
from rasterio.windows import Window, from_bounds
from rasterio.warp import Resampling, reproject

ROOT = PROJECT_ROOT / 'research' / 'remote_sensing'
BANDS = ('B03', 'B08', 'SCL')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def covering_window(src, bounds):
    w = from_bounds(*bounds, src.transform)
    left, top = math.floor(w.col_off), math.floor(w.row_off)
    right, bottom = math.ceil(w.col_off + w.width), math.ceil(w.row_off + w.height)
    if not (0 <= left < right <= src.width and 0 <= top < bottom <= src.height):
        raise ValueError('Patch outside source grid')
    if max(right - left, bottom - top) > 512:
        raise ValueError('Patch exceeds window budget')
    return Window(left, top, right-left, bottom-top)


def read_aligned(src, band, bounds, grid=None):
    res = 20 if band == 'SCL' else 10
    if (not src.crs or not src.crs.is_projected or src.crs.linear_units_factor[1] != 1
            or src.res != (res, res) or src.transform.b or src.transform.d):
        raise ValueError('Expected north-up projected Sentinel-2 grid in metres')
    w = covering_window(src, bounds)
    affine = src.window_transform(w)
    current = dict(crs=src.crs, transform=affine, width=int(w.width), height=int(w.height))
    if grid is None:
        grid = current
    if src.crs != grid['crs'] or (band != 'SCL' and current != grid):
        raise ValueError('Incompatible source grids')
    native = src.read(1, window=w)
    if native.shape != (w.height, w.width):
        raise ValueError('Truncated window')
    if band == 'SCL':
        aligned = np.zeros((grid['height'], grid['width']), dtype='uint16')
        reproject(native, aligned, src_transform=affine, src_crs=src.crs,
                  dst_transform=grid['transform'], dst_crs=grid['crs'],
                  resampling=Resampling.nearest)
    else:
        aligned = native
    proof = dict(band=band, window=[int(x) for x in w.flatten()], crs=str(src.crs),
                 native_resolution_m=res, native_transform=list(affine)[:6],
                 native_sha256=hashlib.sha256(native.tobytes()).hexdigest(),
                 native_dtype=native.dtype.str)
    return aligned, grid, proof


def measure(path):
    with rasterio.open(path) as src:
        if not src.crs or not src.crs.is_projected or src.crs.linear_units_factor[1] != 1:
            raise ValueError('Area requires projected metre coordinates')
        if src.descriptions != BANDS:
            raise ValueError('Expected B03, B08, SCL in order')
        g, n, scl = src.read()
        pixel = abs(src.transform.determinant)
        scales = src.scales[:2]
        offsets = src.offsets[:2]
        legacy = scales == (1, 1) and offsets == (0, 0)
        if legacy:
            # Only the original hash-pinned pilot lacks scale metadata.
            pilot = json.loads((ROOT/'water-pilot.json').read_text('utf8'))
            if sha(Path(path)) != pilot['pixel_sha256']:
                raise ValueError('Unknown reflectance calibration')
            scales, offsets = (0.0001, 0.0001), (-0.1, -0.1)
        if scales != (0.0001, 0.0001) or offsets != (-0.1, -0.1):
            raise ValueError('Unsupported Sentinel-2 calibration')
        # Work in 1/10000 reflectance units to avoid cancellation near zero.
        green, nir = g.astype('int64') - 1000, n.astype('int64') - 1000
        total = green + nir
        valid = (g > 0) & (n > 0) & np.isin(scl, [4, 5, 6, 7]) & (total > 0)
        count = int(valid.sum())
        if not count:
            raise ValueError('No valid pixels')
        counts = {str(t): int((valid & ((green-nir)*10 > round(t*10)*total)).sum())
                  for t in (-0.1, 0, 0.1)}
        if legacy:
            # Preserve threshold ties as evaluated by the original float64 pilot.
            a, b = green / 10000, nir / 10000
            ratio = np.divide(a-b, a+b, out=np.zeros_like(a), where=valid)
            counts = {str(t): int((valid & (ratio > t)).sum()) for t in (-0.1, 0, 0.1)}
        pct = {k: round(v/count*100, 3) for k, v in counts.items()}
        result = dict(width_px=src.width, height_px=src.height, pixel_area_m2=pixel,
                      total_pixels=g.size, valid_pixels=count, excluded_pixels=g.size-count,
                      water_candidate_pixels=counts['0'], valid_area_km2=round(count*pixel/1e6, 6),
                      water_candidate_area_km2=round(counts['0']*pixel/1e6, 6),
                      water_candidate_pct=pct['0'], threshold_sensitivity_pct=pct)
        quality = dict(valid_pct=round(count/g.size*100, 3),
                       scl_counts={str(k): int(v) for k, v in zip(*np.unique(scl, return_counts=True))})
        return result, quality


def calculate(path):
    return measure(path)[0]


if __name__ == '__main__':
    pilot = json.loads((ROOT/'water-pilot.json').read_text('utf8'))
    path = ROOT/pilot['pixel_file']
    if sha(path) != pilot['pixel_sha256'] or calculate(path) != pilot['result']:
        raise SystemExit('Pilot verification failed')
    print('Original pilot verified offline')
