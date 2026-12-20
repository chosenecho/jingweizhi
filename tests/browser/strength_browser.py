"""Browser acceptance for the eight-domain browsing workflow, offline and HTTP."""
from pathlib import Path
import csv
import json
from urllib.parse import parse_qs, urlencode, urlsplit
import os
import argparse,threading
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import expect, sync_playwright
from src.jingweizhi.pipeline.verify import parse_js as parse

def download_rows(page, selector):
    with page.expect_download() as download:
        page.click(selector)
    with download.value.path().open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def check_research_path(page, base, world):
    query = urlencode(dict(country='CAN', layers='双边货物贸易'))
    page.goto(base + 'world.html?' + query)
    page.locator('#facilityResults button').filter(has_text='各方出口至').click()
    details = page.locator('#facilityDetails')
    expect(details).to_contain_text('topic:exports:CAN')
    details.locator('[data-view="profile"]').click()
    expect(page.locator('#countryName')).to_have_text('加拿大')
    expect(page.locator('[data-map-object="topic:exports:CAN"]')).to_be_visible(timeout=30000)
    page.locator('#profileNav a[href*="compare.html"]').click()

    metric, year = 'NY.GDP.MKTP.CD', '2021'
    meta = world['metrics'][metric]
    page.select_option('#compareMetric', metric)
    page.select_option('#year', year)
    expect(page.locator('#barNote')).to_contain_text('所选有效样本 2 / 2')
    page.click('#strengthCompareResult button[data-id="CAN"]')
    dialog = page.locator('dialog')
    expect(dialog).to_contain_text(metric)
    expect(dialog).to_contain_text(meta['unit'])
    expect(dialog).to_contain_text(meta['source'])
    dialog.locator('summary').click()
    expect(dialog.locator('code')).to_have_text(meta['sha'])
    assert meta['url'] in dialog.locator('a').evaluate_all('links => links.map(a => a.href)')
    page.keyboard.press('Escape')
    rows = download_rows(page, '#exportCompare')
    assert [r['代码'] for r in rows] == ['CAN', 'USA']
    for r in rows:
        assert (r['指标代码'], r['年份'], r['单位'], r['来源']) == (metric, year, meta['unit'], meta['url'])
        assert float(r['数值']) == world['obs'][r['代码']][metric][year]
    url = page.input_value('#compareUrl')
    assert url == page.locator('#compareLink').evaluate('link => link.href')
    params = parse_qs(urlsplit(url).query)
    assert (params['ids'], params['m'], params['y']) == (['CAN,USA'], [metric], [year])
    # Keep the host clipboard untouched while testing the permission fallback.
    page.evaluate("Object.defineProperty(navigator, 'clipboard', {value: undefined})")
    page.click('#copyCompare')
    expect(page.locator('#copyStatus')).to_contain_text('手动复制')
    assert page.locator('#compareUrl').evaluate(
        'e => e === document.activeElement && e.selectionStart === 0 && e.selectionEnd === e.value.length')
    # Switch domains without silently changing years or reusing the GDP unit.
    network = 'IT.NET.USER.ZS'
    page.select_option('#compareMetric', network)
    network_rows = download_rows(page, '#exportCompare')
    assert [r['代码'] for r in network_rows] == ['CAN', 'USA']
    for r in network_rows:
        assert (r['指标代码'], r['年份'], r['单位']) == (network, year, '%')
        assert float(r['数值']) == world['obs'][r['代码']][network][year]
    # A new tab has no previous comparison state to fall back on.
    reopened = page.context.new_page()
    try:
        reopened.goto(url)
        expect(reopened.locator('#compareMetric')).to_have_value(metric)
        expect(reopened.locator('#year')).to_have_value(year)
        assert download_rows(reopened, '#exportCompare') == rows
    finally:
        reopened.close()


def valid_entities(world, strength, keys, year):
    # Compute from raw observations and explicit exclusions, independently of UI rankings.
    return {iso for iso in world['ent'] if all(
        world['obs'].get(iso, {}).get(key, {}).get(year) is not None
        and not strength['metrics'][key]['excluded'].get(iso, {}).get(year)
        for key in keys)}


def check_point_eligibility(page, base, world, strength):
    for key, entity, year, eligible in [
        ('SP.DYN.TFRT.IN', 'PLW', '2024', True),
        ('IT.NET.USER.ZS', 'SOM', '2022', True),
        ('EG.ELC.ACCS.ZS', 'IND', '2024', False),
    ]:
        valid = valid_entities(world, strength, [key], year)
        assert (entity in valid) == eligible and 'USA' in valid
        sample = len(valid)
        page.goto(base + f'compare.html?ids={entity},USA&m={key}&y={year}')
        expect(page.locator('#barNote')).to_contain_text(f'{sample} / {len(world["ent"])}')
        note = world['flags'][entity][key][year]
        expect(page.locator('#strengthCompareResult tbody tr').first).to_contain_text(note)
        row, other = download_rows(page, '#exportCompare')
        assert row['代码'] == entity and other['代码'] == 'USA'
        assert row['状态与脚注'] == note and int(row['所选有效样本']) == 1 + eligible
        assert int(row['全体有效样本']) == sample
        if eligible:
            assert float(row['数值']) == world['obs'][entity][key][year] and not row['排除原因']
        else:
            assert row['状态'] == '按口径排除' and row['排除原因'] and not row['数值']
        page.locator('#mainNav a[href^="rankings.html"]').click()
        expect(page.locator('#strengthYear')).to_have_value(year)
        expect(page.locator('#rankTable button[data-id="' + entity + '"]')).to_have_count(int(eligible))
        ranking = download_rows(page, '#rankExport')
        entry, = [r for r in ranking if r['代码'] == entity]
        assert bool(entry['排名']) == eligible
        for field in ['数值', '状态与脚注', '排除原因', '单位', '指标代码']:
            assert row[field] == entry[field], field
        count = sum(bool(r['排名']) for r in ranking)
        assert {r['代码'] for r in ranking if r['排名']} == valid.intersection(strength['countries'])
        assert count == int(entry['有效国家样本']) == page.locator('#rankTable tbody tr').count()
        expect(page.locator('#rankSummary')).to_contain_text(f"{count} / {entry['排名国家总数']}")
    page.goto(base + 'compare.html?ids=MLT,AIA&m=AG.PRD.CREL.MT&y=2021')
    zero, missing = download_rows(page, '#exportCompare')
    assert zero['数值'] == '0' and zero['所选有效样本'] == '1'
    assert not missing['数值'] and missing['状态'] == '缺测'
    page.goto(base + 'compare.html?ids=MLT,AIA&m=AG.PRD.CREL.MT&y=1900')
    unavailable = download_rows(page, '#exportCompare')
    assert len(unavailable) == 2 and all(not r['数值'] and r['状态'] == '该年无值' for r in unavailable)


def check_joint_comparison(page, base):
    gdp, internet = 'NY.GDP.MKTP.CD', 'IT.NET.USER.ZS'
    wdi, uis = 'GB.XPD.RSDV.GD.ZS', 'UIS.EXPGDP.TOT'
    start = base + f'compare.html?ids=CAN,USA&m={gdp}&y=2024'
    page.goto(start)
    for metric in (internet, wdi):
        page.select_option('#jointMetric', metric)
        page.click('#jointAdd')
    summary = page.locator('#jointSummary')
    expect(summary).to_contain_text('所选共同样本 2 / 2')
    expect(summary).to_contain_text('国家总体共同样本 103 / 194')
    initial = download_rows(page, '#jointExport')
    assert len(initial) == 6 and initial[-1]['指标代码'] == wdi
    assert initial[-1]['共同样本'] == '是' and initial[-1]['数值']
    page.click('#jointUisExample')
    expect(summary).to_contain_text('所选共同样本 2 / 2')
    expect(summary).to_contain_text('国家总体共同样本 103 / 194')
    rows = download_rows(page, '#jointExport')
    assert [(r['代码'], r['指标代码']) for r in rows] == [
        (iso, key) for iso in ['CAN', 'USA'] for key in [gdp, internet, uis]]
    assert all(r['共同样本'] == '是' and r['年份'] == '2024' for r in rows)
    assert rows[-1]['数值'] == '3.44486' and 'Methodology' in rows[-1]['状态与脚注']
    assert 'UNESCO Institute for Statistics' in rows[-1]['来源机构']
    assert rows[-1]['许可'] == 'CC BY-SA 4.0'
    cell = page.locator(f'#jointResult [data-id="USA"][data-key="{uis}"]')
    cell.locator('..').locator('summary').click()
    expect(cell.locator('..')).to_contain_text('Methodology')
    cell.click()
    expect(page.locator('dialog')).to_contain_text(uis)
    expect(page.locator('dialog a', has_text='UIS 使用条款')).to_have_attribute(
        'href', 'https://databrowser.uis.unesco.org/terms-and-conditions')
    expect(page.locator('dialog code')).to_have_text(rows[-1]['来源SHA256'])
    page.keyboard.press('Escape')
    url = page.input_value('#compareUrl')
    assert parse_qs(urlsplit(url).query)['joint'] == [internet + ',' + uis]
    page.click('#jointExample')
    assert download_rows(page, '#jointExport') == initial
    page.goto(url)
    page.reload()
    assert download_rows(page, '#jointExport') == rows
    page.set_viewport_size({'width': 360, 'height': 800})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    assert page.locator('#jointResult button').evaluate_all(
        "buttons => buttons.every(b => getComputedStyle(b).whiteSpace === 'nowrap' && b.scrollWidth <= b.clientWidth + 1)")
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.locator('#jointChosen button').first.click()
    assert len(download_rows(page, '#jointExport')) == 4
    page.select_option('#year', '')
    expect(page.locator('#jointExport')).to_be_disabled()
    page.click('#reset')
    expect(page.locator('#jointChosen button')).to_have_count(0)
    for bad in ('constructor', gdp, f'{internet},{internet}'):
        page.goto(start + '&joint=' + bad)
        expect(page.locator('#jointExport')).to_be_disabled()
        expect(page.locator('#jointResult tbody tr')).to_have_count(0)
        assert parse_qs(urlsplit(page.input_value('#compareUrl')).query)['joint'] == [bad]
    # A pair that still has a 2025 internet gap exercises the recent-common-year action.
    page.goto(base + f'compare.html?ids=AUT,USA&m={gdp}&y=2025')
    for metric in (internet, wdi):
        page.select_option('#jointMetric', metric)
        page.click('#jointAdd')
    expect(summary).to_contain_text('所选共同样本 1 / 2')
    expect(summary).to_contain_text('国家总体共同样本 9 / 194')
    assert download_rows(page, '#jointExport')[-1]['共同样本'] == '否'
    page.click('#jointRecent')
    expect(page.locator('#year')).to_have_value('2024')
    expect(summary).to_contain_text('所选共同样本 2 / 2')
    expect(summary).to_contain_text('国家总体共同样本 103 / 194')


def check_studies(page, base):
    def backup():
        with page.expect_download() as download:
            page.click('#studyExport')
        return json.loads(download.value.path().read_bytes())

    def restore(data):
        page.locator('#studyImport').set_input_files({
            'name': 'research.json', 'mimeType': 'application/json',
            'buffer': json.dumps(data, ensure_ascii=False).encode(),
        })
        page.wait_for_function("!document.querySelector('#studyImport').disabled")

    gdp, net, uis = 'NY.GDP.MKTP.CD', 'IT.NET.USER.ZS', 'UIS.EXPGDP.TOT'
    url = base + f'compare.html?ids=USA,CAN&m={gdp}&joint={net},{uis}&y=2024'
    page.goto(url)
    studies = page.locator('#studyList [data-study-id]')
    expect(studies).to_have_count(0)
    years = page.locator('#jointYears')
    expect(years.locator('button')).to_have_count(5)
    expect(years.locator('[data-year="2024"]')).to_contain_text('103 / 194')
    expect(years.locator('small')).to_contain_text('2024')
    years.locator('[data-year="2023"]').click()
    expect(page.locator('#year')).to_have_value('2023')
    expect(page.locator('#jointSummary')).to_contain_text('102 / 194')
    page.fill('#studyName', '研发与互联网')
    note = '核对原始脚注\n<mark>待复查</mark>'
    page.fill('#studyNotes', note)
    page.click('#studySave')
    expect(studies).to_have_count(1)
    page.reload()
    expect(studies).to_have_count(1)
    expect(studies.locator('mark')).to_have_count(0)
    page.click('#reset')
    expect(years).to_be_hidden()
    studies.locator('[data-action="edit"]').click()
    expect(page.locator('#studyNotes')).to_have_value(note)
    expect(page.locator('#year')).to_have_value('2023')
    years.locator('[data-year="2024"]').click()
    page.fill('#studyName', '2024 年研发与互联网')
    page.click('#studyUpdate')
    expect(studies).to_have_count(1)
    original = backup()
    item, = original['studies']
    assert original['version'] == 1 and item['ids'] == ['USA', 'CAN']
    assert item['metrics'] == [gdp, net, uis] and item['year'] == '2024'
    assert item['notes'] == note and item['name'] == '2024 年研发与互联网'
    assert [s['key'] for s in item['sources']] == item['metrics']
    assert all(len(s['sha']) == 64 and s['release'] for s in item['sources'])
    assert 'file:' not in json.dumps(original) and '127.0.0.1' not in json.dumps(original)
    studies.locator('[data-action="copy"]').click()
    expect(studies).to_have_count(2)
    page.once('dialog', lambda dialog: dialog.dismiss())
    studies.last.locator('[data-action="delete"]').click()
    expect(studies).to_have_count(2)
    page.once('dialog', lambda dialog: dialog.accept())
    studies.last.locator('[data-action="delete"]').click()
    expect(studies).to_have_count(1)
    restore({'version': 1, 'studies': [dict(item, name='不应覆盖')]})
    assert backup() == original
    restore({'version': 1, 'studies': [dict(item, id='another'), dict(item, id='bad', ids=['XXX'])]})
    expect(page.locator('#studyStatus')).to_contain_text('失败')
    assert backup() == original
    page.once('dialog', lambda dialog: dialog.accept())
    studies.locator('[data-action="delete"]').click()
    expect(studies).to_have_count(0)
    page.reload()
    restore(original)
    expect(studies).to_have_count(1)
    studies.locator('[data-action="open"]').click()
    assert backup() == original
    assert len(download_rows(page, '#jointExport')) == 6
    changed = dict(item, id='previous', sources=[dict(item['sources'][0], sha='0' * 64), *item['sources'][1:]])
    restore({'version': 1, 'studies': [changed]})
    expect(studies).to_have_count(2)
    studies.last.locator('[data-action="open"]').click()
    expect(page.locator('#studyWarning')).to_contain_text('0' * 64)
    page.once('dialog', lambda dialog: dialog.dismiss())
    page.click('#studyUpdate')
    assert backup()['studies'][-1] == changed
    page.set_viewport_size({'width': 360, 'height': 800})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    page.set_viewport_size({'width': 1280, 'height': 900})
    page.goto(base + f'compare.html?ids=USA&m={gdp}&y=')
    expect(page.locator('#studySave')).to_be_disabled()
    page.goto(url + '&joint=constructor')
    expect(page.locator('#studySave')).to_be_disabled()


def check_cohort(page, base, world, strength):
    gdp, net, rd = 'NY.GDP.MKTP.CD', 'IT.NET.USER.ZS', 'GB.XPD.RSDV.GD.ZS'
    url = base + f'compare.html?ids=CAN,MEX&m={gdp}&joint={net},{rd}&y=2024'
    page.goto(url)
    panel = page.locator('#cohortPanel')
    expect(panel).to_be_visible()
    expect(page.locator('#cohortEnable')).to_have_attribute('aria-pressed', 'false')
    page.select_option('#cohortFocus', rd)
    link = page.input_value('#compareUrl')
    assert parse_qs(urlsplit(link).query)['panel'] == ['2021-2024']
    page.goto(link)
    expect(page.locator('#cohortFocus')).to_have_value(rd)
    countries = set(strength['countries'])
    assert len(countries) == 194
    annual = {str(y): countries & valid_entities(world, strength, [gdp, net, rd], str(y))
              for y in range(2021, 2026)}
    for end in ('2024', '2025'):
        if end == '2025':
            page.select_option('#cohortEnd', end)
        years = [year for year in annual if year <= end]
        fixed = set.intersection(*(annual[y] for y in years))
        assert fixed and fixed != annual['2024']
        expect(page.locator('#cohortMembers li')).to_have_count(len(fixed))
        means = page.locator('#cohortTable [data-value]').evaluate_all(
            'cells=>cells.map(c=>Number(c.dataset.value))')
        expected = [sum(world['obs'][iso][rd][y] for iso in group) / len(group)
                    for y in years for group in (annual[y], fixed)]
        assert len(means) == len(expected) and all(abs(a-b) < 1e-10 for a,b in zip(means, expected))
        rows = download_rows(page, '#cohortExport')
        assert len(rows) == len(countries) * len(years)
        assert {(r['ISO'], r['年份']) for r in rows} == {(i, y) for i in countries for y in years}
        for y in years:
            subset = [r for r in rows if r['年份'] == y]
            assert {r['ISO'] for r in subset if r['全期固定'] == '是'} == fixed
            previous = annual.get(str(int(y)-1), annual[y])
            assert {r['ISO'] for r in subset if r['新增退出'] == '退出'} == previous - annual[y]
            assert {r['ISO'] for r in subset if r['新增退出'] == '新增'} == annual[y] - previous
        if end == '2024':
            data = rows
            page.fill('#studyName', '全期研发样本')
            page.click('#studySave')
    assert annual['2024'] - annual['2025']
    # Electricity access has no 2025 observations, so the fixed cohort must be empty.
    page.select_option('#jointMetric', 'EG.ELC.ACCS.ZS')
    page.click('#jointAdd')
    expect(page.locator('#cohortMembers li')).to_have_count(0)
    assert page.locator('#cohortTable [data-value=""]').count() == 6
    page.click('#reset')
    expect(panel).to_be_hidden()
    page.locator('#studyList [data-study-id]').filter(has_text='全期研发样本').locator('[data-action=open]').click()
    expect(page.locator('#cohortEnd')).to_have_value('2024')
    assert download_rows(page, '#cohortExport') == data
    page.set_viewport_size({'width': 360, 'height': 800})
    page.click('#cohortChanges details[data-year="2024"] summary')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    page.set_viewport_size({'width': 1280, 'height': 900})
    for bad in ('panel=2024-2021', 'panel=2021-2024&focus=unknown', 'panel=2021-2023&panel=2022-2024'):
        page.goto(url + '&' + bad)
        assert 'panel' not in parse_qs(urlsplit(page.input_value('#compareUrl')).query)


def check_uis_review(page, base):
    uis, water = 'UIS.EXPGDP.TOT', 'SH.H2O.SMDW.ZS'
    url = base + 'compare.html?ids=ARM,CAN&m=NY.GDP.MKTP.CD&y=2024&panel=2021-2024&focus=' + uis
    url += '&joint=IT.NET.USER.ZS,' + uis
    shared = url + ',' + water
    page.goto(shared)
    coverage = page.locator('#uisChoices [value=coverage]')
    coverage.check()
    expect(page.locator('#uisSummary')).to_contain_text('变化方向相反')
    expect(page.locator('#uisRemoved > li')).to_have_count(15)
    link = page.input_value('#compareUrl')
    assert parse_qs(urlsplit(link).query)['uisDrop'] == ['coverage']
    page.goto(link)
    expect(coverage).to_be_checked()
    data = download_rows(page, '#cohortExport')
    assert len(data) == 776
    assert sum(r['全期固定'] == '是' for r in data) == 85 * 4
    assert sum(r['筛选后固定组'] == '是' for r in data) == 70 * 4
    assert {r['ISO'] for r in data if '覆盖不足' in r['全期脚注排除原因']} == {
        'ARM', 'GEO', 'KGZ', 'SRB', 'UKR', 'TTO', 'AND', 'COG', 'TGO', 'LSO',
        'GTM', 'PRY', 'KWT', 'DZA', 'BTN'}
    assert all(r['UIS全期排除条件'] == '覆盖不足' for r in data)
    page.fill('#studyName', '覆盖不足对照')
    page.click('#studySave')
    with page.expect_download() as backup:
        page.click('#studyExport')
    saved = json.loads(backup.value.path().read_bytes())
    assert saved['version'] == 3 and saved['studies'][-1]['uisDrop'] == 'coverage'
    page.locator('#uisChoices [value=break]').check()
    page.locator('#uisChoices [value=provisional]').check()
    expect(page.locator('#uisRemoved > li')).to_have_count(31)
    page.locator('#studyList [data-study-id]').filter(has_text='覆盖不足对照').locator('[data-action=open]').click()
    assert download_rows(page, '#cohortExport') == data
    page.select_option('#cohortEnd', '2025')
    expect(page.locator('#uisSummary')).to_contain_text('无法比较均值')
    page.goto(url + '&uisDrop=coverage')
    expect(page.locator('#uisSummary')).to_contain_text('固定组 102 国，排除 18 国，筛选后保留 84 国')
    page.set_viewport_size({'width': 360, 'height': 800})
    page.click('#uisDetails summary')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    page.set_viewport_size({'width': 1280, 'height': 900})
    for bad in ('unknown', 'coverage,coverage', 'coverage&uisDrop=break'):
        page.goto(shared + '&uisDrop=' + bad)
        expect(page.locator('#cohortHint')).to_contain_text('未执行筛选')
        assert 'uisDrop' not in page.input_value('#compareUrl')
    page.goto(shared.replace(uis + ',' + water, water).replace('focus=' + uis, 'focus=' + water) + '&uisDrop=coverage')
    expect(page.locator('#uisReview')).to_be_hidden()
    assert 'uisDrop' not in page.input_value('#compareUrl')


def check_compare_intent(page, base):
    forest = 'AG.LND.FRST.ZS'
    page.goto(base + 'profile.html?id=USA&view=global&m=' + forest + '&y=2021')
    page.locator('#profileNav a[href*="compare.html"]').click()
    expect(page.locator('#compareMetric')).to_have_value(forest)
    expect(page.locator('#year')).to_have_value('2021')
    report = download_rows(page, '#exportCompare')
    assert report[0]['指标代码'] == forest and report[0]['年份'] == '2021'
    assert report[0]['代码'] == 'USA' and float(report[0]['数值']) > 0

    unsupported = 'ER.LND.PTLD.ZS'
    page.goto(base + 'profile.html?id=USA&view=global&m=' + unsupported + '&y=2021')
    page.locator('#profileNav a[href*="compare.html"]').click()
    for _ in range(2):
        expect(page.locator('#barNote')).to_contain_text('暂不支持国家比较')
        assert parse_qs(urlsplit(page.url).query)['m'] == [unsupported]
        expect(page.locator('#compareMetric')).to_have_value(unsupported)
        expect(page.locator('#year')).to_have_value('2021')
        for button in ['#exportCompare', '#definition', '#year']:
            expect(page.locator(button)).to_be_disabled()
        expect(page.locator('#strengthCompareResult tbody tr')).to_have_count(0)
        back = page.locator('#strengthCompareResult a').get_attribute('href')
        assert parse_qs(urlsplit(back).query) == dict(id=['USA'], view=['global'], m=[unsupported], y=['2021'])
        if _ == 0:
            page.reload()
    page.select_option('#compareMetric', 'SP.POP.TOTL')
    expect(page.locator('#year')).to_be_enabled()
    expect(page.locator('#definition')).to_be_enabled()
    expect(page.locator('#exportCompare')).to_be_enabled()
    assert parse_qs(urlsplit(page.url).query)['m'] == ['SP.POP.TOTL']
    with page.expect_download() as download:
        page.click('#exportCompare')
    with download.value.path().open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))[1:]
    assert [r[0] for r in rows] == ['USA', 'JPN']
    assert all(r[2] and r[3:5] == ['人', '2021'] for r in rows)
    page.goto(base + 'compare.html?ids=USA,JPN&m=constructor')
    expect(page.locator('#barNote')).to_contain_text('未识别指标')
    expect(page.locator('#exportCompare')).to_be_disabled()
    page.click('#reset')
    expect(page.locator('#compareMetric')).to_have_value('SP.POP.TOTL')
    expect(page.locator('#exportCompare')).to_be_enabled()

def run(root):
 root=Path(root).resolve();errors=[];checks=[]
 world=parse(root/'nations.js')
 strength=parse(root/'strength-data.js')
 scenes=parse(root/'remote-sensing-data.js')['records']
 data=parse(root/'directory-data.js');org_count=sum(r['category']=='国际组织' for r in data['records'])+sum(r[0]=='国际组织' for r in data['supplement'])
 class Handler(SimpleHTTPRequestHandler):
  def log_message(self,*args):pass
 server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(root)))
 t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
 try:
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.getenv('MAP_BROWSER_EXECUTABLE') or None, args=['--enable-unsafe-swiftshader'])
   for mode,base in [('offline',root.as_uri()+'/'),('http','http://127.0.0.1:'+str(server.server_port)+'/')]:
    context=browser.new_context(offline=mode=='offline');page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    for id in ['JPN','USA','DEU','SOM','ABW']:
     page.goto(base+'profile.html?id='+id);page.wait_for_selector('.strength-domain');assert page.locator('.strength-domain').count()==8
     checks.append(mode+' profile '+id)
    page.goto(base+'directory.html?id=JPN&kind=军事基地');rows=page.locator('#dirResults tbody tr');expect(rows).to_have_count(100)
    page.click('#dirNext');assert '第 2 /' in page.locator('#dirPage').inner_text()
    directory=parse(root/'directory-data.js')
    us=sum(r['category']=='军事基地' and 'USA' in (r['host'],r['user']) for r in directory['records'])+sum(r[0]=='军事基地' and 'USA' in (r[2],r[7] if len(r)>7 else None) for r in directory['supplement'])
    page.select_option('#countryFilter','USA');expect(rows).to_have_count(min(100,us))
    assert page.locator('#dirMap path[fill="#126b65"]').count()>0
    page.fill('#dirSearch','横田');page.wait_for_timeout(300);expect(rows).to_have_count(1)
    with page.expect_download() as export:page.click('#dirSave')
    assert '横田' in export.value.path().read_text('utf-8-sig')
    orgs=[(r['host'],r['user']) for r in directory['records'] if r['category']=='国际组织']+[(r[2],r[7] if len(r)>7 else None) for r in directory['supplement'] if r[0]=='国际组织']
    page.click('#dirClear');page.select_option('#kindFilter','国际组织');expect(rows).to_have_count(min(100,len(orgs)))
    page.select_option('#countryFilter','JPN');expect(rows).to_have_count(min(100,sum('JPN' in r for r in orgs)))
    page.select_option('#countryFilter','VAT');expect(rows).to_have_count(min(100,sum('VAT' in r for r in orgs)));page.fill('#dirSearch','__no_matching_directory_record__');expect(rows).to_have_count(0);assert page.is_disabled('#dirSave')
    page.click('#dirClear');page.select_option('#kindFilter','能源设施');page.fill('#dirSearch','');page.wait_for_timeout(300);page.locator('[data-source="power"]').first.click();assert '历史' in page.locator('dialog').inner_text()
    checks.append(mode+' bulk directory country/map/search/export/EU/NATO/pagination/proof')
    page.goto(base+'remote-sensing.html');expect(page.locator('.remote-card')).to_have_count(12);expect(page.locator('#rsCount')).to_contain_text(f' / {len(scenes)} 个场景')
    page.select_option('#rsCategory','港口');expect(page.locator('.remote-card')).to_have_count(12);expect(page.locator('#rsCount')).to_contain_text(f"找到 {sum(r['category']=='港口' for r in scenes)} /")
    page.select_option('#rsCountry','JPN');expect(page.locator('.remote-card')).to_have_count(0)
    page.select_option('#rsCategory','');page.select_option('#rsCountry','');page.fill('#rsQuery','haneda');expect(page.locator('.remote-card')).to_have_count(min(12,sum('haneda' in (r['name']+' '+r['id']).lower() for r in scenes)))
    page.fill('#rsQuery','')
    assert '东京多摩川与城区' in page.locator('#rsEstimates').inner_text() and '0.214' in page.locator('#rsEstimates').inner_text() and '待人工复核' in page.locator('#rsEstimates').inner_text()
    page.locator('#rsEstimates details').first.evaluate("e=>e.open=true")
    with page.expect_download() as rsExport:page.locator('#rsEstimates a[href="remote-sensing-estimates.csv"]').first.click()
    assert '未校准' in rsExport.value.path().read_text('utf-8-sig')
    page.set_viewport_size({'width':320,'height':800});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    page.set_viewport_size({'width':1280,'height':900})
    checks.append(mode+' remote sensing metadata/filter/estimate/export/mobile')
    page.goto(base+'rankings.html?m=EMBER.GEN.TWH');page.wait_for_function("document.querySelectorAll('#rankTable tbody tr').length===185")
    page.click('#rankProof');assert 'Ember' in page.locator('dialog').inner_text() and 'CC BY' in page.locator('dialog').inner_text()
    checks.append(mode+' Ember generation ranks and source')
    ppp = "NY.GDP.MKTP.PP.CD"
    points = strength["metrics"][ppp]["rankings"]["latest"]
    raw = next(m["values"] for m in strength["extra"] if m["id"] == ppp)
    model_cells = {(code, year) for code, year, _, flag in raw if "statistical_model_estimate" in flag}
    modeled = {r["id"] for r in points if (r["id"], r["year"]) in model_cells}
    assert len(points)==185 and modeled=={"SYR"}
    page.goto(base+"rankings.html?m="+ppp)
    expect(page.locator("#rankTable tbody tr")).to_have_count(len(points)-len(modeled))
    assert page.locator("#rankTable tbody button[data-id]").evaluate_all("nodes=>nodes.map(n=>n.dataset.id)")==[r["id"] for r in points if r["id"] not in modeled]
    expect(page.locator('#rankExcluded [data-model-id="SYR"]')).to_be_visible()
    page.click('#rankProof');assert 'international dollars' in page.locator('dialog').inner_text()
    checks.append(mode+' PPP and source')
    page.goto(base+'rankings.html');page.wait_for_selector('#rankTable tbody tr');assert page.locator('#rankTable tbody tr').count()>150
    page.locator('#rankSearch').fill('美国');assert page.locator('#rankTable tbody tr').count()==1
    with page.expect_download() as info:page.locator('#rankExport').click()
    assert info.value.suggested_filename=='ranking.csv'
    page.locator('#rankSearch').fill('');page.select_option('#strengthYear','2023');assert page.locator('#rankTable tbody tr').first.locator('td').nth(4).inner_text()=='2023'
    checks.append(mode+' rankings filter/year/export')
    page.goto(base+'compare.html?ids=JPN,USA& m=SP.POP.TOTL'.replace('& ','&'));page.wait_for_selector('#strengthCompareResult tbody tr');assert page.locator('#year').input_value()
    page.goto(base+'compare.html?ids=USA,ABW&m=ESTAT.COFOG2');page.wait_for_selector('#strengthCompareResult tbody tr');assert page.locator('#year').input_value()=='';assert '没有共同' in page.locator('#barNote').inner_text()
    checks.append(mode+' compare common/missing')
    check_compare_intent(page, base)
    checks.append(mode+' unsupported comparison, reload, explicit choice, CSV and reset')
    check_research_path(page, base, world)
    checks.append(mode+' map selection, profile, same-year GDP, source, CSV and fresh tab')
    check_point_eligibility(page, base, world, strength)
    checks.append(mode+' eligibility, denominators, flags, rankings, zero and missing data')
    check_joint_comparison(page, base)
    checks.append(mode+' joint comparison, independent research sources, common samples and CSV replay')
    check_studies(page, base)
    checks.append(mode+' annual samples, study persistence, revision warnings and backup restore')
    check_cohort(page, base, world, strength)
    checks.append(mode+' fixed cohort membership, means, CSV, mobile and query restore')
    check_uis_review(page, base)
    checks.append(mode+' UIS fixed cohort footnotes, window, CSV, notebook and invalid filters')
    page.goto(base+'world.html');page.wait_for_selector('#mapRanking li');assert page.locator('#mapYear').inner_text()=='最新可得'
    page.locator('#yearBar button[data-year="2023"]').click();assert page.locator('#mapYear').inner_text()=='2023'
    page.locator('#chooseMetric').click();page.locator('#strengthQuery').fill('国防');page.locator('[data-metric="ESTAT.COFOG2"]').click();assert '国防' in page.locator('#metricName').inner_text()
    checks.append(mode+' map latest/year/metric')
    page.set_viewport_size({'width':390,'height':844});page.goto(base+'profile.html?id=JPN');page.wait_for_selector('.strength-domain');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
    context.close()
   browser.close()
 finally:server.shutdown();t.join();server.server_close()
 assert not errors,errors
 print('\n'.join(checks));print('Browser acceptance passed',len(checks),'checks; no page errors')
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('root',nargs='?',default='candidate-strength-v1');run(p.parse_args().root)
