"""Local serial benchmarks. Keep failed historical comparisons and all later results."""
import json
import subprocess
from ..common.paths import ROOT
from .verify import sha


def benchmark(site, output, run):
    output.mkdir()
    digest = sha(site / 'SHA256SUMS.txt')
    results = {}
    for name, script, options, count in (
        ('original', 'map_performance_browser.py', [], 2),
        ('optimized', 'map_performance_browser.py', ['--optimized'], 2),
        ('capacity', 'map_capacity_browser.py', [], 4),
        ('matrix', 'map_render_compare.py', [], 12),
    ):
        path = output / (name + '.json')
        status = 0
        try:
            run(ROOT, 'tests/integration/' + script, site, *options, '--output', path)
        except subprocess.CalledProcessError as exc:
            status = exc.returncode
        entry = results[name] = {'exit': status, 'pass': False}
        try:
            report = json.loads(path.read_bytes())
            entry['sha256'] = sha(path)
            entry['runs'] = len(report['runs'])
            entry['pass'] = status == 0 and report['pass'] is True and entry['runs'] == count
        except (OSError, ValueError, KeyError, TypeError) as exc:
            entry['error'] = str(exc)
        print(name, entry, flush=True)
    passed = sha(site / 'SHA256SUMS.txt') == digest and all(r['pass'] for r in results.values())
    summary = {'siteSHA256SUMS': digest, 'results': results, 'pass': passed}
    (output / 'summary.json').write_text(json.dumps(summary, indent=2), 'utf8')
    if not passed:
        raise SystemExit('Benchmark failed or incomplete. See ' + str(output / 'summary.json'))
