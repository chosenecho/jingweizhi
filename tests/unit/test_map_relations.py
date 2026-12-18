import copy
import json
import unittest
from pathlib import Path
from src.jingweizhi.geography.map_relations import build_relations

ROOT = Path(__file__).resolve().parents[2]

class RelationsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = json.loads((ROOT / 'data/curated/directory-source.json').read_text(encoding='utf8'))
        official = json.loads((ROOT / 'data/curated/official-directory.json').read_text(encoding='utf8'))
        cls.directory['records'].extend(official['records'])
        cls.directory['sources'].update(official['sources'])
        cls.result = build_relations(cls.directory)

    def test_historical_base_direction_and_provenance(self):
        edge = next(r for r in self.result['relations'] if r['object_id'] == 'crs_2024:1')
        self.assertEqual((edge['country'], edge['host'], edge['type']), ('USA', 'MHL', '管理或使用'))
        self.assertTrue(edge['historical'])
        self.assertIsNone(edge['ownership'])
        self.assertIsNone(edge['valid_to'])
        self.assertEqual(self.result['relation_sources']['crs_2024']['sha256'], '77fae96740935704dbcc2a899c7c5fc73242b60a48e9543e564bb76725a0614a')

    def test_organization_roles_and_date(self):
        edges = self.result['relations']
        nato = next(r for r in edges if r['object_id'] == 'nato:ALB')
        self.assertEqual((nato['country'], nato['type'], nato['valid_from']), ('ALB', '成员', '2009'))
        au = next(r for r in edges if r['object_id'] == 'au_members:BDI')
        self.assertIsNone(au['valid_from'])
        self.assertTrue(any(r['source_id'] == 'official-WTO' and r['type'] == '观察员' for r in edges))
        self.assertTrue(any(r['source_id'] == 'official-BRICS' and r['type'] == '伙伴' for r in edges))

    def test_determinism_dedup_and_license(self):
        edge = next(r for r in self.directory['records'] if r['source'] == 'nato')
        d = {'records': [edge, edge], 'sources': {'nato': self.directory['sources']['nato']}}
        self.assertEqual(build_relations(d)['relation_coverage']['count'], 1)
        changed = copy.deepcopy(d)
        changed['sources']['nato']['license'] = 'unreviewed'
        self.assertEqual(build_relations(changed)['relations'], [])
        changed = copy.deepcopy(d)
        changed['records'][1] = dict(changed['records'][1], host='ZZZ')
        self.assertRaises(ValueError, build_relations, changed)

    def test_unknown_source_and_missing_user(self):
        d = {'records': [{'id':'x', 'category':'军事基地', 'source':'unknown', 'host':'USA', 'user':None}], 'sources': {}}
        self.assertEqual(build_relations(d)['relation_coverage']['skipped']['未列使用方'], 1)
        self.assertEqual(build_relations({'records': [], 'sources': {}})['relations'], [])

if __name__ == '__main__':
    unittest.main()


