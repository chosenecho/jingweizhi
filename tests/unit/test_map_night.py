"""Round-trip every cell of the visual night layer without the source GeoTIFF."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
from src.jingweizhi.geography import map_night as night
from src.jingweizhi.geography.map_raster_tiles import _night_tiles


class NightTests(unittest.TestCase):
    def test_grid(self):
        grid = night.read_grid()
        self.assertEqual(np.count_nonzero(grid >= 0), 2046424)
        self.assertEqual(np.count_nonzero(grid == 0), 1807457)
        for x, y, expected in [(126.98, 37.56, 255), (139.75, 35.68, 255),
                               (116.45, 39.95, -1), (-150.55, .55, -1), (11.35, 24.35, 0)]:
            self.assertEqual(grid[int((90-y)*10), int((x+180)*10)], expected)

    def test_tiles(self):
        grid = night.read_grid()
        seen = np.zeros(grid.shape, dtype=np.int8)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "world.geojson").write_bytes(b"wrong")
            with self.assertRaisesRegex(ValueError, "mask"):
                _night_tiles(root, 128)
            with patch.object(night, "MASK_SHA", night.sha(root / "world.geojson")):
                layer = _night_tiles(root, 128)
            self.assertTrue(layer["visualOnly"])
            self.assertEqual(len(layer["chunks"]), 435)
            for chunk in layer["chunks"]:
                text = (root / chunk["file"]).read_text(encoding="utf8")
                tile = json.loads(text.split("]=", 1)[1][:-1])
                row, col = round((90-tile["north"])*10), round((tile["west"]+180)*10)
                sl = np.s_[row:row+tile["height"], col:col+tile["width"]]
                a = grid[sl].astype(object)
                a[a < 0] = None
                self.assertEqual(tile["values"], a.ravel().tolist())
                seen[sl] += 1
        self.assertTrue((seen == 1).all())
