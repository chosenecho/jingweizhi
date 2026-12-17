"""Read-only facade over the frozen generated site data."""
import json
from pathlib import Path

def _load_js(path):
    text = Path(path).read_text(encoding="utf-8-sig")
    return json.loads(text.split("=", 1)[1].strip().rstrip(";"))

class Backend:
    def __init__(self, site):
        self.site = Path(site)
        self._nations = None
    def _nation_data(self):
        if self._nations is None:
            self._nations = _load_js(self.site / "nations.js")
        return self._nations
    def countries(self):
        entities = self._nation_data().get("ent", {})
        return [{"id": key, "name": value[0] if isinstance(value, list) else value} for key, value in sorted(entities.items())]
    def country(self, country_id):
        data = self._nation_data(); entity = data.get("ent", {}).get(country_id)
        if entity is None: return None
        return {"id": country_id, "name": entity[0] if isinstance(entity, list) else entity, "observations": data.get("obs", {}).get(country_id, {})}
    def indicators(self):
        path = self.site / "strength-index.js"
        if not path.exists():
            path = self.site / "strength-data.js"
        if not path.exists(): return []
        data = _load_js(path); data = data.get("data", data); metrics = data.get("metrics", {}) if isinstance(data, dict) else {}
        return [{"id": key, **{field: metric[field] for field in ("name", "label", "domain", "unit") if field in metric}} for key, metric in sorted(metrics.items())]
    def indicator(self, indicator_id):
        return next((item for item in self.indicators() if item["id"] == indicator_id), None)
    def map_objects(self, limit=None):
        path = self.site / "directory-data.js"
        if not path.exists(): return []
        records = _load_js(path).get("records", [])
        rows = [{"id": row.get("id"), "name": row.get("name"), "category": row.get("category"), "country": row.get("host"), "region": row.get("region"), "source": row.get("source")} for row in records]
        return rows if limit is None else rows[:limit]
    def map_object(self, object_id):
        return next((row for row in self.map_objects() if row["id"] == object_id), None)

def open_backend(site): return Backend(site)
