"""End-to-end shared object, style and selection checks with no public network."""
import argparse
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qsl, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def params(url):
    return dict(parse_qsl(urlsplit(url).query, keep_blank_values=True))


def verify(page, base):
    def visit(view, state):
        page.goto(base + view + ".html?" + urlencode(state))

    def check_map():
        expect(page.locator("#facilityStatus")).to_contain_text("筛选结果", timeout=30000)

    original = dict(id="FRA", country="JPN", layers="机场,港口", q="Chofu", position="located",
                    m="SP.POP.TOTL", y="2024", preset="transport", mapAnchors="1",
                    baseLayers="none", layerOpacity='{"机场":0,"roads":41}', geometryRelation="within",
                    object="airports:29783", layerOrder="机场,港口", mapProjection="equirect",
                    mapCenter="139.52,35.67", mapZoom="64")
    visit("index", original)
    check_map()
    details = page.locator("#facilityDetails")
    expect(details).to_contain_text("Chofu Airport")
    expected = params(page.url)
    for key in ("id", "country", "q", "object", "baseLayers", "m", "y", "geometryRelation", "mapAnchors"):
        assert expected[key] == original[key], (key, expected)
    assert json.loads(expected["layerOpacity"])["机场"] == 0
    details.locator('[data-view="profile"]').click()
    for view, following in [("profile", "directory"), ("directory", "globe"), ("globe", None)]:
        panel = page.locator('[data-map-object="airports:29783"]')
        expect(panel).to_contain_text("Chofu Airport", timeout=30000)
        for value in ["OurAirports", "2026-12-14", "来源设施点"]:
            expect(panel).to_contain_text(value)
        assert params(page.url)["id"] == "JPN" and params(page.url)["mapId"] == "FRA"
        restore = page.get_by_role("link", name="恢复二维地图原筛选").first
        assert params(restore.get_attribute("href")) == expected
        if following:
            page.locator(f'[data-map-view="{following}"]').first.click()
    restore.click()
    check_map()
    expect(details).to_contain_text("Chofu Airport")
    actual = params(page.url)
    for key in expected.keys() - {"mapCenter", "mapZoom"}:
        assert actual.get(key) == expected[key], (key, expected, actual)
    assert abs(float(actual["mapZoom"]) - float(expected["mapZoom"])) < .01
    for n, m in zip(actual["mapCenter"].split(","), expected["mapCenter"].split(",")):
        assert abs(float(n) - float(m)) < .01

    # Verify legacy links without mapOrigin or new style parameters.
    old_id = "official-US-DOE:533f544767ad7e13bf1c"
    target = "ror:01qz5mb56"
    legacy = dict(id="USA", country="USA", object=old_id, layers="科研组织")
    for view in ("profile", "globe", "directory", "index"):
        visit(view, legacy)
        if view == "index":
            check_map()
            expect(details).to_contain_text(target)
        else:
            expect(page.locator(f'[data-map-object="{target}"]')).to_be_visible(timeout=30000)

    # Compare actual vector selection against the home map for both predicates.
    counts = []
    for relation in ("intersects", "within"):
        state = dict(country="JPN", layers="城区,铁路区段", geometryRelation=relation,
                     bbox="[139.3,35.3,140.1,36.0]")
        visit("index", state)
        check_map()
        count = int(page.locator("#facilityStatus").inner_text().split()[0])
        visit("globe", state)
        page.wait_for_selector("#globeFacilityStatus")
        assert int(page.locator("#globeFacilityStatus").inner_text().split()[0]) == count
        counts.append(count)
    assert counts[0] > counts[1], counts
    visit("globe", dict(country="JPN", preset="transport"))
    page.wait_for_selector("#globeFacilityStatus")
    assert sorted(page.evaluate("[...new Set(globeFacilities.map(o=>o.category))]")) == sorted(["机场", "港口"])
    visit("globe", dict(country="JPN", preset="transport", layers=""))
    expect(page.locator("#globeFacilityStatus")).to_contain_text("0 个筛选结果")
    return counts


def run(root, executable=None):
    root = Path(root).resolve()
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(root))) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=executable,
                    args=["--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
                for offline, base in [(False, f"http://127.0.0.1:{server.server_port}/"), (True, root.as_uri() + "/")]:
                    page = browser.new_page(offline=offline)
                    errors = []
                    page.on("pageerror", lambda error: errors.append(str(error)))
                    page.on("request", lambda r: errors.append(r.url) if urlsplit(r.url).hostname not in (None, "127.0.0.1") else None)
                    counts = verify(page, base)
                    assert not errors, errors
                    print(dict(offline=offline, intersects=counts[0], within=counts[1], legacy=True))
                    page.close()
                browser.close()
        finally:
            server.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--executable", default=os.environ.get("MAP_BROWSER_EXECUTABLE"))
    args = parser.parse_args()
    run(args.root, args.executable)
