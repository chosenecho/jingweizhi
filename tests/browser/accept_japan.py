"""Browser checks of the real built site. No online requests are allowed for file://."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import os
import sys,tempfile
def exercise(page,url):
 p=page;p.set_default_timeout(12000)
 def go(name):
  p.goto(url+name,wait_until='load')
 def overflow():
  return p.evaluate('document.documentElement.scrollWidth-innerWidth')
 def ready():p.wait_for_selector('#jpStage[aria-busy="false"]')
 go('japan.html')
 assert p.locator('#jpMini path').count()==47
 assert p.locator('#subjects button').count()==16
 assert p.locator('#caseList article').count()==9
 assert p.locator('#mGroup option').count()==8
 assert p.locator('#mTable tbody tr').count()==69
 tested=0
 for i in range(8):
  p.select_option('#mGroup',index=i)
  for j in range(p.locator('#mIndicator option').count()):
   p.select_option('#mIndicator',index=j)
   assert p.locator('#mTable tbody tr').count()==p.locator('#monthPlot circle').count()>0
   assert not any(k in p.inner_text('#month') for k in ('undefined','Infinity','NaN'))
   tested+=1
 assert tested==144
 p.select_option('#mGroup','国内航运')
 p.select_option('#mIndicator','e3_7G')
 p.select_option('#mYear','2023')
 assert p.locator('#mTable tbody tr').count()==12
 p.click('#mTable [data-release="2023-11"]')
 assert 'PDF 第 8 页' in p.inner_text('dialog') and '13,052,798' in p.inner_text('dialog')
 p.keyboard.press('Escape')
 p.select_option('#mGroup','公路运输')
 p.select_option('#mIndicator','e1_0C1')
 p.select_option('#mYear','2026')
 p.click('#mTable [data-release="2026-05"]')
 assert '18,169,000' in p.inner_text('dialog') and '18,169 百万' in p.inner_text('dialog')
 p.keyboard.press('Escape')
 with p.expect_download() as dl:p.click('#mExport')
 text=Path(dl.value.path()).read_text(encoding='utf-8-sig')
 assert '2026-05' in text and '18169000' in text and '换算倍数' in text
 print('JPN monthly indicators, source cells and export OK',tested,flush=True)
 for k,q in [('sector','industryChart'),('commodity','foodChart')]:
  opts=p.locator('#'+k+' option')
  assert opts.count()>=13
  for j in range(opts.count()):
   p.select_option('#'+k,index=j)
   assert p.locator('#'+q+' svg').count()==1 or '没有' in p.inner_text('#'+q),(k,j)
 for k,q in [('industryMetric','industryChart'),('foodMetric','foodChart')]:
  for j in range(p.locator('#'+k+' option').count()):
   p.select_option('#'+k,index=j)
   assert not any(word in p.inner_text('#'+q) for word in ('NaN','undefined','Infinity'))
 assert p.evaluate('jpSeries.length>=562 && Number(document.querySelector("#jpStats .stat").textContent)===jpSeries.length')
 for i in range(1,16):
  p.locator(f'[data-topic="{i}"]').click()
  assert p.locator(f'#d{i} [data-trace]').count()>0,i
  assert p.locator(f'#d{i} svg.chart').count()==1,i
 p.fill('#seriesQuery','铁路客运量')
 p.wait_for_selector('#d3')
 p.locator('#d3 [data-proof][data-year="2024"]').first.click()
 assert '23,375.079' in p.inner_text('dialog') and '对照版' in p.inner_text('dialog')
 p.keyboard.press('Escape');p.check('#fiveFilter')
 with p.expect_download() as dl:p.click('#studyExport')
 assert '铁路客运量' in Path(dl.value.path()).read_text(encoding='utf-8-sig')
 p.select_option('#pref','JP-05')
 assert '40%' in p.inner_text('#prefFacts')
 p.select_option('#nature','湖泊');assert '琵琶湖' in p.inner_text('#natTable')
 p.select_option('#notoPick','homes');assert '10,313' in p.inner_text('#notoPlot')
 p.set_viewport_size({'width':390,'height':844});assert overflow()<=1
 p.locator('#month').scroll_into_view_if_needed()
 p.select_option('#mGroup','国内航运');p.select_option('#mIndicator','e3_7G');p.select_option('#mYear','2023')
 assert overflow()<=1 and p.locator('#mTable tbody tr').count()==12
 assert p.locator('#monthPlot svg').bounding_box()['width']<=390
 p.click('#mTable [data-release="2023-11"]')
 assert 'PDF 第 8 页' in p.inner_text('dialog') and overflow()<=1
 p.keyboard.press('Escape')
 with p.expect_download() as dl:p.click('#mExport')
 assert '2023-11' in Path(dl.value.path()).read_text(encoding='utf-8-sig')
 print('JPN monthly mobile interaction and export OK',flush=True)
 p.click('#menu');assert p.locator('#mainNav').is_visible()
 print('JPN study OK',flush=True)
 p.set_viewport_size({'width':1350,'height':850})
 go('regions.html');ready()
 assert p.locator('#prefPick option').count()==47
 p.locator('[data-island="13421"]').click()
 assert '小笠原村' in p.inner_text('#mapFacts')
 p.fill('#placeQuery','13101');p.press('#placeQuery','Enter')
 p.wait_for_function("document.getElementById('cityPick').value==='13101'")
 assert '千代田区' in p.inner_text('#mapFacts')
 p.fill('#placeQuery','旧：函館市');p.press('#placeQuery','Enter')
 p.wait_for_function("document.getElementById('cityPick').value==='01202'")
 for layer in ['topojp','slopejp','landjp','popjp','density','change_pct']:
  p.select_option('#baseLayer',layer);ready()
  assert p.locator('#mapWait').is_hidden(),(layer,p.inner_text('#mapWait'))
 p.check('#showHighway');p.check('#showWater');p.check('#showQuakes');p.select_option('#quakeYear','2024');ready()
 assert '63 条' in p.inner_text('#overlayText'),p.inner_text('#overlayText')
 p.check('#showStop')
 for y in range(2021,2026):
  p.select_option('#railYear',str(y));ready()
  assert p.locator('#mapWait').is_hidden()
  assert p.evaluate("y => trains[y].stations.length",y)>=10220
 p.fill('#placeQuery','東京駅');p.press('#placeQuery','Enter')
 p.wait_for_function("document.getElementById('stopInfo').textContent.includes('東京')")
 p.select_option('#statLevel','pref')
 assert p.locator('#statField option').count()==406
 p.select_option('#statLevel','city')
 assert p.locator('#statField option').count()==89
 p.check('#onlyPref')
 assert '23 /' not in p.inner_text('#localCount') or p.input_value('#prefPick')=='JP-13'
 with p.expect_download() as dl:p.click('#localExport')
 assert len(Path(dl.value.path()).read_text(encoding='utf-8-sig').splitlines())>1
 p.set_viewport_size({'width':390,'height':844});assert overflow()<=1
 p.click('#resetView')
 p.click('#zoomin');p.click('#zoomout');p.locator('#jpCanvas').press('Home')
 print('JPN GIS OK',flush=True)
 for tab,n in [('rail',597),('roads',47),('motor',47),('goods',41),('ports',602),('airports',82),('trade',None),('monthly',10)]:
  go('flows.html?tab='+tab)
  assert p.locator('#rows [data-item]').count()>0,tab
  if n:assert f'{n} 条' in p.inner_text('#totalRows'),(tab,p.inner_text('#totalRows'))
  p.locator('#rows [data-item]').first.click()
  assert p.locator('dialog .table').is_visible()
  p.keyboard.press('Escape')
  if tab=='trade':
   for m in ['世界','美国','韩国']:
    p.select_option('#flowMode',m);assert p.locator('#rows [data-item]').count()==9
  if tab=='rail':
   p.select_option('#flowYear','2021');assert '第一期' in p.inner_text('#extra')
  if tab=='airports':
   p.fill('#flowSearch','羽田');p.wait_for_function("document.querySelectorAll('#rows [data-item]').length===1")
  with p.expect_download() as dl:p.click('#flowExport')
  assert Path(dl.value.path()).stat().st_size>90
  assert overflow()<=1,(tab,overflow())
 print('JPN flows OK',flush=True)
if __name__=='__main__':
 path=Path(sys.argv[1] if len(sys.argv)>1 else 'atlas')
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None)
  ctx=browser.new_context(offline=True,viewport={'width':1340,'height':868})
  p=ctx.new_page();errors=[]
  p.on("pageerror",lambda e:errors.append(str(e)))
  p.on('requestfailed',lambda r:errors.append(r.url[:100]))
  p.on('request',lambda r:errors.append(r.url[:100]) if r.url.startswith('http') else None)
  try:exercise(p,path.resolve().as_uri()+'/')
  finally:
   print('unexpected requests or JS errors',errors)
   if errors:raise AssertionError(errors)
  browser.close()

