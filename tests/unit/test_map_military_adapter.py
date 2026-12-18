import copy
import json
import unittest
from src.jingweizhi.geography import map_military as military

class MilitaryAdapterTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(military.DATA.read_text(encoding='utf8'))

    def test_adopts_real_facts_without_coordinates_or_dates(self):
        result=military.build_military({'USA','JPN'}, self.data)
        self.assertEqual(result['coverage']['objects'],5)
        self.assertEqual(result['coverage']['relations'],1)
        for obj in result['objects']:
            self.assertIsNone(obj['coordinates'])
            self.assertIn('license',obj['properties'])
            self.assertIn('source_sha256',obj['properties'])
        facilities=[o for o in result['objects'] if o['category']=='军工生产设施']
        self.assertTrue(all(o['date'] is None for o in facilities))
        self.assertEqual(self.data,json.loads(military.DATA.read_text(encoding='utf8')))

    def test_scope_filters_both_relation_endpoints(self):
        result=military.build_military({'USA'},self.data)
        self.assertEqual(result['coverage']['objects'],5)
        self.assertEqual(result['coverage']['excluded_relations'],1)
        self.assertEqual(military.build_military({'JPN'},self.data)['objects'],[])
        self.assertRaises(ValueError,military.build_military,{'US'},self.data)

    def test_proposed_status_value_and_direction(self):
        for key,value in [('type','交付'),('status','成交'),('country','JPN'),('host','USA'),('value_usd',True),('valid_from','2025-01-02'),('historical',False)]:
            with self.subTest(key=key):
                data=copy.deepcopy(self.data);data['relations'][0][key]=value
                self.assertRaises(ValueError,military.build_military,{'USA','JPN'},data)

    def test_dates_source_and_enterprise_references(self):
        mutations=[lambda d:d['sources']['dsca-25-08'].update(retrieved='2025-01-01'),
                   lambda d:d['sources']['dsca-25-08'].update(sha256='a'*64),
                   lambda d:d['sources']['lockheed-aeronautics'].update(license_status='public_domain'),
                   lambda d:d['objects'][1]['properties'].update(entity_id='missing'),
                   lambda d:d['objects'][1].update(date='2026-12-14'),
                   lambda d:d['objects'][1].update(coordinates=[0,0]),
                   lambda d:d['relations'][0].update(object_id='missing'),
                   lambda d:d['objects'][-1]['properties'].update(congress_notification_date='2027-01-01'),
                   lambda d:d['objects'][-1]['properties'].update(estimated_total_usd=float('nan'))]
        for mutation in mutations:
            data=copy.deepcopy(self.data);mutation(data)
            # Excluded records must also be validated.
            self.assertRaises(ValueError,military.build_military,set(),data)

    def test_input_order_and_duplicate_ids(self):
        expected=military.build_military({'USA','JPN'},self.data)
        self.data['objects'].reverse()
        self.assertEqual(military.build_military({'USA','JPN'},self.data),expected)
        self.data['objects'].append(self.data['objects'][0])
        self.assertRaises(ValueError,military.build_military,{'USA','JPN'},self.data)

if __name__=='__main__': unittest.main()
