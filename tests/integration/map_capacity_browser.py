"""Full production homepage capacity acceptance, without synthetic objects."""
import os
import argparse
import json
import platform
import sys
import time
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from src.jingweizhi.common.preview import PreviewHandler


BUDGETS = {'firstContentfulPaintMs': 5000, 'allLoadedMs': 15000,
           'updateMs': 2000, 'usedJSHeapSize': 768 * 1024 * 1024,
           'facilityPackageBytes': 256 * 1024 * 1024,
           'totalPackageBytes': 1536 * 1024 * 1024}


def ready(page):
    page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')", timeout=120000)
    page.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
    text = page.locator('#facilityStatus').inner_text()
    assert '加载失败' not in text, text
    return text


def run(root):
    root = Path(root).resolve()
    index = json.loads((root/'map-platform-index.js').read_text('utf8').split('=', 1)[1].rstrip(';\n'))
    layers = ','.join(c['id'] for c in index['categories'])
    files = list(root.rglob('*'))
    package = sum(p.stat().st_size for p in files if p.is_file())
    facility = sum((root/c['file']).stat().st_size for c in index['chunks']) + (root/'map-platform-index.js').stat().st_size

    class Handler(PreviewHandler):
        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    report = {'site': str(root), 'httpProtocol': Handler.protocol_version,
              'machine': platform.platform(), 'budgets': BUDGETS,
              'packageBytes': package, 'facilityPackageBytes': facility, 'categories': index['categories'], 'runs': []}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None, args=['--enable-precise-memory-info'])
            report['browser'] = browser.version
            for offline in (False, True):
                base = root.as_uri()+'/' if offline else f'http://127.0.0.1:{server.server_port}/'
                for mobile in (False, True):
                    context = browser.new_context(offline=offline, viewport={'width': 390 if mobile else 1440, 'height': 844 if mobile else 900},
                                                  is_mobile=mobile, has_touch=mobile, device_scale_factor=1)
                    page = context.new_page()
                    errors = []
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    started = time.perf_counter()
                    page.goto(base+'index.html?'+urlencode({'layers': layers}), wait_until='domcontentloaded', timeout=120000)
                    initial = ready(page)
                    loaded_ms = (time.perf_counter()-started)*1000
                    snapshot = page.evaluate('''() => {
                      const all=Object.values(MAP_PLATFORM_CHUNKS).flat(),unique=[...new Map(all.map(o=>[o.id,o])).values()];
                      const memory=performance.memory;return {loadedChunks:Object.keys(MAP_PLATFORM_CHUNKS).length,
                      objects:unique.length,located:unique.filter(o=>o.coordinates).length,
                      firstContentfulPaintMs:performance.getEntriesByName('first-contentful-paint')[0]?.startTime??null,
                      memory:memory?{usedJSHeapSize:memory.usedJSHeapSize,totalJSHeapSize:memory.totalJSHeapSize,jsHeapSizeLimit:memory.jsHeapSizeLimit}:null,
                      resourceBytes:performance.getEntriesByType('resource').reduce((n,r)=>n+r.encodedBodySize,0),
                      hardwareConcurrency:navigator.hardwareConcurrency,deviceMemory:navigator.deviceMemory??null};}''')
                    assert snapshot['loadedChunks'] == len(index['chunks']), snapshot
                    assert int(initial.split(' ')[0]) == snapshot['objects'], initial
                    updates = []

                    def operation(name, action, expected):
                        start = time.perf_counter()
                        action()
                        status = ready(page)
                        duration = (time.perf_counter()-start)*1000
                        count = int(status.split(' ')[0])
                        assert count == expected, (name, count, expected)
                        updates.append({'operation': name, 'ms': duration, 'count': count, 'pass': duration <= BUDGETS['updateMs']})

                    expected = page.evaluate("() => Object.values(MAP_PLATFORM_CHUNKS).flat().filter(o=>JSON.stringify(o).toLocaleLowerCase().includes('tokyo')).length")
                    operation('keyword tokyo', lambda: page.locator('#facilitySearch').fill('tokyo'), expected)
                    operation('clear keyword', lambda: page.locator('#facilitySearch').fill(''), snapshot['objects'])
                    japan = page.evaluate("() => Object.values(MAP_PLATFORM_CHUNKS).flat().filter(o=>o.country==='JPN').length")
                    operation('country JPN', lambda: page.locator('#facilityCountry').select_option('JPN'), japan)
                    operation('clear country', lambda: page.locator('#facilityCountry').select_option(''), snapshot['objects'])
                    for field, value in [('West', '138'), ('South', '34'), ('East', '142'), ('North', '37')]:
                        page.locator('#facility'+field).fill(value)
                    rectangle = page.evaluate("() => MapSpatial.queryBounds(Object.values(MAP_PLATFORM_CHUNKS).flat(),[138,34,142,37]).length")
                    operation('Tokyo rectangle [138,34,142,37]', lambda: page.get_by_role('button', name='应用经纬度矩形', exact=True).click(), rectangle)
                    checks = {'firstContentfulPaint': snapshot['firstContentfulPaintMs'] is not None and snapshot['firstContentfulPaintMs'] <= BUDGETS['firstContentfulPaintMs'],
                              'allLoaded': loaded_ms <= BUDGETS['allLoadedMs'],
                              'heap': snapshot['memory'] is not None and snapshot['memory']['usedJSHeapSize'] <= BUDGETS['usedJSHeapSize'],
                              'facilityPackage': facility <= BUDGETS['facilityPackageBytes'],
                              'totalPackage': package <= BUDGETS['totalPackageBytes'],
                              'updates': all(u['pass'] for u in updates), 'pageErrors': not errors}
                    report['runs'].append({'offlineFile': offline, 'mobileSimulation': mobile, 'allLoadedMs': loaded_ms,
                                           'initialStatus': initial, **snapshot, 'updates': updates, 'errors': errors, 'checks': checks})
                    context.close()
            browser.close()
    finally:
        server.shutdown()
    report['pass'] = all(all(r['checks'].values()) for r in report['runs'])
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('site')
    parser.add_argument('--output', required=True)
    options = parser.parse_args()
    result = run(options.site)
    Path(options.output).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')
    print(json.dumps({'pass': result['pass'], 'runs': len(result['runs']), 'output': options.output}))
    raise SystemExit(0 if result['pass'] else 1)
