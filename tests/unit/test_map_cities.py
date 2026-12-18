import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from src.jingweizhi.geography.map_cities import build


class MapCitiesTests(unittest.TestCase):
    def archive(self, rows):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        path = Path(temporary.name) / 'ror.raw'
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('v2.16-ror-data.json', json.dumps(rows))
        curated = Path(temporary.name) / 'curated.json'
        curated.write_text(json.dumps({'records': [{'id': 'ror:' + row['id'].split('/')[-1], 'source': 'ror', 'region': 'Example City', 'host': 'XYZ'} for row in rows]}), encoding='utf8')
        self.curated = curated
        return path

    @staticmethod
    def row(org, geonames_id=123, **details):
        location = {'geonames_id': geonames_id, 'geonames_details': {
            'name': 'Example City', 'country_code': 'XY', 'lng': 12.5,
            'lat': -4.25, **details}}
        return {'id': f'https://ror.org/{org}', 'locations': [location]}

    def test_stable_id_country_coordinate_sources_and_no_population(self):
        path = self.archive([self.row('abc')])
        result = build(path, expected_sha256=None, curated_path=self.curated)
        city, = result['records']
        self.assertEqual(city['id'], 'geonames:123')
        self.assertEqual(city['country'], 'XY')
        self.assertEqual(city['coordinates'], [12.5, -4.25])
        self.assertIsNone(city['population'])
        self.assertIsNone(city['population_date'])
        self.assertEqual(city['source']['sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual(city['source']['license'], 'CC0 1.0')

    def test_multiple_organizations_deduplicate_and_sort(self):
        path = self.archive([self.row('bbb'), self.row('aaa')])
        city, = build(path, expected_sha256=None, curated_path=self.curated)['records']
        self.assertEqual(city['ror_ids'], ['aaa', 'bbb'])

    def test_missing_location_fields_are_skipped(self):
        path = self.archive([self.row('abc', geonames_id=None),
                             self.row('def', lat=100)])
        self.assertEqual(build(path, expected_sha256=None, curated_path=self.curated)['records'], [])

    def test_conflicting_city_identity_is_rejected(self):
        path = self.archive([self.row('abc'), self.row('def', lng=13)])
        result = build(path, expected_sha256=None, curated_path=self.curated)
        self.assertEqual(result['records'], [])
        self.assertEqual(result['conflicting_ids'], ['geonames:123'])

    def test_source_hash_is_verified(self):
        path = self.archive([self.row('abc')])
        with self.assertRaisesRegex(ValueError, 'SHA-256 mismatch'):
            build(path, expected_sha256='0' * 64)


if __name__ == '__main__':
    unittest.main()
