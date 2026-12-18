"""Reproducible synthetic M4 oracle. Run against an assembled site or web/shared."""
import argparse
import csv
import io
from urllib.parse import urlencode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import math
import os
from pathlib import Path
import random
from threading import Thread

from playwright.sync_api import sync_playwright
from shapely import affinity
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon, box, mapping, shape



class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def fixtures():
    """GEOS works in a continuous lon/lat chart. Wrap only the JavaScript inputs."""
    rng = random.Random(431707)
    outer = [(0, 0), (10, 0), (10, 9), (7, 9), (7, 3), (6, 3), (6, 8), (5, 8),
             (4, 6), (3, 8), (0, 8)]
    holes = [[(1, 1), (2, 1), (2, 4), (1, 4)], [(3, 1), (5, 1), (5, 2), (3, 2)]]
    area = MultiPolygon([Polygon(outer, holes), box(1.2, 1.5, 1.8, 3.5), box(12, 0, 15, 5)])
    assert area.is_valid
    objects = [area.geoms[0], area, box(-1, -1, 11, 10), box(1, 1, 2, 4),
               box(1, 1, 1.1, 2), MultiLineString([[(0, 0), (1, 2)], [(12, 0), (15, 5)]]),
               LineString([(1, 0), (1, 8)]), LineString([(0, 8), (10, 8)])]
    objects += [Point(p) for p in outer + holes[0] + holes[1]]
    for _ in range(100):
        x, y = rng.uniform(-1, 16), rng.uniform(-2, 10)
        objects.extend([Point(x, y), LineString([(x, y), (x+3, y-3), (x+1, y+2)]),
                        box(x, y, x+rng.uniform(.01, 5), y+rng.uniform(.01, 5))])

    def wrap(g):
        def coords(data):
            if isinstance(data[0], (float, int)):
                x, y = data
                return (x - 360 if x > 180 else x, y)
            return [coords(v) for v in data]
        return dict(type=g.geom_type, coordinates=coords(mapping(g)['coordinates']))

    for lon, lat in [(0, 0), (174, 73), (173, -84)]:
        region = affinity.translate(area, lon, lat)
        shapes = [affinity.translate(g, lon, lat) for g in objects]
        q = dict(type='multipolygon', polygons=wrap(region)['coordinates'])
        yield dict(query=q, rows=[dict(geometry=wrap(g), coordinates=[-58, 14])
                                 for g in shapes],
                   expected=[[i for i, g in enumerate(shapes) if op(g)]
                             for op in (region.intersects, region.covers)])

    # The pole-facing side of a wavy periodic boundary is a simple strip in
    # a meridian cut at -180. GEOS sees this strip including its closure.
    for sign in [1, -1]:
        edge = [(-180, 80), (-100, 82), (-60, 78), (-35, 85), (10, 83), (90, 76), (130, 80)]
        edge = [(x, sign*y) for x, y in edge]
        hole = box(15, min(sign*86, sign*88), 25, max(sign*86, sign*88))
        region = Polygon(edge + [(180, sign*80), (180, sign*90), (-180, sign*90)],
                         [hole.exterior.coords])
        assert region.is_valid
        shapes = [Point(0, sign*90), Point(20, sign*87), Point(25, sign*87),
                  LineString([(-98, sign*84), (-20, sign*84)]),
                  LineString([(15, sign*86), (15, sign*89)]), hole,
                  box(10, min(sign*85, sign*89), 40, max(sign*85, sign*89))]
        for _ in range(90):
            x, y = rng.uniform(-175, 140), sign*rng.uniform(75, 87)
            shapes.extend([Point(x, y), LineString([(x, y), (x+32, y+sign*2)]),
                           box(x, y, x+10, y+sign*1.5)])
        yield dict(query=dict(type='polygon', rings=[edge, list(hole.exterior.coords)],
                              pole='north' if sign > 0 else 'south'),
                   rows=[dict(geometry=mapping(g)) for g in shapes],
                   expected=[[i for i, g in enumerate(shapes) if op(g)]
                             for op in (region.intersects, region.covers)])


def verify(page, cases):
    count = 0
    for case in cases:
        actual = page.evaluate("""async ({rows,query})=>{
          const result=[];
          for(const relation of ['intersects','within']){
            const selected=await MapSpatial.queryAsync(rows,{...query,relation},{batchSize:53});
            result.push(selected.map(row=>rows.indexOf(row)));
          }
          return result;
        }""", case)
        for expected, found in zip(case['expected'], actual):
            diff = sorted(set(expected) ^ set(found))
            assert expected == found, (case['query'], diff[:10], [case['rows'][i] for i in diff[:4]])
            count += len(case['rows'])
    areas = page.evaluate("""()=>['north','south'].map(pole=>MapSpatial.queryAreaKm2({
       type:'polygon',pole,rings:[80,87].map(y=>[-170,-80,20,110].map(x=>[x,pole==='north'?y:-y]))
    }))""")
    zone = 2*math.pi*6371.0088**2*(math.sin(math.radians(87))-math.sin(math.radians(80)))
    for value in areas:
        assert math.isclose(value, zone, rel_tol=1e-10), (value, zone)
    cancel = page.evaluate("""async ()=>{
      const q={type:'bounds',bounds:[0,0,10,10]};
      const controller=new AbortController(), progress=[];
      let oldPublished=false, next;
      // Exercise cancellation after receiving a completed batch. The next
      // one contains a large individual geometry on a separate worker.
      const path=Array.from({length:100000},(_,i)=>[2+i/50000,2+(i%2)]);
      const first={coordinates:[3,4]}, slow={geometry:{type:'LineString',coordinates:path}};
      const before=performance.now();
      const old=MapSpatial.queryAsync([first,slow,slow],{...q,relation:'within'},{
        signal:controller.signal,batchSize:1,onProgress:n=>{
          progress.push(n);
          if(n===1) {
            setTimeout(()=>controller.abort(),0);
            next=MapSpatial.queryAsync([first,{coordinates:[20,30]}],q);
          }
        }
      }).then(()=>{oldPublished=true;return 'published';}, e=>e.name);
      const state=await old, latest=await next;
      return {state,progress,oldPublished,identity:latest.length===1&&latest[0]===first,
              ms:Math.round(performance.now()-before)};
    }""")
    assert cancel['state'] == 'AbortError' and cancel['identity'] and not cancel['oldPublished'], cancel
    assert cancel['progress'] == [1], cancel
    fallback = page.evaluate("""async ()=>{
      const violations=[];
      document.addEventListener('securitypolicyviolation',e=>violations.push(e.effectiveDirective));
      const meta=document.createElement('meta');
      meta.httpEquiv='Content-Security-Policy';
      meta.content="worker-src 'none'";
      document.head.append(meta);
      const q={type:'bounds',bounds:[0,0,10,10],relation:'within'};
      const row={geometry:{type:'LineString',coordinates:[[1,2],[3,4]]}};
      const output=await MapSpatial.queryAsync([row,{coordinates:[-3,0]}],q);
      const stop=new AbortController(),progress=[];
      const path=Array.from({length:100000},(_,i)=>[2+i/50000,2+(i%2)]);
      const old=MapSpatial.queryAsync([row,{geometry:{type:'LineString',coordinates:path}}],q,{
        signal:stop.signal,batchSize:1,onProgress:n=>{
          progress.push(n);
          if(n===1) setTimeout(()=>stop.abort(),0);
        }
      }).then(()=> 'published',e=>e.name);
      return {state:await old,violations,progress,correct:output.length===1&&output[0]===row};
    }""")
    assert fallback['state'] == 'AbortError' and fallback['correct'], fallback
    assert 'worker-src' in fallback['violations'] and fallback['progress'] == [1], fallback
    return dict(geos_predicates=count, polar_areas=areas, cancellation=cancel, csp=fallback)


def production_case(root):
    """Use all Japanese features of five line/area layers, independent of shard clipping."""
    path = root/'map-platform-index.js'
    if not path.is_file():
        return None
    index = json.loads(path.read_text('utf8').split('=', 1)[1].strip().rstrip(';'))
    if index.get('version', 1) < 2:
        return None
    layers = {'城区', '河流', '湖泊', '行政区', '铁路区段'}
    bounds = [138, 34, 142, 37]
    region = box(*bounds)
    rows, shapes = [], []
    for chunk in index['chunks']:
        if 'JPN' not in chunk['countries'] or not layers.intersection(chunk['categories']):
            continue
        filename = Path(chunk['file'])
        assert filename.name == chunk['file'] and filename.suffix == '.js'
        data = (root/filename).read_text('utf8').split(']=', 1)[1].strip().rstrip(';')
        for row in json.loads(data):
            if row['category'] not in layers or row['country'] != 'JPN' or not row.get('geometry'):
                continue
            geometry = shape(row['geometry'])
            assert geometry.is_valid, row['id']
            if region.intersects(geometry):
                assert region.intersects(box(*chunk['bounds'])), chunk['file']
            rows.append({key:row[key] for key in ('id', 'coordinates', 'geometry', 'category')})
            shapes.append(geometry)
    assert {r['category'] for r in rows} == layers
    assert len(rows) == len({r['id'] for r in rows})
    return dict(query=dict(type='bounds', bounds=bounds), rows=rows,
                expected=[[i for i, g in enumerate(shapes) if op(g)]
                          for op in (region.intersects, region.covers)])


def check_production(page, case):
    found = page.evaluate("""async ({rows,query})=>{
      const result=[];
      for(const relation of ['intersects','within']){
        const hits=await MapSpatial.queryAsync(rows,{...query,relation});
        result.push(hits.map(row=>rows.indexOf(row)));
      }
      result.push(MapSpatial.queryBounds(rows,query.bounds).map(row=>rows.indexOf(row)));
      return result;
    }""",case)
    assert found[:2] == case['expected'] and found[0] == found[2], [
        sorted(set(a)^set(b))[:10] for a,b in zip(found,case['expected'])]
    return dict(japan_vectors=len(case['rows']), intersects=len(found[0]), within=len(found[1]))


def verify_ui(context, base):
    """Synthetic polar features piggyback on one known offline shard."""
    page = context.new_page()
    page.set_default_timeout(12000)
    page.add_init_script("""window.MAP_PLATFORM_CHUNKS = new Proxy({}, {
      set(cache,key,rows) {
        const sample=rows.find(r=>r.country==='JPN' && r.category==='能源设施');
        if(sample) {
          const extra=(id,geometry,date='2020')=>({...sample,id,name:'polar-test-'+id,
            coordinates:[139,35],geometry,date,observations:[]});
          const hole=[[10,84],[20,84],[20,87],[10,87],[10,84]];
          rows=[...rows,
            extra('covered',{type:'LineString',coordinates:[[179,83],[-179,83]]}),
            extra('touch',{type:'Polygon',coordinates:[hole]}),
            extra('cross',{type:'LineString',coordinates:[[15,81],[15,88]]}),
            extra('outside',{type:'Point',coordinates:[15,85]}),
            extra('wrong-year',{type:'Point',coordinates:[20,86]},'2018')];
        }
        cache[key]=rows;
        return true;
      }
    });""")
    q = dict(type='polygon', pole='north', relation='intersects',
             rings=[[[-135,80],[-45,80],[45,80],[135,80]], [[10,84],[20,84],[20,87],[10,87]]])
    params = dict(country='JPN', layers='能源设施', q='polar-test-', recordYear='2020', spatial=json.dumps(q))
    page.goto(base+'index.html?'+urlencode(params))

    def exported(expected):
        page.wait_for_function("document.querySelector('#facilityStatus')?.textContent.includes('个筛选结果')")
        assert page.locator('#facilityPole').input_value() == 'north'
        with page.expect_download() as event:
            page.get_by_role('button', name='导出全部筛选结果 CSV', exact=True).click()
        rows = list(csv.DictReader(io.StringIO(event.value.path().read_text('utf-8-sig'))))
        assert sorted(r['id'] for r in rows) == expected, rows
        assert all(json.loads(r['geometry'])['type'] in ['LineString', 'Polygon'] for r in rows)
    exported(['covered','cross','touch'])
    page.locator('#facilityRelation').select_option('within')
    page.get_by_role('button', name='应用多边形与洞', exact=True).click()
    exported(['covered'])
    page.reload()
    exported(['covered'])
    assert page.locator('#facilityRelation').input_value() == 'within'
    page.close()
    return dict(intersects=3, within=1, restored=True)


def run(root, executable=None):
    root = root.resolve()
    assert (root/'map-spatial.js').is_file(), root
    cases = list(fixtures())
    production = production_case(root)
    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(root)))
    Thread(target=server.serve_forever, daemon=True).start()
    report = {}
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=executable, headless=True)
            for protocol, base in [('http', f'http://127.0.0.1:{server.server_port}/'),
                                   ('file', root.as_uri()+'/')]:
                context = browser.new_context(offline=protocol == 'file')
                page = context.new_page()
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                # Navigate to a same-origin static source without booting the UI.
                page.goto(base+'map-spatial.js')
                page.add_script_tag(url=base+'map-spatial.js')
                report[protocol] = {}
                if production:
                    report[protocol]['production'] = check_production(page, production)
                report[protocol].update(verify(page, cases))
                if (root/'index.html').is_file():
                    report[protocol]['synthetic_ui'] = verify_ui(context, base)
                assert not errors, errors
                context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('root', type=Path)
    parser.add_argument('--executable', default=os.environ.get('MAP_BROWSER_EXECUTABLE'))
    args = parser.parse_args()
    run(args.root, args.executable)
