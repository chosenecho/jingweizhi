"""Offline production-vector and identity-review contract regressions."""
import collections
import copy
import json
import unittest

from src.jingweizhi.geography.map_vectors import (
    IDENTITIES, LAYERS, VECTORS, geometry_info, restore_row, review_identities, vector_rows,
)


class MapDataTests(unittest.TestCase):
    def test_extent_includes_whole_geometry(self):
        p = dict(type='MultiPolygon', coordinates=[
            [[[179, 0], [180, 0], [180, 2], [179, 0]]],
            [[[-179, -1], [-178, 0], [-179, 0], [-179, -1]]],
        ])
        _, extent = geometry_info(p, 'Polygon')
        self.assertEqual(extent, [-180, -1, 180, 2])
        _, extent = geometry_info(dict(type='LineString', coordinates=[[9, 3], [0, 4], [6, 7]]),
                                  'LineString')
        self.assertEqual(extent, [0, 3, 9, 7])

    def test_invalid_geometry_is_not_silently_repaired(self):
        for ring in (
            [[0, 0], [2, 0], [2, 2], [0, 2]],
            [[0, 0], [2, 2], [2, 0], [0, 2], [0, 0]],
            [[0, 0], [181, 0], [2, 2], [0, 0]],
            [[0, 0], [180, 0], [2, 2], [0, 0]],
            [[0, 0], [10, 90], [2, 2], [0, 0]],
            [[0, 0], [True, 2], [2, 2], [0, 0]],
        ):
            with self.assertRaises(ValueError):
                geometry_info(dict(type='Polygon', coordinates=[ring]), 'Polygon')
        shell = [[0, 0], [3, 0], [3, 3], [0, 3], [0, 0]]
        with self.assertRaises(ValueError):
            geometry_info(dict(type='MultiPolygon', coordinates=[[shell], [shell]]), 'Polygon')
        with self.assertRaises(ValueError):
            geometry_info(dict(type='Polygon', coordinates=[shell, [[4, 4], [5, 4], [5, 5], [4, 4]]]),
                          'Polygon')

    def test_production_inputs_and_license_gate(self):
        layers = json.loads(LAYERS.read_bytes())
        data = json.loads(VECTORS.read_bytes())
        self.assertEqual(data['counts'], dict(rail=23425, admin=4500, rivers=1725, lakes=1303,
                                              urban=10745, nyc=679, eia=50))
        self.assertEqual(collections.Counter(x['source'] for x in data['records']), data['counts'])
        self.assertEqual(len({(r['source'], r['key']) for r in data['records']}), 42427)
        for key, raw in [('eia', 'plays.zip'), ('nyc', 'nyc.zip'), ('urban', 'urban'),
                         ('rivers', 'rivers'), ('lakes', 'lakes')]:
            self.assertEqual(data['hashes'][raw], layers['sources'][key]['sha256'])
        first = next(x for x in data['records'] if x['source'] == 'eia' and x['key'] == 'THR001')
        self.assertIn(first['geometry']['type'], ('Polygon', 'MultiPolygon'))
        sample = dict(records=[first], counts={'eia': 1})
        one = dict(layers, sources={'eia': layers['sources']['eia']})
        obj, = vector_rows(sample, one, {'USA'})
        self.assertEqual(obj['name'], 'Three Forks')
        self.assertEqual(obj['date'], '2021-12')
        self.assertNotIn('status', obj)
        with self.assertRaises(ValueError):
            list(vector_rows(sample, one, {'JPN'}))
        one['sources']['eia']['license'] = 'unknown'
        with self.assertRaisesRegex(ValueError, 'Unreviewed'):
            list(vector_rows(sample, one, {'USA'}))

    def test_review_requires_independent_evidence(self):
        reviewed = json.loads(IDENTITIES.read_bytes())
        self.assertEqual(collections.Counter(x['decision'] for x in reviewed['decisions']),
                         {'merge': 30})
        self.assertEqual(set(reviewed['redirects']), {'ror:04z8jg394', 'ror:00cfam450'})
        for pair in reviewed['decisions']:
            key = pair['secondary'].split(':')[0]
            desc = dict(name=pair['name'], category='科研组织', host='USA' if 'DOE' in key else 'DEU')
            directory = dict(sources={'ror': dict(sha256=reviewed['ror_sha256']),
                                      key: dict(sha256=pair['official_sha256'])},
                             records=[dict(desc, id=pair['primary'], source='ror'),
                                      dict(desc, id=pair['secondary'], source=key,
                                           arrangement=pair['official_url'])])
            review = dict(reviewed, decisions=[pair], redirects={
                k: v for k, v in reviewed['redirects'].items() if k == pair['primary']})
            aliases, evidence = review_identities(directory, review)
            self.assertEqual(evidence[pair['primary']][0]['record'], directory['records'][1])
            self.assertEqual(bool(aliases), pair['decision'] == 'merge')
            conflict = copy.deepcopy(review)
            conflict['decisions'][0].update(decision='merge', ror_website='https://example.org')
            with self.assertRaisesRegex(ValueError, 'conflict'):
                review_identities(directory, conflict)
            directory['records'][1]['host'] = 'JPN'
            with self.assertRaisesRegex(ValueError, 'Stale'):
                review_identities(directory, review)

    def test_defaults_are_scoped_to_directory_rows(self):
        index = dict(sources={'ror': dict(defaults=dict(license='CC0 1.0', source_sha256='digest'))})
        row = dict(properties=dict(source_id='ror', coordinate_provenance=None))
        self.assertEqual(restore_row(index, row)['properties']['source_sha256'], 'digest')
        self.assertEqual(row['observations'], [])
        self.assertIsNone(row['status'])
        city = dict(properties=dict(source_id='ror', license='original'))
        self.assertEqual(restore_row(index, city)['properties']['license'], 'original')
        self.assertNotIn('status', city)
        self.assertIsNone(restore_row({}, row)['status'])
