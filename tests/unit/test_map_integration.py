"""Spatial products participate in the published file inventory."""
import json
import tempfile
import unittest
from pathlib import Path
from src.jingweizhi.pipeline.library import data_files


class MapIntegrationTests(unittest.TestCase):
    def test_spatial_files_are_selected_from_index(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            index = {'chunks': [{'file': 'map-platform-country-JPN.js'}]}
            (root/'map-platform-index.js').write_text(
                'globalThis.MAP_PLATFORM_INDEX='+json.dumps(index)+';', 'utf8')
            raster = {'datasets': [{'chunks': [{'file': 'map-raster-elevation-0-0.js'}]}]}
            (root/'map-raster-index.js').write_text(
                'globalThis.MAP_RASTER_INDEX='+json.dumps(raster)+';', 'utf8')
            selected = data_files([], root)
            self.assertIn('map-platform-index.js', selected)
            self.assertIn('map-platform-country-JPN.js', selected)
            self.assertIn('map-raster-index.js', selected)
            self.assertIn('map-raster-elevation-0-0.js', selected)
            self.assertNotIn('map-platform-country-STALE.js', selected)

    def test_old_snapshot_inventory_still_supported(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertNotIn('map-platform-index.js', data_files([], Path(td)))
