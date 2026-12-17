"""Small offline smoke checks for the frozen backend data set.

These checks intentionally exercise the generated data builders directly. They do
not fetch network data and do not require a browser.
"""
import json
import unittest
from pathlib import Path

from src.jingweizhi.common.paths import ROOT
from src.jingweizhi.indicators.build import build_in_memory, parse


class BackendSmokeTests(unittest.TestCase):
    def setUp(self):
        self.site = ROOT / "atlas"
        if not (self.site / "nations.js").is_file():
            self.skipTest("frozen site snapshot is unavailable")

    def test_indicator_catalog_builds_without_network(self):
        result = build_in_memory(self.site)
        self.assertEqual(set(range(8)), {m["domain"] for m in result["metrics"].values()})
        self.assertGreater(len(result["metrics"]), 0)
        self.assertIn("countries", result)

    def test_snapshot_contains_machine_readable_entities(self):
        world = parse(self.site / "nations.js")
        self.assertIsInstance(world.get("ent"), dict)
        self.assertGreater(len(world["ent"]), 0)
        self.assertTrue(all(isinstance(code, str) and code for code in world["ent"]))


if __name__ == "__main__":
    unittest.main()
