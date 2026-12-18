"""Regression checks for docs/FRONTEND_FIX_PLAN.md. Run against an assembled atlas."""
import os
import argparse
import csv
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from math import isclose
from pathlib import Path
import re
from threading import Thread
from urllib.parse import parse_qsl, urlsplit

from playwright.sync_api import expect, sync_playwright

GDP = 'NY.GDP.MKTP.CD'
BROADBAND = 'IT.NET.BBND.P2'


def query(url):
    return dict(parse_qsl(urlsplit(url).query))


def export(page, button):
    with page.expect_download() as download:
        page.locator(button).click()
    with download.value.path().open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def history(page, base, code, name):
    page.goto(base + f'rankings.html?m={GDP}&y=2021')
    page.fill('#rankSearch', code)
    page.locator('#rankTable tbody a').filter(has_text=name).click()
    expect(page.locator('#countryName')).to_have_text(name)
    failures = []
    for step in ('back', 'forward', 'back', 'reload'):
        if step == 'forward':
            page.go_forward()
            expect(page.locator('#countryName')).to_have_text(name)
            continue
        page.go_back() if step == 'back' else page.reload()
        rows = page.locator('#rankTable tbody tr')
        summary = page.inner_text('#rankSummary')
        records = export(page, '#rankExport')
        search = page.input_value('#rankSearch')
        if not (search == query(page.url).get('q') == code and rows.count() == 1
                and name in rows.inner_text() and '2021' in rows.inner_text()
                and re.search(r'显示\s*1(?!\d)', summary) and len(records) == 1
                and records[0]['代码'] == code and records[0]['国家'] == name
                and records[0]['观测年份'] == '2021'):
            failures.append((step, search, query(page.url), rows.count(), len(records), summary))
    assert not failures, failures


def add(page, code):
    page.fill('#compareSearch input', code)
    page.locator('#compareSearch [role=option]').filter(has_text=code).click()


def check_comparison(page, codes):
    records = export(page, '#exportCompare')
    table = page.locator('#strengthCompareResult tbody tr').all_inner_texts()
    year = page.input_value('#year')
    assert year == query(page.url).get('y') == '2021', (year, table, [r['年份'] for r in records])
    assert len(records) == len(table) == len(codes) and {r['代码'] for r in records} == set(codes), records
    for row in records:
        assert row['年份'] == year and any(row['国家'] in t and year in t for t in table), row
        value = page.evaluate('([id, key]) => obs[id]?.[key]?.[2021] ?? null', [row['代码'], GDP])
        if value is None:
            assert not row['数值'] and any(row['国家'] in t and '暂无数据' in t for t in table), row
        else:
            assert isclose(float(row['数值']), value), row


def compare(page, base, start, change):
    page.goto(base + f'compare.html?ids={start}&m={GDP}')
    page.select_option('#year', '2021')
    codes = start.split(',')
    if change in codes:
        page.click(f'#chosen [data-id="{change}"]')
        codes.remove(change)
    else:
        add(page, change)
        codes.append(change)
    check_comparison(page, codes)
    if change == 'PRK':
        assert re.search(r'(?<!\d)1(?!\d)', page.inner_text('#barNote')), page.inner_text('#barNote')


def compare_empty(page, base):
    page.goto(base + f'compare.html?ids=NZL,AUS,USA&m={GDP}&y=2021')
    page.select_option('#year', '')
    assert '请选择年份' in page.inner_text('#barNote'), page.inner_text('#barNote')
    page.click('#reset')
    assert page.input_value('#compareMetric') == 'SP.POP.TOTL' and page.input_value('#year')
    assert query(page.url)['ids'] == 'JPN,USA,KOR'
    page.goto(base + 'compare.html?ids=USA,ABW&m=ESTAT.COFOG2')
    assert not page.input_value('#year') and '共同' in page.inner_text('#barNote')


def unavailable(page, base):
    page.goto(base + 'rankings.html')
    page.select_option('#strengthYear', '2025')
    page.select_option('#strengthMetric', BROADBAND)
    assert page.input_value('#strengthYear') == query(page.url).get('y') == '2025', page.url
    assert not page.locator('#rankTable tbody a').count()
    summary = page.inner_text('#rankSummary')
    assert '2025' in summary and re.search('无|没有', summary), summary


def cross_page(page, base):
    page.goto(base + f'rankings.html?m={GDP}&y=2021')
    page.fill('#rankSearch', 'DEU')
    page.locator('#rankTable tbody a').click()
    expect(page.locator('#countryName')).to_have_text('德国')
    params = query(page.url)
    assert params.get('m') == GDP and params.get('y') == '2021' and params.get('id') == 'DEU', params
    assert '2021' in page.locator('.headline-metrics article').filter(has_text='名义GDP').inner_text()
    page.locator('#profileNav a[href*="compare.html"]').click()
    page.locator('#compareMetric option').first.wait_for(state='attached')
    assert page.input_value('#compareMetric') == GDP and page.input_value('#year') == '2021', page.url
    assert 'DEU' in query(page.url)['ids'].split(',')
    page.go_back()
    page.locator('#domain-1 header a[href*="rankings.html"]').click()
    params = query(page.url)
    assert params.get('focus') == 'DEU' and params.get('m') == GDP and params.get('y') == '2021', params
    page.wait_for_function("document.querySelectorAll('#rankTable tbody tr').length > 100")


def domain_links(page, base):
    page.goto(base + 'profile.html?id=PRK')
    links = page.locator('.strength-domain header a[href*="rankings.html"]').evaluate_all(
        '(links) => links.map(a => new URL(a.href).searchParams.get("m"))')
    assert len(links) == 8, links
    has_gdp = page.evaluate("!!strengthPoint('PRK', 'NY.GDP.MKTP.CD', 'latest')")
    if has_gdp:
        assert links[1] == GDP, links
    else:
        assert page.evaluate("k => !!strengthPoint('PRK', k, 'latest')", links[1]), links
    domains = page.evaluate('keys => keys.map(k => strength.metrics[k]?.domain)', links)
    assert domains == list(range(8)), domains


def entity(page, base, code, name=None):
    page.goto(base + 'profile.html' + ('?id=' + code if code else ''))
    if name:
        expect(page.locator('#countryName')).to_have_text(name), page.inner_text('#countryName')
        if code:
            assert query(page.url).get('id') == code.upper(), page.url
    else:
        error = page.locator('#entityError')
        assert error.is_visible() and '未收录' in error.inner_text(), page.title()
        assert '日本' not in page.title() and not page.locator('.headline-metrics:visible').count()
        assert page.locator('input[type=search]:visible, [role=combobox]:visible').count()


def gap(page, base):
    page.goto(base + 'profile.html?id=NAM')
    series = page.evaluate("strengthSeries('NAM','SE.XPD.TOTL.GD.ZS')")
    assert [int(y) for y, _ in series] == [2021, 2022, 2023, 2024] and series[2][1] is None, series
    dots, paths = page.evaluate('''series => {
        const root = document.createElement('div');
        root.innerHTML = chart(series, {annual:true, unit:'%'});
        return [Array.from(root.querySelectorAll('circle'), d => Number(d.getAttribute('cx'))),
                Array.from(root.querySelectorAll('path'), p => p.getAttribute('d'))];
    }''', series)
    assert len(dots) == 3 and isclose(dots[2]-dots[1], 2*(dots[1]-dots[0]), abs_tol=.1), dots
    assert sum(d.count('L') for d in paths) == 1, paths


def precision(page, base):
    page.goto(base + 'profile.html?id=BRA')
    figure = page.locator('#domain-6 figure').filter(has_text='耕地')
    text = figure.inner_text()
    assert re.search(r'(?:[-−]|下降|减少|降低)\s*(?:约)?\s*0\.00(?:3|29|287)\d*\s*个百分点', text), text
    fraction = figure.locator('svg').evaluate('''svg => {
        const dots = svg.querySelectorAll('circle');
        return Math.abs(dots[0].cy.baseVal.value - dots[dots.length-1].cy.baseVal.value) / svg.viewBox.baseVal.height;
    }''')
    assert fraction < .25, fraction


def chart_edges(page, base):
    page.goto(base + 'profile.html?id=JPN')
    for values in ([[2021, 0]], [[2021, -2], [2022, 0], [2023, 3]], [[2021, 8], [2022, 8]],
                   [['Jan', 0], ['Mar', 3]], [['A', -1], ['B', None], ['C', 1]]):
        html = page.evaluate('values => chart(values,{annual:typeof values[0][0] === "number"})', values)
        assert 'NaN' not in html and 'Infinity' not in html and html.count('<circle') == sum(
            v is not None for _, v in values), html[:300]


def regions(page, base):
    page.set_viewport_size({'width': 320, 'height': 800})
    page.goto(base + 'regions.html')
    page.locator('#statField').wait_for(state='attached')
    for width in (320, 390, 768, 1024, 1440):
        page.set_viewport_size({'width': width, 'height': 800})
        scroll = page.evaluate('document.documentElement.scrollWidth')
        assert scroll <= width + 1, (width, scroll)


def mobile(page, base):
    page.set_viewport_size({'width': 390, 'height': 844})
    page.goto(base + 'profile.html?id=JPN')
    jump = page.locator('select#countryJump')
    assert jump.is_visible(), 'missing mobile chapter selector'
    options = jump.locator('option').all_text_contents()
    assert len(options) >= 10, options
    jump.select_option(label=next(name for name in options if '基础设施' in name))
    page.wait_for_function('''() => {
        const h = document.querySelector('#domain-7 h3'), rect = h.getBoundingClientRect();
        return location.hash === '#domain-7' && rect.top >= 0 && rect.bottom <= innerHeight &&
            h.contains(document.elementFromPoint(rect.left + 3, rect.top + rect.height/2));
    }''')


def compact(page, base):
    page.goto(base + 'profile.html?id=ALA')
    assert '奥兰' in page.inner_text('#countryName')
    visible = page.locator('.strength-domain tbody tr:visible').count()
    assert visible == 0, f'{visible} empty metric rows visible'
    assert re.search('暂无|未收录|无观测|没有|尚无|0\\s*/', page.inner_text('body'))
    assert page.locator('a[href*="directory.html"]:visible, a[href*="index.html"]:visible').count()


CASES = {
    'history DEU': partial(history, code='DEU', name='德国'),
    'history NZL': partial(history, code='NZL', name='新西兰'),
    'compare add': partial(compare, start='NZL,AUS', change='USA'),
    'compare remove': partial(compare, start='NZL,AUS,USA,JPN,DEU,FRA,GBR,KOR', change='KOR'),
    'compare missing': partial(compare, start='NZL,AUS,USA', change='PRK'),
    'compare empty/reset': compare_empty,
    '2025 broadband': unavailable,
    'cross-page GDP': cross_page,
    'PRK domains': domain_links,
    'default JPN': partial(entity, code='', name='日本'),
    'lowercase usa': partial(entity, code='usa', name='美国'),
    'unknown ZZZ': partial(entity, code='ZZZ'),
    'unknown HKG': partial(entity, code='HKG'),
    'NAM missing year': gap,
    'BRA precision': precision,
    'chart boundaries': chart_edges,
    'regions widths': regions,
    'mobile jump': mobile,
    'ALA compact': compact,
}


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def run(root, engine='chromium'):
    root = Path(root).resolve()
    if not (root / 'profile.html').is_file():
        raise FileNotFoundError(root / 'profile.html')
    failed = 0
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(root))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            executable = os.getenv('MAP_BROWSER_EXECUTABLE') if engine == 'chromium' else None
            with sync_playwright() as pw, getattr(pw, engine).launch(executable_path=executable or None) as browser:
                for offline, base in [(True, root.as_uri() + '/'), (False, f'http://127.0.0.1:{server.server_port}/')]:
                    with browser.new_context(offline=offline, accept_downloads=True) as context:
                        context.set_default_timeout(5000)
                        context.set_default_navigation_timeout(20000)
                        for name, case in CASES.items():
                            errors = []
                            with context.new_page() as page:
                                page.on('pageerror', lambda exc: errors.append(str(exc)))
                                try:
                                    case(page, base)
                                except Exception as exc:
                                    errors.append(f'{type(exc).__name__}: {exc}'[:800])
                            failed += bool(errors)
                            print(engine, urlsplit(base).scheme, name, 'FAIL' if errors else 'PASS', *errors, flush=True)
        finally:
            server.shutdown()
            thread.join()
    print(f'{failed}/{len(CASES)*2} failed')
    return int(bool(failed))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', default='work/frontend-redesign-v2')
    parser.add_argument('--engine', choices=('chromium', 'firefox', 'webkit'), default='chromium')
    args = parser.parse_args()
    raise SystemExit(run(args.root, args.engine))

