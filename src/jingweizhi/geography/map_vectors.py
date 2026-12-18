"""Reviewed mergers and public, country-scoped vector records for the offline index."""
import collections
import hashlib
from contextlib import contextmanager
from contextvars import ContextVar
import math
import json
import re
from datetime import date
from urllib.parse import urlsplit

from ..common.paths import ROOT

LAYERS = ROOT / 'config/map-layers.json'
VECTORS = ROOT / 'data/curated/map-vectors.json'
IDENTITIES = ROOT / 'data/curated/map-identities.json'
LICENSES = {
    **dict.fromkeys(('rail', 'admin', 'urban', 'rivers', 'lakes'), 'Public Domain'),
    'nyc': 'NYC Open Data · unrestricted use',
    'eia': 'Public use · EIA / Enverus DrillingInfo Inc. / USGS',
}


def restore_row(index, row):
    """Restore sparse v1/v2 records exactly as MapViewLinks.restoreRows does."""
    props = row.get('properties', {})
    if 'coordinate_provenance' in props:
        props.update(index.get('sources', {}).get(props.get('source_id'), {}).get('defaults', {}))
        row.setdefault('status', None)
        row.setdefault('observations', [])
    return row


def directory_defaults(sources):
    return {k: dict(defaults=dict(license=v.get('license'), source_sha256=v.get('sha256'),
                                  source_note=v.get('note'), retrieved=v.get('retrieved')))
            for k, v in sources.items()}


def _review_redirect(pair, proof, domain):
    """Allow only a reviewed, direct HTTPS move between the two named sites."""
    header = proof['header']
    raw = json.dumps(header, indent=2).encode()
    path = urlsplit(header['url']).path
    if (proof['secondary'] != pair['secondary']
            or header['status'] != 301 or path not in ('/', '/en/')
            or header['url'] != 'https://www.' + pair['official_domain'] + path
            or header['location'] != 'https://www.' + domain + path
            or pair['ror_website'].rstrip('/') != 'https://www.' + domain
            or date.fromisoformat(header['retrieved']) < date.fromisoformat(pair['detail_retrieved'])
            or proof['header_sha256'] != hashlib.sha256(raw).hexdigest()
            or not re.fullmatch('[0-9a-f]{64}', proof['homepage_sha256'])):
        raise ValueError('Review conflict: ' + pair['secondary'])


def review_identities(directory, decisions):
    """Only explicit reviewed organization pairs can merge. Never match on geometry."""
    date.fromisoformat(decisions['reviewed'])
    rows = {r['id']: r for r in directory['records'] if r['category'] == '科研组织'}
    evidence = collections.defaultdict(list)
    aliases = {}
    seen = set()
    redirects = decisions.get('redirects', {})
    used = set()
    for pair in decisions['decisions']:
        a, b = pair['primary'], pair['secondary']
        if a not in rows or b not in rows or b in seen or a == b:
            raise ValueError('Invalid review reference: ' + b)
        seen.add(b)
        left, right = rows[a], rows[b]
        sources = directory['sources']
        if (left['source'] != 'ror' or right['source'] not in ('official-US-DOE', 'official-DE-HELMHOLTZ')
                or left['host'] != right['host'] or left['name'] != right['name']
                or pair['name'] != left['name'] or pair['official_url'] not in right['arrangement'].split(' · ')
                or sources['ror']['sha256'] != decisions['ror_sha256']
                or sources[right['source']]['sha256'] != pair['official_sha256']):
            raise ValueError('Stale review: ' + b)
        domain = urlsplit(pair['ror_website']).hostname.removeprefix('www.')
        if right['source'] == 'official-US-DOE':
            if pair['official_domain'] != urlsplit(pair['official_url']).hostname.removeprefix('www.'):
                raise ValueError('Stale agency domain: ' + b)
        else:
            date.fromisoformat(pair['detail_retrieved'])
            if not re.fullmatch('[0-9a-f]{64}', pair['detail_sha256']):
                raise ValueError('Missing detail evidence: ' + b)
        review = dict(pair, reviewed=decisions['reviewed'], criteria=decisions['criteria'])
        if pair['decision'] == 'merge':
            if any(right.get(key) is not None for key in
                   ('coordinates', 'longitude', 'latitude', 'lon', 'lng', 'lat', 'longitude_deg', 'latitude_deg')):
                raise ValueError('Review conflict: ' + b)
            if domain != pair['official_domain']:
                if a not in redirects or right['source'] != 'official-DE-HELMHOLTZ':
                    raise ValueError('Review conflict: ' + b)
                _review_redirect(pair, redirects[a], domain)
                used.add(a)
                review.update(redirect=redirects[a], reviewed=redirects[a]['header']['retrieved'])
            aliases[b] = a
        elif pair['decision'] != 'pending':
            raise ValueError('Unknown review decision: ' + b)
        evidence[a].append(dict(review=review, record=right, source=sources[right['source']]))
        if b not in aliases:
            evidence[b].append(dict(review=review, record=left, source=sources[left['source']]))
    if used != redirects.keys():
        raise ValueError('Unused review redirect')
    return aliases, evidence


_offline_shapes = ContextVar('offline_shapes', default=None)


def _shape_key(geometry, expected):
    encoded = json.dumps([expected, geometry], sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(encoded.encode()).digest()


def _formal_shapes():
    layers = json.loads(LAYERS.read_bytes())['sources']
    for row in json.loads(VECTORS.read_bytes())['records']:
        yield row['geometry'], layers[row['source']]['geometry']
    for row in json.loads((ROOT / 'data/curated/map-topics.json').read_bytes())['records']:
        if row.get('geometry'):
            yield row['geometry'], 'LineString'


def _shape_digest(key, info):
    return key + json.dumps(info, separators=(',', ':'), allow_nan=False).encode()


def lock_shapes():
    """GEOS checks the exact formal geometries before their results can be reused."""
    results = []
    digest = hashlib.sha256()
    for geometry, expected in _formal_shapes():
        info = _check_shape(geometry, expected)
        digest.update(_shape_digest(_shape_key(geometry, expected), info))
        results.append(info)
    return dict(sha256=digest.hexdigest(), results=results)


@contextmanager
def replay_shapes(lock):
    """Bind results to geometry and type, including multiplicity, only during assembly."""
    digest = hashlib.sha256()
    cache = collections.defaultdict(list)
    for (geometry, expected), info in zip(_formal_shapes(), lock['results'], strict=True):
        key = _shape_key(geometry, expected)
        digest.update(_shape_digest(key, info))
        (x, y), (west, south, east, north) = info
        if not (-180 <= west <= x <= east <= 180 and -90 < south <= y <= north < 90):
            raise ValueError('Invalid locked display anchor or bounds')
        cache[key].append(info)
    if digest.hexdigest() != lock['sha256']:
        raise ValueError('Geometry lock mismatch')
    token = _offline_shapes.set(cache)
    try:
        yield
        if any(cache.values()):
            raise ValueError('Unused geometry results')
    finally:
        _offline_shapes.reset(token)


def geometry_info(geometry, expected):
    cache = _offline_shapes.get()
    if cache is None:
        return _check_shape(geometry, expected)
    matches = cache.get(_shape_key(geometry, expected))
    if not matches:
        raise ValueError('Unknown or repeated geometry')
    return matches.pop()


def _check_shape(geometry, expected):
    """Return a display anchor and a conservative box, never a replacement for the shape."""
    from shapely.geometry import shape, mapping
    if geometry['type'] not in (expected, 'Multi' + expected):
        raise ValueError('Unexpected geometry type')
    def verify_numeric(item):
        if isinstance(item, (list, tuple)):
            return all(verify_numeric(child) for child in item)
        return type(item) in (int, float) and math.isfinite(item)
    if not verify_numeric(geometry['coordinates']):
        raise ValueError('Non-numeric coordinates')
    geom = shape(geometry)
    # GEOS closes open rings silently. Reject that implicit change to reviewed input.
    if (geom.is_empty or not geom.is_valid or geom.has_z
            or json.loads(json.dumps(mapping(geom)['coordinates'])) != geometry['coordinates']):
        raise ValueError('Invalid or unclosed vector geometry')
    west, south, east, north = geom.bounds
    if not (-180 <= west <= east <= 180 and -90 < south <= north < 90):
        raise ValueError('Vector outside WGS84 nonpolar range')
    if east - west >= 180:
        for part in getattr(geom, 'geoms', (geom,)):
            if part.bounds[2] - part.bounds[0] >= 180:
                raise ValueError('Split ambiguous antimeridian edges first')
        west, east = -180, 180
    anchor = geom.representative_point()
    return [anchor.x, anchor.y], [west, south, east, north]


def vector_rows(data, layers, entities):
    if layers['version'] != 2 or layers['crs'] != 'WGS84' or layers['axis'] != ['longitude', 'latitude']:
        raise ValueError('Unsupported vector schema')
    actual = collections.Counter(r['source'] for r in data['records'])
    if actual != data['counts'] or set(actual) != set(layers['sources']):
        raise ValueError('Vector source coverage mismatch')
    for key, src in layers['sources'].items():
        if (key not in LICENSES or src['license'] != LICENSES[key]
                or src['redistribution'] != 'derived-public'
                or not re.fullmatch('[a-f0-9]{64}', src['sha256'])
                or not src['url'].startswith('https://') or not src['license_url'].startswith('https://')):
            raise ValueError('Unreviewed vector source: ' + key)
        date.fromisoformat(src['retrieved'])
        if src['date']:
            date.fromisoformat(src['date'] + '-01')
    ids = set()
    for row in data['records']:
        key = row['source']
        src = layers['sources'][key]
        identity = 'vector:' + key + ':' + row['key']
        if identity in ids or row['host'] not in entities or not row['name']:
            raise ValueError('Invalid or duplicate vector: ' + identity)
        ids.add(identity)
        xy, extent = geometry_info(row['geometry'], src['geometry'])
        props = dict(row['properties'], source_id=key, source_record_id=row['key'],
                     source_sha256=src['sha256'], license=src['license'],
                     license_url=src['license_url'], retrieved=src['retrieved'],
                     version=src['version'], approximate=True)
        yield dict(id=identity, name=row['name'], country=row['host'], category=src['category'],
                   coordinates=xy, geometry=row['geometry'], bounds=extent,
                   precision=src['precision'], source=src['title'], source_url=src['url'],
                   date=src['date'], properties=props)
