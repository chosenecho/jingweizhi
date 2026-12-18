"""Offline audit of published identities, collision candidates and party evidence."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlsplit

from .map_relations import build_relations
from .map_vectors import IDENTITIES, review_identities


def digest(raw):
    return sha256(raw).hexdigest()


def verify_redirects(decisions, evidence, details):
    """Compare extracted HTTP fields and both archived homepages with adopted hashes."""
    pairs = {p['primary']: p for p in decisions['decisions']}
    for key, proof in decisions['redirects'].items():
        pair = pairs[key]
        name = key.removeprefix('ror:')
        page = (details / name).read_bytes()
        header = (evidence / (name + '.json')).read_bytes()
        if (digest(page) != pair['detail_sha256']
                or proof['header']['url'] not in re.findall('href="(https?://[^"]+)"', page.decode())
                or digest(header) != proof['header_sha256'] or json.loads(header) != proof['header']):
            raise ValueError('Incorrect archived redirect: ' + key)
        for url in (proof['header']['url'], pair['ror_website']):
            domain = urlsplit(url).hostname.removeprefix('www.')
            if digest((evidence / (domain + '.html')).read_bytes()) != proof['homepage_sha256']:
                raise ValueError('Incorrect archived homepage: ' + key)


def iter_rows(site, index):
    for chunk in index['chunks']:
        filename = 'map-platform-country-' + chunk['key'] + '.js'
        if filename != chunk['file'] or not re.fullmatch(r'[A-Za-z0-9-]+', chunk['key']):
            raise ValueError('Unexpected shard path')
        raw = (site / filename).read_bytes()
        if digest(raw) != chunk['sha256']:
            raise ValueError('Bad shard digest: ' + filename)
        rows = json.loads(raw.decode().split(']=', 1)[1].removesuffix(';'))
        if len(rows) != chunk['count']:
            raise ValueError('Bad shard size: ' + filename)
        yield from rows


def normalize(name):
    return ''.join(c for c in unicodedata.normalize('NFKC', name).casefold() if c.isalnum())


def party_groups(edges, objects, aliases):
    """Keep independent assertions. Never infer a joint right from the number of parties."""
    grouped = defaultdict(list)
    seen = set()
    for edge in edges:
        key = aliases.get(edge['object_id'], edge['object_id'])
        if key not in objects or edge['id'] in seen:
            raise ValueError('Broken relation: ' + edge['id'])
        seen.add(edge['id'])
        if edge['type'] in ('目录关联', '管理或使用'):
            if edge['host'] != objects[key]['host']:
                raise ValueError('Host mismatch: ' + edge['id'])
            grouped[key].append({k: edge.get(k) for k in
                                 ('id', 'country', 'operator', 'ownership', 'historical', 'source_id', 'date')})
    return {k: rows for k, rows in sorted(grouped.items())}


def audit(rows, aliases, reviews, edges, directory_keys=None):
    objects, keys = {}, {}
    names, points = defaultdict(list), defaultdict(list)
    by_source = Counter()
    located = 0
    for row in rows:
        props = row['properties']
        key, source = row['id'], props['source_id']
        record = (source, props['source_record_id'])
        if not all(record) or key in objects or key in aliases or record in keys:
            raise ValueError('Invalid or duplicate source identity: ' + key)
        if props.get('identity_evidence', []) != reviews.get(key, []):
            raise ValueError('Inconsistent review evidence: ' + key)
        keys[record] = key
        by_source[source] += 1
        objects[key] = dict(id=key, host=row['country'], category=row['category'], source=source,
                            name=row['name'], precision=row.get('precision'))
        name = normalize(row['name'])
        if name:
            names[row['country'], name].append(key)
        if row.get('coordinates') is not None:
            located += 1
            points[tuple(row['coordinates'])].append(key)
    if (set(aliases.values()) | set(reviews)) - objects.keys():
        raise ValueError('Missing reviewed object')
    if directory_keys is not None:
        for record in directory_keys:
            if record[1] not in aliases and keys.get(record) != record[1]:
                raise ValueError('Missing original source identity: ' + record[1])
    parties = party_groups(edges, objects, aliases)
    counts = Counter()
    candidates = []
    joint_candidates = []
    for criterion, groups in [('host_name', names), ('anchor', points)]:
        counts[criterion + '_cross_same_layer'] = 0
        for ids in groups.values():
            if len(ids) < 2:
                continue
            group = [objects[k] for k in sorted(ids)]
            cross = len({o['source'] for o in group}) > 1
            counts[criterion + ('_cross' if cross else '_within')] += 1
            if cross:
                sources = defaultdict(set)
                for obj in group:
                    sources[obj['category']].add(obj['source'])
                overlap = sorted(k for k, v in sources.items() if len(v) > 1)
                if overlap:
                    counts[criterion + '_cross_same_layer'] += 1
                candidates.append(dict(rule=criterion, shared_categories=overlap, objects=group))
                associated = [o['id'] for o in group if o['id'] in parties]
                if len({e['country'] for k in associated for e in parties[k] if e['country']}) > 1:
                    joint_candidates.append(dict(rule=criterion, ids=associated))
    multi = [k for k, group in parties.items() if len({e['country'] for e in group if e['country']}) > 1]
    return dict(objects=len(objects), located=located, unlocated=len(objects) - located,
                aliases=len(aliases), sources=dict(sorted(by_source.items())), groups=dict(counts),
                facility_objects=len(parties), multiple_user_countries=multi,
                potential_shared_use=joint_candidates), candidates, parties


def directory_records(directory):
    records = {}
    for row in directory['records']:
        key = row['source'], row['id']
        if records.setdefault(key, row) != row:
            raise ValueError('Conflicting source record: ' + row['id'])
    return set(records)


def run(site, output, evidence=None, details=None):
    decisions = json.loads(IDENTITIES.read_bytes())
    directory = json.loads((site / 'directory-data.js').read_text('utf8').split('=', 1)[1].rstrip(';\n'))
    aliases, reviews = review_identities(directory, decisions)
    source_keys = directory_records(directory)
    expected_edges = build_relations(directory)['relations']
    duplicates = len(directory['records']) - len(source_keys)
    del directory
    if evidence is not None:
        verify_redirects(decisions, evidence, details)
    raw = (site / 'map-platform-index.js').read_bytes()
    index = json.loads(raw.decode().split('=', 1)[1].rstrip(';\n'))
    if index['aliases'] != aliases:
        raise ValueError('Alias table mismatch')
    edges = {r['id']: r for r in index['relations']}
    if any(edges.get(r['id']) != r for r in expected_edges):
        raise ValueError('Missing or changed directory relationship')
    summary, candidates, parties = audit(iter_rows(site, index), aliases, reviews, index['relations'], source_keys)
    coverage = index['coverage']
    if (duplicates != coverage['duplicate_records']
            or summary['objects'] != coverage['objects'] or summary['located'] != coverage['mapped_objects']
            or summary['aliases'] != coverage['merged_records']
            or summary['objects'] + coverage['supplement_records'] + len(aliases)
            + coverage['duplicate_records'] != coverage['records']):
        raise ValueError('Coverage mismatch')
    summary.update(index_sha256=digest(raw), identities_sha256=digest(IDENTITIES.read_bytes()),
                   directory_keys=len(source_keys), duplicate_directory_keys=duplicates,
                   directory_relationships=len(expected_edges),
                   shards=len(index['chunks']), relations=len(index['relations']),
                   supplements=coverage['supplement_records'], archived_redirects_checked=evidence is not None)
    output.mkdir(exist_ok=False, parents=True)
    for name, data in [('summary', summary), ('candidates', candidates), ('parties', parties), ('aliases', aliases)]:
        (output / (name + '.json')).write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf8')
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--details', type=Path)
    args = parser.parse_args()
    if bool(args.evidence) != bool(args.details):
        parser.error('Provide --evidence and --details together')
    run(**vars(args))
