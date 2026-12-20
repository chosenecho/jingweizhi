from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from src.jingweizhi.common.assets import web_sources
from src.jingweizhi.pipeline.library_import import build, sha, verify


class LibraryImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / 'package'
        self.site = self.root.parent / 'site'
        self.assets = self.root / 'assets'
        self.assets.mkdir(parents=True)
        for name in ('README.md', 'changes.jsonl', 'assets/LICENSE', 'assets/nations.js',
                     'assets/strength-data.js', 'assets/strength-index.js', 'assets/library-data.js'):
            (self.root / name).write_text(name)
        with closing(sqlite3.connect(self.root / 'catalog.sqlite')) as db:
            db.executescript("""
                create table reading(entity, metric references definition, year, value);
                create table definition(id primary key);
                create table objects(id);
                insert into definition values ('area');
                insert into reading values ('a', 'area', 2020, 3);
            """)
        with closing(sqlite3.connect(self.assets / 'atlas.sqlite')) as db:
            db.executescript("""
                create table observation(entity, metric, year, value);
                insert into observation values ('a', 'area', 2020, 3);
            """)
        self.web = web_sources()
        self.files = {p.relative_to(self.root).as_posix(): sha(p)
                      for p in self.root.rglob('*') if p.is_file()}
        self.meta = dict(format=2, scope='private-jingweizhi', version='test',
                         files=self.files, web_files=sorted(self.web))
        self.pin = self.write_manifest()

    def write_manifest(self):
        path = self.root / 'manifest.json'
        path.write_text(json.dumps(self.meta))
        return sha(path)

    def test_static_site(self):
        self.assertEqual(verify(self.root, self.pin), self.files)
        # This fixture isolates the importer and has no country series.
        def findings(root):
            (root / 'profile-findings.js').write_bytes(b'fixture')
        with patch('src.jingweizhi.pipeline.library_import.build_findings', findings):
            build(self.root, self.site, self.pin)
        names = self.web.keys() | {p.name for p in self.assets.iterdir()}
        self.assertEqual({p.name for p in self.site.iterdir()}, names | {'SHA256SUMS.txt','profile-findings.js'})
        assert (self.site / 'profile-findings.js').read_bytes() == b'fixture'
        paths = {n:self.web.get(n, self.assets/n) for n in names}
        paths['profile-findings.js'] = self.site / 'profile-findings.js'
        expected = ''.join(f'{sha(paths[n])}  {n}\n' for n in sorted(paths))
        self.assertEqual((self.site / 'SHA256SUMS.txt').read_bytes(), expected.encode())
        for output in (self.site, self.root / 'out'):
            with self.assertRaises(FileExistsError):
                build(self.root, output, self.pin)

    def test_pinning_and_integrity(self):
        self.meta['format'] = 1
        changed = self.write_manifest()
        with self.assertRaisesRegex(ValueError, 'digest'):
            verify(self.root, self.pin)
        with self.assertRaisesRegex(ValueError, 'Unsupported'):
            verify(self.root, changed)
        self.meta['format'] = 2
        (self.assets / 'LICENSE').write_text('tampered')
        with self.assertRaisesRegex(ValueError, 'mismatch'):
            verify(self.root, self.write_manifest())
        del self.files['assets/LICENSE']
        with self.assertRaisesRegex(ValueError, 'Incomplete'):
            verify(self.root, self.write_manifest())

    def test_web_contract(self):
        self.meta['web_files'].append('extra.js')
        with self.assertRaisesRegex(ValueError, 'Web files'):
            verify(self.root, self.write_manifest())

    def test_reject_invalid_names(self):
        for leaf in ('../README.md', 'x/y', r'x\y', 'C:escape', 'file:stream', 'bad.',
                     'NUL', 'license', 'INDEX.HTML', 'sha256sums.txt', 'catalog.sqlite'):
            with self.subTest(leaf=leaf):
                self.meta['files'] = self.files | {'assets/' + leaf: 'unused'}
                with self.assertRaisesRegex(ValueError, 'Invalid library asset'):
                    verify(self.root, self.write_manifest())

    def test_catalog_disagrees(self):
        with closing(sqlite3.connect(self.root / 'catalog.sqlite')) as db:
            db.executescript('update reading set value=4;')
        self.files['catalog.sqlite'] = sha(self.root / 'catalog.sqlite')
        with self.assertRaisesRegex(ValueError, 'projection'):
            build(self.root, self.site, self.write_manifest())
        self.assertFalse(self.site.exists())

    def test_copy_failure_leaves_no_partial_site(self):
        with patch('src.jingweizhi.pipeline.library_import.shutil.copyfile',
                   side_effect=lambda src, dst: dst.write_bytes(b'changed')):
            with self.assertRaisesRegex(ValueError, 'during build'):
                build(self.root, self.site, self.pin)
        self.assertEqual(list(self.site.parent.iterdir()), [self.root])
