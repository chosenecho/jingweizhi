"""Exercise real raster and historical capacity in the assembled homepage."""
import argparse
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright


def run(root, executable=None):
    root = Path(root).resolve()
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    report = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**({'executable_path': executable} if executable else {}))
            for offline, base in [(False, f'http://127.0.0.1:{server.server_port}/'),
                                  (True, root.as_uri() + '/')]:
                context = browser.new_context(offline=offline)
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                query = urlencode({'layers': '能源设施', 'q': 'GEODB0040538', 'bbox': '[139,35,140,36]'})
                page.goto(base + 'index.html?' + query, wait_until='load')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                select = page.get_by_label('离线栅格')
                for dataset, value, valid, missing in [('elevation', 187.71654776811283, 47, 17),
                                                        ('population-jpn', 30805778.88015227, 9692, 4708)]:
                    select.select_option(dataset)
                    page.wait_for_function("document.querySelector('#mapRasterPanel [role=status]')?.textContent.includes('有效像元')")
                    result = page.evaluate('''id=>{const d=MAP_RASTER_INDEX.datasets.find(x=>x.id===id),q=MapRaster.queryState(location.search);return MapRaster.summarize(d.chunks.filter(c=>MapRaster.intersects(c.bounds,MapRaster.queryBounds(q))).map(c=>MAP_RASTER_TILES[c.key]),q,d.quantity,MapSpatial)}''', dataset)
                    assert abs(result['value'] - value) < .01, result
                    assert (result['valid'], result['missing']) == (valid, missing), result
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                page.wait_for_function("document.querySelector('#facilityResults li button')")
                page.locator('#facilityResults li button').first.click()
                text = page.locator('#facilityDetails').inner_text()
                assert '33' in text and 'MW' in text and '观测日期 未知' in text, text
                page.get_by_role('button', name='保存当前结果为 A', exact=True).click()
                page.get_by_role('button', name='保存当前结果为 B', exact=True).click()
                assert '容量比较不可比' in page.locator('#facilityComparison').inner_text()
                assert not errors, errors
                report.append({'offline': offline, 'raster': 'passed', 'observation': 'passed'})
                context.close()
            browser.close()
    finally:
        server.shutdown()
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--executable', default=os.environ.get('MAP_BROWSER_EXECUTABLE'))
    args = parser.parse_args()
    run(args.root, args.executable)
