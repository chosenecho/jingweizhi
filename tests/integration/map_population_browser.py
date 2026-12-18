"""Exercise the production population grid over HTTP and fully offline file URLs."""
import argparse
import json
import math
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright


# Direct 30-arcsecond source-window sums. The last two regions have no coverage.
SAMPLES = [
    ([139, 35, 140, 36], 30805778.88015227, 15, 9692),
    ([-75, 40, -73, 41], 19186365.835126795, 26, 18285),
    ([85, 27, 86, 28], 5274841.032296996, 16, 12493),
    ([179, -19, -179, -16], 108407.06467908972, 48, 3469),
    ([116, 39, 117, 40], None, 0, 0),
    ([-151, 0, -150, 1], None, 0, 0),
]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def check_delayed_raster_ui(browser, base):
    """Force an actual animation frame between the index and the raster helper."""
    context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    try:
        page = context.new_page()
        errors, held = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route("**/map-raster-ui.js", lambda route: held.append(route))
        query = urlencode(dict(baseLayers="metric,population,labels", layers="", mapCenter="16.37,48.21",
                               mapZoom=310))
        page.goto(base + "index.html?" + query, wait_until="commit")
        page.wait_for_function("() => window.MAP_RASTER_INDEX && !window.MapRaster && window.MapPlatformMap")
        page.evaluate("""() => new Promise(resolve => {
          MapPlatformMap.setView({center: [16.37,48.21], zoom: 310});
          requestAnimationFrame(() => requestAnimationFrame(() => resolve(true)));
        })""")
        assert not errors, errors
        assert "正在载入人口格网模块" in page.locator("#localLayerStatus").inner_text()
        assert len(held) == 1
        held[0].continue_()
        page.wait_for_load_state("load")
        page.wait_for_function("""() => Object.keys(window.MAP_RASTER_TILES||{})
            .some(key=>key.startsWith('population-world')) &&
            document.querySelector('#localLayerStatus').textContent.includes('全球模型人口')""")
        assert not errors, errors
        print("Delayed raster helper recovered after first paint")
    finally:
        context.close()


def run(root, executable=None):
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=executable)
            check_delayed_raster_ui(browser, f"http://127.0.0.1:{server.server_port}/")
            for offline, base in [(False, f"http://127.0.0.1:{server.server_port}/"),
                                  (True, root.as_uri() + "/")]:
                context = browser.new_context(offline=offline)
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                query = urlencode(dict(preset="population", country="KOR", mapCenter="126.98,37.56",
                                       mapZoom=1810, bbox=json.dumps(SAMPLES[0][0])))
                page.goto(base+"index.html?"+query)
                page.wait_for_function("""() => Object.keys(globalThis.MAP_RASTER_TILES||{})
                    .some(k=>k.startsWith('population-world'))""")
                assert "全球模型人口" in page.locator("#localLayerStatus").inner_text()
                select = page.get_by_label("离线栅格")
                for bounds, value, valid, count in SAMPLES:
                    select.select_option("")
                    page.evaluate("""b=>{const u=new URL(location.href);u.searchParams.delete('spatial');
                      u.searchParams.set('bbox',JSON.stringify(b));history.replaceState(null,'',u)}""", bounds)
                    select.select_option("population-world")
                    page.wait_for_function("""() => document.querySelector('#mapRasterPanel [role=status]')
                        ?.textContent.includes('有效原始像元')""")
                    text = page.locator("#mapRasterPanel [role=status]").inner_text()
                    assert "ODbL" in text and "WP00840" in text and "15 × 15 角分" in text, text
                    assert ("无有效数据" in text) == (value is None), text
                    result = page.evaluate("""() => {
                      const d=MAP_RASTER_INDEX.datasets.find(x=>x.id==='population-world');
                      const q=MapRaster.queryState(location.search);
                      const tiles=d.chunks.filter(c=>MapRaster.intersects(c.bounds,q.bounds))
                        .map(c=>MAP_RASTER_TILES[c.key]);
                      return MapRaster.summarize(tiles,q,d.quantity,MapSpatial);
                    }""")
                    assert (result["valid"], result["sourceValid"]) == (valid, count), (bounds, result)
                    if value is None:
                        assert result["value"] is None
                    else:
                        assert math.isclose(result["value"], value, rel_tol=1e-12), (bounds, result)
                assert not errors, errors
                print("file" if offline else "HTTP", len(SAMPLES), "population samples passed")
                context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--executable", default=os.environ.get("MAP_BROWSER_EXECUTABLE"))
    args = parser.parse_args()
    run(args.root.resolve(), args.executable)
