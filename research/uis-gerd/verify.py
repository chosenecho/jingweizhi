"""Replay the local UIS source and compare it to both the curated and site series."""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.jingweizhi.indicators.build import parse
from src.jingweizhi.sources import uis


def verify(site, evidence):
    source = uis.load()
    raw = evidence / source['file']
    receipt = json.loads(raw.with_suffix('.json.meta').read_bytes())
    terms = evidence / 'uis-terms.html'
    if (receipt['sha256'] != source['sha'] or receipt['url'] != source['url']
            or receipt['retrieved'][:10] != source['extracted']
            or hashlib.sha256(terms.read_bytes()).hexdigest() != source['doc_sha']):
        raise ValueError('UIS receipt or terms mismatch')
    world = parse(site / 'nations.js')
    if uis.extract(raw.read_bytes(), world['ent']) != source:
        raise ValueError('Curated data is inconsistent with UIS evidence')
    strength = parse(site / 'strength-data.js')
    item, = [m for m in strength['extra'] if m['id'] == uis.CODE]
    if any(item.get(k) != v for k, v in source.items()):
        raise ValueError('Site UIS series or attribution differs from curated input')
    ranks = strength['metrics'][uis.CODE]['rankings']
    countries = set(strength['countries'])
    for year in range(2021, 2026):
        expected = sorted(((iso, value, flag) for iso, y, value, flag in source['values']
                           if iso in countries and y == year), key=lambda row: (-row[1], row[0]))
        actual = [(row['id'], row['value'], row['flag']) for row in ranks[str(year)]]
        if expected != actual:
            raise ValueError(f'Unexpected UIS ranking values in {year}')
    return Counter(y for _, y, _, _ in source['values'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--site', type=Path, required=True)
    parser.add_argument('--evidence', type=Path, default=ROOT/'evidence/sources/uis-gerd-202611')
    args = parser.parse_args()
    print(json.dumps(verify(args.site, args.evidence), sort_keys=True))
