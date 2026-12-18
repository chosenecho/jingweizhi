"""Offline release acceptance against one published static site."""
from __future__ import annotations
import argparse, hashlib, http.server, json, math, os, threading
from pathlib import Path
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

def js_json(path):
    text = path.read_text(encoding="utf-8-sig")
    return json.loads(text.split("=", 1)[1].strip().rstrip(";"))

def js_map_chunk(path, key):
    text = path.read_text(encoding="utf-8-sig")
    marker = json.dumps(key, ensure_ascii=False)
    start = text.find(marker)
    if start < 0:
        fail(f"map chunk key missing in {path.name}")
    start = text.find("=", start) + 1
    return json.loads(text[start:].strip().rstrip(";"))

def fail(message):
    raise AssertionError(message)

def finite(value):
    return type(value) in (int, float) and math.isfinite(value)

def check_geometry(value):
    if value is None:
        return
    kinds = {"Point": 0, "LineString": 1, "MultiLineString": 2, "Polygon": 2, "MultiPolygon": 3}
    if not isinstance(value, dict) or value.get("type") not in kinds:
        fail(f"invalid geometry {value!r}")
    kind, coords = value["type"], value.get("coordinates")
    if coords is None:
        fail("geometry has no coordinates")
    def point(item):
        if not isinstance(item, list) or len(item) != 2 or not all(finite(x) for x in item):
            fail(f"invalid coordinate {item!r}")
        if not (-180 <= item[0] <= 180 and -90 <= item[1] <= 90):
            fail(f"coordinate outside WGS84 {item!r}")
    def walk(item, depth):
        if depth == 0:
            point(item)
            return
        if not isinstance(item, list) or not item:
            fail(f"empty {kind} coordinates")
        for child in item:
            walk(child, depth - 1)
    walk(coords, kinds[kind])

def expected_cells(world, catalog, metric_id):
    omitted = {"CHN", "HKG", "MAC", "TWN"}
    cells = {(str(entity), str(year)): value for entity, series in world.get("obs", {}).items() if entity not in omitted for year, value in series.get(metric_id, {}).items()}
    notes = {(str(entity), str(year)): value for entity, series in world.get("flags", {}).items() if entity not in omitted for year, value in series.get(metric_id, {}).items()}
    for metric in catalog.get("extra", []):
        if metric.get("id") != metric_id:
            continue
        for row in metric.get("values", []):
            if len(row) >= 3 and row[0] not in {"CHN", "HKG", "MAC", "TWN"}:
                key = (str(row[0]), str(row[1]))
                cells[key] = row[2]
                if len(row) > 3 and row[3]:
                    notes[key] = row[3]
    return cells, notes

def normalize_cells(value):
    result = {}
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, dict):
                for year, cell in item.items():
                    result[(str(key), str(year))] = cell.get("value") if isinstance(cell, dict) and "value" in cell else cell
            elif str(key).isdigit():
                result[("*", str(key))] = item
    elif isinstance(value, list):
        for row in value:
            if isinstance(row, dict):
                entity = row.get("entity", row.get("country", row.get("id")))
                year = row.get("year")
                if entity is not None and year is not None:
                    result[(str(entity), str(year))] = row.get("value", row.get("val"))
    return result

def browser_smoke(site, country_id, report):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        fail(f"Playwright is required: {exc}")
    class Handler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_args):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), lambda *a, **kw: Handler(*a, directory=str(site), **kw))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            executable = os.getenv("MAP_BROWSER_EXECUTABLE")
            browser = p.chromium.launch(executable_path=executable) if executable else p.chromium.launch()
            for mode, base, offline in (("file", site.as_uri() + "/", True), ("http", f"http://127.0.0.1:{server.server_port}/", False)):
                context = browser.new_context(viewport={"width": 1280, "height": 900})
                page, errors = context.new_page(), []
                page.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base) else route.abort())
                page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
                page.on("requestfailed", lambda r: errors.append(f"requestfailed: {r.url} {r.failure}") if r.url.startswith(base) else None)
                page.on("response", lambda r: errors.append(f"HTTP {r.status}: {r.url}") if r.status >= 400 else None)
                page.goto(base + "index.html", wait_until="load")
                if page.locator("#main").count() != 1:
                    fail(f"{mode} homepage has no #main")
                links = page.locator("a[href]").evaluate_all("els => els.map(e => e.getAttribute('href'))")
                for target in ("rankings.html", "guide.html"):
                    if not any(str(link).split("#", 1)[0] == target for link in links):
                        fail(f"{mode} missing link to {target}")
                pages = ["rankings.html", f"profile.html?id={country_id}"]
                if (site / "globe.html").exists():
                    pages.append("globe.html")
                for target in pages:
                    page.goto(base + target, wait_until="load")
                    if page.locator("#main").count() != 1:
                        fail(f"{mode} {target} has no #main")
                    if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
                        fail(f"{mode} {target} overflows")
                if errors:
                    fail(f"{mode} browser errors: {errors[:8]}")
                context.close()
                report.setdefault("browser", []).append({"mode": mode, "pages": pages})
            browser.close()
    finally:
        server.shutdown()
        thread.join()

def run(site, report_path):
    from src.jingweizhi.backend_api import open_backend
    site = Path(site).resolve()
    if not site.is_dir():
        fail(f"site does not exist: {site}")
    required = ("nations.js", "strength-data.js", "directory-data.js", "map-platform-index.js")
    for name in required:
        if not (site / name).is_file():
            fail(f"missing published artifact {name}")
    world, catalog, map_index = (js_json(site / name) for name in ("nations.js", "strength-data.js", "map-platform-index.js"))
    backend = open_backend(site)
    countries, entities = backend.countries(), world.get("ent", {})
    excluded_countries = {"CHN", "HKG", "MAC", "TWN"}
    observed = {code for code, metrics in world.get("obs", {}).items()
                if any(isinstance(years, dict) and years for years in metrics.values())}
    for metric in catalog.get("extra", []):
        observed.update(cell[0] for cell in metric.get("values", [])
                        if len(cell) >= 3 and cell[2] is not None and cell[0] not in excluded_countries)
    expected_country_ids = observed & set(entities) - excluded_countries
    if len(countries) != len(expected_country_ids) or {r.get("id") for r in countries} != expected_country_ids:
        fail("countries coverage mismatch")
    if len({r.get("id") for r in countries}) != len(countries):
        fail("duplicate country IDs")
    if backend.countries(limit=3, offset=2) != countries[2:5]:
        fail("country pagination mismatch")
    first_country = countries[0]["id"]
    if backend.country("__missing__") is not None:
        fail("unknown country should return None")
    if not backend.countries(name=countries[0]["name"]):
        fail("country name filter mismatch")

    metrics = catalog.get("metrics", {})
    indicators = backend.indicators()
    if {r.get("id") for r in indicators} != set(metrics):
        fail("indicator coverage mismatch")
    if backend.indicators(limit=2, offset=1) != indicators[1:3]:
        fail("indicator pagination mismatch")
    if backend.indicator("__missing__") is not None:
        fail("unknown indicator should return None")
    flag_data = world.get("flags", {})
    zero_cells = missing_2025 = exclusion_entities = 0
    for metric_id, expected in metrics.items():
        item = backend.indicator(metric_id)
        if item is None:
            fail(f"missing indicator {metric_id}")
        for field in ("domain", "label", "unit"):
            if field in expected and item.get(field) != expected[field]:
                fail(f"{metric_id} metadata mismatch {field}")
        canonical_metadata = world.get("metrics", {}).get(metric_id)
        if canonical_metadata is not None and item.get("metadata") != canonical_metadata:
            fail(f"{metric_id} canonical metadata mismatch")
        cells, expected_flags = expected_cells(world, catalog, metric_id)
        api = normalize_cells(item.get("values", item.get("obs")))
        keyed = {(e, y): v for (e, y), v in api.items() if e != "*"}
        if cells and not keyed:
            fail(f"{metric_id} canonical values omitted")
        if keyed and set(keyed) != set(cells):
            fail(f"{metric_id} observation keys mismatch")
        for key, value in cells.items():
            if keyed.get(key, object()) != value:
                fail(f"{metric_id} value mismatch at {key}")
            zero_cells += value == 0
        api_flags = normalize_cells(item.get("flags"))
        if expected_flags and api_flags != expected_flags:
            fail(f"{metric_id} flags mismatch")
        nation_metadata = world.get("metrics", {}).get(metric_id, {})
        source_metadata = nation_metadata or next((row for row in catalog.get("extra", []) if row.get("id") == metric_id), {})
        if source_metadata.get("source") is not None and item.get("source") != source_metadata["source"]:
            fail(f"{metric_id} source mismatch")
        if source_metadata.get("url") is not None and item.get("source_url") != source_metadata["url"]:
            fail(f"{metric_id} source URL mismatch")
        if item.get("years") != expected.get("years"):
            fail(f"{metric_id} year coverage mismatch")
        if item.get("latest") != expected.get("latest"):
            fail(f"{metric_id} latest value mismatch")
        if item.get("rankings") != expected.get("rankings"):
            fail(f"{metric_id} rankings mismatch")
        expected_excluded = {entity: years for entity, years in expected.get("excluded", {}).items() if entity not in excluded_countries}
        if item.get("excluded") != expected_excluded:
            fail(f"{metric_id} exclusions mismatch")
        for entity, years in expected_excluded.items():
            exclusion_entities += bool(years)
        missing_2025 += sum((entity, "2025") not in cells for entity in entities)

    for row in countries:
        code = row["id"]
        country = backend.country(code)
        geo = world.get("geo", {}).get(code, [])
        for actual in (row, country):
            if geo and actual.get("mapped") != bool(geo[0]):
                fail(f"country map coverage mismatch for {code}")
            if len(geo) > 1 and actual.get("region") != geo[1]:
                fail(f"country region mismatch for {code}")
            if len(geo) > 2 and actual.get("income_group") != geo[2]:
                fail(f"country income group mismatch for {code}")
        expected_observations = {key: dict(value) for key, value in world.get("obs", {}).get(code, {}).items()}
        expected_country_flags = {key: dict(value) for key, value in flag_data.get(code, {}).items()}
        for metric in catalog.get("extra", []):
            for cell in metric.get("values", []):
                if len(cell) >= 3 and cell[0] == code:
                    expected_observations.setdefault(metric["id"], {})[str(cell[1])] = cell[2]
                    if len(cell) > 3 and cell[3]:
                        expected_country_flags.setdefault(metric["id"], {})[str(cell[1])] = cell[3]
        if country is None or country.get("observations") != expected_observations:
            fail(f"country observations mismatch for {code}")
        if country.get("flags") != expected_country_flags:
            fail(f"country flags mismatch for {code}")

    chunks, rows, ids = map_index.get("chunks", []), [], set()
    for chunk in chunks:
        path = site / chunk["file"]
        if not path.is_file():
            fail(f"missing map chunk {chunk['file']}")
        if hashlib.sha256(path.read_bytes()).hexdigest() != chunk.get("sha256"):
            fail(f"map chunk hash mismatch {chunk['file']}")
        payload = js_map_chunk(path, chunk["key"])
        if not isinstance(payload, list) or len(payload) != chunk.get("count"):
            fail(f"map chunk count mismatch {chunk['file']}")
        for row in payload:
            if row.get("country") in excluded_countries or row.get("properties", {}).get("host") in excluded_countries:
                continue
            object_id = row.get("id")
            if not object_id or object_id in ids:
                fail(f"missing or duplicate map ID {object_id!r}")
            ids.add(object_id)
            if row.get("coordinates") is not None:
                check_geometry({"type": "Point", "coordinates": row["coordinates"]})
            check_geometry(row.get("geometry"))
            rows.append(row)
    api_rows = backend.map_objects()
    if {row.get("id") for row in api_rows} != ids:
        fail("map_objects IDs differ from indexed map chunks")
    by_id = {row["id"]: row for row in api_rows}
    for row in rows:
        if by_id[row["id"]] != row:
            fail(f"map object mismatch {row['id']}")
    if rows and backend.map_object(rows[0]["id"]) != rows[0]:
        fail("map object detail lookup mismatch")
    if backend.map_object("__missing__") is not None:
        fail("unknown map object should return None")
    if rows and backend.map_objects(limit=1)[0] != api_rows[0]:
        fail("map pagination mismatch")

    report = {"site": str(site), "countries": len(countries), "indicators": len(indicators),
              "observations": sum(len(expected_cells(world, catalog, key)[0]) for key in metrics),
              "zero_observations": zero_cells, "missing_2025_cells": missing_2025,
              "exclusion_entities": exclusion_entities, "map_objects": len(rows),
              "map_chunks": len(chunks), "status": "passed"}
    browser_smoke(site, first_country, report)
    report_path = Path(report_path)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf8")
    print(json.dumps(report, ensure_ascii=False))

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    parser.add_argument("--report", type=Path, default=Path("reports/release-acceptance.json"))
    args = parser.parse_args()
    run(args.site, args.report)
