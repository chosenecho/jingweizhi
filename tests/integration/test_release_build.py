"""Exercise the actual release packaging with a tiny stand-in for manage.py."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from src.jingweizhi.pipeline import release


class ReleaseBuildTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.base = self.root / 'base'
        self.out = self.root / 'out'
        self.base.mkdir()
        index = self.base / 'index.html'
        index.write_bytes(b'hello')
        (self.base / 'SHA256SUMS.txt').write_text(f'{release.sha(index)}  index.html\n', encoding='utf8')

    def manage(self, cwd, script, action, *args):
        self.assertEqual((cwd, script), (release.ROOT, 'manage.py'))
        site = args[-1]
        if action == 'integrate':
            self.assertEqual(args[:-1], ('--base', self.base, '--inputs', site.parent / 'inputs.json', '--output'))
            shutil.copytree(self.base, site)
        else:
            self.assertEqual(action, 'check')
            release.checksums(site)

    def test_reproducible_site_only_archive(self):
        other = self.root / 'other'
        with patch.object(release, 'run', side_effect=self.manage) as run:
            release.build_release(self.base, self.out)
            release.build_release(self.base, other)
        self.assertEqual([call.args[2] for call in run.call_args_list], ['integrate', 'check'] * 2)
        raw = (self.out / 'release.json').read_bytes()
        self.assertEqual(raw, (other / 'release.json').read_bytes())
        meta = json.loads(raw)
        self.assertEqual(meta['base_manifest_sha256'], release.sha(self.base / 'SHA256SUMS.txt'))
        self.assertEqual((self.out / 'inputs.json').read_bytes(), release.CURRENT_INPUTS.read_bytes())
        for name, digest in meta['sha256'].items():
            self.assertEqual(release.sha(self.out / name), digest)
        with ZipFile(self.out / 'offline.zip') as bundle:
            self.assertEqual(set(bundle.namelist()), {'index.html', 'SHA256SUMS.txt'})
            self.assertEqual(bundle.read('index.html'), (self.out / meta['entrypoint']).read_bytes())

    def test_reject_unsafe_output_and_bad_base_before_integration(self):
        with patch.object(release, 'run') as run:
            with self.assertRaises(ValueError):
                release.build_release(self.base, self.base / 'nested')
            with self.assertRaises(FileExistsError):
                release.build_release(self.base, self.root)
            (self.base / 'index.html').write_bytes(b'changed')
            with self.assertRaisesRegex(AssertionError, 'index.html'):
                release.build_release(self.base, self.out)
            run.assert_not_called()

    def test_rollback_on_modified_site(self):
        def tamper(*args):
            self.manage(*args)
            if args[2] == 'check':
                (args[-1] / 'index.html').write_bytes(b'changed')

        with patch.object(release, 'run', side_effect=tamper), self.assertRaisesRegex(ValueError, 'index.html'):
            release.build_release(self.base, self.out)
        self.assertEqual(list(self.root.iterdir()), [self.base])
