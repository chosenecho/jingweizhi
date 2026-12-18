"""Fail closed on missing samples or breaches of the original point budgets."""
from statistics import median
import math
import argparse
import json
from pathlib import Path


def assess(report):
    failures = []
    if [r['mobileSimulation'] for r in report['runs']] != [False, True]:
        failures.append('missing device')
    for run in report['runs']:
        mobile = run['mobileSimulation']
        device = 'mobile' if mobile else 'desktop'
        if run['viewport'] != ([390, 844] if mobile else [1440, 900]):
            failures.append(device + ': viewport')
        if [s['name'] for s in run['scenarios']] != ['tokyo', 'chengdu', 'dateline']:
            failures.append(device + ': missing scenario')
        if not run.get('memory') or not 0 < run['memory']['usedJSHeapSize'] <= 512_000_000:
            failures.append(device + ': heap')
        for scene in run['scenarios']:
            key = f"{device}/{scene['name']}"
            if scene['objects'] != report['objects'] or not scene['visible'] or not scene['webglPaintedPixels']:
                failures.append(key + ': incomplete data')
            if report.get('variant') == 'cpu-anchor-layer' and not scene.get('canvasPaintedPixels'):
                failures.append(key + ': blank Canvas')
            for metric, limit in [('canvas', 25 if mobile else 30), ('project', 220 if mobile else 90),
                                  ('filter', 5), ('query', 5), ('webgl', 60)]:
                samples = (scene.get(metric) or {}).get('samplesMs', [])
                if len(samples) != 10 or not all(math.isfinite(t) and t >= 0 for t in samples):
                    failures.append(key + ': invalid ' + metric)
                    continue
                if metric == 'canvas' and samples[0] > 30:
                    failures.append(f'{key}: first Canvas {samples[0]:.2f} > 30 ms')
                ms = median(samples[1:])
                if ms > limit:
                    failures.append(f'{key}: median {metric} {ms:.2f} > {limit} ms')
    return {'pass': not failures, 'failures': failures}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    result = assess(json.loads(parser.parse_args().report.read_text('utf8')))
    print(json.dumps(result))
    raise SystemExit(0 if result['pass'] else 1)
