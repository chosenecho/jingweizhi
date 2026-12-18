"""Shared map objects in the directory under HTTP and offline file URLs."""
import argparse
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
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**({'executable_path': executable} if executable else {}))
            for offline, base in [(False, f'http://127.0.0.1:{server.server_port}/'),
                                  (True, root.as_uri() + '/')]:
                context = browser.new_context(offline=offline)
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                def visit(object_id, country='USA', kind='军工企业'):
                    page.goto(base + 'directory.html?' + urlencode(dict(object=object_id, id=country, kind=kind, country=country, layers=kind)), wait_until='load')
                    page.wait_for_function("!document.querySelector('#dirMapObject').textContent.includes('正在查找') && !document.querySelector('#dirCount').textContent.includes('正在加载')")
                visit('military-company:lockheed-martin')
                panel = page.locator('#dirMapObject')
                assert '不在原目录列表' in panel.inner_text()
                assert '洛克希德' in panel.inner_text() and '未提供坐标' in panel.inner_text()
                assert '来源' in panel.inner_text() and '资料日期' in panel.inner_text()
                assert panel.get_by_role('link', name='返回二维地图').get_attribute('href').startswith('world.html?')
                assert panel.get_by_role('link', name='查看原始来源').get_attribute('href').startswith('https://')
                assert '洛克希德' not in page.locator('#dirResults').inner_text()
                # Locate a real city and a real original directory object using the index and loader.
                ids = page.evaluate("""async () => {
                  let city, original;
                  for (const chunk of MAP_PLATFORM_INDEX.chunks) {
                    if (!city && chunk.categories.includes('城市')) city=(await MapViewLinks.scriptLoader(chunk))[0];
                    if (!original && chunk.categories.includes('机场')) original=(await MapViewLinks.scriptLoader(chunk))[0];
                    if(city && original) break;
                  }
                  return {city,original};
                }""")
                city = ids['city']
                visit(city['id'], city['country'], city['category'])
                assert city['name'] in panel.inner_text() and '坐标' in panel.inner_text()
                assert str(city['coordinates'][0]) in panel.inner_text()
                original = ids['original']
                visit(original['id'], original['country'], original['category'])
                page.wait_for_function("document.querySelector('#dirMapObject').hidden")
                assert page.locator('tr[aria-current="true"]').count() == 1
                visit('missing:object')
                assert '未找到该对象' in panel.inner_text()
                # Force a loader failure independently of HTTP versus file transport.
                page.evaluate("""() => { MAP_PLATFORM_CHUNKS={}; MAP_PLATFORM_INDEX.chunks=[{key:'broken',file:'missing-chunk.js',countries:['USA'],categories:['军工企业']}]; }""")
                panel.get_by_role('button', name='重试共享对象').click()
                page.wait_for_function("document.querySelector('#dirMapObject').textContent.includes('分片加载失败')")
                page.locator('#dirClear').click()
                page.wait_for_function("!document.querySelector('#dirCount').textContent.includes('正在加载')")
                assert page.locator('#dirResults table').count() == 1
                assert not errors, errors
                context.close()
            browser.close()
    finally:
        server.shutdown()
    print('Shared directory object checks passed for HTTP and offline file URLs')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--executable', default=os.environ.get('MAP_BROWSER_EXECUTABLE'))
    args = parser.parse_args()
    run(args.root, args.executable)

