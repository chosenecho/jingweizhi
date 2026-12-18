"""Offline spatial directory products with explicit source and coverage boundaries.

Raw adapters are used only for explicit adoption into the curated coordinate file.
Normal builds consume the generated directory and that formal input.
"""
import collections
import csv
import hashlib
import json
import math
import re
import tempfile
import sqlite3
import zipfile
from contextlib import closing
from pathlib import Path

from ..common.paths import ROOT
from ..indicators.build import parse
from .map_relations import build_relations
from .map_vectors import LAYERS, VECTORS, IDENTITIES, directory_defaults, review_identities, vector_rows
from .map_observations import attach_observations
from .map_topics import load_topics, tag_institutions, expand_topics

COORDINATES = ROOT / 'data/curated/map-coordinates.json'
CITIES = ROOT / 'data/curated/map-cities.json'
PORTS = ROOT / 'data/curated/map-ports.json'
LOCATION_TYPES = ROOT / 'data/curated/map-location-types.json'
FILES = ['map-platform-index.js']
CHUNK_SIZE = 2000
COLORS = ['#2389da', '#df8d24', '#329d6c', '#9b65bf', '#cf5260', '#168c95']


def default_military():
    from .map_military import build_military
    return build_military((ROOT / 'countries.txt').read_text(encoding='utf-8-sig').split())


def _coordinates(record):
    value = record.get('coordinates')
    if value is None:
        for lon, lat in [('longitude', 'latitude'), ('lon', 'lat'), ('lng', 'lat'),
                         ('longitude_deg', 'latitude_deg')]:
            if lon in record and lat in record:
                value = [record[lon], record[lat]]
                break
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        return None
    if any(isinstance(x, bool) for x in value):
        return None
    try:
        lon, lat = map(float, value)
    except (ValueError, TypeError):
        return None
    if math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90:
        return [lon, lat]
    return None


def collect_coordinates(directory, root=ROOT):
    """Adopt exact ID matches from hash-verified local public raw snapshots.

    ROR positions identify cities, not facilities. Only single-location records
    whose city matches the directory are adopted. No name-based facility joins.
    """
    root = Path(root)
    wanted = {r['id']: r for r in directory['records']}
    result = {}

    def verified(source, relative):
        path = root / relative
        if not path.exists() or source not in directory['sources']:
            return None
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != directory['sources'][source].get('sha256'):
            raise ValueError('Coordinate source hash mismatch: ' + relative)
        return path, digest

    for source, relative, id_field, lon, lat in [
        ('airports', 'research/expansion/airports.raw', 'id', 'longitude_deg', 'latitude_deg'),
        ('power', 'research/expansion/power.raw', 'gppd_idnr', 'longitude', 'latitude'),
    ]:
        snapshot = verified(source, relative)
        if snapshot is None:
            continue
        path, digest = snapshot
        with path.open(encoding='utf-8-sig', newline='') as stream:
            for row in csv.DictReader(stream):
                key = source + ':' + row[id_field]
                if key not in wanted:
                    continue
                coords = _coordinates({'coordinates': [row[lon], row[lat]]})
                if coords is not None:
                    result[key] = dict(coordinates=coords, precision='来源设施点，位置误差未量化',
                                       source_sha256=digest, source_id=source)
    snapshot = verified('ror', 'research/round6/ror.raw')
    if snapshot is not None:
        path, digest = snapshot
        with zipfile.ZipFile(path) as archive:
            names = [n for n in archive.namelist() if n.endswith('.json')]
            if len(names) != 1:
                raise ValueError('Expected one ROR JSON snapshot')
            rows = json.loads(archive.read(names[0]))
        for row in rows:
            key = 'ror:' + row['id'].rsplit('/', 1)[-1]
            locations = row.get('locations', [])
            if key not in wanted or len(locations) != 1:
                continue
            location = locations[0]['geonames_details']
            if location.get('name') != wanted[key].get('region'):
                continue
            coords = _coordinates(location)
            if coords is not None:
                result[key] = dict(coordinates=coords, precision='城市概略位置，非机构或设施地址',
                                   source_sha256=digest, source_id='ror',
                                   geonames_id=locations[0].get('geonames_id'))
    return dict(sorted(result.items()))


def files(root):
    """Return the exact generated manifest without unrelated stale chunks."""
    root = Path(root)
    index = parse(root / FILES[0])
    result = FILES + [chunk['file'] for chunk in index['chunks']]
    raster_index = root / 'map-raster-index.js'
    if raster_index.exists():
        rasters = parse(raster_index)
        result += ['map-raster-index.js'] + [chunk['file'] for dataset in rasters['datasets'] for chunk in dataset['chunks']]
    return result


def build(root, coordinates=None, cities=None, military=None):
    root = Path(root)
    directory = parse(root / 'directory-data.js')
    locations = json.loads(LOCATION_TYPES.read_bytes())
    country_ids = locations['country_ids']
    country_places = country_institutions = 0
    # An explicit coordinate override is an isolated adapter build (legacy contract).
    production = coordinates is None
    aliases, reviews = {}, {}
    if production:
        aliases, reviews = review_identities(directory, json.loads(IDENTITIES.read_bytes()))
        coordinates = json.loads(COORDINATES.read_text('utf8')) if COORDINATES.exists() else {}
        coordinates = dict(coordinates)
        if PORTS.exists() and 'ports' in directory.get('sources', {}):
            ports = json.loads(PORTS.read_text('utf8'))
            known_ports = {r['id'] for r in directory['records'] if r['source'] == 'ports'}
            for identity, xy in ports['points'].items():
                if identity not in known_ports or _coordinates({'coordinates': xy}) is None:
                    raise ValueError('Invalid adopted port coordinate: ' + identity)
                if identity in coordinates:
                    raise ValueError('Duplicate port coordinate input: ' + identity)
                coordinates[identity] = dict(coordinates=xy, source_id='ports',
                    source_sha256=directory['sources']['ports']['sha256'],
                    precision='港口点概略位置，不适用于导航，内容年份未核实',
                    coordinate_source=ports['source'])
    sources = directory.get('sources', {})
    counts, located = collections.Counter(), collections.Counter()
    countries = collections.defaultdict(list)
    seen = {}
    object_ids = set()
    duplicates = 0
    for record in directory['records']:
        category = record['category']
        counts[category] += 1
        # Deduplicate source records before applying the explicit review table.
        identity = (record['source'], record['id'])
        if identity in seen:
            if seen[identity] != record:
                raise ValueError('Conflicting directory source record: ' + record['id'])
            duplicates += 1
            counts[category] -= 1
            continue
        seen[identity] = record
        if record['id'] in aliases:
            if record['id'] in coordinates:
                raise ValueError('Secondary record requires coordinate review: ' + record['id'])
            counts[category] -= 1
            continue
        source = sources.get(record['source'], {})
        enrichment = coordinates.get(record['id'], {})
        if enrichment:
            if enrichment.get('source_id', record['source']) != record['source']:
                raise ValueError('Coordinate source ID mismatch: ' + record['id'])
            if not enrichment.get('source_sha256') or enrichment.get('source_sha256') != source.get('sha256'):
                raise ValueError('Coordinate source hash mismatch: ' + record['id'])
        coords = _coordinates(record) or _coordinates(enrichment)
        # A country centroid is neither an organisation nor a city location.
        # Keep the record and evidence, excluding that point from spatial queries.
        area_only = (record['source'] == 'ror' and str(enrichment.get('geonames_id')) in country_ids)
        if area_only:
            coords = None
            country_institutions += 1
        country = record['host']
        if not re.fullmatch(r'[A-Z]{3}', country):
            raise ValueError('Unsafe country chunk code: ' + country)
        properties = {k: v for k, v in record.items() if k not in
                      {'id', 'name', 'category', 'source', 'source_url', 'coordinates'}}
        properties.update(source_id=record['source'], source_record_id=record['id'],
                          license=source.get('license'), source_sha256=source.get('sha256'),
                          source_note=source.get('note'), retrieved=source.get('retrieved'),
                          coordinate_provenance=enrichment or None)
        # Classify the archived directory entry without inferring present-day use.
        if (record['source'] == 'crs_2024' and record['name'].endswith(' Training Area')
                and category == '军事基地'):
            properties['资料分类'] = '训练场（仅据历史资料中的名称，现状未知）'
        if record['id'] in reviews:
            properties['identity_evidence'] = reviews[record['id']]
        if production:
            for field in ('license', 'source_sha256', 'source_note', 'retrieved'):
                del properties[field]
        obj = dict(
            id=record['id'], name=record['name'], category=category, country=country,
            coordinates=coords, source=source.get('title', record['source']),
            source_url=record.get('source_url') or source.get('url'),
            date=record.get('date') or source.get('date'),
            precision=(record.get('precision') or enrichment.get('precision') or '来源坐标，精度未知')
                          if coords is not None else '未提供位置',
            properties=properties)
        if area_only:
            obj['precision'] = '来源仅关联国家或地区，未提供机构所在城市或地址'
            properties['coordinate_provenance'] = dict(geonames_id=enrichment['geonames_id'],
                                                       scope='country', classification=locations['source'])
        if obj['id'] in object_ids:
            raise ValueError('Conflicting map object ID: ' + obj['id'])
        object_ids.add(obj['id'])
        if record.get('status') is not None:
            obj['status'] = record['status']
        obj = attach_observations(obj, source)
        # Sparse on disk. The shared loader restores the empty array for
        # directory records, so the exported observations column stays JSON.
        if not obj['observations']:
            del obj['observations']
        countries[country, category].append(obj)
        if coords is not None:
            located[category] += 1
    # Supplement records have no stable source ID and cannot be deduplicated.
    for row in directory.get('supplement', []):
        counts[row['category'] if isinstance(row, dict) else row[0]] += 1
    if cities is None:
        cities = json.loads(CITIES.read_text('utf8')) if CITIES.exists() else {'records': []}
    city_count = 0
    city_ids = set()
    for city in cities.get('records', []):
        city_id, country = city.get('id'), city.get('host')
        coords = _coordinates(city)
        if (not isinstance(city_id, str) or not re.fullmatch(r'geonames:[1-9][0-9]*', city_id)
                or not isinstance(country, str) or not re.fullmatch(r'[A-Z]{3}', country)
                or not city.get('name') or coords is None or city_id in city_ids):
            raise ValueError('Invalid or duplicate city record: ' + str(city_id))
        city_ids.add(city_id)
        if city_id in object_ids:
            raise ValueError('Conflicting map object ID: ' + city_id)
        object_ids.add(city_id)
        source = city.get('source') or {}
        if not all(source.get(k) for k in ('id', 'url', 'sha256', 'license', 'version')):
            raise ValueError('City source metadata missing: ' + city_id)
        area_only = city_id.split(':')[1] in country_ids
        if area_only:
            if city.get('country') != country_ids[city_id.split(':')[1]]:
                raise ValueError('GeoNames country identity mismatch: ' + city_id)
            country_places += 1
        place = dict(
            id=city_id, name=city['name'], category='城市', country=country,
            coordinates=coords, source='ROR', source_url=source['url'],
            date=source['version'], precision=city.get('precision', '来源坐标，精度未知'),
            properties=dict(host=country, country_code=city.get('country'),
                source_id=source['id'], source_record_id=city_id,
                source_sha256=source['sha256'], license=source['license'],
                license_url=source.get('license_url'), retrieved=source.get('retrieved'),
                population=city.get('population'), population_date=city.get('population_date'),
                population_source=city.get('population_source'), ror_ids=city.get('ror_ids', [])))
        if area_only:
            place.update(coordinates=None, precision='国家或地区关联记录，无城市级坐标')
            place['properties'].update(scope='country', classification=locations['source'])
        countries[country, '城市'].append(place)
        counts['城市'] += 1
        if not area_only:
            located['城市'] += 1
        city_count += 1
    if military is None:
        military = default_military()
    military_coverage = military.get('coverage', {})
    for obj in military.get('objects', []):
        category, country, identity = obj['category'], obj['country'], obj['id']
        if not re.fullmatch(r'[A-Z]{3}', country) or identity in object_ids:
            raise ValueError('Invalid or conflicting military object: ' + identity)
        source_id = obj['properties'].get('source_id')
        key = (source_id, identity)
        if key in seen:
            raise ValueError('Conflicting military source record: ' + identity)
        seen[key] = obj
        object_ids.add(identity)
        countries[country, category].append(obj)
        counts[category] += 1
        if _coordinates(obj):
            located[category] += 1
    vectors = {}
    layers = {}
    topics = {}
    if production:
        vectors = json.loads(VECTORS.read_bytes())
        layers = json.loads(LAYERS.read_bytes())
        with closing(sqlite3.connect((root / 'atlas.sqlite').resolve().as_uri() + '?mode=ro', uri=True)) as db:
            entities = {row[0] for row in db.execute('SELECT id FROM entity')}
        for obj in vector_rows(vectors, layers, entities):
            if obj['id'] in object_ids:
                raise ValueError('Vector identity collision: ' + obj['id'])
            object_ids.add(obj['id'])
            category = obj['category']
            countries[obj['country'], category].append(obj)
            counts[category] += 1
            located[category] += 1
        topics, topic_sources = load_topics()
        tag_institutions(countries['USA', '科研组织'], topic_sources)
        for obj in expand_topics(topics, topic_sources, entities, countries['JPN', '行政区'], layers['sources']['admin']):
            if obj['id'] in object_ids:
                raise ValueError('Topic identity collision: ' + obj['id'])
            object_ids.add(obj['id'])
            category = obj['category']
            countries[obj['country'], category].append(obj)
            counts[category] += 1
            if obj['coordinates'] is not None:
                located[category] += 1
    chunks = []
    layer_bytes = collections.Counter()
    layer_sources = collections.defaultdict(collections.Counter)
    layer_countries = collections.defaultdict(set)
    dump = lambda value: json.dumps(value, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    for (country, category), objects in sorted(countries.items()):
        objects.sort(key=lambda obj: (obj['id'], obj['category']))
        base_key = country + '-' + hashlib.sha256(category.encode('utf8')).hexdigest()[:8]
        for start in range(0, len(objects), CHUNK_SIZE):
            batch = objects[start:start + CHUNK_SIZE]
            key = base_key if len(objects) <= CHUNK_SIZE else base_key + '-' + str(start // CHUNK_SIZE + 1)
            payload = dump(batch)
            if production:
                # A new payload never aliases a previously cached file or script key.
                key += '-' + hashlib.sha256(payload.encode('utf8')).hexdigest()[:20]
            filename = 'map-platform-country-' + key + '.js'
            (root / filename).write_text(
                'globalThis.MAP_PLATFORM_CHUNKS=globalThis.MAP_PLATFORM_CHUNKS||{};'
                'globalThis.MAP_PLATFORM_CHUNKS[' + dump(key) + ']=' + payload + ';', encoding='utf8')
            layer_bytes[category] += (root / filename).stat().st_size
            layer_countries[category].add(country)
            layer_sources[category].update((o.get('source') or '来源未注明', o.get('date') or '日期未注明')
                                           for o in batch)
            points = [o['coordinates'] for o in batch if o.get('coordinates') is not None]
            for obj in batch:
                if 'bounds' in obj:
                    points.extend([obj['bounds'][:2], obj['bounds'][2:]])
            extent = None
            if points:
                x, y = zip(*points)
                extent = [min(x), min(y), max(x), max(y)]
            chunks.append(dict(key=key, file=filename, count=len(batch), bounds=extent,
                               sha256=hashlib.sha256((root / filename).read_bytes()).hexdigest(),
                               categories=[category], countries=[country]))
    total = sum(counts.values())
    points = sum(located.values())
    index = dict(version=1, categories=[dict(id=c, label='城市与地区关联' if c == '城市' and country_places else c, count=counts[c],
                 objects=sum(layer_sources[c].values()), bytes=layer_bytes[c], regions=len(layer_countries[c]),
                 sources=[dict(name=name, date=date, count=count)
                          for (name, date), count in sorted(layer_sources[c].items())],
                 located=located[c], unlocated=counts[c] - located[c], color=COLORS[i % len(COLORS)])
                 for i, c in enumerate(sorted(counts))], chunks=chunks,
                 coverage=dict(records=len(directory['records']) + len(directory.get('supplement', [])) + city_count + len(military.get('objects', [])) + len(vectors.get('records', [])) + len(topics.get('records', [])),
                               unique_records=total, duplicate_records=duplicates,
                               located=points, unlocated=total - points, objects=len(object_ids),
                               mapped_objects=points, unlocated_objects=len(object_ids) - points,
                               source_identity_records=len(seen),
                               city_points=city_count - country_places, country_level_places=country_places,
                               country_level_organizations=country_institutions,
                               directory_source_records=len(directory['records']),
                               city_conflicting_ids=len(cities.get('conflicting_ids', [])),
                               city_coverage=cities.get('coverage'),
                               supplement_records=len(directory.get('supplement', [])),
                               supplement_identity_note='补充条目没有稳定来源记录ID，未执行实体去重。',
                               omitted=directory.get('omitted', {}), scope=directory.get('scope'),
                               note='总数包含目录来源记录、补充条目与独立城市点，各项分别列示，不能视为独立设施总数或完整覆盖。城市概略点不代表机构地址。'))
    index.update(build_relations(directory))
    relations = index['relations'] + military.get('relations', [])
    if production:
        from .map_topics_v13 import trade_relations
        exports, export_sources = trade_relations(topics, entities)
        if export_sources.keys() & (index['relation_sources'].keys() | military.get('sources', {}).keys()):
            raise ValueError('Trade source collision')
        index['relation_sources'].update(export_sources)
        relations.extend(exports)
        if len({edge['id'] for edge in relations}) != len(relations):
            raise ValueError('Duplicate relation ID')
        if any(edge['object_id'] not in object_ids for edge in relations):
            raise ValueError('Unknown relation object')
        index['relation_coverage']['trade'] = len(exports)
        index['relation_coverage']['note'] = '仅含有来源的目录及贸易记录。年度贸易按报告方列示，未报不计零。关系不表示实际路线、当前部署或权属。'
    relations.sort(key=lambda edge: edge['id'])
    index['relations'] = relations
    index['relation_coverage']['count'] = len(relations)
    by_type, by_source = collections.Counter(), collections.Counter()
    for edge in relations:
        by_type[edge.get('type', '未分类')] += 1
        by_source[edge.get('source_id', '未知来源')] += 1
    index['relation_coverage']['by_type'] = dict(sorted(by_type.items()))
    index['relation_coverage']['by_source'] = dict(sorted(by_source.items()))
    index['relation_coverage']['military_adopted'] = military_coverage.get('relations', 0)
    index['relation_sources'].update(military.get('sources', {}))
    index['coverage'].update(military_coverage={k: v for k, v in military_coverage.items()})
    if production:
        index.update(version=2, aliases=aliases, sources=directory_defaults(sources), vectorLayers=layers,
                     vectorEvidence=vectors['hashes'], topicSources=topic_sources)
        index['coverage'].update(vector_records=vectors['counts'], topic_records=topics['counts'], merged_records=len(aliases),
                                 pending_pairs=sum(1 for v in reviews.values() for row in v
                                                   if row['review']['decision'] == 'pending') // 2)
        index['cacheVersion'] = hashlib.sha256(dump(index).encode('utf8')).hexdigest()
    (root / FILES[0]).write_text('globalThis.MAP_PLATFORM_INDEX=' + dump(index) + ';', encoding='utf8')
    return index


def validate(root, coordinates=None, cities=None, military=None):
    import shutil
    root = Path(root)
    with tempfile.TemporaryDirectory() as temporary:
        dest = Path(temporary)
        shutil.copyfile(root / 'directory-data.js', dest / 'directory-data.js')
        if coordinates is None:
            # Validation only needs the immutable entity membership table.
            with closing(sqlite3.connect((root / 'atlas.sqlite').resolve().as_uri() + '?mode=ro', uri=True)) as src:
                with closing(sqlite3.connect(dest / 'atlas.sqlite')) as db:
                    db.execute('CREATE TABLE entity(id TEXT PRIMARY KEY)')
                    db.executemany('INSERT INTO entity VALUES (?)', src.execute('SELECT id FROM entity'))
                    db.commit()
        build(dest, coordinates=coordinates, cities=cities, military=military)
        for filename in files(dest):
            if not (root / filename).exists() or (dest / filename).read_bytes() != (root / filename).read_bytes():
                raise AssertionError(filename + ' is stale')
