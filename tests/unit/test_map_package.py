import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from src.jingweizhi.common import assets
from src.jingweizhi.pipeline import package, verify

ROOT = Path(__file__).resolve().parents[2]


class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.site = self.root / 'input'
        self.site.mkdir()
        self.output = self.root / 'compact'
        for name in ('LICENSE', 'README.md', 'METHOD.md', 'DEPLOY.md',
                     'IMPLEMENTATION_STATUS.md', 'DEVELOPMENT_PLAN.md', 'manage.py'):
            (self.root / name).write_bytes(name.encode())
        (self.root / 'docs').mkdir()
        for name in package.MAP_DOCS:
            (self.root / name).write_bytes(Path(name).name.encode())
        (self.site / 'index.html').write_bytes(b'page')
        (self.site / 'map.bin').write_bytes(b'data')
        package.manifest(self.site, {'map.bin', 'index.html'})
        self.enterContext(patch.object(package, 'ROOT', self.root))
        self.enterContext(patch.object(assets, 'web_sources', return_value={'index.html': self.site / 'index.html'}))
        for name, value in [('sources', {'manage.py', *package.MAP_DOCS}), ('enrolled', ['JPN']),
                            ('data_files', {'map.bin'}), ('web_files', {'index.html'})]:
            self.enterContext(patch.object(package, name, return_value=value))
        self.validate = self.enterContext(patch.object(package, 'validate', side_effect=
            lambda site, full, strict: verify.checksums(site, strict)))
        self.enterContext(patch.object(package, 'coverage', side_effect=
            lambda site, dest: dest.write_bytes(b'coverage')))

    def compact(self):
        package.compress(self.site, self.output, False, archives_only=True)

    def test_same_archives_and_manifests(self):
        before = verify.checksums(self.site)
        default = self.root / 'default'
        package.compress(self.site, default, False)
        with patch.object(package, 'copy', side_effect=AssertionError('unexpected copy')):
            self.compact()
        self.validate.assert_called_with(self.site, full=True, strict=True)
        self.assertEqual(verify.checksums(self.site), before)
        for name in ('site', 'atlas'):
            self.assertEqual(verify.checksums(default / name), before)
        self.assertEqual(verify.checksums(self.output), verify.checksums(default, strict=False))
        for path in self.output.iterdir():
            self.assertEqual(path.read_bytes(), (default / path.name).read_bytes())
        with ZipFile(self.output / 'source.zip') as z:
            self.assertEqual(set(z.namelist()), {'manage.py', 'COVERAGE.md', *package.MAP_DOCS,
                             'snapshot/map.bin', 'snapshot/SHA256SUMS.txt'})
            self.assertEqual(z.read('snapshot/SHA256SUMS.txt'),
                             (before['map.bin'] + '  map.bin\n').encode())
        with ZipFile(self.output / 'offline.zip') as z:
            self.assertEqual(z.read('atlas/index.html'), b'page')
            self.assertEqual(z.read('START.html'), (self.output / 'START.html').read_bytes())
            self.assertEqual(z.read('docs/MAP_PORTS.md'), b'MAP_PORTS.md')
            with ZipFile(self.output / 'code.zip') as code:
                for name in package.MAP_DOCS:
                    self.assertEqual(z.read(name), code.read(name))

    def test_missing_delivery_doc_fails(self):
        (self.root / 'docs/MAP_DELIVERY_V12.md').unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'MAP_DELIVERY_V12'):
            self.compact()
        self.assertFalse(self.output.exists())

    def test_missing_dependency_cleans_temporary_archives(self):
        with patch.object(package, 'sources', return_value={'missing.py'}):
            with self.assertRaisesRegex(FileNotFoundError, 'missing.py'):
                self.compact()
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob('.jing-release-*')))

    def test_modified_input_during_packaging(self):
        with patch.object(package, 'coverage', side_effect=lambda site, dest:
                          (site / 'map.bin').write_bytes(b'changed')):
            with self.assertRaisesRegex(ValueError, 'map.bin'):
                self.compact()
        self.assertFalse(self.output.exists())
        self.assertFalse(list(self.root.glob('.jing-release-*')))

    def test_protect_existing_and_input_directories(self):
        self.output.mkdir()
        marker = self.output / 'keep'
        marker.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            self.compact()
        self.assertEqual(marker.read_bytes(), b'keep')
        with self.assertRaises(ValueError):
            package.compress(self.site, self.site / 'nested' / 'output', True, archives_only=True)
        self.assertFalse((self.site / 'nested').exists())

    def test_cli(self):
        help_text = subprocess.check_output([sys.executable, '-B', '-X', 'utf8',
                                             str(ROOT / 'package.py'), '--help'])
        self.assertIn(b'--archives-only', help_text)
