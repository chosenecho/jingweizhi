"""WPI locations are adopted only for exact, country-checked directory IDs."""
import json
import copy
import unittest
from datetime import date
from pathlib import Path

from src.jingweizhi.map_ports import URL, match, build

ROOT = Path(__file__).resolve().parents[2]


class MapPortsTests(unittest.TestCase):
    def test_country_checked_match_and_conflict_omission(self):
        row = dict(id='ports:1-7', source='ports', source_url=URL, name='Harbor', host='USA')
        feature = dict(attributes=dict(OBJECTID=7, World_Port_Index_Number=1,
                                       Main_Port_Name='Harbor', Country_Code='United States'),
                        geometry=dict(x=10.12345678, y=-20.12345678))
        points, omitted = match([row], [feature])
        self.assertEqual(points, {'ports:1-7': [10.123457, -20.123457]})
        self.assertEqual(omitted, {})
        wrong_host = dict(row, host='CAN')
        self.assertEqual(match([wrong_host], [feature]), ({}, {'ports:1-7': 'conflict'}))
        missing = dict(row, id='ports:99-8')
        self.assertEqual(match([missing], [feature]), ({}, {'ports:99-8': 'missing'}))
        for geometry in [dict(x=181, y=0), dict(x=0, y=0), dict(x=True, y=1),
                         dict(x=float('nan'), y=1), None]:
            changed = dict(feature, geometry=geometry)
            self.assertEqual(match([row], [changed]), ({}, {'ports:1-7': 'invalid geometry'}))
        changed = copy.deepcopy(feature)
        changed['attributes']['Main_Port_Name'] = 'Different'
        self.assertEqual(match([row], [changed]), ({}, {'ports:1-7': 'conflict'}))
        with self.assertRaisesRegex(ValueError, 'duplicate OBJECTID'):
            match([row], [feature, feature])
        with self.assertRaisesRegex(ValueError, 'duplicate directory id'):
            match([row, row], [feature])

    def test_current_formal_dataset_and_provenance(self):
        data = build(date(2026, 12, 14))
        curated = json.loads((ROOT / 'data/curated/map-ports.json').read_text('utf8'))
        self.assertEqual(data, curated)
        self.assertEqual(len(data['points']), 3728)
        self.assertEqual(data['omitted'], {})
        self.assertEqual(data['source']['license'], 'Public Domain')
        self.assertEqual(len(data['source']['pages']), 4)
        self.assertTrue(all(data['points'].values()))


if __name__ == '__main__':
    unittest.main()
