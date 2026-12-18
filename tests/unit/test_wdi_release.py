import csv
import hashlib
import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from src.jingweizhi.sources import wdi_release as wdi


class WdiReleaseTest(unittest.TestCase):
    def test_every_value_against_original(self):
        data = json.loads(wdi.INPUT.read_text(encoding="utf8"))
        original = wdi.ROOT / data["source"]["local_file"]
        with original.open("rb") as f:
            self.assertEqual(hashlib.file_digest(f, "sha256").hexdigest(), data["source"]["source_sha256"])
        expected = {}
        entities = set(wdi.COUNTRIES)
        with zipfile.ZipFile(original) as z:
            with z.open("WDISeries.csv") as raw:
                for r in csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig")):
                    if r["Series Code"] in wdi.INDICATORS:
                        self.assertEqual(r["License Type"], "CC BY-4.0")
                        self.assertEqual(data["series"][r["Series Code"]], {k:r[k] for k in data["series"][r["Series Code"]]})
            with z.open("WDICSV.csv") as raw:
                reader = csv.reader(io.TextIOWrapper(raw, encoding="utf-8-sig"))
                header = next(reader)
                for r in reader:
                    if r[1] in entities and r[3] in wdi.INDICATORS:
                        for year, value in zip(header[4:], r[4:]):
                            expected[(r[1], r[3], year)] = (r[0], value)
        self.assertEqual(len(expected), 25476)
        self.assertEqual({(r["iso3"], r["indicator"], y):(r["country"], v) for r in data["rows"] for y,v in zip(data["years"], r["values"])}, expected)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(wdi.build(tmp), len(expected))
            with (Path(tmp)/wdi.OUTPUT).open(encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual({(r["iso3"],r["indicator"],r["year"]):(r["country"],r["value"]) for r in rows}, expected)
            self.assertEqual(sum(r["value"] != "" for r in rows), 19006)
            self.assertTrue(all(r["missing_status"] == ("source_empty" if r["value"] == "" else "source_value") for r in rows))
            self.assertTrue(all(r["iso3"] not in {"CHN","HKG","MAC","TWN","WLD"} and r["license"] == "CC BY 4.0" and r["citation"] and r["changes"] for r in rows))

    def test_reject_invalid_scope_license_duplicates_and_values(self):
        original = json.loads(wdi.INPUT.read_text(encoding="utf8"))
        mutations = [lambda d:d["entities"].append("CHN"), lambda d:d["rows"].append(d["rows"][0]), lambda d:d["rows"][0]["values"].__setitem__(0,"nan"), lambda d:d["source"].__setitem__("license", "unknown"), lambda d:d["rows"].pop(), lambda d:d["series"]["NY.GDP.MKTP.KD"].__setitem__("License Type", "SIPRI terms and conditions")]
        with tempfile.TemporaryDirectory() as tmp:
            for mutate in mutations:
                data = json.loads(json.dumps(original))
                mutate(data)
                bad = Path(tmp)/"bad.json"
                bad.write_text(json.dumps(data),encoding="utf8")
                with self.assertRaises(ValueError):
                    wdi.build(tmp,bad)


if __name__ == "__main__":
    unittest.main()
