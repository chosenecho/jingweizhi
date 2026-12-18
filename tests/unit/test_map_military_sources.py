import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class MilitarySourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'data/curated/map-military.json').read_text(encoding='utf8'))

    def test_sources_and_references(self):
        data = self.data
        self.assertEqual(data['version'], 1)
        for source in data['sources'].values():
            self.assertRegex(source['sha256'], r'^[a-f0-9]{64}$')
            self.assertTrue(source['url'].startswith('https://'))
            self.assertTrue(source['license_url'].startswith('https://'))
            self.assertIn(source['license_status'], ('facts_only', 'us_government_facts'))
            self.assertTrue(source['license'])
        ids = [obj['id'] for obj in data['objects']]
        self.assertEqual(len(ids), len(set(ids)))
        for obj in data['objects']:
            self.assertIn(obj['source_id'], data['sources'])
            self.assertEqual(obj['source_url'], data['sources'][obj['source_id']]['url'])
            self.assertIsNone(obj['coordinates'])
            self.assertRegex(obj['country'], r'^[A-Z]{3}$')
        for relation in data['relations']:
            self.assertIn(relation['object_id'], ids)
            self.assertIn(relation['source_id'], data['sources'])

    def test_facilities_are_linked_to_company_and_dates_are_unknown(self):
        objects = {obj['id']:obj for obj in self.data['objects']}
        facilities = [obj for obj in objects.values() if obj['category'] == '军工生产设施']
        self.assertEqual(len(facilities), 3)
        for obj in facilities:
            company = objects[obj['properties']['entity_id']]
            self.assertEqual(company['category'], '军工企业')
            self.assertTrue(obj['properties']['city'])
            self.assertIsNone(obj['date'])
            self.assertIsNone(obj['coordinates'])
        self.assertIn('F-35 中央机翼', objects['military-facility:lockheed-marietta']['properties']['products'])

    def test_proposed_sale_is_not_delivery(self):
        relation = self.data['relations'][0]
        self.assertEqual((relation['country'], relation['host']), ('USA', 'JPN'))
        self.assertEqual((relation['type'], relation['status']), ('拟议军售', '拟议'))
        self.assertEqual(relation['value_usd'], 3640000000)
        self.assertEqual(relation['date'], '2026-01-13')
        self.assertTrue(relation['historical'])
        self.assertIsNone(relation['valid_from'])
        self.assertIsNone(relation['valid_to'])
        sale = next(o for o in self.data['objects'] if o['id'] == relation['object_id'])
        self.assertEqual(sale['properties']['congress_notification_date'], '2025-01-02')
        self.assertEqual([x['quantity'] for x in sale['properties']['items']], [1000,200])

if __name__ == '__main__':
    unittest.main()
