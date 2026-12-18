import copy
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from src.jingweizhi.geography.map_identity_audit import audit, directory_records, iter_rows
from src.jingweizhi.geography.map_vectors import IDENTITIES, review_identities


def row(key, source, category='组织', xy=None, name='Test'):
    return dict(id=key, name=name, category=category, country='AAA', coordinates=xy,
                properties=dict(source_id=source, source_record_id=key))


def edge(key, country, historical):
    return dict(id='relation:' + key, object_id=key, country=country, host='AAA',
                source_id='catalog', type='目录关联', historical=historical)


class IdentityTest(unittest.TestCase):
    def setUp(self):
        review = json.loads(IDENTITIES.read_bytes())
        primary = next(iter(review['redirects']))
        pair = next(p for p in review['decisions'] if p['primary'] == primary)
        proof = review['redirects'][primary]
        self.review = dict(review, decisions=[pair], redirects={primary: proof})
        desc = dict(category='科研组织', host='DEU', name=pair['name'])
        source = 'official-DE-HELMHOLTZ'
        self.directory = dict(sources={'ror': dict(sha256=review['ror_sha256']),
                                       source: dict(sha256=pair['official_sha256'])},
                              records=[dict(desc, id=primary, source='ror'),
                                       dict(desc, id=pair['secondary'], source=source,
                                            arrangement=pair['official_url'])])

    def test_redirect_bound_to_pair_and_domain(self):
        aliases, evidence = review_identities(self.directory, self.review)
        old, primary = next(iter(aliases.items()))
        proof = evidence[primary][0]['review']['redirect']
        self.assertEqual(proof['secondary'], old)
        self.assertEqual(evidence[primary][0]['review']['reviewed'], '2026-12-15')
        for change in [dict(status=302), dict(location='https://example.org/'),
                       dict(url='https://example.org/'), dict(retrieved='2026-12-13')]:
            bad = copy.deepcopy(self.review)
            redirect = bad['redirects'][primary]
            redirect['header'].update(change)
            redirect['header_sha256'] = sha256(json.dumps(redirect['header'], indent=2).encode()).hexdigest()
            with self.assertRaisesRegex(ValueError, 'conflict'):
                review_identities(self.directory, bad)
        with self.assertRaisesRegex(ValueError, 'conflict'):
            review_identities(self.directory, dict(self.review, redirects={}))
        self.directory['records'][1].update(lon=0, lat=0)
        with self.assertRaisesRegex(ValueError, 'conflict'):
            review_identities(self.directory, self.review)

    def test_mixed_layers_and_joint_candidates_do_not_merge(self):
        rows = [row('a', 'x'), row('b', 'y', name='ＴＥ-ＳＴ'), row('c', 'z', category='城市')]
        edges = [edge('a', 'AAA', False), edge('b', 'BBB', True)]
        result, candidates, parties = audit(rows, {}, {}, edges)
        self.assertEqual(result['unlocated'], 3)
        self.assertEqual(result['groups']['host_name_cross_same_layer'], 1)
        self.assertEqual(result['potential_shared_use'], [dict(rule='host_name', ids=['a', 'b'])])
        self.assertEqual(candidates[0]['shared_categories'], ['组织'])
        self.assertEqual(result['multiple_user_countries'], [])
        self.assertIsNone(parties['a'][0]['ownership'])
        self.assertTrue(parties['b'][0]['historical'])

    def test_multiple_party_alias_and_missing_coordinates(self):
        rows = [row('a', 'x', xy=[0, 0]), row('b', 'y', xy=[0, 0]), row('c', 'x')]
        result, _, parties = audit(rows, {'old': 'a'}, {}, [edge('a', 'AAA', False), edge('old', 'BBB', True)])
        self.assertEqual(result['located'], 2)
        self.assertEqual(result['groups']['anchor_cross'], 1)
        self.assertEqual(result['multiple_user_countries'], ['a'])
        self.assertEqual(len(parties['a']), 2)

    def test_integrity_failures(self):
        a, b = row('a', 'x'), row('b', 'x')
        b['properties']['source_record_id'] = 'a'
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            audit([a, b], {}, {}, [])
        with self.assertRaisesRegex(ValueError, 'Missing original'):
            audit([a], {}, {}, [], {('x', 'b')})
        with self.assertRaisesRegex(ValueError, 'Broken relation'):
            audit([a], {}, {}, [edge('unknown', 'AAA', False)])
        with self.assertRaisesRegex(ValueError, 'Missing reviewed'):
            audit([a], {'b': 'missing'}, {}, [])
        with self.assertRaisesRegex(ValueError, 'Inconsistent'):
            audit([a], {}, {'a': [dict()]}, [])

    def test_same_source_repeat_must_be_identical(self):
        record = dict(id='key', source='s', name='original')
        self.assertEqual(directory_records(dict(records=[record, record.copy()])), {('s', 'key')})
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            directory_records(dict(records=[record, dict(record, name='changed')]))

    def test_shard_hash(self):
        with TemporaryDirectory() as temp:
            name = 'map-platform-country-AAA.js'
            (Path(temp) / name).write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'digest'):
                list(iter_rows(Path(temp), dict(chunks=[dict(file=name, key='AAA', sha256='0'*64)])))
