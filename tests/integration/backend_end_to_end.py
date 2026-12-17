import shutil
import tempfile
import unittest
from pathlib import Path

from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.indicators.build import build_in_memory, parse
from src.jingweizhi.directory.build import build as build_directory
from src.jingweizhi.geography.map_platform import build as build_map


class BackendEndToEndTests(unittest.TestCase):
    def setUp(self):
        self.site = ROOT / "atlas"
        if not (self.site / "nations.js").exists():
            self.skipTest("frozen atlas unavailable")

    def test_country_and_indicator_queries_from_frozen_inputs(self):
        nations = parse(self.site / "nations.js")
        self.assertTrue(nations["ent"])
        country = next(iter(nations["ent"]))
        self.assertIn(country, nations["ent"])
        catalog = build_in_memory(self.site)
        self.assertEqual(set(range(8)), {m["domain"] for m in catalog["metrics"].values()})
        self.assertTrue(catalog["metrics"])

    def test_directory_and_map_build_offline(self):
        if not (self.site / "atlas.sqlite").exists():
            self.skipTest("frozen atlas has no spatial sqlite input")
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            shutil.copy2(self.site / "nations.js", out / "nations.js")
            shutil.copy2(self.site / "atlas.sqlite", out / "atlas.sqlite")
            directory = build_directory(out)
            self.assertTrue(directory["records"])
            self.assertTrue((out / "directory-data.js").exists())
            result = build_map(out)
            self.assertTrue(result)
            self.assertTrue((out / "map-platform-index.js").exists())


if __name__ == "__main__":
    unittest.main()
