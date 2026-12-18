"""Night imagery must remain visual-only and work over HTTP and disconnected file URLs."""
import argparse
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run(root, executable=None):
    root = Path(root).resolve()
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=executable or os.getenv("MAP_BROWSER_EXECUTABLE"))
            for offline in (False, True):
                base = root.as_uri()+"/" if offline else f"http://127.0.0.1:{server.server_port}/"
                context = browser.new_context(offline=offline, viewport={"width": 390 if offline else 1366, "height": 900})
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.on("request", lambda r: errors.append(r.url) if not r.url.startswith((base, "data:", "blob:")) else None)
                query = urlencode(dict(preset="night", country="KOR", layers="", mapCenter="126.98,37.56",
                                       mapZoom=80, layerOpacity='{"night":61}'))
                page.goto(base+"index.html?"+query)
                page.wait_for_function("""() => Object.keys(globalThis.MAP_RASTER_TILES||{})
                    .some(k=>k.startsWith('night-') && MAP_RASTER_TILES[k].values.some(n=>n>0))""")
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                status = page.locator("#localLayerStatus")
                assert "NASA" in status.inner_text() and "辐亮度" in status.inner_text()
                assert not page.locator('#mapRasterPanel option[value=night]').count()
                toggle = page.locator("#base-night")
                slider = page.get_by_label("夜间灯光图层透明度", exact=True)
                assert toggle.is_checked() and slider.input_value() == "61"
                toggle.uncheck()
                page.wait_for_function("!document.querySelector('#localLayerStatus').textContent.includes('NASA')")
                toggle.check()
                slider.focus()
                slider.press("ArrowRight")
                page.wait_for_function("""() => JSON.parse(new URL(location.href).searchParams.get('layerOpacity')).night===62""")
                page.reload()
                page.wait_for_function("document.querySelector('#localLayerStatus')?.textContent.includes('NASA')")
                assert toggle.is_checked() and slider.input_value() == "62"
                assert not errors, errors
                context.close()
                print("night view passed", "file" if offline else "HTTP", flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--executable")
    args = parser.parse_args()
    run(args.root, args.executable)
