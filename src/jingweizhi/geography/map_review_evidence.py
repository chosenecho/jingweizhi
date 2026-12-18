"""Reproduce the reviewed organization evidence table from archived sources."""
import collections
import hashlib
import json
import re
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

from ..common.paths import ROOT
from .map_vectors import IDENTITIES, review_identities


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'Unverified snapshot: {path}')


def domain(url):
    return urlsplit(url).hostname.removeprefix('www.')


def replay(base, raw, research, output):
    """Rebuild facts, retaining only decisions made in the reviewed input."""
    review = json.loads(IDENTITIES.read_bytes())
    reviewed = {(p['primary'], p['secondary']): p for p in review['decisions']}
    directory = base / 'directory-data.js'
    verify(directory, 'e18dda318ecde27966c1dac0005b17e8b7ec5c4371ab9ed84f3993ed43fffd85')
    data = json.loads(directory.read_text('utf8').split('=', 1)[1].rstrip(';\n'))
    for key, filename in [('official-US-DOE', 'doe'), ('official-DE-HELMHOLTZ', 'helm')]:
        verify(research / 'relations-science-agent/raw' / filename, data['sources'][key]['sha256'])
    ror = research / 'ror.raw'
    verify(ror, review['ror_sha256'])
    with zipfile.ZipFile(ror) as archive:
        rows = json.loads(archive.read(next(n for n in archive.namelist() if n.endswith('.json'))))
    orgs = {'ror:' + x['id'].split('/')[-1]: x for x in rows}
    candidates = collections.defaultdict(list)
    for row in data['records']:
        if row['category'] == '科研组织':
            candidates[row['host'], row['name'].casefold()].append(row)
    result = []
    for group in candidates.values():
        if len({r['source'] for r in group}) < 2:
            continue
        left, right = sorted(group, key=lambda r: r['source'] != 'ror')
        pair = reviewed[left['id'], right['id']]
        official = right['arrangement'].split(' · ')[2]
        website = next(link['value'] for link in orgs[left['id']]['links'] if link['type'] == 'website')
        record = dict(primary=left['id'], secondary=right['id'], name=left['name'], ror_website=website,
                      official_url=official, official_sha256=data['sources'][right['source']]['sha256'])
        if right['source'] == 'official-DE-HELMHOLTZ':
            html = raw / left['id'][4:]
            verify(html, pair['detail_sha256'])
            links = re.findall('href="(https?://[^"]+)"', html.read_text('utf8'))
            if pair['official_domain'] not in {domain(link) for link in links}:
                raise ValueError('Missing center website: ' + left['id'])
            record.update(detail_sha256=pair['detail_sha256'], detail_retrieved=pair['detail_retrieved'])
        record.update(official_domain=pair['official_domain'], decision=pair['decision'])
        result.append(record)
    if result != review['decisions']:
        raise ValueError('Review no longer matches original evidence')
    review.update(decisions=result)
    review_identities(data, review)
    with output.open('x', encoding='utf8', newline='\r\n') as stream:
        stream.write(json.dumps(review, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('raw', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--research', type=Path, default=ROOT / 'research/round6')
    args = parser.parse_args()
    replay(args.base, args.raw, args.research, args.output)
