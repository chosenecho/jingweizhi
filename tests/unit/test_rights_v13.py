"""Rights decisions use exact records and artifact bytes, never license keywords."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.jingweizhi.geography import map_rights as rights


def fixture():
    spec = dict(source_id='river', source_sha256='a'*64, license='Public Domain')
    return dict(summary=dict(site_manifest_sha256='d'*64, research_objects=7, research_relations=2, rasters={'r': {}}),
                layers={'water': dict(objects=7, count_only=1, sources={'water/river': 7})},
                chunks=[dict(category='water', sha256='b'*64, file='x.js')], sources={'water/river': spec},
                vector_layers=dict(sources={}), topic_sources={}, tags={}, vector_evidence={},
                relations=dict(sources={'river': spec}, coverage=dict(by_source={'river': 2})),
                rasters={'r': dict(sha256='c'*64, sources={'USA': dict(sha256='f'*64)})},
                database=dict(source_tables={}, metrics=[]), files={})


class MetricLinksTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.raw = self.root / 'survey.csv'
        self.raw.write_bytes(b'123')
        self.sha = rights.digest(self.raw)
        self.receipt = dict(id=self.raw.name, sha256=self.sha, size=3, retrieved='2026', url='https://example.org')
        self.sidecar = self.root / 'survey.csv.meta'
        self.sidecar.write_text(json.dumps(self.receipt), 'utf8')
        self.item = dict(path='sources/survey.csv', role='international', size=3,
                         receipt=self.receipt, sidecar='.meta')
        self.inv = fixture()
        self.sources = [dict(id=mid, fetched='2026', url=self.receipt['url'], sha256=self.sha) for mid in ('A', 'B')]
        self.metrics = [dict(id=mid, family='survey', source_file=self.raw.name,
                             terms_url='terms', doc_url='doc') for mid in ('B', 'A')]
        self.inv['database'] = dict(source_tables=dict(source=self.sources), metrics=self.metrics)

    def audit(self):
        files = {}
        hashes = rights.evidence_hashes([self.root], self.root / 'site', by_path=files)
        lock = json.dumps(dict(files=[self.item])).encode()
        summary, rows = rights.ledger(self.inv, hashes, files=files, lock_bytes=lock)
        self.assertFalse(summary['release_allowed'])
        self.assertEqual(summary['release_files'], [])
        return summary, {r['key']: r for r in rows if r['kind'] == 'metrics'}

    def test_shared_original_is_not_direct_evidence_or_permission(self):
        summary, rows = self.audit()
        links = summary['metric_links']
        self.assertEqual((links['matched'], links['verified_originals']), (2, 1))
        self.assertEqual(summary['evidence']['metrics'], dict(rows=2, matched=0))
        self.assertEqual(rows['A']['original']['actual_sha256'], self.sha)
        self.assertEqual((rows['A']['doc_url'], rows['A']['license_url']), ('doc', 'terms'))
        self.assertFalse(rows['A']['cleared'])
        self.assertNotIn(str(self.root), str(rows))

    def test_missing_wrong_bytes_and_bad_sidecar(self):
        self.raw.rename(self.root / 'other.csv')
        self.assertIn('original_present', self.audit()[1]['A']['original']['failed'])
        self.raw.write_bytes(b'456')
        self.assertEqual(self.audit()[1]['A']['original']['failed'], ['original_sha256'])
        self.raw.write_bytes(b'123')
        self.sidecar.write_text('{}', 'utf8')
        self.assertEqual(self.audit()[1]['A']['original']['failed'], ['sidecar'])
        self.sidecar.unlink()
        self.assertEqual(self.audit()[0]['metric_links']['verified_originals'], 0)

    def test_bad_id_and_source_hash_do_not_borrow_another_row(self):
        self.sources[0]['id'] = 'C'
        summary, rows = self.audit()
        self.assertEqual(summary['metric_links']['matched'], 1)
        self.assertIn('linked_id', rows['A']['original']['failed'])
        self.assertTrue(rows['B']['original']['matched'])
        self.sources[0].update(id='A', sha256='f' * 64)
        self.assertEqual(self.audit()[1]['A']['original']['failed'], ['source_sha256'])
        self.sources[0]['id'] = 'B'
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.audit()

    def test_conflicting_direct_digest_and_receipt_fields(self):
        self.metrics[0]['sha256'] = '0' * 64
        self.sources[0].update(url='other', fetched='wrong')
        summary, rows = self.audit()
        self.assertEqual(summary['metric_links']['matched'], 0)
        self.assertEqual(rows['B']['original']['failed'], ['direct_consistency'])
        self.assertEqual(rows['A']['original']['failed'], ['url', 'retrieved'])
        self.metrics[0]['source_file'] = '../survey.csv'
        self.assertIn('locked_file', self.audit()[1]['B']['original']['failed'])


class MapRightsTests(unittest.TestCase):
    def test_unknown_even_with_evidence_and_distribution_claim(self):
        inv = fixture()
        inv['sources']['water/river'].update(cleared=True, redistribution='derived-public')
        result, rows = rights.ledger(inv, {'a'*64})
        self.assertFalse(result['release_allowed'])
        self.assertEqual(result['release_files'], [])
        self.assertFalse(any(r['review_candidate'] or r['cleared'] for r in rows))
        for key, n in [('objects', 7), ('relations', 2), ('rasters', 1)]:
            self.assertEqual(result['balances'][key], dict(research=n, excluded=n, review_candidates=0, cleared=0))
        self.assertEqual(result['layers']['water']['count_only'], 1)

    def test_evidence_stamp_and_site_bound_independent_review(self):
        inv = fixture()
        key = 'water/river'
        stamp = rights.fingerprint([inv['sources'][key], None, ['b'*64]])
        with patch.dict(rights.REVIEW_PINS, {key: stamp}):
            self.assertEqual(rights.ledger(inv, set())[1][0]['reason'], 'evidence_missing')
            result, rows = rights.ledger(inv, {'a'*64})
            self.assertTrue(rows[0]['review_candidate'])
            self.assertEqual(result['balances']['objects']['cleared'], 0)
            with patch.object(rights, 'APPROVALS', {('d'*64, key, stamp)}):
                result, rows = rights.ledger(inv, {'a'*64})
                self.assertEqual(result['balances']['objects']['cleared'], 7)
                self.assertEqual(result['balances']['relations']['cleared'], 0)
                self.assertFalse(result['release_allowed'])
                inv['summary']['site_manifest_sha256'] = 'e'*64
                self.assertFalse(rights.ledger(inv, {'a'*64})[1][0]['cleared'])
            inv['chunks'][0]['sha256'] = 'e'*64
            self.assertEqual(rights.ledger(inv, {'a'*64})[1][0]['reason'], 'revision_changed')
            inv['chunks'][0]['sha256'] = 'b'*64
            inv['sources'][key]['license'] = 'facts_only'
            self.assertEqual(rights.ledger(inv, {'a'*64})[1][0]['reason'], 'revision_changed')

    def test_composite_uses_all_originals_and_rejects_bad_hash(self):
        a, b = '1'*64, '2'*64
        sha = hashlib.sha256((a+b).encode()).hexdigest()
        spec = dict(files={'b': b, 'a': a}, sha256=sha)
        self.assertTrue(rights.check_evidence(spec, {a, b})['matched'])
        self.assertEqual(rights.check_evidence(spec, {sha, a})['missing'], ['b'])
        spec['sha256'] = a
        with self.assertRaises(ValueError):
            rights.check_evidence(spec, {a, b})

    def test_unbalanced_rejected(self):
        inv = fixture()
        inv['summary']['research_relations'] = 3
        with self.assertRaisesRegex(ValueError, 'relations'):
            rights.ledger(inv, set())

    def test_port_digest_combines_original_page_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pages = []
            for i, data in enumerate((b'one', b'two')):
                (root / str(i)).write_bytes(data)
                pages.append(dict(offset=i, sha256=hashlib.sha256(data).hexdigest()))
            hashes = rights.evidence_hashes([root], root / 'site')
            spec = dict(metadataSha256='a'*64, pages=pages, sha256=hashlib.sha256(b'onetwo').hexdigest())
            self.assertTrue(rights.check_evidence(spec, hashes)['matched'])
            pages.reverse()
            with self.assertRaisesRegex(ValueError, 'order'):
                rights.check_evidence(spec, hashes)

    def test_derivative_and_secondary_references_are_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / 'x.js').write_text('"identity_evidence"', 'utf8')
            obj = dict(properties=dict(identity_evidence=[dict(source=dict(sha256='a'*64),
                       review=dict(official_sha256='e'*64, official_url='https://example.org'))]))
            records = rights.supplemental(site, fixture(), lambda *args: [obj, obj])
            result, _ = rights.ledger(fixture(), {'a'*64}, records)
            self.assertEqual(result['evidence']['secondary'], dict(rows=2, matched=1))
            self.assertEqual(result['balances']['objects']['research'], 7)
            with self.assertRaises(ValueError):
                rights.evidence_hashes([site], site)

    def test_site_replay_and_release_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = root / 'site'
            site.mkdir()
            (site / 'x.js').write_bytes(b'')
            inventory = root / 'inventory.json'
            inventory.write_text(json.dumps(fixture()), 'utf8')

            def replay(_, directory):
                directory.mkdir()
                (directory / 'inventory.json').write_text(json.dumps(fixture()), 'utf8')

            with patch('tests.integration.map_inventory.generate', replay):
                out = root / 'result'
                with self.assertRaisesRegex(PermissionError, 'Distribution blocked'):
                    rights.generate(site, inventory, out, require_release=True)
                self.assertFalse(json.loads((out / 'summary.json').read_bytes())['release_allowed'])
                with self.assertRaises(ValueError):
                    rights.generate(site, inventory, out)
                inventory.write_text('{}', 'utf8')
                with self.assertRaisesRegex(ValueError, 'differs'):
                    rights.generate(site, inventory, root / 'tampered')
                self.assertFalse((root / 'tampered').exists())
