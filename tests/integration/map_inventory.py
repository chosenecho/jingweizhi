"""Read-only map inventory. Never evaluates site JS or infers publication rights."""
import argparse
import csv
import hashlib
import json
import math
import re
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path


def require(test, context):
    if not test:
        raise ValueError(f'Inventory mismatch: {context}')


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify_manifest(site):
    files = {}
    for line in (site / 'SHA256SUMS.txt').read_text('utf-8').splitlines():
        sha, name = line.split('  ', 1)
        path = site / name
        require(name not in files and path.resolve().is_relative_to(site)
                and digest(path) == sha, name)
        files[name] = {'sha256': sha, 'bytes': path.stat().st_size}
    return files


def script(path, var, key=None):
    prefix = 'globalThis.' + var + '='
    if key is not None:
        prefix += f'globalThis.{var}||{{}};globalThis.{var}[{json.dumps(key)}]='
    text = path.read_text('utf-8').strip()
    require(text.startswith(prefix) and text.endswith(';'), path.name)
    return json.loads(text[len(prefix):-1])


def database(site, files):
    with closing(sqlite3.connect((site / 'atlas.sqlite').as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        entities = {row[0] for row in db.execute('SELECT id FROM entity')}
        catalog = [dict(row) for row in db.execute('SELECT * FROM spatial_catalog ORDER BY geojson_stem')]
        for row in catalog:
            name = row['geojson_stem'] + '.geojson'
            require(files[name]['bytes'] == row['bytes'], name)
        metrics = [dict(row) for row in db.execute("""
            SELECT m.id,m.label,m.unit,m.release,g.family,g.source_file,g.terms_url,g.doc_url,
                   count(o.value) AS observations,count(DISTINCT o.entity) AS entities,
                   min(o.year) AS first_year,max(o.year) AS last_year
            FROM metric m LEFT JOIN observation o ON o.metric=m.id
            LEFT JOIN global_metric g ON g.metric=m.id GROUP BY m.id ORDER BY m.id""")]
        sources = {table: [dict(row) for row in db.execute(f'SELECT * FROM {table} ORDER BY 1,2')]
                   for table in ['source', 'district_source', 'jp_source', 'national_source', 'jp_month_source']}
        return entities, dict(spatial_catalog=catalog, metrics=metrics, source_tables=sources)


def numeric(v):
    return type(v) in (float, int) and math.isfinite(v)


def position(xy):
    require(len(xy) == 2 and all(map(numeric, xy)) and abs(xy[0]) <= 180 and abs(xy[1]) <= 90, 'WGS84')


def geometry_kind(row):
    xy = row['coordinates']
    geom = row.get('geometry')
    if xy is not None:
        position(xy)
    if not geom:
        return 'Point' if xy is not None else 'missing'
    kind = geom['type']
    depth = {'LineString': 1, 'MultiLineString': 2, 'Polygon': 2, 'MultiPolygon': 3}[kind]
    require(xy is not None, 'missing geometry anchor')

    def visit(part, level):
        if not level:
            position(part)
            return
        require(part, 'empty geometry')
        if level == 1:
            if kind.endswith('Polygon'):
                require(len(part) >= 4 and part[0] == part[-1], 'open polygon')
            else:
                require(len(part) >= 2, 'short line')
        for child in part:
            visit(child, level - 1)

    visit(geom['coordinates'], depth)
    return kind


def audit_exports(index, entities, flows):
    """Compare every reported partner row with the independently stored directed edges."""
    from decimal import Decimal
    seen = set()
    for edge in index['relations']:
        if edge['source_id'] != 'topic:exports' and edge['type'] != '货物出口':
            continue
        origin, destination = pair = edge['country'], edge['host']
        require(origin in entities and destination in entities and origin != destination
                and edge['type'] == '货物出口' and edge['source_id'] == 'topic:exports'
                and edge['object_id'] == 'topic:exports:' + destination
                and edge['id'] == f'trade:{origin}:{destination}:2025'
                and edge['unit'] == 'USD' and edge['date'] == '2025', edge['id'])
        value = Decimal(edge['value'])
        require(pair not in seen and value.is_finite() and value >= 0
                and flows.get(pair) == edge['value'], pair)
        seen.add(pair)
    require(seen == flows.keys() and len(seen) == index['relation_coverage'].get('trade', 0),
            'reported exports, including explicit zeroes')


def audit_relations(index, entities, targets):
    edges, report = index['relations'], index['relation_coverage']
    require(len(edges) == report['count'] == len({e['id'] for e in edges}), 'relation ids')
    for field, key in [('type', 'by_type'), ('source_id', 'by_source')]:
        require(Counter(e[field] for e in edges) == report[key], key)
    groups = defaultdict(Counter)
    for e in edges:
        sid = e['source_id']
        src = index['relation_sources'][sid]
        require(src['license'] and re.fullmatch('[0-9a-f]{64}', src['sha256'])
                and e['source_url'].startswith(('http://', 'https://')), sid)
        require(e['country'] in entities and (e['host'] is None or e['host'] in entities), sid)
        require(targets.get(e['object_id']) == (sid, e['host'] or e['country'])
                or (e['type'] == '拟议军售' and targets.get(e['object_id']) == (sid, e['country'])), e['id'])
        if sid == 'crs_2024':
            require(e['historical'] and e['date'] == '2024-07-10' and e['country'] == 'USA'
                    and e['host'] and e['type'] == '管理或使用', sid)
        if sid == 'nato':
            require(e['type'] == '成员' and e['organization_id'] == sid and e['valid_from'], sid)
        if sid == 'dsca-25-08':
            require(e['status'] == '拟议' and e['type'] == '拟议军售'
                    and (e['country'], e['host']) == ('USA', 'JPN'), sid)
        stats = groups[sid]
        stats['relations'] += 1
        for key in ('operator', 'ownership', 'valid_from', 'valid_to', 'host', 'historical'):
            stats[key] += int(bool(e.get(key)))
    return dict(coverage=report, sources=index['relation_sources'], populated=groups)


def vectors(site, files, index, entities):
    version = index.pop('cacheVersion')
    payload = json.dumps(index, ensure_ascii=False, separators=(',', ':'), allow_nan=False)
    require(index['version'] == 2 and hashlib.sha256(payload.encode()).hexdigest() == version, 'cacheVersion')
    categories = {c['id']: c for c in index['categories']}
    coverage = index['coverage']
    require(len(categories) == len(index['categories']), 'duplicate layer')
    layers = {key: {field: Counter() for field in
                    ('entities', 'geometry', 'precision', 'dates', 'status', 'observations', 'sources')}
              for key in categories}
    sources, aliases, targets, flows = {}, {}, {}, {}
    pending = Counter()
    seen, refs, used = set(), set(), set()
    target_ids = {e['object_id'] for e in index['relations']}
    chunks = []
    sizes, tags, topics = Counter(), Counter(), Counter()
    for chunk in index['chunks']:
        name, key = chunk['file'], chunk['key']
        require(name == f'map-platform-country-{key}.js' and name not in used
                and files[name]['sha256'] == chunk['sha256'], name)
        used.add(name)
        rows = script(site / name, 'MAP_PLATFORM_CHUNKS', key)
        require(len(rows) == chunk['count'] > 0, name)
        category, country = rows[0]['category'], rows[0]['country']
        require(chunk['categories'] == [category] and chunk['countries'] == [country]
                and country in entities, name)
        layer = layers[category]
        sizes[category] += files[name]['bytes']
        by_source, locations = Counter(), 0
        for row in rows:
            uid, p = row['id'], row['properties']
            require(uid and uid not in seen and (row['category'], row['country']) == (category, country), name)
            seen.add(uid)
            sid = p['source_id']
            if sid == 'topic:exports':
                require(uid == 'topic:exports:' + country and row['coordinates'] is None, uid)
                for origin, (amount, flag) in p['出口方明细'].items():
                    require(origin in entities and origin != country, (origin, country))
                    if amount is not None:
                        flows[origin, country] = amount
            if uid in target_ids:
                targets[uid] = (sid, country)
            if 'coordinate_provenance' in p:
                p.update(index['sources'][sid]['defaults'])
            sha, license_text = p['source_sha256'], p['license']
            require(re.fullmatch('[a-f0-9]{64}', sha) and license_text and p['retrieved']
                    and p['source_record_id'] and row['source_url'].startswith(('http://', 'https://')), sid)
            if sid.startswith('topic:'):
                topic = sid[6:]
                topics[topic] += 1
                src = index['topicSources'][topic]
                require((src['category'], src['sha256'], src['license'], src['url']) ==
                        (category, sha, license_text, row['source_url']), sid)
            elif sid in index['vectorLayers']['sources']:
                src = index['vectorLayers']['sources'][sid]
                require((src['category'], src['sha256'], src['license']) == (category, sha, license_text), sid)
            if 'topic_tags' in p:
                tag = p['topic_tags']
                match = [k for k, v in index['topicSources'].items() if v.get('label') == tag['label']]
                require(len(match) == 1, 'topic tag')
                src = index['topicSources'][match[0]]
                require(src['ror_ids'][row['name']] == uid and tag['sha256'] == src['sha256']
                        and tag['license'] == src['license'], 'tag provenance')
                tags[match[0]] += 1
            for field in ('entity_id', 'district_id'):
                if p.get(field):
                    refs.add(p[field])
            for evidence in p.get('identity_evidence', []):
                review = evidence['review']
                pair = review['primary'], review['secondary']
                other = pair[1] if uid == pair[0] else pair[0]
                require(uid in pair and evidence['record']['id'] == other, 'identity evidence')
                if review['decision'] == 'merge':
                    require(uid == pair[0], 'alias direction')
                    aliases[pair[1]] = uid
                else:
                    require(review['decision'] == 'pending', 'decision')
                    pending[pair] += 1
                    refs.update(pair)
            kind = geometry_kind(row)
            locations += int(kind != 'missing')
            by_source[sid] += 1
            source_key = category + '/' + sid
            spec = dict(source_id=sid, title=row['source'], source_sha256=sha, license=license_text,
                        license_url=p.get('license_url'), retrieved=p['retrieved'], version=p.get('version'),
                        example_url=row['source_url'], note=p.get('source_note'))
            prior = sources.setdefault(source_key, spec)
            require(prior['source_sha256'] == sha and prior['license'] == license_text, source_key)
            layer['sources'][source_key] += 1
            layer['entities'][country] += 1
            layer['geometry'][kind] += 1
            layer['precision'][row['precision']] += 1
            layer['dates'][row['date'] or '未注明'] += 1
            layer['status'][row.get('status') or '未注明'] += 1
            for obs in row.get('observations', []):
                require(numeric(obs['value']) and obs['unit'] and obs['source']['id'] == sid, uid)
                layer['observations'][f"{obs['key']} / {obs['unit']} / {obs['date'] or '时期未知'}"] += 1
        chunks.append(dict(file=name, category=category, entity=country, records=len(rows), located=locations,
                           sources=dict(by_source), **files[name]))
    require(used == {n for n in files if n.startswith('map-platform-country-')}, 'orphan chunks')
    require(refs <= seen and aliases == index['aliases'] and seen.isdisjoint(aliases)
            and len(aliases) == coverage['merged_records'], 'cross references')
    require(len(pending) == coverage['pending_pairs'] and all(n == 2 for n in pending.values()), 'pending')
    require(topics == coverage.get('topic_records', {}), 'topics')
    audit_exports(index, entities, flows)
    for key, spec in index.get('topicSources', {}).items():
        if 'ror_ids' in spec:
            require(tags[key] == len(spec['ror_ids']), key)
    for key, layer in layers.items():
        cat = categories[key]
        n = sum(layer['entities'].values())
        found = n - layer['geometry']['missing']
        require(n == cat['objects'] and len(layer['entities']) == cat['regions']
                and found == cat['located'] and cat['count'] - found == cat['unlocated']
                and sizes[key] == cat['bytes'] and cat['count'] >= n, key)
        layer.update(objects=n, located=found, count_only=cat['count']-n, bytes=sizes[key],
                     located_pct=round(100 * found / n, 4) if n else None)
    total = len(seen)
    located = sum(layer['located'] for layer in layers.values())
    extra = sum(layer['count_only'] for layer in layers.values())
    require(total == coverage['objects'] and located == coverage['mapped_objects'] == coverage['located']
            and total - located == coverage['unlocated_objects'] and extra == coverage['supplement_records']
            and coverage['unique_records'] == total + extra == located + coverage['unlocated']
            and total + extra + len(aliases) + coverage['duplicate_records'] == coverage['records'], 'totals')
    return dict(cacheVersion=version, coverage=coverage, layers=layers, sources=sources, chunks=chunks,
                vector_layers=index['vectorLayers'], vector_evidence=index['vectorEvidence'],
                topic_sources=index.get('topicSources', {}), tags=tags,
                relations=audit_relations(index, entities, targets))


def tile_stats(tile, population, gray=False):
    count = tile['width'] * tile['height']
    values = tile['values']
    require(count == len(values) > 0 and tile['dx'] > 0 > tile['dy'], 'raster dimensions')
    valid = [v for v in values if v is not None]
    require(all(numeric(v) and (not population or v >= 0) for v in valid), 'raster value')
    if gray:
        require(all(type(v) is int and 0 <= v <= 255 for v in valid), 'display gray')
    contributions = tile.get('contributions')
    if contributions is not None:
        require(len(contributions) == count and all(type(n) is int and n >= 0 and (n == 0) == (v is None)
                for n, v in zip(contributions, values)), 'population contributions')
    return dict(records=count, located=len(valid), zero=valid.count(0), contributions=sum(contributions or []),
                persons=math.fsum(valid) if population else None)


def rasters(site, files):
    index = script(site / 'map-raster-index.js', 'MAP_RASTER_INDEX')
    result, used = {}, set()
    for d in index['datasets']:
        name = d['id']
        require(d['license'] and d['source'] and name not in result, name)
        tif = {'elevation': 'world_elevation.tif', 'population-jpn': 'jp_population_grid.tif'}.get(name)
        require(re.fullmatch('[0-9a-f]{64}', d['sha256']), name)
        if tif:
            require(files[tif]['sha256'] == d['sha256'], tif)
        if name == 'night':
            require(d['visualOnly'] is True and d['quantity'] == 'display_gray' and d['unit'] == 'gray8'
                    and d['maskSha256'] == files['world.geojson']['sha256'], 'night image provenance')
        chunks = []
        for c in d.pop('chunks'):
            filename = c['file']
            require(filename == f"map-raster-{c['key']}.js" and filename not in used, filename)
            used.add(filename)
            tile = script(site / filename, 'MAP_RASTER_TILES', c['key'])
            stats = tile_stats(tile, name.startswith('population-'), name == 'night')
            chunks.append(dict(file=filename, **files[filename], **stats))
        require(chunks, name)
        for field in ('records', 'located', 'zero', 'contributions'):
            d[field] = sum(c[field] for c in chunks)
        if name.startswith('population-'):
            d['persons'] = math.fsum(c['persons'] for c in chunks)
        if name == 'population-world':
            sources = d['sources'].values()
            require(all(re.fullmatch('[0-9a-f]{64}', src['sha256']) and src['url'].startswith('https://')
                        for src in sources) and sum(src['valid'] for src in sources) == d['contributions']
                    and math.isclose(math.fsum(src['persons'] for src in sources), d['persons'], rel_tol=1e-10),
                    'population totals')
        result[name] = dict(**d, chunks=chunks)
    require(used == {n for n in files if re.fullmatch(r'map-raster-.+-\d+-\d+\.js', n)}, 'raster files')
    return result


def generate(site, output):
    site, output = site.resolve(), output.resolve()
    require(not output.exists() and not output.is_relative_to(site), 'choose a new directory outside site')
    files = verify_manifest(site)
    for pattern in ('map-platform-country-*.js', 'map-raster-*-*-*.js'):
        require(all(p.name in files for p in site.glob(pattern)), 'unlisted ' + pattern)
    for name in ('atlas.sqlite', 'map-platform-index.js', 'map-raster-index.js'):
        require(name in files, name)
    entities, db = database(site, files)
    report = vectors(site, files, script(site / 'map-platform-index.js', 'MAP_PLATFORM_INDEX'), entities)
    grids = rasters(site, files)
    summary = dict(site_manifest_sha256=digest(site / 'SHA256SUMS.txt'), files=len(files),
                   bytes=sum(f['bytes'] for f in files.values()), entities=len(entities),
                   layers=len(report['layers']), object_chunks=len(report['chunks']),
                   research_objects=report['coverage']['objects'], research_relations=report['relations']['coverage']['count'],
                   independently_cleared_for_redistribution=dict(objects=0, relations=0, rasters=0),
                   decision='Local research only. No independent distribution clearance assessed.',
                   coverage=report['coverage'], topic_tags=report['tags'],
                   rasters={k: dict(valid=v['located'], cells=v['records'], chunks=len(v['chunks']))
                            for k, v in grids.items()})
    output.mkdir(parents=True)
    with (output / 'coverage.csv').open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['layer', 'objects', 'located', 'located_pct', 'count_only',
                         'regions', 'dates', 'by_entity', 'by_source', 'license_by_source'])
        for name, layer in sorted(report['layers'].items()):
            licenses = {key: report['sources'][key]['license'] for key in layer['sources']}
            writer.writerow([name, layer['objects'], layer['located'], layer['located_pct'],
                             layer['count_only'], len(layer['entities']),
                             *(json.dumps(values, sort_keys=True, ensure_ascii=False)
                               for values in [layer['dates'], layer['entities'], layer['sources'], licenses])])
    for name, data in [('summary', summary), ('inventory', dict(**report, summary=summary, rasters=grids,
                                                               files=files, database=db))]:
        with (output / (name + '.json')).open('x', encoding='utf8') as f:
            json.dump(data, f, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
    with (output / 'inventory.csv').open('x', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow(['kind', 'layer', 'entity', 'file', 'bytes', 'sha256', 'records', 'located_or_valid',
                         'source_id', 'source_records', 'license', 'source_sha256', 'independent_clearance'])
        for c in report['chunks']:
            for sid, n in c['sources'].items():
                src = report['sources'][c['category'] + '/' + sid]
                writer.writerow(['object', c['category'], c['entity'], c['file'], c['bytes'], c['sha256'],
                                 c['records'], c['located'], sid, n, src['license'], src['source_sha256'], 'unverified'])
        for key, d in grids.items():
            for c in d['chunks']:
                writer.writerow(['raster', key, '', c['file'], c['bytes'], c['sha256'], c['records'], c['located'],
                                 d['source'], c['records'], d['license'], d['sha256'], 'unverified'])
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(generate(args.site, args.output), ensure_ascii=False))

