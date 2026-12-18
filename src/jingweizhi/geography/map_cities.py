"""Derive a limited city point index from verified ROR organization locations.

This is a city index of cities that host organizations in the curated ROR
snapshot. It is not a general city gazetteer and carries no population values.
"""
from __future__ import annotations

import hashlib
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_SOURCE = ROOT / 'research/round6/ror.raw'
ROR_URL = 'https://doi.org/10.5281/zenodo.24378467'
ROR_VERSION = 'v2.16 · 2026-11-19'
ROR_RETRIEVED = '2026-12-14'
ROR_SHA256 = '40bdfe53bcf8c5216ce9f1af35ab07b4851aa6083738654ac6c570834f98136b'


def build(source=DEFAULT_SOURCE, *, expected_sha256=ROR_SHA256, allowed_ror_ids=None, curated_path=None):
    """Build stable city records from the hash-verified curated ROR snapshot."""
    source = Path(source)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if expected_sha256 and digest != expected_sha256:
        raise ValueError('ROR source SHA-256 mismatch')
    with zipfile.ZipFile(source) as archive:
        candidates = [name for name in archive.namelist()
                      if name.endswith('.json') and 'ror-data' in name]
        if len(candidates) != 1:
            raise ValueError('Expected exactly one ROR data JSON file')
        rows = json.loads(archive.read(candidates[0]))

    curated = json.loads((Path(curated_path) if curated_path else ROOT / 'data/curated/directory-source.json').read_text(encoding='utf8'))
    eligible = {r['id'].split(':', 1)[1]: r for r in curated['records']
                if r.get('source') == 'ror' and r.get('id', '').startswith('ror:')}
    cities = {}
    conflicts = set()
    for row in rows:
        org_id = row.get('id', '').rstrip('/').rsplit('/', 1)[-1]
        record = eligible.get(org_id)
        if record is None or (allowed_ror_ids is not None and org_id not in allowed_ror_ids):
            continue
        for location in row.get('locations', []):
            details = location.get('geonames_details') or {}
            geonames_id = location.get('geonames_id')
            name, country = details.get('name'), details.get('country_code')
            lon, lat = details.get('lng'), details.get('lat')
            if name != record.get('region') or not record.get('host'):
                continue
            if (not isinstance(geonames_id, int) or isinstance(geonames_id, bool)
                    or not name or not isinstance(country, str) or len(country) != 2
                    or not isinstance(lon, (int, float)) or isinstance(lon, bool)
                    or not isinstance(lat, (int, float)) or isinstance(lat, bool)
                    or not -180 <= lon <= 180 or not -90 <= lat <= 90):
                continue
            key = f'geonames:{geonames_id}'
            if key in conflicts:
                continue
            city = cities.setdefault(key, {
                'id': key, 'geonames_id': geonames_id, 'name': name,
                'country': country, 'host': record['host'], 'coordinates': [lon, lat],
                'precision': 'GeoNames 城市中心概略位置，非行政边界',
                'population': None, 'population_date': None,
                'population_source': None,
                'source': {'id': 'ror', 'url': ROR_URL, 'version': ROR_VERSION,
                           'retrieved': ROR_RETRIEVED, 'sha256': digest,
                           'license': 'CC0 1.0',
                           'license_url': 'https://creativecommons.org/publicdomain/zero/1.0/'},
                'ror_ids': [],
            })
            if (city['name'] != name or city['country'] != country
                    or city['host'] != record['host'] or city['coordinates'] != [lon, lat]):
                conflicts.add(key)
                del cities[key]
                continue
            if org_id:
                city['ror_ids'].append(org_id)
    for city in cities.values():
        city['ror_ids'] = sorted(set(city['ror_ids']))
    return {'schema_version': 1, 'coverage': '仅含本ROR快照中组织所在地出现的城市，不代表完整城市目录',
            'conflicting_ids': sorted(conflicts),
            'records': [cities[key] for key in sorted(cities)]}
