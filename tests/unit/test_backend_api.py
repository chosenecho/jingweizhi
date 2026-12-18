import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.jingweizhi.backend_api import Backend


def write_js(path: Path, variable: str, value):
    path.write_text(f"const {variable}=" + json.dumps(value, ensure_ascii=False) + ";", encoding="utf-8")


class BackendApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.site = Path(self.temp.name) / "site"
        self.site.mkdir()
        write_js(self.site / "nations.js", "N", {
            "ent": {"AAA": ["阿国", "Aland", "Aland", "Aland"], "BBB": ["乙国"],
                    "CHN": ["中国"], "HKG": ["香港"]},
            "geo": {"AAA": [1, "区域", "高收入"], "BBB": [0, "其他", "低收入"]},
            "metrics": {"M1": {"id": "M1", "label": "示例", "source": "原始来源", "url": "https://example.test"}},
            "obs": {"AAA": {"M1": {"2020": 0, "2021": 2}}, "BBB": {"M1": {"2020": 0}}},
            "flags": {"AAA": {"M1": {"2021": "注释"}}}})
        write_js(self.site / "strength-data.js", "STRENGTH", {
            "domains": ["人口", "经济"], "metrics": {"M1": {"domain": 0, "label": "示例", "unit": "人",
                    "years": [2020, 2021], "latest": {"AAA": {"year": 2021, "value": 2, "flag": ""}},
                    "rankings": {"latest": [{"id": "AAA", "rank": 1, "year": 2021, "value": 2}]},
                    "excluded": {"BBB": {"2021": "缺失"}}, "missingNotes": {"BBB": {"2021": {"note": "未公布"}}}}},
            "extra": [{"id": "M2", "domain": 11, "label": "扩展", "source": "扩展源", "url": "https://example.test/m2",
                       "values": [["AAA", 2020, 5, "扩展标记"]]}]})
        write_js(self.site / "map-platform-index.js", "INDEX", {"chunks": [{"file": "chunk.js"}]})
        (self.site / "chunk.js").write_text(
            'globalThis.MAP_PLATFORM_CHUNKS=globalThis.MAP_PLATFORM_CHUNKS||{};'
            'globalThis.MAP_PLATFORM_CHUNKS["x"]=[{"id":"O1","name":"设施","category":"港口",'
            '"country":"AAA","coordinates":[1,2],"source":"Map source","source_url":"https://map.test",'
            '"properties":{"geometry":{"type":"Point","coordinates":[1,2]}}}];', encoding="utf-8")
        self.api = Backend(self.site)

    def tearDown(self):
        self.temp.cleanup()

    def test_countries_filter_pagination_scope_and_independent_cwd(self):
        self.assertEqual(["AAA", "BBB"], [c["id"] for c in self.api.countries()])
        self.assertTrue(self.api.countries(name="aland")[0]["mapped"])
        self.assertFalse(self.api.countries(name="乙国")[0]["mapped"])
        self.assertNotIn("iso2", self.api.countries(name="aland")[0])
        self.assertTrue(self.api.country("AAA")["mapped"])
        self.assertFalse(self.api.country("BBB")["mapped"])
        self.assertNotIn("iso2", self.api.country("AAA"))
        self.assertEqual(["BBB"], [c["id"] for c in self.api.countries(offset=1, limit=1)])
        self.assertIsNone(self.api.country("HKG"))
        old = Path.cwd()
        try:
            os.chdir(Path(self.temp.name))
            self.assertEqual("阿国", Backend("site").country("AAA")["name"])
        finally:
            os.chdir(old)

    def test_full_indicator_values_metadata_ranks_flags_zero_missing_and_filters(self):
        item = self.api.indicator("M1")
        self.assertEqual(0, item["values"]["AAA"]["2020"])
        self.assertEqual("注释", item["flags"]["AAA"]["2021"])
        self.assertEqual("原始来源", item["metadata"]["source"])
        self.assertEqual(1, item["rankings"]["latest"][0]["rank"])
        self.assertEqual("未公布", item["missingNotes"]["BBB"]["2021"]["note"])
        self.assertNotIn("CHN", item["values"])
        self.assertEqual("人口", self.api.indicators(domain="人口")[0]["domain_label"])
        self.assertEqual("扩展源", self.api.indicator("M2")["source"])

    def test_map_rows_are_loaded_from_indexed_chunks_with_detail(self):
        rows = self.api.map_objects(category="港口", name="设施")
        self.assertEqual("O1", rows[0]["id"])
        self.assertEqual("Map source", self.api.map_object("O1")["source"])
        self.assertEqual({"type": "Point", "coordinates": [1, 2]},
                         self.api.map_object("O1")["properties"]["geometry"])

    def test_missing_artifact_is_distinct_from_empty_result_and_cli_runs(self):
        self.assertEqual([], Backend(self.site).countries(name="absent"))
        missing = Backend(Path(self.temp.name) / "absent")
        with self.assertRaisesRegex(FileNotFoundError, "nations.js"):
            missing.countries()
        environment = dict(os.environ, PYTHONUTF8="1")
        proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "src.jingweizhi.backend_api", "--site", str(self.site), "countries", "--limit", "1"],
                              text=True, capture_output=True, encoding="utf-8", env=environment)
        self.assertEqual(0, proc.returncode, proc.stderr)
        self.assertEqual("AAA", json.loads(proc.stdout)[0]["id"])


if __name__ == "__main__":
    unittest.main()
