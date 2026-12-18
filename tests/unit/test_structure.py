"""Structure regressions and negative input cases, with standard library only."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.indicators.config import load_config, unique_pairs
from src.jingweizhi.indicators.build import apply_missing_notes
from src.jingweizhi.indicators.client import client_bytes
from src.jingweizhi.pipeline.integrate import validate_inputs, CURRENT_INPUTS


class BrowserIndexTests(unittest.TestCase):
    def test_projection_keeps_eligibility_ties_zero_and_notes(self):
        cells = [['AAA', 2022, 0, '原注'], ['BBB', 2024, 0, '原注'], ['CCC', 2021, -3, '']]
        points = {c: dict(year=y, value=v, flag=note) for c, y, v, note in cells}
        ranks = [dict(id=c, rank=rank, **points[c]) for c, rank in zip(points, (1, 1, 3))]
        metric = dict(latest=points, rankings={'latest': ranks, '2025': []},
                      excluded={'CCC': {'2024': '预测'}}, reading='说明')
        data = dict(metrics={'test': metric}, extra=[dict(id='test', values=cells)])
        before = json.dumps(data)
        payload = client_bytes(data)
        self.assertEqual(json.dumps(data), before)
        self.assertEqual(client_bytes(data), payload)
        result = json.loads(payload.decode().removeprefix('const STRENGTH_INDEX=').removesuffix(';'))
        self.assertEqual(result['version'], 1)
        self.assertEqual(result['notes'], ['原注', ''])
        view = result['data']
        self.assertEqual(view['extra'][0]['values'],
                         [['AAA', 2022, 0, 0], ['BBB', 2024, 0, 0], ['CCC', 2021, -3, 1]])
        ref = view['metrics']['test']
        self.assertEqual(ref['latest'], {'AAA': 2022, 'BBB': 2024, 'CCC': 2021})
        self.assertEqual(ref['rankings'], {'latest': [['AAA', 1], ['BBB', 1], ['CCC', 3]], '2025': []})
        self.assertEqual(ref['excluded'], metric['excluded'])
        self.assertEqual(ref['reading'], '说明')


class MissingNoteTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / 'data/curated/indicator-missing-notes.json').read_bytes())
        self.key = 'SP.URB.GROW'
        self.world = {'ent': {'SYC': []}, 'metrics': {self.key: dict(self.data)}, 'obs': {}}
        self.catalog = {self.key: {}}

    def apply(self):
        apply_missing_notes(self.world, self.catalog, self.data)

    def test_missing_note_is_not_an_observation(self):
        self.apply()
        cell = self.catalog[self.key]['missingNotes']['SYC']['2022']
        self.assertIn('break in series', cell['note'])
        self.assertIn('普查', cell['reading'])
        self.assertEqual(self.world['obs'], {})
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.apply()

    def test_zero_is_not_missing(self):
        self.world['obs']['SYC'] = {self.key: {'2022': 0}}
        with self.assertRaisesRegex(ValueError, 'expected a missing'):
            self.apply()

    def test_mismatched_source_rejected(self):
        for key in ('file', 'release', 'sha', 'url', 'terms', 'terms_url'):
            with self.subTest(key=key), patch.dict(self.data, {key: 'other'}):
                with self.assertRaisesRegex(ValueError, 'source mismatch'):
                    self.apply()

    def test_invalid_note_rejected(self):
        for key, value in [('id', 'XXX'), ('year', 2027), ('year', True),
                           ('key', 'unknown'), ('note', None), ('reading', ' ')]:
            with self.subTest(key=key), patch.dict(self.data['entries'][0], {key: value}):
                with self.assertRaisesRegex(ValueError, 'invalid missing-note'):
                    self.apply()


class ConfigTests(unittest.TestCase):
    def test_formal_inputs_are_locked(self):
        manifest = validate_inputs(CURRENT_INPUTS)
        self.assertGreaterEqual(len(manifest['files']), 13)

    def test_classifications_cover_release(self):
        domains, indicators = load_config()
        self.assertEqual(len(domains), 8)
        self.assertEqual(len(indicators), 206)
        self.assertEqual(indicators['UIS.EXPGDP.TOT']['domain'], 'science')
        expected = {
            'population': ['SP.URB.TOTL', 'SP.URB.GROW', 'SP.DYN.CBRT.IN', 'SP.DYN.CDRT.IN', 'SM.POP.TOTL.ZS'],
            'infrastructure': ['EG.ELC.ACCS.UR.ZS', 'EG.ELC.ACCS.RU.ZS'],
            'energy': ['AG.LND.FRST.ZS'],
        }
        candidates = json.loads((ROOT/'config/indicator-candidates.json').read_bytes())
        for domain, keys in expected.items():
            for key in keys:
                self.assertEqual(indicators[key]['domain'], domain)
                self.assertTrue(indicators[key]['reading'].strip())
                self.assertEqual([domains[n]['id'] for n, k, _ in candidates if k == key], [domain])

    def test_rejects_invalid_reading_notes(self):
        domains, indicators = load_config()
        for malformed in (None, [], '   '):
            indicators['SP.URB.GROW']['reading'] = malformed
            with patch('src.jingweizhi.indicators.config.json.loads', side_effect=[domains, indicators]):
                with self.assertRaisesRegex(ValueError, 'SP.URB.GROW: reading'):
                    load_config()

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
            data=json.loads(CURRENT_INPUTS.read_bytes());data['files']['config/domains.json']='0'*64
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
            expected = json.loads(CURRENT_INPUTS.read_bytes())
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
