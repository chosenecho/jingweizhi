"""Exercise a reader's city research from the actual local site, file and loopback HTTP."""
import argparse
import csv
import io
import json
import os
import threading
from collections import Counter
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

CITY = "SP.URB.TOTL"
RATE = "SP.URB.GROW"
SHARE = "SP.URB.TOTL.IN.ZS"
TOTAL = "SP.POP.TOTL"
MIGRATION = "SM.POP.TOTL.ZS"
POWER = "EG.ELC.ACCS.ZS", "EG.ELC.ACCS.UR.ZS", "EG.ELC.ACCS.RU.ZS"
OUTSIDE = "ER.LND.PTLD.ZS"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (ConnectionResetError, BrokenPipeError):
            # A map may be left while its optional layers are still downloading.
            pass


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig").split("=", 1)[1].strip().rstrip(";"))


def fetch(page, selector):
    with page.expect_download() as capture:
        page.locator(selector).click()
    return capture.value.path().read_bytes()


def decode(payload):
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
    assert len(set(reader.fieldnames)) == len(reader.fieldnames)
    rows = list(reader)
    assert all(None not in row and None not in row.values() for row in rows)
    return rows


def number(row, field, expected):
    if expected is None:
        assert row[field] == "", (row["代码"], field, row[field])
    else:
        assert float(row[field]) == expected, (row["代码"], field, row[field], expected)


def validate_table(world, data, rows, year, cutoff):
    """Independent recomputation using raw site series, not the app's derived rows."""
    assert len(rows) == 194 and [r["代码"] for r in rows] == data["countries"]
    classes = Counter()
    for row in rows:
        code = row["代码"]
        assert row["排名范围内"] == "是" and int(row["年份"]) == year
        assert float(row["占比持平阈值（百分点）"]) == cutoff
        assert row["来源SHA256"] == world["metrics"][CITY]["sha"]
        assert row["许可"] == "CC BY-4.0"
        values = {}
        for k in (CITY, TOTAL, SHARE, RATE, *POWER):
            for y in ((year-1, year) if k in (CITY, TOTAL, SHARE) else (year,)):
                raw = world["obs"].get(code, {}).get(k, {}).get(str(y))
                flag = world["flags"].get(code, {}).get(k, {}).get(str(y), "")
                excluded = data["metrics"][k]["excluded"].get(code, {}).get(str(y), "")
                meta = world["metrics"][k]
                base = f"{k}_{y}_"
                value = None if excluded else raw
                values[k, y] = value
                number(row, base + meta["unit"], value)
                assert row[base+"排除原因"] == excluded
                if (code, k, y) == ("SYC", RATE, 2022):
                    assert raw == 2.727908 and "official_model_estimate" in flag
                    assert row[base+"原表标记"] == flag
                    assert "断点" not in row["经纬志核查提示"]
                else:
                    actual = row[base+"原表标记"]
                    assert actual == flag or (actual == "'" + flag and flag.lstrip().startswith(("=", "+", "-", "@")))
                if excluded:
                    assert row[base+"状态"] == "按口径排除"
                elif raw == 0:
                    assert row[base+"状态"] == "有值（零值）"
                elif raw is None:
                    assert row[base+"状态"] in ("缺测", "该年无值", "超出收录年份")
        def change(key):
            a, b = values[key, year-1], values[key, year]
            return b-a if a is not None and b is not None else None
        people, share, total = map(change, (CITY, SHARE, TOTAL))
        number(row, "城市人口变化（人）", people)
        number(row, "占比变化（百分点）", share)
        number(row, "总人口变化（人）", total)
        if None in (people, share, total, values[RATE, year]):
            direction = "不可比"
            assert row["不可比原因"]
        elif people < 0 < share and share >= cutoff:
            direction = "人数降、占比升"
        elif share < 0 < people and -share >= cutoff:
            direction = "人数升、占比降"
        else:
            direction = "同向或持平"
        assert row["方向"] == direction
        classes[direction] += 1
        national, urban, rural = [world["obs"].get(code, {}).get(k, {}).get(str(year)) for k in POWER]
        warning = None not in (national, urban, rural) and not min(urban, rural) <= national <= max(urban, rural)
        assert ("全国值不在城乡两值之间" in row["经纬志核查提示"]) == warning
        # Use integer cross-products, independently of the page's two ratios.
        mismatch = False
        if None not in (people, share, total) and values[TOTAL, year] and values[TOTAL, year-1]:
            cross = (int(values[CITY, year])*int(values[TOTAL, year-1])
                     - int(values[CITY, year-1])*int(values[TOTAL, year]))
            mismatch = (cross > 0, cross < 0) != (share > 0, share < 0)
        assert ("变化方向不同" in row["经纬志核查提示"]) == mismatch, (code, year)
    return classes


def width_ok(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url


def annual(page, base, world, data):
    page.goto(base+"urban.html")
    expect(page.locator("#caseName")).to_have_text("日本")
    # Force every lazy ranking and latest point. Compare all fields including raw flags.
    if base.startswith("file:"):
        assert json.loads(page.evaluate("JSON.stringify(STRENGTH_DATA)")) == data
        requested = page.evaluate("performance.getEntriesByType('resource').map(r => r.name)")
        assert not any(url.endswith("/strength-data.js") for url in requested)
    expect(page.locator("#caseStudy")).to_contain_text("-365,173 人")
    expect(page.locator("#urbanAnswer")).to_contain_text("17 国")
    expect(page.locator("#urbanPlot svg")).to_be_visible()
    width_ok(page)
    for year, expected in [(2021, (0, 0, 194)), (2022, (27, 17, 1)), (2023, (19, 13, 1)),
                           (2025, (22, 5, 1)), (2024, (17, 8, 1))]:
        page.click(f'#urbanYears [data-y="{year}"]')
        for cutoff in (0, 0.01):
            page.locator("#urbanThreshold").set_checked(bool(cutoff))
            rows = decode(fetch(page, "#urbanExport"))
            counts = validate_table(world, data, rows, year, cutoff)
            assert page.locator("#urbanPlot svg circle title").count() == 194-counts["不可比"]
            if not cutoff:
                assert (counts["人数降、占比升"], counts["人数升、占比降"], counts["不可比"]) == expected
            width_ok(page)
    # Change only the list. Reselecting a country or the cutoff used to mask stale links.
    for group in ("missing", "other", "upDown", "all", "downUp"):
        page.click(f'[data-group="{group}"]')
        for selector in ("#urbanCompare", "#powerCompare", '#mainNav [href^="compare.html"]'):
            target = page.locator(selector).get_attribute("href")
            query = parse_qs(urlsplit(target).query)
            assert query["urbanGroup"] == [group] and query["urbanCut"] == ["0.01"], (selector, target)
    payload = fetch(page, "#urbanExport")
    countries = decode(payload)
    assert countries and all(r["方向"] == "人数降、占比升" for r in countries)
    expect(page.locator("#urbanList tbody tr")).to_have_count(len(countries))
    page.click('#urbanList [data-select="CUB"]')
    expect(page.locator("#caseName")).to_have_text("古巴")
    url = page.input_value("#urbanUrl")
    assert parse_qs(urlsplit(url).query) == dict(id=["CUB"], y=["2024"], group=["downUp"], cut=["0.01"])
    page.goto(url)
    expect(page.locator("#urbanThreshold")).to_be_checked()
    assert fetch(page, "#urbanExport") == payload
    page.locator("#urbanSearchInput").fill("ABW")
    page.locator("#urbanSearchInput").press("Enter")
    expect(page.locator("#caseStudy")).to_contain_text("不计入国家样本")
    assert decode(fetch(page, "#exportCase"))[0]["排名范围内"] == "否"
    assert fetch(page, "#urbanExport") == payload


def missing_note_fixture(page, base, site):
    # Exercise an empty WDI cell separately from the real UN supplement.
    # Intercept the local HTTP response only. Never edit the delivered files.
    patch = """
    delete WORLD_DATA.obs.SYC["SP.URB.GROW"][2022];
    delete WORLD_DATA.flags.SYC["SP.URB.GROW"][2022];
    const growth = STRENGTH_INDEX.data.metrics["SP.URB.GROW"];
    growth.missingNotes = {SYC:{2022:{note:"Population rebased; break in series.",reading:"普查调整引起序列断点。"}}};
    growth.rankings[2022] = growth.rankings[2022].filter(([code])=>code!=="SYC");
    """
    script = patch + (site/"strength-reader.js").read_text("utf8")
    page.route(base+"strength-reader.js", lambda r: r.fulfill(body=script, content_type="application/javascript"))
    page.goto(base+"urban.html?id=SYC&y=2022")
    expect(page.locator("#caseStudy")).to_contain_text("断点")
    page.click('#caseStudy [data-source="SP.URB.GROW"]')
    expect(page.locator("#popup")).to_contain_text("break in series")
    page.keyboard.press("Escape")
    width_ok(page)
    page.click("#urbanCompare")
    expect(page.locator("#cohortStart")).to_have_value("2021")
    expect(page.locator("#cohortEnd")).to_have_value("2022")
    expect(page.locator("#jointResult")).to_contain_text("断点")
    expect(page.locator("#cohortNotices")).to_contain_text("断点")
    joint = decode(fetch(page, "#jointExport"))
    row = next(r for r in joint if r["代码"] == "SYC" and r["指标代码"] == RATE)
    assert row["数值"] == "" and row["状态"] == "缺测" and row["共同样本"] == "否"
    assert "break in series" in row["状态与脚注"] and "断点" in row["经纬志核查提示"]
    panel = decode(fetch(page, "#cohortExport"))
    cell = next(r for r in panel if r["ISO"] == "SYC" and r["年份"] == "2022")
    assert not cell[RATE+"_数值"] and "断点" in cell["经纬志核查提示"]
    page.goto(base+f"rankings.html?m={RATE}&focus=SYC&y=2022")
    expect(page.locator("#rankExcluded")).to_contain_text("断点")
    note = next(r for r in decode(fetch(page, "#rankExport")) if r["代码"] == "SYC")
    assert "break in series" in note["状态与脚注"] and not note["数值"] and not note["排名"]
    page.goto(base+f"globe.html?id=SYC&m={RATE}&y=2022&mode=flat")
    expect(page.locator("#selectionBody")).to_contain_text("断点")
    page.click('#selectionBody a[href^="profile.html"]')
    expect(page.locator(".strength-domain .focus")).to_contain_text("断点")
    width_ok(page)


def special_cases(page, base):
    page.goto(base+"urban.html?id=SYC&y=2022")
    page.click('#caseStudy [data-source="SP.URB.GROW"]')
    expect(page.locator("#popup")).to_contain_text("UN DESA")
    page.keyboard.press("Escape")
    page.goto(base+f"rankings.html?m={RATE}&focus=SYC&y=2022")
    row = next(r for r in decode(fetch(page, "#rankExport")) if r["代码"] == "SYC")
    assert float(row["数值"]) == 2.727908 and "official_model_estimate" in row["状态与脚注"]
    page.goto(base+"urban.html?id=TCD&y=2024")
    expect(page.locator("#powerNote")).to_contain_text("全国值不在城乡两值之间")
    page.click("#powerCompare")
    expect(page.locator("#jointResult")).to_contain_text("全国值不在城乡两值之间")
    joint = decode(fetch(page, "#jointExport"))
    tcd = [r for r in joint if r["代码"] == "TCD"]
    assert [float(r["数值"]) for r in tcd] == [13.4, 51, 100]
    assert all("全国值不在城乡两值之间" in r["经纬志核查提示"] for r in tcd)
    assert all(not r["数值"] and r["状态"] == "按口径排除" for r in joint if r["代码"] == "IND")
    assert "全国值不在城乡两值之间" in decode(fetch(page, "#exportCompare"))[0]["经纬志核查提示"]
    old = page.input_value("#compareUrl")
    page.goto(old)
    assert decode(fetch(page, "#jointExport")) == joint
    page.click("#jointUrban")
    expect(page.locator("#compareMetric")).to_have_value(CITY)
    page.click("#jointPopulation")
    expect(page.locator("#compareMetric")).to_have_value("SP.DYN.CBRT.IN")
    assert {r["单位"] for r in decode(fetch(page, "#jointExport"))} == {"人", "%", "‰"}
    page.click("#jointElectric")
    assert decode(fetch(page, "#jointExport")) == joint
    page.goto(base+f"rankings.html?m={OUTSIDE}&focus=USA&y=2021")
    expect(page.locator("#strengthMetric")).to_have_value(OUTSIDE)
    expect(page.locator("#rankExport")).to_be_disabled()
    assert parse_qs(urlsplit(page.url).query)["m"] == [OUTSIDE]
    page.select_option("#strengthMetric", CITY)
    expect(page.locator("#rankExport")).to_be_enabled()
    expect(page.locator("#strengthYear")).to_have_value("2021")
    page.goto(base+f"rankings.html?m={POWER[2]}&focus=TCD&y=2024")
    expect(page.locator("#rankTable [aria-current]")).to_contain_text("全国值不在城乡两值之间")
    country = next(r for r in decode(fetch(page, "#rankExport")) if r["代码"] == "TCD")
    assert "全国值不在城乡两值之间" in country["经纬志核查提示"]
    page.goto(base+f"compare.html?m={MIGRATION}&ids=CUB,USA&y=2024")
    cuba = decode(fetch(page, "#exportCompare"))[0]
    assert float(cuba["数值"]) == 0 and cuba["状态"] == "有值（零值）"
    page.goto(base+f"compare.html?m={MIGRATION}&ids=CUB,USA&y=2025")
    assert all(not r["数值"] and r["状态"] == "该年无值" for r in decode(fetch(page, "#exportCompare")))
    page.goto(base+"urban.html")
    page.click('[data-example="LCA"]')
    case = page.locator("#caseStudy")
    for text in ("圣卢西亚", "-0.0000472", "+0.0001941", "变化方向不同"):
        expect(case).to_contain_text(text)
    expect(case).not_to_contain_text("大于城市人口")
    rows = decode(fetch(page, "#exportCase"))
    assert rows[0]["方向"] == "人数升、占比降" and "变化方向不同" in rows[0]["经纬志核查提示"]
    page.locator("#urbanThreshold").check()
    expect(page.locator("#caseReading")).to_contain_text("持平")
    assert decode(fetch(page, "#exportCase"))[0]["方向"] == "同向或持平"
    width_ok(page)
    page.click("#urbanCompare")
    joint = decode(fetch(page, "#jointExport"))
    assert any("变化方向不同" in r["经纬志核查提示"] for r in joint if r["代码"] == "LCA")
    for query in ["y=2020", "y=2.024e3", "y=2023&y=2024", "group=constructor", "cut=1"]:
        page.goto(base+"urban.html?"+query)
        expect(page.locator("#urbanError")).to_be_visible()
        expect(page.locator("#urbanStudy")).to_be_hidden()


def portable(page, base, bundle):
    def restore(data):
        page.locator("#studyImport").set_input_files(dict(
            name="studies.json", mimeType="application/json",
            buffer=json.dumps(data, ensure_ascii=False).encode("utf8")))
        page.wait_for_function("!document.querySelector('#studyImport').disabled")

    origin = "urban.html?id=CUB&y=2024&group=downUp&cut=0.01"
    if bundle is None:
        page.goto(base+"urban.html?id=CUB&y=2024&cut=0.01")
        page.click('[data-group="downUp"]')
        selected_csv = fetch(page, "#urbanExport")
        page.click("#urbanCompare")
        expect(page.locator("#jointUrbanHint")).to_contain_text("0.01 个百分点")
        page.fill("#studyName", "可迁移的城市化观察")
        page.click("#studySave")
        data = json.loads(fetch(page, "#studyExport"))
        assert data["version"] == 4 and len(data["studies"]) == 1
        item = data["studies"][0]
        assert item["urbanGroup"] == "downUp" and item["urbanCut"] == "0.01"
        assert "file:" not in json.dumps(data)
        page.click("#jointPopulation")
        expect(page.locator("#jointUrbanHint")).to_contain_text("未附带")
        assert "urbanGroup" not in page.input_value("#compareUrl")
        return data, selected_csv
    data, selected_csv = bundle
    page.goto(base+"compare.html")
    item = data["studies"][0]
    for invalid in [dict(urbanGroup="constructor"), dict(urbanCut="1"), dict(urbanCut=0.01),
                    dict(urbanGroup=None), dict(year="2020")]:
        restore(dict(version=4, studies=[dict(item, **invalid)]))
        expect(page.locator("#studyStatus")).to_contain_text("失败")
        expect(page.locator("#studyList [data-study-id]")).to_have_count(0)
    restore(dict(version=3, studies=[item]))
    expect(page.locator("#studyStatus")).to_contain_text("失败")
    restore(data)
    expect(page.locator("#studyStatus")).to_contain_text("导入 1 项")
    page.reload()
    page.click("#studyList [data-action=open]")
    expect(page.locator("#jointUrbanHint")).to_contain_text("人数降、占比升")
    assert "urbanCut=0.01" in page.input_value("#compareUrl")
    page.click("#jointUrbanLink")
    expect(page.locator("#caseName")).to_have_text("古巴")
    expect(page.locator("#urbanThreshold")).to_be_checked()
    assert page.input_value("#urbanUrl") == base+origin
    assert fetch(page, "#urbanExport") == selected_csv
    return bundle


def broken_links(page, base):
    for name in ("profile", "world", "globe"):
        for field in ("m=UNKNOWN", "y=2020", "m=constructor", "y=2024&y=2023"):
            path = f"{name}.html?id=IND&{field}"
            page.goto(base+path)
            expect(page.locator("#selectionError")).to_be_visible()
            assert page.url == base+path
            expect(page.locator("#selectionError a")).to_contain_text("印度")
            width_ok(page)
    page.goto(base+"urban.html?id=UNKNOWN&y=2024")
    expect(page.locator("#entityError")).to_be_visible()
    expect(page.locator("#urbanStudy")).to_have_count(0)


def slow_start(page, base):
    # Hold the large data file until the page has painted. An early click must not be lost.
    for name, button in [("compare", "#exportCompare"), ("rankings", "#rankExport")]:
        pending = []
        pattern = "**/strength-index.js"
        page.route(pattern, lambda route: pending.append(route))
        page.goto(base + name + ".html", wait_until="commit")
        expect(page.locator(button)).to_be_visible()
        expect(page.locator(button)).to_be_disabled()
        assert pending
        pending[0].continue_()
        page.unroute(pattern)
        expect(page.locator(button)).to_be_enabled()
        page.wait_for_load_state()


def map_journey(page, base):
    page.goto(base+f"world.html?id=IND&m={SHARE}&y=2023")
    expect(page.locator("#urbanEntry")).to_be_visible()
    page.click('#selectionBody a[href^="profile.html"]')
    expect(page.locator("#scope")).to_contain_text("2023")
    assert parse_qs(urlsplit(page.url).query) == dict(id=["IND"], m=[SHARE], y=["2023"])
    link = page.locator('#profileNav a[href^="world.html"]').first.get_attribute("href")
    assert parse_qs(urlsplit(link).query) == dict(id=["IND"], focus=["1"], m=[SHARE], y=["2023"])
    page.click('#profileNav a[href^="compare.html"]')
    row = decode(fetch(page, "#exportCompare"))[0]
    assert (row["代码"], row["指标代码"], row["年份"]) == ("IND", SHARE, "2023")
    page.goto(base+f"world.html?id=IND&m={POWER[2]}&y=2024")
    expect(page.locator("#mapProof")).to_contain_text("按口径排除")
    page.click("#mapProof")
    expect(page.locator("#popup")).to_contain_text("不计入排名")
    page.keyboard.press("Escape")
    page.goto(base+f"world.html?id=USA&m={OUTSIDE}&y=2021")
    expect(page.locator("#mapProof")).to_contain_text("13")
    expect(page.locator("#mapRanking")).to_contain_text("未纳入比较")
    page.click('#selectionBody a[href^="profile.html"]')
    assert parse_qs(urlsplit(page.url).query)["view"] == ["global"]
    page.goto(base+f"world.html?id=IND&m={SHARE}&y=latest")
    expect(page.locator("#mapYear")).to_have_text("最新可得")
    page.click('#selectionBody a[href^="profile.html"]')
    assert "y" not in parse_qs(urlsplit(page.url).query)
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("site", type=Path)
    site = parser.parse_args().site.resolve()
    world, catalog = read(site/"nations.js"), read(site/"strength-data.js")
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(site)))
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.getenv("MAP_BROWSER_EXECUTABLE") or None,
                                         args=["--allow-file-access-from-files"])
            print("Chromium", browser.version, flush=True)
            bundle = None
            for base, width in ((site.as_uri()+"/", 360), (f"http://127.0.0.1:{server.server_port}/", 1366)):
                context = browser.new_context(viewport=dict(width=width, height=900),
                                              has_touch=width == 360, offline=base.startswith("file:"))
                errors = []
                def only_local(route):
                    if urlsplit(route.request.url).scheme in ("file", "blob", "data") or route.request.url.startswith(base):
                        route.continue_()
                    else:
                        errors.append(route.request.url)
                        route.abort()
                context.route("**/*", only_local)
                page = context.new_page()
                page.on("pageerror", lambda exc: errors.append((page.url, exc.stack or str(exc))))
                page.set_default_timeout(12000)
                try:
                    annual(page, base, world, catalog)
                    special_cases(page, base)
                    bundle = portable(page, base, bundle)
                    broken_links(page, base)
                    slow_start(page, base)
                    map_journey(page, base)
                    if base.startswith("http:"):
                        missing_note_fixture(page, base, site)
                    assert not errors, errors
                    print(urlsplit(base).scheme, width, "urban, exports and navigation OK", flush=True)
                finally:
                    context.close()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=5)


if __name__ == "__main__":
    main()
