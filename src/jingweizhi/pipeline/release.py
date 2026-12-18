"""Build and check a fresh offline site from local inputs. Never deploys."""
import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from manage import ROOT, fresh, run
from src.jingweizhi.pipeline.integrate import CURRENT_INPUTS
from src.jingweizhi.pipeline.package import archive
from src.jingweizhi.pipeline.verify import checksums, listed, sha


def build_release(base: Path, output: Path):
    base, output = base.resolve(), output.resolve()
    if output.is_relative_to(base):
        raise ValueError('Keep output outside the frozen base')
    base_manifest = base / 'SHA256SUMS.txt'
    base_hash = sha(base_manifest)
    checksums(base)
    # Validate the immutable source before creating the destination. A failed
    # preflight must leave no misleading empty release directory behind.
    fresh(output)
    with TemporaryDirectory(prefix='.jing-release-', dir=output.parent) as temp:
        release = Path(temp) / 'release'
        release.mkdir()
        site = release / 'site'
        lock = release / 'inputs.json'
        shutil.copyfile(CURRENT_INPUTS, lock)
        lock_hash = sha(lock)
        run(ROOT, 'manage.py', 'integrate', '--base', base, '--inputs', lock, '--output', site)
        manifest = site / 'SHA256SUMS.txt'
        site_hash = sha(manifest)
        run(ROOT, 'manage.py', 'check', site)

        expected = listed(manifest)
        expected[manifest.name] = site_hash
        bundle = release / 'offline.zip'
        archive(bundle, {name: site / name for name in expected}, expected)
        if sha(base_manifest) != base_hash or sha(lock) != lock_hash or sha(CURRENT_INPUTS) != lock_hash:
            raise ValueError('Input manifest changed during release')
        metadata = {
            'schema_version': 1,
            'base': base.name,
            'base_manifest_sha256': base_hash,
            'input_lock': CURRENT_INPUTS.relative_to(ROOT).as_posix(),
            'entrypoint': 'site/index.html',
            'site_files': len(expected),
            'sha256': {'inputs.json': lock_hash, 'site/SHA256SUMS.txt': site_hash,
                       'offline.zip': sha(bundle)},
        }
        (release / 'release.json').write_text(
            json.dumps(metadata, indent=2, ensure_ascii=False) + '\n', encoding='utf8', newline='\n')
        release.rename(output)
    print('Offline release ready:', output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, required=True, help='Complete local site with SHA256SUMS.txt')
    parser.add_argument('--output', type=Path, required=True, help='New release directory')
    args = parser.parse_args()
    build_release(args.base, args.output)

