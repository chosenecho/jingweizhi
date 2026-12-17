import unittest
from pathlib import Path
from src.jingweizhi.backend_api import Backend

class BackendApiTests(unittest.TestCase):
    def setUp(self): self.api = Backend(Path("candidate-strength-v1"))
    def test_queries(self):
        countries = self.api.countries(); self.assertTrue(countries)
        self.assertIsNotNone(self.api.country(countries[0]["id"]))
        self.api = Backend(Path("candidate-strength-v1"))
        self.assertTrue(self.api.indicators())
    def test_missing_queries(self):
        self.assertIsNone(self.api.country("__missing__")); self.assertIsNone(self.api.indicator("__missing__")); self.assertIsNone(self.api.map_object("__missing__"))
