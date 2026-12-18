"""Replay trusted, locally built archives in a fresh directory, never in the input tree."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import manage
from src.jingweizhi.pipeline.verify import checksums, sha


def verify_zip(path, expected, destination=None):
    with ZipFile(path) as archive:
        names = archive.namelist()
        assert len(names) == len(expected) and set(names) == set(expected), set(names) ^ set(expected)
        for name, digest in expected.items():
            with archive.open(name) as stream:
                assert hashlib.file_digest(stream, 'sha256').hexdigest() == digest, name
        if destination:
            archive.extractall(destination)
    print(path.name, len(expected), 'entries verified', flush=True)


def run(site, release, output):
    for tree in (site, release):
        if output.is_relative_to(tree):
            raise ValueError('Choose an unpack directory outside the input trees')
    manage.fresh(output)
    output.mkdir()
    deliver = checksums(site)
    deliver['SHA256SUMS.txt'] = sha(site/'SHA256SUMS.txt')
    manifest = checksums(release, strict=False)
    code = {name: sha(manage.ROOT/name) for name in manage.sources()}
    code['COVERAGE.md'] = manifest['COVERAGE.md']
    offline = {'atlas/'+name: digest for name, digest in deliver.items()}
    offline.update({name: digest for name, digest in manifest.items() if not name.endswith('.zip')})
    offline.update({name: code[name] for name in manage.MAP_DOCS})
    snapshot = manage.data_files(manage.enrolled(), site)
    source = {**code, **{'snapshot/'+name: deliver[name] for name in snapshot}}
    data = ''.join(deliver[name]+'  '+name+'\n' for name in sorted(snapshot))
    source['snapshot/SHA256SUMS.txt'] = hashlib.sha256(data.encode()).hexdigest()
    verify_zip(release/'site.zip', deliver)
    verify_zip(release/'code.zip', code)
    verify_zip(release/'offline.zip', offline, output/'offline')
    verify_zip(release/'source.zip', source, output/'source')
    atlas = output/'offline/atlas'
    assert checksums(atlas) == checksums(site)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE'))
        page = browser.new_page(offline=True)
        errors, external = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: external.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.goto((output/'offline/START.html').as_uri())
        page.wait_for_url((atlas/'index.html').as_uri()+'*')
        page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
        assert not errors and not external, (errors, external)
        browser.close()
    print('Offline START.html passed, no external requests', flush=True)
    # Do not allow the repository or its .deps to supply missing source modules.
    isolated = {**os.environ, 'PYTHONPATH': '', 'PYTHONDONTWRITEBYTECODE': '1', 'JING_OFFLINE': '1'}
    assembled = output/'assembled'
    root = output/'source'
    subprocess.run([sys.executable, '-S', '-X', 'utf8', 'manage.py', 'assemble', '--output', assembled],
                   cwd=root, env=isolated, check=True)
    assert checksums(assembled) == checksums(site)
    assert sha(assembled/'SHA256SUMS.txt') == deliver['SHA256SUMS.txt']
    print('Isolated source assembly matches the candidate byte for byte', flush=True)
    for script in manage.MAP_BROWSERS:
        manage.run(root, 'tests/integration/'+script, atlas)


if __name__ == '__main__':
    run(*(Path(arg).resolve() for arg in sys.argv[1:]))
