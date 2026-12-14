"""Explicit snapshot integration with preflight checks and atomic fresh output."""
import hashlib
import json
import shutil
import tempfile
from pathlib import Path
from ..common.paths import ROOT

GENERATED = {'directory-data.js','directory-summary.js','directory-records.csv','directory-coverage.csv',
             'remote-sensing-data.js','remote-sensing-summary.js','remote-sensing-scenes.csv',
             'remote-sensing-estimates.csv','strength-data.js','strength-audit.csv','library-data.js'}


def validate_inputs(manifest):
    manifest = json.loads(Path(manifest).read_bytes())
    required = {p.relative_to(ROOT).as_posix() for p in [*(ROOT/'data/curated').glob('*.json'),*(ROOT/'config').glob('*.json')]}
    if set(manifest.get('files', {})) != required:
        raise ValueError('Input manifest must cover exactly the formal data and configuration files')
    for name, expected in manifest['files'].items():
        path = (ROOT / name).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            raise ValueError(f'Missing or invalid input {name}')
        with path.open('rb') as stream:
            actual = hashlib.file_digest(stream, 'sha256').hexdigest()
        if actual != expected:
            raise ValueError(f'Input hash mismatch {name}')
    return manifest


def integrate(base, output, inputs):
    import src.jingweizhi.pipeline.library as library
    from manage import enrolled, fresh, assemble
    from src.jingweizhi.pipeline.verify import listed, sha
    from ..indicators.build import build as indicators
    from ..directory.build import build as directory
    from ..remote_sensing.build import build as remote
    base, output = Path(base).resolve(), Path(output).resolve()
    validate_inputs(inputs)
    required = {n for n in library.data_files(enrolled()) - GENERATED if not n.startswith('directory-country-') and n!='directory-index.js'}
    checks = listed(base / 'SHA256SUMS.txt')
    for name in sorted(required):
        if name not in checks or not (base / name).is_file() or sha(base / name) != checks[name]:
            raise ValueError(f'Invalid base snapshot file {name}')
    fresh(output)
    with tempfile.TemporaryDirectory(prefix='.jing-integration-', dir=output.parent) as td:
        snapshot = Path(td) / 'snapshot'
        snapshot.mkdir()
        for name in sorted(required):
            shutil.copyfile(base / name, snapshot / name)
        a, d, r = indicators(snapshot), directory(snapshot), remote(snapshot)
        from ..common.assets import copy_web
        copy_web(snapshot)
        library.make(snapshot)
        assemble(output, snapshot)
    report = dict(indicators=len(a['metrics']), directory_records=len(d['records']), scenes=len(r['records']), estimates=len(r['estimates']))
    print(json.dumps(report, ensure_ascii=False))
    return report


def lock_inputs(output):
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError(output)
    from ..indicators.config import load_config
    load_config()
    files = [*(ROOT/'data/curated').glob('*.json'),*(ROOT/'config').glob('*.json')]
    hashes = {}
    for path in sorted(files):
        with path.open('rb') as stream:
            hashes[path.relative_to(ROOT).as_posix()] = hashlib.file_digest(stream,'sha256').hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(dict(schema_version=1,files=hashes),indent=2),'utf8')
    print('Input manifest written',output)
