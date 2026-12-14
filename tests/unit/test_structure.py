"""Structure regressions and negative input cases, with standard library only."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.indicators.config import load_config, unique_pairs
from src.jingweizhi.pipeline.integrate import validate_inputs


class ConfigTests(unittest.TestCase):
    def test_formal_inputs_are_locked(self):
        manifest = validate_inputs(ROOT/'config/releases/organized-inputs.json')
        self.assertGreaterEqual(len(manifest['files']), 13)

    def test_classifications_cover_release(self):
        domains, indicators = load_config()
        self.assertEqual(len(domains), 8)
        self.assertEqual(len(indicators), 197)

    def test_unknown_domain_fails(self):
        domains, indicators = load_config()
        indicators['SP.POP.TOTL']['domain'] = 'unknown'
        with patch('src.jingweizhi.indicators.config.json.loads', side_effect=[domains, indicators]):
            with self.assertRaisesRegex(ValueError, 'unknown domain'):
                load_config()

    def test_unknown_topic_fails(self):
        domains, indicators = load_config()
        indicators['SP.POP.TOTL']['topic'] = 'unknown'
        with patch('src.jingweizhi.indicators.config.json.loads', side_effect=[domains, indicators]):
            with self.assertRaisesRegex(ValueError, 'unknown topic'):
                load_config()

    def test_bad_hash_fails(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = Path(td)/'inputs.json'
            data=json.loads((ROOT/'config/releases/organized-inputs.json').read_bytes());data['files']['config/domains.json']='0'*64
            manifest.write_text(json.dumps(data),'utf8')
            with self.assertRaisesRegex(ValueError, 'hash mismatch'):
                validate_inputs(manifest)

    def test_escape_fails(self):
        with tempfile.TemporaryDirectory() as td:
            manifest = Path(td)/'inputs.json'
            manifest.write_text(json.dumps({'files': {'../outside.json': '0'*64}}),'utf8')
            with self.assertRaisesRegex(ValueError, 'formal data'):
                validate_inputs(manifest)

    def test_compatibility_import(self):
        import strength, directory, remote_sensing_data
        from src.jingweizhi.indicators import build
        self.assertIs(strength.build, build.build)
        self.assertEqual(directory.SOURCE.parent, ROOT/'data/curated')
        self.assertEqual(remote_sensing_data.SOURCE.parent, ROOT/'data/curated')

    def test_directory_does_not_generate_remote_files(self):
        import inspect, directory
        self.assertNotIn('build_remote_sensing', inspect.getsource(directory.build))

    def test_duplicate_key_fails(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate configuration key'):
            json.loads('{"metric":1,"metric":2}', object_pairs_hook=unique_pairs)

    def test_input_manifest_matches_new_lock(self):
        from src.jingweizhi.pipeline.integrate import lock_inputs
        with tempfile.TemporaryDirectory() as td:
            output = Path(td)/'manifest.json'
            lock_inputs(output)
            expected = json.loads((ROOT/'config/releases/organized-inputs.json').read_bytes())
            self.assertEqual(json.loads(output.read_bytes())['files'],expected['files'])
            with self.assertRaises(FileExistsError):
                lock_inputs(output)

    def test_legacy_scripts_compile(self):
        import ast
        for path in ROOT.glob('*.py'):
            ast.parse(path.read_text('utf-8-sig'),filename=str(path))

    def test_incomplete_manifest_fails(self):
        with tempfile.TemporaryDirectory() as td:
            manifest=Path(td)/'manifest.json'
            manifest.write_text('{"files":{}}','utf8')
            with self.assertRaisesRegex(ValueError,'exactly'):
                validate_inputs(manifest)
