"""Real data checks of all four military subjects and the added civilian topics."""
import argparse
import csv
import io
import json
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
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(QuietHandler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=executable or os.getenv('MAP_BROWSER_EXECUTABLE') or None)
            for offline in (False, True):
                base = root.as_uri() + '/' if offline else f'http://127.0.0.1:{server.server_port}/'
                context = browser.new_context(offline=offline, viewport={'width': 390 if offline else 1440, 'height': 900})
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.on('request', lambda r: errors.append(r.url) if not r.url.startswith((base, 'data:', 'blob:')) else None)

                def visit(country, layer, identity, *facts, query='', count=None):
                    params = dict(country=country, layers=layer, object=identity, q=query)
                    page.goto(base + 'index.html?' + urlencode(params), wait_until='load')
                    page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                    status = page.locator('#facilityStatus').inner_text()
                    assert '失败' not in status and (count is None or status.startswith(str(count) + ' ')), status
                    detail = page.locator('#facilityDetails').inner_text()
                    assert identity in detail and all(f in detail for f in facts), (params, detail[:900])
                    assert page.locator('#facilityDetails').get_by_role('link', name='查看原始来源').get_attribute('href').startswith('https://')

                visit('FRA', '国防支出', 'topic:defence:FRA', 'ESTAT.COFOG2', '2024,1.9', '未提供坐标')
                visit('MHL', '军事基地', 'crs_2024:1', '管理或使用', '历史资料', '2024-07-10', 'USA', 'MHL')
                visit('USA', '科研组织', 'ror:01jepya76', '联邦院校', query='联邦院校', count=5)
                visit('USA', '军工企业', 'military-company:lockheed-martin', '未提供坐标', count=1)
                visit('USA', '军工生产设施', 'military-facility:lockheed-marietta', '未提供坐标', count=3)
                visit('ALB', '国际组织', 'nato:ALB', '成员', '2009')
                visit('USA', '军贸公告', 'military-sale:dsca-25-08', '拟议', '2026-01-13', 'JPN')
                visit('USA', '科研组织', 'ror:01djrhs97', '储备银行', query='金融中心专题', count=12)
                visit('USA', '金融机构', 'topic:banks:10004', 'Ergo Bank', count=4184)
                visit('USA', '航道区段', 'topic:water:428800_1330-R2-1000', 'LineString', '示意路径', count=5411)
                visit('USA', '矿产开采点', 'topic:mines:0100003', 'Active', count=4986)
                visit('MNP', '矿产开采点', 'topic:mines:6900001', '未提供坐标', '不符', count=8)
                visit('USA', '炼化设施', 'topic:refining:0049d2f901888f15760fe777', '20000', '桶/日历日', count=130)
                for key, layer, datum in [('income', '地区经济', '5761'), ('climate', '气候年度统计', '1926'),
                                          ('forest', '土地利用森林占比', '2019'), ('deposits', '金融存款', '2024'),
                                          ('crops', '农业产区播种延面积', '5530')]:
                    visit('JPN', layer, 'topic:' + key + ':JP-13', 'Polygon', 'district_id', datum, count=47)
                with page.expect_download() as download:
                    page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).click()
                rows = list(csv.DictReader(io.StringIO(download.value.path().read_text('utf-8-sig'))))
                assert len(rows) == 47 and len({r['id'] for r in rows}) == 47
                assert all(json.loads(r['observations'])[0]['unit'] == '公顷' and r['geometry'] for r in rows)
                for preset, metric in [('digital', 'IT.NET.BBND.P2'), ('technology', 'NV.MNF.TECH.ZS.UN'),
                                       ('water', 'ER.H2O.INTR.PC'), ('military', 'ESTAT.COFOG2'),
                                       ('links', 'NE.TRD.GNFS.ZS')]:
                    page.goto(base + 'index.html?preset=' + preset + '&country=FRA', wait_until='load')
                    page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                    assert page.evaluate("MapPlatformMap.getMetric().m") == metric, preset
                    assert '失败' not in page.locator('#facilityStatus').inner_text()
                assert not errors, errors
                context.close()
                print('Map topics passed', 'file' if offline else 'http', flush=True)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root')
    run(parser.parse_args().root)

