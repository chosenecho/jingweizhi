"""Offline raster statistics using cell-centre inclusion on WGS84 grids."""
import math

import numpy as np
import rasterio
from rasterio.features import geometry_mask, geometry_window
from rasterio.errors import WindowError
from shapely.geometry import shape, mapping


def summarize(path, geometry, *, quantity, unit, source, date, license):
    """Summarize a Polygon/MultiPolygon; population values must be persons per cell.

    Elevation is averaged with spherical cell-area weights. The selection uses
    pixel centres, not fractional overlap. Source metadata is supplied by the
    caller and returned unchanged for presentation and audit.
    """
    if quantity not in ('population_per_cell', 'elevation'):
        raise ValueError('unsupported quantity')
    if not all(isinstance(v, str) and v.strip() for v in (unit, source, date, license)):
        raise ValueError('unit, source, date and license are required')
    if quantity == 'population_per_cell' and unit != 'persons/cell':
        raise ValueError('population requires persons/cell')
    if quantity == 'elevation' and unit != 'm':
        raise ValueError('elevation requires metres')
    geom = shape(geometry)
    if geom.geom_type not in ('Polygon', 'MultiPolygon') or geom.is_empty or not geom.is_valid:
        raise ValueError('valid polygon or multipolygon required')
    west, south, east, north = geom.bounds
    if west < -180 or east > 180 or south < -90 or north > 90 or east - west > 180:
        raise ValueError('invalid coordinates or antimeridian crossing; split selection first')
    result = dict(quantity=quantity, unit='persons' if quantity == 'population_per_cell' else 'm',
                  source=source, date=date, license=license, method='pixel_center',
                  selected_cells=0, valid_cells=0, missing_cells=0, value=None)
    with rasterio.open(path) as ds:
        t = ds.transform
        if ds.crs is None or ds.crs.to_epsg() != 4326 or ds.count != 1 or t.b != 0 or t.d != 0 or t.a <= 0 or t.e >= 0:
            raise ValueError('requires north-up single-band EPSG:4326 raster')
        if ds.nodata is None:
            raise ValueError('explicit raster nodata required')
        try:
            window = geometry_window(ds, [mapping(geom)])
        except WindowError:
            return result
        values = ds.read(1, window=window, masked=True)
        selected = geometry_mask([mapping(geom)], out_shape=values.shape,
                                 transform=ds.window_transform(window), invert=True)
        valid = selected & ~np.ma.getmaskarray(values) & np.isfinite(values.data)
        if quantity == 'population_per_cell' and np.any(values.data[valid] < 0):
            raise ValueError('negative population value')
        result['selected_cells'] = int(selected.sum())
        result['valid_cells'] = int(valid.sum())
        result['missing_cells'] = result['selected_cells'] - result['valid_cells']
        if result['valid_cells']:
            if quantity == 'population_per_cell':
                result['value'] = float(np.sum(values.data[valid], dtype=np.float64))
            else:
                rows = np.arange(values.shape[0], dtype=np.float64) + window.row_off
                top = np.radians(t.f + rows * t.e)
                bottom = np.radians(t.f + (rows + 1) * t.e)
                weights = np.broadcast_to((np.sin(top) - np.sin(bottom))[:, None], values.shape)
                result['value'] = float(np.average(values.data[valid], weights=weights[valid]))
    return result
