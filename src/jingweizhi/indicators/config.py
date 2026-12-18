"""Validate the shared ID-based classification consumed by build and frontend."""
import json
from ..common.paths import ROOT


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'Duplicate configuration key {key}')
        result[key] = value
    return result


def load_config():
    domains = json.loads((ROOT / 'config/domains.json').read_bytes(), object_pairs_hook=unique_pairs)
    indicators = json.loads((ROOT / 'config/indicators.json').read_bytes(), object_pairs_hook=unique_pairs)
    ids = [d['id'] for d in domains]
    if len(ids) != 8 or len(set(ids)) != len(ids):
        raise ValueError('Expected eight unique domain IDs')
    lookup = {d['id']: d for d in domains}
    for key, config in indicators.items():
        if config['domain'] not in lookup:
            raise ValueError(f'{key}: unknown domain {config["domain"]}')
        if config['topic'] not in lookup[config['domain']]['topics']:
            raise ValueError(f'{key}: unknown topic {config["topic"]}')
        if not isinstance(config['core'], bool):
            raise ValueError(f'{key}: core must be boolean')
        if 'reading' in config and (not isinstance(config['reading'], str) or not config['reading'].strip()):
            raise ValueError(f'{key}: reading must be non-empty text')
    for domain in domains:
        if indicators.get(domain['primary'], {}).get('domain') != domain['id']:
            raise ValueError(f'{domain["id"]}: invalid primary indicator')
    return domains, indicators


def apply_config(result):
    domains, indicators = load_config()
    if set(indicators) != set(result['metrics']):
        raise ValueError(f'Indicator configuration mismatch: {set(indicators) ^ set(result["metrics"])}')
    for key, metric in result['metrics'].items():
        item = indicators[key]
        if domains[metric['domain']]['id'] != item['domain']:
            raise ValueError(f'{key}: conflicting domain assignment')
        metric.update(topic=item['topic'], core=item['core'])
        if 'reading' in item:
            metric['reading'] = item['reading']
    result['domain_config'] = domains
