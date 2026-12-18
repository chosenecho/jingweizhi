import tempfile
import unittest
from pathlib import Path

from tests.integration import map_inventory as audit


class InventoryTest(unittest.TestCase):
    def test_script_validates_key_and_rejects_code(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'part.js'
            path.write_text('globalThis.T=globalThis.T||{};globalThis.T["k"]=[1];', 'utf8')
            self.assertEqual(audit.script(path, 'T', 'k'), [1])
            with self.assertRaises(ValueError):
                audit.script(path, 'T', 'other')
            path.write_text('globalThis.T=[1];alert(1);', 'utf8')
            with self.assertRaises(ValueError):
                audit.script(path, 'T')

    def test_manifest_corruption_and_traversal(self):
        with tempfile.TemporaryDirectory() as directory:
            site = Path(directory).resolve() / 'site'
            site.mkdir()
            data = site / 'payload'
            data.write_bytes(b'1')
            sha = audit.digest(data)
            manifest = site / 'SHA256SUMS.txt'
            manifest.write_text(sha + '  payload', 'utf8')
            self.assertEqual(audit.verify_manifest(site)['payload']['bytes'], 1)
            data.write_bytes(b'2')
            with self.assertRaises(ValueError):
                audit.verify_manifest(site)
            (site.parent / 'external').write_bytes(b'1')
            manifest.write_text(sha + '  ../external', 'utf8')
            with self.assertRaises(ValueError):
                audit.verify_manifest(site)

    def test_geometry_and_missing(self):
        self.assertEqual(audit.geometry_kind(dict(coordinates=None)), 'missing')
        self.assertEqual(audit.geometry_kind(dict(coordinates=[0, 0])), 'Point')
        for invalid in ([False, 0], [181, 0], [0, float('nan')]):
            with self.assertRaises(ValueError):
                audit.position(invalid)
        with self.assertRaises(ValueError):
            audit.geometry_kind(dict(coordinates=[1, 1], geometry=dict(
                type='Polygon', coordinates=[[[0, 0], [1, 0], [0, 1], [0, 2]]])))

    def test_missing_zero_and_contributions(self):
        tile = dict(width=3, height=1, dx=.25, dy=-.25, values=[None, 0, 5], contributions=[0, 1, 6])
        self.assertEqual(audit.tile_stats(tile, True),
                         dict(records=3, located=2, zero=1, contributions=7, persons=5))
        tile['contributions'][0] = 1
        with self.assertRaises(ValueError):
            audit.tile_stats(tile, True)
        tile['values'][0] = -1
        with self.assertRaises(ValueError):
            audit.tile_stats(tile, True)
        self.assertEqual(audit.tile_stats(tile, False)['located'], 3)

    def test_visual_only_gray_is_not_population(self):
        tile = dict(width=3, height=1, dx=.1, dy=-.1, values=[None, 0, 255])
        self.assertIsNone(audit.tile_stats(tile, False, gray=True)['persons'])
        for value in (-1, 256, 1.5):
            tile['values'][1] = value
            with self.assertRaises(ValueError):
                audit.tile_stats(tile, False, gray=True)

    def test_relation_direction_status_and_missing_reference(self):
        edge = dict(id='r', source_id='crs_2024', type='管理或使用', object_id='o', source_url='https://example.org',
                    country='USA', host='ZZZ', historical=True, date='2024-07-10')
        index = dict(relations=[edge], relation_sources={'crs_2024': dict(license='facts_only', sha256='0'*64)},
                     relation_coverage=dict(count=1, by_type={'管理或使用': 1}, by_source={'crs_2024': 1}))
        entities = {'USA', 'ZZZ'}
        targets = {'o': ('crs_2024', 'ZZZ')}
        self.assertEqual(audit.audit_relations(index, entities, targets)['populated']['crs_2024']['operator'], 0)
        with self.assertRaises(ValueError):
            audit.audit_relations(index, entities, {})
        edge['historical'] = False
        with self.assertRaises(ValueError):
            audit.audit_relations(index, entities, targets)
        edge.update(historical=True, country='ZZZ', host='USA')
        with self.assertRaises(ValueError):
            audit.audit_relations(index, entities, targets)

