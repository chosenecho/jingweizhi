"""Offline map licensing ledger. A successful audit grants no distribution rights."""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path

# The inventory reader lives with the project's integration checks. Load it only
# for the audit command, never when building or assembling the standalone site.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))


# Review queue only. Pin provider metadata AND the actual derived chunks. See
# MAP_LICENSE_V13.md. New sources and revisions never inherit a provider's status.
REVIEW_PINS = {
    '城区/urban': 'acf38f9e2b315c86ac26bcac0368afdcf474088fff8e62bf5dccb94cb96eeaf8',
    '河流/rivers': '617fd6809c895fd613badbcd88757658e827ce9fbb7980d8ac5e78cd235f5c64',
    '湖泊/lakes': 'b918fb99d3441d9b7bfe15323572786a7bb79ebf442022e1cb440e7391bb145d',
}
# No signed-off distribution records exist. No CLI or site-provided overrides.
APPROVALS = frozenset()
KINDS = ('objects', 'relations', 'rasters')


def fingerprint(data):
    payload = json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(payload.encode()).hexdigest()


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def evidence_hashes(paths, site, *, by_path=None):
    """Do not write file names or local paths from private evidence into reports."""
    hashes = {}
    site = site.resolve()
    for arg in paths:
        root = Path(arg).resolve(strict=True)
        for path in root.iterdir() if root.is_dir() else [root]:
            if path.is_file() and not path.is_symlink():
                if path.resolve().is_relative_to(site):
                    raise ValueError('Candidate site cannot serve as independent evidence')
                sha = digest(path)
                hashes[sha] = path
                if by_path is not None:
                    by_path[path] = sha
    return hashes


def unique_index(records, key):
    indexed = {}
    for record in records:
        value = record[key]
        if not value or value in indexed:
            raise ValueError('Empty or duplicate ' + key)
        indexed[value] = record
    return indexed


def verify_original(name, item, files):
    """Use only files actually scanned. Never open a path supplied by the inventory."""
    receipt = item.get('receipt', {})
    candidates = [path for path in files if path.name == name]
    raw = candidates[0] if len(candidates) == 1 else None
    actual = files.get(raw)
    sidecar = raw.with_name(name + '.meta') if raw else None
    meta = None
    if sidecar in files:
        try:
            meta = json.loads(sidecar.read_bytes())
        except (ValueError, OSError):
            pass
    checks = {
        'international_receipt': item.get('role') == 'international' and receipt.get('id') == name,
        'original_present': bool(candidates),
        'unique_original': len(candidates) <= 1,
        'original_size': raw is not None and raw.stat().st_size == item.get('size') == receipt.get('size'),
        'original_sha256': actual is not None and actual == receipt.get('sha256'),
        'sidecar': item.get('sidecar') == '.meta' and bool(receipt) and meta == receipt,
    }
    return actual, checks


def metric_links(database, files, lock_bytes):
    sources = unique_index(database['source_tables'].get('source', []), 'id')
    metrics = unique_index(database['metrics'], 'id')
    receipts = unique_index(json.loads(lock_bytes)['files'], 'path') if lock_bytes else {}
    originals, links = {}, {}
    families, failures = Counter(), Counter()
    for mid, metric in metrics.items():
        source = sources.get(mid, {})
        name = metric.get('source_file') or ''
        item = receipts.get('sources/' + name, {})
        receipt = item.get('receipt', {})
        if name not in originals:
            originals[name] = verify_original(name, item, files)
        actual, original_checks = originals[name]
        sha = source.get('sha256')
        checks = {
            'linked_id': mid in sources,
            'locked_file': bool(item),
            'url': bool(source.get('url')) and source['url'] == receipt.get('url'),
            'retrieved': bool(source.get('fetched')) and source['fetched'] == receipt.get('retrieved'),
            'source_sha256': bool(sha) and sha == receipt.get('sha256'),
            'direct_consistency': not metric.get('sha256') or metric['sha256'] == sha,
            **original_checks,
        }
        failed = [key for key, passed in checks.items() if not passed]
        failures.update(failed)
        family = metric.get('family') or 'unknown'
        if not failed:
            families[family] += 1
        links[mid] = dict(family=family, source_file=name, linked_sha256=sha,
                          receipt_sha256=receipt.get('sha256'), actual_sha256=actual,
                          matched=not failed, failed=failed)
    summary = dict(rows=len(metrics), matched=sum(families.values()), by_family=families,
                   without_direct_digest=sum(not m.get('sha256') for m in metrics.values()),
                   document_urls=sum(bool(m.get('doc_url')) for m in metrics.values()),
                   terms_urls=sum(bool(m.get('terms_url')) for m in metrics.values()),
                   originals=len(originals), verified_originals=sum(all(c.values()) for _, c in originals.values()),
                   failures=failures, source_lock_sha256=hashlib.sha256(lock_bytes).hexdigest() if lock_bytes else None)
    return summary, links


def check_evidence(spec, hashes):
    """Missing bytes are recorded. An internally contradictory hash chain is invalid."""
    expected = spec.get('source_sha256') or spec.get('sha256')
    parts = spec.get('files') or {}
    if spec.get('pages') and 'metadataSha256' in spec:
        # WPI combines raw response bodies in offset order, unlike topic tables.
        pages = spec['pages']
        parts = {str(page['offset']): page['sha256'] for page in pages}
        if len(parts) != len(pages) or [int(x) for x in parts] != sorted(map(int, parts)):
            raise ValueError('Invalid coordinate evidence order')
        if all(sha in hashes for sha in parts.values()):
            combined = hashlib.sha256()
            for sha in parts.values():
                combined.update(hashes[sha].read_bytes())
            if combined.hexdigest() != expected:
                raise ValueError('Coordinate evidence digest mismatch')
    elif parts:
        ordered = [parts[name] for name in sorted(parts)]
        if not all(re.fullmatch('[a-f0-9]{64}', v) for v in ordered):
            raise ValueError('Invalid evidence digest')
        combined = ordered[0] if len(parts) == 1 else hashlib.sha256(''.join(ordered).encode()).hexdigest()
        if combined != expected:
            raise ValueError('Composite evidence digest mismatch')
    else:
        parts = {'input': expected}
    missing = sorted(name for name, value in parts.items() if value not in hashes)
    return dict(sha256=expected, parts=len(parts), missing=missing, matched=not missing)


def source_row(kind, key, count, spec, hashes):
    evidence = check_evidence(spec, hashes)
    fields = dict(license=spec.get('license') or spec.get('terms'),
                  license_url=spec.get('license_url') or spec.get('terms_url'),
                  url=spec.get('url') or spec.get('example_url'),
                  retrieved=spec.get('retrieved') or spec.get('fetched'),
                  version=spec.get('version'), date=spec.get('date') or spec.get('released') or spec.get('issued'),
                  title=spec.get('title') or spec.get('org') or spec.get('source') or spec.get('name'))
    gaps = [name for name, value in fields.items() if not value]
    if not evidence['matched']:
        gaps.append('evidence')
    return dict(kind=kind, key=key, count=count, **fields, evidence=evidence, gaps=gaps,
                review_candidate=False, cleared=False, reason='not_allowlisted')


def decide_object(row, spec, vector, chunks, manifest):
    key = row['key']
    if key not in REVIEW_PINS:
        return
    stamp = fingerprint([spec, vector, sorted(chunks)])
    row['review_sha256'] = stamp
    if REVIEW_PINS[key] != stamp:
        row['reason'] = 'revision_changed'
    elif not row['evidence']['matched']:
        row['reason'] = 'evidence_missing'
    else:
        row['review_candidate'] = True
        row['cleared'] = (manifest, key, stamp) in APPROVALS
        row['reason'] = 'approved' if row['cleared'] else 'independent_review_pending'


def supplemental(site, inv, script):
    """Collect secondary evidence not present in the primary-source totals."""
    records = {}

    def add(role, spec):
        records[role + '/' + fingerprint(spec)] = spec

    for chunk in inv['chunks']:
        path = site / chunk['file']
        payload = path.read_bytes()
        if not any(token in payload for token in (b'"classification"', b'"coordinate_source"', b'"identity_evidence"')):
            continue
        key = path.stem.removeprefix('map-platform-country-')
        for obj in script(path, 'MAP_PLATFORM_CHUNKS', key):
            props = obj['properties']
            coord = props.get('coordinate_provenance') or {}
            for item in (props, coord):
                if isinstance(item.get('classification'), dict):
                    add('classification', item['classification'])
            provider = coord.get('coordinate_source')
            if isinstance(provider, dict):
                add('coordinates', provider)
                for page in provider.get('pages', []):
                    add('coordinate_page', page)
                if 'metadataSha256' in provider:
                    add('coordinate_metadata', dict(url=provider.get('metadataUrl'), sha256=provider['metadataSha256']))
            for evidence in props.get('identity_evidence', []):
                add('identity_source', evidence['source'])
                review = evidence['review']
                for tag in ('official', 'detail'):
                    if tag + '_sha256' in review:
                        add('identity_' + tag, dict(sha256=review[tag + '_sha256'],
                                                   url=review.get(tag + '_url'), retrieved=review.get(tag + '_retrieved')))
                redirect = review.get('redirect')
                if redirect:
                    for tag, field in [('header', 'url'), ('homepage', 'location')]:
                        add('redirect_' + tag, dict(sha256=redirect[tag + '_sha256'], url=redirect['header'][field],
                                                   retrieved=redirect['header']['retrieved']))
    return records


def ledger(inv, hashes, extra=None, *, files=None, lock_bytes=None):
    summary = inv['summary']
    manifest = summary['site_manifest_sha256']
    rows, layers = [], {}
    for category, layer in inv['layers'].items():
        chunks = [c['sha256'] for c in inv['chunks'] if c['category'] == category]
        grouped = []
        for key, count in layer['sources'].items():
            spec = inv['sources'][key]
            sid = spec['source_id']
            if key != category + '/' + sid:
                raise ValueError('Invalid source key ' + key)
            vector = inv['vector_layers']['sources'].get(sid)
            topic = inv['topic_sources'].get(sid[6:]) if sid.startswith('topic:') else None
            row = source_row('objects', key, count, topic or vector or spec, hashes)
            if topic or vector:
                provider = topic or vector
                if (provider['sha256'], provider['license']) != (spec['source_sha256'], spec['license']):
                    raise ValueError('Source metadata mismatch ' + key)
            decide_object(row, spec, vector, chunks, manifest)
            grouped.append(row)
        if sum(r['count'] for r in grouped) != layer['objects']:
            raise ValueError('Layer totals ' + category)
        rows.extend(grouped)
        layers[category] = dict(research=layer['objects'], count_only=layer['count_only'],
                                review_candidates=sum(r['count'] for r in grouped if r['review_candidate']),
                                cleared=sum(r['count'] for r in grouped if r['cleared']))
    if {r['key'] for r in rows} != set(inv['sources']):
        raise ValueError('Unaccounted object source')
    for key, spec in inv['topic_sources'].items():
        if key in inv['tags']:
            rows.append(source_row('tags', key, inv['tags'][key], spec, hashes))
    rel = inv['relations']
    for key, spec in rel['sources'].items():
        rows.append(source_row('relations', key, rel['coverage']['by_source'].get(key, 0), spec, hashes))
    for name, raster in inv['rasters'].items():
        rows.append(source_row('rasters', name, 1, raster, hashes))
        for key, spec in raster.get('sources', {}).items():
            rows.append(source_row('raster_inputs', name + '/' + key, 1, spec, hashes))
        if 'originalSha256' in raster:
            rows.append(source_row('raster_inputs', name + '/original', 1,
                                   dict(raster, sha256=raster['originalSha256']), hashes))
    for name, sha in inv['vector_evidence'].items():
        rows.append(source_row('vector_inputs', name, 1, dict(sha256=sha), hashes))
    for key, spec in sorted((extra or {}).items()):
        rows.append(source_row('secondary', key, 1, spec, hashes))
    for table, records in inv['database']['source_tables'].items():
        for index, record in enumerate(records):
            key = '/'.join([table, str(index), str(record.get('entity', '')), str(record['id'])])
            rows.append(source_row('database', key, 1, record, hashes))
    link_summary, links = metric_links(inv['database'], files or {}, lock_bytes)
    for metric in inv['database']['metrics']:
        row = source_row('metrics', metric['id'], 1, metric, hashes)
        row.update(original=links[metric['id']], doc_url=metric.get('doc_url'))
        rows.append(row)
    totals = dict(objects=summary['research_objects'], relations=summary['research_relations'],
                  rasters=len(summary['rasters']))
    balances = {}
    for kind in KINDS:
        selected = [r for r in rows if r['kind'] == kind]
        if sum(r['count'] for r in selected) != totals[kind]:
            raise ValueError('Unbalanced ' + kind)
        cleared = sum(r['count'] for r in selected if r['cleared'])
        balances[kind] = dict(research=totals[kind], cleared=cleared, excluded=totals[kind]-cleared,
                              review_candidates=sum(r['count'] for r in selected if r['review_candidate']))
    counts = Counter(r['kind'] for r in rows)
    matches = Counter(r['kind'] for r in rows if r['evidence']['matched'])
    # Neither whole-site packages nor mixed shards follow from per-source decisions.
    return dict(site_manifest_sha256=manifest, balances=balances, layers=layers, metric_links=link_summary,
                evidence={k: dict(rows=n, matched=matches[k]) for k, n in counts.items()},
                reasons=Counter(r['reason'] for r in rows), release_allowed=False,
                release_files=[], restriction='local_research_only'), rows


def generate(site, inventory, output, *, evidence=(), require_release=False, source_lock=None):
    from tests.integration import map_inventory
    site, inventory, output = (Path(p).resolve() for p in (site, inventory, output))
    if inventory.is_dir():
        inventory /= 'inventory.json'
    if output.exists() or output.is_relative_to(site):
        raise ValueError('Choose a new output directory outside the site')
    inv = json.loads(inventory.read_bytes())
    # A copied manifest digest alone would allow edits to declared license text.
    with tempfile.TemporaryDirectory(dir=output.parent if output.parent.is_dir() else None) as tmp:
        fresh = Path(tmp) / 'replay'
        map_inventory.generate(site, fresh)
        if fingerprint(json.loads((fresh / 'inventory.json').read_bytes())) != fingerprint(inv):
            raise ValueError('Inventory differs from site replay')
    lock = Path(source_lock) if source_lock is not None else Path(__file__).resolve().parents[3] / 'sources.lock.json'
    if lock.resolve().is_relative_to(site):
        raise ValueError('Candidate site cannot provide the source lock')
    lock_bytes = lock.read_bytes() if source_lock is not None or lock.exists() else None
    files = {}
    hashes = evidence_hashes(evidence, site, by_path=files)
    summary, rows = ledger(inv, hashes, supplemental(site, inv, map_inventory.script),
                           files=files, lock_bytes=lock_bytes)
    summary.update(inventory_sha256=digest(inventory), distinct_evidence_hashes=len(hashes),
                   notices={k: v for k, v in inv['files'].items() if 'LICENSE' in k.upper()})
    output.mkdir(parents=True)
    for name, data in [('summary', summary), ('sources', rows)]:
        with (output / (name + '.json')).open('x', encoding='utf8') as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2, sort_keys=True, allow_nan=False)
    if require_release and not summary['release_allowed']:
        raise PermissionError('Distribution blocked. See ' + str(output / 'summary.json'))
    return summary


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for option in ('site', 'inventory', 'output'):
        parser.add_argument('--' + option, type=Path, required=True)
    parser.add_argument('--evidence', action='append', default=[], type=Path)
    parser.add_argument('--source-lock', type=Path)
    parser.add_argument('--require-release', action='store_true')
    try:
        print(json.dumps(generate(**vars(parser.parse_args())), ensure_ascii=False))
    except PermissionError as exc:
        parser.exit(1, str(exc) + '\n')
