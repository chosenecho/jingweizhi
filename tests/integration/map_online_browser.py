"""Browser regressions for opt-in tiles. Only the local site can reach the network."""
import argparse
import json
import os
import re
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


TILES = 'https://tile.openstreetmap.org/'
TILE = '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256"><rect width="256" height="256" fill="magenta"/></svg>'


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def frame(page):
    return page.evaluate('''async () => {
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        return document.querySelector('#mapCanvas').toDataURL();
    }''')


def check_case(browser, base, case):
    print('Running online case', case, flush=True)
    offline = case == 'file'
    context = browser.new_context(offline=offline, service_workers='block',
                                  viewport={'width': 1440, 'height': 1000})
    errors, requests, pending = [], [], []

    def intercept(route):
        url = route.request.url
        if url.startswith(base) or (offline and url.startswith('file:')):
            return route.continue_()
        if not url.startswith(TILES):
            errors.append('unexpected external request: ' + url.split('?')[0])
            return route.abort()
        requests.append(route.request)
        if case in ('timeout', 'cancel'):
            pending.append(route)
        elif case == 'disconnect':
            route.abort('internetdisconnected')
        else:
            headers = {'Access-Control-Allow-Origin': 'https://denied.invalid'} if case == 'cors' else {'Access-Control-Allow-Origin': '*'}
            status = case if isinstance(case, int) else 200
            route.fulfill(status=status, headers=headers, content_type='image/svg+xml',
                          body=TILE if status == 200 else '')

    context.route('**/*', intercept)
    page = context.new_page()
    page.on('pageerror', lambda error: errors.append(str(error)))
    try:
        page.goto(base + 'index.html?country=JPN')
        expect(page.locator('#facilityStatus')).to_contain_text('个筛选结果', timeout=30000)
        controls = page.locator('.map-online-controls')
        select = controls.locator('select')
        expect(select).to_have_value('')
        baseline = frame(page)
        assert not requests and not errors, (case, errors)
        select.select_option('osm')
        if offline:
            expect(select).to_have_value('')
            expect(controls).to_contain_text('本地文件使用离线底图')
        elif case == 'cancel':
            frame(page)
            assert pending
            select.select_option('')
            for route in pending:
                route.fulfill(content_type='image/svg+xml', body=TILE,
                              headers={'Access-Control-Allow-Origin': '*'})
            expect(controls).to_contain_text('在线底图已关闭')
        elif case == 'success':
            expect(controls).to_contain_text('在线底图已加载')
            expect(controls).to_contain_text('© OpenStreetMap contributors')
            assert frame(page) != baseline
            select.select_option('')
        else:
            # Failed responses and timeout requests must leave the offline canvas usable.
            expect(controls.locator('p').nth(1)).to_contain_text(re.compile('失败|部分在线瓦片不可用'), timeout=20000)
        assert frame(page) == baseline, case
        count = len(requests)
        assert bool(count) == (not offline), case
        assert all(req.headers.get('referer') == base for req in requests)
        page.locator('#facilitySearch').fill('Haneda')
        rows = page.locator('#facilityResults li button')
        expect(rows.first).to_contain_text('Haneda', ignore_case=True)
        rows.first.click()
        expect(page.locator('#facilityDetails')).to_contain_text('位置精度')
        frame(page)
        if case in ('cancel', 'success', 'file'):
            assert len(requests) == count
            expect(select).to_have_value('')
        assert not errors, errors
        return {'case': case, 'intercepted_tiles': len(requests)}
    finally:
        context.close()


def run(root, executable=None):
    root = Path(root).resolve()
    handler = partial(Handler, directory=str(root))
    with ThreadingHTTPServer(('127.0.0.1', 0), handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}/'
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(executable_path=executable,
                    args=['--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
                report = [check_case(browser, root.as_uri() + '/', 'file')]
                for case in ('success', 403, 429, 'cors', 'disconnect', 'cancel', 'timeout'):
                    report.append(check_case(browser, base, case))
                browser.close()
        finally:
            server.shutdown()
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--executable', default=os.environ.get('MAP_BROWSER_EXECUTABLE'))
    args = parser.parse_args()
    run(args.root, args.executable)




