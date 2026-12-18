"""Layer controls, urban overlays, geometry predicates and aborts in a real browser."""
import argparse
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
import json
import os
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def ready(page):
    page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')", timeout=60000)
    assert '加载失败' not in page.locator('#facilityStatus').inner_text()
    page.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')


def result_ids(page):
    with page.expect_download() as event:
        page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).click()
    records = list(csv.DictReader(io.StringIO(event.value.path().read_text('utf-8-sig'))))
    return {r['id']: json.loads(r['geometry']) for r in records}


def verify_geometry(page, base):
    # Independent synthetic controls with an anchor deliberately outside the
    # selection. Geometry must win over the navigation anchor.
    page.add_init_script("""window.MAP_PLATFORM_CHUNKS=new Proxy({},{
      set(cache,key,rows){
        const obj=rows.find(o=>o.country==='JPN'&&o.category==='机场');
        cache[key]=obj?[
          {...obj,id:'cross',name:'Cross',coordinates:[139.68,35.7],
             geometry:{type:'LineString',coordinates:[[139.68,35.7],[139.72,35.7]]}},
          {...obj,id:'inside',name:'Inside',coordinates:[139.7,35.7],
             geometry:{type:'Polygon',coordinates:[[[139.695,35.695],[139.705,35.695],
                [139.705,35.705],[139.695,35.705],[139.695,35.695]]]}}
        ]:[];
        return true;
      }
    });""")
    args = dict(country='JPN', layers='机场', mapCenter='139.7,35.7', mapZoom='1810')
    page.goto(base+'index.html?'+urlencode(args))
    ready(page)
    for name, value in zip(['West', 'South', 'East', 'North'], ['139.69', '35.69', '139.71', '35.71']):
        page.locator('#facility'+name).fill(value)
    button = page.get_by_role('button', name='应用经纬度矩形', exact=True)
    button.click()
    ready(page)
    shapes = result_ids(page)
    assert {k: v['type'] for k, v in shapes.items()} == {'cross':'LineString', 'inside':'Polygon'}
    assert page.evaluate('facilityState.visibleShapes.length') == 2
    page.locator('#facilityRelation').select_option('within')
    button.click()
    ready(page)
    assert list(result_ids(page)) == ['inside']
    page.reload()
    ready(page)
    assert page.locator('#facilityRelation').input_value() == 'within'
    assert list(result_ids(page)) == ['inside']
    # Hold the asynchronous calculation after all shards are cached.
    page.evaluate("""() => {
        const original=MapSpatial;
        window.MapSpatialForTest=original;
        window.abortObserved=false;
        const native=Worker.prototype.postMessage;
        const terminate=Worker.prototype.terminate;
        Worker.prototype.postMessage=function(...args){window.held=true};
        Worker.prototype.terminate=function(){window.abortObserved=true;return terminate.call(this)};
        window.restoreWorker=()=>{Worker.prototype.postMessage=native;Worker.prototype.terminate=terminate};
    }""")
    button.click()
    page.wait_for_function('window.held')
    page.get_by_role('button', name='取消查询', exact=True).click()
    page.wait_for_function('window.abortObserved')
    assert '已取消' in page.locator('#facilityStatus').inner_text()
    page.evaluate('restoreWorker()')
    page.get_by_role('button', name='清除范围条件', exact=True).click()
    ready(page)
    assert len(result_ids(page)) == 2


def check_city(page, base):
    query = dict(preset='urban', country='JPN', mapCenter='139.75,35.69', mapZoom=1810)
    page.goto(base+'index.html?'+urlencode(query))
    ready(page)
    page.wait_for_function("""() => {const t=document.querySelector('#localLayerStatus').textContent;
        return t.includes('站段中点') && !t.includes('载入') && !t.includes('失败')}""")
    assert page.evaluate("Object.keys(MAP_RASTER_TILES).some(k=>k.startsWith('population-jpn'))")
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth+2")
    assert page.evaluate("""() => facilityState.hits.length>0 && facilityState.hits.every((a,i,hits)=>
        hits.slice(i+1).every(b=>Math.hypot(a.x-b.x,a.y-b.y)>=a.radius+b.radius))""")
    assert page.evaluate("MapLayers.presets.every(p=>strength.metrics[p.metric] && MAP_PLATFORM_INDEX.categories.some(c=>c.objects && p.pattern.test(c.id)))")
    count = page.evaluate("facilityState.objects.length")
    page.locator('#base-labels').press('Space')
    page.locator('#base-population').uncheck()
    page.locator('#base-local').uncheck()
    page.locator('#base-railroads').uncheck()
    assert not page.locator('#railToggle').is_checked()
    page.get_by_label('公路图层透明度', exact=True).press('Home')
    page.reload()
    ready(page)
    assert page.evaluate("facilityState.objects.length") == count
    assert not page.locator('#base-labels').is_checked()
    assert not page.locator('#base-local').is_checked()
    assert page.get_by_label('公路图层透明度', exact=True).input_value() == '0'
    page.locator('#mapCanvas').press('Home')
    page.wait_for_function("MapPlatformMap.getView().zoom===1")
    assert page.evaluate("facilityState.objects.length") == count


def run(root):
    root = Path(root).resolve()
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
            for offline in (True, False):
                base = root.as_uri()+'/' if offline else f'http://127.0.0.1:{server.server_port}/'
                context = browser.new_context(offline=offline, viewport={'width':390 if offline else 1360,'height':860},
                                              is_mobile=offline, has_touch=offline)
                errors = []
                for check in (check_city, verify_geometry):
                    page = context.new_page()
                    page.on('pageerror', lambda error: errors.append(str(error)))
                    page.on('request', lambda req: errors.append(req.url) if req.url.startswith('http') and not req.url.startswith(base) else None)
                    try:
                        check(page, base)
                    finally:
                        assert not errors, errors
                    page.close()
                    print(check.__name__, 'file' if offline else 'http', flush=True)
                context.close()
            browser.close()
    finally:
        server.shutdown()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    run(parser.parse_args().root)
