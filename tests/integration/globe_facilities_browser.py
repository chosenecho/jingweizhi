"""Production facility filters and globe points over HTTP and offline file URLs."""
import argparse
import csv
import json
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode
from playwright.sync_api import sync_playwright


def check_multipolygon(page, base):
    # Two separate airport clusters. Exclude the area around Haneda from the first.
    tokyo = [[138, 34], [141, 34], [141, 37], [138, 37]]
    hole = [[139.6, 35.4], [139.9, 35.4], [139.9, 35.7], [139.6, 35.7]]
    osaka = [[134, 33], [136, 33], [136, 36], [134, 36]]
    spatial = {'type': 'multipolygon', 'polygons': [[tokyo, hole], [osaka]]}
    params = {'country': 'JPN', 'layers': '机场', 'spatial': json.dumps(spatial), 'bbox': '[0,0,1,1]'}
    page.goto(base + 'index.html?' + urlencode(params))
    page.wait_for_function('document.querySelector("#facilityStatus")?.textContent.includes("筛选结果")')
    assert json.loads(page.locator('#facilityPolygon').input_value()) == spatial
    with page.expect_download() as download:
        page.get_by_role('button', name='导出全部筛选结果 CSV').click()
    with download.value.path().open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert any(float(row['longitude']) >= 138 for row in rows)
    assert any(float(row['longitude']) <= 136 for row in rows)
    assert not any(139.6 < float(row['longitude']) < 139.9 and 35.4 < float(row['latitude']) < 35.7 for row in rows)
    page.goto(base + 'globe.html?' + urlencode(params))
    page.wait_for_selector('#globeFacilityStatus')
    assert page.evaluate('globeFacilities.map(o=>o.id).sort()') == sorted(row['id'] for row in rows)
    assert int(page.locator('#globeFacilityStatus').inner_text().split()[0]) == len(rows)

    params['spatial'] = json.dumps({'type': 'multipolygon', 'polygons': [[tokyo], []]})
    page.goto(base + 'globe.html?' + urlencode(params))
    page.locator('#globeFacilities').filter(has_text='链接中的空间条件无效。').wait_for()
    assert not page.locator('#globeFacilityStatus').count()
    return len(rows)


def run(root, executable=None):
    root = Path(root).resolve()
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self, *args): pass
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    report = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**({'executable_path': executable} if executable else {}))
            for offline, base in [(False, f'http://127.0.0.1:{server.server_port}/'), (True, root.as_uri()+'/')]:
                context = browser.new_context(offline=offline, viewport={'width':1440,'height':1000})
                page = context.new_page()
                for mode in ['flat', 'auto']:
                    query = urlencode({'country':'JPN','layers':'机场','mode':mode})
                    page.goto(base+'index.html?'+query)
                    page.wait_for_function('document.querySelector("#facilityResults li")')
                    expected = int(page.locator('#facilityStatus').inner_text().split()[0]) if page.locator('#facilityStatus').count() else None
                    # Independently obtain the exact IDs from the same production chunks.
                    ids = page.evaluate('''()=>{const p=new URLSearchParams(location.search);const active=p.get('layers').split(',');return [...new Set(Object.values(MAP_PLATFORM_CHUNKS).flat().filter(o=>active.includes(o.category)&&o.country===p.get('country')).map(o=>o.id))].sort()}''')
                    page.goto(base+'globe.html?'+query)
                    page.wait_for_selector('#globeFacilityStatus', timeout=60000)
                    assert page.evaluate('globeFacilities.map(o=>o.id).sort()') == ids
                    assert int(page.locator('#globeFacilityStatus').inner_text().split()[0]) == expected
                    located = page.evaluate('globeFacilities.find(o=>o.coordinates)')
                    assert located
                    page.evaluate('(o)=>{selectedFacility=o;centerOn(o.coordinates)}',located)
                    page.wait_for_function('Number(document.querySelector("#facilityPoints").dataset.visible)>0')
                    page.wait_for_function('!document.querySelector("#facilityMarker").hidden')
                    page.evaluate('(o)=>centerOn([o.coordinates[0]+180,-o.coordinates[1]])',located)
                    page.wait_for_function('document.querySelector("#facilityMarker").hidden')
                    actual_engine = page.locator('#engine').inner_text()
                    report.append(dict(offline=offline,mode=mode,engine=actual_engine,count=len(ids),back_hidden=True))
                context.close()
            # Combined keyword and spatial filters must agree with the 2D list.
            for offline, base in [(False, f'http://127.0.0.1:{server.server_port}/'), (True, root.as_uri()+'/')]:
                context=browser.new_context(offline=offline);page=context.new_page()
                for extra in [{'q':'tokyo'}, {'spatial':json.dumps({'type':'bounds','bounds':[130,30,145,40]})}]:
                    query=urlencode({'country':'JPN','layers':'机场',**extra})
                    page.goto(base+'index.html?'+query);page.wait_for_function('document.querySelector("#facilityStatus")?.textContent.includes("筛选结果")')
                    count=int(page.locator('#facilityStatus').inner_text().split()[0])
                    page.goto(base+'globe.html?'+query);page.wait_for_selector('#globeFacilityStatus')
                    assert int(page.locator('#globeFacilityStatus').inner_text().split()[0])==count
                    report.append(dict(offline=offline,filter=list(extra)[0],count=count))
                report.append(dict(offline=offline, filter='multipolygon', count=check_multipolygon(page, base)))
                context.close()
            # Failed HTTP chunks must be visible and retry must recover.
            context=browser.new_context();page=context.new_page()
            page.route('**/map-platform-country-JPN-*.js', lambda route: route.abort())
            page.goto(f'http://127.0.0.1:{server.server_port}/globe.html?country=JPN&layers='+urlencode({'x':'机场'})[2:]+'&mode=flat')
            page.wait_for_selector('text=重试设施加载',timeout=60000)
            assert '不完整' in page.locator('#globeFacilityStatus').inner_text()
            page.unroute('**/map-platform-country-JPN-*.js')
            page.get_by_role('button',name='重试设施加载').click()
            page.wait_for_function('document.querySelector("#globeFacilityStatus")&&!document.querySelector("#globeFacilityStatus").textContent.includes("不完整")')
            report.append(dict(failed_chunk_retry=True));context.close();browser.close()
    finally:
        server.shutdown()
    print(json.dumps(report,ensure_ascii=False,indent=2))
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('root');parser.add_argument('--executable',default=os.environ.get('MAP_BROWSER_EXECUTABLE'));args=parser.parse_args();run(args.root,args.executable)
