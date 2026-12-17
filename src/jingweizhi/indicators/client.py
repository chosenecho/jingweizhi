"""Thin browser representation of the checked catalogue. The full download remains canonical."""
import json


def client_bytes(catalog):
    """Store the generator's ranks and eligibility, referencing the original values only once."""
    notes = {}
    extras = []
    for item in catalog['extra']:
        cells = [[code, year, value, notes.setdefault(flag, len(notes))]
                 for code, year, value, flag in item['values']]
        extras.append({**item, 'values': cells})
    metrics = {}
    for key, metric in catalog['metrics'].items():
        latest = {code: point['year'] for code, point in metric['latest'].items()}
        rankings = {mode: [[row['id'], row['rank']] for row in rows]
                    for mode, rows in metric['rankings'].items()}
        metrics[key] = {**metric, 'latest': latest, 'rankings': rankings}
    index = dict(version=1, notes=list(notes), data={**catalog, 'extra': extras, 'metrics': metrics})
    payload = json.dumps(index, allow_nan=False, ensure_ascii=False, separators=(',', ':'))
    return ('const STRENGTH_INDEX=' + payload + ';').encode('utf8')
