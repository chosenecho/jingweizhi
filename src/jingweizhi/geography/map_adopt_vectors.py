"""One-time vector adoption. Never fetch data or reproject during integrate.

Input paths are explicit. All resulting facts are subject to the regular
curated input review and hash lock. See docs/MAP_DATA_V12.md.
"""
import collections
import hashlib
import json
import sys
import sqlite3
from contextlib import closing
from pathlib import Path

from ..common.paths import ROOT


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dumps(data):
    return json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))


def adopt(base, raw, output):
    sys.path.insert(0, str(ROOT / '.deps'))
    import pyogrio
    import shapely as sh
    from pyproj import Transformer
    from shapely.geometry import shape, mapping

    expected = json.loads((ROOT / 'data/curated/map-vectors.json').read_bytes())['hashes']
    for name, digest in expected.items():
        path = (base if name.endswith('.geojson') else raw) / name
        if sha(path) != digest:
            raise ValueError('Unverified vector input: ' + name)
    if sha(base / 'atlas.sqlite') != 'e039c2fbc12180523301d178736c9818a12e7d0ec3fe5bda3e0f13dab9987ae9':
        raise ValueError('Expected v11 atlas')

    def features(name):
        return json.loads((base / (name + '.geojson')).read_bytes())['features']

    def load(path, **kwargs):
        meta, ids, wkb, fields = pyogrio.raw.read(path, return_fids=True, **kwargs)
        for fid, geom, values in zip(ids, sh.from_wkb(wkb), zip(*fields)):
            yield int(fid), geom, dict(zip(meta['fields'], values))

    countries = features('country_map')
    areas = [shape(f['geometry']) for f in countries]
    hosts = [f['properties']['entity'] for f in countries]
    with closing(sqlite3.connect((base / 'atlas.sqlite').resolve().as_uri() + '?mode=ro', uri=True)) as db:
        entities = {r[0] for r in db.execute('SELECT id FROM entity')}
    tree = sh.STRtree(areas)
    records = []
    counts = collections.Counter()

    def add(source, key, host, name, geom, tolerance=0, grid=.00001, **props):
        if tolerance:
            geom = geom.simplify(tolerance, preserve_topology=True)
        if not geom.is_valid:
            geom = sh.make_valid(geom)
        if geom.geom_type == 'GeometryCollection':
            # make_valid may leave collapsed lines beside the repaired areal parts.
            geom = sh.union_all([part for part in sh.get_parts(geom)
                                 if part.geom_type in ('Polygon', 'MultiPolygon')])
        rounded = sh.set_precision(geom, grid)
        if not rounded.is_empty:
            geom = rounded
        if geom.geom_type in ('Polygon', 'MultiPolygon'):
            geom = sh.orient_polygons(geom)
        if geom.is_empty or not geom.is_valid or host not in entities:
            raise ValueError((source, key))
        records.append(dict(source=source, key=key, host=host, name=name,
                            geometry=mapping(geom), properties=props))
        counts[source] += 1

    segments = collections.Counter()
    for f in features('rail_by_area'):
        p = f['properties']
        key = f"{p['entity']}-{p['source_row']}"
        segments[key] += 1
        key = f'{key}-{segments[key]}'
        add('rail', key, p['entity'], '铁路区段 ' + key, shape(f['geometry']),
            grid=.0000001, source_row=p['source_row'], kind=p['kind'])
    for f in features('districts'):
        p = f['properties']
        if p['entity'] == 'ATA':  # Single undivided polar outline remains on the base map.
            continue
        add('admin', p['uid'], p['entity'], p['zh'] or p['name_en'] or p['local'],
            shape(f['geometry']), .035, .0001, local=p['local'], name_en=p['name_en'],
            kind=p['kind'], code=p['source_code'])
    for key in ('urban', 'rivers', 'lakes'):
        linear = key == 'rivers'
        for fid, g, p in load((raw / key).read_bytes()):
            if not g.is_valid:
                g = sh.make_valid(g)
            for idx in sorted(tree.query(g, predicate='intersects')):
                cut = g if areas[idx].covers(g) else areas[idx].intersection(g)
                # Preserve all parts belonging to the same source feature and country.
                pieces = [part for part in sh.get_parts(cut)
                          if part.geom_type == ('LineString' if linear else 'Polygon')]
                if not pieces:
                    continue
                geom = sh.union_all(pieces) if len(pieces) > 1 else pieces[0]
                label = {'urban':'城区','rivers':'河流及水系','lakes':'湖泊及水库'}[key]
                name = p.get('name_zh') or p.get('name_en') or p.get('name') or f'{label} #{fid}'
                add(key, f'{fid}-{hosts[idx]}', hosts[idx], name, geom,
                    .006 if key == 'urban' else .015, .0001,
                    kind=p['featurecla'], name_en=p.get('name_en'), source_fid=fid)
    for _, g, p in load((raw / 'plays.zip').read_bytes()):
        if p['Source'] != 'EIA':
            raise ValueError('Unknown play source')
        add('eia', p['ID'], 'USA', p['Shale_play'], g, .002,
            basin=p['Basin'], lithology=p['Lithology'], reference=p['References'])
    project = Transformer.from_crs(2263, 4326, always_xy=True)
    gdb = '/vsizip/' + (raw / 'nyc.zip').resolve().as_posix() + '/zoning.gdb'
    for fid, g, p in load(gdb, layer='nyzd'):
        zone = p['ZONEDIST']
        if zone.startswith(('M1-', 'M2-', 'M3-')):
            add('nyc', str(fid), 'USA', f'纽约制造业分区 {zone} #{fid}',
                sh.transform(g, project.transform, interleaved=False), .00001, .000001,
                zone=zone, mixed='/' in zone)
    hashes = {name: sha(raw / name) for name in ('urban', 'rivers', 'lakes', 'plays.zip', 'nyc.zip')}
    hashes.update({name:sha(base / name) for name in ('country_map.geojson', 'rail_by_area.geojson', 'districts.geojson')})
    print(counts, hashes)
    output.write_text(dumps(dict(hashes=hashes, counts=counts, records=records)), 'utf8')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('raw', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Select a new output path')
    adopt(args.base, args.raw, args.output)
