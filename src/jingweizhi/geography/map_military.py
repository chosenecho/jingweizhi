"""Validate adopted military facts and adapt them to the shared map object format."""
import copy
import json
import math
import re
from datetime import date
from ..common.paths import ROOT

DATA = ROOT / 'data/curated/map-military.json'
_REVIEWED = {
    'lockheed-aeronautics': ('8a9e3d0ced1e4340629bab1dc77afdf6c32554349b925700687d80396fe8fd00',
        'https://www.lockheedmartin.com/en-us/who-we-are/business-areas/aeronautics/virtual-site-tours.html', 'facts_only'),
    'dsca-25-08': ('f87b8fb520259f8f8a5612de5f34c1c68d05acd94cf5014ff4c040f0a8c26c8c',
        'https://www.govinfo.gov/content/pkg/FR-2026-01-13/html/2026-00446.htm', 'us_government_facts'),
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _date(value, optional=False):
    if optional and value is None:
        return
    _require(isinstance(value, str) and bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', value)), 'Invalid military date')
    date.fromisoformat(value)


def _country(value):
    return isinstance(value, str) and bool(re.fullmatch('[A-Z]{3}', value))


def _money(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def build_military(entities, data=None):
    """Return validated objects/relations, filtered to explicit existing entities.

    This adapter consumes a curated snapshot. Source hashes identify reviewed
    downloads. It never fetches originals or turns city names into coordinates.
    All records are validated before entity filtering, including excluded ones.
    """
    allowed = set(entities)
    _require(all(_country(code) for code in allowed), 'Invalid military entity scope')
    data = copy.deepcopy(data) if data is not None else json.loads(DATA.read_text(encoding='utf8'))
    _require(data.get('version') == 1, 'Unsupported military data version')
    sources = data['sources']
    for key, source in sources.items():
        _require(key in _REVIEWED, 'Unreviewed military source: ' + key)
        _require(tuple(source.get(k) for k in ('sha256','url','license_status')) == _REVIEWED[key], 'Military source review changed: ' + key)
        _require(all(isinstance(source.get(k), str) and source[k] for k in ('title','license','note','license_url')), 'Missing military source metadata')
        _require(source['license_url'].startswith('https://'), 'Invalid military license link')
        _date(source.get('date'), optional=True)
        _date(source.get('retrieved'))
        _require(source['date'] is None or source['date'] <= source['retrieved'], 'Military source date follows retrieval')
    objects = {}
    for obj in data['objects']:
        identity = obj['id']
        _require(isinstance(identity, str) and identity and identity not in objects, 'Duplicate or invalid military object ID')
        category = obj['category']
        _require(category in {'军工企业','军工生产设施','军贸公告'}, 'Unknown military object category')
        _require(_country(obj['country']) and bool(obj.get('name')), 'Invalid military object')
        _require(obj['coordinates'] is None and bool(obj.get('precision')), 'Military coordinates require independent review')
        source = sources.get(obj['source_id'])
        _require(source is not None and obj['source_url'] == source['url'], 'Invalid military source reference')
        _date(obj.get('date'), optional=True)
        _require(obj['date'] == source['date'], 'Military object date conflicts with source')
        _require(isinstance(obj.get('properties'), dict), 'Invalid military properties')
        _require((obj['source_id'] == 'dsca-25-08') == (category == '军贸公告'), 'Military source category mismatch')
        objects[identity] = obj
    for obj in objects.values():
        props = obj['properties']
        if obj['category'] == '军工生产设施':
            company = objects.get(props.get('entity_id'))
            _require(company is not None and company['category'] == '军工企业' and company['country'] == obj['country'], 'Invalid military enterprise reference')
            _require(bool(props.get('city')) and bool(props.get('products')), 'Missing military production facts')
        elif obj['category'] == '军贸公告':
            _require(props.get('status') == '拟议' and _country(props.get('recipient')), 'Military sale must remain proposed')
            _date(props.get('congress_notification_date'))
            _require(props['congress_notification_date'] <= obj['date'], 'Military notification date follows publication')
            _require(_money(props.get('estimated_total_usd')), 'Invalid proposed military sale value')
            _require(bool(props.get('items')), 'Missing proposed sale items')
            for item in props['items']:
                _require(bool(item.get('name')) and type(item.get('quantity')) is int and item['quantity'] > 0, 'Invalid proposed sale quantity')
    relations = []
    seen = set()
    for edge in data['relations']:
        _require(edge['id'] not in seen, 'Duplicate military relation ID')
        seen.add(edge['id'])
        obj = objects.get(edge['object_id'])
        _require(obj is not None and obj['category'] == '军贸公告', 'Invalid military relation object')
        _require(edge['type'] == '拟议军售' and edge['status'] == '拟议' and edge['historical'] is True, 'Military relation must remain historical proposed sale')
        _require(edge['country'] == obj['country'] and edge['host'] == obj['properties']['recipient'], 'Invalid military relation direction')
        _require(edge['source_id'] == obj['source_id'] and edge['source_url'] == obj['source_url'], 'Invalid military relation source')
        source = sources[edge['source_id']]
        _require(edge['date'] == obj['date'] and edge['retrieved'] == source['retrieved'], 'Invalid military relation date')
        _require(edge['valid_from'] is None and edge['valid_to'] is None, 'Unverified military effective period')
        _require(_money(edge['value_usd']) and edge['value_usd'] == obj['properties']['estimated_total_usd'], 'Inconsistent proposed sale value')
        if edge['country'] in allowed and edge['host'] in allowed:
            relations.append(edge)
    result = []
    for identity, obj in sorted(objects.items()):
        if obj['country'] not in allowed:
            continue
        source = sources[obj['source_id']]
        props = dict(obj['properties'], host=obj['country'], source_id=obj['source_id'], source_record_id=identity,
                     source_sha256=source['sha256'], license=source['license'], license_status=source['license_status'],
                     license_url=source['license_url'], source_note=source['note'], retrieved=source['retrieved'])
        result.append(dict(obj, source=source['title'], properties=props))
    used = {o['source_id'] for o in result} | {e['source_id'] for e in relations}
    return dict(objects=result, relations=sorted(relations, key=lambda r:r['id']),
                sources={k:sources[k] for k in sorted(used)},
                coverage=dict(objects=len(result), relations=len(relations),
                              excluded_objects=len(objects)-len(result), excluded_relations=len(seen)-len(relations)))
