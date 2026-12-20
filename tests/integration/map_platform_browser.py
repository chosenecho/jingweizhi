"""Real production-data map acceptance under HTTP and offline file URLs."""
import argparse
import csv
import io
import json
import os
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode, urljoin
from playwright.sync_api import sync_playwright
from map_inventory import script


def export_rows(page):
    with page.expect_download() as event:
        page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).click()
    return list(csv.DictReader(io.StringIO(event.value.path().read_text('utf-8-sig'))))


def check_result(page, expected_ids):
    page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
    status = page.locator('#facilityStatus').inner_text()
    assert '加载失败' not in status and int(status.split()[0]) == len(expected_ids), status
    assert page.locator('#facilityResults li button').count() == min(50, len(expected_ids))
    rows = export_rows(page)
    assert len(rows) == len(expected_ids) and {r['id'] for r in rows} == set(expected_ids)
    return rows


def check_combined_fixture(context, base):
    # Explicitly synthetic. No production power record has both a date and a status.
    page = context.new_page()
    try:
        page.add_init_script("""window.MAP_PLATFORM_CHUNKS = new Proxy({}, {
          set(chunks, key, rows) {
            if(rows[0]?.category === '能源设施' && rows[0]?.country === 'JPN'){
              const sample = { ...rows[0], id:'fixture', name:'测试电站', date:'2020-04-05',
                status:'测试状态', coordinates:[139,35], observations:[{key:'power_capacity',unit:'MW',value:25}] };
              rows = [sample, ...[{date:null},{status:null},{coordinates:null},{observations:[]}].map(
                (change,i)=>({...sample,...change,id:'excluded-'+i}))];
            }
            chunks[key] = rows;
            return true;
          }
        });""")
        page.goto(base+'index.html?country=JPN&layers=能源设施&position=located&recordYear=2020'
                  '&capacityMin=25&capacityMax=25&recordStatus=测试状态')
        for _ in range(2):
            row, = check_result(page, ['fixture'])
            assert row['status'] == '测试状态' and row['date'] == '2020-04-05'
            assert page.locator('#facilityRecordStatus').input_value() == row['status']
            assert page.evaluate('facilityState.points.map(p=>p.object.id)') == ['fixture']
            if not _:
                page.reload()
    finally:
        page.close()


def check_map_navigation(context, page, expected):
    page.locator('#facilityResults li button').first.click()
    object_id = page.evaluate('facilityState.selected')
    assert object_id in expected
    original = page.evaluate("Object.fromEntries(new URL(location.href).searchParams)")
    for name in ['国家档案', '目录记录', '三维地球']:
        target = page.locator('#facilityDetails').get_by_role('link', name=name, exact=True)
        other = context.new_page()
        try:
            other.goto(urljoin(page.url, target.get_attribute('href')))
            other.get_by_role('link', name='恢复二维地图原筛选', exact=True).click()
            check_result(other, expected)
            assert other.evaluate('facilityState.selected') == object_id
            restored = other.evaluate("Object.fromEntries(new URL(location.href).searchParams)")
            for key in ['layers','layerOrder','country','object','position','capacityMin','capacityMax','opacity']:
                assert restored[key] == original[key], (key, restored)
        finally:
            other.close()


def check_dense_labels(context, base):
    page = context.new_page()
    try:
        args = dict(country='JPN', layers='城市,机场,港口,能源设施,科研组织',
                    mapCenter='139.75,35.69', mapZoom=1810)
        page.goto(base+'index.html?'+urlencode(args))
        page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
        for width in (390, 1280):
            page.set_viewport_size({'width':width,'height':844})
            result = page.evaluate("""async () => {
              const original = window.MapLabels;
              let capture;
              window.MapLabels = { layout(labels, viewport, options) {
                const boxes = original.layout(labels, viewport, options);
                capture = { boxes, blockers:options.obstacles };
                return boxes;
              }};
              try {
                await new Promise(r => requestAnimationFrame(r));
                MapPlatformMap.setView({center:[139.75,35.69],zoom:1810});
                await new Promise(r => requestAnimationFrame(()=>requestAnimationFrame(r)));
                const {boxes,blockers} = capture;
                const collisions = boxes.filter(b=>blockers.some(m=>
                  b.x < m.x+m.width && b.x+b.width > m.x && b.y < m.y+m.height && b.y+b.height > m.y));
                return {labels:boxes.length, collisions, obstacles:blockers.length,
                  markers:facilityState.hits.length, dense:facilityState.hits.some(h=>h.count>100)};
              } finally {window.MapLabels=original}
            }""")
            assert result['dense'] and result['labels'] > 0 and not result['collisions'], result
            assert result['obstacles'] >= result['markers'] + 2, result
    finally:
        page.close()


def check_country_only_location(context, base):
    page = context.new_page()
    try:
        args = dict(country='JPN', layers='城市', object='geonames:1861060', position='unlocated')
        page.goto(base+'index.html?'+urlencode(args))
        row, = check_result(page, ['geonames:1861060'])
        assert not row['longitude'] and not row['latitude']
        assert '国家或地区关联' in page.locator('#facilityDetails').inner_text()
        assert page.evaluate('facilityState.points.length') == 0
        assert json.loads(row['properties'])['classification']['name'] == 'GeoNames countryInfo'
        page.locator('#facilityPosition').select_option('')
        page.get_by_role('button', name='应用经纬度矩形', exact=True).click()
        page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
        ids = {r['id'] for r in export_rows(page)}
        assert ids and 'geonames:1861060' not in ids
    finally:
        page.close()


def port_points(root):
    # Read every published port independently of the browser's spatial pruning.
    index = script(root / 'map-platform-index.js', 'MAP_PLATFORM_INDEX')
    points = {}
    for chunk in index['chunks']:
        if '港口' not in chunk['categories']:
            continue
        rows = script(root / chunk['file'], 'MAP_PLATFORM_CHUNKS', chunk['key'])
        assert len(rows) == chunk['count']
        for row in rows:
            if row['category'] == '港口':
                assert row['id'] not in points
                points[row['id']] = row['coordinates']
    ports = next(c for c in index['categories'] if c['id'] == '港口')
    assert len(points) == ports['objects'] == ports['located']
    return points


def check_layer_loading(context, base, points):
    page = context.new_page()
    try:
        area = [138, 34, 142, 37]
        expected = {key for key, (x, y) in points.items() if 138 <= x <= 142 and 34 <= y <= 37}
        assert expected
        page.goto(base+'index.html?'+urlencode(dict(layers='港口', bbox=json.dumps(area))))
        check_result(page, expected)
        chunks, total = page.evaluate("""[Object.keys(MAP_PLATFORM_CHUNKS).length,
            MAP_PLATFORM_INDEX.chunks.filter(c=>c.categories.includes('港口')).length]""")
        assert 0 < chunks < total
        page.locator('#facilityLayerSearch').fill('海港')
        match = page.locator('.platform-layer-row:visible')
        assert match.count() == 1
        match.locator('summary').press('Enter')
        assert 'WPI' in match.inner_text() and '无稳定 ID' in match.inner_text()
        assert '港口点概略位置' in page.locator('#facilityBreakdown').text_content()
        page.locator('#facilityLayerSearch').fill('WRI')
        assert '能源设施' in match.inner_text()
        page.locator('#facilityLayerSearch').fill('')
        # Hold the first batch before DOM insertion, including on file://.
        page.evaluate("""() => {
          const append = document.head.append.bind(document.head);
          window.delayed = [];
          document.head.append = node => node.src?.includes('map-platform-country-')
            ? delayed.push(node) : append(node);
          window.resumeLoads = () => { document.head.append=append; delayed.forEach(node=>append(node)); };
        }""")
        page.get_by_role('button', name='清除范围条件', exact=True).click()
        page.wait_for_function('delayed.length > 0')
        assert page.evaluate('delayed.length') < total-chunks
        page.get_by_role('button', name='取消查询', exact=True).click()
        assert '已取消' in page.locator('#facilityStatus').inner_text()
        assert page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).is_disabled()
        page.locator('#facilityPosition').select_option('unlocated')
        page.evaluate('resumeLoads()')
        page.wait_for_function('delayed.every(script=>!script.isConnected)')
        check_result(page, [])
        page.locator('#facilityPosition').select_option('located')
        rows = check_result(page, points)
        assert {r['id']:[float(r['longitude']),float(r['latitude'])] for r in rows} == points
        assert page.evaluate('facilityState.points.length') == len(points)
        if base.startswith('http:'):
            # One failed shard must not silently turn into a complete export.
            url = base+'index.html?'+urlencode(dict(layers='港口',country='JPN'))
            pattern = '**/map-platform-country-JPN-*.js'
            page.route(pattern, lambda route: route.abort())
            page.goto(url)
            page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('加载失败')")
            assert page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).is_disabled()
            page.unroute(pattern)
            page.get_by_role('button', name='重试加载', exact=True).click()
            page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果') && !document.querySelector('#facilityStatus').textContent.includes('加载失败')")
            assert len(export_rows(page)) == sum(c['count'] for c in page.evaluate('MAP_PLATFORM_INDEX.chunks')
                                                if 'JPN' in c['countries'] and '港口' in c['categories'])
        return dict(ports=len(points), rectangle=len(expected), shards=chunks, available=total)
    finally:
        page.close()


def run(root, executable=None):
    root = Path(root).resolve()
    points = port_points(root)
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
                                  (True, root.as_uri()+'/')]:
                context = browser.new_context(offline=offline, accept_downloads=True,
                                              viewport={'width': 1440, 'height': 1000})
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                started = time.perf_counter()
                page.goto(base+'index.html?country=JPN', wait_until='load')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                initial_ms = round((time.perf_counter()-started)*1000)
                assert '加载失败' not in page.locator('#facilityStatus').inner_text()
                # Attribute validation must survive clearing spatial filters.
                page.locator('#facilityCapacityMin').fill('100')
                page.locator('#facilityCapacityMax').fill('50')
                assert page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).is_disabled()
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                assert page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).is_disabled()
                page.locator('#facilityCapacityMin').fill('')
                page.locator('#facilityCapacityMax').fill('')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                page.get_by_role('button', name='能源设施', exact=True).click()
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                plants = page.evaluate("""Object.values(MAP_PLATFORM_CHUNKS).flat().filter(o =>
                    o.category === '能源设施' && o.country === 'JPN').map(o=>[o.id,o.observations])""")
                capacities = {key: v['value'] for key, observations in plants for v in (observations or [])
                              if v['key'] == 'power_capacity' and v['unit'] == 'MW' and v['value'] is not None}
                assert capacities, 'production capacity sample is required'
                mw = next(iter(capacities.values()))
                expected = {key for key, value in capacities.items() if value == mw}
                for selector in ['#facilityCapacityMin','#facilityCapacityMax']:
                    page.locator(selector).fill(str(mw))
                page.locator('#facilityPosition').select_option('located')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                page.reload(wait_until='load')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                assert float(page.locator('#facilityCapacityMin').input_value()) == mw
                assert float(page.locator('#facilityCapacityMax').input_value()) == mw
                assert page.locator('#facilityPosition').input_value() == 'located'
                capacity_rows = check_result(page, expected)
                assert set(page.evaluate('facilityState.points.map(p=>p.object.id)')) == expected
                assert all(row['longitude'] and row['latitude'] and any(
                    v['key'] == 'power_capacity' and v['unit'] == 'MW' and v['value'] == mw
                    for v in json.loads(row['observations'])) for row in capacity_rows)
                check_map_navigation(context, page, expected)
                # The year maintenance stopped cannot stand in for a record date.
                page.locator('#facilityRecordYear').fill('2022')
                check_result(page, [])
                page.reload()
                check_result(page, [])
                assert page.locator('#facilityRecordYear').input_value() == '2022'
                page.locator('#facilityPosition').select_option('')
                for selector in ['#facilityCapacityMin','#facilityCapacityMax','#facilityRecordYear']:
                    page.locator(selector).fill('')
                page.get_by_role('button', name='交通设施', exact=True).click()
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                # Identical points from distinct layers must remain separate, so
                # changing order changes the topmost symbol even when clustered.
                colors = page.evaluate('''async () => {
                    MapPlatformMap.setView({center:[139.7,35.7],zoom:8192});
                    const points = [
                      {id:'test-a', category:'A', coordinates:[139.7,35.7]},
                      {id:'test-b', category:'B', coordinates:[139.7,35.7]}
                    ];
                    const draw = async order => {
                      MapPlatformMap.setObjects(points, {order, colors:{A:'#ff0000', B:'#0000ff'}, opacity:1});
                      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                      if(facilityState.hits.length!==2) throw Error("Expected both test points inside viewport");
                      return document.querySelector('#mapCanvas').toDataURL();
                    };
                    return [await draw(['A','B']), await draw(['B','A'])];
                }''')
                assert colors[0] != colors[1], 'layer order must affect overlapping categories'
                page.get_by_role('button', name='机场上移', exact=True).click()
                order = page.evaluate("new URL(location.href).searchParams.get('layerOrder')")
                assert order
                page.reload(wait_until='load')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                assert page.evaluate("new URL(location.href).searchParams.get('layerOrder')") == order
                rows = page.locator('#facilityResults li button')
                assert rows.count() > 0
                rows.first.click()
                assert page.locator('#facilityDetails').inner_text().find('位置精度') >= 0
                assert page.evaluate('MapPlatformMap.getView().zoom') >= 8192
                assert page.get_by_role('link', name='查看原始来源', exact=True).get_attribute('href').startswith('https://')
                page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).scroll_into_view_if_needed()
                with page.expect_download() as event:
                    page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).click()
                text = event.value.path().read_text('utf-8-sig')
                records = list(csv.DictReader(io.StringIO(text)))
                assert records and all(r['country']=='JPN' for r in records)
                exported = len(records)
                page.get_by_role('button', name='保存当前结果为 A', exact=True).click()
                page.get_by_role('button', name='保存当前结果为 B', exact=True).click()
                assert f'两组共有 {exported}' in page.locator('#facilityComparison').inner_text()
                page.get_by_role('button', name='军事设施', exact=True).click()
                page.wait_for_function("document.querySelector('#facilityStatus').textContent.includes('无坐标') && !document.querySelector('#facilityStatus').textContent.includes('载入')")
                page.wait_for_timeout(300)
                assert page.locator('#facilityResults li button').count() > 0
                page.locator('#facilityPosition').select_option('unlocated')
                page.wait_for_function("document.querySelector('#facilityStatus').textContent.includes('无坐标') && !document.querySelector('#facilityStatus').textContent.includes('载入')")
                unlocated = page.evaluate("""Object.values(MAP_PLATFORM_CHUNKS).flat().filter(o =>
                    o.category === '军事基地' && o.country === 'JPN' && !o.coordinates).map(o=>[o.id,o.date])""")
                assert len(unlocated) > 50
                assert page.evaluate("new URL(location.href).searchParams.get('position')") == 'unlocated'
                page.reload(wait_until='load')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                assert page.locator('#facilityPosition').input_value() == 'unlocated'
                filtered_rows = check_result(page, [key for key, date in unlocated])
                assert all(not row['longitude'] and not row['latitude'] and not row['status']
                           and json.loads(row['observations']) == [] for row in filtered_rows)
                dated = [key for key, date in unlocated if date == '2024-07-10']
                assert dated
                page.locator('#facilityRecordYear').fill('2024')
                check_result(page, dated)
                page.reload()
                check_result(page, dated)
                assert page.locator('#facilityRecordYear').input_value() == '2024'
                page.locator('#facilityRecordYear').fill('')
                page.locator('#facilityPosition').select_option('')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                page.locator('#facilityResults li button').first.click()
                assert '未提供坐标' in page.locator('#facilityDetails').inner_text()
                page.get_by_role('button', name='交通设施', exact=True).click()
                page.wait_for_timeout(500)
                page.locator('#facilitySearch').fill('Haneda')
                page.wait_for_timeout(500)
                assert page.locator('#facilityResults li button').count() > 0
                page.reload(wait_until='load')
                page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
                assert page.locator('#facilitySearch').input_value() == 'Haneda'
                assert page.locator('#facilityCountry').input_value() == 'JPN'
                page.locator('#facilityResults li button').first.click()
                page.locator('#facilityRadius').fill('10')
                assert page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).is_disabled()
                page.get_by_role('button', name='以所选设施为中心查询', exact=True).click()
                page.wait_for_timeout(300)
                assert 'spatial=' in page.url
                assert page.locator('#facilityResults li button').count() > 0
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                page.locator('#facilityPolygon').fill('[[[120,20],[150,20],[150,50],[120,50]]]')
                page.get_by_role('button', name='应用多边形与洞', exact=True).click()
                page.wait_for_timeout(300)
                assert page.locator('#facilityResults li button').count() > 0
                page.locator('#facilityPolygon').fill('invalid JSON')
                page.get_by_role('button', name='应用多边形与洞', exact=True).click()
                assert page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).is_disabled()
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                multi = {'type': 'multipolygon', 'polygons': [
                    [[[138, 34], [141, 34], [141, 37], [138, 37]]],
                    [[[130, 31], [132, 31], [132, 33], [130, 33]]],
                ]}
                page.locator('#facilitySearch').fill('')
                page.locator('#facilityPolygon').fill(json.dumps(multi))
                page.get_by_role('button', name='应用多边形与洞', exact=True).click()
                page.wait_for_function("document.querySelector('#mapPlatform').innerText.includes('多部件多边形 2 个')")
                summary = page.locator('#mapPlatform').inner_text()
                assert '估算区域面积' in summary and 'km²（球面近似）' in summary
                assert json.loads(page.evaluate("new URL(location.href).searchParams.get('spatial')")) == multi
                page.reload(wait_until='load')
                page.wait_for_function("document.querySelector('#mapPlatform').innerText.includes('多部件多边形 2 个')")
                assert json.loads(page.locator('#facilityPolygon').input_value()) == multi
                assert 'km²（球面近似）' in page.locator('#mapPlatform').inner_text()
                page.get_by_label('离线栅格', exact=True).select_option('elevation')
                page.wait_for_function("document.querySelector('#mapRasterPanel [role=status]')?.textContent.includes('有效像元')", timeout=60000)
                assert '栅格统计未完成' not in page.locator('#mapRasterPanel').inner_text()
                page.get_by_label('离线栅格', exact=True).select_option('')
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                page.get_by_role('button', name='按当前视图概略矩形查询', exact=True).click()
                page.wait_for_timeout(300)
                assert 'bbox=' in page.url
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                page.get_by_role('button', name='两点测距', exact=True).click()
                canvas = page.locator('#mapCanvas')
                canvas.scroll_into_view_if_needed()
                box = canvas.bounding_box()
                canvas.click(position={'x':box['width']/2,'y':box['height']/2})
                canvas.click(position={'x':box['width']/2+30,'y':box['height']/2+20})
                assert 'km' in page.locator('#mapPlatform').inner_text()
                page.get_by_role('button', name='绘制多边形', exact=True).click()
                canvas.scroll_into_view_if_needed()
                for x,y in [(0.4,0.4),(0.6,0.4),(0.5,0.6)]:
                    canvas.click(position={'x':box['width']*x,'y':box['height']*y})
                page.get_by_role('button', name='完成绘制', exact=True).click()
                page.wait_for_timeout(300)
                assert 'polygon' in page.url
                page.get_by_role('button', name='清除范围条件', exact=True).click()
                page.set_viewport_size({'width':390,'height':844})
                page.wait_for_timeout(300)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+2')
                for width in (320, 390, 625, 970, 1440, 390):
                    page.set_viewport_size({'width':width, 'height':844})
                    page.evaluate('() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))')
                    assert page.evaluate("""() => {
                        const note = document.querySelector('.facility-map-note').getBoundingClientRect();
                        const frame = document.querySelector('#mapFrame').getBoundingClientRect();
                        return note.top >= frame.bottom && note.width > 0 && note.height > 0 &&
                               document.documentElement.scrollWidth <= innerWidth+2 &&
                               [...document.querySelectorAll('.map-buttons button')].every(b =>
                                   b.getBoundingClientRect().bottom <= note.top);
                    }"""), width
                assert not errors, errors
                page.screenshot(path=str(root.parent/f'map-platform-{ "offline" if offline else "http" }.png'), full_page=True)
                check_combined_fixture(context, base)
                check_dense_labels(context, base)
                check_country_only_location(context, base)
                loading = check_layer_loading(context, base, points)
                report.append(dict(offline=offline, initial_ms=initial_ms, exported=exported, errors=errors,
                                   loading=loading, capacity=len(expected), unlocated=len(unlocated), dated=len(dated)))
                context.close()
            browser.close()
    finally:
        server.shutdown()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--executable', default=os.environ.get('MAP_BROWSER_EXECUTABLE'))
    args = parser.parse_args()
    run(args.root, args.executable)
