"""Spatial directory generation uses real source locations and honest coverage."""
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from src.jingweizhi.geography import map_platform as maps


class MapPlatformTests(unittest.TestCase):
    def setUp(self):
        from unittest.mock import patch
        patcher = patch.object(maps, "CITIES", Path("nonexistent-cities-test.json"))
        patcher.start()
        self.addCleanup(patcher.stop)
        military_patch = patch.object(maps, 'default_military', return_value={
            'objects': [], 'relations': [], 'sources': {}, 'coverage': {}})
        military_patch.start()
        self.addCleanup(military_patch.stop)

    def fixture(self, root, records, supplement=None):
        value = dict(records=records, sources={'s': dict(title='Source', sha256='digest',
                     date='2020 historical', license='CC0')}, supplement=supplement or [])
        (root / 'directory-data.js').write_text('const DIRECTORY_DATA=' + json.dumps(value) + ';', encoding='utf8')

    def record(self, id='s:1', **kwargs):
        return dict(id=id, name='Facility', category='军事基地', host='USA', source='s',
                    source_url='https://example.org', region='City', **kwargs)

    def test_explicit_points_and_missing_coverage(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            a = self.record(coordinates=[0, 0], precision='point')
            self.fixture(root, [a, a, self.record('s:2')], [['军事基地', 'Unknown', 'USA']])
            index = maps.build(root, coordinates={})
            self.assertEqual(index['coverage']['records'], 4)
            self.assertEqual(index['coverage']['unique_records'], 3)
            self.assertEqual(index['coverage']['located'], 1)
            self.assertEqual(index['coverage']['unlocated'], 2)
            self.assertEqual(index['coverage']['duplicate_records'], 1)
            self.assertEqual(index['coverage']['objects'], 2)
            self.assertEqual(index['coverage']['mapped_objects'], 1)
            self.assertEqual(index['coverage']['unlocated_objects'], 1)
            self.assertEqual(index['categories'][0]['id'], '军事基地')
            text = (root / index['chunks'][0]['file']).read_text('utf8')
            objects = json.loads(text.split(']=', 1)[1].rstrip(';'))
            self.assertEqual(objects[0]['coordinates'], [0, 0])
            self.assertEqual(objects[0]['date'], '2020 historical')
            self.assertEqual(objects[0]['properties']['source_record_id'], 's:1')
            self.assertNotIn('status', objects[0])
            self.assertNotIn('observations', objects[0])
            self.assertEqual(objects[1]['id'], 's:2')
            self.assertIsNone(objects[1]['coordinates'])
            self.assertEqual(objects[1]['precision'], '未提供位置')
            self.assertEqual(index['chunks'][0]['count'], 2)
            self.assertEqual(index['chunks'][0]['categories'], ['军事基地'])
            self.assertEqual(index['chunks'][0]['bounds'], [0, 0, 0, 0])
            layer = index['categories'][0]
            self.assertEqual((layer['objects'], layer['regions'], layer['bytes']), (2, 1, len(text.encode())))
            self.assertEqual(layer['sources'], [dict(name='Source', date='2020 historical', count=2)])
            maps.validate(root, coordinates={})
            (root / maps.FILES[0]).write_text('stale', encoding='utf8')
            with self.assertRaises(AssertionError):
                maps.validate(root, coordinates={})

    def test_city_points_have_separate_coverage_and_chunks(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [self.record()])
            source = dict(id='ror', url='https://example.org', sha256='hash', license='CC0', version='2020')
            city = dict(id='geonames:123', name='City', host='USA', country='US',
                        coordinates=[10, 20], source=source, population=None, population_date=None)
            cities = dict(records=[city], conflicting_ids=['geonames:456'], coverage='limited')
            index = maps.build(root, coordinates={}, cities=cities)
            coverage = index['coverage']
            self.assertEqual(coverage['directory_source_records'], 1)
            self.assertEqual(coverage['source_identity_records'], 1)
            self.assertEqual(coverage['city_points'], 1)
            self.assertEqual(coverage['city_conflicting_ids'], 1)
            self.assertEqual(coverage['unlocated_objects'], 1)
            chunk = next(c for c in index['chunks'] if c['categories'] == ['城市'])
            text = (root / chunk['file']).read_text('utf8')
            obj, = json.loads(text.split(']=', 1)[1].rstrip(';'))
            self.assertEqual(obj['id'], 'geonames:123')
            self.assertEqual(obj['country'], 'USA')
            self.assertEqual(obj['coordinates'], [10, 20])
            self.assertIsNone(obj['properties']['population'])
            self.assertEqual(obj['properties']['license'], 'CC0')
            maps.validate(root, coordinates={}, cities=cities)
            with self.assertRaises(ValueError):
                maps.build(root, coordinates={}, cities={'records': [city, city]})

    def test_country_ids_never_supply_city_or_organisation_points(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [dict(self.record('ror:1'), source='ror', host='JPN', category='科研组织')])
            data = maps.parse(root / 'directory-data.js')
            data['sources']['ror'] = data['sources']['s']
            (root / 'directory-data.js').write_text('const DIRECTORY_DATA=' + json.dumps(data) + ';', encoding='utf8')
            coordinates = {'ror:1':dict(coordinates=[139, 35], source_sha256='digest',
                                         source_id='ror', geonames_id=1861060)}
            source = dict(id='ror', url='https://example.org', sha256='hash', license='CC0', version='2020')
            city = dict(id='geonames:1861060', name='Japan', host='JPN', country='JP',
                        coordinates=[139, 35], source=source)
            # Same spelling and coordinates alone cannot justify a country match.
            other = dict(city, id='geonames:123')
            index = maps.build(root, coordinates=coordinates, cities={'records':[city, other]})
            self.assertEqual(index['coverage']['city_points'], 1)
            self.assertEqual(index['coverage']['country_level_organizations'], 1)
            self.assertEqual(index['coverage']['country_level_places'], 1)
            self.assertEqual(index['coverage']['objects'], 3)
            for chunk in index['chunks']:
                rows = json.loads((root / chunk['file']).read_text('utf8').split(']=', 1)[1].rstrip(';'))
                for row in rows:
                    if row['id'] == 'geonames:123':
                        self.assertEqual(row['coordinates'], [139, 35])
                    else:
                        self.assertIsNone(row['coordinates'])
                        self.assertIn('国家或地区', row['precision'])
            with self.assertRaisesRegex(ValueError, 'identity mismatch'):
                maps.build(root, coordinates=coordinates, cities={'records':[dict(city, country='US')]})

    def test_explicit_status_survives_as_a_top_level_filterable_field(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [self.record(status='active'), self.record('s:2', status='unknown')])
            index = maps.build(root, coordinates={})
            rows = []
            for chunk in index['chunks']:
                text = (root / chunk['file']).read_text('utf8')
                rows.extend(json.loads(text.split(']=', 1)[1].rstrip(';')))
            self.assertEqual({row['id']: row['status'] for row in rows},
                             {'s:1': 'active', 's:2': 'unknown'})

    def test_validity_and_enrichment_hash(self):
        self.assertIsNone(maps._coordinates({'coordinates': [181, 0]}))
        self.assertIsNone(maps._coordinates({'coordinates': [True, 0]}))
        self.assertIsNone(maps._coordinates({'coordinates': [0, float('nan')]}))
        self.assertEqual(maps._coordinates({'longitude': '120', 'latitude': '30'}), [120, 30])
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [self.record()])
            coords = {'s:1': dict(coordinates=[10, 20], source_sha256='digest', precision='city')}
            self.assertEqual(maps.build(root, coords)['coverage']['located'], 1)
            coords['s:1']['source_sha256'] = 'incorrect'
            with self.assertRaises(ValueError):
                maps.build(root, coords)

    def test_chunk_budget_and_conflicting_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [self.record('s:' + str(i), coordinates=[10, 20])
                                for i in range(maps.CHUNK_SIZE + 1)])
            index = maps.build(root, {})
            self.assertEqual([c['count'] for c in index['chunks']], [2000, 1])
            self.assertEqual(len(maps.files(root)), 3)
            first = (root / maps.FILES[0]).read_bytes()
            maps.build(root, {})
            self.assertEqual(first, (root / maps.FILES[0]).read_bytes())
            self.fixture(root, [self.record(), self.record(coordinates=[10, 20])])
            with self.assertRaises(ValueError):
                maps.build(root, {})

    def test_country_category_chunks_isolate_layer_loading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            airport = self.record('s:airport', coordinates=[10, 20])
            airport['category'] = '机场'
            research = self.record('s:research', coordinates=[30, 40])
            research['category'] = '科研组织'
            self.fixture(root, [airport, research])
            index = maps.build(root, {})
            self.assertEqual(len(index['chunks']), 2)
            for category in ['机场', '科研组织']:
                chunks = [c for c in index['chunks'] if category in c['categories']]
                self.assertEqual(len(chunks), 1)
                chunk = chunks[0]
                self.assertEqual(chunk['categories'], [category])
                self.assertEqual(chunk['count'], 1)
                self.assertEqual(chunk['key'], 'USA-' + hashlib.sha256(category.encode('utf8')).hexdigest()[:8])
                text = (root / chunk['file']).read_text('utf8')
                objects = json.loads(text.split(']=', 1)[1].rstrip(';'))
                self.assertEqual([obj['category'] for obj in objects], [category])
            maps.validate(root, {})

    def test_city_and_military_records_share_index_without_fabricated_points(self):
        from src.jingweizhi.geography.map_military import build_military
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [])
            city = dict(id='geonames:123', name='City', host='USA', coordinates=[1, 2],
                        precision='城市中心概略位置', source={'id':'ror','url':'https://example.org',
                        'sha256':'a'*64,'license':'CC0','version':'v1'}, ror_ids=['one'])
            index = maps.build(root, coordinates={}, cities={'records':[city]},
                               military=build_military({'USA'}))
            categories = {row['id']: row for row in index['categories']}
            self.assertEqual(categories['城市']['count'], 1)
            self.assertEqual(categories['军工企业']['unlocated'], 1)
            chunks = [root / chunk['file'] for chunk in index['chunks']]
            payload = ''.join(path.read_text('utf8') for path in chunks)
            self.assertIn('geonames:123', payload)
            self.assertIn('military-company:lockheed-martin', payload)

    def test_object_identity_and_relation_coverage(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root, [self.record()])
            edge = dict(id='relation:one', type='拟议出售', source_id='government')
            military = dict(objects=[], relations=[edge], sources={}, coverage={'relations': 1})
            index = maps.build(root, coordinates={}, cities={'records': []}, military=military)
            coverage = index['relation_coverage']
            self.assertEqual(coverage['count'], len(index['relations']))
            self.assertEqual(coverage['by_type']['拟议出售'], 1)
            self.assertEqual(coverage['by_source']['government'], 1)
            duplicate = dict(id='s:1', name='Duplicate', category='军工企业', country='USA',
                             coordinates=None, properties={'source_id': 'other'})
            military['objects'] = [duplicate]
            with self.assertRaisesRegex(ValueError, 'conflicting military object'):
                maps.build(root, coordinates={}, cities={'records': []}, military=military)

    def test_raw_adoption_verifies_hash_and_exact_id(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / 'research/expansion/airports.raw'
            raw.parent.mkdir(parents=True)
            raw.write_text('id,longitude_deg,latitude_deg\n123,10,20\n456,30,40\n', encoding='utf8')
            digest = hashlib.sha256(raw.read_bytes()).hexdigest()
            d = dict(records=[dict(id='airports:123')], sources={'airports': {'sha256': digest}})
            coords = maps.collect_coordinates(d, root)
            self.assertEqual(list(coords), ['airports:123'])
            self.assertEqual(coords['airports:123']['coordinates'], [10, 20])
            raw.write_text('changed', encoding='utf8')
            with self.assertRaises(ValueError):
                maps.collect_coordinates(d, root)

    def test_ror_city_precision_excludes_multiple_locations(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            raw = root / 'research/round6/ror.raw'
            raw.parent.mkdir(parents=True)
            location = dict(geonames_id=1, geonames_details=dict(name='City', lng=10, lat=20))
            rows = [dict(id='https://ror.org/one', locations=[location]),
                    dict(id='https://ror.org/two', locations=[location, location]),
                    dict(id='https://ror.org/three', locations=[location])]
            with zipfile.ZipFile(raw, 'w') as archive:
                archive.writestr('ror.json', json.dumps(rows))
            directory = dict(sources={'ror': {'sha256': hashlib.sha256(raw.read_bytes()).hexdigest()}},
                             records=[dict(id='ror:one', region='City'),
                                      dict(id='ror:two', region='City'),
                                      dict(id='ror:three', region='Other city')])
            coords = maps.collect_coordinates(directory, root)
            self.assertEqual(list(coords), ['ror:one'])
            self.assertIn('城市', coords['ror:one']['precision'])


if __name__ == '__main__':
    unittest.main()
