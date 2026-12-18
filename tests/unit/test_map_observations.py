import copy
import json
from pathlib import Path
import unittest

from src.jingweizhi.geography.map_observations import attach_observations, observations_for


class ObservationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = json.loads((Path(__file__).resolve().parents[2] / 'data/curated/directory-source.json').read_text('utf8'))
        cls.source = data['sources']['power']
        cls.record = next(r for r in data['records'] if r['id'] == 'power:GEODB0040538')

    def test_real_historical_capacity_and_source(self):
        observation, = observations_for(self.record, self.source)
        self.assertEqual((observation['key'], observation['value'], observation['unit']), ('power_capacity', 33.0, 'MW'))
        self.assertIsNone(observation['date'])
        self.assertEqual(observation['source_date'], self.source['date'])
        self.assertIn('观测年份未知', observation['notes'])
        self.assertEqual(observation['source']['sha256'], self.source['sha256'])

    def test_map_object_copy(self):
        obj = dict(id=self.record['id'], category='能源设施', properties=dict(source_id='power', arrangement=self.record['arrangement']))
        result = attach_observations(obj, self.source)
        self.assertEqual(result['observations'][0]['value'], 33)
        self.assertNotIn('observations', obj)

    def test_strict_fields_and_no_name_inference(self):
        for value in ['Hydro · 原库容量 -33 MW · 历史记录', 'Hydro · 原库容量 33 GW · 历史记录',
                      'Hydro · 原库容量 33 MW', 'Unknown · 原库容量 33 MW · 历史记录',
                      'Hydro · 原库容量 NaN MW · 历史记录', 'Hydro · 原库容量 33 MW · 历史记录 extra', None]:
            with self.subTest(value=value):
                obj = dict(self.record, arrangement=value, name='Hydro 33 MW')
                self.assertEqual(observations_for(obj, self.source), [])
        self.assertEqual(observations_for(dict(self.record, source='ror'), self.source), [])
        self.assertEqual(observations_for(dict(self.record, category='科研组织'), self.source), [])

    def test_metadata_must_match_reviewed_snapshot(self):
        for key, value in [('sha256', '0'*64), ('url', 'https://example.com'), ('date', None), ('license', 'unknown')]:
            source = copy.deepcopy(self.source)
            source[key] = value
            self.assertEqual(observations_for(self.record, source), [])

    def test_zero_is_observed(self):
        obj = dict(self.record, arrangement='Hydro · 原库容量 0.0 MW · 历史记录')
        self.assertEqual(observations_for(obj, self.source)[0]['value'], 0)


if __name__ == '__main__':
    unittest.main()
