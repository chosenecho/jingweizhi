"""Exercise public map changes and validate every projection in a real browser."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
import sys,csv
def exercise(root):
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
  p=b.new_page(offline=True,viewport={'width':1250,'height':835})
  p.set_default_timeout(22000);errors=[]
  p.on("pageerror",lambda e:errors.append(str(e)))
  p.on("requestfailed",lambda r:errors.append(r.url))
  p.on("request",lambda r:errors.append(r.url) if r.url.startswith("http") else None)
  def check():
   assert p.evaluate("document.documentElement.scrollWidth<=innerWidth+1"),p.url
   assert p.locator('#admFacts .stat').count()==1 and 'undefined' not in p.inner_text('#admFacts')
   assert p.evaluate("W>0 && H>0 && paths.size===regions.length && state.items.length>0 && state.selected")
   assert not errors,errors
  for iso,n in [('JPN',47),('KOR',17),('USA',51),('ISR',6),('PHL',18),('FJI',None),('GBR',None),('GIB',None),('NZL',None),('KIR',None),('CAN',None)]:
   width=390 if iso in ('KOR','FJI','GIB','GBR','CAN') else 1230
   p.set_viewport_size({'width':width,'height':848})
   p.goto(root.resolve().as_uri()+'/districts.html?id='+iso)
   p.wait_for_selector('#admFacts .stat');check()
   if n:
    assert p.input_value('#var')=='official'
    assert p.locator('#place option').count()==n
   if iso=='KOR':
    p.select_option('#stamp','2026');p.select_option('#place','12')
    assert '3,151,534' in p.inner_text('#admFacts')
   if iso=='PHL':
    p.select_option('#place','NIR');assert '4,904,944' in p.inner_text('#admFacts')
   p.click('#sourceDetail');assert p.locator('dialog a').count()>=2
   p.keyboard.press('Escape')
   p.click('#coreZoom');p.click('#zoomRegion');p.click('#fitAll')
   p.click('#more');p.click('#less')
   for v in p.locator('#var option').evaluate_all('xs=>xs.map(x=>x.value)'):
    p.select_option('#var',v)
    if p.locator('#stamp option').count()>1:p.select_option('#stamp',index=0)
    p.select_option('#order','asc');check()
   p.fill('#seekRegion','nonmatching_xyz');p.wait_for_selector('#exportAdm[disabled]')
   p.fill('#seekRegion','');p.wait_for_selector('#exportAdm:enabled')
   with p.expect_download() as out:p.click('#exportAdm')
   with Path(out.value.path()).open(encoding='utf-8-sig',newline='') as f:assert len(list(csv.reader(f)))==p.locator('#place option').count()+1
   p.locator('#regionalTable button').first.click()
   check()
   print(iso,'OK',flush=True)
  result=p.evaluate("""()=>{
    let n=0,d=0,errors=[];
    for(const [iso,rows] of regionGroups){
     const shapes={type:'FeatureCollection',features:rows.map(r=>gp(r))};
     const polys=shapes.features.flatMap(f=>f.geometry.type==='MultiPolygon'?f.geometry.coordinates.map(c=>({type:'Polygon',coordinates:c})):[f.geometry]);
     const center=d3.geoCentroid(polys.sort((a,b)=>d3.geoArea(b)-d3.geoArea(a))[0]);
     const projection=d3.geoAzimuthalEqualArea().rotate([-center[0],-center[1]]).precision(.25).fitExtent([[16,13],[335,316]],shapes);
     const path=d3.geoPath(projection);
     if(!Number.isFinite(projection.scale())||projection.scale()<=0)errors.push(iso);
     for(const f of shapes.features){
      const s=path(f);if(!s||s.includes('NaN')||s.includes('Infinity')||d3.geoArea(f)>2*Math.PI)errors.push(f.properties.uid);
      d++;
     }
     n++;
    }
    return [n,d,errors]
  }""")
  print('D3 projections and paths',result[0:2],result[2][:6])
  assert result[2]==[] and result[0]>=245 and result[1]>4400 and not errors,errors
  b.close()
if __name__=='__main__':exercise(Path(sys.argv[1] if len(sys.argv)>1 else 'atlas'))

