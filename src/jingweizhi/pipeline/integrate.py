"""Explicit snapshot integration with preflight checks and atomic fresh output."""
import hashlib
import json
import shutil
import sqlite3
import tempfile
from pathlib import Path
from ..common.paths import ROOT

GENERATED = {'directory-data.js','directory-summary.js','directory-records.csv','directory-coverage.csv',
             'remote-sensing-data.js','remote-sensing-summary.js','remote-sensing-scenes.csv',
             'remote-sensing-estimates.csv','strength-data.js','strength-index.js','strength-audit.csv','library-data.js'}
GENERATED.add('pilot-ember-monthly.csv')
GENERATED.add('pilot-unctad-ict-trade.csv')
GENERATED.add('pilot-wpp-togo-population.csv')
GENERATED.update({'pilot-wdi-gdp-consumption.csv', 'pilot-cropland.csv', 'pilot-ember-yearly.csv'})
CURRENT_INPUTS = ROOT/'config/releases/gapfill2-20261219.json'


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


def sync_supplements_to_database(snapshot):
    """Mirror base-metric supplements into SQLite and its international export."""
    from ..common.output import table
    data = json.loads((ROOT/'data/curated/indicator-supplements.json').read_bytes())
    db = sqlite3.connect(snapshot/'atlas.sqlite')
    try:
        base_metrics = {row[0] for row in db.execute('select id from metric')}
        inserted = 0
        for row in data['observations']:
            metric = row['metric_id']
            if metric not in base_metrics:
                continue
            entity, year, value, note = row['entity'], row['year'], row['value'], row['flag_note']
            current = db.execute('select value from observation where entity=? and metric=? and year=?',
                                 (entity, metric, year)).fetchone()
            if current is not None:
                if current[0] != value:
                    raise ValueError(f'supplement conflicts with SQLite observation {entity}/{metric}/{year}')
                continue
            db.execute('insert into observation(entity,metric,year,value) values (?,?,?,?)',
                       (entity, metric, year, value))
            if note:
                db.execute('insert into observation_status(entity,metric,year,flag) values (?,?,?,?)',
                           (entity, metric, year, note))
            inserted += 1
        db.commit()
        if db.execute('pragma integrity_check').fetchone()[0] != 'ok':
            raise ValueError('SQLite integrity check failed after supplements')
        if db.execute('pragma foreign_key_check').fetchall():
            raise ValueError('SQLite foreign key check failed after supplements')
        if inserted:
            table(snapshot, db, 'select * from observation_detail order by entity,metric,year', 'international')
            info = json.loads((snapshot/'snapshot.json').read_bytes())
            info['sha256'] = hashlib.sha256((snapshot/'atlas.sqlite').read_bytes()).hexdigest()
            tables = {name: db.execute('select count(*) from "'+name+'"').fetchone()[0]
                      for name, in db.execute("select name from sqlite_master where type in ('table','view') and name not like 'sqlite_%'")}
            info['tables'] = tables
            info['global_by_year'] = dict(db.execute('select year,count(*) from observation group by year order by year'))
            info['statistical_units'] = db.execute('select count(distinct entity) from observation').fetchone()[0]
            (snapshot/'snapshot.json').write_text(json.dumps(info, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
        return inserted
    finally:
        db.close()


def integrate(base, output, inputs):
    import src.jingweizhi.pipeline.library as library
    from manage import enrolled, fresh, assemble
    from src.jingweizhi.pipeline.verify import listed, sha
    from ..indicators.build import build as indicators
    from ..directory.build import build as directory
    from ..remote_sensing.build import build as remote
    from ..geography.map_platform import build as map_platform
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
        sync_supplements_to_database(snapshot)
        from ..geography.map_military import build_military
        from ..common.paths import ROOT
        enrolled_entities = set(enrolled())
        military_data = json.loads((ROOT / 'data/curated/map-military.json').read_text(encoding='utf8'))
        military = build_military(enrolled_entities, military_data)
        spatial = map_platform(snapshot, military=military)
        from ..sources.pilot_release import build as build_pilot
        build_pilot(snapshot)
        from ..sources.unctad_trade_release import build as build_unctad_trade
        build_unctad_trade(snapshot)
        from ..sources.wpp_population_release import build as build_wpp_population
        build_wpp_population(snapshot)
        from ..sources.wdi_release import build as build_wdi
        from ..sources.cropland_release import build as build_cropland
        from ..sources.ember_yearly_release import build as build_ember_yearly
        build_wdi(snapshot)
        build_cropland(snapshot)
        build_ember_yearly(snapshot)
        from ..geography.map_raster_tiles import build_raster_tiles
        build_raster_tiles(snapshot)
        from ..common.assets import copy_web
        copy_web(snapshot)
        library.make(snapshot)
        assemble(output, snapshot, inputs)
    report = dict(indicators=len(a['metrics']), directory_records=len(d['records']), scenes=len(r['records']), estimates=len(r['estimates']), map_objects=spatial['coverage']['located'], map_chunks=len(spatial['chunks']))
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
    from ..geography.map_vectors import lock_shapes
    geometry = lock_shapes()
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(dict(schema_version=2,files=hashes,geometry=geometry), stream, indent=2, allow_nan=False)
        stream.write('\n')
    print('Input manifest written',output)
