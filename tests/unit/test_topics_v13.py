"""Regression checks against the v12 baseline and the four v13 source snapshots."""
import hashlib
import json
import unittest
from collections import Counter
from copy import deepcopy

from src.jingweizhi.geography.map_topics import check_sources, expand_topics, load_topics
from src.jingweizhi.geography.map_topics_v13 import SOURCES, trade_relations, validate


class RegionalTopics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.sources = load_topics()
        cls.rows = {(r['source'], r['key']): r for r in cls.data['records'] if r['source'] in SOURCES}
        cls.codes = {r['host'] for r in cls.rows.values()}
        # expand_topics validates the full source manifest before expanding the first record.
        # Place the non-spatial series first so tests need neither GEOS nor district fixtures.
        reordered = dict(cls.data, records=[*cls.rows.values(),
                          *(r for r in cls.data['records'] if r['source'] not in SOURCES)])
        expanded = expand_topics(reordered, cls.sources, cls.codes, [], {})
        cls.objects = {k: next(expanded) for k in cls.rows}

    def test_legacy_inputs_identical(self):
        prior = dict(records=[r for r in self.data['records'] if r['source'] not in SOURCES])
        for key in ('counts', 'hashes'):
            prior[key] = {k: v for k, v in self.data[key].items() if k not in SOURCES}
        raw = json.dumps(prior, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         '876d7e0bec6e9e9c1ce7aaa96cde3a21200782ea81248d8392915a7c319d86a8')

    def test_no_invented_locations_or_periods(self):
        self.assertEqual(len(self.objects), 910)
        for (key, code), obj in self.objects.items():
            self.assertIsNone(obj['coordinates'])
            self.assertNotIn('geometry', obj)
            self.assertEqual(obj['date'], '2022' if key == 'landuse' else '2025')
            self.assertEqual(obj['id'], f'topic:{key}:{code}')
            self.assertEqual(obj['properties']['source_sha256'], SOURCES[key]['sha256'])
        self.assertEqual(self.objects['landuse', 'FI20']['country'], 'ALA')
        self.assertEqual(self.objects['digital', 'FRY3']['country'], 'GUF')
        self.assertEqual(self.objects['technology', 'FRY4']['country'], 'REU')

    def test_regional_observations(self):
        for key, unit, value in [('technology', '千人', 42.2), ('digital', '%', 92.03)]:
            obs, = self.objects[key, 'BE10']['observations']
            self.assertEqual((obs['unit'], obs['value'], obs['date']), (unit, value, '2025'))
        land = self.rows['landuse', 'AT11']['attributes']['用途面积']
        self.assertEqual(land['U220'], [10, 'u'])
        self.assertEqual(land['U110'], [1881, None])
        self.assertNotIn('U130', land)
        self.assertEqual(Counter(flag for (k, _), row in self.rows.items() if k == 'landuse'
                                 for _, flag in row['attributes']['用途面积'].values()), {None: 3129, 'u': 601})

    def test_trade_amounts_direction_and_flags(self):
        edges, sources = trade_relations(self.data, self.codes)
        self.assertEqual(len(edges), 24114)
        self.assertEqual(set(sources), {'topic:exports'})
        by_id = {edge['id']: edge for edge in edges}
        self.assertEqual(len(by_id), len(edges))
        self.assertEqual(sum(edge['status'] == 'e' for edge in edges), 2558)
        self.assertNotIn('trade:AIA:AZE:2025', by_id)
        self.assertEqual(self.rows['exports', 'AZE']['attributes']['出口方明细']['AIA'], [None, 'e'])
        self.assertEqual(by_id['trade:USA:CAN:2025']['value'], '336518346659')
        self.assertEqual(by_id['trade:JPN:USA:2025']['value'], '137200434510')
        self.assertEqual(by_id['trade:USA:JPN:2025']['value'], '82067282041')
        for edge in edges:
            origin, dest = edge['country'], edge['host']
            self.assertNotEqual(origin, dest)
            self.assertEqual((edge['date'], edge['unit']), ('2025', 'USD'))
            obj = self.objects['exports', dest]
            self.assertEqual(edge['object_id'], obj['id'])
            self.assertEqual([edge['value'], edge['status']], obj['properties']['出口方明细'][origin])

    def test_reject_misjoins_missing_as_zero_and_source_changes(self):
        row = self.rows['digital', 'BE10']
        for mutation in [dict(value=True), dict(value=None), dict(value=101), dict(host='USA'), dict(xy=[0, 0])]:
            with self.assertRaises(ValueError):
                validate(dict(row, **mutation), self.codes)
        for origin, cell in [('CAN', ['1', None]), ('XXX', ['1', None]), ('USA', ['-1', 'e']),
                             ('USA', [None, None]), ('USA', ['1', 'x'])]:
            bad = deepcopy(self.rows['exports', 'CAN'])
            bad['attributes']['出口方明细'][origin] = cell
            with self.assertRaises(ValueError):
                validate(bad, self.codes)
        sources = deepcopy(self.sources)
        sources['digital']['date'] = '2026'
        with self.assertRaises(ValueError):
            check_sources(self.data, sources)
