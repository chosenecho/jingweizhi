"""Assemble a static site from a pinned local World Library v2 edition."""
from contextlib import closing
import hashlib
import json
from pathlib import Path, PureWindowsPath
import shutil
import sqlite3
import tempfile

from ..common.assets import web_sources
from web.profile.assessment import build as build_findings

# The original v2 contract lists the shared URLs, not later product-only scripts.
_LOCAL = {'pair.js', 'rank-sample.js', 'profile-evidence.js', 'profile-history.js'}
_FINDINGS = 'profile-findings.js'


_METADATA = {'catalog.sqlite', 'README.md', 'changes.jsonl'}
_CORE = {'atlas.sqlite', 'nations.js', 'strength-data.js', 'strength-index.js',
         'library-data.js', 'LICENSE'}
_SUMS = 'SHA256SUMS.txt'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('Duplicate manifest key: ' + key)
        result[key] = value
    return result


def _validate_catalog(folder):
    def uri(path):
        return path.as_uri() + '?mode=ro&immutable=1'

    try:
        with closing(sqlite3.connect(uri(folder / 'catalog.sqlite'), uri=True)) as db:
            db.execute('pragma trusted_schema=off')
            tables = {name for name, in db.execute("select name from sqlite_master where type='table'")}
            if not {'reading', 'definition', 'objects'} <= tables:
                raise ValueError('Incomplete library database')
            if (db.execute('pragma integrity_check').fetchall() != [('ok',)]
                    or db.execute('pragma foreign_key_check').fetchone()):
                raise ValueError('Invalid library database')
            db.execute('attach database ? as atlas', (uri(folder / 'assets/atlas.sqlite'),))
            if db.execute('select * from atlas.observation except '
                          'select entity,metric,year,value from main.reading limit 1').fetchone():
                raise ValueError('Statistical projection differs from catalog')
    except sqlite3.Error as exc:
        raise ValueError('Invalid library database') from exc


def _verify(folder, expected, web):
    manifest = folder / 'manifest.json'
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError('Invalid library manifest')
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError('Library manifest does not match pinned digest')
    meta = json.loads(raw, object_pairs_hook=_unique)
    if (not isinstance(meta, dict) or meta.get('format') != 2
            or meta.get('scope') != 'private-jingweizhi'):
        raise ValueError('Unsupported library format or selection')
    files = meta.get('files')
    version = meta.get('version')
    if (not isinstance(version, str) or not version.strip() or not isinstance(files, dict)
            or not _METADATA <= files.keys()
            or not all('assets/' + leaf in files for leaf in _CORE)):
        raise ValueError('Incomplete library package')
    names = meta.get('web_files')
    if (not isinstance(names, list) or not all(isinstance(n, str) for n in names)
            or sorted(names) not in (sorted(web), sorted(web.keys() - _LOCAL))):
        raise ValueError('Web files mismatch')

    assets = folder / 'assets'
    if not assets.is_dir() or assets.is_symlink() or assets.resolve() != assets:
        raise ValueError('Invalid library assets directory')
    seen = {n.casefold() for n in [*web, _FINDINGS, _SUMS, *_METADATA, 'manifest.json']}
    for name, digest in files.items():
        if name not in _METADATA:
            leaf = name.removeprefix('assets/')
            if (leaf == name or not leaf or leaf.endswith((' ', '.'))
                    or any(c in r'<>:"/\|?*' or not c.isprintable() for c in leaf)
                    or PureWindowsPath(leaf).is_reserved() or leaf.casefold() in seen):
                raise ValueError('Invalid library asset: ' + name)
            seen.add(leaf.casefold())
        path = folder / name
        if path.is_symlink() or not path.is_file() or sha(path) != digest:
            raise ValueError('Library file mismatch: ' + name)
    if {p.name for p in assets.iterdir()} != {n[7:] for n in files if n.startswith('assets/')}:
        raise ValueError('Assets differ from manifest')
    _validate_catalog(folder)
    return files


def verify(folder, expected):
    return _verify(Path(folder).resolve(), expected, web_sources())


def build(package, output, expected):
    folder, output = Path(package).resolve(), Path(output)
    if output.is_symlink() or output.exists() or output.resolve().is_relative_to(folder):
        raise FileExistsError(output)
    output = output.resolve()
    web = web_sources()
    files = _verify(folder, expected, web)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent, prefix='.library-') as tmp:
        site = Path(tmp) / 'site'
        site.mkdir()
        sums = {}
        for name, digest in files.items():
            if name.startswith('assets/'):
                dest = site / name[7:]
                shutil.copyfile(folder / name, dest)
                if sha(dest) != digest:
                    raise ValueError('Library file changed during build: ' + name)
                sums[dest.name] = digest
        for name, source in web.items():
            shutil.copyfile(source, site / name)
            sums[name] = sha(site / name)
        build_findings(site)
        sums[_FINDINGS] = sha(site / _FINDINGS)
        with (site / _SUMS).open('w', encoding='utf8', newline='\n') as stream:
            for name in sorted(sums):
                stream.write(f'{sums[name]}  {name}\n')
        site.rename(output)
