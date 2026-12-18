import json
import unittest
from collections import Counter
from unittest.mock import patch

from src.jingweizhi.sources import uis


class UISReleaseTests(unittest.TestCase):
    def test_release_scope_and_notes(self):
        metric = uis.load()
        points = {(iso, year): (value, note) for iso, year, value, note in metric['values']}
        self.assertEqual(len(points), len(metric['values']))
        self.assertEqual(Counter(y for _, y in points),
                         {2021: 88, 2022: 85, 2023: 87, 2024: 70, 2025: 24})
        self.assertEqual(points['JPN', 2024][0], 3.48275)
        self.assertIn('Methodology', points['USA', 2024][1])
        self.assertIn('Provisional', points['IRL', 2024][1])
        self.assertTrue(any('NAT_EST' in note for _, note in points.values()))
        self.assertNotIn(('NZL', 2024), points)
        self.assertNotIn('GB.XPD.RSDV.GD.ZS', metric['id'])

    def test_modified_response_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'hash mismatch'):
            uis.extract(b'{}', set())

    def test_provenance_mismatch_is_rejected(self):
        for field in ('id', 'url', 'sha', 'unit', 'terms', 'provider', 'extracted'):
            metric = uis.load()
            metric[field] = 'changed'
            with self.subTest(field=field), patch.object(uis, 'CURATED') as path:
                path.read_bytes.return_value = json.dumps(metric)
                with self.assertRaises(ValueError):
                    uis.load()
