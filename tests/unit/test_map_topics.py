"""Snapshot invariants, classification and missing-position handling for map topics."""
import copy
import unittest
from collections import Counter

from src.jingweizhi.geography.map_topics import check_sources, expand_topics, load_topics, tag_institutions


class TopicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.sources = load_topics()
        cls.groups = {}
        for row in cls.data['records']:
            cls.groups.setdefault(row['source'], []).append(row)

    def test_adoption_totals_and_keys(self):
        check_sources(self.data, self.sources)
        self.assertEqual(self.data['counts'], dict(water=5454, banks=4193, mines=5050, refining=130,
                                                   crops=47, income=47, forest=47, deposits=47, climate=47, defence=30,
                                                   technology=265, digital=207, landuse=234, exports=204))
        for records in self.groups.values():
            self.assertEqual(len(records), len({r['key'] for r in records}))
        self.assertEqual(sum(r['geometry'] is None for r in self.groups['water']), 3)
        values = [r['value'] for r in self.groups['refining'] if r['value'] is not None]
        self.assertEqual((len(values), sum(values)), (124, 18160493))
        self.assertTrue(all('xy' not in r for r in self.groups['refining'] + self.groups['defence']))
        self.assertEqual(sum(len(r['attributes']['年度值与原标记']) for r in self.groups['defence']), 121)
        for key in ('crops', 'climate', 'forest', 'income', 'deposits'):
            self.assertEqual({r['key'] for r in self.groups[key]}, {f'JP-{i:02}' for i in range(1, 48)})
        self.assertEqual(next(r['value'] for r in self.groups['crops'] if r['key'] == 'JP-13'), 5530)

    def test_exclusions_and_identity(self):
        missing = Counter(r['host'] for r in self.groups['mines'] if not r['xy'])
        self.assertEqual(missing, dict(MNP=8, GUM=2, USA=2, VIR=1, ASM=5))
        self.assertTrue(all(r['xy'] for r in self.groups['banks']))
        self.assertTrue(all(r['xy'] or r['attributes']['位置复核'] for r in self.groups['mines']))
        self.assertEqual(next(r['xy'] for r in self.groups['banks'] if r['key'] == '10004'),
                         [-88.989642750933, 43.714717688837])
        first = self.data['records'][0]
        for changed in (dict(host='XXX'), dict(xy=[181, 1]), dict(xy=None), dict(xy=[True, 0])):
            rows = [dict(first, **changed), *self.data['records'][1:]]
            with self.assertRaises(ValueError):
                next(expand_topics(dict(self.data, records=rows), self.sources, {'USA'}, [], {}))

    def test_unreviewed_license_or_snapshot(self):
        for bad in (dict(license='unknown'), dict(sha256='0' * 64), dict(url='file://local')):
            sources = copy.deepcopy(self.sources)
            sources['water'].update(bad)
            with self.assertRaises(ValueError):
                check_sources(self.data, sources)

    def test_tags_never_create_sites(self):
        organizations = [dict(id=identity, country='USA', name=name, properties={})
                         for source in ('reserve', 'academies')
                         for name, identity in self.sources[source]['ror_ids'].items()]
        tag_institutions(organizations, self.sources)
        self.assertEqual(len(organizations), 17)
        self.assertTrue(all('topic_tags' in r['properties'] and 'coordinates' not in r for r in organizations))
        for invalid in (organizations[:-1], [*organizations, organizations[0]]):
            with self.assertRaises(ValueError):
                tag_institutions(invalid, self.sources)

