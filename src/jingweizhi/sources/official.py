"""Read adopted official facts without depending on research working directories."""
import json
from ..common.paths import ROOT


def eurostat():
    for entry in json.loads((ROOT / 'data/curated/official-indicators.json').read_bytes()):
        yield entry['domain'], entry['metric']


def extend(directory, entities):
    adopted = json.loads((ROOT / 'data/curated/official-directory.json').read_bytes())
    for key, source in adopted['sources'].items():
        if directory['sources'].setdefault(key, source) != source:
            raise ValueError(f'Conflicting source {key}')
    directory['records'].extend(r for r in adopted['records'] if r['host'] in entities)
