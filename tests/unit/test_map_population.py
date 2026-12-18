"""Independent checks of the locked population grid and browser scripts."""
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
import rasterio
from rasterio.transform import from_origin

from src.jingweizhi.geography import map_population as pop
from src.jingweizhi.geography.map_raster_tiles import _population_tiles


class PopulationTests(unittest.TestCase):
    def test_country_offset_nodata_zero_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.tif"
            options = dict(driver="GTiff", width=3, height=2, count=1, dtype="float32",
                           transform=from_origin(-180+29*pop.STEP, 84-29*pop.STEP,
                                                 pop.STEP, pop.STEP),
                           crs="EPSG:4326", nodata=-99999)
            sums = np.zeros(pop.SHAPE)
            counts = np.zeros(pop.SHAPE, dtype="int32")
            with rasterio.open(path, "w", **options) as ds:
                ds.write(np.array([[0, 1, 2], [-99999, .5, -99999]], dtype="float32"), 1)
            summary = pop.add_country(path, sums, counts)
            self.assertEqual((summary["valid"], summary["persons"]), (4, 3.5))
            np.testing.assert_array_equal(counts[:2,:2], [[1, 2], [0, 1]])
            np.testing.assert_array_equal(sums[:2,:2], [[0, 3], [0, .5]])
            with rasterio.open(path, "r+") as ds:
                ds.write(np.full((2, 3), -1, dtype="float32"), 1)
            with self.assertRaises(ValueError):
                pop.add_country(path, sums, counts)

    def test_full_scope_balance_and_tiles(self):
        data = json.loads(pop.CURATED.read_bytes())
        pop.validate(data)
        self.assertEqual(len(data["sources"]), 238)
        self.assertTrue(pop.EXCLUDED.isdisjoint(data["sources"]))
        self.assertEqual(len(data["cells"]), 170108)
        self.assertEqual(sum(c[2] for c in data["cells"]), 47043523)
        self.assertAlmostEqual(math.fsum(c[1] for c in data["cells"]), 6747936648.486195, places=4)
        values = np.full(pop.SHAPE, None, dtype=object)
        counts = np.zeros(pop.SHAPE, dtype="int32")
        seen = np.zeros(pop.SHAPE, dtype="int8")
        for i, value, n in data["cells"]:
            values.flat[i], counts.flat[i] = value, n
        with tempfile.TemporaryDirectory() as tmp:
            world = _population_tiles(Path(tmp), 128)
            self.assertEqual(len(world["chunks"]), 60)
            for chunk in world["chunks"]:
                text = (Path(tmp) / chunk["file"]).read_text(encoding="utf8")
                tile = json.loads(text.split("]=", 1)[1][:-1])
                row, col = int((84-tile["north"])*4), int((tile["west"]+180)*4)
                sl = np.s_[row:row+tile["height"], col:col+tile["width"]]
                self.assertEqual(tile["values"], values[sl].ravel().tolist())
                self.assertEqual(tile["contributions"], counts[sl].ravel().tolist())
                seen[sl] += 1
        self.assertTrue((seen == 1).all())
        data["cells"][0][1] += 1
        with self.assertRaisesRegex(ValueError, "balance"):
            pop.validate(data)
