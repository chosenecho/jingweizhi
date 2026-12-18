"""Build a private, movable trial next to a verified copy of the local atlas."""
import argparse
import hashlib
import json
import shutil
from pathlib import Path

from topics import TOPICS

HERE = Path(__file__).resolve().parent
BASE = 'b3753efbe09a36a92f6dd77efe7704c2bd87a5b69290b267353ead7fdc86d4b2'


def load(path):
    raw = path.read_text(encoding='utf-8')
    return json.loads(raw[raw.index('{'):].strip().removesuffix(';'))


def build(base, out):
    manifest = (base / 'SHA256SUMS.txt').read_bytes()
    if hashlib.sha256(manifest).hexdigest() != BASE:
        raise ValueError('需要已核验的第七阶段站点')
    out.mkdir(parents=True, exist_ok=False)
    site = out / 'site'
    site.mkdir()
    for line in manifest.decode().splitlines():
        sha, name = line.split('  ', 1)
        dest = site / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(base / name, dest)
        if hashlib.sha256(dest.read_bytes()).hexdigest() != sha:
            raise ValueError(name)
    (site / 'SHA256SUMS.txt').write_bytes(manifest)
    write_view(out)
    print(len(manifest.splitlines()), 'files verified')


def write_view(out):
    site = out / 'site'
    full = load(site / 'strength-data.js')
    nations = load(site / 'nations.js')
    info = {**nations['metrics'], **{v['id']: v for v in full['extra']}}
    domains = []
    specs = {}
    for index, domain in enumerate(full['domain_config']):
        title, items = TOPICS[domain['id']]
        for k, (limits, guide) in items.items():
            if k in specs or full['metrics'][k]['domain'] != index:
                raise ValueError(f'重复指标或领域不符 {k}')
            if len(limits) != 4 or sorted(set(limits)) != limits or not guide:
                raise ValueError(f'分级与说明不完整 {k}')
            specs[k] = dict(limits=limits, guide=guide, domain=domain['id'])
        domains.append(dict(id=domain['id'], label=domain['label'], title=title, keys=list(items)))
    trial = dict(names={i: nations['ent'][i][0] for i in full['countries']},
                 metrics={}, mapKeys=list(specs), domains=domains, scope=full['scope'], manifest=BASE)
    for key, spec in specs.items():
        m = full['metrics'][key]
        if m['excluded']:
            raise ValueError(f'需要逐年显示排除原因 {key}')
        meta = info[key]
        trial['metrics'][key] = dict(
            **spec, label=m['label'], unit=m['unit'],
            source={k: meta.get(k) for k in ('source', 'release', 'provider', 'url',
                                             'terms', 'terms_url', 'sha', 'doc', 'description')},
            years={str(y): m['rankings'][str(y)] for y in m['years']})
    text = json.dumps(trial, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
    (out / 'data.js').write_text('const trial=' + text + ';', encoding='utf-8')
    for name in ('index.html', 'industry.js', 'industry.css'):
        shutil.copyfile(HERE / name, out / name)
    print(len(trial['metrics']), 'metrics')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('base', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    build(args.base, args.output)
